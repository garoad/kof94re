#!/usr/bin/env python3
"""Read-only EE memory poller over PINE for an isolated PCSX2 run.

Only MsgRead32 (opcode 2) is ever sent; there is no write, state, or title opcode.
Polling sees value changes, not the writing PC.
"""

import argparse
import json
import os
from pathlib import Path
import socket
import struct
import sys
import time

READ32 = 2
STATUS = 0x0F
DEFAULT_SLOT = 28011


def socket_path(slot):
    base = os.environ.get("TMPDIR", "/tmp").rstrip("/")
    return f"{base}/pcsx2.sock" + ("" if slot == DEFAULT_SLOT else f".{slot}")


def read_exact(sock, size):
    data = b""
    while len(data) < size:
        chunk = sock.recv(size - len(data))
        if not chunk:
            raise ConnectionError("PINE socket closed")
        data += chunk
    return data


class PineBusy(ValueError):
    """PINE answered with a failure status, e.g. no VM running yet."""


def request(sock, body):
    sock.sendall(struct.pack("<I", len(body) + 4) + body)
    size = struct.unpack("<I", read_exact(sock, 4))[0]
    reply = read_exact(sock, size - 4)
    if reply[0] != 0:
        raise PineBusy("PINE command failed")
    return reply[1:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--slot", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True, help="new JSONL file")
    parser.add_argument("--start", type=lambda v: int(v, 0), default=0xB2F740)
    parser.add_argument("--words", type=int, default=20)
    parser.add_argument("--interval", type=float, default=0.01)
    parser.add_argument("--seconds", type=float, default=60)
    parser.add_argument("--connect-timeout", type=float, default=90)
    parser.add_argument("--delay", type=float, default=0, help="seconds to wait before connecting")
    args = parser.parse_args()
    if args.words < 1 or args.words > 64:
        parser.error("--words must be 1..64")
    path = socket_path(args.slot)
    time.sleep(args.delay)
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    deadline = time.time() + args.connect_timeout
    while True:
        try:
            sock.connect(path)
            break
        except OSError:
            if time.time() > deadline:
                sys.exit("PINE socket not available: " + path)
            time.sleep(0.5)
    sock.settimeout(5)
    body = b"".join(bytes([READ32]) + struct.pack("<I", args.start + 4 * i) for i in range(args.words))
    previous = None
    polls = changes = 0
    started = time.time()
    with args.out.open("x", encoding="utf-8") as out:
        out.write(json.dumps({"event": "start", "socket": path, "start": hex(args.start),
                              "words": args.words, "interval": args.interval}) + "\n")
        try:
            while time.time() - started < args.seconds:
                try:
                    reply = request(sock, body)
                except PineBusy:
                    time.sleep(0.25)
                    continue
                values = list(struct.unpack("<" + "I" * args.words, reply))
                polls += 1
                if values != previous:
                    changes += 1
                    out.write(json.dumps({"event": "change", "t": round(time.time() - started, 3),
                                          "poll": polls, "values": [f"{v:08x}" for v in values]}) + "\n")
                    out.flush()
                    previous = values
                time.sleep(args.interval)
        except (ConnectionError, OSError, ValueError) as error:
            out.write(json.dumps({"event": "error", "error": str(error), "poll": polls}) + "\n")
        out.write(json.dumps({"event": "end", "polls": polls, "changes": changes,
                              "seconds": round(time.time() - started, 3)}) + "\n")


if __name__ == "__main__":
    main()
