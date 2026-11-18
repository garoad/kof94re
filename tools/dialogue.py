#!/usr/bin/env python3
"""Verified table extraction and an unchanged, byte-exact ELF round trip.

The fixed catalog is the extraction specification. Searches and OCR never
decide its population. This tool does not translate, relocate or patch an ISO.
"""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
from pathlib import Path
import struct
import sys
import tempfile

from elftools.elf.elffile import ELFFile

from disc import ROOT, PROFILE, extent, open_disc, verify
from grc import decompress


CATALOG = ROOT / "config/dialogue-catalog.json"
ENCODING = ROOT / "config/dialogue-encoding.json"
AUTHORED_FIELDS = ("status", "target_text", "translator_note")
CSV_FIELDS = (
    "id", "unit_id", "category", "language", "table_index", "speaker_hint",
    "context", "source_text", "source_markup", "source_code_tokens",
    "virtual_address", "file_offset", "iso_offset", "source_sha256",
    "pointer_address", "source_note", *AUTHORED_FIELDS,
)
STATES = {"untranslated", "in_progress", "needs_review", "needs_human_review",
          "distribution_eligible"}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


class Encoding:
    def __init__(self, spec):
        if (spec["schema_version"], spec["code_unit_bytes"], spec["byte_order"]) != (1, 2, "big"):
            raise ValueError("Unsupported dialogue encoding")
        self.spec = spec
        self.glyphs = {}
        for start, row in spec["glyph_rows"].items():
            if len(row) != 16:
                raise ValueError(f"Glyph row {start} does not contain 16 characters")
            for index, character in enumerate(row, int(start, 16)):
                if index in self.glyphs:
                    raise ValueError("Overlapping glyph rows")
                self.glyphs[index] = character
        cells = spec["font"]["decoded_bytes"] // spec["font"]["bytes_per_cell"]
        if set(self.glyphs) != set(range(cells)):
            raise ValueError("The character map does not cover the source atlas")
        self.controls = {control["code"]: control for control in spec["controls"]}
        if len(self.controls) != len(spec["controls"]) or set(self.controls) != {0, 13, 65534, 65535}:
            raise ValueError("Unexpected control population")
        if any(control["arguments"] != 0 for control in self.controls.values()):
            raise ValueError("This reader has no control arguments")
        for i, rule in enumerate(spec["glyph_rules"]):
            if not 0 <= rule["first"] <= rule["last"] <= 65535:
                raise ValueError("Invalid glyph-rule bounds")
            if any(max(rule["first"], other["first"]) <= min(rule["last"], other["last"])
                   for other in spec["glyph_rules"][:i]):
                raise ValueError("Overlapping source-code rules")

    def token(self, code):
        if type(code) is not int or not 0 <= code <= 65535:
            raise ValueError("Source code is not a u16")
        if code in self.controls:
            control = self.controls[code]
            return {"kind": "control", "code": f"{code:04X}", "id": control["id"],
                    "arguments": [], "policy": control["policy"]}
        flags = 0
        for rule in self.spec["glyph_rules"]:
            if rule["first"] <= code <= rule["last"]:
                operation = rule["operation"]
                if operation == "identity":
                    glyph = code
                    exception = rule.get("exception", {})
                    if code == exception.get("code"):
                        glyph = exception["glyph_id"]
                        flags = exception.get("render_flags_or", 0)
                elif operation == "subtract":
                    glyph = code - rule["value"]
                elif operation == "constant":
                    glyph = rule["value"]
                elif operation == "masked-add":
                    glyph = (code & rule["mask"]) + rule["value"]
                else:
                    raise ValueError("Unsupported glyph operation")
                if glyph not in self.glyphs:
                    raise ValueError(f"Code {code:04X} maps outside the source atlas")
                return {"kind": "glyph", "code": f"{code:04X}", "glyph_id": glyph,
                        "character": self.glyphs[glyph], "render_flags_or": flags}
        raise ValueError(f"Unmapped source code {code:04X}")

    def encode_tokens(self, tokens):
        if not tokens:
            raise ValueError("A string needs its terminator")
        output = bytearray()
        for index, token in enumerate(tokens):
            try:
                code = int(token["code"], 16)
            except (KeyError, TypeError, ValueError) as error:
                raise ValueError("Malformed source token") from error
            if token != self.token(code):
                raise ValueError("Source token no longer matches its encoding specification")
            if code == 65535 and index != len(tokens) - 1:
                raise ValueError("Bytes follow the source terminator")
            output.extend(struct.pack(">H", code))
        if tokens[-1]["code"] != "FFFF":
            raise ValueError("Missing source terminator")
        return bytes(output)

    def encode_code_tokens(self, text):
        tokens = text.split(" ")
        if not tokens or any(len(word) != 4 or any(c not in "0123456789ABCDEF" for c in word)
                             for word in tokens):
            raise ValueError("Malformed lossless code-token column")
        return self.encode_tokens([self.token(int(word, 16)) for word in tokens])


