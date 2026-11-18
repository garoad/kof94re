#!/usr/bin/env python3
"""Replay the bounded MENU_S2 label-source investigation and its fixed ELF slices."""

from collections import Counter
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
from ee_probe import Executable
import grc_label_catalog as labels

OUTPUT = ROOT / "work/scope/grc-labels"
REPORT = "work/scope/consumers/grc-label-consumers.json"


def read_json(path):
    return json.loads((ROOT / path).read_text())


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identity(path, expected):
    require(sha(path) == expected, f"Artifact identity changed: {path}")


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def freeze(path, value):
    target = ROOT / path
    raw = labels.aux.graphics.json_bytes(value)
    if target.exists():
        require(target.read_bytes() == raw, f"Saved baseline differs: {path}")
    else:
        labels.aux.graphics.write_atomic(target, raw)


def replay(report, executable):
    require(Counter(e["class"] for e in report["evidence"]) == report["evidence_classes"],
            "Static evidence classes differ")
    for item in report["evidence"]:
        identity(item["path"], item["sha256"])
        record = read_json(item["path"])
        require(record["source_image"] == report["source_image"], "Evidence disc identity differs")
        require(record["source_asset"] == report["source_asset"], "Evidence ELF identity differs")
        query = record.get("query", {})
        if query.get("command") == "disasm":
            actual = executable.disassemble(*(int(v, 16) for v in query["values"]))
        elif query.get("command") == "references":
            actual = [executable.references(int(v, 16)) for v in query["values"]]
        elif query.get("command") == "raw-range":
            offset = executable.offset(query["start_va"], query["size_bytes"])
            raw = executable.data[offset:offset + query["size_bytes"]]
            actual = {"raw_hex": raw.hex(), "sha256": hashlib.sha256(raw).hexdigest()}
        elif query.get("command") == "byte-memory-operands":
            identity(record["tool_path"], record["tool_sha256"])
            actual = module("index_discovery", record["tool_path"]).candidates(executable)
        elif record.get("purpose") == "source-table-discovery-only":
            actual = []
            for table in record["results"]:
                offset = executable.offset(int(table["start_va"], 16), table["size_bytes"])
                raw = executable.data[offset:offset + table["size_bytes"]]
                require(hashlib.sha256(raw).hexdigest() == table["sha256"], "ELF table range differs")
                values = [list(row) if len(row) > 1 else row[0]
                          for row in struct.iter_unpack("<" + table["encoding"], raw)]
                actual.append({**table, "values": values})
        else:
            raise ValueError(f"Unknown saved query: {item['path']}")
        require(actual == record["results"], f"Static replay differs: {item['path']}")


def cached_sources(report, executable):
    for path, expected in report["catalog"]["artifact_identities"].items():
        identity(path, expected)
    spec = labels.load_spec()
    for guard in spec["consumer_guards"]:
        offset = executable.offset(guard["virtual_address"], guard["size_bytes"])
        require(hashlib.sha256(executable.data[offset:offset + guard["size_bytes"]]).hexdigest() == guard["sha256"],
                f"Consumer guard differs: {guard['purpose']}")
    source = read_json(report["catalog"]["source_manifest"])
    records, blocks, material = [], [], {}
    for saved, entry in zip(source["files"], spec["entries"], strict=True):
        actual, items = labels.aux.parse_source((OUTPUT / saved["stored_path"]).read_bytes(), entry,
                                               spec["family_id"], saved["stored_source"])
        require(actual == saved, "Cached source/transform record differs")
        labels.aux.menu.verify_asset(saved, OUTPUT)
        preview = items[saved["surfaces"][0]["preview_path"]]
        for definition in spec["blocks"]:
            block, pixels = labels.aux.atlas_block(saved, preview, definition)
            blocks.append(block)
            items[block["preview_path"]] = pixels
        records.append(actual)
        require(not set(material) & set(items), "Overlapping cached-source writers")
        material.update(items)
    old = read_json("work/scope/grc-ui/source.json")["files"][1]
    require(records[0]["source"] == old["source"] and records[0]["stored_source"] == old["stored_source"],
            "MENU_S2 reuse identity differs")
    json_material, material, parsed = labels.catalog_material(executable, spec, report["source_image"],
                                                             records, blocks, material)
    for relative, raw in json_material.items():
        require((OUTPUT / relative).read_bytes() == raw, f"Cached manifest differs: {relative}")
    labels.aux.verify_material(OUTPUT, material)
    rows = labels.aux.menu.catalog_rows(records)
    for row in rows:
        row["selector_namespace"] = "local-atlas"
    rows = labels.aux.merge_csv(OUTPUT / "catalog.csv", rows, labels.aux.FIELDS, "asset_id")
    block_rows = [{**b, "source_cells": json.dumps(b["source_cells"], separators=(",", ":"))} for b in blocks]
    block_rows = labels.aux.merge_csv(OUTPUT / "blocks.csv", block_rows, labels.aux.BLOCK_FIELDS, "block_id")
    result = labels.summary(spec, records, blocks, material, parsed, rows, block_rows)
    require(result == report["source_result"] == read_json(report["catalog"]["report"]), "Source summary differs")
    require(result["source_scope_states"] == {"unresolved": 1}
            and result["block_scope_states"] == {"unresolved": 40}, "Scope states changed")
    require(result["covered_cells_by_source"] == {"kof94.disc-file.387": 167}, "Cell subset differs")
    return spec, parsed, blocks, result


