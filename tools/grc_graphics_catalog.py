#!/usr/bin/env python3
"""Bounded GRC source catalogs; compressed and decoded identities stay distinct.

This is an analysis tool. Candidate layouts and OCR never establish text-scope
exclusions, editable regions, repacking capacity or normal-play reachability.
"""

import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import struct
import sys

import grc
import graphics_catalog as graphics
from disc import PROFILE, ROOT, extent, open_disc, verify
from ee_probe import Executable

SPEC = ROOT / "config/graphics-grc-menu-catalog.json"
AUTHORED = graphics.AUTHORED
FIELDS = ("asset_id", "file_id", "family_id", "iso_path", "selector_index",
          "format_state", "kind", "image_index", "stored_size_bytes",
          "stored_sha256", "decoded_size_bytes", "decoded_sha256",
          "decoded_offset", "decoded_region_size", "width", "height",
          "pixel_format", "storage_order", "palette_offset",
          "decoded_region_sha256", "pixels_sha256", "preview_path", *AUTHORED)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load_spec(path=SPEC):
    spec = json.loads(Path(path).read_text())
    required = {"schema_version", "profile_id", "purpose", "analysis_only",
                "family_id", "source_profile", "executable", "compiled_file_table",
                "filename_selection", "consumer_guards", "format", "entries",
                "evidence", "preview_policy", "claim_limit"}
    if (set(spec) != required or spec["schema_version"] != 1
            or spec["purpose"] != "analysis-grc-graphics-catalog"
            or spec["analysis_only"] is not True
            or spec["source_profile"] != "config/source-profile.json"):
        raise ValueError("Unknown GRC analysis profile")
    if spec["compiled_file_table"] != {"virtual_address": 0x446CB0,
                                       "record_stride": 32, "count": 483}:
        raise ValueError("Unknown compiled filename table")
    selection = spec["filename_selection"]
    if set(selection) != {"virtual_address", "record_stride"} or selection["record_stride"] != 32:
        raise ValueError("Unknown GRC filename selection")
    fmt = spec["format"]
    fixed = {"format": "paged-linear8", "page_count": 1, "palette_start": 0,
             "palette_bytes": 1024, "pixel_start": 1024, "tile_size": 0,
             "storage_order": "linear", "tail_bytes": 0}
    if set(fmt) != set(fixed) | {"width", "height", "size_bytes"} or any(fmt[k] != v for k, v in fixed.items()):
        raise ValueError("Unsupported GRC source layout")
    graphics.tile_geometry(fmt["width"], fmt["height"], 0, "P", "linear")
    if fmt["size_bytes"] != 1024 + fmt["width"] * fmt["height"]:
        raise ValueError("GRC decoded extent differs from its palette and pixels")
    seen_ids, seen_paths, seen_indices = set(), set(), set()
    entry_fields = {"file_id", "selector_index", "compiled_index", "iso_path",
                    "stored_size_bytes", "stored_sha256", "decoded_size_bytes",
                    "decoded_sha256", "stored_tail_bytes", "format_state"}
    for entry in spec["entries"]:
        if set(entry) != entry_fields:
            raise ValueError("Unknown GRC source entry fields")
        index = entry["compiled_index"]
        if type(index) is not int or not 0 <= index < 483 or entry["file_id"] != f"kof94.disc-file.{index:03d}":
            raise ValueError("Invalid stable GRC file identity")
        if (entry["file_id"] in seen_ids or entry["iso_path"] in seen_paths
                or entry["selector_index"] in seen_indices):
            raise ValueError("Duplicate GRC source or selector")
        if type(entry["selector_index"]) is not int or entry["selector_index"] < 0:
            raise ValueError("Invalid selector index")
        if not re.fullmatch(r"/DATA/[A-Z0-9_/]+\.GRC;1", entry["iso_path"]):
            raise ValueError("Invalid GRC ISO path")
        if (type(entry["stored_size_bytes"]) is not int or entry["stored_size_bytes"] < 1
                or type(entry["stored_tail_bytes"]) is not int
                or not 0 <= entry["stored_tail_bytes"] < entry["stored_size_bytes"]
                or entry["decoded_size_bytes"] != fmt["size_bytes"]):
            raise ValueError("Invalid GRC stored/decoded boundaries")
        if any(not re.fullmatch(r"[0-9a-f]{64}", entry[k]) for k in ("stored_sha256", "decoded_sha256")):
            raise ValueError("Invalid GRC source fingerprints")
        if entry["format_state"] not in {"independently_verified_linear", "common_primitive_source_candidate"}:
            raise ValueError("Unknown layout evidence state")
        seen_ids.add(entry["file_id"])
        seen_paths.add(entry["iso_path"])
        seen_indices.add(entry["selector_index"])
    if not seen_ids:
        raise ValueError("Empty GRC source population")
    return spec


