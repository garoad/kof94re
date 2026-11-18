#!/usr/bin/env python3
"""Reversible extraction of command-list codes and their original glyph pixels.

Unicode transcriptions and translations stay separate from the protected codes.
Previews show palette indices in gray; they are not screenshots of the game.
"""

import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
import struct
import sys

from PIL import Image

from disc import PROFILE, ROOT, extent, open_disc, verify
from ee_probe import Executable

SPEC = ROOT / "config/skill-catalog.json"
AUTHORED = ("transcription_state", "source_transcription", "status", "target_text", "translator_note")
FIELDS = ("unit_id", "stream_id", "character_slot", "selector_slot", "row_index",
          "file_offset", "source_size", "source_hex", "glyph_ids", "end_control",
          "row_state", "preview_path", *AUTHORED)
STATES = {"untranslated", "in_progress", "needs_review", "needs_human_review", "distribution_eligible"}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def parse_stream(data, start, glyph_count, encoding):
    if start < 0 or start % 2 or start >= len(data):
        raise ValueError("Command stream start is not readable and aligned")
    rows, codes, row_start, position = [], [], start, start
    while position + 2 <= len(data):
        code = struct.unpack_from("<H", data, position)[0]
        position += 2
        if code in (encoding["newline"], encoding["terminator"]):
            rows.append({"file_offset": row_start, "glyph_ids": codes,
                         "end_control": code, "source_hex": data[row_start:position].hex()})
            codes, row_start = [], position
            if code == encoding["terminator"]:
                return {"file_offset": start, "end_exclusive": position,
                        "source_hex": data[start:position].hex(), "rows": rows}
        elif code == encoding["advance_without_glyph"] or 0 <= code < glyph_count:
            codes.append(code)
        else:
            raise ValueError(f"Unmapped command glyph/control {code:04X} at {position - 2:06X}")
    raise ValueError("Command stream has no consumer terminator")


def extract(data, spec):
    table = spec["table"]
    count = table["rows"] * table["selectors"]
    if table["offset"] != 0 or count * 4 != table["data_start"] or len(data) < table["data_start"]:
        raise ValueError("Command pointer-table extent differs from the profile")
    pointers = struct.unpack_from(f"<{count}I", data)
    bindings, physical = [], {}
    font = spec["font_lookup"]
    glyph_count = font["physical_pages"] * font["glyphs_per_page"]
    for index, pointer in enumerate(pointers):
        entry = {"character_slot": index // table["selectors"],
                 "selector_slot": index % table["selectors"], "file_offset": pointer}
        if pointer == table["absent"]:
            entry["state"] = "absent"
        elif pointer == len(data):
            entry["state"] = "eof-marker-not-readable"
        else:
            if pointer < table["data_start"] or pointer > len(data) or pointer % 2:
                raise ValueError("Command pointer exceeds its data region")
            if pointer not in physical:
                physical[pointer] = parse_stream(data, pointer, glyph_count, spec["encoding"])
            entry["state"] = "readable-stream"
        bindings.append(entry)
    # Preserve gaps and physical sharing. Another pointer is never a delimiter.
    layout, cursor = [], 0
    for start, stream in sorted(physical.items()):
        if start < cursor:
            raise ValueError("Overlapping command streams require an explicit shared-tail profile")
        if start > cursor:
            layout.append({"kind": "protected", "file_offset": cursor, "hex": data[cursor:start].hex()})
        layout.append({"kind": "stream", "file_offset": start})
        cursor = stream["end_exclusive"]
    if cursor < len(data):
        layout.append({"kind": "protected", "file_offset": cursor, "hex": data[cursor:].hex()})
    baseline = {"schema_version": 1, "source_size": len(data), "source_sha256": sha(data),
                "bindings": bindings, "physical_streams": [s for _, s in sorted(physical.items())], "layout": layout}
    if reconstruct(baseline) != data:
        raise ValueError("Command-list unchanged reconstruction failed")
    return baseline


