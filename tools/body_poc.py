"""Plan the bounded SLPS-25448 victory-text PoC; never write the source disc.

The selected record uses big-endian u16 codes, 000D newline and FFFF end.
Its temporary glyph codes directly select 32x32, low-nibble-first 4bpp cells.
The mapping is intentionally ineligible for a release until other uses are
enumerated. Exact revision, source bytes and protected cells are mandatory.
"""

import hashlib
import io
import json
from pathlib import Path
import struct

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

from disc import ROOT, extent, open_disc
from grc import compress, decompress


BODY_SPEC = ROOT / "config/body-poc.json"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_asset(source, asset):
    with open_disc(source) as disc:
        location = extent(disc, asset["iso_path"], source.stat().st_size)
        if any(location[key] != asset[key] for key in ("offset_bytes", "size_bytes")):
            raise ValueError("Body asset coordinates differ from the supported revision")
        stored = io.BytesIO()
        udf = io.BytesIO()
        disc.get_file_from_iso_fp(stored, iso_path=asset["iso_path"])
        disc.get_file_from_iso_fp(udf, udf_path=asset["udf_path"])
        if stored.getvalue() != udf.getvalue():
            raise ValueError("The two filesystems expose different body assets")
    data = stored.getvalue()
    if sha(data) != asset["sha256"]:
        raise ValueError("Body asset source identity differs")
    return data


def derive_mapping(spec):
    message = spec["message"]
    lines = message["target_lines"]
    if message["status"] != "poc-candidate" or not lines or any(not isinstance(s, str) or not s or "\n" in s or "\r" in s for s in lines):
        raise ValueError("Only explicit, nonempty PoC lines are supported")
    if [len(s) for s in lines] != message["source_code_units_per_line"]:
        raise ValueError("The PoC must preserve each line's consumed code-unit count")
    characters = list(dict.fromkeys("".join(lines)))
    low, high = spec["temporary_mapping"]["allowed_slot_range"]
    if not 2 <= low < high <= 0x200:
        raise ValueError("Temporary codes exceed the proven direct-glyph branch")
    if low <= 13 < high:
        raise ValueError("A temporary glyph range collides with the newline control")
    if len(characters) > high - low:
        raise ValueError("The bounded temporary glyph range is exhausted")
    if any(c.isspace() and c != " " for c in characters):
        raise ValueError("Only the declared ordinary space may rasterize empty")
    return {character: low + index for index, character in enumerate(characters)}


def encode_message(spec, mapping):
    message = spec["message"]
    if message["code_unit_bytes"] != 2 or message["byte_order"] != "big" or message["newline_code"] != 13 or message["terminator_code"] != 0xFFFF:
        raise ValueError("Unsupported victory-message parser specification")
    original = bytes.fromhex(message["source_hex"])
    if sha(original) != message["source_sha256"]:
        raise ValueError("The preserved source record identity differs")
    cursor = 0
    output = bytearray()
    for index, (line, count) in enumerate(zip(message["target_lines"], message["source_code_units_per_line"], strict=True)):
        if len(line) != count:
            raise ValueError("A line changes the original layout-control position")
        source_codes = struct.unpack(f">{count}H", original[cursor:cursor + count * 2])
        if any(code in (13, 0xFFFE, 0xFFFF) for code in source_codes):
            raise ValueError("The editable span contains a parser control")
        for character in line:
            if character not in mapping:
                raise ValueError(f"Unmapped body character: {character}")
            code = mapping[character]
            if not 2 <= code < 0x200 or code == 13:
                raise ValueError("A character cannot use a control or unproven glyph code")
            output.extend(struct.pack(">H", code))
        cursor += count * 2
        control = 13 if index + 1 < len(message["target_lines"]) else 0xFFFF
        if original[cursor:cursor + 2] != struct.pack(">H", control):
            raise ValueError("The expected source newline or terminator differs")
        output.extend(original[cursor:cursor + 2])
        cursor += 2
    if cursor != len(original) or len(output) != len(original):
        raise ValueError("The text record boundary changed")
    if len(set(mapping.values())) != len(mapping):
        raise ValueError("Two target characters share a temporary glyph code")
    return bytes(output)