def project(tokens, *, markup=False):
    output = []
    for token in tokens:
        if token["kind"] == "glyph":
            if markup and (token["render_flags_or"] or token["code"] == "0002"):
                output.append(f"⟦G:{token['code']}/F:{token['render_flags_or']:02X}⟧")
            else:
                character = token["character"]
                if markup:
                    character = character.replace("\\", "\\\\").replace("⟦", "\\⟦").replace("⟧", "\\⟧")
                output.append(character)
        elif markup:
            output.append(f"⟦{token['code']}:{token['id']}⟧")
        else:
            output.append({"advance-space": "　", "line-break": "\n",
                           "layout-reset": "[LAYOUT_RESET]", "end": ""}[token["id"]])
    return "".join(output)


def parse_string(data, offset, end_exclusive, encoding):
    if (type(offset) is not int or type(end_exclusive) is not int or offset < 0
            or offset % 2 or not offset < end_exclusive <= len(data)):
        raise ValueError("Invalid character-reader extent")
    tokens = []
    for cursor in range(offset, end_exclusive - 1, 2):
        code = struct.unpack_from(">H", data, cursor)[0]
        tokens.append(encoding.token(code))
        if code == 65535:
            raw = data[offset:cursor + 2]
            if encoding.encode_tokens(tokens) != raw:
                raise ValueError("Source decoding is not reversible")
            return {"size_bytes": len(raw), "raw_hex": raw.hex(), "sha256": sha(raw),
                    "code_tokens": " ".join(token["code"] for token in tokens),
                    "tokens": tokens, "text": project(tokens), "markup": project(tokens, markup=True)}
    raise ValueError("No FFFF terminator inside the declared text region")


def checked_range(data, start, size, expected_sha256):
    if start < 0 or size < 0 or start + size > len(data):
        raise ValueError("Catalog range exceeds the executable")
    raw = data[start:start + size]
    if sha(raw) != expected_sha256:
        raise ValueError(f"Catalog source hash differs at file offset 0x{start:X}")
    return raw


def storage_blocks(data, units):
    """One writer per overlapping physical block, retaining all alias views."""
    blocks = []
    for unit in sorted(units, key=lambda item: (item["file_offset"], item["id"])):
        start = unit["file_offset"]
        end = start + unit["source"]["size_bytes"]
        if data[start:end] != bytes.fromhex(unit["source"]["raw_hex"]):
            raise ValueError("A source view disagrees with the immutable executable")
        if not blocks or start >= blocks[-1]["end_exclusive"]:
            blocks.append({"id": f"elf-span.{start:08x}", "file_offset": start,
                           "end_exclusive": end, "views": []})
        block = blocks[-1]
        block["end_exclusive"] = max(block["end_exclusive"], end)
        block["views"].append({"unit_id": unit["id"], "offset_in_block": start - block["file_offset"],
                               "size_bytes": unit["source"]["size_bytes"]})
    for block in blocks:
        raw = data[block["file_offset"]:block["end_exclusive"]]
        block.update(size_bytes=len(raw), sha256=sha(raw))
    return blocks


