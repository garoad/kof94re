#!/usr/bin/env python3
"""Measure identified Hangul font candidates without changing any game asset.

The full Unicode banks are coverage references, not runtime atlases. Original
Latin/punctuation in previews comes from NEW_MESS; SK_PV mixed output still
requires its own original provider and runtime palette verification.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import fontTools
from fontTools.ttLib import TTFont
import PIL
from PIL import Image, ImageDraw, ImageFont, features

from grc import decompress


ROOT = Path(__file__).resolve().parents[1]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def raster(font, profile, character):
    w, h = profile["cell_width"], profile["cell_height"]
    mask = Image.new("L", (w * 3, h * 3))
    ImageDraw.Draw(mask).text((w + profile["x_origin"], h + profile["baseline_y"]),
                             character, font=font, fill=255, anchor="ls")
    bounds = mask.getbbox()
    clipping = bool(bounds and not (w <= bounds[0] < bounds[2] <= w * 2 and
                                   h <= bounds[1] < bounds[3] <= h * 2))
    crop = mask.crop((w, h, w * 2, h * 2))
    binary = bytes(int(value >= profile["threshold"]) for value in crop.tobytes())
    packed = bytes(binary[i] | (binary[i + 1] << 4) for i in range(0, len(binary), 2))
    # Independent order: visit every pixel by its packed byte and nibble offset.
    decoded = bytes((packed[i // 2] >> ((i % 2) * 4)) & 15 for i in range(w * h))
    if decoded != binary:
        raise ValueError("Low-nibble-first reference cell round trip failed")
    gray_bbox = [bounds[0] - w, bounds[1] - h, bounds[2] - w, bounds[3] - h] if bounds else None
    final_bbox = Image.frombytes("L", (w, h), binary).getbbox()
    return packed, {"clipping": clipping, "gray_bbox": gray_bbox,
                    "binary_bbox": list(final_bbox) if final_bbox else None,
                    "ink_pixels": sum(binary), "cell_sha256": sha(packed)}


def cell_image(data, width, height):
    pixels = bytes(255 if ((data[i // 2] >> ((i % 2) * 4)) & 15) else 0
                   for i in range(width * height))
    return Image.frombytes("L", (width, height), pixels)


def original_preview_provider(path):
    expected = json.loads((ROOT / "config/body-poc.json").read_text())["font_asset"]
    stored = path.read_bytes()
    if sha(stored) != expected["sha256"]:
        raise ValueError("Preview original NEW_MESS stored identity differs")
    data = decompress(stored, limit=expected["decoded_bytes"]).data
    if sha(data) != expected["decoded_sha256"]:
        raise ValueError("Preview original NEW_MESS decoded identity differs")
    # Explicit original cells; this is a preview mapping, not a new encoder.
    glyphs = {str(i): 0x343 + i for i in range(10)}
    glyphs.update({chr(ord("A") + i): 0x34D + i for i in range(26)})
    glyphs.update({",": 0x74, "!": 0x77, "?": 0x76})
    return data, glyphs


def preview(spec, profile, bank, original, glyphs, directory):
    w, h = profile["cell_width"], profile["cell_height"]
    rows = spec["preview"]["rows"]
    panel = Image.new("RGB", (max(len(row["text"]) for row in rows) * w + 16,
                              len(rows) * (h + 12) + 16), tuple(spec["preview"]["background_rgb"]))
    foreground = tuple(spec["preview"]["foreground_rgb"])
    for row_index, row in enumerate(rows):
        for column, ch in enumerate(row["text"]):
            if ch == " ":
                continue
            if 0xAC00 <= ord(ch) <= 0xD7A3:
                offset = (ord(ch) - 0xAC00) * w * h // 2
                mask = cell_image(bank[offset:offset + w * h // 2], w, h)
            elif ch in glyphs:
                offset = glyphs[ch] * 512
                mask = cell_image(original[offset:offset + 512], 32, 32)
                if w != 32:
                    # Explicit static comparison only; SK_PV never uses this transform.
                    mask = mask.resize((w, h), Image.Resampling.NEAREST)
            else:
                raise ValueError(f"No declared original preview glyph for {ch!r}")
            panel.paste(foreground, (8 + column * w, 8 + row_index * (h + 12)), mask)
    native = directory / "samples-native.png"
    doubled = directory / "samples-2x.png"
    panel.save(native)
    panel.resize((panel.width * 2, panel.height * 2), Image.Resampling.NEAREST).save(doubled)
    return [{"path": str(path.relative_to(ROOT)), "width": Image.open(path).width,
             "height": Image.open(path).height, "size_bytes": path.stat().st_size,
             "sha256": sha(path.read_bytes())} for path in (native, doubled)]


def run(spec_path, font_path, original_path, output):
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    if spec["purpose"] != "static-font-design-and-reference-rasterization" or spec["release_eligible"]:
        raise ValueError("This tool accepts only the non-release static design policy")
    if output.exists():
        raise ValueError("Use a new output folder; previous evidence must remain immutable")
    font_data = font_path.read_bytes()
    wanted = spec["source_font"]
    if len(font_data) != wanted["size_bytes"] or sha(font_data) != wanted["sha256"]:
        raise ValueError("Source font identity differs")
    versions = {"Pillow": PIL.__version__, "FreeType": features.version_module("freetype2"),
                "fontTools": fontTools.__version__, "layout_engine": "BASIC", "anchor": "ls"}
    if versions != spec["toolchain"]:
        raise ValueError(f"Rasterizer versions differ from pinned inputs: {versions}")
    first, last = spec["repertoire"]["reference_first"], spec["repertoire"]["reference_last"]
    if (first, last, spec["repertoire"]["reference_count"]) != (0xAC00, 0xD7A3, 11172):
        raise ValueError("Reference repertoire must be the complete modern Hangul range")
    with TTFont(font_path) as table:
        cmap = table.getBestCmap()
    missing = [f"U+{code:04X}" for code in range(first, last + 1) if code not in cmap]
    if missing:
        raise ValueError(f"Source font is missing {len(missing)} Hangul glyphs: {missing[:20]}")
    original, glyphs = original_preview_provider(original_path)
    output.mkdir(parents=True)
    profiles = []
    for profile in spec["profiles"]:
        w, h = profile["cell_width"], profile["cell_height"]
        if (w, h) not in ((32, 32), (24, 24)) or (profile["foreground_index"], profile["background_index"]) != (1, 0):
            raise ValueError("Unexpected consumer geometry or candidate index policy")
        if not 0 < profile["threshold"] <= 255:
            raise ValueError("A zero threshold incorrectly fills background pixels")
        directory = output / profile["id"]
        directory.mkdir()
        font = ImageFont.truetype(str(font_path), profile["pixel_size"], layout_engine=ImageFont.Layout.BASIC)
        bank = bytearray()
        clipped, empty = [], []
        extent = [w, h, 0, 0]
        ink_min, ink_max = w * h, 0
        with (directory / "glyph-metrics.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["unicode", "character", "bank_index", "ink_pixels", "gray_bbox", "binary_bbox", "clipping", "cell_sha256"])
            for code in range(first, last + 1):
                packed, metric = raster(font, profile, chr(code))
                bank.extend(packed)
                if metric["clipping"]:
                    clipped.append({"unicode": f"U+{code:04X}", "gray_bbox": metric["gray_bbox"]})
                if not metric["ink_pixels"]:
                    empty.append(f"U+{code:04X}")
                box = metric["gray_bbox"]
                if box:
                    extent = [min(extent[0], box[0]), min(extent[1], box[1]), max(extent[2], box[2]), max(extent[3], box[3])]
                ink_min, ink_max = min(ink_min, metric["ink_pixels"]), max(ink_max, metric["ink_pixels"])
                writer.writerow([f"U+{code:04X}", chr(code), code - first, metric["ink_pixels"],
                                 json.dumps(box), json.dumps(metric["binary_bbox"]), metric["clipping"], metric["cell_sha256"]])
        bank_path = directory / "hangul-reference.4bpp"
        bank_path.write_bytes(bank)
        if len(bank) != 11172 * w * h // 2:
            raise ValueError("Reference bank length differs")
        record = {"profile": profile, "glyph_count": 11172, "bytes_per_glyph": w * h // 2,
                  "bank_bytes": len(bank), "bank_sha256": sha(bank), "source_missing_count": len(missing),
                  "empty_count": len(empty), "clipped_count": len(clipped), "empty": empty, "clipped": clipped,
                  "all_gray_ink_bbox": extent, "ink_pixel_range": [ink_min, ink_max],
                  "independently_decoded_cells": 11172, "geometry_pass": not clipped and not empty,
                  "runtime_status": "not-implemented-or-tested",
                  "samples": preview(spec, profile, bank, original, glyphs, directory)}
        write_json(directory / "report.json", record)
        profiles.append(record)
        print(json.dumps({"profile": profile["id"], "glyphs": 11172, "clipped": len(clipped), "empty": len(empty), "bank_bytes": len(bank)}, ensure_ascii=False), flush=True)
    report = {"design_id": spec["design_id"], "spec_sha256": sha(spec_path.read_bytes()),
              "source_font_sha256": sha(font_data), "toolchain": versions, "profiles": profiles,
              "preview_rows": spec["preview"]["rows"], "preview_original_provider_cells": glyphs,
              "preview_original_decoded_sha256": sha(original),
              "claim_limit": "Static coverage, geometry and reference packing; runtime mapping, palette, lifetime and readability remain unverified."}
    chosen = spec["proposed_profiles"]
    selected = [record for record in profiles if chosen.get(record["profile"]["consumer"]) == record["profile"]["id"]]
    if len(selected) != 2 or {record["profile"]["consumer"] for record in selected} != {"NEW_MESS", "SK_PV"}:
        raise ValueError("Every proposed consumer must have exactly one identified rendering profile")
    report["proposed_profiles_geometry_pass"] = all(record["geometry_pass"] for record in selected)
    write_json(output / "report.json", report)
    if not report["proposed_profiles_geometry_pass"]:
        raise ValueError("A proposed rendering profile has empty or clipped required glyphs; see report.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, default=ROOT / "config/body-font-design.json")
    parser.add_argument("--font", type=Path, default=ROOT / "work/reference/NotoSansKR-Bold.otf")
    parser.add_argument("--original-new-mess", type=Path, default=ROOT / "work/extracted/DATA/BG/NEW_MESS.GRC")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        run(args.spec.resolve(), args.font.resolve(), args.original_new_mess.resolve(), args.out.resolve())
    except (OSError, ValueError, KeyError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
