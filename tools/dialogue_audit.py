#!/usr/bin/env python3
"""Independent candidate audit; discovery never expands the adopted catalog.

Scan every u16 boundary of the executable's file-backed load segment and raw
reference candidates. Direct JAL/constant searches are not a CFG or ISA proof.
"""

import argparse
from collections import Counter, defaultdict
import io
import json
from pathlib import Path
import struct
import sys

from dialogue import (CATALOG, ENCODING, ROOT, atomic_write, checked_range,
                      extract_tables, json_bytes, parse_string, sha, supported_inputs)
from disc import extent, open_disc
from grc import decompress


REVIEW = ROOT / "config/dialogue-audit.json"


def validate_review(data, catalog, review):
    if review is None:
        return
    if (review["schema_version"] != 1 or review["purpose"] != "adopted-candidate-review"
            or review["catalog_id"] != catalog["catalog_id"]
            or review["executable_sha256"] != sha(data)):
        raise ValueError("Candidate review belongs to a different source/catalog")
    delta = catalog["executable"]["virtual_to_file_delta"]
    for check in review["evidence_ranges"]:
        checked_range(data, check["start"] - delta,
                      check["end_exclusive"] - check["start"], check["sha256"])
    evidence_ids = {check["id"] for check in review["evidence_ranges"]}
    if len(evidence_ids) != len(review["evidence_ranges"]):
        raise ValueError("Duplicate review evidence ID")
    for population in (review["prose_reviews"], review["reference_reviews"]):
        if len({item["id"] for item in population}) != len(population):
            raise ValueError("Duplicate candidate review ID")
    for item in review["prose_reviews"] + review["reference_reviews"] + [review["win_demo_review"]]:
        if not item["evidence_ids"] or not set(item["evidence_ids"]) <= evidence_ids:
            raise ValueError("Candidate review has no validated evidence")
    if review["win_demo_review"]["geometry"] != {
            "header_bytes": 1, "header_meaning": "page-count-minus-one",
            "page_width": 512, "page_height": 448,
            "pixel_format": "linear-4bpp-low-nibble-first", "page_bytes": 114688}:
        raise ValueError("Win-art preview does not support the declared geometry")


def annotate_candidates(data, baseline, delta, residual, references, review):
    ends = {unit["file_offset"] + unit["source"]["size_bytes"]: unit
            for unit in baseline["units"]}
    prose_reviews = review["prose_reviews"] if review else []
    reference_reviews = review["reference_reviews"] if review else []
    used_prose, used_refs = set(), set()
    for candidate in residual:
        offset = candidate["virtual_address"] - delta
        unit = ends.get(offset + candidate["size_bytes"])
        if unit and offset < unit["file_offset"] and not any(data[offset:unit["file_offset"]]):
            # This identifies a prefix of a catalog member, not global absence
            # of an alternate consumer that might read the alignment bytes.
            unowned_refs = any(not ref["storage_is_source_text"] and not ref["adopted_reference"]
                              for ref in candidate["references"])
            candidate.update(review_status=("unresolved-referenced-prefix-candidate" if unowned_refs
                                             else "prefix-of-adopted-string"),
                             classification=("referenced-prefix-unresolved" if unowned_refs
                                             else "zero-padding-prefix"), unit_id=unit["id"],
                             prefix_bytes=unit["file_offset"] - offset)
            continue
        for item in prose_reviews:
            if (item["start"] <= candidate["virtual_address"]
                    and candidate["virtual_address"] + candidate["size_bytes"] <= item["end_exclusive"]):
                candidate.update(review_status="excluded-non-dialogue",
                                 classification=item["classification"], review_id=item["id"])
                used_prose.add(item["id"])
                break
    for candidate in references:
        for reference in candidate["references"]:
            reference["review_status"] = "unresolved-reference-candidate"
            for item in reference_reviews:
                if (item["target_address"] == candidate["target_address"]
                        and item["storage_address"] == reference["storage_address"]
                        and item["kind"] == reference["kind"]
                        and item.get("low_instruction_address") == reference.get("low_instruction_address")):
                    reference.update(review_status="excluded-non-reference",
                                     classification=item["classification"], review_id=item["id"])
                    used_refs.add(item["id"])
                    break
        if all(ref["review_status"] == "excluded-non-reference" for ref in candidate["references"]):
            candidate["review_status"] = "excluded-non-reference"
    if review and (used_prose != {item["id"] for item in prose_reviews}
                   or used_refs != {item["id"] for item in reference_reviews}):
        raise ValueError("Adopted candidate review no longer matches discovery results")
    return {"prose_candidates": dict(Counter(item.get("classification", "unresolved") for item in residual)),
            "reference_candidates": dict(Counter(item["review_status"] for item in references)),
            "reference_sites": dict(Counter(ref.get("classification", "unresolved")
                                             for item in references for ref in item["references"])),
            "newly_adopted_dialogue": 0,
            "claim_limit": "Reviewed false positives and catalog prefixes are accounted for. Unranked starts and other encodings/consumers are retained or unresolved; this is not a whole-game denominator or relocation proof."}


