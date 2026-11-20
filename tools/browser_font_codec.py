"""ACCESS/NEC 'Maru Gothic M' outline-font blob of NF25_CD.ELF (VA 0x324070): parser, tokenizer and re-encoder.
Read-only on inputs. Grammar was read from MIPS code of NF25_CD.ELF:
  0x2252d8 (record fetch) -> 0x224198 (big-endian header/record/size swaps, record lookup)
  0x2250d0 (opcode loop) -> 0x224518 (moveto) 0x224aa0 (line family) 0x224bc8 (std curve) 0x224e68 (ext curve)
  0x2244b0 (bit reader: 16-bit big-endian window, MSB first), operand readers 0x224628 0x224698 0x224800 0x224838 0x224870 0x2248a8 0x2245d8 0x224600.
Glyph coordinate space is 0..255 on both axes (8-bit absolute moveto), y up."""
import struct, collections, sys
sys.dont_write_bytecode = True
ELF = '/Users/hmc/Documents/workspace/kof94/work/extracted/NF25_CD.ELF'
BLOB_VA = 0x324070
SEG_VA, SEG_OFF = 0x100000, 0x1000

COVER = collections.Counter()   # curve operand-form combinations seen by tokenize() since last reset
class BitErr(Exception): pass

def sj2ku(c1, c2):
    """0x107c98: Shift-JIS lead/trail -> (ku, ten) via JIS X 0208 row/cell arithmetic (identical to CP932 arithmetic)."""
    j1 = (c1 - 0x81) * 2 + 0x21 if c1 < 0xa0 else (c1 - 0xc1) * 2 + 0x21
    if c2 >= 0x9f: j1 += 1; j2 = c2 - 0x7e
    else: j2 = (c2 - 0x40 + 0x21) if c2 < 0x7f else (c2 - 0x41 + 0x21)
    return j1 - 0x20, j2 - 0x20

def ku2sj(ku, ten):
    j1, j2 = ku + 0x20, ten + 0x20
    c1 = ((j1 + 1) >> 1) + (0x70 if j1 < 0x5f else 0xb0)
    if j1 & 1: c2 = j2 + 0x1f + (1 if j2 >= 0x60 else 0)
    else: c2 = j2 + 0x7e
    return bytes([c1, c2])

class Blob:
    def __init__(self, elf_bytes=None, offset=None):
        self.elf = elf_bytes if elf_bytes is not None else open(ELF, 'rb').read()
        self.o = (BLOB_VA - SEG_VA + SEG_OFF) if offset is None else offset   # file offset 0x225070 for the shipped blob
        self.magic = self.elf[self.o:self.o + 4]
        self.rec_off = struct.unpack_from('>I', self.elf, self.o + 0x10)[0]
        self.data_off = struct.unpack_from('>I', self.elf, self.o + 0x14)[0]
        self.nrec = (self.data_off - self.rec_off) // 0x22
        self.nku = self.nrec // 6
    def _u32(self, x): return struct.unpack_from('>I', self.elf, self.o + x)[0]
    def _u16(self, x): return struct.unpack_from('>H', self.elf, self.o + x)[0]
    def rec(self, ku, ten):
        k, t = ku - 1, ten - 1
        return self.rec_off + k * 0xcc + (t >> 4) * 0x22, t & 15
    def span(self, ku, ten):
        """(offset_from_blob_start, size) of the glyph stream (0x224198: cell 15 size = next record base - (base + sum of 15 sizes))."""
        r, i = self.rec(ku, ten)
        base = self._u32(r)
        sizes = [self._u16(r + 4 + 2 * j) for j in range(15)]
        off = base + sum(sizes[:i])
        n = sizes[i] if i < 15 else self._u32(r + 0x22) - (base + sum(sizes))
        return self.data_off + off, n
    def stream(self, ku, ten):
        a, n = self.span(ku, ten)
        return self.elf[self.o + a: self.o + a + n]
    def used_end(self):
        return max(sum(self.span(k, t)) for k in range(1, self.nku + 1) for t in range(1, 95))

class Bits:
    def __init__(self, data): self.d = data; self.p = 0; self.bit = 0
    def read(self, n):
        if self.p >= len(self.d): raise BitErr('eof')
        hi = self.d[self.p]; lo = self.d[self.p + 1] if self.p + 1 < len(self.d) else 0
        v = (((hi << 8) | lo) >> (16 - n - self.bit)) & ((1 << n) - 1)
        self.bit += n
        if self.bit >= 8: self.p += 1; self.bit -= 8
        return v
    def nbytes(self): return self.p + (1 if self.bit else 0)

# --- operand codecs: each is (decode(bits)->value, encode(value)->[(nbits,val)]) --------------------------------
def d_s(nbits):
    sb = 1 << (nbits - 1)
    def dec(b):
        v = b.read(nbits); return -(v & (sb - 1)) - 1 if v & sb else v + 1
    def enc(x):
        return [(nbits, ((-x - 1) | sb) if x < 0 else x - 1)]
    return dec, enc
