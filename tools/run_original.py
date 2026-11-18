#!/usr/bin/env python3
"""Verify the original disc and runtime BIOS, then launch project-local PCSX2."""

import argparse
from pathlib import Path
import subprocess
import sys

from configure_pcsx2 import DEFAULT_EMULATOR, ROOT
from disc import PROFILE, verify
from pcsx2_runtime import launch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iso", type=Path, required=True)
    parser.add_argument("--emulator", type=Path, default=DEFAULT_EMULATOR)
    parser.add_argument("--data-parent", type=Path, default=ROOT / "local")
    args = parser.parse_args()
    try:
        source = args.iso.resolve(strict=True)
        verify(source, PROFILE)
        launch(source, args.emulator, args.data_parent, ROOT / "work/original-boot.log")
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
