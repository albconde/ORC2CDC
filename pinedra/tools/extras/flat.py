"""The 2D animations of the PS2 disc (SPRANI.PS2, SPRITE.PS2) in the engine's format, with Python's standard library alone.

An animation: u32 its size, then (offsets from there) a list of scenes that ends in 0; a scene: how many components, where;
a component, 0x24 bytes: +8 frames, +0x1c how many layers, +0x20 where; a layer, 0x4c bytes: +8 its pictures or another
component (+0x48 bit 0 tells), +0xc the layer it follows, +0x30 six curves; pictures, 20 bytes: size, rate, how many,
where: 20 bytes each, a texture and its corner and opposite corner."""
import bisect, math, struct
from operator import itemgetter
import pmt


def unpacked(src, n):
    """0x165788: bytes as they are, or copies of the last 4 KB, or one byte many times"""
    out = bytearray(); i = 0; left = 0; f = 0
    while len(out) < n and i < len(src):
        if not left: f = src[i]; i += 1; left = 8
        left -= 1; f <<= 1
        if not f & 256: out.append(src[i]); i += 1; continue
        a, b = src[i], src[i + 1]; i += 2; back = a << 4 | b >> 4
        if back:
            for _ in range((b & 15) + 3): out.append(out[-back])
        else: out += bytes([src[i + 1]]) * ((b << 8 | src[i]) + 16); i += 2
    return bytes(out)


LINES = {}


class Sheet(pmt.Block):
    """the textures of a bank"""
    def __init__(self, d):
        H = d[4:]; at, n = struct.unpack_from('<2I', H, 4); self.heads = []; self.pix = {}; self.lin = {}; self.al = {}; body = [bytes(16)]; to = 0
        for k in range(n):
            h = list(struct.unpack_from('<14I', H, at + struct.unpack_from('<I', H, at + 4 * k)[0])); psm = h[11] >> 16 & 255
            size = (1 << (h[11] >> 24)) * (1 << (h[12] & 255)) * {0: 32, 0x13: 8, 0x14: 4}[psm] // 8; raw = H[at + h[0]:]
            raw = unpacked(raw, h[3] * 16) if h[11] & 0x8000 else raw[:h[3] * 16]; raw = raw[:size] + bytes(size - len(raw)); pal = H[at + h[1]:at + h[1] + 1024]
            h[0] = to; h[1] = to + size; body += [raw, pal + bytes(1024 - len(pal))]; to += size + 1024; self.heads.append(tuple(h))
        self.d = b''.join(body)

    def alphas(self, t):
        if t not in self.al: self.al[t] = super().alphas(t)
        return self.al[t]

    def flat(self, t):
        """(palette, the indices line by line)"""
        if t not in self.lin:
            pal, idx = self.pixels(t); w, h = self.size(t)
            if (w, h) not in LINES:
                T = pmt.twiddled(w, h); at = [0] * (w * h)
                for i, (x, y) in enumerate(T): at[y * w + x] = i
                LINES[w, h] = itemgetter(*at)
            self.lin[t] = pal, bytes(LINES[w, h](idx)) if isinstance(idx, bytes) else LINES[w, h](idx)
        return self.lin[t]

    def tile(self, t, fmt, x0, y0, tw, th):
        """a piece of a texture, as the PowerVR wants it"""
        pal, idx = self.flat(t); w, h = self.size(t); c = [pmt.texel(p, fmt, 128) for p in pal] + [0] * (256 - len(pal)); out = bytearray()
        for y in range(y0, y0 + th):
            y = min(max(y, 0), h - 1); row = idx[y * w + max(x0, 0):y * w + min(x0 + tw, w)]; out += row[:1] * max(0, -x0) + row + row[-1:] * (x0 + tw - w)
        q = bytes(pmt.order(0, tw, th)(out)); o = bytearray(2 * len(q)); o[0::2] = q.translate(bytes(v & 255 for v in c)); o[1::2] = q.translate(bytes(v >> 8 for v in c))
        return bytes(o)


    def add(self, w, h, pal, rows, t=None):
        """a texture of our own (its indices line by line), or in place of the t-th"""
        k = len(self.heads) if t is None else t; e = [0] * 14; e[11] = w.bit_length() - 1 << 24; e[12] = h.bit_length() - 1; self.heads[k:k + 1] = [tuple(e)]
        self.lin.pop(k, None); self.al.pop(k, None); idx = pmt.order(0, w, h)(rows); self.pix[k] = pal, bytes(idx) if isinstance(rows, (bytes, bytearray)) else idx
        return k