def parse_stored(stored, entry, spec, location=None):
    if len(stored) != entry["stored_size_bytes"] or sha(stored) != entry["stored_sha256"]:
        raise ValueError("GRC stored source identity changed")
    decoded = grc.decompress(stored, limit=entry["decoded_size_bytes"], trailing=True)
    if len(stored) - decoded.consumed != entry["stored_tail_bytes"]:
        raise ValueError("Unexplained bytes after the GRC terminator")
    if len(decoded.data) != entry["decoded_size_bytes"] or sha(decoded.data) != entry["decoded_sha256"]:
        raise ValueError("GRC decoded source identity changed")
    source = {"file_id": entry["file_id"], "iso_path": entry["iso_path"],
              "representation": "decompressed-GRC-payload",
              "size_bytes": len(decoded.data), "sha256": sha(decoded.data)}
    family = {**spec["format"], "family_id": spec["family_id"]}
    record, material = graphics.parse_asset(decoded.data, family, source)
    record["stored_source"] = {**(location or {}), "file_id": entry["file_id"],
                               "iso_path": entry["iso_path"], "size_bytes": len(stored), "sha256": sha(stored)}
    record["selector_index"] = entry["selector_index"]
    record["format_state"] = entry["format_state"]
    record["stored_path"] = f"stored/{entry['file_id']}.grc"
    record["transform"] = {"codec": "GRC-byte-LZ", "consumed_bytes": decoded.consumed,
                           "unparsed_stored_tail_bytes": len(stored) - decoded.consumed,
                           "tail_sha256": sha(stored[decoded.consumed:])}
    material[record["stored_path"]] = stored
    return record, material


def catalog_rows(records):
    rows = []
    for record in records:
        for original in graphics.catalog_rows([record]):
            row = {k: original.get(k, "") for k in FIELDS}
            row.update(selector_index=record["selector_index"], format_state=record["format_state"],
                       stored_size_bytes=record["stored_source"]["size_bytes"],
                       stored_sha256=record["stored_source"]["sha256"],
                       decoded_size_bytes=record["source"]["size_bytes"],
                       decoded_sha256=record["source"]["sha256"],
                       decoded_offset=original["file_offset"], decoded_region_size=original["source_size"],
                       decoded_region_sha256=original["source_region_sha256"])
            rows.append({k: str(row[k]) for k in FIELDS if k not in AUTHORED})
    return rows


def merge_reviews(path, rows, required=False):
    expected = {row["asset_id"]: row for row in rows}
    if len(expected) != len(rows):
        raise ValueError("Duplicate GRC surface IDs")
    old = {}
    if path.exists():
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            if reader.fieldnames != list(FIELDS):
                raise ValueError("GRC catalog columns changed")
            for row in reader:
                key = row["asset_id"]
                if key not in expected or key in old or set(row) != set(FIELDS) or any(v is None for v in row.values()):
                    raise ValueError("Duplicate, unknown or malformed GRC catalog row")
                if any(row[k] != value for k, value in expected[key].items()):
                    raise ValueError("Protected GRC catalog field changed")
                if row["scope_state"] not in graphics.SCOPE_STATES or row["text_review_state"] not in graphics.REVIEW_STATES:
                    raise ValueError("Unknown GRC review state")
                old[key] = row
        if set(old) != set(expected):
            raise ValueError("GRC catalog rows were removed")
    elif required:
        raise ValueError("Missing GRC catalog")
    return [{**row, **({k: old[row['asset_id']][k] for k in AUTHORED}
                       if row['asset_id'] in old else {"scope_state": "unresolved",
                           "text_review_state": "unreviewed", "reviewed_text": "", "review_note": ""})}
            for row in rows]


