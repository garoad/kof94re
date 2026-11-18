#!/usr/bin/env python3
"""Fetch the exact OFL font selected for the local menu visibility experiment."""

import argparse
import hashlib
import json
from pathlib import Path
import sys
import urllib.request

from disc import ROOT, identity


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "local/fonts/NotoSansKR-Bold.otf")
    args = parser.parse_args()
    try:
        profile = json.loads((ROOT / "config/menu-poc.json").read_text(encoding="utf-8"))["font"]
        wanted = {key: profile[key] for key in ("size_bytes", "sha256")}
        output = args.output.resolve()
        if output.exists():
            if identity(output) != wanted:
                raise ValueError("An existing font differs from the pinned input")
        else:
            request = urllib.request.Request(profile["source_url"], headers={"User-Agent": "kof94-font-setup"})
            with urllib.request.urlopen(request, timeout=30) as response:
                data = response.read(profile["size_bytes"] + 1)
            actual = {"size_bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
            if actual != wanted:
                raise ValueError("Downloaded font differs from the pinned input")
            output.parent.mkdir(parents=True, exist_ok=True)
            with output.open("xb") as stream:
                stream.write(data)
        print(json.dumps({"output": str(output), "identity": wanted, "license": profile["license"]}, indent=2))
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
