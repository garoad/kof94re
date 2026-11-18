#!/usr/bin/env python3
"""Compare a target-produced PCSX2 EE snapshot with the generated menu asset.

The caller must separately establish that the state was saved after a fresh
boot of the stated artifact. This check does not make post-load state injection
prove that the loader ran, and it never edits emulator or game memory.
"""

import argparse
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile

from build_poc import SPEC
from disc import ROOT


def check(state, decoded, output_dir):
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    asset = spec["asset"]
    expected = bytearray(decoded.read_bytes())
    if len(expected) != asset["decoded_bytes"]:
        raise ValueError("Decoded menu does not have the established length")
    if expected[3] != 128:
        raise ValueError("Source palette entry-zero alpha differs from the established asset")
    raw_hash = hashlib.sha256(expected).hexdigest()
    expected[3] = 0  # source MENU_01 entry-zero alpha 128 -> runtime alpha zero
    snapshot = state.read_bytes()
    with zipfile.ZipFile(io.BytesIO(snapshot)) as archive:
        if archive.getinfo("eeMemory.bin").file_size != 32 * 1024 * 1024:
            raise ValueError("Unexpected EE memory snapshot size")
        ee = archive.read("eeMemory.bin")
        screenshot = archive.read("Screenshot.png")
    offset = ee.find(expected)
    if offset < 0:
        raise ValueError("Target-produced menu bytes differ from the expected transform")
    next_offset = ee.find(expected, offset + 1)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "eeMemory.bin").write_bytes(ee)
    (output_dir / "Screenshot.png").write_bytes(screenshot)
    result = {
        "schema_version": 1, "evidence_class": "target-produced-state-comparison",
        "poc_id": spec["poc_id"], "state_sha256": hashlib.sha256(snapshot).hexdigest(),
        "decoded_sha256": raw_hash, "target_transform_sha256": hashlib.sha256(expected).hexdigest(),
        "ee_memory_sha256": hashlib.sha256(ee).hexdigest(),
        "full_match": True, "match_offset_bytes": offset, "match_address": f"0x{offset:08x}",
        "unique_match": next_offset < 0, "compared_bytes": len(expected),
        "palette_transform": {"offset": 3, "original": 128, "runtime": 0},
        "screenshot_sha256": hashlib.sha256(screenshot).hexdigest(),
        "claim_limit": "Requires a separate artifact-bound fresh-boot and normal-input record; no memory is injected.",
    }
    (output_dir / "comparison.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--decoded", type=Path, default=ROOT / "build/poc/menu-hangul.decoded.bin")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "work/menu-state-check")
    args = parser.parse_args()
    try:
        result = check(args.state.resolve(strict=True), args.decoded.resolve(strict=True), args.output_dir.resolve())
        print(json.dumps(result, indent=2))
    except (OSError, ValueError, zipfile.BadZipFile, KeyError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