def audit(data, catalog, encoding, review=None):
    baseline = extract_tables(data, catalog, encoding)
    validate_review(data, catalog, review)
    executable = catalog["executable"]
    delta = executable["virtual_to_file_delta"]
    segment = next(segment for segment in executable["load_segments"] if segment["p_filesz"])
    start = segment["p_offset"]
    end = start + segment["p_filesz"]
    unit_starts = {unit["file_offset"]: unit for unit in baseline["units"]}
    owned = bytearray(len(data))
    for block in baseline["storage_blocks"]:
        owned[block["file_offset"]:block["end_exclusive"]] = b"\x01" * block["size_bytes"]
    words = struct.unpack_from(f"<{(end - start) // 4}I", data, start)
    known_refs = {reference["file_offset"] for reference in baseline["references"]}
    raw_references = defaultdict(list)
    for index, word in enumerate(words):
        if delta + start <= word < delta + end and word % 2 == 0:
            offset = start + 4 * index
            raw_references[word - delta].append({
                "kind": "u32-candidate", "storage_address": offset + delta,
                "storage_is_source_text": bool(owned[offset]), "adopted_reference": offset in known_refs,
            })
        if word >> 26 == 15:
            register = (word >> 16) & 31
            for low_index in range(index + 1, min(index + 25, len(words))):
                low = words[low_index]
                if low >> 26 == 9 and (low >> 21) & 31 == register and (low >> 16) & 31 == register:
                    immediate = low & 65535
                    if immediate & 32768:
                        immediate -= 65536
                    pointer = ((word & 65535) << 16) + immediate
                    if delta + start <= pointer < delta + end and pointer % 2 == 0:
                        offset = start + 4 * index
                        raw_references[pointer - delta].append({
                            "kind": "lui-addiu-candidate", "storage_address": offset + delta,
                            "low_instruction_address": start + 4 * low_index + delta,
                            "storage_is_source_text": bool(owned[offset] or owned[start + 4 * low_index]),
                            "adopted_reference": False,
                        })
                    break
    code_cache = {}
    def code_class(code):
        if code not in code_cache:
            try:
                token = encoding.token(code)
                japanese = token["kind"] == "glyph" and 0x3040 <= ord(token["character"]) <= 0x9FFF
                marker = token["kind"] == "glyph" and token["character"] in "○●"
                code_cache[code] = (True, int(japanese), int(marker), int(token["kind"] == "glyph"))
            except ValueError:
                code_cache[code] = (False, 0, 0, 0)
        return code_cache[code]
    counts = Counter()
    residual = []
    additional_refs = []
    reachable_end = -1
    japanese = markers = length = 0
    for offset in range(end - 2, start - 1, -2):
        code = struct.unpack_from(">H", data, offset)[0]
        valid, j, m, _ = code_class(code)
        if code == 65535:
            reachable_end, japanese, markers, length = offset + 2, 0, 0, 1
        elif valid and reachable_end >= 0:
            japanese += j
            markers += m
            length += 1
        else:
            reachable_end = -1
        if reachable_end < 0:
            continue
        counts["all_parseable_starts"] += 1
        if offset in unit_starts:
            counts["adopted_string_starts"] += 1
            state = "adopted"
        elif owned[offset]:
            counts["interior_or_terminator_starts"] += 1
            state = "inside-adopted-string"
        else:
            counts["outside_adopted_strings"] += 1
            state = "unresolved-candidate"
        refs = raw_references.get(offset, [])
        unowned_refs = [ref for ref in refs if not ref["storage_is_source_text"] and not ref["adopted_reference"]]
        if state != "unresolved-candidate" and unowned_refs:
            additional_refs.append({"target_address": offset + delta, "state": state,
                                    "references": unowned_refs, "review_status": "unresolved-reference-candidate"})
        if state == "unresolved-candidate" and japanese >= 4 and markers < 3 and length <= 4096:
            parsed = parse_string(data, offset, reachable_end, encoding)
            residual.append({"virtual_address": offset + delta, "size_bytes": parsed["size_bytes"],
                             "source_sha256": parsed["sha256"],
                             "text": parsed["text"], "references": refs,
                             "review_status": "unresolved-prose-shaped-candidate"})
    residual.sort(key=lambda item: item["virtual_address"])
    additional_refs.sort(key=lambda item: item["target_address"])
    review_summary = annotate_candidates(data, baseline, delta, residual, additional_refs, review)
    # Preserve every maximal parseable run, including short/non-prose runs.
    # Ranking affects which candidates get a readable preview, never adoption.
    runs = []
    run_start = None
    glyphs = 0
    for offset in range(start, end, 2):
        code = struct.unpack_from(">H", data, offset)[0]
        valid, _, _, glyph = code_class(code)
        if not valid:
            run_start, glyphs = None, 0
            continue
        if run_start is None:
            run_start = offset
        glyphs += glyph
        if code == 65535:
            run_end = offset + 2
            runs.append({"virtual_address": run_start + delta, "end_exclusive": run_end + delta,
                         "glyph_code_units": glyphs,
                         "overlaps_adopted_source": bool(any(owned[run_start:run_end])),
                         "source_sha256": sha(data[run_start:run_end])})
            run_start, glyphs = None, 0
    call_discovery = {}
    for name, target in (("glyph_mapper", 0x214E60), ("text_parser", 0x24E4A0), ("parser_wrapper", 0x24E870)):
        expected = 0x0C000000 | (target >> 2)
        call_discovery[name] = {"target": target,
                                "jal_candidates": [start + 4 * i + delta for i, word in enumerate(words) if word == expected],
                                "u32_candidates": [start + 4 * i + delta for i, word in enumerate(words) if word == target]}
    return {"schema_version": 1, "purpose": "independent-dialogue-discovery-audit",
            "catalog_id": catalog["catalog_id"], "source_executable_sha256": executable["sha256"],
            "scan_extent": {"file_offset": start, "size_bytes": end - start, "step_bytes": 2},
            "counts": dict(counts), "residual_prose_candidates": residual,
            "maximal_parseable_runs": runs, "review_summary": review_summary,
            "additional_reference_candidates": additional_refs, "direct_call_discovery": call_discovery,
            "claim_limit": "Parseable starts, prose ranking, raw pointers and nearby constants are discovery only. Interior suffixes are not new dialogue. This audit is not a whole-game denominator, CFG or complete reference proof."}


