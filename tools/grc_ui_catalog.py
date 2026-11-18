#!/usr/bin/env python3
"""Preserve the bounded MENU_S/MENU_S2 numeric and choice-label consumers."""

import argparse
from collections import Counter
import json
from pathlib import Path
import struct
import sys

import grc_aux_catalog as aux
from disc import ROOT
from ee_probe import Executable

SPEC = ROOT / "config/graphics-grc-ui-catalog.json"


def selector(code, width):
    if type(code) is not int or not 0 <= code <= 255 or width not in (16, 32):
        raise ValueError("Unknown byte selector or helper")
    if code == 0x20:
        return {"first_cell": None, "advance": width // 2}
    if code in (0x5B, 0x5D):
        cell = 26 if code == 0x5B else 27
    elif 0x30 <= code <= 0x39:
        digit = code - 0x30
        cell = 256 + digit if width == 16 else (
            256 + digit * 2 if digit < 8 else 236 + (digit - 8) * 2)
    else:
        cell = code
    return {"first_cell": cell, "advance": width}


def consume_sequence(data, width):
    """The helper processes byte zero; only the next zero terminates it."""
    if not data:
        raise ValueError("No first byte for the consumer")
    codes = []
    for position, code in enumerate(data):
        if position and code == 0:
            return {"codes": codes, "raw_hex": data[:position + 1].hex(),
                    "consumed_size": position + 1, "terminator_offset": position,
                    "selectors": [selector(value, width) for value in codes]}
        codes.append(code)
    raise ValueError("Consumer terminator missing from the bounded input")


def encode_sequence(codes):
    if (not codes or any(type(code) is not int or not 0 <= code <= 255 for code in codes)
            or 0 in codes[1:]):
        raise ValueError("Codes do not describe one consumer-defined sequence")
    return bytes(codes) + b"\0"


def load_spec(path=SPEC):
    spec = json.loads(Path(path).read_text())
    if (spec["schema_version"] != 1 or spec["purpose"] != "analysis-grc-ui-source-catalog"
            or spec["analysis_only"] is not True or spec["family_id"] != "grc-ui"
            or spec["source_profile"] != "config/source-profile.json"):
        raise ValueError("Unknown byte-UI analysis profile")
    expected = [("kof94.disc-file.386", "/DATA/SUB/MENU_S.GRC;1", 386, 0),
                ("kof94.disc-file.387", "/DATA/SUB/MENU_S2.GRC;1", 387, 1)]
    actual = [(e["file_id"], e["iso_path"], e["compiled_index"], e["selector_index"])
              for e in spec["entries"]]
    if actual != expected:
        raise ValueError("Byte-UI source population changed")
    for entry in spec["entries"]:
        if (entry["selector_namespace"] != "local-atlas" or entry["filename_table_va"] != 0x450670
                or entry["decoded_size_bytes"] != 132096
                or entry["format"] != {"format": "surface-tiles8", "width_cells": 16,
                    "height_cells": 32, "tile_size": 16, "storage_order": "rows",
                    "pixel_start": 1024, "palette_start": 0, "palette_bytes": 1024,
                    "tail_bytes": 0, "size_bytes": 132096}):
            raise ValueError("Byte-UI source differs from the inspected atlas")
    if spec["compiled_file_table"] != {"virtual_address": 0x446CB0, "record_stride": 32, "count": 483}:
        raise ValueError("Compiled file identity changed")
    if (spec["sequence_table"]["virtual_address"], spec["sequence_table"]["entries"],
            spec["sequence_table"]["pointer_width"], spec["sequence_table"]["pointer_endianness"],
            spec["sequence_table"]["first_slot_va"], spec["sequence_table"]["slot_stride"]) != (
                0x44BDB0, 10, 4, "little", 0x4B6668, 8):
        raise ValueError("Numeric table inspection boundary changed")
    choice = spec["choice_tables"]
    if (choice["rectangles_va"], choice["rectangle_stride"], choice["flags_va"],
            choice["flag_width"], choice["rows"], choice["configured_upper_inclusive"],
            choice["configured_column_split"]) != (0x44BA70, 8, 0x4B6600, 2, 11, 10, 6):
        raise ValueError("Choice-table inspection boundary changed")
    identifiers = [b["block_id"] for b in spec["blocks"]]
    if len(identifiers) != 25 or len(set(identifiers)) != 25:
        raise ValueError("Inspected source-block population changed")
    for block in spec["blocks"]:
        if block["file_id"] not in {e["file_id"] for e in spec["entries"]}:
            raise ValueError("Block source missing")
        aux.block_cells(block)
        if block["role"] == "numeric-selector-glyph":
            if (block["helper_va"] not in (0x36C3E0, 0x36C530)
                    or block["width"] != (32 if block["helper_va"] == 0x36C3E0 else 16)
                    or block["height"] != 32
                    or selector(block["source_code"], block["width"])["first_cell"] != block["first_cell"]):
                raise ValueError("Numeric block differs from the helper selector")
    callers = spec["byte_callers"]
    if (len(callers) != 20 or len({c["call_va"] for c in callers}) != 20
            or Counter(c["helper_va"] for c in callers) != {0x36C3E0: 14, 0x36C530: 6}):
        raise ValueError("Inspected byte-call population changed")
    return spec


def elf_tables(executable, spec):
    def read(va, size):
        offset = executable.offset(va, size)
        return executable.data[offset:offset + size]

    table = spec["sequence_table"]
    pointer_bytes = read(table["virtual_address"], 40)
    slot_bytes = read(table["first_slot_va"], 80)
    sequences, bindings = [], []
    numeric_blocks = {(b["helper_va"], b["source_code"]): b for b in spec["blocks"]
                      if b["role"] == "numeric-selector-glyph"}
    for index, (pointer,) in enumerate(struct.iter_unpack("<I", pointer_bytes)):
        if pointer != table["first_slot_va"] + index * 8:
            raise ValueError("Numeric pointer/slot relationship changed")
        slot = read(pointer, 8)
        sequence_id = f"kof94.elf.byte-ui.number.{index:02d}"
        decoded = consume_sequence(slot, 32)
        raw = encode_sequence(decoded["codes"])
        if raw != slot[:decoded["consumed_size"]] or decoded["codes"] != [0x30 + index]:
            raise ValueError("Numeric source codes or round trip changed")
        sequences.append({"sequence_id": sequence_id, "pointer_site_va": table["virtual_address"] + index * 4,
                          "source_va": pointer, "source_slot_size": 8,
                          "source_slot_sha256": aux.graphics.sha(slot), "source_slot_hex": slot.hex(),
                          "raw_hex": raw.hex(), "codes": decoded["codes"],
                          "consumed_size": len(raw), "terminator_offset": decoded["terminator_offset"],
                          "protected_suffix_hex": slot[len(raw):].hex(), "scope_state": "unresolved"})
        for helper, width in [(0x36C3E0, 32), (0x36C530, 16)]:
            bound = consume_sequence(slot, width)
            block = numeric_blocks[(helper, decoded["codes"][0])]
            bindings.append({"binding_id": sequence_id + f".helper-{helper:08x}",
                             "sequence_id": sequence_id, "helper_va": helper, "file_id": block["file_id"],
                             "source_block_id": block["block_id"], "selectors": bound["selectors"],
                             "source_geometry": [width, 32], "scope_state": "unresolved"})
    choice = spec["choice_tables"]
    rectangle_bytes = read(choice["rectangles_va"], 88)
    flag_bytes = read(choice["flags_va"], 22)
    labels = {}
    for block in spec["blocks"]:
        if "choice_index" in block:
            labels.setdefault(block["choice_index"], []).append(block["block_id"])
    choices = [{"choice_id": f"kof94.elf.byte-ui.choice.{i:02d}", "choice_index": i,
                "rectangle_va": choice["rectangles_va"] + i * 8, "rectangle_u16": list(rect),
                "flag_va": choice["flags_va"] + i * 2, "flag_u16": flag[0],
                "source_block_ids": labels.get(i, []), "scope_state": "unresolved"}
               for i, (rect, flag) in enumerate(zip(struct.iter_unpack("<4H", rectangle_bytes),
                                                   struct.iter_unpack("<H", flag_bytes), strict=True))]
    for caller in spec["byte_callers"]:
        word = struct.unpack("<I", read(caller["call_va"], 4))[0]
        if word != 0x0C000000 | caller["helper_va"] >> 2:
            raise ValueError("Byte-helper direct call changed")
    material = {"elf/number-pointers.bin": pointer_bytes, "elf/number-slots.bin": slot_bytes,
                "elf/choice-rectangles.bin": rectangle_bytes, "elf/choice-flags.bin": flag_bytes}
    parsed = {"schema_version": 1, "purpose": "analysis-consumer-defined-byte-ui",
              "source_asset": spec["executable"], "sequences": sequences,
              "renderer_bindings": bindings, "choice_rows": choices, "byte_call_sites": spec["byte_callers"],
              "limits": spec["claim_limit"]}
    return parsed, material


def checkpoint(command, source_path, output, spec_path=SPEC):
    spec = load_spec(spec_path)
    baseline, records, blocks, material = aux.source_records(source_path, spec)
    raw = (ROOT / "work/extracted/SLPS_254.48").read_bytes()
    if len(raw) != spec["executable"]["size_bytes"] or aux.graphics.sha(raw) != spec["executable"]["sha256"]:
        raise ValueError("Byte-UI ELF cache identity changed")
    parsed, elf_material = elf_tables(Executable(raw), spec)
    material.update(elf_material)
    rows = aux.menu.catalog_rows(records)
    for row in rows:
        row["selector_namespace"] = "local-atlas"
    rows = aux.merge_csv(output / "catalog.csv", rows, aux.FIELDS, "asset_id")
    block_rows = [{**b, "source_cells": json.dumps(b["source_cells"], separators=(",", ":"))} for b in blocks]
    block_rows = aux.merge_csv(output / "blocks.csv", block_rows, aux.BLOCK_FIELDS, "block_id")
    manifest = {"schema_version": 1, "purpose": spec["purpose"], "analysis_only": True,
                "profile_id": spec["profile_id"], "family_id": spec["family_id"], "source_image": baseline,
                "profile_sha256": aux.graphics.sha(Path(spec_path).read_bytes()),
                "tool_sha256": aux.graphics.sha(Path(__file__).read_bytes()),
                "auxiliary_tool_sha256": aux.graphics.sha(Path(aux.__file__).read_bytes()),
                "grc_wrapper_sha256": aux.graphics.sha(Path(aux.menu.__file__).read_bytes()),
                "codec_sha256": aux.graphics.sha(Path(aux.menu.grc.__file__).read_bytes()),
                "pixel_codec_sha256": aux.graphics.sha(Path(aux.graphics.__file__).read_bytes()), "files": records}
    json_material = {"source.json": aux.graphics.json_bytes(manifest),
                     "blocks.json": aux.graphics.json_bytes(blocks), "sequences.json": aux.graphics.json_bytes(parsed)}
    if command == "extract":
        existing = {k: v for k, v in material.items() if (output / k).exists()}
        aux.verify_material(output, existing)
        aux.graphics.write_material(output, {k: v for k, v in material.items() if k not in existing})
        for relative, data in json_material.items():
            path = output / relative
            if path.exists() and path.read_bytes() != data:
                raise ValueError("Byte-UI manifest baseline changed")
            if not path.exists():
                aux.graphics.write_atomic(path, data)
        aux.graphics.write_atomic(output / "catalog.csv", aux.csv_bytes(rows, aux.FIELDS))
        aux.graphics.write_atomic(output / "blocks.csv", aux.csv_bytes(block_rows, aux.BLOCK_FIELDS))
    else:
        for relative, data in json_material.items():
            if (output / relative).read_bytes() != data:
                raise ValueError("Byte-UI manifest baseline changed")
    aux.verify_material(output, material)
    for record in records:
        aux.menu.verify_asset(record, output)
    covered = {r["file_id"]: len({c for b in blocks if b["file_id"] == r["file_id"]
                                 for c in b["source_cells"]}) for r in records}
    report = {"schema_version": 1, "profile_id": spec["profile_id"], "state": "source_checkpoint_verified",
              "source_files": len(records), "source_surfaces": sum(len(r["surfaces"]) for r in records),
              "stored_source_bytes_verified": sum(r["stored_source"]["size_bytes"] for r in records),
              "decoded_source_bytes_roundtripped": sum(r["source"]["size_bytes"] for r in records),
              "new_source_files_relative_to_aux_checkpoint": 1, "reused_source_files": 1,
              "inspected_source_blocks": len(blocks), "covered_cells_by_source": covered,
              "source_cells_per_atlas": 512, "numeric_physical_sequences": len(parsed["sequences"]),
              "numeric_consumed_bytes_roundtripped": sum(s["consumed_size"] for s in parsed["sequences"]),
              "numeric_slot_bytes_preserved": 80, "numeric_renderer_bindings": len(parsed["renderer_bindings"]),
              "inspected_direct_byte_call_sites": len(parsed["byte_call_sites"]),
              "choice_table_rows": len(parsed["choice_rows"]),
              "source_scope_states": dict(Counter(r["scope_state"] for r in rows)),
              "block_scope_states": dict(Counter(r["scope_state"] for r in block_rows)),
              "ocr_processed": False, "translation_units_added": 0, "claim_limit": spec["claim_limit"]}
    aux.graphics.write_atomic(output / "report.json", aux.graphics.json_bytes(report))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("extract", "verify"))
    parser.add_argument("--iso", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / "work/scope/grc-ui")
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
