#!/usr/bin/env python3
"""Resumable, small OCR batches over verified DAT source surfaces.

OCR detections are discovery candidates, never translation-unit counts or
text-free exclusions. Unparsed file tails are outside this OCR denominator.
"""

import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import platform
import shutil
import subprocess
import sys

from PIL import Image

from disc import ROOT
from graphics_catalog import (family_checkpoint, json_bytes, load_spec,
                              source_records, write_atomic)

NATIVE_SOURCE = ROOT / "tools/vision_text.swift"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def native_engine():
    if sys.platform != "darwin":
        raise ValueError("This OCR checkpoint uses macOS Vision")
    compiler = shutil.which("swiftc")
    if not compiler:
        raise ValueError("swiftc is unavailable")
    folder = ROOT / "work/scope/graphics/ocr-engine"
    folder.mkdir(parents=True, exist_ok=True)
    binary, marker = folder / "vision_text", folder / "build.json"
    version = subprocess.run([compiler, "--version"], capture_output=True, text=True, check=True, timeout=30).stdout.strip()
    build = {"source_sha256": sha(NATIVE_SOURCE.read_bytes()), "compiler_version": version,
             "macos_version": platform.mac_ver()[0], "machine": platform.machine()}
    previous = json.loads(marker.read_text()) if marker.exists() else None
    current = {**build, "binary_sha256": sha(binary.read_bytes())} if binary.exists() else None
    if current is None or previous != current:
        subprocess.run([compiler, str(NATIVE_SOURCE), "-o", str(binary)], capture_output=True, text=True, check=True, timeout=60)
        current = {**build, "binary_sha256": sha(binary.read_bytes())}
        write_atomic(marker, json_bytes(current))
    return binary, {**current, "recognition_level": "accurate", "recognition_languages": ["ja-JP", "en-US"],
                    "language_correction": False, "input_policy": "Source RGB, with source alpha dropped for discovery only"}


def prepare_inputs(output, records):
    jobs = []
    for record in records:
        for surface in record["surfaces"]:
            original = output / surface["preview_path"]
            with Image.open(original) as image:
                rgb = image.convert("RGB")
            stream = io.BytesIO()
            rgb.save(stream, format="PNG")
            relative = f"ocr-inputs/{surface['asset_id']}.png"
            raw = stream.getvalue()
            write_atomic(output / relative, raw)
            jobs.append({"asset_id": surface["asset_id"], "source_preview": surface["preview_path"],
                         "source_pixels_sha256": surface["pixels_sha256"], "input_path": relative,
                         "width": rgb.width, "height": rgb.height,
                         "rgb_pixels_sha256": sha(rgb.tobytes()), "input_png_sha256": sha(raw)})
    return jobs


def candidate_record(raw, job):
    if set(raw) != {"path", "candidates"} or not isinstance(raw["candidates"], list):
        raise ValueError("OCR failed or returned an unknown record")
    candidates = []
    for index, item in enumerate(raw["candidates"]):
        if set(item) != {"text", "confidence", "bbox"} or not isinstance(item["text"], str):
            raise ValueError("Unexpected OCR candidate fields")
        confidence, box = item["confidence"], item["bbox"]
        if not isinstance(confidence, (int, float)) or not math.isfinite(confidence) or not 0 <= confidence <= 1:
            raise ValueError("Invalid OCR confidence")
        if not isinstance(box, list) or len(box) != 4 or any(not isinstance(v, (int, float)) or not math.isfinite(v) for v in box):
            raise ValueError("Invalid OCR normalized bounds")
        x, y, width, height = box
        if min(x, y) < -1e-6 or min(width, height) <= 0 or max(x + width, y + height) > 1 + 1e-6:
            raise ValueError("OCR bounds exceed their source image")
        pixels = [x * job["width"], (1 - y - height) * job["height"], width * job["width"], height * job["height"]]
        candidates.append({"candidate_id": f"{job['asset_id']}.ocr.{index:03d}", "candidate_text": item["text"],
                           "confidence": confidence, "vision_bbox_bottom_left": box,
                           "pixel_bbox_top_left": pixels, "review_state": "unreviewed"})
    return {"asset_id": job["asset_id"], "rgb_pixels_sha256": job["rgb_pixels_sha256"], "candidates": candidates}


