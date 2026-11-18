#!/usr/bin/env python3
"""Verify the GAUGE_2 source, bounded consumers, preservation, and documents.

Original-ISO verification remains tools/grc_graphics_catalog.py verify. This
checker audits saved source evidence and never executes or changes the game.
"""

import argparse
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

ROOT = next(parent for parent in Path(__file__).resolve().parents
            if (parent / "config/source-profile.json").is_file()
            and (parent / "tools/ee_probe.py").is_file())
sys.path.insert(0, str(ROOT / "tools"))
import graphics_catalog as graphics
import grc_graphics_catalog as catalog
from ee_probe import Executable
from PIL import Image

REPORT = "work/scope/consumers/grc-gauge2-consumers.json"


def read(path):
    return json.loads((ROOT / path).read_text())


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def save(path, value):
    target = ROOT / path
    raw = graphics.json_bytes(value)
    if target.exists():
        require(target.read_bytes() == raw, "Saved validation baseline differs")
    else:
        graphics.write_atomic(target, raw)


def validate_source(report):
    source_catalog = report["catalog"]
    spec = catalog.load_spec(ROOT / source_catalog["profile"])
    source = read(source_catalog["source_manifest"])
    result = report["source_result"]
    elf = (ROOT / report["cache"]["path"]).read_bytes()
    require(hashlib.sha256(elf).hexdigest() == report["source_asset"]["sha256"], "Source ELF changed")
    require(report["source_asset"] == read("work/scope/consumers/grc-label-consumers.json")["source_asset"],
            "Source revision differs from the preserved checkpoint")
    ee = Executable(elf)
    require(source["profile_sha256"] == sha(source_catalog["profile"])
            and source["profile_id"] == spec["profile_id"], "Source/profile identity differs")
    for guard in spec["consumer_guards"]:
        offset = ee.offset(guard["virtual_address"], guard["size_bytes"])
        require(hashlib.sha256(elf[offset:offset + guard["size_bytes"]]).hexdigest() == guard["sha256"],
                "Fixed consumer guard differs")
    for item in report["artifact_identities"]:
        require(sha(item["path"]) == item["sha256"], "Checkpoint artifact identity differs")
    require(len(source["files"]) == result["source_files"] == 1, "Source file population differs")
    record = source["files"][0]
    output = ROOT / source_catalog["output_dir"]
    decoded = catalog.verify_asset(record, output)
    require(decoded == (ROOT / report["prior_decoded_audit"]["path"]).read_bytes(),
            "Original bytes differ from the preserved audit")
    module_path = ROOT / report["machine_tool"]["path"]
    require(sha(report["machine_tool"]["path"]) == report["machine_tool"]["sha256"], "Machine tool differs")
    module_spec = importlib.util.spec_from_file_location("gauge_decoder", module_path)
    machine = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(machine)
    guard = next(g for g in spec["consumer_guards"] if g["virtual_address"] == machine.START)
    stored = (output / record["stored_path"]).read_bytes()
    independent, audit = machine.run(ee, stored, destination=result["write_start_va"],
                                     limit=result["decoded_source_bytes_roundtripped"],
                                     code_sha256=guard["sha256"])
    require(independent == decoded and audit == report["fixed_elf_decode"], "Fixed decoder output/audit differs")
    require(independent == (ROOT / source_catalog["independent_decoded_output"]).read_bytes(),
            "Saved independent decoder output differs")
    require(audit["write_end_va_exclusive"] == result["write_end_va_exclusive"]
            and audit["write_bytes"] == record["source"]["size_bytes"]
            and audit["input_bytes_consumed_including_terminator"] == len(stored), "Stream/write boundaries differ")
    blocks = read(source_catalog["blocks"])
    geometry = report["strip_model"]
    strip_size = geometry["width"] * geometry["height"]
    require(len(blocks) == result["physical_source_strips"]
            and geometry["pixel_offset"] + len(blocks) * strip_size == len(decoded), "Strip coverage differs")
    surface = record["surfaces"][0]
    require((surface["width"], surface["height"]) == (geometry["width"], geometry["height"] * len(blocks)),
            "Source view geometry differs from the strip partition")
    with Image.open(output / surface["preview_path"]) as image:
        source_palette = image.getpalette()
        source_transparency = image.info.get("transparency")
    source_pixels = decoded[geometry["pixel_offset"]:]
    for index, block in enumerate(blocks):
        pointer = machine.source_pointer(ee, width=geometry["width"], height=geometry["height"],
                                         index=index, pixels=result["write_start_va"] + geometry["pixel_offset"])
        start = geometry["pixel_offset"] + index * strip_size
        require(block["block_id"] == f"kof94.disc-file.371.block.gauge-strip.{index:02d}"
                and block["source_index"] == index
                and block["decoded_offset"] == start
                and block["size_bytes"] == strip_size
                and block["bounds"] == [0, index * geometry["height"], geometry["width"], geometry["height"]]
                and pointer == result["write_start_va"] + start, "Strip metadata/ELF addressing differs")
        raw = decoded[start:start + strip_size]
        require(hashlib.sha256(raw).hexdigest() == block["pixels_sha256"], "Strip pixels differ")
        with Image.open(ROOT / block["preview_path"]) as image:
            require(image.mode == "P" and image.size == (geometry["width"], geometry["height"])
                    and image.tobytes() == raw and image.getpalette() == source_palette
                    and image.info.get("transparency") == source_transparency, "Saved strip crop differs")
    require(b"".join(decoded[b["decoded_offset"]:b["decoded_offset"] + b["size_bytes"]]
                     for b in blocks) == source_pixels, "Strip partition fails the pixel-byte round trip")
    with (ROOT / source_catalog["block_catalog"]).open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    require(len(rows) == len(blocks)
            and [r["block_id"] for r in rows] == [b["block_id"] for b in blocks]
            and all(r["scope_state"] == "unresolved" and r["text_review_state"] == "unreviewed" for r in rows),
            "Current strip scope/review baseline differs")
    postload = b"\0" * 4 + decoded[4:]
    require(postload == (ROOT / report["shared_buffer"]["gauge_postload"]["path"]).read_bytes(),
            "GAUGE_2 first-word clear differs")
    # Identify MENU_S2 by stable file ID rather than collection position.
    menu_record = next(r for r in read("work/scope/grc-ui/source.json")["files"]
                       if r["source"]["file_id"] == "kof94.disc-file.387")
    menu = graphics.reconstruct_asset(menu_record, ROOT / "work/scope/grc-ui")
    menu_postload = b"\0" * 4 + menu[4:]
    require(menu_postload == (ROOT / report["shared_buffer"]["menu_postload"]["path"]).read_bytes()
            and len(postload) == len(menu_postload)
            and sum(a != b for a, b in zip(postload, menu_postload)) == report["shared_buffer"]["different_postload_bytes"],
            "Shared-buffer comparison differs")
    tests = report["automated_tests"]
    test_log = (ROOT / tests["log"]).read_text()
    require(tests["state"] == "passed" and f"Ran {tests['count']} tests" in test_log
            and test_log.rstrip().endswith("OK"), "Automated test evidence differs")
    for evidence in report["evidence"]:
        require(sha(evidence["path"]) == evidence["sha256"], "Fixed ELF query identity differs")
        query = read(evidence["path"])
        require(query["source_asset"] == report["source_asset"] and query["cache"] == report["cache"],
                "Query source/cache differs")
        command, values = query["query"]["command"], query["query"]["values"]
        if command == "disasm":
            replay = ee.disassemble(*values)
        elif command == "references":
            replay = [ee.references(v) for v in values]
        elif command == "raw-range":
            start, size = values
            offset = ee.offset(start, size)
            raw = elf[offset:offset + size]
            replay = {"raw_hex": raw.hex(), "sha256": hashlib.sha256(raw).hexdigest()}
        else:
            raise ValueError("Unknown bounded evidence query")
        require(replay == query["results"], "Fixed ELF query replay differs")
    preservation = read(report["preservation"]["manifest"])
    require(sha(report["preservation"]["manifest"]) == report["preservation"]["sha256"], "Preservation manifest differs")
    for item in preservation["files"]:
        path = ROOT / item["path"]
        stat = path.stat()
        require(stat.st_size == item["size_bytes"] and stat.st_mtime_ns == item["mtime_ns"]
                and sha(item["path"]) == item["sha256"], f"Preserved baseline changed: {item['path']}")
    require(len(preservation["files"]) == report["preservation"]["files"], "Preserved file population differs")
    return len(blocks), len(report["evidence"]), len(preservation["files"])