S6, S5, S4 = d_s(6), d_s(5), d_s(4)               # 0x224838 / 0x224870 / 0x224800
def _var6_dec(b):                                   # 0x224628
    v = b.read(6); neg = v >> 5; m = v & 31
    if m == 31: m = b.read(8)
    return -m if neg else m
def _var6_enc(x):
    m = abs(x); neg = 1 if x < 0 else 0
    return [(6, (neg << 5) | m)] if m < 31 else [(6, (neg << 5) | 31), (8, m)]
VAR6 = (_var6_dec, _var6_enc)
U8 = (lambda b: b.read(8), lambda x: [(8, x)])      # 0x2248a8
def _nib_dec(b):                                    # 0x2245d8/0x224600: one byte, two signed 3-bit magnitudes (+1), sign bits 0x80 / 0x08
    v = b.read(8)
    dx = (((v >> 4) & 7) + 1) * (-1 if v & 0x80 else 1); dy = ((v & 7) + 1) * (-1 if v & 0x08 else 1)
    return (dx, dy)
def _nib_enc(p):
    dx, dy = p
    return [(8, ((0x80 if dx < 0 else 0) | ((abs(dx) - 1) << 4) | (0x08 if dy < 0 else 0) | (abs(dy) - 1)))]
NIB = (_nib_dec, _nib_enc)
def pair8(sel):                                      # 0x224698: selector = low 2 bits of nibble/byte ; two layouts
    if sel & 3:
        def dec(b):
            v = b.read(8); a = v & 0x90; m = v & 0x6f; xm = (m >> 5) + 1; ym = (m & 15) + 1
            return (-xm if a & 0x80 else xm, -ym if a & 0x10 else ym)
        def enc(p):
            dx, dy = p
            return [(8, (0x80 if dx < 0 else 0) | ((abs(dx) - 1) << 5) | (0x10 if dy < 0 else 0) | (abs(dy) - 1))]
    else:
        def dec(b):
            v = b.read(8); a = v & 0x84; m = v & 0x7b; xm = (m >> 3) + 1; ym = (m & 3) + 1
            return (-xm if a & 0x80 else xm, -ym if a & 4 else ym)
        def enc(p):
            dx, dy = p
            return [(8, (0x80 if dx < 0 else 0) | ((abs(dx) - 1) << 3) | (0x04 if dy < 0 else 0) | (abs(dy) - 1))]
    return dec, enc

def tokenize(data):
    """Parse a glyph stream into a token list [(kind, codec_name, value)...]; ends at the 'end' nibble 1.
    Returns (tokens, bytes_consumed). Raises BitErr on truncated data / invalid first nibble."""
    b = Bits(data); T = []
    def rd(name, codec):
        v = codec[0](b); T.append((name, v)); return v
    def nib(): v = b.read(4); T.append(('n4', v)); return v
    first = nib()
    if first == 1: return T, b.nbytes()
    if first != 0: raise BitErr('bad first nibble')
    rd('x8', U8); rd('y8', U8)
    while True:
        s0 = nib()
        if s0 == 1: break
        c = s0 & 12
        if c == 0:
            if s0 & 2: rd('hv6', S6)
            else: rd('x8', U8); rd('y8', U8)
        elif c == 4:
            if s0 == 4: rd('dx5', S5); rd('dy5', S5)
            elif s0 == 5: rd('y8', U8)
            elif s0 == 6: rd('x8', U8)
            else: rd('x8', U8); rd('y8', U8)
        else:
            lo = nib(); byte = (s0 << 4) | lo; ext = (c == 12)
            COVER[('ext' if ext else 'std', byte & 0x30, byte & 0x0c, byte & 3)] += 1
            r1 = S4 if ext else VAR6
            m = byte & 0x30
            if m in (0x10, 0x20): rd('p1', r1)
            elif ext: rd('p1pair', pair8(byte >> 4))
            elif m == 0x30: rd('p1x', r1); rd('p1y', r1)
            else: rd('p1nib', NIB)
            m2 = byte & 0x0c
            if m2 in (4, 8): rd('p2', VAR6)
            elif m2 == 12: rd('p2x', VAR6); rd('p2y', VAR6)
            else: rd('p2nib', NIB)
            m3 = byte & 3
            r3 = S4 if ext else VAR6
            if m3 in (1, 2): rd('p3', r3)
            elif ext: rd('p3pair', pair8(byte))
            elif m3 == 3: rd('p3x', r3); rd('p3y', r3)
            else: rd('p3nib', NIB)
    return T, b.nbytes()

