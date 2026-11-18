#!/usr/bin/env python3
"""Replay frozen dispatch and normal-input shared-buffer evidence.

This reads source assets and target-produced PCSX2 states. It neither runs nor
edits the emulator. Exact instruction timing and full route coverage are not
established by saved scenes.
"""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import zipfile

ROOT = next(parent for parent in Path(__file__).resolve().parents
            if (parent / "config/source-profile.json").is_file()
            and (parent / "tools/ee_probe.py").is_file())
sys.path.insert(0, str(ROOT / "tools"))
from disc import identity
from ee_probe import Executable
import grc_graphics_catalog as catalog

BASE = ROOT / "work/scope/grc-shared-runtime-2026-11-16"
REPORT = "work/scope/consumers/grc-shared-runtime-consumers.json"
START, END, PALETTE = 0x01C86300, 0x01CA6700, 1024


def read(path):
    return json.loads((ROOT / path).read_text())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def reference(item):
    path = ROOT / item["path"]
    actual = identity(path)
    require(actual["sha256"] == item["sha256"], "Identity differs: " + item["path"])
    if "size_bytes" in item:
        require(actual["size_bytes"] == item["size_bytes"], "Size differs: " + item["path"])
    return path


def save(path, value):
    raw = (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()
    if path.exists():
        require(path.read_bytes() == raw, "Existing validation baseline differs")
    else:
        path.write_bytes(raw)


def descriptor_rows(data):
    require(len(data) == 160 * 256, "Descriptor observation extent differs")
    rows = []
    for slot in range(256):
        fields = struct.unpack_from("<40I", data, slot * 160)
        if fields[34] == START and fields[35] == START + PALETTE:
            width, height, index = fields[28], fields[29], fields[32]
            rows.append({"slot": slot, "flags": fields[0],
                         "active_bit": bool(fields[0] & 1),
                         "upload_bit": bool(fields[0] & 4),
                         "width": width, "height": height, "index": index,
                         "palette_base": fields[34], "pixel_base": fields[35],
                         "psm": fields[38],
                         "computed_source_pointer": fields[35] + index * width * height})
    return rows


def verify_evidence(report):
    reference(report["source_checkpoint"])
    prior = read(report["source_checkpoint"]["path"])
    require(prior["source_image"] == report["source_image"]
            and prior["source_asset"] == report["source_asset"], "Source revision differs")
    data = reference(report["elf_cache"]).read_bytes()
    require(sha(data) == report["source_asset"]["sha256"], "ELF source identity differs")
    ee_elf = Executable(data)
    models = {}
    for model in report["source_models"]:
        reference(model["manifest"])
        records = read(model["manifest"]["path"])["files"]
        record = next(row for row in records if row["source"]["file_id"] == model["file_id"])
        decoded = catalog.verify_asset(record, ROOT / model["output_dir"])
        require(sha(decoded) == model["original_decoded_sha256"]
                and len(decoded) == END - START, "Decoded source differs")
        postload = b"\0" * 4 + decoded[4:]
        require(postload == reference(model["postload"]).read_bytes(), "Four-byte load model differs")
        models[model["name"]] = postload
    for query_ref in report["elf_queries"]:
        query = read(str(reference(query_ref).relative_to(ROOT)))
        require(query["source_asset"] == report["source_asset"], "Query source differs")
        require(sha((ROOT / query["tool_path"]).read_bytes()) == query["tool_sha256"]
                and sha((ROOT / "tools/ee_probe.py").read_bytes()) == query["decoder_sha256"],
                "Query tool identity differs")
        command, values = query["query"]["command"], query["query"]["values"]
        if command == "disasm":
            actual = ee_elf.disassemble(*values)
        elif command == "references":
            actual = [ee_elf.references(value) for value in values]
        elif command == "raw-range":
            start, size = values
            raw = data[ee_elf.offset(start, size):ee_elf.offset(start, size) + size]
            actual = {"raw_hex": raw.hex(), "sha256": sha(raw)}
        else:
            raise ValueError("Unsupported saved query")
        require(actual == query["results"], "ELF query replay differs: " + query_ref["path"])
    guards = []
    for guard in report["runtime_code_guards"]:
        start, size = guard["start"], guard["size_bytes"]
        raw = data[ee_elf.offset(start, size):ee_elf.offset(start, size) + size]
        require(sha(raw) == guard["sha256"], "Static/runtime code guard differs")
        guards.append((start, raw))
    by_scene = {}
    for scene in report["observations"]:
        record = read(str(reference(scene["record"]).relative_to(ROOT)))
        with zipfile.ZipFile(reference(record["state"])) as archive:
            require(archive.getinfo("eeMemory.bin").file_size == 32 * 1024 * 1024,
                    "EE state size differs")
            ee = archive.read("eeMemory.bin")
            screenshot = archive.read("Screenshot.png")
            require(sha(archive.read("PCSX2 Savestate Version.id")) == report["savestate_version_sha256"],
                    "State format version differs")
        require(sha(ee) == record["ee_memory_sha256"], "EE state identity differs")
        require(screenshot == reference(record["screenshot"]).read_bytes(), "State screenshot differs")
        shared = ee[START:END]
        require(shared == reference(record["buffer"]).read_bytes(), "Shared buffer extraction differs")
        model = models[scene["expected_source"]]
        require(shared == model, "Observed source occupancy differs: " + scene["scene_id"])
        require(record["analysis"]["shared_sha256"] == sha(shared)
                and record["analysis"]["pixels_sha256"] == sha(shared[PALETTE:])
                and record["analysis"]["palette_sha256"] == sha(shared[:PALETTE]),
                "Source/palette/pixel classification differs")
        for name, expected in models.items():
            comparison = record["analysis"]["comparisons"][name]
            offsets = [i for i in range(PALETTE) if shared[i] != expected[i]]
            require(comparison["whole_postload_match"] == (shared == expected)
                    and comparison["pixel_match"] == (shared[PALETTE:] == expected[PALETTE:])
                    and comparison["palette_difference_offsets"] == offsets
                    and comparison["different_palette_bytes"] == len(offsets)
                    and comparison["different_pixel_bytes"] == sum(a != b for a, b in zip(shared[PALETTE:], expected[PALETTE:])),
                    "Classification comparison differs")
        for field in record["analysis"]["state_fields"].values():
            address = int(field["address"], 16)
            size = 2 if address == 0x0053C480 else 4 if address == 0x00557E70 else 1
            require(int.from_bytes(ee[address:address + size], "little") == field["value"],
                    "Observed state field differs")
        for start, raw in guards:
            require(ee[start:start + len(raw)] == raw, "Runtime instruction bytes differ")
        descriptors = ee[0x01B5C570:0x01B5C570 + 160 * 256]
        require(descriptors == reference(record["descriptors"]).read_bytes(), "Descriptor extraction differs")
        by_scene[scene["scene_id"]] = {"source": scene["expected_source"],
                                       "fields": record["analysis"]["state_fields"],
                                       "descriptors": descriptor_rows(descriptors)}
    consumer = report["runtime_consumer"]
    require(by_scene[consumer["scene_id"]]["descriptors"] == consumer["descriptors"],
            "Observed name descriptors differ")
    require([(row["slot"], row["index"], row["width"], row["height"], row["psm"], row["flags"])
             for row in consumer["descriptors"]] == [(25, 0, 128, 16, 19, 5), (26, 32, 128, 16, 19, 5)],
            "Frozen scoped name-consumer observation differs")
    require([by_scene[scene]["source"] for scene in report["transition_scene_ids"]]
            == ["MENU_S2", "GAUGE_2", "GAUGE_2", "GAUGE_2", "GAUGE_2", "GAUGE_2", "MENU_S2"],
            "Observed transition sequence differs")
    launch = read(str(reference(report["runtime"]["launch"]).relative_to(ROOT)))
    require(launch["fresh_boot"] and launch["savestate_loads"] == launch["memory_interventions"] == 0,
            "Run prerequisites differ")
    require({k: launch["artifact"][k] for k in report["source_image"]} == report["source_image"],
            "Launched image revision differs")
    for item in launch["initial_runtime_files"]:
        require("/sstates/" not in item["path"] and "/memcards/" not in item["path"],
                "Initial runtime was not empty")
    reference(launch["configuration"])
    reference(launch["emulator"])
    reference(launch["launch_helper"])
    require(sha((ROOT / launch["input_helper"]["source"]).read_bytes()) == launch["input_helper"]["source_sha256"],
            "Normal-input source differs")
    for item in report["runtime"]["files"]:
        reference(item)
    ledger = [json.loads(line) for line in reference(report["runtime"]["route"]).read_text().splitlines()]
    captures = [row for row in ledger if row["action"] == "capture-paused-state"]
    require([row["scene_id"] for row in captures] == [row["scene_id"] for row in report["observations"]],
            "Input/state ledger differs")
    for row in ledger:
        if row["action"] == "normal-keyboard-input":
            require(row["returncode"] == 0 and set(row["keys"]) <= {36, 37, 40, 49, 100, 122, 123, 124, 125, 126},
                    "Unexpected or failed runtime input")
    boot = reference(report["runtime"]["boot_log"]).read_text(errors="replace")
    require("Game CRC = E74F7C39" in boot and "PCSX2 v2.8.2" in boot
            and "Found 1 game patches" in boot and "limit24BitDepth" in boot
            and boot.count("Zipping save state to '") == len(report["observations"]),
            "Artifact/emulator/capture log differs")
    for item in report["artifact_identities"]:
        reference(item)
    preservation = read(str(reference(report["preservation"]["manifest"]).relative_to(ROOT)))
    for item in preservation["files"]:
        path = reference(item)
        require(path.stat().st_mtime_ns == item["mtime_ns"], "Old evidence mtime differs: " + item["path"])
    tests = reference(report["tests"]["log"]).read_text()
    require("Ran 61 tests" in tests and tests.rstrip().endswith("OK"), "Existing test result differs")
    require(report["population"]["whole_game_translation_units"] is None
            and report["population"]["GRC_content_consumer_unresolved"] == 52
            and report["population"]["existing_menu_source_scope_rows_unresolved"] == 10
            and report["product_changes"] == report["translation_units_added"] == report["new_ocr_batches"] == 0,
            "Scope or product-effect claim differs")
    result = {"schema_version": 1, "record_id": "grc-shared-runtime-validation-2026-11-16",
              "state": "passed", "report": {"path": REPORT, **identity(ROOT / REPORT)},
              "checker": {"path": str(Path(__file__).relative_to(ROOT)), **identity(Path(__file__))},
              "replayed_elf_queries": len(report["elf_queries"]),
              "normal_input_states_verified": len(report["observations"]),
              "full_shared_buffer_matches": len(report["observations"]),
              "compared_bytes_per_state": END - START,
              "observed_active_name_descriptors": len(consumer["descriptors"]),
              "runtime_code_guards_per_state": len(guards),
              "old_files_and_mtimes_unchanged": len(preservation["files"]),
              "existing_tests_passed": 61, "new_tests": 0,
              "product_changes": 0, "translation_units_added": 0,
              "claim_limit": report["claim_limit"]}
    save(BASE / "validation.json", result)
    return result


def verify_documents(report):
    validation = read("work/scope/grc-shared-runtime-2026-11-16/validation.json")
    require(validation["state"] == "passed", "Runtime evidence validation missing")
    reference(validation["report"])
    reference(validation["checker"])
    scope = read("docs/scope-status.json")
    graphics = next(row for row in scope["steps"] if row["id"] == "graphics-and-containers")
    checkpoint = graphics["grc_shared_runtime_checkpoint"]
    require(checkpoint["record"] == REPORT and checkpoint["record_sha256"] == sha((ROOT / REPORT).read_bytes())
            and checkpoint["states_verified"] == validation["normal_input_states_verified"]
            and checkpoint["queries_replayed"] == validation["replayed_elf_queries"]
            and checkpoint["preserved_files_and_mtimes"] == validation["old_files_and_mtimes_unchanged"],
            "Current scope projection differs")
    require(scope["next_action"] == graphics["next_action"] == report["next_action"],
            "Current next action differs")
    text_map = read("docs/text-map.json")
    require(REPORT in text_map["evidence_records"], "Text-map evidence link missing")
    for path in ("README.md", "docs/whole-game-scope.md", "docs/session-handoff-2026-11-16.md"):
        text = (ROOT / path).read_text()
        require("PRACTICE" in text and "MENU_S2" in text and "GAUGE_2" in text,
                "Current runtime finding missing: " + path)
    index = read("work/scope/grc-shared-runtime-2026-11-16/git-index-before-documents.json")
    require(identity(ROOT / ".git/index")["sha256"] == index["sha256"], "Original Git staging changed")
    result = {"schema_version": 1, "record_id": "grc-shared-runtime-documents-validation-2026-11-16",
              "state": "passed", "report": validation["report"],
              "runtime_validation": {"path": str((BASE / "validation.json").relative_to(ROOT)),
                                     **identity(BASE / "validation.json")},
              "checker": validation["checker"],
              "documents": [{"path": path, **identity(ROOT / path)} for path in
                            ("README.md", "docs/scope-status.json", "docs/text-map.json",
                             "docs/whole-game-scope.md", "docs/session-handoff-2026-11-16.md")],
              "original_git_index_unchanged": True,
              "claim_limit": "Current projections agree with this bounded normal-input checkpoint; historical validations remain tied to archived documents."}
    save(BASE / "documents-validation.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--documents", action="store_true")
    args = parser.parse_args()
    try:
        report = read(REPORT)
        result = verify_documents(report) if args.documents else verify_evidence(report)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as error:
        print("error:", error, file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
