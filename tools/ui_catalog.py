#!/usr/bin/env python3
"""Lossless catalog of the separate NetFront numeric-key message file.

This validates file structure and unchanged reconstruction. Runtime selection,
markup semantics and translation eligibility are separate claims.
"""

import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import sys

from disc import PROFILE, ROOT, extent, open_disc, verify

ASSET = "/NF/MESSAGE.INI;1"
STATES = {"untranslated", "in_progress", "needs_review", "needs_human_review", "distribution_eligible"}
AUTHORED = ("status", "target_text", "translator_note")
FIELDS = ("unit_id", "message_key", "iso_path", "line_number", "file_offset",
          "text_offset", "text_size", "source_sha256", "source_text", "source_hex",
          "control_candidates", *AUTHORED)
LINE = re.compile(rb'(?P<prefix>[ \t]*(?P<key>[0-9]+)[ \t]*,[ \t]*")(?P<text>.*)(?P<suffix>"(?:[ \t]*#[^\r\n]*)?[ \t]*(?:\r\n|\n|\r)?)')
CONTROL = re.compile(r'<[^>]*>|\\[nrt\\"]|%(?:[-+0 #]*\d*(?:\.\d+)?[hlL]*[diuoxXfFeEgGcs%])')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def parse(data):
    records, layout, seen = [], [], set()
    offset = 0
    for line_number, line in enumerate(data.splitlines(keepends=True), 1):
        stripped = line.strip()
        if not stripped or stripped.startswith(b"#"):
            layout.append({"kind": "literal", "offset": offset, "hex": line.hex()})
        else:
            match = LINE.fullmatch(line)
            if not match:
                raise ValueError(f"Unexplained non-comment line {line_number}")
            key = int(match["key"])
            if key in seen:
                raise ValueError(f"Duplicate message key {key}")
            seen.add(key)
            raw = match["text"]
            text = raw.decode("cp932", errors="strict")
            unit_id = f"kof94.ui.netfront.message-{key}"
            tokens = [{"text": m.group(), "character_start": m.start(), "character_end": m.end(),
                       "state": "unverified-syntax-candidate"} for m in CONTROL.finditer(text)]
            records.append({
                "unit_id": unit_id, "message_key": key, "line_number": line_number,
                "file_offset": offset, "text_offset": offset + match.start("text"),
                "text_size": len(raw), "source_sha256": sha(raw), "source_text": text,
                "source_hex": raw.hex(), "prefix_hex": match["prefix"].hex(),
                "suffix_hex": match["suffix"].hex(), "control_candidates": tokens,
            })
            layout.append({"kind": "message", "offset": offset, "unit_id": unit_id})
        offset += len(line)
    if offset != len(data):
        raise ValueError("Parser did not account for the whole file")
    baseline = {"schema_version": 1, "encoding": "cp932-with-raw-byte-preservation",
                "source_sha256": sha(data), "source_size": len(data),
                "layout": layout, "records": records}
    if reconstruct(baseline) != data:
        raise ValueError("Unchanged message-file reconstruction failed")
    return baseline


def reconstruct(baseline):
    by_id = {r["unit_id"]: r for r in baseline["records"]}
    if len(by_id) != len(baseline["records"]):
        raise ValueError("Duplicate physical message identity")
    result, consumed = bytearray(), set()
    for entry in baseline["layout"]:
        if entry["offset"] != len(result):
            raise ValueError("Message layout has a gap or overlap")
        if entry["kind"] == "literal":
            result.extend(bytes.fromhex(entry["hex"]))
        elif entry["kind"] == "message":
            r = by_id[entry["unit_id"]]
            if r["unit_id"] in consumed or r["file_offset"] != len(result):
                raise ValueError("Duplicated or moved message record")
            raw = bytes.fromhex(r["source_hex"])
            prefix, suffix = bytes.fromhex(r["prefix_hex"]), bytes.fromhex(r["suffix_hex"])
            if (len(raw) != r["text_size"] or sha(raw) != r["source_sha256"] or
                    raw.decode("cp932") != r["source_text"] or len(result) + len(prefix) != r["text_offset"]):
                raise ValueError("Protected message bytes or decoded source changed")
            result.extend(prefix + raw + suffix)
            consumed.add(r["unit_id"])
        else:
            raise ValueError("Unknown message layout entry")
    if consumed != set(by_id) or len(result) != baseline["source_size"] or sha(result) != baseline["source_sha256"]:
        raise ValueError("Reconstruction does not match the original file")
    return bytes(result)