def machine_audit(report, executable, spec, parsed, blocks):
    for tool in report["machine_tools"]:
        identity(tool["path"], tool["sha256"])
    helper = module("helper_machine", report["machine_tools"][0]["path"])
    caller = module("caller_slices", report["machine_tools"][1]["path"])
    byte_results = []
    for code in range(256):
        result = helper.run(executable, bytes([code, 0]))
        selected = labels.selector(code)
        expected = [] if selected["first_cell"] is None else [
            {"source_code": code, "x": 312, "y": 56, "width": 16, "height": 32,
             "source_base_va": 0x1C86300, "first_cell": selected["first_cell"],
             "builder_scale": 128, "style": 0xFFF2}]
        require(result["calls"] == expected and result["consumed_size"] == 2
                and result["final_x_u16"] == 328, f"ELF byte behavior differs: {code:02x}")
        byte_results.append({"source_code": code, **result})
    name_results, index_results = [], []
    for sequence, binding in zip(parsed["sequences"], parsed["renderer_bindings"], strict=True):
        raw = bytes.fromhex(sequence["raw_hex"])
        result = helper.run(executable, raw)
        expected = [{"source_code": p["source_code"], "x": p["x"], "y": p["y"],
                     "width": 16, "height": 32, "source_base_va": 0x1C86300,
                     "first_cell": p["first_cell"], "builder_scale": 128, "style": 0xFFF2}
                    for p in binding["placements"] if p["first_cell"] is not None]
        require(result["calls"] == expected and result["consumed_size"] == 22
                and result["final_x_u16"] == 648, "ELF padded-name behavior differs")
        name_results.append({"sequence_id": sequence["sequence_id"], **result})
        calls = caller.run(executable, 0x215670, 0x2156B0, memory={0xB2F510: sequence["index"]})
        require(calls == [{"call_va": 0x2156A8, "helper_va": 0x36C650,
                           "input_va": sequence["source_va"], "x": 312, "y": 56,
                           "source_base_va": 0x1C86300, "style": 0xFFF2}], "ELF caller stride/binding differs")
        index_results.append({"index": sequence["index"], "calls": calls})
    boundary_results = []
    for raw in [b"\0\0", b"\0A\0", b"A \0", b"A\0TAIL"]:
        result = helper.run(executable, raw, x=0xFFF8, y=0x10001)
        decoded = labels.consume_sequence(raw)
        placed = labels.placements(decoded["codes"], 0xFFF8, 0x10001)
        require(result["consumed_size"] == decoded["consumed_size"], "ELF lookahead boundary differs")
        require([(c["x"], c["y"], c["first_cell"]) for c in result["calls"]]
                == [(p["x"], p["y"], p["first_cell"]) for p in placed if p["first_cell"] is not None],
                "ELF coordinate wrap differs")
        boundary_results.append({"raw_hex": raw.hex(), **result})
    for raw in [b"", b"\0", b"A"]:
        try:
            helper.run(executable, raw)
        except ValueError:
            pass
        else:
            raise ValueError("Unterminated machine input was accepted")
    queries = [
        (0x215708, 0x215768, {}, {}),
        *[(0x215770, 0x215804, {5: choice}, {}) for choice in range(2, 6)],
        (0x215804, 0x21586C, {}, {}),
        (0x21586C, 0x2158AC, {16: 0x436C00, 17: 0x436C02}, {0x15233F8: 0}),
        (0x215A68, 0x215B34, {}, {0xB2F530: 0, 0xB2F531: 15, 0xB2F532: 31}),
        (0x215B3C, 0x215BAC, {}, {}),
        (0x215C64, 0x215CB4, {}, {0x15233F0: 0}),
    ]
    by_call = {c["call_va"]: c for c in spec["direct_builder_calls"]}
    by_id = {b["block_id"]: b for b in blocks}
    seen_calls, seen_blocks, slice_results = set(), set(), []
    for start, end, initial, memory in queries:
        calls = caller.run(executable, start, end, initial=initial, memory=memory)
        for call in calls:
            require(call["source_base_va"] == 0x1C86300 and call["builder_scale"] == 128,
                    "ELF rectangle source differs")
            binding = by_call[call["call_va"]]
            matched = [identifier for identifier in binding["source_block_ids"]
                       if (by_id[identifier]["first_cell"], by_id[identifier]["width"], by_id[identifier]["height"])
                       == (call["first_cell"], call["width"], call["height"])]
            require(len(matched) == 1, "ELF rectangle selection differs")
            seen_calls.add(call["call_va"])
            seen_blocks.add(matched[0])
        slice_results.append({"start_va": start, "end_va": end,
                              "initial_registers": {str(k): v for k, v in initial.items()},
                              "synthetic_memory": {str(k): v for k, v in memory.items()}, "calls": calls})
    require(seen_calls == set(by_call) and len(seen_calls) == 13, "Inspected rectangle calls are incomplete")
    require(seen_blocks == {b["block_id"] for b in blocks if b["role"] != "observed-name-byte-glyph"},
            "Rectangle subset has an unverified source binding")
    record = {"schema_version": 1, "purpose": "fixed-ELF-integer-slice-audit",
              "source_asset": report["source_asset"], "tools": report["machine_tools"],
              "single_byte_inputs": byte_results, "name_inputs": name_results,
              "caller_input_indices": index_results, "lookahead_and_wrap_cases": boundary_results,
              "missing_lookahead_inputs_rejected": 3, "direct_caller_slices": slice_results,
              "direct_builder_call_sites_verified": 13,
              "claim_limit": "File-backed integer/branch slices, with the atlas builder stubbed and explicit synthetic caller inputs. No full CPU/GS execution, source residency/lifetime, dynamic state completeness or normal-play reachability proof."}
    freeze(report["machine_audit"], record)
    return {"single_byte_inputs": 256, "padded_name_inputs": 26, "caller_input_indices": 26,
            "direct_caller_slices": len(slice_results), "direct_builder_call_sites": len(seen_calls),
            "record": report["machine_audit"], "sha256": sha(report["machine_audit"])}