def extract_tables(data, catalog, encoding):
    if catalog["schema_version"] != 1 or catalog["purpose"] != "adopted-extraction-specification":
        raise ValueError("Unsupported dialogue catalog")
    executable = catalog["executable"]
    if len(data) != executable["size_bytes"] or sha(data) != executable["sha256"]:
        raise ValueError("Executable does not match the adopted catalog")
    delta = executable["virtual_to_file_delta"]
    roots = {root["id"]: root for root in catalog["roots"]}
    if len(roots) != len(catalog["roots"]):
        raise ValueError("Duplicate descriptor root")
    for root in roots.values():
        if (root["pointer_bytes"], root["byte_order"], root["selector_count"]) != (4, "little", 4):
            raise ValueError("Unsupported descriptor geometry")
        raw = checked_range(data, root["virtual_address"] - delta, 16, root["sha256"])
        if list(struct.unpack("<4I", raw)) != root["pointers"]:
            raise ValueError("Descriptor pointer values differ")
    for check in catalog.get("consumer_checks", []):
        checked_range(data, check["start"] - delta, check["end_exclusive"] - check["start"], check["sha256"])
    units = {}
    references = []
    tables = []
    table_ids = set()
    reference_locations = set()
    for table in catalog["tables"]:
        if table["id"] in table_ids:
            raise ValueError("Duplicate table ID")
        table_ids.add(table["id"])
        if (table["pointer_bytes"], table["byte_order"], table["terminal_word"]) != (4, "little", 0):
            raise ValueError("Unsupported reference representation")
        count = table["count"]
        if type(count) is not int or count <= 0:
            raise ValueError("Invalid declared table count")
        root = roots[table["root_id"]]
        for slot in table["selector_slots"]:
            if type(slot) is not int or not 0 <= slot < 4 or root["pointers"][slot] != table["virtual_address"]:
                raise ValueError("A leaf table is not selected by its declared root")
        address = table["virtual_address"]
        raw = checked_range(data, address - delta, 4 * (count + 1), table["table_with_terminal_sha256"])
        pointers = struct.unpack(f"<{count + 1}I", raw)
        if pointers[-1] != 0 or any(pointer == 0 for pointer in pointers[:-1]):
            raise ValueError("Null slots do not match the adopted table boundary")
        region = table["text_region"]
        checked_range(data, region["start"] - delta, region["end_exclusive"] - region["start"], region["sha256"])
        tables.append({"id": table["id"], "virtual_address": address,
                       "root_id": table["root_id"], "selector_slots": table["selector_slots"],
                       "count": count, "raw_hex": raw.hex()})
        for index, pointer in enumerate(pointers[:-1]):
            if not region["start"] <= pointer < region["end_exclusive"]:
                raise ValueError("Text pointer leaves its declared region")
            reference_address = address + 4 * index
            if reference_address in reference_locations:
                raise ValueError("A physical pointer has multiple catalog owners")
            reference_locations.add(reference_address)
            source = parse_string(data, pointer - delta, region["end_exclusive"] - delta, encoding)
            unit_id = f"dlg.{pointer:08x}"
            reference_id = f"{table['id']}.{index:03d}"
            if unit_id not in units:
                units[unit_id] = {"id": unit_id, "virtual_address": pointer,
                                  "file_offset": pointer - delta,
                                  "iso_offset": executable["offset_bytes"] + pointer - delta,
                                  "source": source, "reference_ids": []}
            elif units[unit_id]["source"] != source:
                raise ValueError("Alias source views differ")
            units[unit_id]["reference_ids"].append(reference_id)
            references.append({"id": reference_id, "unit_id": unit_id, "table_id": table["id"],
                               "table_index": index, "category": table["category"],
                               "language": table["language"], "selector_slots": table["selector_slots"],
                               "virtual_address": reference_address, "file_offset": reference_address - delta,
                               "iso_offset": executable["offset_bytes"] + reference_address - delta,
                               "expected_hex": struct.pack("<I", pointer).hex()})
    if len(references) != catalog["population"]["count"]:
        raise ValueError("Reference population differs from the adopted catalog")
    unit_list = list(units.values())
    return {"descriptor_roots": list(roots.values()), "reference_tables": tables,
            "references": references, "units": unit_list, "storage_blocks": storage_blocks(data, unit_list)}