def frames(d, k, pieces, w, h, y=0, corner=False):
    """the animation with its scene k made anew: a picture of w x h in the middle of the screen, or from its corner; a texture for each
    frame, or a place in one"""
    a = bytearray(d); a += bytes(-(len(a) - 4) % 4); at = len(a) - 4; n = len(pieces)
    a += struct.pack('<2I', 1, at + 8) + struct.pack('<2H2f6I', 640, 480, 0, n, 0, 0, 0, 0, 1, at + 44)                 # the scene and its component
    a += struct.pack('<4h2I2f2f2f2f6I4B', 0, n, 0, 4096, at + 120, 0, 0 if corner else w / 2, 0, 0 if corner else 320, y, 100, 100, 0, 100, 0, 0, 0, 0, 0, 0, 3, 0, 0, 0)       # its layer
    a += struct.pack('<5I', w, h, 1, n, at + 140) + b''.join(struct.pack('<I4f', t, l, o, l + w, o + h) for t, l, o in ((p, 0, 0) if isinstance(p, int) else p for p in pieces)); struct.pack_into('<I', a, 4 + 4 * k, at)
    return bytes(a)


def scenes(d, want):
    """(the animation with those scenes alone, {scene: [the places of its pictures]})"""
    a = d[4:]; u = lambda o: struct.unpack_from('<I', a, o)[0]; runs = {}; links = set(); pics = {}; used = None
    first = []
    while u(4 * len(first)): first.append(u(4 * len(first)))
    def run(o, n):
        new = runs.get(o, -1) < n; runs[o] = max(n, runs.get(o, 0)); return new
    def layers(o, n):
        run(o, 0x4c * n)
        for L in range(o, o + 0x4c * n, 0x4c):
            p = u(L + 8)
            if p:
                links.add(L + 8)
                if a[L + 0x48] & 1:
                    if a[L + 0x48] & 8: raise ValueError('a mask')
                    m = u(p + 12); run(p, 20); links.add(p + 16); run(u(p + 16), 20 * m); used.update(range(u(p + 16), u(p + 16) + 20 * m, 20))
                else: component(p)
            if u(L + 12): links.add(L + 12); run(u(L + 12), 0x4c)
            for c in range(L + 0x30, L + 0x48, 4):
                if u(c): links.add(c); run(u(c), 6 + 8 * struct.unpack_from('<h', a, u(c))[0])
    def component(p):
        run(p, 0x24)
        if u(p + 0x20): links.add(p + 0x20); layers(u(p + 0x20), u(p + 0x1c))
    for k in want:
        used = pics[k] = set(); n, p = u(first[k]), u(first[k] + 4); run(first[k], 8); links.add(first[k] + 4); run(p, 0x24 * n)
        component(p + 0x24 * (n - 1))
    parts = []
    for o in sorted(runs):
        if parts and o <= parts[-1][1]: parts[-1][1] = max(parts[-1][1], o + runs[o])
        else: parts.append([o, o + runs[o]])
    empty = 4 * len(first) + 4; out = bytearray(empty + 8 + 0x24); struct.pack_into('<2I', out, empty, 1, empty + 8); new = []
    for o, e in parts: out += bytes(-len(out) % 4); new.append(len(out)); out += a[o:e]
    def moved(o): i = bisect.bisect_right(parts, [o, 1 << 32]) - 1; return new[i] + o - parts[i][0]
    for o in links: struct.pack_into('<I', out, moved(o), moved(u(o)))
    for k in range(len(first)): struct.pack_into('<I', out, 4 * k, moved(first[k]) if k in pics else empty)
    return out, {k: sorted(moved(o) for o in v) for k, v in pics.items()}


def lengths(n):
    """a side of n texels in powers of two that carry a texel more at each end: [useful texels]"""
    best = {0: (0, ())}
    def cost(n):
        if n not in best:
            q = [(p + 6 + cost(max(0, n - p + 2))[0], (min(n, p - 2),) + cost(max(0, n - p + 2))[1]) for p in (8, 16, 32, 64, 128, 256)]; best[n] = min(q)
        return best[n]
    return cost(n)[1]