CODEC = {'x8': U8, 'y8': U8, 'hv6': S6, 'dx5': S5, 'dy5': S5, 'p1nib': NIB, 'p2nib': NIB, 'p3nib': NIB,
         'p2': VAR6, 'p2x': VAR6, 'p2y': VAR6}

def encode_tokens(T):
    """Re-encode tokens independently of the decoder bit reader (operand encoders only). Returns bytes (padded with zero bits to a byte)."""
    out = []   # (nbits,val)
    i = 0; mode = None; cur_byte = None; ext = False; first = True
    # operand codec depends on context (std/ext curve), recomputed while walking
    ctx = None
    for kind, v in T:
        if kind == 'n4': out.append((4, v)); 
        else: pass
    # walk again with state to select codecs
    out = []; i = 0; n = len(T)
    def nxt():
        nonlocal i
        t = T[i]; i += 1; return t
    k, v = nxt(); out.append((4, v))
    if v == 1: return _pack(out)
    for _ in range(2): k, v = nxt(); out += U8[1](v)
    while True:
        k, s0 = nxt(); out.append((4, s0))
        if s0 == 1: break
        c = s0 & 12
        if c == 0:
            if s0 & 2: k, v = nxt(); out += S6[1](v)
            else:
                for _ in range(2): k, v = nxt(); out += U8[1](v)
        elif c == 4:
            if s0 == 4:
                k, v = nxt(); out += S5[1](v); k, v = nxt(); out += S5[1](v)
            elif s0 in (5, 6): k, v = nxt(); out += U8[1](v)
            else:
                for _ in range(2): k, v = nxt(); out += U8[1](v)
        else:
            k, lo = nxt(); out.append((4, lo)); byte = (s0 << 4) | lo; ext = (c == 12)
            r1 = S4 if ext else VAR6; r3 = r1
            m = byte & 0x30
            if m in (0x10, 0x20): k, v = nxt(); out += r1[1](v)
            elif ext: k, v = nxt(); out += pair8(byte >> 4)[1](v)
            elif m == 0x30:
                for _ in range(2): k, v = nxt(); out += r1[1](v)
            else: k, v = nxt(); out += NIB[1](v)
            m2 = byte & 0x0c
            if m2 in (4, 8): k, v = nxt(); out += VAR6[1](v)
            elif m2 == 12:
                for _ in range(2): k, v = nxt(); out += VAR6[1](v)
            else: k, v = nxt(); out += NIB[1](v)
            m3 = byte & 3
            if m3 in (1, 2): k, v = nxt(); out += r3[1](v)
            elif ext: k, v = nxt(); out += pair8(byte)[1](v)
            elif m3 == 3:
                for _ in range(2): k, v = nxt(); out += r3[1](v)
            else: k, v = nxt(); out += NIB[1](v)
    return _pack(out)

def _pack(fields):
    bits = []
    for n, v in fields:
        for j in range(n - 1, -1, -1): bits.append((v >> j) & 1)
    while len(bits) % 8: bits.append(0)
    return bytes(int(''.join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8))

def to_outline(T):
    """Tokens -> contours [[('M',x,y),('L',x,y),('C',x1,y1,x2,y2,x3,y3),...]] using the same state machine as the decoder."""
    cont = []; x = y = 0; i = 0; n = len(T)
    def nxt():
        nonlocal i
        t = T[i]; i += 1; return t
    k, v = nxt()
    if v == 1: return []
    x = nxt()[1]; y = nxt()[1]; cont.append([('M', x, y)])
    while True:
        s0 = nxt()[1]
        if s0 == 1: break
        c = s0 & 12
        if c == 0:
            if s0 & 2:
                d = nxt()[1]
                if s0 == 2: x += d
                else: y += d
                cont[-1].append(('L', x, y))
            else:
                x = nxt()[1]; y = nxt()[1]; cont.append([('M', x, y)])
        elif c == 4:
            if s0 == 4: x += nxt()[1]; y += nxt()[1]
            elif s0 == 5: y = nxt()[1]
            elif s0 == 6: x = nxt()[1]
            else: x = nxt()[1]; y = nxt()[1]
            cont[-1].append(('L', x, y))
        else:
            lo = nxt()[1]; byte = (s0 << 4) | lo; ext = (c == 12)
            m = byte & 0x30
            if m == 0x10: p1 = (x, y + nxt()[1])
            elif m == 0x20: p1 = (x + nxt()[1], y)
            elif ext: d = nxt()[1]; p1 = (x + d[0], y + d[1])
            elif m == 0x30: a = nxt()[1]; b2 = nxt()[1]; p1 = (x + a, y + b2)
            else: d = nxt()[1]; p1 = (x + d[0], y + d[1])
            m2 = byte & 0x0c
            if m2 == 4: p2 = (p1[0], p1[1] + nxt()[1])
            elif m2 == 8: p2 = (p1[0] + nxt()[1], p1[1])
            elif m2 == 12: a = nxt()[1]; b2 = nxt()[1]; p2 = (p1[0] + a, p1[1] + b2)
            else: d = nxt()[1]; p2 = (p1[0] + d[0], p1[1] + d[1])
            m3 = byte & 3
            if m3 == 1: p3 = (p2[0], p2[1] + nxt()[1])
            elif m3 == 2: p3 = (p2[0] + nxt()[1], p2[1])
            elif ext: d = nxt()[1]; p3 = (p2[0] + d[0], p2[1] + d[1])
            elif m3 == 3: a = nxt()[1]; b2 = nxt()[1]; p3 = (p2[0] + a, p2[1] + b2)
            else: d = nxt()[1]; p3 = (p2[0] + d[0], p2[1] + d[1])
            cont[-1].append(('C',) + p1 + p2 + p3); x, y = p3
    return cont