def review(report, parsed):
    identity(report["review_tool"]["path"], report["review_tool"]["sha256"])
    material, provenance = module("review_generator", report["review_tool"]["path"]).build()
    labels.aux.verify_material(OUTPUT, material)
    require(provenance == read_json("work/scope/grc-labels/review/index-mask-source.json"),
            "Shape-mask provenance differs")
    partial = read_json(report["partial_visual_review"])
    require(partial["scope_state"] == "unresolved" and partial["reviewed_blocks"] == 40,
            "Partial review scope differs")
    require(len(partial["name_glyph_codes"]) == 26
            and len(partial["name_sequence_reviews"]) == 26
            and partial["source_instruction_label_blocks"] == 2
            and partial["slot_label_variant_blocks"] == 4
            and partial["other_control_or_protected_geometry_blocks"] == 8,
            "Partial review populations differ")
    require([r["source_label"] for r in partial["name_sequence_reviews"]]
            == [s["review_label"] for s in parsed["sequences"]], "Name review labels differ")
    with (OUTPUT / "catalog.csv").open() as stream:
        source_rows = list(csv.DictReader(stream))
    with (OUTPUT / "blocks.csv").open() as stream:
        block_rows = list(csv.DictReader(stream))
    require([r["text_review_state"] for r in source_rows] == ["partial"], "Source review metadata differs")
    expected_text = {r["block_id"]: r["source_text"] for r in partial["label_readings"]}
    expected_text.update({r["block_id"]: r["observed_ascii_glyph"] for r in partial["name_glyph_codes"]})
    require(len(block_rows) == 40 and all(r["text_review_state"] == "complete"
            and r["scope_state"] == "unresolved" and r["reviewed_text"] == expected_text.get(r["block_id"], "")
            for r in block_rows), "Bounded block review metadata differs")
    for item in partial["contacts"]:
        identity(item["path"], item["sha256"])
    period = next(b for b in provenance["blocks"] if b["block_id"].endswith("glyph-2e"))
    require(period["source_nonzero_pixels"] == 12 and not period["original_rgb_all_black"],
            "Original visible-RGB period finding differs")
    strip = next(b for b in provenance["blocks"] if b["block_id"].endswith("segmented-strip"))
    require(strip["source_nonzero_pixels"] == 1800 and strip["original_rgb_all_black"],
            "Original black-RGB segmented-strip finding differs")
    for name in ["s1", "s2"]:
        base = next(b for b in provenance["blocks"] if b["block_id"].endswith("." + name))
        variant = next(b for b in provenance["blocks"] if b["block_id"].endswith("." + name + "-variant"))
        require(base["mask_pixels_sha256"] == variant["mask_pixels_sha256"]
                and base["source_pixels_sha256"] != variant["source_pixels_sha256"],
                "S1/S2 source variants differ from the recorded finding")