def validate_documents(report):
    status, text = read("docs/scope-status.json"), read("docs/text-map.json")
    step = next(s for s in status["steps"] if s["id"] == "graphics-and-containers")
    current = step["grc_gauge2_checkpoint"]
    validation = read(report["validation_record"])
    require(validation["state"] == "passed" and validation["consumer_record"]["sha256"] == sha(REPORT),
            "Consumer validation differs")
    require(current["record_sha256"] == sha(REPORT)
            and current["validation_sha256"] == sha(report["validation_record"])
            and current["source_result"] == report["source_result"], "Current checkpoint projection differs")
    require(step["active_profile"] == report["catalog"]["profile"]
            and status["next_action"] == step["next_action"] == current["next_action"] == report["next_action"],
            "Active source/action differs")
    require(text["population"]["status"] == "unresolved" and text["population"]["value"] is None
            and text["population"]["resolved_counts"] == {"dialogue_leaf_references": 380,
                "dialogue_physical_strings": 380, "menu_poc_labels": 3}, "Adopted text population changed")
    resources = text["independent_audit"]["resource_counts"]
    require(resources["logical_files"] == 483 and resources["GRC_content_unresolved"] == 52
            and resources["GRC_menu_source_checkpoint"]["scope_rows_unresolved"] == 10,
            "Whole-game inventory changed")
    require(resources["GRC_gauge2_source_checkpoint"]["physical_source_strips"] == 64
            and resources["GRC_gauge2_source_checkpoint"]["translation_units_added"] == 0,
            "Current source counts differ")
    candidate = next(r for r in text["candidates"] if r["asset_id"] == "kof94.disc-file.371")
    require(candidate["profile"] == report["catalog"]["profile"] and candidate["artifact"] == REPORT,
            "Current source candidate differs")
    historical = read(report["preservation"]["document_manifest"])
    copies = {d["path"]: d for d in historical["documents"]}
    for doc in read("work/scope/grc-label-doc-validation.json")["documents"]:
        copy = copies[doc["path"]]
        require(copy["sha256"] == doc["sha256"] == sha(copy["copy_path"]), "Historical label document evidence differs")
    for path in (REPORT, report["validation_record"], report["catalog"]["source_manifest"], report["catalog"]["blocks"]):
        require(path in text["evidence_records"] and (ROOT / path).is_file(), "Current evidence link missing")
    documents = ["README.md", "docs/whole-game-scope.md", "docs/scope-status.json", "docs/text-map.json",
                 "docs/session-handoff-2026-11-16.md"]
    result = {"schema_version": 1, "record_id": "grc-gauge2-document-validation",
              "validated_at": "2026-11-16", "state": "passed",
              "checker": {"path": str(Path(__file__).relative_to(ROOT)),
                          "sha256": sha(str(Path(__file__).relative_to(ROOT)))},
              "documents": [{"path": p, "sha256": sha(p)} for p in documents],
              "consumer_record": {"path": REPORT, "sha256": sha(REPORT)},
              "consumer_validation": {"path": report["validation_record"], "sha256": sha(report["validation_record"])},
              "prior_document_snapshots_verified": 4, "whole_game_translation_units": None,
              "GRC_content_unresolved": 52, "translation_units_added": 0, "next_action": report["next_action"],
              "claim_limit": "Document and saved static evidence agreement only; no normal-play or lifetime claim."}
    save(report["document_validation_record"], result)
    return len(documents)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--documents", action="store_true", help="Verify current documents after consumer validation")
    args = parser.parse_args()
    report = read(REPORT)
    if args.documents:
        count = validate_documents(report)
        print(json.dumps({"state": "passed", "documents": count, "historical_document_snapshots": 4,
                          "translation_units_added": 0, "whole_game_denominator": None}))
        return
    blocks, queries, preserved = validate_source(report)
    checker = str(Path(__file__).relative_to(ROOT))
    result = {"schema_version": 1, "record_id": "grc-gauge2-consumer-validation", "validated_at": "2026-11-16",
              "state": "passed", "consumer_record": {"path": REPORT, "sha256": sha(REPORT)},
              "checker": {"path": checker, "sha256": sha(checker)}, "source_result": report["source_result"],
              "replayed_evidence_records": queries, "fixed_decoder_output": "byte-identical",
              "fixed_transfer_index_cases": blocks, "source_strip_pixel_roundtrip": "byte-identical",
              "upstream_files_and_mtimes_unchanged": preserved, "automated_tests": report["automated_tests"],
              "runtime_verification": "not_run", "product_changes": 0,
              "claim_limit": report["claim_limit"]}
    save(report["validation_record"], result)
    print(json.dumps({"state": "passed", "source_files": 1, "physical_strips": blocks,
                      "fixed_elf_queries": queries, "preserved_files": preserved, "product_changes": 0}))


if __name__ == "__main__":
    main()