def unchanged_roundtrip(data, baseline, encoding):
    units = {unit["id"]: unit for unit in baseline["units"]}
    if len(units) != len(baseline["units"]):
        raise ValueError("Duplicate physical unit")
    references = baseline["references"]
    if len({ref["id"] for ref in references}) != len(references) or len({ref["file_offset"] for ref in references}) != len(references):
        raise ValueError("Duplicate reference identity or location")
    for unit in units.values():
        linked = [ref["id"] for ref in references if ref["unit_id"] == unit["id"]]
        if not linked or linked != unit["reference_ids"]:
            raise ValueError("Alias reference links changed")
    encoded = {}
    for unit in units.values():
        source = unit["source"]
        raw = encoding.encode_tokens(source["tokens"])
        if (raw.hex() != source["raw_hex"] or sha(raw) != source["sha256"]
                or raw != encoding.encode_code_tokens(source["code_tokens"])
                or source["text"] != project(source["tokens"])
                or source["markup"] != project(source["tokens"], markup=True)):
            raise ValueError("Serialized source is inconsistent")
        start = unit["file_offset"]
        if start < 0 or start + len(raw) > len(data) or data[start:start + len(raw)] != raw:
            raise ValueError("Serialized source does not match the supported executable")
        encoded[unit["id"]] = raw
    rebuilt = bytearray(data)
    expected_blocks = storage_blocks(data, list(units.values()))
    if baseline["storage_blocks"] != expected_blocks:
        raise ValueError("Sharing relationships or writer extents changed")
    for block in expected_blocks:
        start, end = block["file_offset"], block["end_exclusive"]
        writer = bytearray(data[start:end])
        for view in block["views"]:
            position = view["offset_in_block"]
            raw = encoded[view["unit_id"]]
            if len(raw) != view["size_bytes"] or writer[position:position + len(raw)] != raw:
                raise ValueError("Overlapping source views disagree")
            writer[position:position + len(raw)] = raw
        rebuilt[start:end] = writer
    for reference in baseline["references"]:
        unit = units[reference["unit_id"]]
        raw = struct.pack("<I", unit["virtual_address"])
        start = reference["file_offset"]
        if raw.hex() != reference["expected_hex"] or data[start:start + 4] != raw:
            raise ValueError("A duplicate/interior pointer relationship changed")
    if bytes(rebuilt) != data:
        raise ValueError("The unchanged round trip changed executable bytes")
    writable = sum(block["size_bytes"] for block in expected_blocks)
    return bytes(rebuilt), {"status": "passed", "equivalence": "whole-executable-byte-identity",
                           "physical_units": len(units), "leaf_references": len(baseline["references"]),
                           "writers": len(expected_blocks), "parsed_bytes": writable,
                           "protected_bytes": len(data) - writable, "changed_bytes": 0,
                           "sha256": sha(rebuilt), "scope": "enumerated catalog, not whole-game completeness"}


def csv_rows(baseline, catalog):
    units = {unit["id"]: unit for unit in baseline["units"]}
    notes = defaultdict(list)
    for note in catalog.get("source_notes", []):
        notes[(note["table_id"], note["index"])].append(note["note"])
    rows = []
    for reference in baseline["references"]:
        unit = units[reference["unit_id"]]
        source = unit["source"]
        speaker = ""
        first_page = source["text"].split("[LAYOUT_RESET]", 1)[0]
        if "\n「" in first_page:
            candidate = first_page.split("\n「", 1)[0]
            if len(candidate) < 25 and "\n" not in candidate and "「" not in candidate:
                speaker = candidate
        context = reference["table_id"] + f" / index {reference['table_index']}"
        rows.append({"id": reference["id"], "unit_id": unit["id"], "category": reference["category"],
                     "language": reference["language"], "table_index": str(reference["table_index"]),
                     "speaker_hint": speaker, "context": context, "source_text": source["text"],
                     "source_markup": source["markup"], "source_code_tokens": source["code_tokens"],
                     "virtual_address": f"0x{unit['virtual_address']:08X}",
                     "file_offset": str(unit["file_offset"]), "iso_offset": str(unit["iso_offset"]),
                     "source_sha256": source["sha256"], "pointer_address": f"0x{reference['virtual_address']:08X}",
                     "source_note": " ".join(notes[(reference["table_id"], reference["table_index"])]),
                     "status": "untranslated", "target_text": "", "translator_note": ""})
    return rows


