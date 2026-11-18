#!/usr/bin/env python3
"""Verify an exact local PoC build and freshly boot it in project-local PCSX2."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from build_poc import SPEC
from body_poc import BODY_SPEC
from configure_pcsx2 import DEFAULT_EMULATOR, ROOT
from disc import PROFILE, identity
from pcsx2_runtime import launch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, default=ROOT / "build/poc/build.json")
    parser.add_argument("--emulator", type=Path, default=DEFAULT_EMULATOR)
    parser.add_argument("--data-parent", type=Path, default=ROOT / "local")
    args = parser.parse_args()
    try:
        record_path = args.build.resolve(strict=True)
        build = json.loads(record_path.read_text(encoding="utf-8"))
        spec = json.loads(SPEC.read_text(encoding="utf-8"))
        source = json.loads(PROFILE.read_text(encoding="utf-8"))
        body_spec = json.loads(BODY_SPEC.read_text(encoding="utf-8")) if build.get("component_specs") else None
        expected_id = body_spec["poc_id"] if body_spec else spec["poc_id"]
        if build["schema_version"] != 1 or build["poc_id"] != expected_id or build["release_eligible"] is not False:
            raise ValueError("The record is not the supported local PoC")
        if build["spec_sha256"] != hashlib.sha256(SPEC.read_bytes()).hexdigest():
            raise ValueError("The PoC inputs changed after the build")
        if body_spec:
            expected_components = {"config/menu-poc.json": hashlib.sha256(SPEC.read_bytes()).hexdigest(),
                                   "config/body-poc.json": hashlib.sha256(BODY_SPEC.read_bytes()).hexdigest()}
            if build["component_specs"] != expected_components or body_spec["release_eligible"] is not False:
                raise ValueError("The cumulative PoC inputs changed after the build")
        if any(build["source"][key] != source[key] for key in ("size_bytes", "sha256")):
            raise ValueError("The PoC was built from another source")
        if Path(build["iso"]["filename"]).name != build["iso"]["filename"]:
            raise ValueError("Invalid PoC image filename")
        iso = record_path.parent / build["iso"]["filename"]
        if identity(iso) != {key: build["iso"][key] for key in ("size_bytes", "sha256")}:
            raise ValueError("PoC ISO differs from its fully audited build")
        launch(iso.resolve(strict=True), args.emulator, args.data_parent, ROOT / "work/menu-poc-boot.log")
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
