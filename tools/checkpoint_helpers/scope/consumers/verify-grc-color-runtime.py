#!/usr/bin/env python3
"""Verify immutable RGB/S1/S2/reset observations, preservation and current documents."""

import argparse
import configparser
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import zipfile

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "config/source-profile.json").is_file())
BASE = ROOT / "work/scope/grc-color-runtime-2026-11-16"
REPORT = str((BASE / "record.json").relative_to(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from disc import identity


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    path = path if isinstance(path, Path) else ROOT / path
    return json.loads(path.read_text())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def ref(path):
    path = path if isinstance(path, Path) else ROOT / path
    return {"path": str(path.relative_to(ROOT)), **identity(path)}


def reference(item):
    path = ROOT / item["path"]
    actual = identity(path)
    require(actual["sha256"] == item["sha256"] and actual["size_bytes"] == item["size_bytes"],
            "Artifact identity differs: " + item["path"])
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
        require(path.read_bytes() == encoded, "Existing validation differs; preserve it")
    else:
        path.write_bytes(encoded)


def verify_preservation(report):
    preserved = read(reference(report["preservation"]["manifest"]))
    require(len(preserved["files"]) == report["preservation"]["files"] == 10973, "Preservation population differs")
    for item in preserved["files"]:
        path = reference(item)
        require(path.stat().st_mtime_ns == item["mtime_ns"], "Prior file mtime differs: " + item["path"])
    archive = read(reference(report["preservation"]["document_archive"]))
    require(len(archive["files"]) == 5, "Archived current document population differs")
    for item in archive["files"]:
        require(identity(ROOT / item["archive_path"])["sha256"] == item["sha256"], "Archived document differs")
    index = read(reference(report["preservation"]["git_index"]))
    path = reference(index)
    require(path.stat().st_mtime_ns == index["mtime_ns"], "Git index mtime differs")
    staged = subprocess.run(["git", "ls-files", "--stage"], cwd=ROOT, capture_output=True, check=True).stdout
    require(staged == reference(report["preservation"]["git_staging"]).read_bytes(), "Git staging differs")


def verify_runtime(report, captures):
    runtime = report["runtime"]
    launch = read(reference(runtime["launch"]))
    all_references(launch)
    require(not launch["fresh_boot"] and launch["savestate_loads"] == 1 and launch["memory_interventions"] == 0,
            "Restored-state runtime classification differs")
    historical = read(reference(report["historical_name_runtime_checkpoint"]))
    prior_capture = read(ROOT / "work/scope/grc-label-runtime-2026-11-16/states/16-main-menu-return/comparison.json")
    require(launch["statefile_load"] == prior_capture["state"], "Initial immutable MAIN MENU state differs")
    require(launch["artifact"]["sha256"] == report["source_image"]["sha256"]
            and launch["artifact"]["size_bytes"] == report["source_image"]["size_bytes"], "Launched original ISO differs")
    profile = read("config/runtime-profile.json")
    require(launch["emulator"]["version"] == profile["emulator"]["version"] == "2.8.2"
            and launch["bios"]["sha256"] == profile["bios"]["sha256"] == report["observed_runtime"]["bios_sha256"], "Runtime baseline differs")
    require(historical["savestate_version_sha256"] == report["savestate_version_sha256"], "Restored state version differs")
    require(launch["background_environment"] == {"QT_MAC_DISABLE_FOREGROUND_APPLICATION_TRANSFORM": "1", "QT_MAC_SET_RAISE_PROCESS": "0"},
            "Background environment differs")
    settings = configparser.ConfigParser(interpolation=None, strict=False)
    settings.optionxform = str
    settings.read(reference(runtime["settings_at_launch"]))
    for section, key, expected in [("UI", "PauseOnFocusLoss", "false"), ("UI", "StartFullscreen", "false"),
                                    ("Hotkeys", "TogglePause", "Keyboard/F7"), ("Pad1", "Circle", "Keyboard/F10"),
                                    ("Pad1", "Cross", "Keyboard/F11"), ("SPU2/Output", "OutputMuted", "true")]:
        require(settings.get(section, key) == expected, "Background configuration differs")
    boot = reference(runtime["boot_log"]).read_text()
    for text in ["CRC: E74F7C39", "Metal Graphics Driver Info", "Found 1 game patches", "limit24BitDepth to [mode=2]"]:
        require(text in boot, "Runtime log baseline differs: " + text)
    route = [json.loads(line) for line in reference(runtime["route"]).read_text().splitlines()]
    allowed = {"compatible-savestate-load", "background-keyboard-input", "normal-idle", "capture-paused-state", "bounded-state-check"}
    require(all(event["action"] in allowed for event in route), "Unexpected intervention in route")
    require(sum(event["action"] == "compatible-savestate-load" for event in route) == 1, "State load count differs")
    inputs = [event["result"] for event in route if event["action"] == "background-keyboard-input"]
    require(len(inputs) == report["observed_runtime"]["input_batches"] == 90, "Input batch count differs")
    pid = read(BASE / "run/session-status.json")["pid"]
    for item in inputs:
        require(item["pid"] == pid and not item["pcsx2_became_active"]
                and item["foreground_before"]["pid"] != pid and item["foreground_after"]["pid"] != pid,
                "Input activated the target")
        require(item["foreground_before"]["input_source"] == item["foreground_after"]["input_source"], "Input source changed during a batch")
    failed = [event["scene_id"] for event in route if event["action"] == "bounded-state-check" and not event["passed"]]
    require(failed == ["10-s1-selected", "18-main-menu-return"], "Failed scene predictions were dropped or misclassified")
    require([event["scene_id"] for event in route if event["action"] == "capture-paused-state"] == [capture["scene_id"] for capture in captures],
            "Route capture population differs")
    events = [json.loads(line) for line in reference(runtime["background_events"]).read_text().splitlines()]
    exits = [event for event in events if event["event"] == "exit"]
    require(len(exits) == 1, "Supervisor exit population differs")
    final = exits[0]
    require(final["exit_code"] == final["focus_violations"] == 0 and final["focus_samples"] == 19638
            and final["hide_failures"] == 9, "Raw exit/focus/hide observation differs")
    require(not any(event["event"] == "focus-violation" for event in events), "A focus violation was discarded")
    foreground, failure_contexts = None, []
    for event in events:
        if event["event"] in ("launch", "foreground-change"):
            foreground = event["foreground"]
        if event["event"] == "hide" and not event["succeeded"]:
            failure_contexts.append(foreground["bundle_id"])
    require(failure_contexts == ["com.apple.loginwindow"] * 9, "Recorded hide failure context differs")
    stop = read(reference(runtime["stop"]))
    require(stop["supervisor_exit_event"] == final and stop["processes_after"] == {"supervisor": "", "child": ""}
            and stop["capture_hidden_checks"] == 20, "Closed runtime/failure classification differs")
    completion = read(reference(runtime["process_completion"]))
    require(completion["exit_code"] == 0 and json.loads(completion["output"]) == final, "Supervisor completion output differs")
    for capture in captures:
        target = capture["background_status"]["target"]
        require(target["pid"] == pid and target["hidden"] and not target["active"]
                and not any(window.get("kCGWindowIsOnscreen", False) for window in target["windows"]), "Capture was not hidden")
    return {"focus_samples": 19638, "observed_PCSX2_activations": 0, "capture_hidden_checks": 20,
            "input_batches": 90, "input_sources_preserved_per_batch": True, "native_hide_failures_recorded": 9,
            "foreground_pid_changes_during_input_batches": sum(item["foreground_before"]["pid"] != item["foreground_after"]["pid"] for item in inputs),
            "state": "bounded_observations_verified_with_native_hide_attempt_failures",
            "claim_limit": stop["claim_limit"]}


def verify_evidence(report, report_path):
    all_references(report)
    analysis = module("color_analysis_verifier", BASE / "analysis.py")
    session = module("color_session_verifier", BASE / "session.py")
    checkpoint = module("color_checkpoint_verifier", BASE / "checkpoint.py")
    executable, models = analysis.source(), analysis.models()
    require(report["runtime_code_guards"] == analysis.guards(executable)
            and report["runtime_table_guards"] == analysis.table_guards(executable), "Runtime guard population differs")
    require(report["static_route"] == analysis.static_route(executable)
            and report["numeric_code_audit"] == analysis.numeric_audit(executable), "Fixed-code caller/helper audit differs")
    require(report["query_counts"] == {"new": 20, "reused": 6, "total": 26}, "Query population differs")
    for item in report["elf_queries"]:
        query = read(reference(item["record"]))
        require(analysis.replay_query(executable, query) == query["results"], "ELF query replay differs")
        tool = ROOT / query.get("tool_path", "tools/ee_probe.py")
        require(sha(tool.read_bytes()) == query["tool_sha256"], "Query producer differs")
        if "decoder_sha256" in query:
            require(sha((ROOT / "tools/ee_probe.py").read_bytes()) == query["decoder_sha256"], "Instruction decoder differs")
    captures, observations, sources = [], [], {"MENU_S2": 0, "MENU_S2_pixels_with_palette_updates": 0}
    for observation in report["observations"]:
        capture = read(reference(observation["comparison_record"]))
        all_references(capture)
        with zipfile.ZipFile(reference(capture["state"])) as archive:
            ee, screenshot = archive.read("eeMemory.bin"), archive.read("Screenshot.png")
            require(sha(archive.read("PCSX2 Savestate Version.id")) == report["savestate_version_sha256"], "Save state version differs")
        require(sha(ee) == capture["ee_memory_sha256"] and reference(capture["screenshot"]).read_bytes() == screenshot,
                "Original state memory/screenshot identity differs")
        require(reference(capture["buffer"]).read_bytes() == ee[analysis.START:analysis.END]
                and reference(capture["descriptors"]).read_bytes() == ee[analysis.ATLAS:analysis.ATLAS + analysis.STRIDE * analysis.SLOTS]
                and reference(capture["packet_window"]).read_bytes() == ee[0x01B946B0:analysis.ATLAS], "State extraction differs")
        require(capture["analysis"] == session.snapshot(ee), "Capture fields differ from state bytes")
        require(capture["evidence_class"] == "compatible-original-savestate-restoration-followed-by-normal-input", "State provenance was overstated")
        actual = analysis.analyze_state(executable, ee, models)
        require(actual == observation["derived"], "Queued color/source result differs")
        color = actual["color_evidence"]
        if color:
            require(color["object_palette_variant_byte_31"] == color["default_source"]["preset"], "Observed variant and reset preset differ")
        sources[observation["source_class"]] += 1
        captures.append(capture)
        observations.append(observation)
    require(len(captures) == 20 and sources == report["source_state_counts"] == {
        "MENU_S2": 6, "MENU_S2_pixels_with_palette_updates": 14}, "Captured source population differs")
    stats = checkpoint.statistics(observations)
    require(stats == report["color_statistics"] and stats["RGB_queue_states"] == 11
            and stats["queued_digit_tiles"] == 132 and stats["queued_selected_symbol_tiles"] == 44
            and stats["queued_hint_tiles"] == 297 and stats["queued_base_variant_tiles"] == 24
            and stats["queued_target_tiles"] == 497 and stats["sampled_palette_cursors"] == [0], "Color coverage differs")
    require(report["reset_finding"] == checkpoint.reset_finding(observations)
            and report["selection_finding"] == checkpoint.selection_finding(observations), "Edit/reset/selection result differs")
    require(report["next_action"] == checkpoint.NEXT_ACTION and report["claim_limit"] == checkpoint.CLAIM_LIMIT, "Claim limits differ")
    visual = read(reference(report["visual_review"]))
    notes = {item["scene_id"]: item["observation"] for item in visual["observations"]}
    require(len(notes) == 20 and all(notes[item["scene_id"]] == item["visual_observation"] for item in observations), "Visual observation population differs")
    from PIL import Image
    sheets = read(reference(report["contact_sheet_manifest"]))
    require(len(sheets["groups"]) == 5, "Contact sheet population differs")
    reviewed = []
    for group in sheets["groups"]:
        with Image.open(ROOT / group["path"]) as sheet:
            for member in group["members"]:
                with Image.open(ROOT / member["source_path"]) as original:
                    require(original.size == (640, 480) and sheet.crop(member["native_rectangle"]).tobytes() == original.convert("RGBA").tobytes(),
                            "Review sheet does not preserve original pixels")
                reviewed.append(member["scene_id"])
    require(reviewed == [capture["scene_id"] for capture in captures], "Review coverage differs")
    background = verify_runtime(report, captures)
    tests = reference(report["automated_tests"]["log"]).read_text()
    require(re.search(r"Ran 61 tests in [0-9.]+s\s+OK\s*$", tests) is not None
            and report["automated_tests"]["tests"] == 61 and report["automated_tests"]["new_tests"] == 0, "Existing test result differs")
    require(report["population"] == {"restored_normal_input_routes": 1, "captured_states": 20, "RGB_queue_states": 11,
        "character_samples": 2, "edited_palette_entries": 1, "Select_resets_observed": 1,
        "GRC_content_consumer_unresolved": 52, "existing_menu_source_scope_rows_unresolved": 10,
        "whole_game_translation_unit_denominator": None, "translation_units_added": 0, "source_files_added": 0}, "Whole-game scope was changed")
    require(report["product_effect"] == {"original_ISO_modified": False, "product_files_modified": 0,
        "OCR_added": 0, "translations_adopted": 0, "git_staging_changed": False}, "Product scope differs")
    verify_preservation(report)
    return {"schema_version": 1, "state": "passed", "record_id": "grc-color-runtime-validation-2026-11-16",
            "report": ref(report_path), "checker": ref(Path(__file__)), "captured_states_verified": 20,
            "color_statistics": stats, "query_replays": 26, "runtime_code_guards_per_state": 9,
            "runtime_table_guards_per_state": 6, "finite_numeric_caller_evaluations": 192,
            "source_state_counts": sources, "character_palette_bytes_restored": 128,
            "preserved_files_and_mtimes": 10973, "archived_current_documents": 5, "git_index_and_staging_preserved": True,
            "existing_tests": 61, "background_observations": background, "claim_limit": report["claim_limit"]}


def verify_document_semantics(report, validation, updates):
    scope = json.loads(updates["docs/scope-status.json"])
    text = json.loads(updates["docs/text-map.json"])
    original_text = read(BASE / "baseline-documents/docs/text-map.json")
    original_scope = read(BASE / "baseline-documents/docs/scope-status.json")
    require(text["population"] == original_text["population"] and text["population"]["value"] is None
            and text["dialogue_scope"] == original_text["dialogue_scope"], "Translation denominator or adopted dialogue changed")
    counts = text["independent_audit"]["resource_counts"]
    require(counts["GRC_content_unresolved"] == 52 and counts["GRC_menu_source_checkpoint"] == original_text["independent_audit"]["resource_counts"]["GRC_menu_source_checkpoint"],
            "Existing unresolved GRC/menu rows changed")
    require(scope["work_policy"] == original_scope["work_policy"], "Sequential work/preservation policy changed")
    graphics = next(step for step in scope["steps"] if step["id"] == "graphics-and-containers")
    checkpoint = graphics["grc_color_runtime_checkpoint"]
    require(checkpoint["record"] == REPORT and checkpoint["record_sha256"] == validation["report"]["sha256"]
            and checkpoint["next_action"] == report["next_action"] and checkpoint["statistics"] == report["color_statistics"], "Current checkpoint projection differs")
    require(scope["next_action"] == graphics["next_action"] == report["next_action"], "Current next actions differ")
    require(graphics["active_runtime_checker"] == str(Path(__file__).relative_to(ROOT)), "Current checker points to historical evidence")
    for name in ["README.md", "docs/whole-game-scope.md", "docs/session-handoff-2026-11-16.md"]:
        require("497" in updates[name] and "S1/S2" in updates[name] and "저장 상태" in updates[name], "Current prose lacks the bounded color result")
    handoff = updates["docs/session-handoff-2026-11-16.md"]
    require("pcsx2_runtime_background.py" in handoff and "TISSelectInputSource" not in handoff
            and "0x00C00568" in handoff and "52" in handoff and "null" in handoff, "Current resume instructions or limits differ")


def verify_documents(report):
    validation = read(BASE / "validation.json")
    require(validation["state"] == "passed" and validation["report"] == ref(BASE / "record.json"), "Canonical evidence was not verified")
    updater = module("color_document_projection", BASE / "update-documents.py")
    updates = updater.project(report, validation)
    verify_document_semantics(report, validation, updates)
    for name, expected in updates.items():
        require((ROOT / name).read_text() == expected, "Final document differs: " + name)
    return {"schema_version": 1, "state": "passed", "record_id": "grc-color-runtime-current-documents-validation-2026-11-16",
            "report": ref(BASE / "record.json"), "evidence_validation": ref(BASE / "validation.json"),
            "checker": ref(Path(__file__)), "document_update_tool": ref(BASE / "update-documents.py"),
            "documents_verified": [ref(name) for name in updates], "archived_previous_documents": ref(BASE / "baseline-documents/manifest.json"),
            "whole_game_translation_unit_denominator": None, "GRC_content_unresolved": 52,
            "existing_menu_source_scope_rows_unresolved": 10, "state_origin": "one compatible savestate restoration; subsequent normal inputs",
            "claim_limit": report["claim_limit"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--documents", action="store_true")
    parser.add_argument("--report", type=Path, default=BASE / "record.json")
    parser.add_argument("--preflight", action="store_true", help="Verify a preserved draft without freezing validation output")
    args = parser.parse_args()
    path = args.report.resolve()
    require(path.is_relative_to(BASE) and (args.preflight or path == BASE / "record.json"), "Noncanonical records require --preflight")
    report = read(path)
    if args.documents:
        require(not args.preflight, "Document check requires the canonical record")
        result = verify_documents(report)
        freeze(BASE / "documents-validation.json", result)
    else:
        result = verify_evidence(report, path)
        if args.preflight:
            canonical = {**result, "report": {**result["report"], "path": REPORT}}
            updater = module("color_document_preflight", BASE / "update-documents.py")
            verify_document_semantics(report, canonical, updater.project(report, canonical))
        else:
            freeze(BASE / "validation.json", result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
