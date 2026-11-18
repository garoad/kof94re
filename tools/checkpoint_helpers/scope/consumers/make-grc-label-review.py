#!/usr/bin/env python3
"""Create shape-only contacts from original indexed MENU_S2 source blocks."""

import hashlib
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import grc_label_catalog as labels

OUTPUT = ROOT / "work/scope/grc-labels"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def build():
    blocks = json.loads((OUTPUT / "blocks.json").read_text())
    sequences = json.loads((OUTPUT / "sequences.json").read_text())
    masks, observations = {}, []
    for block in blocks:
        with Image.open(OUTPUT / block["preview_path"]) as source:
            if source.mode != "P" or sha(source.tobytes()) != block["pixels_sha256"]:
                raise ValueError("Source block differs before shape review")
            pixels = source.tobytes()
            mask = Image.frombytes("L", source.size, bytes(255 if value else 0 for value in pixels))
            masks[block["block_id"]] = mask
            observations.append({"block_id": block["block_id"], "source_pixels_sha256": sha(pixels),
                                 "mask_pixels_sha256": sha(mask.tobytes()),
                                 "source_nonzero_pixels": sum(bool(value) for value in pixels),
                                 "original_rgb_all_black": source.convert("RGB").getbbox() is None})
    material = {}
    font = ImageFont.load_default(size=10)
    glyphs = [b for b in blocks if b["role"] == "observed-name-byte-glyph"]
    glyph_contact = Image.new("L", (13 * 44, 2 * 84))
    draw = ImageDraw.Draw(glyph_contact)
    for position, block in enumerate(glyphs):
        x, y = position % 13 * 44, position // 13 * 84
        code = block["source_code"]
        draw.text((x + 2, y), f"{code:02X} {chr(code)}", fill=255, font=font)
        glyph_contact.paste(masks[block["block_id"]].resize((32, 64), Image.Resampling.NEAREST), (x + 4, y + 16))
    material["review/name-glyph-index-masks.png"] = glyph_contact
    rectangles = [b for b in blocks if b["role"] != "observed-name-byte-glyph"]
    rectangle_contact = Image.new("L", (520, len(rectangles) * 84))
    draw = ImageDraw.Draw(rectangle_contact)
    for position, block in enumerate(rectangles):
        y = position * 84
        draw.text((4, y), f"{block['block_id'].rsplit('.', 1)[-1]}  cell {block['first_cell']}  {block['width']}x{block['height']}", fill=255, font=font)
        rectangle_contact.paste(masks[block["block_id"]].resize((block["width"] * 2, block["height"] * 2), Image.Resampling.NEAREST), (4, y + 16))
    material["review/rectangle-index-masks.png"] = rectangle_contact
    name_masks = []
    for page in range(2):
        page_contact = Image.new("L", (384, 13 * 48))
        draw = ImageDraw.Draw(page_contact)
        for row, binding in enumerate(sequences["renderer_bindings"][page * 13:(page + 1) * 13]):
            index = page * 13 + row
            assembled = Image.new("L", (336, 32))
            x = 0
            for item in binding["placements"]:
                if item["source_block_id"] is not None:
                    assembled.paste(masks[item["source_block_id"]], (x, 0))
                x += item["advance"]
            if x != 336:
                raise ValueError("Padded name advance changed")
            draw.text((2, row * 48), f"{index:02d}", fill=255, font=font)
            page_contact.paste(assembled, (32, row * 48 + 12))
            name_masks.append({"sequence_id": binding["sequence_id"], "pixels_sha256": sha(assembled.tobytes()),
                               "source_block_ids": [p["source_block_id"] for p in binding["placements"]
                                                    if p["source_block_id"] is not None]})
        material[f"review/name-index-mask-page-{page + 1:02d}.png"] = page_contact
    source = json.loads((OUTPUT / "source.json").read_text())["files"][0]
    with Image.open(OUTPUT / source["surfaces"][0]["preview_path"]) as atlas:
        mask = Image.frombytes("L", atlas.size, bytes(255 if value else 0 for value in atlas.tobytes()))
        material["review/menu-s2-discovery-index-mask.png"] = mask.resize((512, 1024), Image.Resampling.NEAREST)
    record = {"schema_version": 1, "purpose": "source-index-mask-review-aid",
              "source_manifest_sha256": sha((OUTPUT / "source.json").read_bytes()),
              "source_blocks_sha256": sha((OUTPUT / "blocks.json").read_bytes()),
              "source_sequences_sha256": sha((OUTPUT / "sequences.json").read_bytes()),
              "tool_path": str(Path(__file__).relative_to(ROOT)), "tool_sha256": sha(Path(__file__).read_bytes()),
              "transform": "Index 0 becomes black; every nonzero index becomes white. Nearest-neighbor scale 2 for atlas/glyph/rectangle contacts; name assemblies retain source geometry and 16-pixel spaces.",
              "contacts": {path: {"mode": im.mode, "size": list(im.size), "pixels_sha256": sha(im.tobytes())}
                           for path, im in material.items()},
              "blocks": observations, "name_assemblies": name_masks,
              "claim_limit": "Source glyph/shape review and synthetic name composition only. Original indices, palettes, RGB previews and previous OCR are unchanged. No GS output, CLUT ordering, final alpha/colors or normal-play verification."}
    return material, record


def main():
    material, record = build()
    labels.aux.verify_material(OUTPUT, {k: v for k, v in material.items() if (OUTPUT / k).exists()})
    labels.aux.graphics.write_material(OUTPUT, {k: v for k, v in material.items() if not (OUTPUT / k).exists()})
    path = OUTPUT / "review/index-mask-source.json"
    raw = labels.aux.graphics.json_bytes(record)
    if path.exists() and path.read_bytes() != raw:
        raise ValueError("Review provenance baseline differs")
    if not path.exists():
        labels.aux.graphics.write_atomic(path, raw)
    print(json.dumps({"contacts": len(material), "blocks": len(record["blocks"]),
                      "name_assemblies": len(record["name_assemblies"]), "record": str(path.relative_to(ROOT))}))


if __name__ == "__main__":
    main()