def source_records(source, spec):
    baseline = verify(source, PROFILE)
    records, material = [], {}
    with open_disc(source) as disc:
        executable = spec["executable"]
        buffer = io.BytesIO()
        disc.get_file_from_iso_fp(buffer, iso_path=executable["iso_path"])
        data = buffer.getvalue()
        if len(data) != executable["size_bytes"] or sha(data) != executable["sha256"]:
            raise ValueError("GRC executable baseline changed")
        ee = Executable(data)
        for guard in spec["consumer_guards"]:
            if set(guard) != {"purpose", "virtual_address", "size_bytes", "sha256"} or guard["size_bytes"] <= 0:
                raise ValueError("Invalid GRC consumer guard")
            offset = ee.offset(guard["virtual_address"], guard["size_bytes"])
            if sha(data[offset:offset + guard["size_bytes"]]) != guard["sha256"]:
                raise ValueError("GRC consumer bytes changed")
        for entry in spec["entries"]:
            address = 0x446CB0 + entry["compiled_index"] * 32
            pointer = struct.unpack_from("<I", data, ee.offset(address))[0]
            offset = ee.offset(pointer, 128)
            name = data[offset:offset + 128].split(b"\0")[0].decode("ascii")
            if name.replace("\\", "/") != entry["iso_path"]:
                raise ValueError("GRC compiled filename identity changed")
            selection = spec["filename_selection"]["virtual_address"] + entry["selector_index"] * 32
            offset = ee.offset(selection, 32)
            short = data[offset:offset + 32].split(b"\0")[0].decode("ascii")
            if "/DATA/" + short.replace("\\", "/") + ";1" != entry["iso_path"]:
                raise ValueError("GRC selector filename identity changed")
            location = extent(disc, entry["iso_path"], baseline["size_bytes"])
            buffer = io.BytesIO()
            disc.get_file_from_iso_fp(buffer, iso_path=entry["iso_path"])
            record, items = parse_stored(buffer.getvalue(), entry, spec,
                                        {**location, "compiled_index": entry["compiled_index"]})
            if set(material) & set(items):
                raise ValueError("Overlapping GRC artifact writers")
            records.append(record)
            material.update(items)
    return baseline, records, material


def verify_asset(record, output):
    stored = (output / record["stored_path"]).read_bytes()
    identity = record["stored_source"]
    if len(stored) != identity["size_bytes"] or sha(stored) != identity["sha256"]:
        raise ValueError("Saved original GRC stream changed")
    result = grc.decompress(stored, limit=record["source"]["size_bytes"], trailing=True)
    tail = stored[result.consumed:]
    if (result.consumed != record["transform"]["consumed_bytes"]
            or len(tail) != record["transform"]["unparsed_stored_tail_bytes"]
            or sha(tail) != record["transform"]["tail_sha256"]):
        raise ValueError("Saved GRC transform boundary changed")
    reconstructed = graphics.reconstruct_asset(record, output)
    if reconstructed != result.data:
        raise ValueError("Decoded pixels and protected bytes differ from the GRC stream")
    return reconstructed


