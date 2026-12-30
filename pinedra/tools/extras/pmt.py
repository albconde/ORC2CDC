"""The models of the PS2 disc (SLES-53998) in the engine's own format, with Python's standard library alone.

A block: number of registers, number of textures, size A, size B; the offsets below count from byte 16. A register is
eight pairs (count, offset): 0 nodes (56 bytes), 1 what each node draws, 2 groups of rows of 3 (the VU1's packets), 4
material, texture and GS state of each group, 5 materials (64 bytes), 6 matrices, 7 GS states (48 bytes)."""
import math, struct
from collections import Counter
from operator import itemgetter

BT32 = ((0, 1, 4, 5, 16, 17, 20, 21), (2, 3, 6, 7, 18, 19, 22, 23), (8, 9, 12, 13, 24, 25, 28, 29), (10, 11, 14, 15, 26, 27, 30, 31))
BT16 = ((0, 2, 8, 10), (1, 3, 9, 11), (4, 6, 12, 14), (5, 7, 13, 15), (16, 18, 24, 26), (17, 19, 25, 27), (20, 22, 28, 30), (21, 23, 29, 31))


# ---- where the GS keeps a pixel (bw: the buffer's width / 64)
def at32(x, y, bw):
    return ((y >> 5) * bw + (x >> 6)) * 2048 + BT32[y >> 3 & 3][x >> 3 & 7] * 64 + (y >> 1 & 3) * 16 + (y & 1) * 2 + (x & 1) + (x >> 1 & 3) * 4


def at16(x, y, bw):
    return ((y >> 6) * bw + (x >> 6)) * 4096 + BT16[y >> 3 & 7][x >> 4 & 3] * 128 + (y >> 1 & 3) * 32 + (y & 1) * 4 + (x & 1) * 2 + (x >> 1 & 3) * 8 + (x >> 3 & 1)


def at8(x, y, bw):
    c = x ^ 4 if (y >> 1 ^ y >> 2) & 1 else x
    return ((y >> 6) * (bw >> 1) + (x >> 7)) * 8192 + BT32[y >> 4 & 3][x >> 4 & 7] * 256 + (y >> 2 & 3) * 64 + (y >> 1 & 1) + (y & 1) * 8 + (c & 1) * 4 + (c >> 1 & 3) * 16 + (c >> 3 & 1) * 2


def at4(x, y, bw):
    c = x ^ 4 if (y >> 1 ^ y >> 2) & 1 else x
    return ((y >> 7) * (bw >> 1) + (x >> 7)) * 16384 + BT16[y >> 4 & 7][x >> 5 & 3] * 512 + (y >> 2 & 3) * 128 + (y >> 1 & 1) + (y & 1) * 16 + (c & 1) * 8 + (c >> 1 & 3) * 32 + (c >> 3 & 3) * 2


def spread(v):
    return sum((v >> b & 1) << 2 * b for b in range(10))


