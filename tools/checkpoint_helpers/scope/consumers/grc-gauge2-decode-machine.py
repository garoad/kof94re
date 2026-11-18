#!/usr/bin/env python3
"""Interpret the fixed counted GRC decoder's integer/branch instructions.

This bounded source-code audit is independent of tools/grc.py. It omits the
disc loader, CPU timing, caches, GS, and gameplay; it is not emulator evidence.
"""

import hashlib
import struct

START, END = 0x217470, 0x217528
MASK64 = (1 << 64) - 1


def signed(value, bits):
    value &= (1 << bits) - 1
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def run(executable, stored, *, destination, limit, code_sha256):
    offset = executable.offset(START, END - START)
    code = executable.data[offset:offset + END - START]
    if hashlib.sha256(code).hexdigest() != code_sha256:
        raise ValueError("Counted decoder instruction baseline changed")
    if not stored or not 0 <= limit < 0x1000000:
        raise ValueError("Unbounded decoder input/output")
    input_base, return_pc = 0x10000000, 0x30000000
    regs = [0] * 32
    regs[4], regs[5], regs[31] = input_base, destination, return_pc
    output = bytearray()
    pc, steps, input_reads, output_reads = START, 0, 0, 0
    max_input_offset, max_backward_distance = -1, 0
    visited = set()
    instructions = {address: struct.unpack_from("<I", code, address - START)[0]
                    for address in range(START, END, 4)}

    def word_at(address):
        nonlocal steps
        if address not in instructions:
            raise ValueError(f"Decoder left the fixed range: {address:08x}")
        steps += 1
        if steps > len(stored) * 48 + limit * 16 + 64:
            raise ValueError("Decoder exceeded the bounded instruction budget")
        visited.add(address)
        return instructions[address]

    def write(register, value):
        if register:
            regs[register] = value & MASK64

    def ordinary(word):
        nonlocal input_reads, output_reads, max_input_offset, max_backward_distance
        if word == 0:
            return
        op, rs, rt = word >> 26, (word >> 21) & 31, (word >> 16) & 31
        immediate = word & 0xFFFF
        if op == 0 and word & 63 == 0x2D:  # daddu
            write((word >> 11) & 31, regs[rs] + regs[rt])
        elif op == 0 and word & 63 == 0x23:  # subu, sign-extended 32-bit result
            write((word >> 11) & 31, signed(regs[rs] - regs[rt], 32))
        elif op == 9:  # addiu, sign-extended 32-bit result
            write(rt, signed(regs[rs] + signed(immediate, 16), 32))
        elif op == 12:
            write(rt, regs[rs] & immediate)
        elif op == 36:  # lbu: original source or previously written output
            address = regs[rs] + signed(immediate, 16)
            position = address - input_base
            if 0 <= position < len(stored):
                input_reads += 1
                max_input_offset = max(max_input_offset, position)
                write(rt, stored[position])
            else:
                position = address - destination
                if not 0 <= position < len(output):
                    raise ValueError("Decoder read outside source or produced output")
                output_reads += 1
                max_backward_distance = max(max_backward_distance, len(output) - position)
                write(rt, output[position])
        elif op == 40:  # sb: require a contiguous, bounded write population
            address = regs[rs] + signed(immediate, 16)
            if address != destination + len(output) or len(output) >= limit:
                raise ValueError("Decoder write is noncontiguous or exceeds its limit")
            output.append(regs[rt] & 0xFF)
        else:
            raise ValueError(f"Unsupported fixed-decoder instruction: {word:08x}")

    while pc != return_pc:
        word = word_at(pc)
        op, rs, rt = word >> 26, (word >> 21) & 31, (word >> 16) & 31
        if op in (4, 5):
            equal = regs[rs] == regs[rt]
            taken = equal if op == 4 else not equal
            target = pc + 4 + (signed(word & 0xFFFF, 16) << 2) if taken else pc + 8
            ordinary(word_at(pc + 4))
            pc = target
        elif op == 0 and word & 63 == 8:
            if rs != 31 or regs[rs] != return_pc:
                raise ValueError("Unexpected decoder return")
            ordinary(word_at(pc + 4))
            pc = return_pc
        else:
            ordinary(word)
            pc += 4
    if regs[2] != len(output) or regs[5] != destination + len(output):
        raise ValueError("Decoder return count/destination differs from its writes")
    terminator = regs[4] - input_base
    if not 0 <= terminator < len(stored) or stored[terminator] != 0xC0:
        raise ValueError("Decoder did not return at a source terminator")
    return bytes(output), {
        "input_bytes_consumed_including_terminator": terminator + 1,
        "terminator_offset": terminator, "return_count": regs[2],
        "write_start_va": destination, "write_end_va_exclusive": regs[5],
        "write_bytes": len(output), "input_reads": input_reads,
        "output_reference_reads": output_reads, "max_input_read_offset": max_input_offset,
        "max_backward_distance": max_backward_distance,
        "executed_instructions": steps, "visited_instruction_addresses": sorted(visited),
        "instruction_range": {"start_va": START, "end_va_exclusive": END,
                              "sha256": code_sha256},
        "method_limit": "Fixed integer/branch instructions with checked delay slots and bounded byte memory; no disc IO, complete R5900 CPU, GS, or normal-play evidence."
    }


def source_pointer(executable, *, width, height, index, pixels):
    """Audit nine fixed instructions through the image-transfer call's delay slot.

    R5900 mult writes the low 32-bit product to rd. HI/LO are omitted because
    this fixed slice never reads them. No called transfer code is executed.
    """
    start, end = 0x36CC2C, 0x36CC50
    descriptor, stack = 0x10000000, 0x20000000
    fields = {descriptor + 0x70: width, descriptor + 0x74: height,
              descriptor + 0x80: index, descriptor + 0x8C: pixels}
    regs = [0] * 32
    regs[16], regs[29] = descriptor, stack
    call = None
    for pc in range(start, end, 4):
        word = struct.unpack_from("<I", executable.data, executable.offset(pc))[0]
        op, rs, rt = word >> 26, (word >> 21) & 31, (word >> 16) & 31
        rd, immediate = (word >> 11) & 31, word & 0xFFFF
        if op == 35:
            address = regs[rs] + signed(immediate, 16)
            if address not in fields:
                raise ValueError("Transfer read outside the supplied descriptor fields")
            regs[rt] = signed(fields[address], 32)
        elif op == 0 and word & 63 == 0x18:
            regs[rd] = signed(signed(regs[rs], 32) * signed(regs[rt], 32), 32)
        elif op == 0 and word & 63 == 0x21:
            regs[rd] = signed(regs[rs] + regs[rt], 32)
        elif op == 9:
            regs[rt] = signed(regs[rs] + signed(immediate, 16), 32)
        elif op == 3 and pc == 0x36CC48:
            call = ((pc + 4) & 0xF0000000) | ((word & 0x3FFFFFF) << 2)
            if call != 0x1018E0:
                raise ValueError("Unexpected fixed image-transfer target")
            regs[31] = pc + 8
        else:
            raise ValueError("Unexpected fixed transfer-slice instruction")
        regs[0] = 0
    if call is None or regs[4] != stack + 0x40:
        raise ValueError("Transfer slice did not establish its captured call")
    return regs[5] & 0xFFFFFFFF
