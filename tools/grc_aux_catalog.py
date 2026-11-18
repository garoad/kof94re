#!/usr/bin/env python3
"""Bounded MENU_S atlas and M_BASE source/consumer checkpoints."""

import argparse
from collections import Counter
import csv
import io
import json
from pathlib import Path
import re
import struct
import sys

from PIL import Image

import graphics_catalog as graphics
import grc_graphics_catalog as menu
from disc import PROFILE, ROOT, extent, open_disc, verify
from ee_probe import Executable

SPEC = ROOT / "config/graphics-grc-aux-catalog.json"
FIELDS = (*menu.FIELDS, "selector_namespace")
BLOCK_FIELDS = ("block_id", "file_id", "first_cell", "width", "height",
                "source_cells", "pixels_sha256", "preview_path", *graphics.AUTHORED)


def load_spec(path=SPEC):
    spec = json.loads(Path(path).read_text())
    if (spec["schema_version"] != 1 or spec["purpose"] != "analysis-grc-aux-source-catalog"
            or spec["analysis_only"] is not True or spec["family_id"] != "grc-aux"
            or spec["source_profile"] != "config/source-profile.json"):
        raise ValueError("Unknown auxiliary GRC profile")
    if spec["compiled_file_table"] != {"virtual_address": 0x446CB0, "record_stride": 32, "count": 483}:
        raise ValueError("Unknown compiled file table")
    seen = set()
    for entry in spec["entries"]:
        index = entry["compiled_index"]
        if (type(index) is not int or not 0 <= index < 483
                or entry["file_id"] != f"kof94.disc-file.{index:03d}"
                or entry["file_id"] in seen):
            raise ValueError("Invalid or duplicated auxiliary source")
        seen.add(entry["file_id"])
        if (entry["selector_namespace"], entry["filename_table_va"]) not in {
                ("local-atlas", 0x450670), ("common-menu", 0x450470)}:
            raise ValueError("Unknown selector namespace")
        fmt = entry["format"]
        if fmt["format"] == "surface-tiles8":
            if (fmt["tile_size"], fmt["width_cells"], fmt["height_cells"], fmt["storage_order"]) != (16, 16, 32, "rows"):
                raise ValueError("Atlas differs from the consumer cell stride")
        elif fmt["format"] == "paged-linear8":
            if (fmt["tile_size"], fmt["width"], fmt["height"], fmt["page_count"], fmt["storage_order"]) != (0, 640, 448, 1, "linear"):
                raise ValueError("Background differs from full-image submission")
        else:
            raise ValueError("Unknown auxiliary source layout")
        if (fmt["palette_start"], fmt["palette_bytes"], fmt["pixel_start"], fmt["tail_bytes"]) != (0, 1024, 1024, 0):
            raise ValueError("Unexplained auxiliary source boundary")
        if fmt["size_bytes"] != entry["decoded_size_bytes"]:
            raise ValueError("Source/profile decoded extent mismatch")
    if not seen:
        raise ValueError("Empty auxiliary source profile")
    if Counter(e["selector_namespace"] for e in spec["entries"]) != {"local-atlas": 1, "common-menu": 1}:
        raise ValueError("Auxiliary profile requires the atlas and background sources")
    for block in spec["blocks"]:
        if (block["file_id"] not in seen or not block["block_id"].startswith(block["file_id"] + ".block.")
                or not re.fullmatch(r"[a-z0-9.-]+", block["block_id"])):
            raise ValueError("Atlas block has no source")
        block_cells(block)
    if len({b["block_id"] for b in spec["blocks"]}) != len(spec["blocks"]):
        raise ValueError("Duplicated logical atlas block")
    return spec