def twiddled(w, h):
    """[(x, y)] in the PowerVR's order"""
    s = min(w, h); X = [spread(v) << 1 for v in range(s)]; Y = [spread(v) for v in range(s)]; out = [None] * (w * h)
    for y in range(h):
        for x in range(w):
            out[(x // s + y // s) * s * s + X[x % s] + Y[y % s]] = (x, y)
    return out


ORDER = {}


def order(psm, w, h):
    """picks a texture's indices out of its data, in the PowerVR's order"""
    if (psm, w, h) not in ORDER:
        bw = max(2, (w + 63) // 64); bw += bw & 1; wu = w // 2; T = twiddled(w, h)
        if psm == 0: P = [y * w + x for x, y in T]
        elif psm == 0x13:
            back = {at32(x, y, bw >> 1): y * wu + x for y in range(h // 2) for x in range(wu)}
            P = [back[a >> 2] * 4 + (a & 3) for a in (at8(x, y, bw) for x, y in T)]
        else:
            back = {at16(x, y, bw >> 1): y * wu + x for y in range(h // 2) for x in range(wu)}
            P = [back[a >> 2] * 4 + (a & 3) for a in (at4(x, y, bw) for x, y in T)]
        ORDER[psm, w, h] = itemgetter(*P)
    return ORDER[psm, w, h]


LOW, HIGH = bytes(b & 15 for b in range(256)), bytes(b >> 4 for b in range(256))


def texel(c, fmt, edge):
    r, g, b, a = c
    if fmt == 1: return (r >> 3) << 11 | (g >> 2) << 5 | b >> 3
    if fmt == 0: return (0x8000 if a >= edge else 0) | (r >> 3) << 10 | (g >> 3) << 5 | b >> 3
    return (a >> 4) << 12 | (r >> 4) << 8 | (g >> 4) << 4 | b >> 4


class Block:
    def __init__(self, d):
        self.d = d; self.n, self.nt, self.a, self.b = struct.unpack_from('<4I', d)
        self.regs = [[struct.unpack_from('<2I', d, 16 + 72 * i + 8 * k) for k in range(8)] for i in range(self.n)]
        self.heads = []
        for o in struct.unpack_from('<%dI' % self.nt, d, 16 + 72 * self.n):
            if o >= self.a or o < 72 * self.n: break
            self.heads.append(struct.unpack_from('<14I', d, 16 + o))
        self.pix = {}

    def size(self, t):
        h = self.heads[t]; return 1 << (h[11] >> 24), 1 << (h[12] & 255)

    def pixels(self, t):
        """(palette of RGBA 0-255, the indices in the PowerVR's order)"""
        if t not in self.pix:
            h = self.heads[t]; w, hh = self.size(t); psm = h[11] >> 16 & 255; o = 16 + h[0]; n = w * hh; d = self.d
            if psm == 0:
                q = order(0, w, hh)(struct.unpack_from('<%dI' % n, d, o)); seen = sorted(set(q)); at = {c: i for i, c in enumerate(seen)}
                pal = [(c & 255, c >> 8 & 255, c >> 16 & 255, c >> 24) for c in seen]; idx = [at[c] for c in q]
            else:
                raw = d[o:o + (n if psm == 0x13 else n // 2)]; p = list(struct.iter_unpack('<4B', d[16 + h[1]:16 + h[1] + 1024]))
                if psm == 0x13: pal = [p[i & 0xe7 | (i & 8) << 1 | (i & 16) >> 1] for i in range(256)]
                else:
                    pal = p[:8] + p[16:24]; two = bytearray(n); two[0::2] = raw.translate(LOW); two[1::2] = raw.translate(HIGH); raw = two
                idx = bytes(order(psm, w, hh)(raw))
            self.pix[t] = [(r, g, b, min(255, 2 * a)) for r, g, b, a in pal], idx
        return self.pix[t]

    def alphas(self, t):
        """[(alpha, how many texels)]"""
        pal, idx = self.pixels(t)
        if isinstance(idx, bytes): n = Counter(idx); return [(pal[i][3], n[i]) for i in sorted(n) if i < len(pal)]
        n = {}
        for i in idx: n[pal[i][3]] = n.get(pal[i][3], 0) + 1
        return list(n.items())

    def coded(self, t, fmt, edge=128):
        pal, idx = self.pixels(t); c = [texel(p, fmt, edge) for p in pal]
        if not isinstance(idx, bytes): return struct.pack('<%dH' % len(idx), *[c[i] for i in idx])
        c += [0] * (256 - len(c)); out = bytearray(2 * len(idx)); out[0::2] = idx.translate(bytes(v & 255 for v in c)); out[1::2] = idx.translate(bytes(v >> 8 for v in c))
        return bytes(out)

    # ---- what a register draws
    def nodes(self, r):
        """[(node, flags, matrix or None, groups of table 2, whether the node has a matrix of its own)]"""
        d = self.d; R = self.regs[r]; out = []; seen = set()
        def walk(k, up):
            while 0 <= k < R[0][0] and k not in seen:
                seen.add(k); x = struct.unpack_from('<I4f9i', d, 16 + R[0][1] + 56 * k); M = up
                if 0 <= x[7] < R[6][0]:
                    M = struct.unpack_from('<16f', d, 16 + R[6][1] + 64 * x[7]); M = M if up is None else times(M, up)
                g = []
                if 0 <= x[10] < R[1][0]:
                    a, b, p, q = struct.unpack_from('<4i', d, 16 + R[1][1] + 16 * x[10])
                    g = [i for n, f in ((a, p), (b, q)) if n > 0 and f >= 0 for i in range(f, f + n) if i < R[2][0]]
                out.append((k, x[0], M, g, x[7] >= 0))
                if x[8] >= 0: walk(x[8], M)
                k = x[9]
        walk(0, None); return out

    def group(self, r, i):
        """(entry of table 4, rows of table 3) of a group"""
        k, _, n, p = struct.unpack_from('<4i', self.d, 16 + self.regs[r][2][1] + 16 * i); return k, range(p, p + n)

    def look(self, r, k):
        """material (16 floats, 1 = the colour as it is; None without one), texture or -1, GS state or None"""
        d = self.d; R = self.regs[r]
        if not 0 <= k < R[4][0]: return None, -1, None
        m, _, _, t, s = struct.unpack_from('<5i', d, 16 + R[4][1] + 36 * k)
        mat = [v / 128 for v in struct.unpack_from('<16f', d, 16 + R[5][1] + 64 * m)] if 0 <= m < R[5][0] else None
        st = None
        if 0 <= s < R[7][0]:
            tag, alpha, test, clamp = struct.unpack_from('<Q8xQ8x' if False else '<4Q', d, 16 + R[7][1] + 48 * s)
            st = dict(abe=tag >> 47 & 0x40, add=(alpha & 255) == 0x48, alpha=alpha & 255, ate=test & 1, atst=test >> 1 & 7, aref=test >> 4 & 255)
        return mat, t if 0 <= t < len(self.heads) else -1, st

    def strips(self, r, row, frame=0):
        """the strips of a row: dicts P [(x, y, z, whether its triangle shows)], N, T (u, v), C"""
        e = struct.unpack_from('<6I', self.d, 16 + self.regs[r][3][1] + 24 * row); return unpacked(self.d, 16 + (e[2 + frame] or e[2]), 16 + self.a)


def times(M, W):
    return tuple(math.fsum(M[4 * i + k] * W[4 * k + j] for k in range(4)) for i in range(4) for j in range(4))


SIZE = {0: 4, 1: 2, 2: 1}
FORM = {(0x68, 0): '<%df', (0x6c, 0): '<%df', (1, 0): '<%dh', (1, 1): '<%dH', (2, 0): '<%db', (2, 1): '<%dB', (0, 0): '<%di', (0, 1): '<%di'}


def unpacked(d, q, end):
    out = []; row = [0] * 4; mode = 0; s = None
    while q < end:
        tag = struct.unpack_from('<I', d, q)[0]; x = q + 8; q += 16 + (tag & 0xffff) * 16
        while x < q:
            v = struct.unpack_from('<I', d, x)[0]; c = v >> 24 & 0x7f; n = (v >> 16 & 255) or 256; x += 4
            if c >= 0x60:
                k = c & 0x6f; vn = (c >> 2 & 3) + 1; vl = c & 3; usn = v >> 14 & 1; m = n * vn; size = (m * SIZE.get(vl, 0) + 3) & ~3
                if vl == 3: x += (2 * n + 3) & ~3; continue
                a = struct.unpack_from((FORM.get((k, 0)) or FORM[0, 0]) % m if vl == 0 else FORM[vl, usn] % m, d, x); x += size
                L = [a[i:i + vn] for i in range(0, m, vn)]
                if mode and (vl or k not in (0x68, 0x6c)):
                    M = []
                    for p in L:
                        p = tuple(p[i] + row[i] for i in range(vn))
                        if mode == 2: row[:vn] = p
                        M.append(p)
                    L = M
                if k == 0x6c: s = {}; out.append(s); continue
                if s is None: s = {}; out.append(s)
                s.setdefault('seq', []).append((k, L))          # (as they come: the weights of the people's skin look like other things)
                if k in s and k != 0x68 and 0x68 in s and len(s[k]) + len(L) <= len(s[0x68]): s[k] = s[k] + L
                elif k not in s:
                    s[k] = L
                    if k == 0x68: s['hid'] = [w >> 1 & 1 for w in struct.unpack_from('<%dI' % m, d, x - size)[1::3]]
            elif c == 5: mode = v & 3
            elif c == 0x20: x += 4
            elif c == 0x30: row = list(struct.unpack_from('<4i', d, x)); x += 16
            elif c == 0x31: x += 16
            elif c == 0x4a: x += 8 * n
            elif c in (0x50, 0x51): x += 16 * ((v & 0xffff) or 65536)
        if tag >> 28 & 7 in (6, 7): break
    return [s for s in out if 0x68 in s]


# ---- the engine's file
def moved(M, p):
    return tuple(p[0] * M[j] + p[1] * M[4 + j] + p[2] * M[8 + j] + M[12 + j] for j in range(3))


def turned(M, n):
    """a normal through the node's matrix, its length kept (inverse transposed: some nodes are scaled)"""
    a, b, c = M[0:3], M[4:7], M[8:11]; x = lambda p, q: (p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0])
    C = x(b, c), x(c, a), x(a, b); s = -1 if math.fsum(p * q for p, q in zip(a, C[0])) < 0 else 1
    v = [s * math.fsum(n[i] * C[i][j] for i in range(3)) for j in range(3)]; l0 = math.sqrt(math.fsum(i * i for i in n)); l = math.sqrt(math.fsum(i * i for i in v))
    return tuple(i * l0 / l for i in v) if l > 1e-12 else tuple(n)


def r9(v):
    return int(math.floor(v + 0.5))


class Model:
    """gathers strips; out() gives the engine's file ('ORD7'). A strip's colour: what the disc has, or its normal
    (0x80 + 127 n a byte) for the engine to light; its material goes in the strip's node field, the materials in the
    route's place: 12 floats (diffuse, ambient, emission, alpha, whether to light it, 0)"""
    def __init__(self):
        self.tex = []; self.key = {}; self.strip = []; self.mats = []; self.matkey = {}

    def texture(self, b, t, li, st):
        """the texture as that list needs it"""
        edge = min(255, 2 * st['aref']) if li == 1 else 128; add = bool(st and st['add'] and li == 2); k = id(b), t, li, add, edge
        if k not in self.key:
            al = b.alphas(t); n = sum(c for _, c in al); w, h = b.size(t)
            fmt = 1 if li == 0 else 0 if li == 1 else 1 if all(a >= 240 for a, _ in al) else 0 if sum(c for a, c in al if a < 16 or a >= 240) > 0.97 * n else 2
            d = b.coded(t, fmt, edge); self.key[k] = len(self.tex); self.tex.append([w, h, fmt | 0x800 | (0x400 if add else 0), li, d + bytes(-len(d) % 32)])
        return self.key[k]

    def material(self, mat, lit):
        q = tuple(mat[0:3] + mat[4:7] + mat[12:15] + [mat[3]] if mat else (1,) * 6 + (0,) * 3 + (1,)) + (float(lit), 0.0)
        if q not in self.matkey: self.matkey[q] = len(self.mats); self.mats.append(q)
        return self.matkey[q]

    def add(self, b, r, tag=0, hole={}, place=None, only=None, frame=0):
        """a register; tag: goes in the strips' node field, over the material; hole: {texture: number}, the ones the
        engine puts (they stay as the texture -2 - number until out); place: a matrix for all of it"""
        for k, fl, M, groups, own in b.nodes(r):
            if only is not None and k not in only: continue
            if place is not None: M = place if M is None else times(M, place)
            for g in groups:
                e, rows = b.group(r, g); mat, t, st = b.look(r, e)
                for row in rows:
                    for s in b.strips(r, row, frame): self.put(b, s, M, mat, t, st, tag, hole)

    def put(self, b, s, M, mat, t, st, tag, hole):
        P = s[0x68]; n = len(P); hid = s['hid']
        if n < 3 or not all(math.isfinite(c) for p in P for c in p): return
        uv = next((s[k] for k in (0x6d, 0x65, 0x64) if k in s and len(s[k]) == n), None); N = s.get(0x69); C = s.get(0x6e)
        if N is not None and len(N) != n: N = None
        if C is not None and len(C) != n: C = None
        li = 0
        if t in hole: li = 1
        elif st and t >= 0:
            if st['abe']: li = 2
            elif st['ate'] and st['atst'] in (5, 6) and any(a < min(255, 2 * st['aref']) for a, _ in b.alphas(t)): li = 1
        elif t < 0:
            if mat is None: return
            li = 2 if st and st['abe'] and mat[3] < 127 / 128 else 0
        if M is not None:
            P = [moved(M, p) for p in P]
            if N is not None: N = [turned(M, q) for q in N]
        T = -2 - hole[t] if t in hole else self.texture(b, t, li, st) if t >= 0 else -1
        lit = C is None; m = self.material(mat, lit); col = []
        if C is not None:
            em = [255 * v for v in mat[12:15]] if mat and t >= 0 else (0, 0, 0)
            for c in C:
                q = [min(255, max(0, int(2 * c[i] + em[i]))) for i in range(3)]; col.append((min(255, 2 * c[3]) if li == 2 else 255) << 24 | q[0] << 16 | q[1] << 8 | q[2])
        else:
            for q in N or [(0, 0, 0)] * n: q = [0x80 + r9(v * 127 / 32768) for v in q]; col.append(0xff000000 | q[0] << 16 | q[1] << 8 | q[2])
        V = [struct.pack('<5fI', *P[i], *((uv[i][0] / 4096, uv[i][1] / 4096) if uv else (0, 0)), col[i]) for i in range(n)]
        i = 2
        while i < n:                                # (a corner that closes no triangle splits the strip)
            if hid[i]: i += 1; continue
            a = i - 2
            while i < n and not hid[i]: i += 1
            self.strip.append([li, T, P[a:i], V[a:i], m | tag << 16])

    def out(self, holes=0):
        """holes: how many textures the engine puts: 8x8 with no data, the first ones of the file"""
        T = [[8, 8, 1 << 31 | i, 1, b''] for i in range(holes)] + self.tex; S = []
        for li, t, P, V, m in self.strip: S.append((li, -2 - t if t <= -2 else t + holes if t >= 0 else -1, P, V, m))
        S.sort(key=lambda s: s[:2]); first = [sum(s[0] < l for s in S) for l in range(5)]; nv = sum(len(s[3]) for s in S); body = []; at = 0
        h = b'ORD7' + struct.pack('<13I', len(S), nv, len(self.mats), 12, len(T), *first, 0, 0, 0); blob = b''
        for w, hh, f, li, d in T: h += struct.pack('<6I', w, hh, f, li, len(blob), len(d)); blob += d
        for li, t, P, V, m in S:
            c = [math.fsum(p[i] for p in P) / len(P) for i in range(3)]; r = math.sqrt(max(math.fsum((p[i] - c[i]) ** 2 for i in range(3)) for p in P))
            h += struct.pack('<4f2I2i', *c, r, at, len(V), t, m); at += len(V); body.append(b''.join(V))
        h += b''.join(body) + b''.join(struct.pack('<12f', *m) for m in self.mats)
        return h + bytes(-len(h) % 32) + blob