def render_atlas(original, spec, mapping, font_path):
    asset = spec["font_asset"]
    rendering = spec["rendering"]
    if (asset["cell_width"], asset["cell_height"], asset["bytes_per_cell"], asset["cell_count"], asset["palette_bytes"]) != (32, 32, 512, 1024, 0):
        raise ValueError("Unsupported NEW_MESS atlas geometry")
    if asset["pixel_format"] != "sequential-cells-linear-4bpp-low-nibble-first" or len(original) != 524288:
        raise ValueError("Unsupported NEW_MESS pixel representation")
    if (rendering["cell_width"], rendering["cell_height"], rendering["foreground_index"], rendering["background_index"]) != (32, 32, 1, 0):
        raise ValueError("The glyphs must retain the established binary palette indices")
    with TTFont(font_path) as table:
        cmap = table.getBestCmap()
    missing = sorted(c for c in mapping if c != " " and ord(c) not in cmap)
    if missing:
        raise ValueError(f"Missing source font glyphs: {missing}")
    font = ImageFont.truetype(str(font_path), rendering["pixel_size"], layout_engine=ImageFont.Layout.BASIC)
    modified = bytearray(original)
    records = []
    low, high = spec["temporary_mapping"]["allowed_slot_range"]
    for character, code in mapping.items():
        if not low <= code < high:
            raise ValueError("A font writer exceeds the temporary glyph range")
        offset = code * 512
        if sha(original[offset:offset + 512]) != spec["temporary_mapping"]["source_cell_sha256"]:
            raise ValueError("A reassigned cell differs from the identified placeholder")
        mask = Image.new("L", (96, 96))
        baseline = rendering["baseline_y"] + rendering["punctuation_baseline_adjustments"].get(character, 0)
        ImageDraw.Draw(mask).text((32 + rendering["x_origin"], 32 + baseline), character,
                                 font=font, fill=255, anchor="ls")
        box = mask.getbbox()
        if box and not (32 <= box[0] < box[2] <= 64 and 32 <= box[1] < box[3] <= 64):
            raise ValueError(f"Required glyph ink clips its 32x32 cell: {character}")
        pixels = bytes(int(value >= rendering["threshold"]) for value in mask.crop((32, 32, 64, 64)).tobytes())
        ink = sum(pixels)
        if (character == " " and ink) or (character != " " and not ink):
            raise ValueError(f"Required glyph has unexpected empty/nonempty output: {character}")
        packed = bytes(pixels[i] | (pixels[i + 1] << 4) for i in range(0, 1024, 2))
        if bytes(v for byte in packed for v in (byte & 15, byte >> 4)) != pixels:
            raise ValueError("The unchanged cell packing round trip failed")
        modified[offset:offset + 512] = packed
        records.append({"character": character, "code": code, "glyph_id": code,
                        "source_code_hex": struct.pack(">H", code).hex(), "cell_offset_bytes": offset,
                        "source_cell_sha256": sha(original[offset:offset + 512]),
                        "final_cell_sha256": sha(packed), "ink_pixels": ink,
                        "ink_bbox": [value - 32 for value in box] if box else None})
    allowed = set(mapping.values())
    for cell in range(1024):
        start = cell * 512
        if cell not in allowed and modified[start:start + 512] != original[start:start + 512]:
            raise ValueError("A protected font cell changed")
    return bytes(modified), {"mapping": records, "modified_cells": len(allowed),
                             "protected_cells_verified": 1024 - len(allowed),
                             "protected_bytes_verified": len(original) - len(allowed) * 512,
                             "changed_decoded_bytes": sum(a != b for a, b in zip(original, modified))}


def cell_image(atlas, glyph):
    data = atlas[glyph * 512:(glyph + 1) * 512]
    return Image.frombytes("L", (32, 32), bytes(value * 255 for byte in data for value in (byte & 15, byte >> 4)))


