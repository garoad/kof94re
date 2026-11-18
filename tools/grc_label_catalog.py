#!/usr/bin/env python3
"""Preserve MENU_S2 name-byte inputs and the inspected adjacent UI rectangles."""

import argparse
from collections import Counter
import json
import io
from pathlib import Path
import struct
import sys

import grc_aux_catalog as aux
import grc_ui_catalog as ui
from disc import ROOT
from ee_probe import Executable

SPEC = ROOT / "config/graphics-grc-label-catalog.json"
HELPER = 0x36C650


def selector(code):
    if type(code) is not int or not 0 <= code <= 255:
        raise ValueError("Unknown label byte selector")
    if code == 0x20:
        return {"first_cell": None, "advance": 16}
    if code == 0x21:
        cell = 74
    elif code == 0x2E:
        cell = 75
    elif 0x41 <= code <= 0x50:
        cell = code - 0x21
    elif 0x51 <= code <= 0x5A:
        cell = code - 0x11
    elif 0x30 <= code <= 0x39:
        cell = code - 0x30
    else:
        cell = code
    return {"first_cell": cell, "advance": 16}


def consume_sequence(data):
    # The adjacent helpers share the first-byte/next-zero boundary, not a codebook.
    parsed = ui.consume_sequence(data, 16)
    parsed["selectors"] = [selector(code) for code in parsed["codes"]]
    return parsed


def placements(codes, x, y):
    result = []
    for code in codes:
        selected = selector(code)
        result.append({"source_code": code, "x": x & 0xFFFF, "y": y & 0xFFFF,
                       **selected})
        x = (x + selected["advance"]) & 0xFFFF
    return result


def load_spec(path=SPEC):
    spec = json.loads(Path(path).read_text())
    if (spec["schema_version"] != 1 or spec["purpose"] != "analysis-grc-label-source-catalog"
            or spec["analysis_only"] is not True or spec["family_id"] != "grc-label"
            or spec["source_profile"] != "config/source-profile.json"):
        raise ValueError("Unknown label-UI analysis profile")
    previous = ui.load_spec()
    if (spec["entries"] != [previous["entries"][1]]
            or spec["executable"] != previous["executable"]
            or spec["compiled_file_table"] != previous["compiled_file_table"]):
        raise ValueError("MENU_S2 source identity changed")
    table = spec["sequence_table"]
    if (table["virtual_address"], table["entries"], table["slot_stride"],
            table["field_bytes_before_terminator"], table["index_slot_va"],
            table["index_to_character_table_va"]) != (0x4ACC10, 26, 22, 21, 0xB2F510, 0x436C40):
        raise ValueError("Name-table inspection boundary changed")
    call = spec["label_call"]
    if (call["call_va"], call["helper_va"], call["source_base_va"], call["x"], call["y"],
            call["style"], call["source_file_id"], call["observed_pre_call_mode_skip_values"]) != (
                0x2156A8, HELPER, 0x1C86300, 312, 56, 0xFFF2, "kof94.disc-file.387", [1, 2, 13]):
        raise ValueError("Inspected label call changed")
    expected_frame = {"coordinate_window_va": 0x436BF0, "coordinate_window_size": 0x44,
                      "slot_rows_va": 0x436C00, "slot_rows": 4, "slot_row_stride": 6,
                      "dispatch_va": 0x4ACE50, "dispatch_rows": 6,
                      "choice_slot_va": 0x1523400, "choice_unsigned_guard": 6}
    if spec["frame_tables"] != expected_frame:
        raise ValueError("Frame-table inspection boundary changed")
    blocks = spec["blocks"]
    if len(blocks) != 40 or len({b["block_id"] for b in blocks}) != 40:
        raise ValueError("Inspected label-block population changed")
    glyphs = [b for b in blocks if b["role"] == "observed-name-byte-glyph"]
    if len(glyphs) != 26 or len({b["source_code"] for b in glyphs}) != 26:
        raise ValueError("Inspected name-glyph population changed")
    for block in blocks:
        if block["file_id"] != "kof94.disc-file.387":
            raise ValueError("Label block has a different source")
        aux.block_cells(block)
        if block["role"] == "observed-name-byte-glyph" and (
                block["helper_va"] != HELPER or (block["width"], block["height"]) != (16, 32)
                or selector(block["source_code"])["first_cell"] != block["first_cell"]):
            raise ValueError("Name glyph differs from the inspected selector")
    callers = spec["direct_builder_calls"]
    if len(callers) != 13 or len({c["call_va"] for c in callers}) != 13:
        raise ValueError("Inspected direct rectangle-call population changed")
    identifiers = {b["block_id"] for b in blocks}
    for caller in callers:
        if (caller["helper_va"] != 0x36C260 or caller["source_base_va"] != 0x1C86300
                or not caller["source_block_ids"] or not set(caller["source_block_ids"]) <= identifiers):
            raise ValueError("Rectangle binding has an unknown source")
    return spec


