#!/usr/bin/env python3
"""Validate cached video evidence and create bounded, editable OCR catalogs.

OCR detections remain candidates. This does not certify a complete transcription
or the absence of text between the one-second samples.
"""

import argparse
from collections import Counter
import csv
from fractions import Fraction
import hashlib
import io
import json
import math
from pathlib import Path
import re
import sys

from PIL import Image

from disc import PROFILE, ROOT, digest, extent, hash_extent, open_disc, verify

FAMILIES = ("MOVIE", "OPENING", "OROCHI", "NESTS")
AUTHORED = ("review_state", "reviewed_text", "review_note")
FIELDS = (
    "candidate_id", "asset_id", "frame_index", "seconds", "image_path",
    "rgb_sha256", "bounds_xywh", "ocr_text", "confidence", *AUTHORED,
)
STATES = {"unreviewed", "confirmed_text", "false_positive", "needs_review"}


def serialized(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(data)
    temporary.replace(path)


def pixel_bounds(rect, width, height):
    if not isinstance(rect, list) or len(rect) != 4:
        raise ValueError("OCR bounding box must contain four numbers")
    if any(type(x) not in (int, float) or not math.isfinite(x) for x in rect):
        raise ValueError("Invalid OCR bounding box")
    x, y, w, h = rect
    if x < 0 or y < 0 or w <= 0 or h <= 0 or x + w > 1.000001 or y + h > 1.000001:
        raise ValueError("OCR bounding box exceeds the image")
    left = math.floor(x * width)
    top = max(0, math.floor((1 - y - h) * height))
    right = min(width, math.ceil((x + w) * width))
    bottom = min(height, math.ceil((1 - y) * height))
    if right <= left or bottom <= top:
        raise ValueError("Empty OCR bounding box")
    return [left, top, right - left, bottom - top]


def preserve_reviews(rows, path):
    if not path.exists():
        return rows
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != list(FIELDS):
            raise ValueError(f"Unexpected catalog columns: {path}")
        existing = list(reader)
    old = {r["candidate_id"]: r for r in existing}
    fresh = {r["candidate_id"]: r for r in rows}
    if len(old) != len(existing) or set(old) != set(fresh):
        raise ValueError(f"Missing, duplicated or changed candidate IDs: {path}")
    for row in rows:
        previous = old[row["candidate_id"]]
        if any(previous[k] != row[k] for k in FIELDS if k not in AUTHORED):
            raise ValueError(f"Protected candidate fields changed: {row['candidate_id']}")
        if previous["review_state"] not in STATES:
            raise ValueError(f"Unknown review state: {row['candidate_id']}")
        row.update({k: previous[k] for k in AUTHORED})
    return rows


def catalog(source, source_identity, family, output):
    folder = ROOT / "work/probes/media-review" / family
    survey_path, ocr_path = folder / "report.json", folder / "ocr-candidates.json"
    survey = json.loads(survey_path.read_text())
    ocr = json.loads(ocr_path.read_text())
    iso_path = f"/ADX/{family}.AFS;1"
    if survey["iso_path"] != iso_path or ocr["errors"] != 0:
        raise ValueError(f"Mismatched source or failed OCR records: {family}")
    with open_disc(source) as disc:
        location = extent(disc, iso_path, source_identity["size_bytes"])
    stored_sha = hash_extent(source, location["offset_bytes"], location["size_bytes"])
    if stored_sha != survey["stored_sha256"]:
        raise ValueError(f"Video source does not match the cached survey: {family}")
    frames = survey["all_frames"]
    if len(frames) != survey["frame_count"] or [r["index"] for r in frames] != list(range(len(frames))):
        raise ValueError(f"Incomplete decoded-frame inventory: {family}")
    samples = survey["samples"]
    by_name = {r["image"]: r for r in samples}
    if len(by_name) != len(samples) or any(Path(n).name != n for n in by_name):
        raise ValueError(f"Duplicate or unsafe sample names: {family}")
    if set(p.name for p in (folder / "frames").glob("*.png")) != set(by_name):
        raise ValueError(f"Sample image inventory differs from the survey: {family}")
    records = ocr["records"]
    observed = [Path(r["path"]).name for r in records]
    if len(records) != ocr["images"] or len(set(observed)) != len(records) or set(observed) != set(by_name):
        raise ValueError(f"Missing or duplicate OCR sample records: {family}")
    rows, texts = [], Counter()
    for record in sorted(records, key=lambda r: Path(r["path"]).name):
        if "error" in record or not isinstance(record.get("candidates"), list):
            raise ValueError(f"Malformed OCR record: {family}")
        name = Path(record["path"]).name
        sample = by_name[name]
        frame = frames[sample["index"]]
        seconds = float(frame["pts"] * Fraction(frame["time_base"]))
        if abs(seconds - sample["seconds"]) > 0.000001 or sample["sha256"] != frame["rgb_sha256"]:
            raise ValueError(f"Sample/frame mismatch: {family}/{name}")
        image_path = folder / "frames" / name
        with Image.open(image_path) as im:
            rgb = im.convert("RGB")
            if rgb.size != (survey["width"], survey["height"]):
                raise ValueError(f"Wrong sample dimensions: {family}/{name}")
            rgb_sha = hashlib.sha256(rgb.tobytes()).hexdigest()
        if rgb_sha != frame["rgb_sha256"]:
            raise ValueError(f"Cached sample pixels changed: {family}/{name}")
        for index, candidate in enumerate(record["candidates"]):
            text, confidence = candidate["text"], candidate["confidence"]
            if not isinstance(text, str) or not text or type(confidence) not in (int, float) or not 0 <= confidence <= 1:
                raise ValueError(f"Invalid OCR candidate: {family}/{name}")
            bounds = pixel_bounds(candidate["bbox"], survey["width"], survey["height"])
            token = hashlib.sha256(serialized([family, name, index, candidate])).hexdigest()[:20]
            rows.append({
                "candidate_id": f"kof94.video.{family.lower()}.ocr-{token}",
                "asset_id": f"kof94.video.{family.lower()}",
                "frame_index": str(frame["index"]), "seconds": f"{seconds:.6f}",
                "image_path": image_path.relative_to(ROOT).as_posix(), "rgb_sha256": rgb_sha,
                "bounds_xywh": json.dumps(bounds, separators=(",", ":")),
                "ocr_text": text, "confidence": str(confidence),
                "review_state": "unreviewed", "reviewed_text": "", "review_note": "",
            })
            texts[text] += 1
    csv_path = output / f"{family}-candidates.csv"
    preserve_reviews(rows, csv_path)
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    csv_bytes = stream.getvalue().encode("utf-8-sig")
    grouped = [{"ocr_text": t, "detections": n,
                "candidate_ids": [r["candidate_id"] for r in rows if r["ocr_text"] == t]}
               for t, n in sorted(texts.items())]
    report = {
        "schema_version": 1, "purpose": "verified-cached-evidence-candidate-catalog",
        "asset_id": f"kof94.video.{family.lower()}", "source_image": source_identity,
        "source_asset": {**location, "sha256": stored_sha},
        "evidence": {"survey": survey_path.relative_to(ROOT).as_posix(),
                     "survey_sha256": digest(survey_path),
                     "ocr": ocr_path.relative_to(ROOT).as_posix(), "ocr_sha256": digest(ocr_path),
                     "decoder_tool_sha256": digest(ROOT / "work/probes/media_review.py"),
                     "decoder_version": survey["av_version"],
                     "catalog_tool_sha256": digest(Path(__file__))},
        "coverage": {"decoded_frames_in_cached_survey": len(frames),
                     "verified_sample_images": len(samples), "ocr_sample_records": len(records),
                     "sample_period_seconds": 1,
                     "whole_video_frame_transcription": "unresolved-between-samples"},
        "statistics": {"candidate_detections": len(rows), "exact_ocr_text_groups": len(texts),
                       "japanese_script_detections": sum(n for t, n in texts.items() if re.search(r"[\u3040-\u30ff\u3400-\u9fff]", t)),
                       "review_states": dict(Counter(r["review_state"] for r in rows))},
        "catalog_csv_sha256": hashlib.sha256(csv_bytes).hexdigest(),
        "claim_limit": "Source video bytes match the cached survey and every sampled PNG matches its cached decoded-frame hash. OCR remains unadopted; exact-text grouping is a review aid, not a translation-unit count or full temporal coverage.",
    }
    save(csv_path, csv_bytes)
    save(output / f"{family}-groups.json", serialized(grouped))
    save(output / f"{family}-report.json", serialized(report))
    return {"family": family, "samples": len(samples), **report["statistics"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iso", type=Path, required=True)
    parser.add_argument("--family", choices=FAMILIES, action="append")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "work/scope/video")
    args = parser.parse_args()
    try:
        source = args.iso.resolve()
        before = source.stat()
        source_identity = verify(source, PROFILE)
        for family in args.family or FAMILIES:
            print(json.dumps(catalog(source, source_identity, family, args.output_dir.resolve()), ensure_ascii=False), flush=True)
        after = source.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise ValueError("Source changed during catalog generation")
    except (ValueError, KeyError, OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
