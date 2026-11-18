"""Project-local PCSX2 runtime validation shared by original and PoC launches."""

import configparser
import json
import os
from pathlib import Path
import subprocess

from configure_pcsx2 import ROOT, RUNTIME_PROFILE
from disc import identity


def launch(iso, emulator, data_parent, log):
    runtime = data_parent.resolve() / "PCSX2"
    config = configparser.ConfigParser(interpolation=None, strict=False)
    config.optionxform = str
    config.read(runtime / "inis/PCSX2.ini", encoding="utf-8")
    bios = Path(config["Folders"]["Bios"]) / config["Filenames"]["BIOS"]
    profile = json.loads(RUNTIME_PROFILE.read_text(encoding="utf-8"))
    if identity(bios) != {key: profile["bios"][key] for key in ("size_bytes", "sha256")}:
        raise ValueError("Runtime BIOS differs from the identified baseline")
    version_check = subprocess.run([str(emulator), "-version"], capture_output=True, text=True, timeout=30)
    if f"PCSX2 v{profile['emulator']['version']}" not in version_check.stdout + version_check.stderr:
        raise ValueError("PCSX2 version differs from the runtime profile")
    log.parent.mkdir(parents=True, exist_ok=True)
    executable = str(emulator.resolve(strict=True))
    os.execv(executable, [executable, "-datapath", str(data_parent.resolve()), "-fastboot",
                          "-nofullscreen", "-logfile", str(log.resolve()), "--", str(iso)])