def elf_tables(executable, spec):
    def read(va, size):
        offset = executable.offset(va, size)
        return executable.data[offset:offset + size]

    table, call = spec["sequence_table"], spec["label_call"]
    raw = read(table["virtual_address"], table["entries"] * table["slot_stride"])
    character_ids = read(table["index_to_character_table_va"], table["entries"])
    if list(character_ids) != [*range(24), 25, 30]:
        raise ValueError("Name-index/character-id mapping changed")
    glyphs = {b["source_code"]: b for b in spec["blocks"] if b["role"] == "observed-name-byte-glyph"}
    sequences, bindings, used = [], [], set()
    for index in range(table["entries"]):
        start = index * table["slot_stride"]
        slot = raw[start:start + table["slot_stride"]]
        parsed = consume_sequence(slot)
        if (parsed["terminator_offset"] != 21 or parsed["consumed_size"] != 22
                or ui.encode_sequence(parsed["codes"]) != slot):
            raise ValueError("Padded name field or consumer boundary changed")
        sequence_id = f"kof94.elf.label-ui.name.{index:02d}"
        sequences.append({"sequence_id": sequence_id, "index": index,
                          "source_va": table["virtual_address"] + start,
                          "character_id": character_ids[index], "source_slot_size": 22,
                          "source_slot_sha256": aux.graphics.sha(slot),
                          "source_slot_hex": slot.hex(), "raw_hex": parsed["raw_hex"],
                          "codes": parsed["codes"], "consumed_size": 22, "terminator_offset": 21,
                          "protected_suffix_hex": "", "source_ascii_with_padding": slot[:-1].decode("ascii"),
                          "review_label": slot[:-1].decode("ascii").strip(), "scope_state": "unresolved"})
        placed = placements(parsed["codes"], call["x"], call["y"])
        for item in placed:
            if item["first_cell"] is None:
                item["source_block_id"] = None
            else:
                block = glyphs[item["source_code"]]
                item["source_block_id"] = block["block_id"]
                item["source_cells"] = aux.block_cells(block)
                used.add(item["source_code"])
        bindings.append({"binding_id": sequence_id + ".helper-0036c650",
                         "sequence_id": sequence_id, "call_va": call["call_va"], "helper_va": HELPER,
                         "file_id": call["source_file_id"], "source_base_va": call["source_base_va"],
                         "source_geometry": [16, 32], "style": call["style"], "placements": placed,
                         "total_advance": sum(item["advance"] for item in placed),
                         "scope_state": "unresolved"})
    if used != set(glyphs):
        raise ValueError("Name-glyph subset and used codes differ")
    frame = spec["frame_tables"]
    coordinates = read(frame["coordinate_window_va"], frame["coordinate_window_size"])
    row_bytes = read(frame["slot_rows_va"], 24)
    rows = [{"choice_state": index + 2, "x": x, "y": y, "first_cell": first}
            for index, (x, y, first) in enumerate(struct.iter_unpack("<HHH", row_bytes))]
    if [(r["x"], r["y"], r["first_cell"]) for r in rows] != [
            (312, 112, 226), (312, 152, 228), (312, 192, 224), (312, 232, 230)]:
        raise ValueError("Inspected slot-symbol rows differ")
    dispatch = read(frame["dispatch_va"], 24)
    targets = [value[0] for value in struct.iter_unpack("<I", dispatch)]
    if targets != [0x2156F0, 0x215708, *([0x215770] * 4)]:
        raise ValueError("Frame dispatch differs")
    parsed = {"schema_version": 1, "purpose": "bounded-source-byte-label-catalog",
              "analysis_only": True, "sequences": sequences, "renderer_bindings": bindings,
              "direct_builder_calls": spec["direct_builder_calls"], "slot_symbol_rows": rows,
              "dispatch_targets": targets,
              "unresolved_choice_zero_consumer": {"call_va": 0x2156F8, "helper_va": 0x273420},
              "claim_limit": spec["claim_limit"]}
    material = {"elf/name-slots.bin": raw, "elf/name-to-character.bin": character_ids,
                "elf/frame-layout.bin": coordinates, "elf/frame-dispatch.bin": dispatch}
    return parsed, material


def catalog_material(executable, spec, baseline, records, blocks, material):
    parsed, elf_material = elf_tables(executable, spec)
    if set(material) & set(elf_material):
        raise ValueError("Overlapping source/ELF artifact writers")
    material = {**material, **elf_material}
    manifest = {"schema_version": 1, "purpose": "analysis-source-graphics-catalog",
                "analysis_only": True, "profile_id": spec["profile_id"], "family_id": spec["family_id"],
                "source_image": baseline, "profile_sha256": aux.graphics.sha(aux.graphics.json_bytes(spec)),
                "tool_sha256": aux.graphics.sha(Path(__file__).read_bytes()),
                "auxiliary_tool_sha256": aux.graphics.sha(Path(aux.__file__).read_bytes()),
                "byte_ui_tool_sha256": aux.graphics.sha(Path(ui.__file__).read_bytes()),
                "grc_wrapper_sha256": aux.graphics.sha(Path(aux.menu.__file__).read_bytes()),
                "codec_sha256": aux.graphics.sha(Path(aux.menu.grc.__file__).read_bytes()),
                "pixel_codec_sha256": aux.graphics.sha(Path(aux.graphics.__file__).read_bytes()),
                "files": records}
    json_material = {"source.json": aux.graphics.json_bytes(manifest),
                     "blocks.json": aux.graphics.json_bytes(blocks),
                     "sequences.json": aux.graphics.json_bytes(parsed)}
    return json_material, material, parsed