def cmd_words(cont):
    """Words emitted into the 0x1000-byte command buffer by 0x2250d0: move 3, line 3, curve 7, close 1 per contour, end 1."""
    if not cont: return 1
    w = 0
    for c in cont:
        w += 3 + 1
        for op in c[1:]: w += 3 if op[0] == 'L' else 7
    return w + 1

def decode(data):
    T, used = tokenize(data); return to_outline(T), used

# ----------------------------------------------------------------------------------------------------------------
# Encoder (outline -> bit stream) using only operand forms that the decoder above accepts. This is OUR writer; the game
# only ever reads. Generic forms: line = hv6 | dx5dy5 | absolute x8y8 ; curve = standard curve with p1/p2/p3 all (dx,dy) 6-bit-var.
def encode_outline(cont):
    """Contours -> glyph stream bytes (zero-padded to even length like the shipped data). Absolute coordinates must be 0..255."""
    if not cont: return b'\x10\x00'
    F = []
    for c in cont:
        _, x, y = c[0]
        F.append((4, 0)); F += U8[1](x) + U8[1](y)
        px, py = x, y
        for op in c[1:]:
            if op[0] == 'L':
                x2, y2 = op[1], op[2]; dx, dy = x2 - px, y2 - py
                if dy == 0 and 1 <= abs(dx) <= 32: F.append((4, 2)); F += S6[1](dx)
                elif dx == 0 and 1 <= abs(dy) <= 32: F.append((4, 3)); F += S6[1](dy)
                elif 1 <= abs(dx) <= 16 and 1 <= abs(dy) <= 16: F.append((4, 4)); F += S5[1](dx) + S5[1](dy)
                else: F.append((4, 7)); F += U8[1](x2) + U8[1](y2)
                px, py = x2, y2
            else:
                x1, y1, x2, y2, x3, y3 = op[1:]
                F.append((4, 0xB)); F.append((4, 0xF))
                for a, b2 in ((x1 - px, y1 - py), (x2 - x1, y2 - y1), (x3 - x2, y3 - y2)):
                    F += VAR6[1](a) + VAR6[1](b2)
                px, py = x3, y3
    F.append((4, 1))
    out = _pack(F)
    return out + (b'\x00' if len(out) % 2 else b'')


# ----------------------------------------------------------------------------------------------------------------
def build_image(blob, replacements=None, rows=None):
    """Re-pack a blob image (header + record table + glyph data) from a parsed Blob, replacing streams {(ku,ten): bytes}; rows >= blob.nku adds empty
    rows (every cell = b'\x10\x00'). Same layout rules the game reads (0x224198): header copy with +0x14 = 0x60 + rows*0xcc,
    per record base (u32 BE, relative to data_off) + 15 u16 sizes, 16th size implied by the next base. Returns bytes. Does not touch the ELF."""
    replacements = replacements or {}
    rows = rows or blob.nku
    empty = b'\x10\x00'
    hdr = bytearray(blob.elf[blob.o:blob.o + blob.rec_off])
    data_off = blob.rec_off + rows * 6 * 0x22
    struct.pack_into('>I', hdr, 0x14, data_off)
    table = bytearray(); data = bytearray()
    for ku in range(1, rows + 1):
        for rec in range(6):
            base = len(data); sizes = []
            for i in range(16):
                ten = rec * 16 + i + 1
                if ku <= blob.nku and ten <= 94: s = blob.stream(ku, ten)
                elif ku <= blob.nku and ten <= 96: s = empty if ku < blob.nku else b''   # spare cells 95/96: shipped last row has none
                else: s = empty
                s = replacements.get((ku, ten), s)
                if ten <= 94 and len(s) > 0x200: raise ValueError('stream over 0x200 at %s' % ((ku, ten),))
                data += s; sizes.append(len(s))
            table += struct.pack('>I', base) + b''.join(struct.pack('>H', x) for x in sizes[:15])
    return bytes(hdr) + bytes(table) + bytes(data)
