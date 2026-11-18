#!/usr/bin/env python3
"""Verify frozen normal CHARACTER SETTING name evidence and current documents."""

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import zipfile

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "config/source-profile.json").is_file())
BASE = ROOT / "work/scope/grc-label-runtime-2026-11-16"
REPORT = str((BASE / "record.json").relative_to(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from disc import identity


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads((ROOT / path).read_text())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def reference(item):
    path = ROOT / item["path"]
    actual = identity(path)
    require(actual["sha256"] == item["sha256"], "Artifact identity differs: " + item["path"])
    if "size_bytes" in item:
        require(actual["size_bytes"] == item["size_bytes"], "Artifact size differs: " + item["path"])
    return path


def all_references(value):
    if isinstance(value, dict):
        if "path" in value and "sha256" in value:
            reference(value)
        else:
            for item in value.values():
                all_references(item)
    elif isinstance(value, list):
        for item in value:
            all_references(item)


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def freeze(path, value):
    encoded = (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()
    if path.exists():
        require(path.read_bytes() == encoded, "Existing validation baseline differs: " + str(path))
    else:
        path.write_bytes(encoded)


def verify_evidence(report):
    all_references(report)
    analysis = module("label_analysis", BASE / "analysis.py")
    session = module("label_session", BASE / "session.py")
    executable, models = analysis.source(), analysis.models()
    require(report["runtime_code_guards"] == analysis.guards(executable), "Code guard population differs")
    require(report["static_route"] == analysis.static_route(executable), "Inspected route/branch result differs")
    require(report["query_counts"] == {"new": 19, "reused": 12, "total": 31}, "Query counts differ")
    for item in report["elf_queries"]:
        path = reference(item["record"])
        query = json.loads(path.read_text())
        require(analysis.replay_query(executable, query) == query["results"], "ELF query differs: " + item["record"]["path"])
        tool = query.get("tool_path", "tools/ee_probe.py")
        require(sha((ROOT / tool).read_bytes()) == query["tool_sha256"], "Query tool changed: " + tool)
        if "decoder_sha256" in query:
            require(sha((ROOT / "tools/ee_probe.py").read_bytes()) == query["decoder_sha256"], "Instruction decoder changed")
    names, glyph_calls, descriptor_count, indices, codes, callbacks = 0, 0, 0, set(), set(), set()
    source_counts = {"GAUGE_2": 0, "MENU_S2": 0, "MENU_S2_pixels_with_palette_updates": 0}
    for observation in report["observations"]:
        record = json.loads(reference(observation["comparison_record"]).read_text())
        with zipfile.ZipFile(reference(record["state"])) as archive:
            ee = archive.read("eeMemory.bin")
            screenshot = archive.read("Screenshot.png")
            require(sha(archive.read("PCSX2 Savestate Version.id")) == report["savestate_version_sha256"], "Savestate version differs")
        require(sha(ee) == record["ee_memory_sha256"], "EE memory identity differs")
        require(reference(record["screenshot"]).read_bytes() == screenshot, "Screenshot is not the archived state image")
        require(reference(record["buffer"]).read_bytes() == ee[analysis.START:analysis.END], "Shared buffer extraction differs")
        require(reference(record["descriptors"]).read_bytes() == ee[analysis.ATLAS:analysis.ATLAS + analysis.STRIDE * analysis.SLOTS], "Atlas extraction differs")
        require(reference(record["packet_window"]).read_bytes() == ee[0x01B946B0:analysis.ATLAS], "Packet-memory window differs")
        require(record["analysis"] == session.snapshot_analysis(ee), "Capture metadata differs from state bytes")
        actual = analysis.analyze_state(executable, ee, models)
        require(actual == observation["derived"], "Queued name/source result differs")
        source_counts[observation["source_class"]] += 1
        menu = actual["comparisons"]["MENU_S2"]
        if observation["source_class"] == "GAUGE_2":
            require(actual["comparisons"]["GAUGE_2"]["whole_match"], "GAUGE_2 state differs")
        elif observation["source_class"] == "MENU_S2":
            require(menu["whole_match"], "Original MENU_S2 state differs")
        else:
            require(menu["pixel_match"] and menu["palette_difference_offsets"] == list(range(7, 1024, 4))
                    and menu["palette_difference_value_pairs"] == [[0, 128], [4, 128]], "Palette update classification differs")
        name = actual["name_evidence"]
        if name:
            names += 1
            indices.add(name["index"])
            callbacks.add(actual["dispatch_callback"])
            glyph_calls += name["glyph_calls"]
            descriptor_count += name["matched_queued_descriptors"]
            codes.update(c["source_code"] for c in name["machine_calls"])
    stats = {"name_states": names, "sampled_name_indices": sorted(indices), "sampled_name_indices_count": len(indices),
             "observed_callbacks": sorted(callbacks), "padded_name_bytes_consumed": names * 22,
             "glyph_calls": glyph_calls, "queued_name_descriptors": descriptor_count,
             "sampled_source_codes": sorted(codes), "sampled_source_codes_count": len(codes)}
    require(stats == report["name_statistics"], "Name statistics differ")
    require(source_counts == report["source_state_counts"] == {
        "GAUGE_2": 2, "MENU_S2": 4, "MENU_S2_pixels_with_palette_updates": 10}, "Source-state population differs")
    require(len(report["observations"]) == 16 and names == 10 and descriptor_count == 162,
            "Bounded state/name coverage differs")
    scene_by_id = {o["scene_id"]: o for o in report["observations"]}
    require([scene_by_id[n]["derived"]["name_evidence"]["index"] for n in
             ["10-before-wrap", "11-index-25", "12-index-zero"]] == [0, 25, 0], "Observed index wrap differs")
    require(scene_by_id["08-heavy-d"]["derived"]["name_evidence"]["source_label"] == "BENIMARU NIKAIDO"
            and scene_by_id["14-after-character-setting"]["derived"]["dispatch_callback"] == 0x00215BD0,
            "Unreached planned scene labels were mistaken for observations")
    launch = json.loads(reference(report["runtime"]["launch"]).read_text())
    profile = read("config/runtime-profile.json")
    require(launch["fresh_boot"] and launch["savestate_loads"] == launch["memory_interventions"] == 0,
            "Fresh normal-input baseline differs")
    require(launch["artifact"]["sha256"] == report["source_image"]["sha256"], "Launched source differs")
    require(identity(Path(launch["emulator"]["path"])) == {k: launch["emulator"][k] for k in ["size_bytes", "sha256"]}, "Emulator binary changed")
    require(profile["emulator"]["version"] == "2.8.2" and profile["bios"]["sha256"] == report["observed_runtime"]["bios_sha256"], "Runtime profile differs")
    require(launch["input_helper"]["source_sha256"] == sha((ROOT / launch["input_helper"]["source"]).read_bytes()), "Input source changed")
    require(launch["launch_helper"]["sha256"] == sha((BASE / "session.py").read_bytes()), "Launch/capture helper changed after boot")
    route = [json.loads(line) for line in reference(report["runtime"]["route"]).read_text().splitlines()]
    captures = [e for e in route if e["action"] == "capture-paused-state"]
    require([e["scene_id"] for e in captures] == [o["scene_id"] for o in report["observations"]], "Capture order differs")
    allowed = {"fresh-boot", "normal-keyboard-input", "normal-idle", "capture-paused-state", "stop-isolated-runtime"}
    require(all(e["action"] in allowed for e in route), "Unexpected route intervention")
    for event in route:
        if event["action"] == "normal-keyboard-input":
            require(event["returncode"] == 0 and set(event["keys"]) <= {36, 37, 40, 49, 122, 123, 124, 125, 126}, "Unexpected/failed input or state load")
    log = reference(report["runtime"]["boot_log"]).read_text()
    for token in ["PCSX2 v2.8.2", "Japan   v02.00", "Game CRC = E74F7C39", "Metal Graphics Driver Info", "Found 1 game patches", "limit24BitDepth to [mode=2]"]:
        require(token in log, "Boot/runtime identity evidence missing: " + token)
    require("Loading save state from" not in log, "State load observed")
    stop = json.loads(reference(report["runtime"]["stop"]).read_text())
    completion = json.loads(reference(report["runtime"]["process_completion"]).read_text())
    require(stop["pid"] == launch["pid"] == completion["pid"] and stop["isolated_runtime_stopped"]
            and completion["exit_code"] == 0, "Isolated run did not stop successfully")
    tests = reference(report["automated_tests"]["log"]).read_text()
    require(re.search(r"\nRan 61 tests in [^\n]+\n\nOK\s*\Z", tests) is not None, "Passing 61-test record missing")
    preservation = json.loads(reference(report["preservation"]["manifest"]).read_text())
    for item in preservation["files"]:
        path = reference(item)
        require(path.stat().st_mtime_ns == item["mtime_ns"], "Old file mtime differs: " + item["path"])
    archive = json.loads(reference(report["preservation"]["document_archive"]).read_text())
    for item in archive["files"]:
        require(sha((ROOT / item["archive_path"]).read_bytes()) == item["sha256"], "Historical document archive differs")
    index = read(str((BASE / "git-index-before.json").relative_to(ROOT)))
    require(sha((ROOT / ".git/index").read_bytes()) == index["sha256"], "Original Git staging changed")
    require(report["population"] == {"normal_routes_verified": 1, "normal_input_states_verified": 16,
                                     "physical_name_slots": 26, "sampled_name_indices": 6,
                                     "GRC_content_consumer_unresolved": 52,
                                     "existing_menu_source_scope_rows_unresolved": 10,
                                     "translation_units_added": 0, "source_files_added": 0}, "Scope population changed")
    validation = {"schema_version": 1, "record_id": "grc-label-runtime-validation-2026-11-16",
                  "validated_at": "2026-11-16", "state": "passed",
                  "report": {"path": REPORT, **identity(ROOT / REPORT)},
                  "checker": {"path": str(Path(__file__).relative_to(ROOT)), **identity(Path(__file__))},
                  "normal_input_states_verified": 16, "name_states_verified": names,
                  "new_elf_queries_replayed": 19, "reused_elf_queries_replayed": 12,
                  "replayed_elf_queries": 31, "runtime_code_guards_per_state": len(report["runtime_code_guards"]),
                  "queued_name_descriptors_verified": descriptor_count, "name_statistics": stats,
                  "source_state_counts": source_counts, "old_files_and_mtimes_unchanged": len(preservation["files"]),
                  "automated_tests": 61, "population": report["population"], "claim_limit": report["claim_limit"]}
    freeze(BASE / "validation.json", validation)
    return validation


def verify_documents(report):
    validation = read(str((BASE / "validation.json").relative_to(ROOT)))
    require(validation["state"] == "passed" and validation["report"]["sha256"] == sha((ROOT / REPORT).read_bytes()), "Evidence validation differs")
    scope, text = read("docs/scope-status.json"), read("docs/text-map.json")
    graphics = next(r for r in scope["steps"] if r["id"] == "graphics-and-containers")
    checkpoint = graphics["grc_label_runtime_checkpoint"]
    require(checkpoint["record"] == REPORT and checkpoint["record_sha256"] == validation["report"]["sha256"]
            and checkpoint["validation_sha256"] == sha((BASE / "validation.json").read_bytes()), "Current checkpoint identity differs")
    require(checkpoint["states_verified"] == 16 and checkpoint["name_states_verified"] == 10
            and checkpoint["queued_name_descriptors_verified"] == 162
            and checkpoint["queries_replayed"] == 31 and checkpoint["preserved_files_and_mtimes"] == 10731,
            "Current document counts differ")
    require(scope["next_action"] == graphics["next_action"] == checkpoint["next_action"] == report["next_action"], "Current next action differs")
    require(scope["evidence_baseline"]["grc_label_runtime"] == REPORT
            and scope["validation"]["current_document_validation_record"] == report["document_validation_record"], "Current document evidence link differs")
    counts = text["independent_audit"]["resource_counts"]
    current = counts["GRC_label_runtime_checkpoint"]
    require(current["record"] == REPORT and current["normal_input_states_verified"] == 16
            and current["queued_name_descriptors_verified"] == 162 and current["sampled_name_indices"] == [0, 1, 2, 7, 9, 25], "Text-map runtime projection differs")
    baseline = read(str((BASE / "baseline-documents/docs/text-map.json").relative_to(ROOT)))
    require(text["population"] == baseline["population"] and counts["GRC_content_unresolved"] == 52,
            "Whole-game denominator/unresolved population changed")
    original = read(str((BASE / "baseline-documents/docs/scope-status.json").relative_to(ROOT)))
    require(scope["state"] == original["state"] and graphics["state"] == "in_progress", "Bounded result was mistaken for product completion")
    for name in ["grc_label_checkpoint", "grc_shared_runtime_checkpoint"]:
        require(graphics[name]["normal_runtime_followup_record"] == REPORT, "Historical follow-up link differs")
    for name in ["README.md", "docs/whole-game-scope.md", "docs/session-handoff-2026-11-16.md"]:
        value = (ROOT / name).read_text()
        require("CHARACTER SETTING" in value, "Current UI route missing from " + name)
    handoff = (ROOT / "docs/session-handoff-2026-11-16.md").read_text()
    require("kof94.session-handoff.2026-11-16-label-runtime" in handoff and "verify-grc-label-runtime.py --documents" in handoff,
            "Current handoff/checker differs")
    require(sha((ROOT / ".git/index").read_bytes()) == read(str((BASE / "git-index-before.json").relative_to(ROOT)))["sha256"], "Original Git staging changed")
    documents = ["README.md", "docs/whole-game-scope.md", "docs/scope-status.json", "docs/text-map.json", "docs/session-handoff-2026-11-16.md"]
    result = {"schema_version": 1, "record_id": "grc-label-runtime-documents-validation-2026-11-16",
              "state": "passed", "validated_at": "2026-11-16", "report": validation["report"],
              "evidence_validation": {"path": str((BASE / "validation.json").relative_to(ROOT)), **identity(BASE / "validation.json")},
              "documents": [{"path": p, **identity(ROOT / p)} for p in documents],
              "historical_documents": report["preservation"]["document_archive"],
              "whole_game_population_unchanged": True, "git_staging_unchanged": True,
              "claim_limit": "Current projections match this bounded name/UI route. Earlier validations remain tied to their archived documents."}
    freeze(BASE / "documents-validation.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--documents", action="store_true")
    args = parser.parse_args()
    try:
        report = read(REPORT)
        result = verify_documents(report) if args.documents else verify_evidence(report)
        print(json.dumps({k: result[k] for k in ["state", "normal_input_states_verified", "name_states_verified",
                                               "replayed_elf_queries", "queued_name_descriptors_verified",
                                               "old_files_and_mtimes_unchanged"] if k in result}, ensure_ascii=False))
    except (ValueError, KeyError, OSError) as exc:
        print("error:", exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
