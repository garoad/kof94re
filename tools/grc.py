#!/usr/bin/env python3
"""Bounded GRC byte-LZ codec identified in SLPS-25448.

Consumer: EE VA 0x216ff0 (unrolled) and 0x217470 (counted).
This module supports backward distances 1..255. Distance zero reads from the
consumer's current destination and is deliberately rejected, not treated as
256. Source/menu support and independent runtime evidence are recorded in
docs/menu-poc.md. No arbitrary GRC container or palette layout is implied.
"""

from collections import defaultdict, deque
from dataclasses import dataclass


@dataclass(frozen=True)
class Decoded:
    data: bytes
    consumed: int


def decompress(stored: bytes, *, limit: int, trailing: bool = False) -> Decoded:
    if type(limit) is not int or limit < 0:
        raise ValueError("A nonnegative output limit is required")
    output = bytearray()
    cursor = 0
    while cursor < len(stored):
        token = stored[cursor]
        cursor += 1
        if token == 0xC0:
            if not trailing and cursor != len(stored):
                raise ValueError("Bytes after the GRC terminator")
            return Decoded(bytes(output), cursor)
        if token < 0xC0:
            if len(output) == limit:
                raise ValueError("GRC output exceeds its limit")
            output.append(token)
            continue
        if cursor == len(stored):
            raise ValueError("Truncated GRC operand")
        operand = stored[cursor]
        cursor += 1
        if token == 0xC1:
            if len(output) == limit:
                raise ValueError("GRC output exceeds its limit")
            output.append(operand)
            continue
        length = token & 0x3F
        if not 1 <= operand <= min(255, len(output)):
            raise ValueError("GRC reference is zero or precedes its output")
        if len(output) + length > limit:
            raise ValueError("GRC match exceeds its output limit")
        # Forward byte copies intentionally permit overlapping matches.
        for _ in range(length):
            output.append(output[-operand])
    raise ValueError("Missing GRC terminator")


def compress(data: bytes) -> bytes:
    """Deterministic greedy encoder, maximum length 63 and distance 255.

    Matches of length two are legal in the consumer but omitted by this
    encoder. Source-byte reproduction is not a canonical-format requirement.
    """
    history = defaultdict(deque)
    encoded = bytearray()
    cursor = 0
    while cursor < len(data):
        maximum = min(63, len(data) - cursor)
        best_length = 0
        best_distance = 0
        if maximum >= 3:
            candidates = history[data[cursor:cursor + 3]]
            while candidates and candidates[0] < cursor - 255:
                candidates.popleft()
            for prior in reversed(candidates):
                distance = cursor - prior
                if data[prior:prior + maximum] == data[cursor:cursor + maximum]:
                    best_length, best_distance = maximum, distance
                    break
                length = 3
                while length < maximum and data[prior + length] == data[cursor + length]:
                    length += 1
                if length > best_length:
                    best_length, best_distance = length, distance
        if best_length >= 3:
            encoded.extend((0xC0 | best_length, best_distance))
            step = best_length
        else:
            value = data[cursor]
            if value >= 0xC0:
                encoded.append(0xC1)
            encoded.append(value)
            step = 1
        for position in range(cursor, cursor + step):
            if position + 3 <= len(data):
                key = data[position:position + 3]
                queue = history[key]
                while queue and queue[0] < position - 255:
                    queue.popleft()
                queue.append(position)
        cursor += step
    encoded.append(0xC0)
    return bytes(encoded)
