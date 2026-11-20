#!/usr/bin/env python3
"""Launch an isolated macOS PCSX2 test, hidden and without activating it."""

import argparse
import configparser
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess

from configure_pcsx2 import ROOT, DEFAULT_EMULATOR, RUNTIME_PROFILE, configure
from disc import PROFILE, identity, verify


BACKGROUND_ENV = {
    "QT_MAC_DISABLE_FOREGROUND_APPLICATION_TRANSFORM": "1",
    "QT_MAC_SET_RAISE_PROCESS": "0",
}
KEYCODES = {
    "Start": 36, "Select": 51, "Up": 126, "Down": 125,
    "Left": 123, "Right": 124, "Circle": 109, "Cross": 103,
    "Square": 111, "Triangle": 105, "TogglePause": 98,
    "SaveStateToSlot": 122, "Screenshot": 100,
}


def write_new(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def configure_background(bios, emulator, data_parent):
    """Configure only a new runtime; the user's other PCSX2 settings are untouched."""
    if not data_parent.resolve().is_relative_to((ROOT / "work").resolve()):
        raise ValueError("Background test data must be in a new work/ folder")
    if (data_parent / "PCSX2/inis/PCSX2.ini").exists():
        raise ValueError("Refusing to reconfigure an existing runtime")
    os.environ.update(BACKGROUND_ENV)
    result = configure(bios, emulator, data_parent)
    ini = data_parent / "PCSX2/inis/PCSX2.ini"
    settings = configparser.ConfigParser(interpolation=None, strict=False)
    settings.optionxform = str
    settings.read(ini, encoding="utf-8")
    settings["UI"].update({
        "PauseOnFocusLoss": "false", "StartFullscreen": "false",
        "StartPaused": "false", "RenderToSeparateWindow": "true",
        "HideMainWindowWhenRunning": "true", "ConfirmShutdown": "false",
        "InhibitScreensaver": "false",
    })
    settings["EmuCore"]["UseSavestateSelector"] = "false"
    # v2: PINE socket for read-only memory polling in this isolated run only.
    settings["EmuCore"]["EnablePINE"] = "false"
    settings["EmuCore"]["PINESlot"] = "28211"
    for button, key in {"Circle": "F10", "Cross": "F11", "Square": "F12", "Triangle": "F13"}.items():
        settings["Pad1"][button] = "Keyboard/" + key
    settings["Hotkeys"]["TogglePause"] = "Keyboard/F7"
    settings["SPU2/Output"]["OutputMuted"] = "true"
    with ini.open("w", encoding="utf-8") as stream:
        settings.write(stream)
    check = subprocess.run([str(emulator), "-datapath", str(data_parent.resolve()), "-testconfig"],
                           capture_output=True, text=True, timeout=45)
    if check.returncode:
        raise ValueError("Background configuration check failed: " + check.stderr[-2000:])
    return {**result, "background_settings_check": "passed", "keycodes": KEYCODES}


def launch(iso, emulator, data_parent, log, statefile=None):
    """Supervise the hidden child; session-status.json contains its actual PID."""
    data_parent = data_parent.resolve()
    run_dir = data_parent.parent
    if not data_parent.is_relative_to((ROOT / "work").resolve()):
        raise ValueError("Background runtime must be isolated in work/")
    if (run_dir / "launch.json").exists():
        raise ValueError("Run already has launch evidence; choose a new folder")
    ini = data_parent / "PCSX2/inis/PCSX2.ini"
    settings = configparser.ConfigParser(interpolation=None, strict=False)
    settings.optionxform = str
    settings.read(ini, encoding="utf-8")
    for section, key, value in [("UI", "PauseOnFocusLoss", "false"),
                                ("UI", "StartFullscreen", "false"),
                                ("Hotkeys", "TogglePause", "Keyboard/F7"),
                                ("Pad1", "Circle", "Keyboard/F10"),
                                ("Pad1", "Cross", "Keyboard/F11")]:
        if settings.get(section, key, fallback=None) != value:
            raise ValueError(f"Background setting differs: {section}/{key}")
    profile = json.loads(RUNTIME_PROFILE.read_text(encoding="utf-8"))
    bios = Path(settings["Folders"]["Bios"]) / settings["Filenames"]["BIOS"]
    if identity(bios) != {key: profile["bios"][key] for key in ("size_bytes", "sha256")}:
        raise ValueError("Runtime BIOS differs from the baseline")
    version = subprocess.run([str(emulator), "-version"], capture_output=True, text=True, timeout=30)
    if f"PCSX2 v{profile['emulator']['version']}" not in version.stdout + version.stderr:
        raise ValueError("PCSX2 version differs from the runtime profile")
    source = verify(iso, PROFILE)
    swift_source = ROOT / "tools/pcsx2_background_v2.swift"
    frozen_source = run_dir / swift_source.name
    shutil.copyfile(swift_source, frozen_source)
    shutil.copyfile(Path(__file__), run_dir / Path(__file__).name)
    helper = run_dir / "pcsx2-background"
    subprocess.run(["swiftc", "-O", str(frozen_source), "-o", str(helper)], check=True, timeout=60)
    snapshot = run_dir / "settings-at-launch.ini"
    shutil.copyfile(ini, snapshot)
    arguments = ["-datapath", str(data_parent), "-nogui", "-fastboot", "-nofullscreen",
                 "-logfile", str(log.resolve())]
    state = None
    if statefile is not None:
        statefile = statefile.resolve(strict=True)
        state = {"path": str(statefile.relative_to(ROOT)), **identity(statefile)}
        arguments += ["-statefile", str(statefile)]
    arguments += ["--", str(iso.resolve(strict=True))]
    record = {
        "schema_version": 1, "started_utc": datetime.now(timezone.utc).isoformat(),
        "supervisor_pid": os.getpid(), "child_status_file": "session-status.json",
        "artifact": {"path": str(iso.relative_to(ROOT)), **source},
        "emulator": {"path": str(emulator), **identity(emulator), "version": profile["emulator"]["version"]},
        "bios": {"path": str(bios.relative_to(ROOT)), **identity(bios)},
        "configuration": {"path": str(snapshot.relative_to(ROOT)), **identity(snapshot)},
        "runtime_helper": {"path": str((run_dir / Path(__file__).name).relative_to(ROOT)),
                           **identity(run_dir / Path(__file__).name)},
        "swift_source": {"path": str(frozen_source.relative_to(ROOT)), **identity(frozen_source)},
        "input_helper": {"path": str(helper.relative_to(ROOT)), **identity(helper)},
        "background_environment": BACKGROUND_ENV, "arguments": arguments,
        "statefile_load": state, "fresh_boot": state is None, "savestate_loads": int(state is not None),
        "memory_interventions": 0, "keycodes": KEYCODES,
        "claim_limit": "Background automation check. Restoring a save state does not establish normal-play reachability.",
    }
    write_new(run_dir / "launch.json", record)
    os.execv(str(helper), [str(helper), "run", str(emulator.resolve()),
                          str(run_dir / "child.log"), str(run_dir / "background-events.jsonl"),
                          str(run_dir / "session-status.json"), "--", *arguments])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", required=True, type=Path, help="New isolated folder under work/")
    parser.add_argument("--bios", type=Path, default=ROOT / "bios/Scph70000.bin")
    parser.add_argument("--emulator", type=Path, default=DEFAULT_EMULATOR)
    parser.add_argument("--statefile", type=Path)
    args = parser.parse_args()
    run_dir = args.run_dir.resolve()
    if not run_dir.is_relative_to((ROOT / "work").resolve()):
        parser.error("--run-dir must be in work/")
    candidates = list(ROOT.glob("*.iso"))
    if len(candidates) != 1:
        parser.error("Expected one registered original ISO")
    run_dir.mkdir(parents=True, exist_ok=False)
    configured = configure_background(args.bios.resolve(strict=True), args.emulator, run_dir / "runtime-data")
    write_new(run_dir / "configuration-check.json", configured)
    launch(candidates[0].resolve(), args.emulator, run_dir / "runtime-data", run_dir / "boot.log", args.statefile)


if __name__ == "__main__":
    main()
