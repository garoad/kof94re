#!/usr/bin/env python3
"""Evaluate bounded straight caller slices with explicit dynamic memory inputs."""

import struct

MASK64 = (1 << 64) - 1


def signed(value, bits):
    value &= (1 << bits) - 1
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def run(executable, start, end, initial=None, memory=None):
    registers = [None] * 32
    registers[0] = 0
    for key, value in (initial or {}).items():
        registers[key] = value & MASK64
    memory, calls = memory or {}, []

    def value(register):
        if registers[register] is None:
            raise ValueError(f"Unspecified slice register: {register}")
        return registers[register]

    def write(register, result):
        if register:
            registers[register] = result & MASK64

    def read(address, size):
        if address in memory:
            return memory[address] & ((1 << (size * 8)) - 1)
        offset = executable.offset(address, size)
        return int.from_bytes(executable.data[offset:offset + size], "little")

    def ordinary(word):
        if not word:
            return
        op, rs, rt = word >> 26, (word >> 21) & 31, (word >> 16) & 31
        immediate = word & 0xFFFF
        if op == 15:
            write(rt, signed(immediate << 16, 32))
        elif op == 9:
            write(rt, signed(value(rs) + signed(immediate, 16), 32))
        elif op == 13:
            write(rt, value(rs) | immediate)
        elif op == 12:
            write(rt, value(rs) & immediate)
        elif op in (32, 36, 37):
            size = 2 if op == 37 else 1
            loaded = read(value(rs) + signed(immediate, 16), size)
            write(rt, signed(loaded, 8) if op == 32 else loaded)
        elif op == 0:
            function, rd, shift = word & 63, (word >> 11) & 31, (word >> 6) & 31
            if function == 0:
                write(rd, signed(value(rt) << shift, 32))
            elif function == 0x21:
                write(rd, signed(value(rs) + value(rt), 32))
            elif function == 0x2D:
                write(rd, value(rs) + value(rt))
            elif function == 0x3C:
                write(rd, value(rt) << (shift + 32))
            elif function == 0x3F:
                write(rd, signed(value(rt), 64) >> (shift + 32))
            else:
                raise ValueError(f"Unsupported slice SPECIAL instruction: {word:08x}")
        else:
            raise ValueError(f"Unsupported straight-slice instruction: {word:08x}")

    pc = start
    while pc < end:
        word = struct.unpack_from("<I", executable.data, executable.offset(pc))[0]
        if word >> 26 == 3:
            target = ((pc + 4) & 0xF0000000) | ((word & 0x3FFFFFF) << 2)
            delay = struct.unpack_from("<I", executable.data, executable.offset(pc + 4))[0]
            ordinary(delay)
            if target == 0x36C260:
                call = {"call_va": pc, "helper_va": target, "x": value(4), "y": value(5),
                        "width": value(6), "height": value(7), "source_base_va": value(8),
                        "first_cell": value(9), "builder_scale": value(10), "style": value(11)}
            elif target == 0x36C650:
                call = {"call_va": pc, "helper_va": target, "input_va": value(4), "x": value(5),
                        "y": value(6), "source_base_va": value(7), "style": value(8)}
            else:
                raise ValueError("Unexpected straight-slice call target")
            calls.append(call)
            for register in [2, 3, *range(4, 16), 24, 25]:
                registers[register] = None
            pc += 8
        else:
            ordinary(word)
            pc += 4
    return calls