def reconstruct(baseline):
    streams = {s["file_offset"]: s for s in baseline["physical_streams"]}
    if len(streams) != len(baseline["physical_streams"]):
        raise ValueError("Duplicated physical command stream")
    result, seen = bytearray(), set()
    for entry in baseline["layout"]:
        if entry["file_offset"] != len(result):
            raise ValueError("Command layout has a gap or overlap")
        if entry["kind"] == "protected":
            result.extend(bytes.fromhex(entry["hex"]))
        elif entry["kind"] == "stream":
            s = streams[entry["file_offset"]]
            if s["file_offset"] in seen:
                raise ValueError("Physical command stream written twice")
            raw = bytearray()
            for row in s["rows"]:
                if row["file_offset"] != s["file_offset"] + len(raw):
                    raise ValueError("Moved command row")
                encoded = struct.pack(f"<{len(row['glyph_ids']) + 1}H", *row["glyph_ids"], row["end_control"])
                if encoded.hex() != row["source_hex"]:
                    raise ValueError("Protected command codes changed")
                raw.extend(encoded)
            if raw.hex() != s["source_hex"] or len(result) + len(raw) != s["end_exclusive"]:
                raise ValueError("Command stream extent changed")
            result.extend(raw)
            seen.add(s["file_offset"])
        else:
            raise ValueError("Unknown command layout member")
    if seen != set(streams) or len(result) != baseline["source_size"] or sha(result) != baseline["source_sha256"]:
        raise ValueError("Command reconstruction differs from the source")
    return bytes(result)


def font_pages(data, profile):
    if len(data) != profile["physical_pages"] * profile["page_bytes"]:
        raise ValueError("Command font page inventory differs from the profile")
    pages = []
    for page in range(profile["physical_pages"]):
        raw = data[page * profile["page_bytes"]:(page + 1) * profile["page_bytes"]]
        values = bytes(v * 17 for byte in raw for v in (byte & 15, byte >> 4))
        pages.append(Image.frombytes("L", (profile["page_width"], profile["page_height"]), values))
    return pages


def glyph_image(pages, code, profile):
    page, cell = divmod(code, profile["glyphs_per_page"])
    if not 0 <= page < len(pages):
        raise ValueError("Command glyph provider is missing")
    x = (cell % profile["columns"]) * profile["cell_width"]
    y = (cell // profile["columns"]) * profile["cell_height"]
    box = (x, y, x + profile["cell_width"], y + profile["cell_height"])
    if box[2] > pages[page].width or box[3] > pages[page].height:
        raise ValueError("Command glyph lookup exceeds a texture page")
    return pages[page].crop(box)


def csv_bytes(rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8-sig")


def preserve_authored(rows, data):
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""))
    if reader.fieldnames != list(FIELDS):
        raise ValueError("Unexpected command CSV columns")
    previous = list(reader)
    by_id = {r["unit_id"]: r for r in previous}
    if len(by_id) != len(previous) or set(by_id) != {r["unit_id"] for r in rows}:
        raise ValueError("Missing or duplicate command CSV IDs")
    for row in rows:
        old = by_id[row["unit_id"]]
        if any(old[k] != row[k] for k in FIELDS if k not in AUTHORED):
            raise ValueError("Protected command CSV fields changed")
        if old["status"] not in STATES or old["transcription_state"] not in {"unreviewed", "reviewed", "needs_review"}:
            raise ValueError("Unknown command review state")
        row.update({k: old[k] for k in AUTHORED})


