#!/usr/bin/env python3
"""Configure a project-local PCSX2 environment using an identified BIOS."""

import argparse
import configparser
import json
from pathlib import Path
import shutil
import subprocess
import sys

from disc import identity


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EMULATOR = Path("/Applications/PCSX2.app/Contents/MacOS/PCSX2")
RUNTIME_PROFILE = ROOT / "config/runtime-profile.json"


def configure(bios, emulator, data_parent):
    profile = json.loads(RUNTIME_PROFILE.read_text(encoding="utf-8"))
    expected = {key: profile["bios"][key] for key in ("size_bytes", "sha256")}
    if identity(bios) != expected:
        raise ValueError("BIOS does not match the identified runtime baseline")
    version_check = subprocess.run(
        [str(emulator), "-version"], capture_output=True, text=True, timeout=30
    )
    if f"PCSX2 v{profile['emulator']['version']}" not in version_check.stdout + version_check.stderr:
        raise ValueError("PCSX2 version does not match the runtime profile")
    runtime_root = data_parent.resolve() / "PCSX2"
    bios_dir = runtime_root / "bios"
    bios_dir.mkdir(parents=True, exist_ok=True)
    destination = bios_dir / bios.name
    if destination.resolve() == bios.resolve():
        raise ValueError("Supply the source BIOS, separate from the runtime copy")
    if destination.exists():
        if identity(destination) != expected:
            raise ValueError("Existing runtime BIOS differs from the selected baseline")
    else:
        shutil.copyfile(bios, destination)
    if identity(destination) != expected:
        raise ValueError("Runtime BIOS copy verification failed")
    for companion in bios.parent.iterdir():
        if (
            companion.is_file()
            and companion.stem.lower() == bios.stem.lower()
            and companion.suffix.lower() in (".mec", ".nvm", ".rom1", ".rom2", ".erom")
        ):
            target = bios_dir / companion.name
            if not target.exists():
                shutil.copyfile(companion, target)
    config = runtime_root / "inis/PCSX2.ini"
    if not config.exists():
        initialize = subprocess.run(
            [str(emulator), "-datapath", str(data_parent.resolve()), "-testconfig"],
            capture_output=True, text=True, timeout=45,
        )
        if initialize.returncode != 0:
            raise ValueError("PCSX2 default configuration failed: " + initialize.stderr[-2000:])
    settings = configparser.ConfigParser(interpolation=None, strict=False)
    settings.optionxform = str
    if not settings.read(config, encoding="utf-8"):
        raise ValueError("PCSX2 configuration was not created")
    for section in ("UI", "Folders", "Filenames"):
        if not settings.has_section(section):
            settings.add_section(section)
    settings["UI"]["SetupWizardIncomplete"] = "false"
    settings["Folders"]["Bios"] = str(bios_dir)
    settings["Filenames"]["BIOS"] = destination.name
    with config.open("w", encoding="utf-8") as stream:
        settings.write(stream)
    check = subprocess.run(
        [str(emulator), "-datapath", str(data_parent.resolve()), "-testconfig"],
        capture_output=True, text=True, timeout=45,
    )
    if check.returncode != 0:
        raise ValueError("PCSX2 configuration validation failed: " + check.stderr[-2000:])
    return {
        "runtime_profile": profile["profile_id"],
        "bios": expected,
        "configuration": str(config),
        "configuration_check": "passed",
        "runtime_bios": str(destination),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bios", type=Path, required=True)
    parser.add_argument("--emulator", type=Path, default=DEFAULT_EMULATOR)
    parser.add_argument("--data-parent", type=Path, default=ROOT / "local")
    args = parser.parse_args()
    try:
        result = configure(args.bios.resolve(strict=True), args.emulator, args.data_parent)
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