def summary(spec, records, blocks, material, parsed, rows, block_rows):
    black_nonzero = sum(bool(any(material[b["preview_path"]].tobytes()))
                        and material[b["preview_path"]].convert("RGB").getbbox() is None for b in blocks)
    return {"schema_version": 1, "profile_id": spec["profile_id"], "state": "source_checkpoint_verified",
            "source_files": len(records), "source_surfaces": sum(len(r["surfaces"]) for r in records),
            "stored_source_bytes_verified": sum(r["stored_source"]["size_bytes"] for r in records),
            "decoded_source_bytes_roundtripped": sum(r["source"]["size_bytes"] for r in records),
            "new_source_files": 0, "reused_source_files": 1,
            "inspected_source_blocks": len(blocks), "observed_name_byte_glyph_blocks": 26,
            "inspected_rectangle_blocks": 14,
            "covered_cells_by_source": {r["file_id"]: len({c for b in blocks if b["file_id"] == r["file_id"]
                                                          for c in b["source_cells"]}) for r in records},
            "source_cells_per_atlas": 512, "name_physical_sequences": len(parsed["sequences"]),
            "name_consumed_bytes_roundtripped": sum(s["consumed_size"] for s in parsed["sequences"]),
            "name_slot_bytes_preserved": 572, "name_renderer_bindings": len(parsed["renderer_bindings"]),
            "inspected_direct_label_helper_call_sites": 1, "inspected_direct_builder_call_sites": 13,
            "black_rgb_blocks_with_nonzero_indices": black_nonzero,
            "source_scope_states": dict(Counter(r["scope_state"] for r in rows)),
            "block_scope_states": dict(Counter(r["scope_state"] for r in block_rows)),
            "ocr_processed": False, "translation_units_added": 0, "claim_limit": spec["claim_limit"]}


def checkpoint(command, source, output, spec_path=SPEC):
    spec = load_spec(spec_path)
    output = Path(output).resolve()
    if not output.is_relative_to(ROOT / "work"):
        raise ValueError("Analysis output must remain under ignored work/")
    baseline, records, blocks, material = aux.source_records(source, spec)
    with aux.open_disc(source) as disc:
        stream = io.BytesIO()
        disc.get_file_from_iso_fp(stream, iso_path=spec["executable"]["iso_path"])
    raw_elf = stream.getvalue()
    if aux.graphics.sha(raw_elf) != spec["executable"]["sha256"]:
        raise ValueError("Source ELF differs")
    json_material, material, parsed = catalog_material(Executable(raw_elf), spec, baseline, records, blocks, material)
    rows = aux.menu.catalog_rows(records)
    for row in rows:
        row["selector_namespace"] = "local-atlas"
    rows = aux.merge_csv(output / "catalog.csv", rows, aux.FIELDS, "asset_id")
    block_rows = [{**b, "source_cells": json.dumps(b["source_cells"], separators=(",", ":"))} for b in blocks]
    block_rows = aux.merge_csv(output / "blocks.csv", block_rows, aux.BLOCK_FIELDS, "block_id")
    result = summary(spec, records, blocks, material, parsed, rows, block_rows)
    json_material["report.json"] = aux.graphics.json_bytes(result)
    if command == "extract":
        aux.verify_material(output, {k: v for k, v in material.items() if (output / k).exists()})
        for relative, data in json_material.items():
            path = output / relative
            if path.exists() and path.read_bytes() != data:
                raise ValueError(f"Label manifest baseline differs: {relative}")
        aux.graphics.write_material(output, {k: v for k, v in material.items() if not (output / k).exists()})
        for relative, data in json_material.items():
            if not (output / relative).exists():
                aux.graphics.write_atomic(output / relative, data)
        aux.graphics.write_atomic(output / "catalog.csv", aux.csv_bytes(rows, aux.FIELDS))
        aux.graphics.write_atomic(output / "blocks.csv", aux.csv_bytes(block_rows, aux.BLOCK_FIELDS))
    else:
        for relative, data in json_material.items():
            if (output / relative).read_bytes() != data:
                raise ValueError(f"Label manifest baseline differs: {relative}")
    aux.verify_material(output, material)
    for record in records:
        aux.menu.verify_asset(record, output)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("extract", "verify"))
    parser.add_argument("--iso", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / "work/scope/grc-labels")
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