def ocr_family(output, family_id, records, binary, engine, batch_size, restart):
    jobs = prepare_inputs(output, records)
    context = {"schema_version": 1, "purpose": "graphics-ocr-discovery-candidates", "family_id": family_id,
               "source_manifest_sha256": sha((output / "source.json").read_bytes()),
               "tool_sha256": sha(Path(__file__).read_bytes()), "engine": engine, "inputs": jobs,
               "claim_limit": "All listed source surfaces are covered exactly. Candidate detections may repeat or be incorrect; zero detections do not exclude text. Tails, runtime colors/reachability and full transcription remain unverified."}
    path = output / "ocr-candidates.json"
    saved = json.loads(path.read_text()) if path.exists() and not restart else None
    samples, batches = {}, []
    if saved:
        if {k: saved[k] for k in context} != context or set(saved) != set(context) | {"state", "processed_surfaces", "detections", "samples", "batches"}:
            raise ValueError("OCR baseline changed; use --restart to regenerate machine candidates")
        expected = {job["asset_id"]: job for job in jobs}
        by_path = {str((output / job["input_path"]).resolve()): job for job in jobs}
        native_samples = {}
        for batch in saved["batches"]:
            relative = Path(batch["path"])
            if relative.is_absolute() or ".." in relative.parts or not relative.as_posix().startswith("ocr-raw/"):
                raise ValueError("Invalid OCR native evidence path")
            raw = (output / relative).read_bytes()
            if sha(raw) != batch["sha256"]:
                raise ValueError("Native OCR batch evidence changed")
            batch_ids = []
            for line in raw.decode("utf-8").splitlines():
                item = json.loads(line)
                if item["path"] not in by_path:
                    raise ValueError("Native OCR batch has an unknown input")
                job = by_path[item["path"]]
                key = job["asset_id"]
                if key in native_samples:
                    raise ValueError("Native OCR input was recorded twice")
                native_samples[key] = candidate_record(item, job)
                batch_ids.append(key)
            if batch_ids != batch["asset_ids"]:
                raise ValueError("Native OCR batch population changed")
            batches.append(batch)
        for sample in saved["samples"]:
            key = sample["asset_id"]
            if key not in expected or key in samples or sample["rgb_pixels_sha256"] != expected[key]["rgb_pixels_sha256"]:
                raise ValueError("OCR checkpoint has an unknown, duplicate or changed input")
            if sample != native_samples.get(key):
                raise ValueError("OCR candidates differ from native batch evidence")
            samples[key] = sample
        detections = sum(len(sample["candidates"]) for sample in samples.values())
        if set(samples) != set(native_samples) or len(samples) != saved["processed_surfaces"] or detections != saved["detections"]:
            raise ValueError("OCR checkpoint summary or population changed")
    pending = [job for job in jobs if job["asset_id"] not in samples]

    def checkpoint():
        ordered = [samples[job["asset_id"]] for job in jobs if job["asset_id"] in samples]
        record = {**context, "state": "complete" if len(ordered) == len(jobs) else "in_progress",
                  "processed_surfaces": len(ordered), "detections": sum(len(s["candidates"]) for s in ordered),
                  "samples": ordered, "batches": batches}
        write_atomic(path, json_bytes(record))
        return record

    checkpoint()
    for start in range(0, len(pending), batch_size):
        selected = pending[start:start + batch_size]
        inputs = {str((output / job["input_path"]).resolve()): job for job in selected}
        result = subprocess.run([str(binary), *inputs], capture_output=True, text=True, check=True, timeout=60)
        raw_records = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
        if len(raw_records) != len(inputs) or {r.get("path") for r in raw_records} != set(inputs):
            raise ValueError("OCR response population differs from the input batch")
        batch = {}
        for raw in raw_records:
            job = inputs[raw["path"]]
            batch[job["asset_id"]] = candidate_record(raw, job)
        relative = f"ocr-raw/batch-{len(samples):03d}.jsonl"
        raw_bytes = result.stdout.encode("utf-8")
        write_atomic(output / relative, raw_bytes)
        batches.append({"path": relative, "sha256": sha(raw_bytes), "asset_ids": list(batch)})
        samples.update(batch)
        checkpoint()
    final = checkpoint()
    return {"family_id": family_id, "state": final["state"], "source_surfaces": len(jobs),
            "processed_surfaces": final["processed_surfaces"], "detections": final["detections"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iso", type=Path, required=True)
    parser.add_argument("--family", action="append", required=True)
    parser.add_argument("--batch-size", type=int, default=12)
    parser.add_argument("--restart", action="store_true", help="Regenerate machine OCR candidates; authored catalog reviews stay intact")
    args = parser.parse_args()
    try:
        if not 1 <= args.batch_size <= 32:
            raise ValueError("OCR batch size must be between 1 and 32")
        spec = load_spec()
        families = {f["family_id"]: f for f in spec["families"]}
        if len(set(args.family)) != len(args.family) or any(f not in families for f in args.family):
            raise ValueError("Duplicate or unknown OCR family")
        source = args.iso.resolve()
        before = source.stat()
        selected = [families[f] for f in args.family]
        baseline, material = source_records(source, spec, selected)
        binary, engine = native_engine()
        for family in selected:
            output = ROOT / "work/scope/graphics" / family["family_id"]
            items = material[family["family_id"]]
            family_checkpoint("verify", output, family, baseline, items, spec)
            result = ocr_family(output, family["family_id"], [record for record, _ in items],
                                binary, engine, args.batch_size, args.restart)
            print(json.dumps(result, ensure_ascii=False), flush=True)
        after = source.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise ValueError("Source changed during OCR collection")
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
