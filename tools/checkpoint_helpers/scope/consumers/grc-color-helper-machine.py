#!/usr/bin/env python3
"""Execute the numeric helper's inspected integer/branch subset, stubbing its builder."""

import struct

START, RETURN_PREAMBLE, BUILDER = 0x36C530, 0x36C628, 0x36C260
MASK64 = (1 << 64) - 1


def signed(value, bits):
    value &= (1 << bits) - 1
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def run(executable, data, x=312, y=56, atlas=0x1C86300, style=0xFFF2):
    if not data:
        raise ValueError("No first byte for the machine consumer")
    registers = [0] * 32
    input_base = 0x10000000
    registers[4:9] = [input_base, x & MASK64, y & MASK64, atlas, style]
    registers[29] = 0x20000000
    pc, calls, reads, steps = START, [], [], 0

    def word_at(address):
        if not START <= address < RETURN_PREAMBLE or address % 4:
            raise ValueError(f"Machine left the inspected helper: {address:08x}")
        return struct.unpack_from("<I", executable.data, executable.offset(address))[0]

    def write(register, value):
        if register:
            registers[register] = value & MASK64

    def ordinary(word):
        if word == 0:
            return
        op, rs, rt = word >> 26, (word >> 21) & 31, (word >> 16) & 31
        immediate = word & 0xFFFF
        if op == 0 and word & 63 == 0x2D:  # daddu
            write((word >> 11) & 31, registers[rs] + registers[rt])
        elif op == 9:  # addiu: 32-bit sum with sign extension
            write(rt, signed(registers[rs] + signed(immediate, 16), 32))
        elif op == 12:  # andi
            write(rt, registers[rs] & immediate)
        elif op == 10:  # slti
            write(rt, int(signed(registers[rs], 64) < signed(immediate, 16)))
        elif op == 36:  # lbu
            position = registers[rs] + signed(immediate, 16) - input_base
            if not 0 <= position < len(data):
                raise ValueError("Machine lookahead exceeds the bounded input")
            reads.append(position)
            write(rt, data[position])
        elif op in (31, 63) and rs == 29:  # sq/sd stack preservation, unused by this slice
            pass
        else:
            raise ValueError(f"Unsupported integer-subset instruction: {word:08x}")

    while pc != RETURN_PREAMBLE:
        steps += 1
        if steps > (len(data) + 1) * 96:
            raise ValueError("Machine slice exceeded its bounded step budget")
        word = word_at(pc)
        op, rs, rt = word >> 26, (word >> 21) & 31, (word >> 16) & 31
        if op in (4, 5, 1):
            if op == 4:
                taken = registers[rs] == registers[rt]
            elif op == 5:
                taken = registers[rs] != registers[rt]
            elif rt == 1:
                taken = signed(registers[rs], 64) >= 0
            else:
                raise ValueError("Unsupported REGIMM branch")
            target = pc + 4 + (signed(word & 0xFFFF, 16) << 2) if taken else pc + 8
            ordinary(word_at(pc + 4))
            pc = target
        elif op == 3:
            target = ((pc + 4) & 0xF0000000) | ((word & 0x3FFFFFF) << 2)
            if target != BUILDER:
                raise ValueError("Unexpected machine-slice call target")
            registers[31] = pc + 8
            ordinary(word_at(pc + 4))
            calls.append({"source_code": data[registers[20] - input_base],
                          "x": registers[4], "y": registers[5],
                          "width": registers[6], "height": registers[7],
                          "source_base_va": registers[8], "first_cell": registers[9],
                          "builder_scale": registers[10], "style": registers[11]})
            pc += 8
        else:
            ordinary(word)
            pc += 4
    return {"calls": calls, "consumed_size": registers[20] - input_base + 1,
            "final_x_u16": registers[19] & 0xFFFF, "read_offsets": reads, "steps": steps}
