#!/usr/bin/env python3
"""Small, reversible checkpoints for the adopted DAT graphics families.

Pixel extraction is separate from text classification and runtime verification.
All source palettes, metadata and unparsed tails remain byte-preserved.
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

from PIL import Image, ImageDraw

from disc import PROFILE, ROOT, extent, open_disc, verify
from ee_probe import Executable

SPEC = ROOT / "config/graphics-catalog.json"
AUTHORED = ("scope_state", "text_review_state", "reviewed_text", "review_note")
FIELDS = ("asset_id", "file_id", "family_id", "iso_path", "kind", "image_index",
          "file_offset", "source_size", "width", "height", "pixel_format",
          "tile_size", "storage_order", "palette_offset", "source_region_sha256",
          "source_file_sha256", "pixels_sha256", "preview_path", *AUTHORED)
SCOPE_STATES = {"unresolved", "resolved", "excluded"}
REVIEW_STATES = {"unreviewed", "partial", "complete"}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def load_spec(spec_path=SPEC):
    spec = json.loads(Path(spec_path).read_text())
    fields = {"schema_version", "profile_id", "purpose", "source_profile", "executable",
              "compiled_file_table", "consumer_guards", "families", "preview_policy", "claim_limit"}
    if set(spec) != fields or spec["schema_version"] != 1 or spec["purpose"] != "static-source-graphics-catalog":
        raise ValueError("Unsupported graphics profile or unknown fields")
    if spec["source_profile"] != "config/source-profile.json":
        raise ValueError("Graphics profile must use the adopted disc baseline")
    executable = spec["executable"]
    if set(executable) != {"iso_path", "size_bytes", "sha256"} or not re.fullmatch(r"[0-9a-f]{64}", executable["sha256"]):
        raise ValueError("Invalid graphics executable identity")
    if spec["compiled_file_table"] != {"virtual_address": 0x446CB0, "record_stride": 32, "count": 483}:
        raise ValueError("Unknown graphics filename-table representation")
    for guard in spec["consumer_guards"]:
        if set(guard) != {"purpose", "virtual_address", "size_bytes", "sha256"} or not re.fullmatch(r"[0-9a-f]{64}", guard["sha256"]):
            raise ValueError("Invalid graphics consumer guard")
        if any(type(guard[k]) is not int or guard[k] <= 0 or guard[k] % 4 for k in ("virtual_address", "size_bytes")):
            raise ValueError("Unaligned graphics consumer guard")
    names = set()
    common = {"family_id", "iso_pattern", "file_count", "size_bytes", "format", "tile_size",
              "storage_order", "pixel_start", "tail_bytes"}
    for family in spec["families"]:
        kind = family["format"]
        extra = {"palette_start", "palette_bytes", "descriptors"} if kind == "descriptor-tiles8" else {"width_cells", "height_cells"}
        if kind == "surface-tiles8":
            extra |= {"palette_start", "palette_bytes"}
        if kind == "paged-linear8":
            extra = {"palette_start", "palette_bytes", "page_count", "width", "height"}
        if kind not in {"descriptor-tiles8", "surface-tiles8", "surface-tiles32", "paged-linear8"} or set(family) != common | extra:
            raise ValueError("Unknown graphics family fields or representation")
        if family["family_id"] in names:
            raise ValueError("Duplicated graphics family")
        names.add(family["family_id"])
        re.compile(family["iso_pattern"])
        if any(type(family[k]) is not int or family[k] <= 0 for k in ("file_count", "size_bytes")):
            raise ValueError("Invalid graphics family count or size")
        if type(family["tile_size"]) is not int or family["tile_size"] < 0:
            raise ValueError("Invalid graphics tile size")
        if any(type(family[k]) is not int or family[k] < 0 for k in ("pixel_start", "tail_bytes")):
            raise ValueError("Invalid graphics source boundary")
        if kind == "paged-linear8":
            if family["tile_size"] != 0 or family["storage_order"] != "linear" or family["palette_bytes"] != 1024:
                raise ValueError("Linear page family differs from the established consumer rule")
            if any(type(family[k]) is not int or family[k] <= 0 for k in ("page_count", "width", "height")):
                raise ValueError("Invalid linear page dimensions")
        elif kind.endswith("tiles8"):
            if family["tile_size"] != 32 or family["storage_order"] != "columns" or family["palette_bytes"] != 1024:
                raise ValueError("8bpp graphics family differs from the established consumer rule")
        elif family["tile_size"] != 128 or family["storage_order"] != "rows":
            raise ValueError("RGBA graphics family differs from the established consumer rule")
    return spec


def tile_geometry(width, height, tile_size, mode, order):
    if order == "linear":
        if tile_size != 0 or mode not in ("P", "RGBA") or any(type(v) is not int or v <= 0 for v in (width, height)):
            raise ValueError("Invalid linear surface geometry or pixel format")
        if width * height > 16 * 1024 * 1024:
            raise ValueError("Excessive linear surface size")
        return 1, 1, (1 if mode == "P" else 4)
    if any(type(v) is not int or v <= 0 for v in (width, height, tile_size)):
        raise ValueError("Tile geometry must contain positive integers")
    if width % tile_size or height % tile_size or mode not in ("P", "RGBA"):
        raise ValueError("Surface dimensions or pixel format do not match whole tiles")
    if order not in ("columns", "rows") or width * height > 16 * 1024 * 1024:
        raise ValueError("Invalid tile order or excessive surface size")
    return width // tile_size, height // tile_size, (1 if mode == "P" else 4)


def decode_tiles(raw, width, height, tile_size, mode, order):
    columns, rows, channels = tile_geometry(width, height, tile_size, mode, order)
    if len(raw) != width * height * channels:
        raise ValueError("Tile payload is truncated or has an unexplained suffix")
    if order == "linear":
        return Image.frombytes(mode, (width, height), raw)
    image = Image.new(mode, (width, height))
    size = tile_size * tile_size * channels
    for y in range(rows):
        for x in range(columns):
            index = x * rows + y if order == "columns" else y * columns + x
            tile = Image.frombytes(mode, (tile_size, tile_size), raw[index * size:(index + 1) * size])
            image.paste(tile, (x * tile_size, y * tile_size))
    return image


def encode_tiles(image, tile_size, order):
    width, height = image.size
    columns, rows, _ = tile_geometry(width, height, tile_size, image.mode, order)
    if order == "linear":
        return image.tobytes()
    coordinates = ((x, y) for x in range(columns) for y in range(rows)) if order == "columns" else (
        (x, y) for y in range(rows) for x in range(columns))
    return b"".join(image.crop((x * tile_size, y * tile_size,
                                (x + 1) * tile_size, (y + 1) * tile_size)).tobytes()
                    for x, y in coordinates)


def parse_asset(data, family, source):
    if len(data) != family["size_bytes"]:
        raise ValueError(f"Graphics source size differs: {source['iso_path']}")
    tile_size, order = family["tile_size"], family["storage_order"]
    pixel_start = family["pixel_start"]
    kind = family["format"]
    if kind == "descriptor-tiles8":
        descriptors = family["descriptors"]
        count = len(descriptors)
        pointers = struct.unpack_from(f"<{count}I", data)
        expected = tuple(count * 4 + i * 8 for i in range(count))
        if pointers != expected:
            raise ValueError("Descriptor pointer table differs from the adopted layout")
        actual = [list(struct.unpack_from("<4H", data, offset)) for offset in pointers]
        if actual != descriptors:
            raise ValueError("Descriptor palette, geometry or first-cell index changed")
        if any(data[count * 12:family["palette_start"]]):
            raise ValueError("Unexplained bytes between the descriptors and palettes")
        mode = "P"
    elif kind in ("surface-tiles8", "surface-tiles32"):
        descriptors = [[0, family["width_cells"], family["height_cells"], 0]]
        mode = "P" if kind == "surface-tiles8" else "RGBA"
    elif kind == "paged-linear8":
        descriptors = [[i, family["width"], family["height"], i] for i in range(family["page_count"])]
        mode = "P"
    else:
        raise ValueError("Unknown graphics representation")
    record = {"file_id": source["file_id"], "family_id": family["family_id"],
              "source": source, "surfaces": [], "layout": []}
    material = {}
    for index, (selector, columns, rows, first_cell) in enumerate(descriptors):
        width, height = (columns, rows) if kind == "paged-linear8" else (columns * tile_size, rows * tile_size)
        _, _, channels = tile_geometry(width, height, tile_size, mode, order)
        size = width * height * channels
        offset = pixel_start + (index * size if kind == "paged-linear8" else first_cell * tile_size * tile_size * channels)
        if offset < pixel_start or offset + size > len(data) - family["tail_bytes"]:
            raise ValueError("Graphics surface exceeds its adopted source region")
        raw = data[offset:offset + size]
        image = decode_tiles(raw, width, height, tile_size, mode, order)
        surface = {"asset_id": f"{source['file_id']}.image.{index:02d}",
                   "image_index": index, "file_offset": offset, "source_size": size,
                   "width": width, "height": height, "pixel_format": mode,
                   "tile_size": tile_size, "storage_order": order,
                   "source_region_sha256": sha(raw), "pixels_sha256": sha(image.tobytes()),
                   "preview_path": f"assets/{source['file_id']}/image-{index:02d}.png"}
        if mode == "P":
            palette_offset = family["palette_start"] + selector * family["palette_bytes"]
            if palette_offset + 1024 > pixel_start:
                raise ValueError("Selected palette exceeds its source prefix")
            palette = data[palette_offset:palette_offset + 1024]
            rgb = bytes(v for i in range(256) for v in palette[i * 4:i * 4 + 3])
            image.putpalette(rgb)
            surface.update(palette_offset=palette_offset, palette_selector=selector,
                           palette_rgba_sha256=sha(palette), preview_palette_rgb_sha256=sha(rgb))
        if encode_tiles(image, tile_size, order) != raw:
            raise ValueError("Surface unchanged reconstruction differs")
        record["surfaces"].append(surface)
        material[surface["preview_path"]] = image
    cursor = 0
    for surface in sorted(record["surfaces"], key=lambda r: r["file_offset"]):
        offset = surface["file_offset"]
        if offset < cursor:
            raise ValueError("Overlapping surfaces require an explicit sharing profile")
        if offset > cursor:
            add_protected(record, material, data, cursor, offset, "metadata")
        record["layout"].append({"kind": "surface", "file_offset": offset,
                                 "source_size": surface["source_size"], "asset_id": surface["asset_id"]})
        cursor = offset + surface["source_size"]
    if len(data) - cursor != family["tail_bytes"]:
        raise ValueError("Unexplained graphics bytes after the last surface")
    if cursor < len(data):
        add_protected(record, material, data, cursor, len(data), "unresolved-tail")
    return record, material


def add_protected(record, material, data, start, end, role):
    raw = data[start:end]
    relative = f"assets/{record['file_id']}/protected-{start:06x}.bin"
    record["layout"].append({"kind": "protected", "role": role, "file_offset": start,
                             "source_size": len(raw), "sha256": sha(raw), "path": relative})
    material[relative] = raw


def reconstruct_asset(record, output):
    surfaces = {s["asset_id"]: s for s in record["surfaces"]}
    if len(surfaces) != len(record["surfaces"]):
        raise ValueError("Duplicate physical graphics surface")
    result, seen = bytearray(), set()
    for region in record["layout"]:
        if region["file_offset"] != len(result):
            raise ValueError("Graphics byte layout has a gap or overlap")
        if region["kind"] == "protected":
            raw = (output / region["path"]).read_bytes()
            if len(raw) != region["source_size"] or sha(raw) != region["sha256"]:
                raise ValueError("Protected graphics metadata or tail changed")
        elif region["kind"] == "surface":
            surface = surfaces[region["asset_id"]]
            if surface["asset_id"] in seen:
                raise ValueError("Graphics surface written twice")
            with Image.open(output / surface["preview_path"]) as image:
                image.load()
                if image.mode != surface["pixel_format"] or image.size != (surface["width"], surface["height"]):
                    raise ValueError("Graphics PNG mode or dimensions changed")
                if sha(image.tobytes()) != surface["pixels_sha256"]:
                    raise ValueError("Original graphics pixels changed")
                if image.mode == "P" and sha(bytes(image.getpalette() or [])) != surface["preview_palette_rgb_sha256"]:
                    raise ValueError("Source-color preview palette changed")
                raw = encode_tiles(image, surface["tile_size"], surface["storage_order"])
            if sha(raw) != surface["source_region_sha256"] or len(raw) != region["source_size"]:
                raise ValueError("Graphics surface reconstruction differs")
            seen.add(surface["asset_id"])
        else:
            raise ValueError("Unknown graphics byte region")
        result.extend(raw)
    if seen != set(surfaces) or len(result) != record["source"]["size_bytes"] or sha(result) != record["source"]["sha256"]:
        raise ValueError("Whole graphics file unchanged reconstruction differs")
    return bytes(result)


def catalog_rows(records):
    rows = []
    for record in records:
        source = record["source"]
        common = {"file_id": record["file_id"], "family_id": record["family_id"],
                  "iso_path": source["iso_path"], "source_file_sha256": source["sha256"]}
        for s in record["surfaces"]:
            row = {k: s[k] for k in ("asset_id", "image_index", "file_offset", "source_size", "width", "height",
                                    "pixel_format", "tile_size", "storage_order", "source_region_sha256", "pixels_sha256", "preview_path")}
            row.update(common, kind="surface", palette_offset=s.get("palette_offset", ""))
            rows.append(row)
        for r in record["layout"]:
            if r["kind"] == "protected" and r["role"] == "unresolved-tail":
                row = {"asset_id": f"{record['file_id']}.tail.00", "kind": "unresolved-tail",
                       "file_offset": r["file_offset"], "source_size": r["source_size"],
                       "source_region_sha256": r["sha256"], **common}
                rows.append(row)
    return [{k: str(r.get(k, "")) for k in FIELDS if k not in AUTHORED} for r in rows]


def merge_reviews(path, rows, required=False):
    expected = {r["asset_id"]: r for r in rows}
    if len(expected) != len(rows):
        raise ValueError("Duplicate graphics catalog asset ID")
    old = {}
    if path.exists():
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            if reader.fieldnames != list(FIELDS):
                raise ValueError("Unexpected graphics catalog columns")
            for row in reader:
                key = row["asset_id"]
                if key not in expected or key in old or set(row) != set(FIELDS) or any(v is None for v in row.values()):
                    raise ValueError("Duplicate, unknown or malformed graphics catalog row")
                if any(row[k] != value for k, value in expected[key].items()):
                    raise ValueError(f"Protected graphics catalog field changed: {key}")
                if row["scope_state"] not in SCOPE_STATES or row["text_review_state"] not in REVIEW_STATES:
                    raise ValueError("Unknown graphics scope or text-review state")
                old[key] = row
        if set(old) != set(expected):
            raise ValueError("Graphics catalog rows were removed")
    elif required:
        raise ValueError("Missing graphics catalog")
    result = []
    for row in rows:
        authored = {"scope_state": "unresolved", "text_review_state": "unreviewed", "reviewed_text": "", "review_note": ""}
        if row["asset_id"] in old:
            authored = {k: old[row["asset_id"]][k] for k in AUTHORED}
        result.append({**row, **authored})
    return result


def source_records(source, spec, selected):
    baseline = verify(source, PROFILE)
    records = {f["family_id"]: [] for f in selected}
    with open_disc(source) as disc:
        buffer = io.BytesIO()
        disc.get_file_from_iso_fp(buffer, iso_path=spec["executable"]["iso_path"])
        data = buffer.getvalue()
        if len(data) != spec["executable"]["size_bytes"] or sha(data) != spec["executable"]["sha256"]:
            raise ValueError("Graphics consumers are not from the adopted executable")
        executable = Executable(data)
        for guard in spec["consumer_guards"]:
            offset = executable.offset(guard["virtual_address"], guard["size_bytes"])
            if sha(data[offset:offset + guard["size_bytes"]]) != guard["sha256"]:
                raise ValueError(f"Graphics consumer guard differs: {guard['purpose']}")
        table = spec["compiled_file_table"]
        compiled = {}
        for index in range(table["count"]):
            va = table["virtual_address"] + index * table["record_stride"]
            pointer = struct.unpack_from("<I", data, executable.offset(va))[0]
            offset = executable.offset(pointer, 1)
            end = data.index(b"\0", offset)
            name = data[offset:end].decode("ascii").replace("\\", "/")
            if name in compiled:
                raise ValueError("Duplicate compiled graphics filename")
            compiled[name] = index
        logical = {parent.rstrip("/") + "/" + name for parent, _, names in disc.walk(iso_path="/") for name in names}
        if set(compiled) != logical:
            raise ValueError("Compiled filename table differs from the ISO file population")
        for family in selected:
            paths = sorted(p for p in logical if re.fullmatch(family["iso_pattern"], p))
            if len(paths) != family["file_count"]:
                raise ValueError(f"Graphics family population changed: {family['family_id']}")
            for path in paths:
                location = extent(disc, path, baseline["size_bytes"])
                if location["size_bytes"] != family["size_bytes"]:
                    raise ValueError(f"Graphics family file size changed: {path}")
                buffer = io.BytesIO()
                disc.get_file_from_iso_fp(buffer, iso_path=path)
                raw = buffer.getvalue()
                index = compiled[path]
                identity = {"file_id": f"kof94.disc-file.{index:03d}", "compiled_index": index,
                            **location, "sha256": sha(raw)}
                record, material = parse_asset(raw, family, identity)
                records[family["family_id"]].append((record, material))
    return baseline, records


def write_atomic(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(raw)
    temporary.replace(path)


def write_material(output, material):
    for name, value in material.items():
        path = output / name
        if isinstance(value, Image.Image):
            stream = io.BytesIO()
            value.save(stream, format="PNG")
            write_atomic(path, stream.getvalue())
        else:
            write_atomic(path, value)


def contacts(output, records):
    surfaces = [s for r in records for s in r["surfaces"]]
    for batch in range(0, len(surfaces), 6):
        canvas = Image.new("RGB", (480, 320), (30, 30, 30))
        draw = ImageDraw.Draw(canvas)
        for index, surface in enumerate(surfaces[batch:batch + 6]):
            with Image.open(output / surface["preview_path"]) as original:
                image = original.convert("RGB")
                image.thumbnail((156, 136))
            x, y = index % 3 * 160, index // 3 * 160
            draw.text((x + 2, y + 2), surface["asset_id"].replace("kof94.disc-file.", ""), fill="white")
            canvas.paste(image, (x + 2, y + 20))
        stream = io.BytesIO()
        canvas.save(stream, format="PNG")
        write_atomic(output / f"contact-{batch // 6:03d}.png", stream.getvalue())


def family_checkpoint(command, output, family, baseline, items, spec, spec_path=SPEC):
    records = [record for record, _ in items]
    rows = merge_reviews(output / "catalog.csv", catalog_rows(records), required=command == "verify")
    manifest = {"schema_version": 1, "purpose": "unchanged-source-graphics-checkpoint",
                "source_image": baseline, "profile_id": spec["profile_id"], "profile_sha256": sha(Path(spec_path).read_bytes()),
                "family_id": family["family_id"], "files": records}
    if command == "verify":
        if json.loads((output / "source.json").read_text()) != manifest:
            raise ValueError("Graphics source manifest or protected metadata changed")
    else:
        for _, material in items:
            write_material(output, material)
    total = 0
    for record in records:
        reconstructed = reconstruct_asset(record, output)
        roundtrip = output / "roundtrip" / (record["source"]["iso_path"].rsplit("/", 1)[1].split(";")[0])
        if command == "verify":
            if roundtrip.read_bytes() != reconstructed:
                raise ValueError("Stored graphics round-trip artifact changed")
        else:
            write_atomic(roundtrip, reconstructed)
        total += len(reconstructed)
    report = {"schema_version": 1, "purpose": "static-source-graphics-checkpoint", "family_id": family["family_id"],
              "profile_sha256": manifest["profile_sha256"], "tool_sha256": sha(Path(__file__).read_bytes()),
              "file_count": len(records), "decoded_surfaces": sum(len(r["surfaces"]) for r in records),
              "unparsed_tail_records": sum(r["kind"] == "unresolved-tail" for r in rows),
              "unparsed_tail_bytes": sum(int(r["source_size"]) for r in rows if r["kind"] == "unresolved-tail"),
              "source_bytes_roundtripped": total, "source_roundtrip": "whole-file-byte-identical",
              "scope_states": dict(Counter(r["scope_state"] for r in rows)),
              "text_review_states": dict(Counter(r["text_review_state"] for r in rows)),
              "preview_policy": spec["preview_policy"], "claim_limit": spec["claim_limit"]}
    if command == "extract":
        stream = io.StringIO(newline="")
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        write_atomic(output / "catalog.csv", stream.getvalue().encode("utf-8-sig"))
        contacts(output, records)
        write_atomic(output / "source.json", json_bytes(manifest))
    write_atomic(output / "report.json", json_bytes(report))
    return {k: report[k] for k in ("family_id", "file_count", "decoded_surfaces", "unparsed_tail_records", "source_bytes_roundtripped", "source_roundtrip")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("extract", "verify"))
    parser.add_argument("--iso", type=Path, required=True)
    parser.add_argument("--family", action="append", required=True, help="Repeat to select independent small checkpoints")
    parser.add_argument("--profile", type=Path, default=SPEC)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "work/scope/graphics")
    args = parser.parse_args()
    try:
        spec_path = args.profile.resolve()
        spec = load_spec(spec_path)
        families = {f["family_id"]: f for f in spec["families"]}
        if len(set(args.family)) != len(args.family) or any(f not in families for f in args.family):
            raise ValueError("Duplicate or unknown graphics family")
        source, output = args.iso.resolve(), args.output_dir.resolve()
        if not output.is_relative_to(ROOT / "work") or output.is_relative_to(ROOT / "work/extracted"):
            raise ValueError("Derived graphics must remain under work/, outside source caches")
        before = source.stat()
        selected = [families[f] for f in args.family]
        baseline, records = source_records(source, spec, selected)
        results = []
        for family in selected:
            result = family_checkpoint(args.command, output / family["family_id"], family,
                                       baseline, records[family["family_id"]], spec, spec_path)
            results.append(result)
        after = source.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise ValueError("Source changed while graphics evidence was generated")
        for result in results:
            print(json.dumps(result, ensure_ascii=False), flush=True)
    except (ValueError, KeyError, OSError, struct.error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
