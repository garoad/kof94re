#!/usr/bin/env python3
"""Verify the bounded choice-label and numeric byte-UI investigation."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
from PIL import Image
from ee_probe import Executable
import grc_ui_catalog as ui


def read_json(path):
    return json.loads((ROOT / path).read_text())


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identity(path, expected):
    require(sha(path) == expected, f"Artifact identity changed: {path}")


def replay(report, executable):
    require(len(report["evidence"]) == 18, "Static evidence population changed")
    require(Counter(e["class"] for e in report["evidence"]) == {"new": 14, "reused": 4},
            "Evidence classes changed")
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
            raise ValueError(f"Unknown static query: {item['path']}")
        require(actual == record["results"], f"Static evidence replay differs: {item['path']}")


def cached_sources(report, executable):
    catalog = report["catalog"]
    for path, expected in catalog["artifact_identities"].items():
        identity(path, expected)
    spec = ui.load_spec(ROOT / catalog["profile"])
    source = read_json(catalog["source_manifest"])
    require(source["source_image"] == report["source_image"], "Catalog disc source differs")
    require(source["profile_sha256"] == sha(catalog["profile"]), "Source profile hash differs")
    require(source["tool_sha256"] == sha(catalog["tool"]), "Source tool hash differs")
    for key, path in [("auxiliary_tool_sha256", "tools/grc_aux_catalog.py"),
                      ("grc_wrapper_sha256", "tools/grc_graphics_catalog.py"),
                      ("codec_sha256", "tools/grc.py"), ("pixel_codec_sha256", "tools/graphics_catalog.py")]:
        identity(path, source[key])
    for guard in spec["consumer_guards"]:
        offset = executable.offset(guard["virtual_address"], guard["size_bytes"])
        raw = executable.data[offset:offset + guard["size_bytes"]]
        require(hashlib.sha256(raw).hexdigest() == guard["sha256"], "Consumer guard differs")
    output = ROOT / Path(catalog["source_manifest"]).parent
    require(len(source["files"]) == len(spec["entries"]) == 2, "Source population differs")
    blocks, material = [], {}
    for record, entry in zip(source["files"], spec["entries"], strict=True):
        require(record["file_id"] == entry["file_id"], "Source order differs")
        compiled_va = 0x446CB0 + entry["compiled_index"] * 32
        pointer = struct.unpack_from("<I", executable.data, executable.offset(compiled_va))[0]
        offset = executable.offset(pointer, 128)
        filename = executable.data[offset:offset + 128].split(b"\0")[0].decode("ascii")
        require(filename.replace("\\", "/") == entry["iso_path"], "Compiled source name differs")
        offset = executable.offset(0x450670 + entry["selector_index"] * 32, 32)
        selected = executable.data[offset:offset + 32].split(b"\0")[0].decode("ascii")
        require("/DATA/" + selected.replace("\\", "/") + ";1" == entry["iso_path"], "Local selector differs")
        actual, items = ui.aux.parse_source((output / record["stored_path"]).read_bytes(), entry,
                                          spec["family_id"], record["stored_source"])
        require(actual == record, "Source/transform record differs")
        ui.aux.menu.verify_asset(record, output)
        image = items[record["surfaces"][0]["preview_path"]]
        for definition in spec["blocks"]:
            if definition["file_id"] == record["file_id"]:
                block, pixels = ui.aux.atlas_block(record, image, definition)
                blocks.append(block)
                items[block["preview_path"]] = pixels
        require(not set(material) & set(items), "Overlapping artifact writers")
        material.update(items)
    require(blocks == read_json(catalog["blocks"]), "Source-block records differ")
    parsed, elf_material = ui.elf_tables(executable, spec)
    require(parsed == read_json(catalog["sequences"]), "Sequence/choice records differ")
    material.update(elf_material)
    ui.aux.verify_material(output, material)
    source_rows = ui.aux.menu.catalog_rows(source["files"])
    for row in source_rows:
        row["selector_namespace"] = "local-atlas"
    source_rows = ui.aux.merge_csv(output / "catalog.csv", source_rows, ui.aux.FIELDS, "asset_id")
    block_rows = [{**b, "source_cells": json.dumps(b["source_cells"], separators=(",", ":"))} for b in blocks]
    block_rows = ui.aux.merge_csv(output / "blocks.csv", block_rows, ui.aux.BLOCK_FIELDS, "block_id")
    require(Counter(r["scope_state"] for r in source_rows) == {"unresolved": 2}, "Source scope differs")
    require(Counter(r["scope_state"] for r in block_rows) == {"unresolved": 25}, "Block scope differs")
    summary = read_json(catalog["report"])
    require(summary == report["source_result"], "Source summary differs")
    require(summary["stored_source_bytes_verified"] == sum(r["stored_source"]["size_bytes"] for r in source["files"]) == 57826,
            "Stored source total differs")
    require(summary["decoded_source_bytes_roundtripped"] == sum(r["source"]["size_bytes"] for r in source["files"]) == 264192,
            "Decoded source total differs")
    covered = {r["file_id"]: len({c for b in blocks if b["file_id"] == r["file_id"]
                                 for c in b["source_cells"]}) for r in source["files"]}
    require(covered == summary["covered_cells_by_source"] == {"kof94.disc-file.386": 174, "kof94.disc-file.387": 20},
            "Inspected cell subset differs")
    refs = read_json("work/scope/consumers/grc-ui-helper-references.json")["results"]
    for helper in (0x36C3E0, 0x36C530):
        observed = next(r for r in refs if int(r["target"], 16) == helper)
        sites = {int(c["address"], 16) for c in observed["direct_candidates"] if c["kind"] == "jal"}
        require(sites == {c["call_va"] for c in spec["byte_callers"] if c["helper_va"] == helper},
                "Inspected call-site set differs from saved direct candidates")
    for load, entry in zip(report["local_load_bindings"], spec["entries"], strict=True):
        expected_base = 0x1C65F00 + load["local_index"] * 0x20400
        require(load["local_index"] == entry["selector_index"] and int(load["decoded_base_va"], 16) == expected_base,
                "Local source/address relationship differs")
        require(int(load["decoded_end_exclusive_va"], 16) - expected_base == entry["decoded_size_bytes"],
                "Local decoded range differs")
    return summary, blocks, parsed, source_rows, block_rows


def choice_aliases(report, executable, blocks, parsed):
    indexed = {b["block_id"]: b for b in blocks}
    contexts = [(0x276E98, 0x276EA0), (0x276EC8, 0x276ED0), (0x276EF8, 0x276F00),
                (0x276F28, 0x276F30), (0x276F28, 0x276F30)]
    for binding, (x_load, y_load) in zip(report["choice_selection"]["source_label_bindings"], contexts, strict=True):
        addresses = []
        for va in (x_load, y_load):
            word = struct.unpack_from("<I", executable.data, executable.offset(va))[0]
            require(word >> 26 == 0x25, "Choice coordinate instruction is no longer lhu")
            low = word & 65535
            addresses.append(0x450000 + (low if low < 32768 else low - 65536))
        index = (addresses[0] - 0x44BA70) // 8
        require(index == binding["index"] and addresses[0] == int(binding["coordinate_entry_va"], 16),
                "Choice alias differs from consumer coordinate loads")
        require(addresses[1] == addresses[0] + 2, "Choice x/y alias differs")
        choice = parsed["choice_rows"][index]
        require(choice["flag_u16"] == binding["flag_u16"], "Choice flag association differs")
        matched = [indexed[b] for b in choice["source_block_ids"]
                   if indexed[b]["call_va"] == int(binding["call_va"], 16)]
        require(len(matched) == 1 and matched[0]["first_cell"] == binding["first_cell"], "Choice source piece differs")
    require(len(parsed["choice_rows"][5]["source_block_ids"]) == 2, "NETWORK MATCH piece grouping differs")
    require(all(len(parsed["choice_rows"][i]["source_block_ids"]) == 1 for i in (6, 7, 8)), "VS label grouping differs")
    require(all(not parsed["choice_rows"][i]["source_block_ids"] for i in (0, 1, 2, 3, 4, 9, 10)),
            "Unexpected source labels adopted for other choices")


def review_identity(report, blocks, source_rows, block_rows):
    review = report["partial_visual_review"]
    identity(review["record"], review["sha256"])
    record = read_json(review["record"])
    require(record["source_manifest_sha256"] == sha(report["catalog"]["source_manifest"]), "Review source differs")
    indexed = {b["block_id"]: b for b in blocks}
    rows = {b["block_id"]: b for b in block_rows}
    require(len(record["block_observations"]) == 25, "Reviewed block subset differs")
    for item in record["block_observations"]:
        block, row = indexed[item["block_id"]], rows[item["block_id"]]
        require(item["source_pixels_sha256"] == block["pixels_sha256"], "Reviewed source pixels differ")
        require(item["preview_path"] == block["preview_path"] and row["reviewed_text"] == item["source_text"],
                "Reviewed source transcription differs")
    require(Counter(r["text_review_state"] for r in source_rows) == {"partial": 2}, "Whole-source review differs")
    require(Counter(r["text_review_state"] for r in block_rows) == {"complete": 25}, "Subset review differs")
    require(record["readable_choice_phrases"]["choice_indices"] == [5, 6, 7, 8], "Reviewed choice grouping differs")
    for key in ("source_rgb_contact", "numeric_index_mask_contact", "observation_reuse"):
        item = record[key]
        identity(item["record"], item["sha256"])
        if key != "observation_reuse":
            contact = read_json(item["record"])
            require(contact["source_manifest_sha256"] == record["source_manifest_sha256"], "Contact source differs")
            identity("work/scope/grc-ui/" + contact["contact_path"], contact["contact_sha256"])
    masks = read_json(record["numeric_index_mask_contact"]["record"])
    for item in masks["blocks"]:
        block = indexed[item["block_id"]]
        require(item["source_pixels_sha256"] == block["pixels_sha256"], "Mask source pixels differ")
        with Image.open(ROOT / "work/scope/grc-ui" / block["preview_path"]) as image:
            mask = bytes(255 if value else 0 for value in image.tobytes())
        require(hashlib.sha256(mask).hexdigest() == item["mask_pixels_sha256"], "Index-mask transform differs")
    black = record["black_rgb_preview_with_nonzero_indices"]
    require(len(black) == 10 and all(i["block_id"].startswith("kof94.disc-file.387.") for i in black),
            "Black-RGB finding subset differs")
    for item in black:
        with Image.open(ROOT / "work/scope/grc-ui" / indexed[item["block_id"]]["preview_path"]) as image:
            require(not any(image.convert("RGB").tobytes()) and sum(bool(v) for v in image.tobytes()) == item["source_nonzero_pixels"],
                    "Black RGB/nonzero-index finding no longer holds")
    require(record["translation_units_added"] == 0 and record["normal_play_observation"] is False,
            "Unexpected translation/runtime review adoption")


def preserved_checkpoints(report):
    for item in report["upstream_checkpoints"]:
        identity(item["path"], item["sha256"])
    prior_aux = read_json("work/scope/resume-2026-11-13-grc-aux-validation.json")
    for item in (prior_aux["report"], prior_aux["checker"]):
        identity(item["path"], item["sha256"])
    prior = read_json("work/scope/resume-2026-11-13-grc-menu-validation.json")
    for item in (prior["source_manifest"], prior["source_report"]):
        identity(item["path"], item["sha256"])
    identity("work/scope/grc-menu/ocr-candidates.json", prior["ocr"]["candidate_checkpoint_sha256"])
    for path, expected in prior["tool_baselines"].items():
        identity(path, expected)
    native = []
    for item in prior["ocr"]["native_evidence"]:
        path = "work/scope/grc-menu/" + item["path"]
        identity(path, item["sha256"])
        require((ROOT / path).stat().st_mtime_ns == item["mtime_ns"], "Saved OCR native response was rewritten")
        native.append({"path": path, "sha256": sha(path), "mtime_ns": item["mtime_ns"]})
    old_source = read_json("work/scope/grc-aux/source.json")["files"][0]
    reused = read_json(report["catalog"]["source_manifest"])["files"][0]
    require(old_source["source"] == reused["source"] and old_source["stored_source"] == reused["stored_source"],
            "Reused MENU_S source identity differs")
    return native


def main():
    path = "work/scope/consumers/grc-ui-consumers.json"
    report = read_json(path)
    identity(report["cache"]["path"], report["source_asset"]["sha256"])
    identity(report["probe_tool"]["path"], report["probe_tool"]["sha256"])
    executable = Executable((ROOT / report["cache"]["path"]).read_bytes())
    replay(report, executable)
    summary, blocks, parsed, source_rows, block_rows = cached_sources(report, executable)
    choice_aliases(report, executable, blocks, parsed)
    review_identity(report, blocks, source_rows, block_rows)
    native = preserved_checkpoints(report)
    tests = report["automated_tests"]
    identity(tests["log"], tests["log_sha256"])
    identity(tests["new_test_module"], tests["new_test_module_sha256"])
    require(re.search(r"\nRan 53 tests in [^\n]+\n\nOK\s*\Z", (ROOT / tests["log"]).read_text()) is not None,
            "Passing 53-test evidence missing")
    require(len(parsed["sequences"]) == 10 and sum(s["consumed_size"] for s in parsed["sequences"]) == 20,
            "Numeric source sequence extent differs")
    require(report["population"]["GRC_content_consumer_unresolved"] == 52
            and report["population"]["existing_menu_source_scope_rows_unresolved"] == 10
            and report["population"]["translation_units_added"] == 0, "Population limits differ")
    checker = str(Path(__file__).relative_to(ROOT))
    output = {"schema_version": 1, "record_id": "grc-byte-ui-validation", "validated_at": "2026-11-13",
              "state": "passed", "report": {"path": path, "sha256": sha(path)},
              "checker": {"path": checker, "sha256": sha(checker)}, "source_image": report["source_image"],
              "source_asset": report["source_asset"], "replayed_evidence_records": 18,
              "evidence_classes": {"new": 14, "reused": 4}, "source_summary": summary,
              "cached_original_streams_and_all_blocks": "passed: two streams, 264192 decoded bytes and 25 source blocks",
              "original_iso_source_verify": "passed at source checkpoint; cached original identities/layouts rechecked here",
              "numeric_sequences_and_bindings": "passed: ten physical sequences, twenty consumed bytes and twenty renderer bindings",
              "choice_table_and_coordinate_aliases": "passed: eleven rows; NETWORK MATCH pieces both reference choice 5",
              "partial_source_review": "passed: five source pieces for four choice phrases and twenty numeric glyph shapes",
              "black_rgb_nonzero_index_finding": "verified for all ten inspected MENU_S2 numeric blocks; actual CLUT/colors unresolved",
              "automated_tests": tests, "upstream_evidence_identities": "passed",
              "saved_grc_ocr_identity": "passed; original source/candidate/native hashes and native mtime unchanged",
              "native_evidence": native, "population": report["population"],
              "claim_limit": "Static source/consumer and shape review only. Full text/state scope, other helpers/callers, numeric-state domains, actual CLUT/palette/alpha/colors, normal-play reachability and lifetime remain unresolved."}
    ui.aux.graphics.write_atomic(ROOT / report["validation_record"], ui.aux.graphics.json_bytes(output))
    print(json.dumps({"state": "passed", "static_evidence_records": 18, "source_files": 2,
                      "decoded_bytes": 264192, "source_blocks": 25, "choice_rows": 11,
                      "readable_choice_phrases": 4, "number_arrays": 10, "byte_call_sites": 20,
                      "automated_tests": 53, "saved_ocr": "unchanged"}))


if __name__ == "__main__":
    main()