def preserve_authored(rows, existing_bytes):
    stream = io.StringIO(existing_bytes.decode("utf-8-sig"), newline="")
    reader = csv.DictReader(stream)
    if tuple(reader.fieldnames or ()) != CSV_FIELDS:
        raise ValueError("Existing translation CSV has a different schema; it was preserved")
    existing = {}
    for row in reader:
        if None in row or any(value is None for value in row.values()) or row["id"] in existing:
            raise ValueError("Malformed or duplicate translation row; existing CSV was preserved")
        existing[row["id"]] = row
    if set(existing) != {row["id"] for row in rows}:
        raise ValueError("Existing translation IDs differ; existing CSV was preserved")
    merged = []
    for row in rows:
        previous = existing[row["id"]]
        if any(previous[field] != row[field] for field in CSV_FIELDS if field not in AUTHORED_FIELDS):
            raise ValueError(f"Protected source fields differ for {row['id']}; existing CSV was preserved")
        if previous["status"] not in STATES:
            raise ValueError("Unknown translation state; existing CSV was preserved")
        result = dict(row)
        result.update({field: previous[field] for field in AUTHORED_FIELDS})
        merged.append(result)
    return merged


def encode_csv(rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=CSV_FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8-sig")


def verify_csv(rows, encoding):
    serialized = encode_csv(rows)
    parsed = list(csv.DictReader(io.StringIO(serialized.decode("utf-8-sig"), newline="")))
    if parsed != rows:
        raise ValueError("CSV serialization lost a source field, newline or authored value")
    for row in parsed:
        if sha(encoding.encode_code_tokens(row["source_code_tokens"])) != row["source_sha256"]:
            raise ValueError("CSV code-token round trip differs from the source")
    return serialized


def font_usage(font, encoding, baseline):
    counts = Counter()
    codes = defaultdict(Counter)
    for unit in baseline["units"]:
        for token in unit["source"]["tokens"]:
            if token["kind"] == "glyph":
                glyph = token["glyph_id"]
                counts[glyph] += 1
                codes[glyph][token["code"]] += 1
    records = []
    for glyph, character in sorted(encoding.glyphs.items()):
        cell = font[glyph * 512:(glyph + 1) * 512]
        records.append({"glyph_id": glyph, "character": character,
                        "ideograph": 0x3400 <= ord(character) <= 0x9FFF,
                        "source_occurrences": counts[glyph], "source_codes": dict(sorted(codes[glyph].items())),
                        "cell_sha256": sha(cell), "bitmap_empty": not any(cell)})
    return {"schema_version": 1, "font_iso_path": encoding.spec["font"]["iso_path"],
            "decoded_sha256": sha(font), "population": "physical source strings in the adopted catalog",
            "atlas_cells": len(records), "atlas_ideograph_cells": sum(row["ideograph"] for row in records),
            "used_glyph_ids": len(counts),
            "used_ideograph_glyph_ids": sum(row["ideograph"] and row["source_occurrences"] > 0 for row in records),
            "used_distinct_ideographs": len({row["character"] for row in records if row["ideograph"] and row["source_occurrences"]}),
            "glyphs": records,
            "claim_limit": "These are corpus occurrences and NEW_MESS mapping indices, not runtime frequencies, free slots, a complete provider audit or Korean glyph demand."}


def kanji_preview(font, usage):
    from PIL import Image, ImageDraw
    rows = [row for row in usage["glyphs"] if row["ideograph"]]
    columns, cell_width, cell_height = 20, 44, 50
    image = Image.new("RGB", (columns * cell_width, 40 + ((len(rows) + columns - 1) // columns) * cell_height), "white")
    draw = ImageDraw.Draw(image)
    draw.text((8, 6), "NEW_MESS source kanji / green: used in extracted strings / gray: not in this corpus", fill="black")
    draw.text((8, 21), "Labels are glyph IDs. Gray does not mean safe to replace.", fill="black")
    for index, row in enumerate(rows):
        x, y = (index % columns) * cell_width, 40 + (index // columns) * cell_height
        draw.rectangle((x, y, x + cell_width - 1, y + cell_height - 1),
                       fill="#e0f4e6" if row["source_occurrences"] else "#eeeeee")
        glyph = row["glyph_id"]
        cell = font[glyph * 512:(glyph + 1) * 512]
        pixels = bytes(0 if value else 255 for byte in cell for value in (byte & 15, byte >> 4))
        image.paste(Image.frombytes("L", (32, 32), pixels), (x + 6, y + 2))
        draw.text((x + 11, y + 35), f"{glyph:03X}", fill="black")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def read_asset(source, spec, source_size):
    with open_disc(source) as disc:
        actual = extent(disc, spec["iso_path"], source_size)
    if (actual["offset_bytes"], actual["size_bytes"]) != (spec["offset_bytes"], spec["size_bytes"]):
        raise ValueError("Catalog asset extent differs from the supported disc")
    with source.open("rb") as stream:
        stream.seek(actual["offset_bytes"])
        raw = stream.read(actual["size_bytes"])
    if len(raw) != spec["size_bytes"] or sha(raw) != spec["sha256"]:
        raise ValueError("Catalog asset identity differs")
    return raw


def supported_inputs(source):
    identity = verify(source, PROFILE)
    catalog = json.loads(CATALOG.read_bytes())
    encoding = Encoding(json.loads(ENCODING.read_bytes()))
    data = read_asset(source, catalog["executable"], identity["size_bytes"])
    elf = ELFFile(io.BytesIO(data))
    if elf.elfclass != 32 or not elf.little_endian or elf["e_machine"] != "EM_MIPS":
        raise ValueError("Unexpected executable architecture")
    segments = [{key: int(segment[key]) for key in ("p_offset", "p_vaddr", "p_filesz", "p_memsz", "p_flags")}
                for segment in elf.iter_segments() if segment["p_type"] == "PT_LOAD"]
    if segments != catalog["executable"]["load_segments"]:
        raise ValueError("Executable load geometry differs")
    font_spec = dict(encoding.spec["font"])
    with open_disc(source) as disc:
        font_spec["offset_bytes"] = extent(disc, font_spec["iso_path"], identity["size_bytes"])["offset_bytes"]
    font = decompress(read_asset(source, font_spec, identity["size_bytes"]), limit=font_spec["decoded_bytes"]).data
    if len(font) != font_spec["decoded_bytes"] or sha(font) != font_spec["decoded_sha256"]:
        raise ValueError("Decoded source font differs")
    return identity, catalog, encoding, data, font


def atomic_write(path, data, protected_paths):
    if path.is_symlink() or path.resolve() in protected_paths:
        raise ValueError("Artifact output would overwrite a protected input")
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
    try:
        temporary.replace(path)
        if path.read_bytes() != data:
            raise ValueError("Final artifact readback differs")
    finally:
        temporary.unlink(missing_ok=True)


def run(source, output, *, verify_only=False):
    before = source.stat()
    identity, catalog, encoding, data, font = supported_inputs(source)
    extracted = extract_tables(data, catalog, encoding)
    baseline = {"schema_version": 1, "purpose": "protected-dialogue-source-baseline",
                "catalog_id": catalog["catalog_id"], "catalog_sha256": sha(CATALOG.read_bytes()),
                "encoding_id": encoding.spec["encoding_id"], "encoding_sha256": sha(ENCODING.read_bytes()),
                "source_image": identity, "executable": catalog["executable"], **extracted}
    baseline_bytes = json_bytes(baseline)
    serialized_baseline = json.loads(baseline_bytes)
    rebuilt, roundtrip = unchanged_roundtrip(data, serialized_baseline, encoding)
    rows = csv_rows(serialized_baseline, catalog)
    csv_path = output / "dialogue.csv"
    if csv_path.exists():
        rows = preserve_authored(rows, csv_path.read_bytes())
    csv_data = verify_csv(rows, encoding)
    usage = font_usage(font, encoding, serialized_baseline)
    statistics = {"leaf_references": len(extracted["references"]), "physical_strings": len(extracted["units"]),
                  "selector_bindings": sum(len(ref["selector_slots"]) for ref in extracted["references"]),
                  "references_by_category": dict(Counter(ref["category"] for ref in extracted["references"])),
                  "references_by_language": dict(Counter(ref["language"] for ref in extracted["references"])),
                  "source_code_units_including_controls": sum(len(unit["source"]["tokens"]) for unit in extracted["units"]),
                  "source_glyph_code_units": sum(token["kind"] == "glyph" for unit in extracted["units"] for token in unit["source"]["tokens"]),
                  "controls": dict(Counter(token["id"] for unit in extracted["units"] for token in unit["source"]["tokens"] if token["kind"] == "control")),
                  "source_bytes": sum(unit["source"]["size_bytes"] for unit in extracted["units"]),
                  "identical_source_text_groups": sum(value > 1 for value in Counter(unit["source"]["sha256"] for unit in extracted["units"]).values()),
                  "authored_rows": sum(bool(row["target_text"] or row["translator_note"] or row["status"] != "untranslated") for row in rows)}
    report = {"schema_version": 1, "purpose": "dialogue-extraction-verification", "source_image": identity,
              "catalog_id": catalog["catalog_id"], "catalog_sha256": baseline["catalog_sha256"],
              "encoding_sha256": baseline["encoding_sha256"], "extractor_sha256": sha(Path(__file__).read_bytes()),
              "statistics": statistics, "unchanged_roundtrip": roundtrip,
              "csv_serialization": {"status": "passed", "rows": len(rows), "lossless_code_tokens": True},
              "font": {key: usage[key] for key in ("atlas_cells", "atlas_ideograph_cells", "used_glyph_ids", "used_ideograph_glyph_ids", "used_distinct_ideographs")},
              "coverage": catalog["population"], "remaining_scopes": catalog["remaining_scopes"],
              "source_notes": catalog["source_notes"],
              "translation_states": dict(Counter(row["status"] for row in rows)),
              "release_eligible": False,
              "claim_limit": catalog["claim_limit"]}
    artifacts = {"source.json": baseline_bytes, "dialogue.csv": csv_data,
                 "glyph-usage.json": json_bytes(usage), "font-kanji.png": kanji_preview(font, usage),
                 "roundtrip/SLPS_254.48": rebuilt,
                 "report.json": json_bytes(report)}
    if verify_only:
        # Authored CSV values are deliberately outside the protected source comparison.
        for name in ("source.json", "glyph-usage.json", "font-kanji.png", "roundtrip/SLPS_254.48"):
            if (output / name).read_bytes() != artifacts[name]:
                raise ValueError(f"Saved artifact differs from regenerated supported source: {name}")
        saved_report = json.loads((output / "report.json").read_bytes())
        # Translation states may change after extraction. Source-derived evidence
        # must still describe the current extractor and supported source.
        for field in ("source_image", "catalog_id", "catalog_sha256", "encoding_sha256",
                      "extractor_sha256", "unchanged_roundtrip", "csv_serialization",
                      "font", "coverage", "remaining_scopes", "source_notes",
                      "release_eligible", "claim_limit"):
            if saved_report[field] != report[field]:
                raise ValueError(f"Saved report differs: {field}")
        for field, value in statistics.items():
            if field != "authored_rows" and saved_report["statistics"][field] != value:
                raise ValueError(f"Saved source statistic differs: {field}")
    else:
        protected = {source.resolve(), CATALOG.resolve(), ENCODING.resolve(), PROFILE.resolve()}
        for name in artifacts:
            target = output / name
            if target.is_symlink() or target.resolve() in protected:
                raise ValueError("Artifact output would overwrite a protected input")
        for name, artifact in artifacts.items():
            atomic_write(output / name, artifact, protected)
    after = source.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise ValueError("Source ISO changed while extracting")
    return {"status": "verified" if verify_only else "extracted", "output_dir": str(output),
            "statistics": statistics, "roundtrip": roundtrip["status"], "whole_game_status": catalog["population"]["whole_game_status"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("extract", "verify"))
    parser.add_argument("--iso", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "work/dialogue")
    args = parser.parse_args()
    try:
        source = args.iso.resolve(strict=True)
        if not source.is_file():
            raise ValueError("Source ISO must be a regular file")
        print(json.dumps(run(source, args.output_dir.resolve(), verify_only=args.command == "verify"),
                         ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError, struct.error) as error:
        print(f"dialogue: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
