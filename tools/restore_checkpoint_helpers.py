#!/usr/bin/env python3
"""Restore preserved investigation helpers without overwriting local changes."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "tools" / "checkpoint_helpers"


def restore(target_root: Path, dry_run: bool = False) -> tuple[int, int]:
    manifest = json.loads((BUNDLE / "manifest.json").read_text(encoding="utf-8"))
    if manifest["schema_version"] != 1:
        raise ValueError("Unsupported helper manifest version")
    pending: list[tuple[Path, bytes]] = []
    unchanged = 0
    seen: set[Path] = set()
    for entry in manifest["files"]:
        relative = Path(entry["path"])
        if relative.is_absolute() or ".." in relative.parts or relative in seen:
            raise ValueError(f"Invalid or duplicate helper path: {relative}")
        seen.add(relative)
        content = (BUNDLE / relative).read_bytes()
        if hashlib.sha256(content).hexdigest() != entry["sha256"]:
            raise ValueError(f"Preserved helper hash mismatch: {relative}")
        destination = target_root / "work" / relative
        if destination.exists():
            if not destination.is_file() or destination.read_bytes() != content:
                raise ValueError(f"Existing helper differs; preserved: {destination}")
            unchanged += 1
        else:
            pending.append((destination, content))

    # Check every source and existing destination before creating any file.
    if not dry_run:
        for destination, content in pending:
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open("xb") as stream:
                stream.write(content)
    return len(pending), unchanged


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target-root", type=Path, default=ROOT,
                        help="Workspace root receiving work/ helpers (default: this repository)")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        created, unchanged = restore(args.target_root.resolve(), args.dry_run)
    except (OSError, KeyError, ValueError) as error:
        parser.exit(1, f"Helper restore failed: {error}\n")
    label = "Would restore" if args.dry_run else "Restored"
    print(f"{label}: {created}; identical existing helpers: {unchanged}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