def audit_graphics(source, review, font_spec):
    """Inventory every GRC; only the fixed, visually reviewed win art is excluded.

    A byte-LZ decode is a transform result, not a declaration that an arbitrary
    asset is a bitmap, glyph provider or dialogue-free.
    """
    with open_disc(source) as disc:
        files = []
        for parent, _, names in disc.walk(iso_path="/"):
            files.extend(extent(disc, f"{parent.rstrip('/')}/{name}", source.stat().st_size)
                         for name in names)
    files.sort(key=lambda item: item["iso_path"])
    if len(files) != review["disc_file_count"]:
        raise ValueError("Disc resource population differs from the adopted review")
    graphics = [item for item in files if item["iso_path"].endswith(".GRC;1")]
    if len(graphics) != review["grc_file_count"]:
        raise ValueError("GRC file population differs")
    win = {item["iso_path"]: item for item in review["win_demo_review"]["assets"]}
    results, pages = [], []
    with source.open("rb") as stream:
        for item in graphics:
            stream.seek(item["offset_bytes"])
            stored = stream.read(item["size_bytes"])
            if len(stored) != item["size_bytes"]:
                raise ValueError("Truncated resource extent")
            record = {**item, "stored_sha256": sha(stored), "dialogue_state": "unresolved"}
            try:
                decoded = decompress(stored, limit=16 * 1024 * 1024)
                record.update(transform_status="passed-byte-LZ", decoded_bytes=len(decoded.data),
                              decoded_sha256=sha(decoded.data), consumed_bytes=decoded.consumed)
            except ValueError as error:
                if item["iso_path"] in win or item["iso_path"] == font_spec["iso_path"]:
                    raise ValueError("Confirmed graphics/font no longer decode") from error
                record.update(transform_status="unresolved", error=str(error))
                results.append(record)
                continue
            if item["iso_path"] == font_spec["iso_path"]:
                if (record["stored_sha256"] != font_spec["sha256"]
                        or record["decoded_sha256"] != font_spec["decoded_sha256"]
                        or record["decoded_bytes"] != font_spec["decoded_bytes"]):
                    raise ValueError("Confirmed dialogue font identity differs")
                record.update(dialogue_state="resolved-glyph-provider",
                              encoding_spec="config/dialogue-encoding.json")
            if item["iso_path"] in win:
                expected = win[item["iso_path"]]
                if any(record[key] != expected[key] for key in ("stored_sha256", "decoded_sha256", "decoded_bytes")):
                    raise ValueError("Reviewed win graphics identity differs")
                body = decoded.data[1:]
                page_count = expected["pages"]
                if len(body) != page_count * 114688 or decoded.data[0] != page_count - 1:
                    raise ValueError("Reviewed win graphics page/header geometry differs")
                record.update(dialogue_state="excluded-non-dialogue-art", reviewed_pages=page_count,
                              review_id=review["win_demo_review"]["id"])
                for index in range(page_count):
                    pages.append((item["iso_path"].split('/')[-1].split('.')[0], index,
                                  body[index * 114688:(index + 1) * 114688]))
            results.append(record)
    if sum(item["dialogue_state"] == "excluded-non-dialogue-art" for item in results) != len(win):
        raise ValueError("Reviewed win asset inventory has missing members")
    if sum(item["dialogue_state"] == "resolved-glyph-provider" for item in results) != 1:
        raise ValueError("Confirmed glyph provider is missing from the inventory")
    from PIL import Image, ImageDraw
    columns, width, height = 6, 264, 246
    image = Image.new("RGB", (columns * width, ((len(pages) + columns - 1) // columns) * height), "#222222")
    draw = ImageDraw.Draw(image)
    for i, (name, page, raw) in enumerate(pages):
        x, y = (i % columns) * width, (i // columns) * height
        draw.text((x + 4, y + 3), f"{name} page {page}", fill="white")
        pixels = bytes(value * 17 for byte in raw for value in (byte & 15, byte >> 4))
        preview = Image.frombytes("L", (512, 448), pixels).resize((256, 224))
        image.paste(preview, (x + 4, y + 18))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return {"logical_file_population": len(files), "grc_files": len(graphics),
            "transform_counts": dict(Counter(item["transform_status"] for item in results)),
            "dialogue_counts": dict(Counter(item["dialogue_state"] for item in results)),
            "reviewed_win_demo_pages": len(pages), "grc_assets": results,
            "other_files": [item for item in files if not item["iso_path"].endswith(".GRC;1")],
            "claim_limit": "All logical files and all GRC transform results are enumerated. NEW_MESS is the confirmed glyph provider; 27 reviewed win-demo images (32 pages) are excluded as non-dialogue art. Other pixel text, containers, movies and external executables are unresolved."}, buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iso", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "work/dialogue/audit.json")
    args = parser.parse_args()
    try:
        source = args.iso.resolve(strict=True)
        _, catalog, encoding, data, _ = supported_inputs(source)
        review = json.loads(REVIEW.read_bytes())
        result = audit(data, catalog, encoding, review)
        result["review_spec_sha256"] = sha(REVIEW.read_bytes())
        result["auditor_sha256"] = sha(Path(__file__).read_bytes())
        result["resource_audit"], preview = audit_graphics(source, review, encoding.spec["font"])
        protected = {source, Path(__file__).resolve(), REVIEW.resolve(), CATALOG.resolve(), ENCODING.resolve()}
        atomic_write(args.output, json_bytes(result), protected)
        preview_path = args.output.with_name("win-demo.png")
        atomic_write(preview_path, preview, protected)
        print(json.dumps({"output": str(args.output), "counts": result["counts"],
                          "residual_prose_candidates": len(result["residual_prose_candidates"]),
                          "additional_reference_candidates": len(result["additional_reference_candidates"]),
                          "review": result["review_summary"],
                          "grc_transform_counts": result["resource_audit"]["transform_counts"],
                          "win_demo_preview": str(preview_path)}, indent=2))
    except (OSError, ValueError, KeyError, TypeError, struct.error) as error:
        print(f"dialogue audit: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