def editable_rows(baseline):
    rows = []
    for record in baseline["records"]:
        row = {k: str(record[k]) for k in FIELDS if k not in AUTHORED and k not in ("iso_path", "control_candidates")}
        row.update({"iso_path": ASSET,
                    "control_candidates": json.dumps(record["control_candidates"], ensure_ascii=False, separators=(",", ":")),
                    "status": "untranslated", "target_text": "", "translator_note": ""})
        rows.append(row)
    return rows


def preserve_authored(rows, data):
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""))
    if reader.fieldnames != list(FIELDS):
        raise ValueError("Unexpected message CSV columns")
    previous = list(reader)
    old = {r["unit_id"]: r for r in previous}
    if len(old) != len(previous) or set(old) != {r["unit_id"] for r in rows}:
        raise ValueError("Missing or duplicate message CSV IDs")
    for row in rows:
        prior = old[row["unit_id"]]
        if any(prior[k] != row[k] for k in FIELDS if k not in AUTHORED):
            raise ValueError(f"Protected message CSV fields changed: {row['unit_id']}")
        if prior["status"] not in STATES:
            raise ValueError("Unknown message translation status")
        row.update({k: prior[k] for k in AUTHORED})
    return rows


def encode_csv(rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8-sig")


def save(path, data):
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(data)
    temporary.replace(path)


def run(source, output, verify_only=False):
    source_identity = verify(source, PROFILE)
    with open_disc(source) as disc:
        location = extent(disc, ASSET, source_identity["size_bytes"])
        stream = io.BytesIO()
        disc.get_file_from_iso_fp(stream, iso_path=ASSET)
    data = stream.getvalue()
    baseline = parse(data)
    baseline.update({"purpose": "lossless-source-ui-message-catalog",
                     "source_image": source_identity, "source_asset": {**location, "sha256": sha(data)}})
    rows = editable_rows(baseline)
    csv_path = output / "netfront-messages.csv"
    if csv_path.exists():
        preserve_authored(rows, csv_path.read_bytes())
    elif verify_only:
        raise ValueError("Missing UI message CSV")
    csv_bytes = encode_csv(rows)
    records = baseline["records"]
    report = {
        "schema_version": 1, "purpose": "ui-message-source-roundtrip",
        "source_image": source_identity, "source_asset": baseline["source_asset"],
        "tool_sha256": sha(Path(__file__).read_bytes()),
        "statistics": {"numeric_key_records": len(records),
                       "nonblank_records": sum(bool(r["source_text"].strip()) for r in records),
                       "blank_records_retained": sum(not r["source_text"].strip() for r in records),
                       "decoded_source_characters": sum(len(r["source_text"]) for r in records),
                       "raw_text_bytes": sum(r["text_size"] for r in records),
                       "control_syntax_candidates": sum(len(r["control_candidates"]) for r in records)},
        "unchanged_roundtrip": {"compared_bytes": len(data), "changed_bytes": 0, "sha256": sha(data)},
        "translation_states": dict(Counter(r["status"] for r in rows)),
        "source_json_sha256": sha(json_bytes(baseline)), "csv_sha256": sha(csv_bytes),
        "consumer_status": "Message-file loading, numeric-key selection and syntax semantics are investigated separately.",
        "release_eligible": False,
        "claim_limit": "All lexical numeric-key records in this file are enumerated and preserved. Blank records, trailing comments, inner quotes and original byte encodings are retained. This does not establish complete separate-UI coverage, runtime reachability of every key, markup policies or Korean rendering.",
    }
    artifacts = {"netfront-source.json": json_bytes(baseline), "netfront-messages.csv": csv_bytes,
                 "netfront-roundtrip.ini": reconstruct(baseline), "netfront-report.json": json_bytes(report)}
    if verify_only:
        for name, expected in artifacts.items():
            if (output / name).read_bytes() != expected:
                raise ValueError(f"Stale or changed UI artifact: {name}")
    else:
        output.mkdir(parents=True, exist_ok=True)
        for name, value in artifacts.items():
            save(output / name, value)
    return {"command": "verify" if verify_only else "extract", **report["statistics"],
            "unchanged_roundtrip_bytes": len(data), "changed_bytes": 0, "output": output.relative_to(ROOT).as_posix() if output.is_relative_to(ROOT) else str(output)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("extract", "verify"))
    parser.add_argument("--iso", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "work/scope/ui")
    args = parser.parse_args()
    try:
        print(json.dumps(run(args.iso.resolve(), args.output_dir.resolve(), args.command == "verify"), ensure_ascii=False))
    except (ValueError, KeyError, OSError, UnicodeDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
