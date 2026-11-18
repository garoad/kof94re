#!/usr/bin/env python3
"""Read-only PS2 disc survey, baseline verification, and verified extraction.

This tool does not rebuild or patch a disc. ISO9660 offsets describe contiguous
file data in a cooked image; UDF paths are recorded without inferred offsets.
"""

import argparse
from collections import Counter
from contextlib import contextmanager
import hashlib
from importlib.metadata import version
import io
import json
from pathlib import Path
import re
import sys
import tempfile

import pycdlib
from pycdlib.pycdlibexception import PyCdlibException


ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "config/source-profile.json"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def identity(path):
    before = path.stat()
    result = {"size_bytes": before.st_size, "sha256": digest(path)}
    after = path.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise ValueError("Source changed while its identity was being measured")
    return result


@contextmanager
def open_disc(path):
    disc = pycdlib.PyCdlib()
    disc.open(str(path))
    try:
        yield disc
    finally:
        disc.close()


def extent(disc, iso_path, source_size):
    record = disc.get_record(iso_path=iso_path)
    if record.file_flags & 0x02:
        raise ValueError(f"Expected a file, not a directory: {iso_path}")
    if record.file_flags & 0x80:
        raise ValueError(f"Multi-extent files are not supported: {iso_path}")
    offset = record.extent_location() * disc.pvd.log_block_size
    if offset < 0 or record.data_length < 0 or offset + record.data_length > source_size:
        raise ValueError(f"File extent exceeds the source image: {iso_path}")
    return {
        "iso_path": iso_path,
        "lba": record.extent_location(),
        "offset_bytes": offset,
        "size_bytes": record.data_length,
    }


def hash_extent(source, offset, size):
    checksum = hashlib.sha256()
    with source.open("rb") as stream:
        stream.seek(offset)
        remaining = size
        while remaining:
            block = stream.read(min(remaining, 1024 * 1024))
            if not block:
                raise ValueError("Truncated source extent")
            checksum.update(block)
            remaining -= len(block)
    return checksum.hexdigest()


def verify(source, profile_path):
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    fields = {
        "schema_version", "profile_id", "purpose", "title", "platform",
        "disc_serial", "region", "size_bytes", "sha256", "logical_block_size",
        "boot_iso_path",
    }
    if not isinstance(profile, dict) or set(profile) != fields:
        raise ValueError("Unexpected source-profile fields")
    if profile["schema_version"] != 1 or profile["purpose"] != "survey-baseline":
        raise ValueError("Unsupported profile schema or purpose")
    if type(profile["size_bytes"]) is not int or profile["size_bytes"] <= 0:
        raise ValueError("Invalid source-profile size")
    if not isinstance(profile["sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", profile["sha256"]):
        raise ValueError("Invalid source-profile SHA-256")
    actual = identity(source)
    if any(actual[key] != profile[key] for key in ("size_bytes", "sha256")):
        raise ValueError(f"Source does not match profile {profile['profile_id']}")
    with open_disc(source) as disc:
        if disc.pvd.log_block_size != profile["logical_block_size"]:
            raise ValueError("Logical block size does not match the source profile")
        extent(disc, profile["boot_iso_path"], actual["size_bytes"])
    return {"profile_id": profile["profile_id"], "purpose": profile["purpose"], **actual}


def survey(source, report):
    if report.resolve() == source:
        raise ValueError("Report output must not overwrite the source image")
    measured = identity(source)
    with open_disc(source) as disc:
        files = []
        directories = ["/"]
        for parent, children, names in disc.walk(iso_path="/"):
            prefix = parent.rstrip("/")
            directories.extend(f"{prefix}/{name}" for name in children)
            files.extend(extent(disc, f"{prefix}/{name}", measured["size_bytes"]) for name in names)
        files.sort(key=lambda item: item["iso_path"])
        udf_files = []
        udf_directories = ["/"] if disc.has_udf() else []
        if disc.has_udf():
            for parent, children, names in disc.walk(udf_path="/"):
                prefix = parent.rstrip("/")
                udf_directories.extend(f"{prefix}/{name}" for name in children)
                for name in names:
                    path = f"{prefix}/{name}"
                    udf_files.append({"udf_path": path, "size_bytes": disc.get_record(udf_path=path).info_len})
        boot_config = {}
        if any(item["iso_path"] == "/SYSTEM.CNF;1" for item in files):
            cnf = disc.get_record(iso_path="/SYSTEM.CNF;1")
            if cnf.data_length > 65536:
                raise ValueError("Unexpectedly large SYSTEM.CNF")
            buffer = io.BytesIO()
            disc.get_file_from_iso_fp(buffer, iso_path="/SYSTEM.CNF;1")
            for line in buffer.getvalue().decode("ascii").splitlines():
                if "=" in line:
                    key, value = line.split("=", 1)
                    boot_config[key.strip()] = value.strip()
        result = {
            "schema_version": 1,
            "purpose": "survey-only",
            "evidence_class": "static",
            "source": {"filename": source.name, **measured},
            "tool": {"pycdlib_version": version("pycdlib")},
            "iso9660": {
                "system_identifier": disc.pvd.system_identifier.decode("ascii").strip(),
                "volume_identifier": disc.pvd.volume_identifier.decode("ascii").strip(),
                "logical_block_size": disc.pvd.log_block_size,
                "volume_blocks": disc.pvd.space_size,
                "directory_count": len(directories),
                "file_count": len(files),
                "directories": sorted(directories),
                "files": files,
                "extension_counts": dict(sorted(Counter(
                    Path(item["iso_path"].split(";")[0]).suffix.upper() for item in files
                ).items())),
            },
            "udf": {
                "present": disc.has_udf(),
                "directory_count": len(udf_directories),
                "file_count": len(udf_files),
                "directories": sorted(udf_directories),
                "files": sorted(udf_files, key=lambda item: item["udf_path"]),
            },
            "boot_config": boot_config,
        }
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"report": str(report), "file_count": len(files), **measured}