def block_cells(block):
    first, width, height = block["first_cell"], block["width"], block["height"]
    if (any(type(v) is not int for v in (first, width, height)) or first < 0
            or width <= 0 or height <= 0 or width % 16 or height % 16):
        raise ValueError("Invalid consumer cell rectangle")
    cells = [first + row * 16 + column
             for row in range(height // 16) for column in range(width // 16)]
    if max(cells) >= 512:
        raise ValueError("Consumer rectangle exceeds the source atlas")
    return cells


def parse_source(stored, entry, family_id="grc-aux", location=None):
    record, material = menu.parse_stored(stored, entry,
        {"format": entry["format"], "family_id": family_id}, location)
    record["selector_namespace"] = entry["selector_namespace"]
    return record, material


def atlas_block(record, image, definition):
    surface = record["surfaces"][0]
    if (surface["width"], surface["height"], surface["tile_size"], surface["storage_order"]) != (256, 512, 16, "rows"):
        raise ValueError("Block source is not the consumer-defined atlas")
    cells = block_cells(definition)
    result = Image.new("P", (definition["width"], definition["height"]))
    result.putpalette(image.getpalette())
    columns = definition["width"] // 16
    for position, cell in enumerate(cells):
        x, y = cell % 16 * 16, cell // 16 * 16
        tile = image.crop((x, y, x + 16, y + 16))
        result.paste(tile, (position % columns * 16, position // columns * 16))
    row = {**definition, "source_surface": surface["asset_id"], "source_cells": cells,
           "source_spans": [{"decoded_offset": 1024 + cell * 256, "size_bytes": 256} for cell in cells],
           "pixels_sha256": graphics.sha(result.tobytes()),
           "preview_palette_rgb_sha256": surface["preview_palette_rgb_sha256"],
           "preview_path": f"blocks/{definition['block_id']}.png"}
    return row, result


def source_records(source, spec):
    baseline = verify(source, PROFILE)
    records, material, blocks = [], {}, []
    with open_disc(source) as disc:
        stream = io.BytesIO()
        disc.get_file_from_iso_fp(stream, iso_path=spec["executable"]["iso_path"])
        raw = stream.getvalue()
        if len(raw) != spec["executable"]["size_bytes"] or graphics.sha(raw) != spec["executable"]["sha256"]:
            raise ValueError("Auxiliary executable baseline changed")
        ee = Executable(raw)
        for guard in spec["consumer_guards"]:
            offset = ee.offset(guard["virtual_address"], guard["size_bytes"])
            if graphics.sha(raw[offset:offset + guard["size_bytes"]]) != guard["sha256"]:
                raise ValueError("Auxiliary consumer/table guard changed")
        for entry in spec["entries"]:
            pointer = struct.unpack_from("<I", raw, ee.offset(0x446CB0 + entry["compiled_index"] * 32))[0]
            offset = ee.offset(pointer, 128)
            compiled = raw[offset:offset + 128].split(b"\0")[0].decode("ascii")
            offset = ee.offset(entry["filename_table_va"] + entry["selector_index"] * 32, 32)
            selected = raw[offset:offset + 32].split(b"\0")[0].decode("ascii")
            if (compiled.replace("\\", "/") != entry["iso_path"]
                    or "/DATA/" + selected.replace("\\", "/") + ";1" != entry["iso_path"]):
                raise ValueError("Auxiliary filename selection changed")
            stream = io.BytesIO()
            disc.get_file_from_iso_fp(stream, iso_path=entry["iso_path"])
            record, items = parse_source(stream.getvalue(), entry, spec["family_id"],
                {**extent(disc, entry["iso_path"], baseline["size_bytes"]), "compiled_index": entry["compiled_index"]})
            image = items[record["surfaces"][0]["preview_path"]]
            for definition in spec["blocks"]:
                if definition["file_id"] == record["file_id"]:
                    block, pixels = atlas_block(record, image, definition)
                    blocks.append(block)
                    items[block["preview_path"]] = pixels
            if set(material) & set(items):
                raise ValueError("Overlapping auxiliary artifact writers")
            material.update(items)
            records.append(record)
    return baseline, records, blocks, material


def merge_csv(path, rows, fields, key):
    for row in rows:
        row.update(dict.fromkeys(graphics.AUTHORED, ""))
        row.update(scope_state="unresolved", text_review_state="unreviewed")
    if not path.exists():
        return rows
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != list(fields):
            raise ValueError("Auxiliary catalog columns changed")
        prior = list(reader)
    if len(prior) != len(rows) or len({r[key] for r in prior}) != len(prior):
        raise ValueError("Auxiliary catalog population changed")
    old = {r[key]: r for r in prior}
    for row in rows:
        stored = old.get(str(row[key]))
        if stored is None or any(stored[field] != str(row.get(field, "")) for field in fields if field not in graphics.AUTHORED):
            raise ValueError("Auxiliary readonly source catalog changed")
        if stored["scope_state"] not in graphics.SCOPE_STATES or stored["text_review_state"] not in graphics.REVIEW_STATES:
            raise ValueError("Unknown auxiliary review state")
        row.update({field: stored[field] for field in graphics.AUTHORED})
    return rows


def csv_bytes(rows, fields):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def verify_material(output, material):
    for relative, expected in material.items():
        path = output / relative
        if isinstance(expected, Image.Image):
            with Image.open(path) as actual:
                if (actual.mode != expected.mode or actual.size != expected.size
                        or actual.tobytes() != expected.tobytes() or actual.getpalette() != expected.getpalette()):
                    raise ValueError(f"Auxiliary source pixels/palette changed: {relative}")
        elif path.read_bytes() != expected:
            raise ValueError(f"Auxiliary protected/stored bytes changed: {relative}")


def checkpoint(command, source, output, spec_path=SPEC):
    spec = load_spec(spec_path)
    baseline, records, blocks, material = source_records(source, spec)
    source_rows = menu.catalog_rows(records)
    for row in source_rows:
        row["selector_namespace"] = next(r["selector_namespace"] for r in records if r["file_id"] == row["file_id"])
    source_rows = merge_csv(output / "catalog.csv", source_rows, FIELDS, "asset_id")
    block_rows = [{**b, "source_cells": json.dumps(b["source_cells"], separators=(",", ":"))} for b in blocks]
    block_rows = merge_csv(output / "blocks.csv", block_rows, BLOCK_FIELDS, "block_id")
    manifest = {"schema_version": 1, "purpose": "analysis-grc-aux-source-catalog", "analysis_only": True,
                "profile_id": spec["profile_id"], "profile_sha256": graphics.sha(Path(spec_path).read_bytes()),
                "family_id": spec["family_id"], "source_image": baseline,
                "tool_sha256": graphics.sha(Path(__file__).read_bytes()),
                "grc_wrapper_sha256": graphics.sha(Path(menu.__file__).read_bytes()),
                "codec_sha256": graphics.sha(Path(menu.grc.__file__).read_bytes()),
                "pixel_codec_sha256": graphics.sha(Path(graphics.__file__).read_bytes()), "files": records}
    json_material = {"source.json": graphics.json_bytes(manifest), "blocks.json": graphics.json_bytes(blocks)}
    if command == "extract":
        existing = {k: v for k, v in material.items() if (output / k).exists()}
        verify_material(output, existing)
        graphics.write_material(output, {k: v for k, v in material.items() if k not in existing})
        for relative, data in json_material.items():
            path = output / relative
            if path.exists() and path.read_bytes() != data:
                raise ValueError("Auxiliary manifest baseline changed")
            if not path.exists():
                graphics.write_atomic(path, data)
        graphics.write_atomic(output / "catalog.csv", csv_bytes(source_rows, FIELDS))
        graphics.write_atomic(output / "blocks.csv", csv_bytes(block_rows, BLOCK_FIELDS))
    else:
        for relative, data in json_material.items():
            if (output / relative).read_bytes() != data:
                raise ValueError("Auxiliary manifest baseline changed")
    verify_material(output, material)
    for record in records:
        menu.verify_asset(record, output)
    atlas = next(r for r in records if r["selector_namespace"] == "local-atlas")
    cells = set(cell for b in blocks for cell in b["source_cells"])
    report = {"schema_version": 1, "profile_id": spec["profile_id"], "state": "source_checkpoint_verified",
              "source_files": len(records), "source_surfaces": sum(len(r["surfaces"]) for r in records),
              "stored_source_bytes_verified": sum(r["stored_source"]["size_bytes"] for r in records),
              "decoded_source_bytes_roundtripped": sum(r["source"]["size_bytes"] for r in records),
              "atlas_source_cells": atlas["surfaces"][0]["source_size"] // 256,
              "inspected_atlas_blocks": len(blocks), "atlas_cells_in_these_blocks": len(cells),
              "source_scope_states": dict(Counter(r["scope_state"] for r in source_rows if r["kind"] == "surface")),
              "block_scope_states": dict(Counter(r["scope_state"] for r in block_rows)),
              "ocr_processed": False, "claim_limit": spec["claim_limit"]}
    graphics.write_atomic(output / "report.json", graphics.json_bytes(report))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("extract", "verify"))
    parser.add_argument("--iso", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / "work/scope/grc-aux")
    parser.add_argument("--spec", type=Path, default=SPEC)
    args = parser.parse_args()
    try:
        print(json.dumps(checkpoint(args.command, args.iso, args.out, args.spec), ensure_ascii=False))
    except (ValueError, OSError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