def run(source, output, verify_only=False):
    spec = json.loads(SPEC.read_text())
    source_identity = verify(source, PROFILE)
    assets = {}
    with open_disc(source) as disc:
        for key in ("script_asset", "font_asset"):
            item = spec[key]
            location = extent(disc, item["iso_path"], source_identity["size_bytes"])
            stream = io.BytesIO()
            disc.get_file_from_iso_fp(stream, iso_path=item["iso_path"])
            data = stream.getvalue()
            if len(data) != item["size_bytes"] or sha(data) != item["sha256"]:
                raise ValueError(f"Command asset differs from the fixed revision: {key}")
            assets[key] = (data, {**location, "sha256": sha(data)})
        stream = io.BytesIO()
        disc.get_file_from_iso_fp(stream, iso_path=spec["consumer_evidence"]["executable_iso_path"])
        data = stream.getvalue()
    if sha(data) != spec["consumer_evidence"]["executable_sha256"]:
        raise ValueError("Command consumer executable differs from the profile")
    executable = Executable(data)
    for check in spec["consumer_evidence"]["source_spans"]:
        offset = executable.offset(check["virtual_address"], check["size_bytes"])
        if sha(data[offset:offset + check["size_bytes"]]) != check["sha256"]:
            raise ValueError(f"Command consumer check failed: {check['id']}")
    script, script_identity = assets["script_asset"]
    font, font_identity = assets["font_asset"]
    baseline = extract(script, spec)
    baseline.update({"catalog_id": spec["catalog_id"], "source_image": source_identity,
                     "script_asset": script_identity, "font_asset": font_identity, "spec_sha256": sha(SPEC.read_bytes())})
    pages = font_pages(font, spec["font_lookup"])
    physical = {s["file_offset"]: s for s in baseline["physical_streams"]}
    rows, glyphs, artifacts = [], set(), {}
    for binding in baseline["bindings"]:
        if binding["state"] != "readable-stream":
            continue
        stream = physical[binding["file_offset"]]
        character, selector = binding["character_slot"], binding["selector_slot"]
        stream_id = f"kof94.ui.command-list.c{character:02d}.s{selector}"
        preview_name = f"command-c{character:02d}-s{selector}.png"
        width = max(1, max(len(r["glyph_ids"]) for r in stream["rows"])) * 24
        preview = Image.new("L", (width, max(1, len(stream["rows"])) * 24), 204)
        for index, original in enumerate(stream["rows"]):
            codes = original["glyph_ids"]
            for x, code in enumerate(codes):
                if code == spec["encoding"]["advance_without_glyph"]:
                    continue
                glyphs.add(code)
                preview.paste(glyph_image(pages, code, spec["font_lookup"]), (x * 24, index * 24))
            rows.append({"unit_id": f"{stream_id}.row-{index:02d}", "stream_id": stream_id,
                         "character_slot": str(character), "selector_slot": str(selector), "row_index": str(index),
                         "file_offset": str(original["file_offset"]), "source_size": str(len(bytes.fromhex(original["source_hex"]))),
                         "source_hex": original["source_hex"], "glyph_ids": json.dumps(codes, separators=(",", ":")),
                         "end_control": f"{original['end_control']:04X}",
                         "row_state": "padding-glyph-only" if all(c == 7 for c in codes) else "has-source-glyphs",
                         "preview_path": preview_name,
                         "transcription_state": "unreviewed", "source_transcription": "", "status": "untranslated", "target_text": "", "translator_note": ""})
        buffer = io.BytesIO()
        preview.save(buffer, format="PNG")
        artifacts[preview_name] = buffer.getvalue()
    csv_path = output / "command-rows.csv"
    if csv_path.exists():
        preserve_authored(rows, csv_path.read_bytes())
    elif verify_only:
        raise ValueError("Missing command CSV")
    for code in sorted(glyphs):
        buffer = io.BytesIO()
        glyph_image(pages, code, spec["font_lookup"]).save(buffer, format="PNG")
        artifacts[f"glyphs/{code:04X}.png"] = buffer.getvalue()
    report = {"schema_version": 1, "purpose": "command-code-extraction-checkpoint", "source_image": source_identity,
              "catalog_id": spec["catalog_id"], "script_asset": script_identity, "font_asset": font_identity,
              "spec_sha256": sha(SPEC.read_bytes()), "tool_sha256": sha(Path(__file__).read_bytes()),
              "statistics": {"table_slots": len(baseline["bindings"]),
                             "binding_states": dict(Counter(b["state"] for b in baseline["bindings"])),
                             "physical_streams": len(physical), "source_rows": len(rows),
                             "row_states": dict(Counter(r["row_state"] for r in rows)), "used_glyph_ids": len(glyphs),
                             "source_code_units": sum(len(bytes.fromhex(s["source_hex"])) // 2 for s in physical.values())},
              "unchanged_roundtrip": {"compared_bytes": len(script), "changed_bytes": 0, "sha256": sha(reconstruct(baseline))},
              "transcription_states": dict(Counter(r["transcription_state"] for r in rows)),
              "translation_states": dict(Counter(r["status"] for r in rows)),
              "preview_path_base": "Paths in the CSV are relative to its containing directory.",
              "release_eligible": False,
              "claim_limit": "The stored little-endian code streams and all rows, including padding-only rows, are lossless. Unicode transcription, semantic splitting of move names/input notation, normal-play display and global glyph availability remain separate. Index-contrast previews are not runtime colors."}
    artifacts.update({"command-source.json": json_bytes(baseline), "command-rows.csv": csv_bytes(rows),
                      "command-roundtrip.dat": reconstruct(baseline)})
    report["artifacts"] = {name: sha(value) for name, value in sorted(artifacts.items())}
    artifacts["command-report.json"] = json_bytes(report)
    if verify_only:
        for name, expected in artifacts.items():
            if (output / name).read_bytes() != expected:
                raise ValueError(f"Stale or changed command artifact: {name}")
    else:
        output.mkdir(parents=True, exist_ok=True)
        for name, value in artifacts.items():
            path = output / name
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_name(path.name + ".tmp")
            temporary.write_bytes(value)
            temporary.replace(path)
    return {"command": "verify" if verify_only else "extract", **report["statistics"],
            "unchanged_roundtrip_bytes": len(script), "changed_bytes": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("extract", "verify"))
    parser.add_argument("--iso", required=True, type=Path)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "work/scope/skill")
    args = parser.parse_args()
    try:
        print(json.dumps(run(args.iso.resolve(), args.output_dir.resolve(), args.command == "verify"), ensure_ascii=False))
    except (ValueError, KeyError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