def checkpoint(command, output, spec, spec_path, baseline, records, material):
    manifest = {"schema_version": 1, "purpose": "unchanged-GRC-source-graphics-checkpoint",
                "source_image": baseline, "profile_id": spec["profile_id"],
                "profile_sha256": sha(Path(spec_path).read_bytes()),
                "family_id": spec["family_id"], "analysis_only": True,
                "tool_sha256": sha(Path(__file__).read_bytes()),
                "codec_sha256": sha(Path(grc.__file__).read_bytes()),
                "pixel_codec_sha256": sha(Path(graphics.__file__).read_bytes()),
                "files": records}
    rows = merge_reviews(output / "catalog.csv", catalog_rows(records), required=command != "extract")
    if command != "extract":
        if json.loads((output / "source.json").read_text()) != manifest:
            raise ValueError("GRC source manifest or protected metadata changed")
    else:
        graphics.write_material(output, material)
    for record in records:
        reconstructed = verify_asset(record, output)
        target = output / "roundtrip" / f"{record['file_id']}.decoded.bin"
        if command != "extract":
            if target.read_bytes() != reconstructed:
                raise ValueError("Saved GRC decoded round-trip artifact changed")
        else:
            graphics.write_atomic(target, reconstructed)
    report = {"schema_version": 1, "purpose": "analysis-GRC-source-checkpoint",
              "family_id": spec["family_id"], "file_count": len(records),
              "source_surfaces": sum(len(r["surfaces"]) for r in records),
              "stored_source_bytes_verified": sum(r["stored_source"]["size_bytes"] for r in records),
              "decoded_payload_bytes_roundtripped": sum(r["source"]["size_bytes"] for r in records),
              "original_stored_identity": "byte-identical",
              "decoded_payload_identity": "byte-identical",
              "unparsed_stored_tail_bytes": sum(r["transform"]["unparsed_stored_tail_bytes"] for r in records),
              "layout_evidence_states": dict(Counter(r["format_state"] for r in records)),
              "scope_states": dict(Counter(r["scope_state"] for r in rows)),
              "text_review_states": dict(Counter(r["text_review_state"] for r in rows)),
              "preview_policy": spec["preview_policy"], "claim_limit": spec["claim_limit"]}
    if command == "extract":
        stream = io.StringIO(newline="")
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        graphics.write_atomic(output / "catalog.csv", stream.getvalue().encode("utf-8-sig"))
        graphics.write_atomic(output / "source.json", graphics.json_bytes(manifest))
    graphics.write_atomic(output / "report.json", graphics.json_bytes(report))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("extract", "verify", "ocr"))
    parser.add_argument("--iso", required=True, type=Path)
    parser.add_argument("--profile", type=Path, default=SPEC)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "work/scope/grc-menu")
    parser.add_argument("--batch-size", type=int, default=12)
    parser.add_argument("--restart", action="store_true", help="Restart this GRC OCR population")
    args = parser.parse_args()
    try:
        spec_path, source, output = args.profile.resolve(), args.iso.resolve(), args.output_dir.resolve()
        if not output.is_relative_to(ROOT / "work") or output.is_relative_to(ROOT / "work/extracted"):
            raise ValueError("GRC analysis artifacts must remain under work/, outside source caches")
        if not 1 <= args.batch_size <= 32:
            raise ValueError("OCR batch size must be between 1 and 32")
        spec = load_spec(spec_path)
        before = source.stat()
        baseline, records, material = source_records(source, spec)
        report = checkpoint(args.command, output, spec, spec_path, baseline, records, material)
        summary = {k: report[k] for k in ("family_id", "file_count", "source_surfaces",
                   "stored_source_bytes_verified", "decoded_payload_bytes_roundtripped",
                   "original_stored_identity", "decoded_payload_identity")}
        if args.command == "ocr":
            from graphics_ocr import native_engine, ocr_family
            binary, engine = native_engine()
            summary["ocr"] = ocr_family(output, spec["family_id"], records, binary,
                                        engine, args.batch_size, args.restart)
        after = source.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise ValueError("Source image changed during the GRC checkpoint")
        print(json.dumps(summary, ensure_ascii=False))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f"GRC graphics checkpoint failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