def source_provider(report, executable):
    provider = report["shared_address_provider"]
    require(provider["source_base_va"] == 0x1C86300 and provider["filename_va"] == 0x4503B0
            and provider["loader_va"] == 0x21E350 and provider["decoder_va"] == 0x217470,
            "Shared-address provider binding differs")
    offset = executable.offset(provider["filename_va"], 32)
    name = executable.data[offset:offset + 32].split(b"\0")[0].decode("ascii")
    require(name == "SUB\\GAUGE_2.GRC", "Alternative provider filename differs")
    inventory = read_json("work/scope/disc/inventory.json")
    row = next(r for r in inventory["files"] if r["file_id"] == "kof94.disc-file.371")
    require(row == provider["inventory_source"] and row["iso_path"] == "/DATA/SUB/GAUGE_2.GRC;1",
            "Alternative provider disc identity differs")
    for call in provider["call_sites"]:
        word = struct.unpack_from("<I", executable.data, executable.offset(call))[0]
        delay = struct.unpack_from("<I", executable.data, executable.offset(call + 4))[0]
        require(word == 0x0C0878D4 and delay == 0x24A56300, "Provider load/delay arguments differ")
    require(provider["decoded_extent"] == "unresolved" and provider["normal_play_load_order"] == "unresolved",
            "Alternative provider claim was broadened")


def preserved(report):
    identity(report["upstream_identity_record"]["path"], report["upstream_identity_record"]["sha256"])
    baseline = read_json(report["upstream_identity_record"]["path"])
    for item in baseline["files"]:
        identity(item["path"], item["sha256"])
        require((ROOT / item["path"]).stat().st_size == item["size_bytes"], "Upstream size differs")
        if "mtime_ns" in item:
            require((ROOT / item["path"]).stat().st_mtime_ns == item["mtime_ns"], "Native OCR timestamp differs")
    return len(baseline["files"])


def main():
    report = read_json(REPORT)
    identity(report["cache"]["path"], report["source_asset"]["sha256"])
    identity(report["checker"]["path"], report["checker"]["sha256"])
    executable = Executable((ROOT / report["cache"]["path"]).read_bytes())
    replay(report, executable)
    spec, parsed, blocks, result = cached_sources(report, executable)
    machine = machine_audit(report, executable, spec, parsed, blocks)
    review(report, parsed)
    source_provider(report, executable)
    upstream_count = preserved(report)
    tests = report["automated_tests"]
    identity(tests["log"], tests["log_sha256"])
    require(re.search(r"\nRan 61 tests in [^\n]+\n\nOK\s*\Z", (ROOT / tests["log"]).read_text()) is not None,
            "Passing 61-test evidence missing")
    original = report["original_iso_source_verify"]
    identity(original["path"], original["sha256"])
    require(read_json(original["path"]) == result, "Original-ISO source verification differs")
    require(report["population"] == {"GRC_content_consumer_unresolved": 52,
                                    "existing_menu_source_scope_rows_unresolved": 10,
                                    "label_source_scope_rows_unresolved": 1,
                                    "label_block_scope_rows_unresolved": 40,
                                    "translation_units_added": 0}, "Population limits changed")
    validation = {"schema_version": 1, "record_id": "grc-label-ui-validation", "validated_at": "2026-11-13",
                  "state": "passed", "report": {"path": REPORT, "sha256": sha(REPORT)},
                  "checker": report["checker"], "source_image": report["source_image"],
                  "source_asset": report["source_asset"], "replayed_evidence_records": len(report["evidence"]),
                  "evidence_classes": report["evidence_classes"], "source_summary": result,
                  "cached_source_streams_pixels_palettes_and_blocks": "passed",
                  "original_iso_source_verify": original, "fixed_ELF_integer_slice_audit": machine,
                  "partial_source_review": "passed: 26 glyphs, 26 padded name assemblies and 14 rectangles",
                  "shared_address_GAUGE_2_provider": "static load binding verified; decoded extent/load order/lifetime unresolved",
                  "black_RGB_segmented_strip_and_S1_S2_index_variants": "verified; actual CLUT/alpha/colors unresolved",
                  "automated_tests": tests, "upstream_identity_files_unchanged": upstream_count,
                  "population": report["population"], "claim_limit": report["claim_limit"]}
    freeze(report["validation_record"], validation)
    print(json.dumps({"state": "passed", "static_evidence_records": len(report["evidence"]),
                      "source_files": 1, "source_blocks": 40, "name_arrays": 26, "name_bytes": 572,
                      "single_byte_machine_inputs": 256, "direct_builder_call_sites": 13,
                      "automated_tests": 61, "upstream_identity_files_unchanged": upstream_count}))


if __name__ == "__main__":
    main()