def bank(number, ani, xst, want):
    """a file for comun/sprani.c: those scenes of a bank with their textures. A big texture goes in tiles, only where its
    pictures are; 'MAS1' then says which sprites go on in the next one"""
    a, pics = scenes(ani, want); S = xst if isinstance(xst, Sheet) else Sheet(xst); tex = []; key = {}; sprites = []; first = {}; lists = {}
    def texture(t, box=None):
        if (t, box) not in key:
            al = S.alphas(t); n = sum(c for _, c in al); fmt = 1 if all(x >= 240 for x, _ in al) else 0 if sum(c for x, c in al if x < 16 or x >= 240) > .97 * n else 2
            if box is None: size, d = S.size(t), S.coded(t, fmt)
            else: size = box[2:]; d = S.tile(t, fmt, *box)
            key[t, box] = len(tex); tex.append((size, fmt, d))
        return key[t, box]
    for k, places in pics.items():
        L = lists[k] = set()
        for o in places:
            t, l, top, r, b = struct.unpack_from('<I4f', a, o)
            if t == 0xffffffff: continue
            t &= 0xffff; q = t, l, top, r, b
            if q not in first:
                first[q] = len(sprites); w, h = S.size(t)
                if w * h <= 32768: sprites.append((texture(t), l / w, top / h, r / w, b / h, 0, 0, 1, 1, 0))
                else:
                    y = 0; W, H = lengths(math.ceil(r - l)), lengths(math.ceil(b - top))
                    for v in H:
                        x = 0
                        for u in W:
                            tw, th = (next(p for p in (8, 16, 32, 64, 128, 256) if p >= c + 2) for c in (u, v)); x0, y0 = math.floor(l + x) - 1, math.floor(top + y) - 1
                            x1, y1 = min(r - l, x + u), min(b - top, y + v)
                            sprites.append((texture(t, (x0, y0, tw, th)), (l + x - x0) / tw, (top + y - y0) / th, (l + x1 - x0) / tw, (top + y1 - y0) / th, x / (r - l), y / (b - top), x1 / (r - l), y1 / (b - top), 1)); x += u
                        y += v
                    sprites[-1] = sprites[-1][:9] + (0,)
            i = first[q]; struct.pack_into('<I', a, o, i)
            while True:
                L.add(sprites[i][0])
                if not sprites[i][9]: break
                i += 1
    T = b''; blob = b''; at = 0; bodies = []
    for (w, h), fmt, d in tex: T += struct.pack('<4H2I', w, h, fmt, 2, at, len(d)); d += bytes(-len(d) % 32); bodies.append(d); at += len(d)
    P = b''.join(struct.pack('<4H4f', s[0], 0, 0, 0, *s[1:5]) for s in sprites); frac = b''.join(struct.pack('<4f', *s[5:9]) for s in sprites); more = b'MAS1' + bytes(s[9] for s in sprites)
    n = next(i for i in range(len(a) // 4) if not struct.unpack_from('<I', a, 4 * i)[0]); a += bytes(-len(a) % 4); at = 48 + len(a); tab = b''; ls = b''
    for k in range(n): l = sorted(lists.get(k, ())); tab += struct.pack('<2I', at + len(frac) + 8 * n + len(ls), len(l)); ls += struct.pack('<%dH' % len(l), *l)
    ls += bytes(-len(ls) % 4); end = at + len(frac) + len(tab) + len(ls); more += bytes(-len(more) % 4)
    B = b'SPR1' + struct.pack('<11I', number, n, len(sprites), 48, len(a), at, at + len(frac), end, 0, end, len(more)) + a + frac + tab + ls + more
    o = 48 + len(T), 48 + len(T) + len(P); h = b'HUD1' + struct.pack('<11I', len(tex), len(sprites), 0, 0, 0, 48, o[0], o[1], o[1], o[1], o[1]); head = len(h) + len(T) + len(P) + 16 + len(B); head += -head % 32
    T = b''.join(struct.pack('<4H2I', *x[:4], x[4] + head, x[5]) for x in struct.iter_unpack('<4H2I', T)); out = h + T + P + b'\xff' * 16 + B
    return out + bytes(head - len(out)) + b''.join(bodies), [t[0] for t in tex]


if __name__ == '__main__':
    import re, sys, zlib
    from ps2_extras import Extras, name_hash
    X = Extras('../ps2/OutRun 2006 - Coast 2 Coast.iso'); names = [m.decode() for m in re.findall(rb'\\SPRANI\\(ani_[A-Za-z0-9_]+)\.sz', X.elf)]
    for number, want in ((0x2b, range(0x17, 0x1e)), (0x2c, [0x66, *range(0x89, 0x90)]), (0x3e, range(7)), (0x3f, range(7)), (0x40, range(7)), (0x41, range(7))):
        nm = names[number - 0x20]; A = X.D.entry('SPRANI.PS2', name_hash('\\' + nm + '.sz')); sx = '\\spr_' + nm[4:]; T = None
        for s in ('_Sxst', '_sxst', '_Exst', '_exst', '_xst'):
            T = X.D.entry('SPRITE.PS2', name_hash(sx + s + '.sz'))
            if T: break
        print(hex(number), nm, A and len(A), s, T and len(T), end=' ')
        try: d, sz = bank(number, A, T, want); print('->', len(d), 'textures', sz)
        except Exception as e: print('no:', repr(e))