def extract(source, profile_path, paths, output_dir):
    baseline = verify(source, profile_path)
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    outputs = []
    with open_disc(source) as disc:
        destinations = set()
        plan = []
        for path in paths:
            if not path.startswith("/") or "\\" in path or any(
                part in ("", ".", "..") for part in path.split("/")[1:]
            ):
                raise ValueError(f"Expected an absolute ISO9660 file path: {path}")
            item = extent(disc, path, baseline["size_bytes"])
            destination = (output_dir / path.lstrip("/").split(";")[0]).resolve()
            if not destination.is_relative_to(output_dir) or destination == source:
                raise ValueError("Extraction output must not overwrite or escape the source boundary")
            if destination in destinations:
                raise ValueError(f"Duplicate extraction destination: {destination}")
            destinations.add(destination)
            item["sha256"] = hash_extent(source, item["offset_bytes"], item["size_bytes"])
            if destination.exists() and identity(destination) != {
                "size_bytes": item["size_bytes"], "sha256": item["sha256"]
            }:
                raise ValueError(f"Refusing to overwrite a different existing file: {destination}")
            plan.append((item, destination))
        for item, destination in plan:
            destination.parent.mkdir(parents=True, exist_ok=True)
            if not destination.exists():
                with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as temporary:
                    temporary_path = Path(temporary.name)
                try:
                    with temporary_path.open("wb") as stream:
                        disc.get_file_from_iso_fp(stream, iso_path=item["iso_path"])
                    if identity(temporary_path) != {
                        "size_bytes": item["size_bytes"], "sha256": item["sha256"]
                    }:
                        raise ValueError(f"Extracted bytes differ from the source extent: {item['iso_path']}")
                    temporary_path.replace(destination)
                finally:
                    temporary_path.unlink(missing_ok=True)
            outputs.append({**item, "output": str(destination.relative_to(output_dir))})
    return {"baseline": baseline, "extracted_files": outputs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("survey", "verify", "extract"):
        subparser = commands.add_parser(command)
        subparser.add_argument("--iso", type=Path, required=True)
        if command != "survey":
            subparser.add_argument("--profile", type=Path, default=PROFILE)
        if command == "survey":
            subparser.add_argument("--report", type=Path, default=ROOT / "work/disc-manifest.json")
        if command == "extract":
            subparser.add_argument("--path", action="append", required=True)
            subparser.add_argument("--output-dir", type=Path, default=ROOT / "work/extracted")
    args = parser.parse_args()
    try:
        source = args.iso.resolve(strict=True)
        if not source.is_file():
            raise ValueError("Source must be a regular file")
        if args.command == "survey":
            result = survey(source, args.report)
        elif args.command == "verify":
            result = verify(source, args.profile)
        else:
            result = extract(source, args.profile, args.path, args.output_dir)
    except (OSError, ValueError, PyCdlibException) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
