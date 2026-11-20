#!/usr/bin/env python3
"""Run one hidden, isolated PCSX2 boot with timed PID-only input and read-only PINE polling.

Writes everything under a new work/ run folder. Does not activate PCSX2 or touch the input source.
A timeline is a JSON list of [seconds, [keycodes], hold_ms_or_null] entries.
"""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import time
import zipfile

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", required=True, type=Path)
    parser.add_argument("--timeline", required=True, type=Path)
    parser.add_argument("--seconds", type=float, required=True)
    parser.add_argument("--slot", type=int, default=28211)
    parser.add_argument("--start", default="0xB2F740")
    parser.add_argument("--words", default="20")
    args = parser.parse_args()
    run = args.run_dir.resolve()
    if not run.is_relative_to((ROOT / "work").resolve()):
        parser.error("--run-dir must be in work/")
    timeline = json.loads(args.timeline.read_text(encoding="utf-8"))
    run.parent.mkdir(parents=True, exist_ok=True)
    supervisor = subprocess.Popen([sys.executable, str(TOOLS / "pcsx2_runtime_background_v2.py"),
                                   "--run-dir", str(run)],
                                  stdout=(run.parent / (run.name + "-launcher.out")).open("x"),
                                  stderr=subprocess.STDOUT)
    poll = subprocess.Popen([sys.executable, str(TOOLS / "pcsx2_pine_poll.py"), "--slot", str(args.slot),
                             "--delay", "12", "--start", args.start, "--words", args.words,
                             "--seconds", str(args.seconds - 12),
                             "--out", str(run.parent / (run.name + "-poll.jsonl"))],
                            stdout=(run.parent / (run.name + "-poll.out")).open("x"),
                            stderr=subprocess.STDOUT)
    status = run / "session-status.json"
    began = time.time()
    while not status.exists():
        if time.time() - began > 60 or supervisor.poll() is not None:
            break
        time.sleep(0.5)
    pid = json.loads(status.read_text())["pid"] if status.exists() else None
    log = run.parent / (run.name + "-inputs.jsonl")
    started = time.time()
    with log.open("x", encoding="utf-8") as out:
        for at, keys, hold in sorted(timeline, key=lambda row: row[0]):
            # A key list [122] saves a state (F1); its Screenshot.png is read later from the .p2s.
            while time.time() - started < at:
                if supervisor.poll() is not None:
                    break
                time.sleep(0.1)
            if supervisor.poll() is not None:
                out.write(json.dumps({"event": "supervisor-exited", "t": round(time.time() - started, 1)}) + "\n")
                break
            command = [str(run / "pcsx2-background"), "input", str(pid)]
            if hold:
                command += ["--hold-ms", str(hold)]
            command += [str(key) for key in keys]
            result = subprocess.run(command, capture_output=True, text=True, timeout=120)
            out.write(json.dumps({"event": "input", "t": round(time.time() - started, 1), "keys": keys,
                                  "hold_ms": hold, "returncode": result.returncode,
                                  "output": result.stdout.strip()[-1500:]}) + "\n")
            out.flush()
            if result.returncode:
                break
            if keys == [122]:
                # v2: keep the Screenshot.png of every state save; the .p2s slot is overwritten each time.
                time.sleep(4)
                shots = run.parent / (run.name + "-shots")
                shots.mkdir(exist_ok=True)
                for state in (run / "runtime-data/PCSX2/sstates").glob("*.p2s"):
                    try:
                        with zipfile.ZipFile(state) as archive:
                            (shots / f"t{int(time.time() - started):04d}.png").write_bytes(archive.read("Screenshot.png"))
                    except (zipfile.BadZipFile, KeyError, OSError):
                        pass
        while time.time() - started < args.seconds and supervisor.poll() is None:
            time.sleep(0.5)
    supervisor.terminate()
    try:
        supervisor.wait(timeout=20)
    except subprocess.TimeoutExpired:
        supervisor.kill()
    try:
        poll.wait(timeout=30)
    except subprocess.TimeoutExpired:
        poll.kill()
    print(json.dumps({"run": str(run.relative_to(ROOT)), "pid": pid, "supervisor_exit": supervisor.returncode}))


if __name__ == "__main__":
    main()