def prepare_body(source, font_path, output_dir):
    spec = json.loads(BODY_SPEC.read_text(encoding="utf-8"))
    if spec["schema_version"] != 1 or spec["input_policy"] != "development-poc-only" or spec["release_eligible"] is not False:
        raise ValueError("The body component must use the non-release PoC policy")
    stored = read_asset(source, spec["font_asset"])
    executable = read_asset(source, spec["executable"])
    original = decompress(stored, limit=spec["font_asset"]["decoded_bytes"]).data
    if len(original) != spec["font_asset"]["decoded_bytes"] or sha(original) != spec["font_asset"]["decoded_sha256"]:
        raise ValueError("The decoded body font identity differs")
    # The old stream is independently connected to target-produced EE bytes.
    unchanged = compress(original)
    if decompress(unchanged, limit=len(original)).data != original:
        raise ValueError("Unchanged NEW_MESS compression round trip failed")
    message = spec["message"]
    delta = spec["executable"]["virtual_to_file_delta"]
    offset = message["virtual_address"] - delta
    source_message = bytes.fromhex(message["source_hex"])
    if offset < 0 or executable[offset:offset + len(source_message)] != source_message:
        raise ValueError("The executable does not contain the identified text record")
    pointer_offset = message["pointer_reference_address"] - delta
    if executable[pointer_offset:pointer_offset + 4] != struct.pack("<I", message["virtual_address"]):
        raise ValueError("The identified message pointer differs")
    mapping = derive_mapping(spec)
    new_message = encode_message(spec, mapping)
    modified, pixel_report = render_atlas(original, spec, mapping, font_path)
    stream = compress(modified)
    if len(stream) > len(stored):
        raise ValueError(f"The body font exceeds its original extent: {len(stream)} > {len(stored)}")
    replacement = stream + stored[len(stream):]
    decoded = decompress(replacement, limit=len(modified), trailing=True)
    if decoded.data != modified or decoded.consumed != len(stream):
        raise ValueError("The final body font has different output or termination")
    elf_result = bytearray(executable)
    elf_result[offset:offset + len(new_message)] = new_message
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "body-original.decoded.bin").write_bytes(original)
    (output_dir / "body-hangul.decoded.bin").write_bytes(modified)
    (output_dir / "NEW_MESS.GRC").write_bytes(replacement)
    (output_dir / "body-message-original.bin").write_bytes(source_message)
    (output_dir / "body-message-hangul.bin").write_bytes(new_message)
    panel = Image.new("L", (32 * max(map(len, message["target_lines"])), 64))
    for row, line in enumerate(message["target_lines"]):
        for column, character in enumerate(line):
            panel.paste(cell_image(modified, mapping[character]), (column * 32, row * 32))
    panel.save(output_dir / "body-hangul-preview.png")
    charmap = {"schema_version": 1, "input_policy": "development-poc-only", "release_eligible": False,
               "message_id": message["id"], "source_lines": message["source_lines"],
               "target_lines": message["target_lines"], "mapping": pixel_report["mapping"],
               "collision_status": spec["temporary_mapping"]["collision_status"]}
    (output_dir / "body-charmap.json").write_text(json.dumps(charmap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    font_asset = spec["font_asset"]
    iso_message_offset = spec["executable"]["offset_bytes"] + offset
    writes = [
        {"writer": "victory-font", "purpose": "Replace only the temporary Hangul cells in the existing NEW_MESS stream",
         "offset": font_asset["offset_bytes"], "allowed_start": font_asset["offset_bytes"],
         "allowed_end": font_asset["offset_bytes"] + len(stored), "expected_sha256": sha(stored), "data": replacement},
        {"writer": "victory-message", "purpose": "Replace Lucky's 25 character codes; preserve newline and end at their original positions",
         "offset": iso_message_offset, "allowed_start": iso_message_offset,
         "allowed_end": iso_message_offset + len(source_message), "expected_sha256": sha(source_message), "data": new_message}
    ]
    report = {"spec_sha256": sha(BODY_SPEC.read_bytes()), "font_asset": {
                  "stored_bytes": len(replacement), "compressed_stream_bytes": len(stream),
                  "unchanged_recompression_bytes": len(unchanged), "decoded_bytes": len(modified),
                  "decoded_sha256": sha(modified), "runtime_address": font_asset["runtime_address"]},
              "message": {"id": message["id"], "virtual_address": message["virtual_address"],
                          "file_offset": offset, "iso_offset": iso_message_offset,
                          "size_bytes": len(new_message), "sha256": sha(new_message),
                          "source_lines": message["source_lines"], "target_lines": message["target_lines"],
                          "code_units_per_line": message["source_code_units_per_line"],
                          "source_hex": message["source_hex"], "target_hex": new_message.hex(),
                          "pointer_preserved": True, "controls_preserved": True},
              "pixel_checks": pixel_report, "executable_final_sha256": sha(elf_result),
              "claim_limit": spec["claim_limit"]}
    readbacks = [(font_asset, replacement), (spec["executable"], bytes(elf_result))]
    return spec, writes, report, readbacks
