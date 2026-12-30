"""The 15 tuned cars of the PS2 disc ("_t", models 15 to 29) as the engine's COCHEnn.DAT, with Python's standard library alone.

A car: 0x128 bytes of the table at LAYOUT (its pieces and where they go), a list of paints and a block of CARS.PS2. The race's
light one takes from the disc the vertices that TUNED.DAT lists; that file has numbers of vertices, nothing of the disc's."""
import heapq, math, struct, zlib
from collections import Counter
from itertools import compress
from operator import mul, not_
import pmt
from pmt import times

LAYOUT, PAINTS, MODELS = 0x3d4ba0, 0x35ad48, 0x35ae08
CARDS = (7, 14, 2, 9, 8, 12, 5, 0, 10, 6, 11, 3, 13, 1, 4)       # the car menu's order
NONE = 0xffffffff
BODY, STEER, WING, LAMPS, CALIPER, HUB, SHADOW, INSIDE = 0, 1, 2, 3, 4, 8, 12, 13    # pieces that move apart (4 wheels each)
TAIL, NIGHT, BRAKE, FRONT, DISC, HOT, CABIN = 1, 2, 3, 4, 5, 6, 7    # groups that the engine turns on and off
PAINT, SHINE, ADDED = 1, 2, 3                                    # what the engine does with a strip: its paint, its reflection
SUN = tuple(v / math.sqrt(.98) for v in (.3, .8, .5))
BEHIND = 0x20000                                                 # (nothing of it shows from behind the car)


def shift(v): return (1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, v[0], v[1], v[2], 1)
def turn_x(a): c, s = math.cos(a), math.sin(a); return 1, 0, 0, 0, 0, c, s, 0, 0, -s, c, 0, 0, 0, 0, 1
def turn_z(a): c, s = math.cos(a), math.sin(a); return c, s, 0, 0, -s, c, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1
def lit(n): return .7 + .3 * min(1, abs(n[0] * SUN[0] + n[1] * SUN[1] + n[2] * SUN[2]))
def argb(rgb, a=255, k=1): return int(a) << 24 | int(min(255, max(0, rgb[0] * k))) << 16 | int(min(255, max(0, rgb[1] * k))) << 8 | int(min(255, max(0, rgb[2] * k)))


class Car:
    def __init__(self, X, m):
        self.X, self.m, self.at = X, m, LAYOUT + 0x128 * m; self.tex = []; self.key = {}; self.verts = []; self.runs = []; self.own = X.u(self.at) >> 16
        self.paints = self.colours(); slot = {k: i for i, (k, _) in enumerate(self.paints)}
        for key, M, group, piece in self.pieces(): self.piece(key, M, group, piece, slot)

    def f(self, o, n=3): return struct.unpack_from('<%df' % n, self.X.elf, self.at + o - 0x100000 + 0x80)

    def pieces(self):
        """0x18a138: [(resource << 16 | register, where it is at rest, group, piece)]"""
        u = lambda o: self.X.u(self.at + o); f = lambda o: self.f(o, 1)[0]; out = []
        def put(key, M=None, group=0, piece=BODY):
            if key != NONE: out.append((key, M, group, piece))
        for o in 0x28, 0x38: put(u(o), shift(self.f(o + 4)))
        put(u(0x14)); put(u(0)); put(u(0x48), times(turn_x(f(0x58)), shift(self.f(0x4c))), 0, STEER)
        put(u(0x18), shift(self.f(0x1c)), 0, WING if self.m == 5 else BODY); put(u(0x64), shift(self.f(0x68)), 0, LAMPS); put(u(0xc), shift((0, .05, 0)), 0, SHADOW)
        put(u(0x60), None, FRONT); put(u(0x7c), None, TAIL); put(u(0x80), None, NIGHT); put(u(0x84), None, BRAKE)
        for k in range(4):
            w = 0x88 + 0x20 * k; M = times(turn_z(f(w + 0x1c)), shift(self.f(w + 0x10)))
            put(u(w + 4), M, 0, CALIPER + k); put(u(w), M, 0, HUB + k)
            if u(w + 8) != NONE: put(u(w + 8), M, DISC, HUB + k); put(u(w + 12), M, HOT, HUB + k)
        put(u(4), None, CABIN, INSIDE); return out

    def colours(self):
        """[(the texture that stands for a paint, its eight colours)]"""
        p = self.X.u(PAINTS + 4 * self.m); out = []
        while self.X.u(p):
            e = self.X.u(self.X.u(p), 9); cols = []
            for t in e[1:]:
                pal, idx = self.X.block(t >> 16).pixels(t & 0xffff); n = len(idx); c = [sum(pal[i][k] for i in idx) / n for k in range(3)]; cols.append(0xff000000 | round(c[0]) << 16 | round(c[1]) << 8 | round(c[2]))
            out.append((e[0], cols)); p += 4
        return out

    def texture(self, b, t, how=None):
        """how: None as it is; for the reflection's round picture: 'full' and 'add' without its alpha, 'mix' with it"""
        k = id(b), t, 'full' if how == 'add' else how; two = how in ('add', 'mix')
        if (k, two) not in self.key:
            al = b.alphas(t); n = sum(c for _, c in al); w, h = b.size(t); lo, hi = min(a for a, _ in al), max(a for a, _ in al)
            if how in ('full', 'add') or lo >= 240 or hi - lo < 64: fmt, li = 1, 0
            elif sum(c for a, c in al if a < 16 or a >= 240) > .97 * n: fmt, li = 0, 1
            else: fmt, li = 2, 2
            pal, idx = spread(b, t) if how in ('full', 'add') else b.pixels(t); d, more = packed(pal, idx, w, h, fmt)
            self.key[k, two] = len(self.tex), 2 if two else li; self.tex.append([w, h, fmt | more, 2 if two else li, d + bytes(-len(d) % 32)])
        return self.key[k, two]

    def piece(self, key, M, group, piece, slot):
        b = self.X.block(key >> 16); r = key & 0xffff; R = b.regs[r]
        for _, _, _, groups, _ in b.nodes(r):
            for g in groups:
                e, rows = b.group(r, g); mat, t1, _ = b.look(r, e); t2 = struct.unpack_from('<i', b.d, 16 + R[4][1] + 36 * e + 20)[0] if 0 <= e < R[4][0] else -1
                if mat is None: mat = [1.0] * 16
                dif, esp, emi = ([256 * v for v in q] for q in (mat[0:4], mat[8:11], mat[12:15])); alpha = int(min(255, dif[3]))
                sl = slot.get(self.own << 16 | t1, -1) if t1 >= 0 and key >> 16 == self.own else -1
                for row in rows:
                    flags = struct.unpack_from('<I', b.d, 16 + R[3][1] + 24 * row)[0]
                    for s in b.strips(r, row): self.strip(b, s, M, group, piece, sl, t1, t2 if t2 < len(b.heads) else -1, flags, dif, esp, emi, alpha)

    def strip(self, b, s, M, group, piece, sl, t1, t2, flags, dif, esp, emi, alpha):
        P = s[0x68]; n = len(P); hid = s['hid']
        if n < 3 or not all(math.isfinite(c) for p in P for c in p): return
        uv = next((s[k] for k in (0x6d, 0x65, 0x64) if k in s and len(s[k]) == n), None); N = s.get(0x69)
        N = [tuple(v / 32768 for v in q) for q in N] if N is not None and len(N) == n else [(0, 0, 0)] * n; W = N
        if M is not None: W = [tuple(q[0] * M[j] + q[1] * M[4 + j] + q[2] * M[8 + j] for j in range(3)) for q in N]
        if M is not None and piece == BODY: P = [pmt.moved(M, p) for p in P]; N = W
        what = None
        if sl >= 0 and t2 >= 0 and t2 != t1: (tex, _), li = self.texture(b, t2, 'full'), 0; col = [argb(esp)] * n; what = SHINE, sl, 0
        elif sl >= 0: p = self.paints[sl][1][0]; p = [(p >> 16 & 255) * dif[0] / 255, (p >> 8 & 255) * dif[1] / 255, (p & 255) * dif[2] / 255]; tex, li = -1, 0; col = [argb(p, 255, lit(q)) for q in W]; what = PAINT, sl, 0
        elif t1 >= 0 and uv is None:
            add = flags & 0x800 and alpha >= 250; mix = alpha < 250; tex, _ = self.texture(b, t1, 'add' if add else 'mix' if mix else 'full'); li = 2 if add or mix else 0
            col = [argb(esp, alpha if mix else 255)] * n; what = ADDED if add else SHINE, -1, argb(dif)
        elif t1 < 0: tex, li = -1, 0 if alpha >= 250 else 2; col = [argb([dif[k] * lit(q) + emi[k] for k in range(3)], alpha) for q in W]
        else: tex, li = self.texture(b, t1); col = [argb((255, 255, 255), 255, lit(q)) for q in N]
        i = 2; look = li, tex, group, piece, what
        while i < n:                                             # (a corner that closes no triangle splits the strip)
            if hid[i]: i += 1; continue
            a = i - 2
            while i < n and not hid[i]: i += 1
            self.runs.append((look, len(self.verts), i - a, 0))
            for j in range(a, i): self.verts.append((*P[j], *((uv[j][0] / 4096, uv[j][1] / 4096) if uv else (0, 0)), col[j], N[j]))

    # ---- the file
    def out(self, runs=None, slices=None):
        """runs: [(look, its vertices' numbers, whether it is only seen from the front)]; None: all of the car"""
        T = [(k, list(range(at, at + n)), f) for k, at, n, f in self.runs] if runs is None else runs; V = self.verts
        used = sorted({k[1] for k, _, _ in T if k[1] >= 0}); to = {t: i for i, t in enumerate(used)}; to[-1] = -1; S = sorted(T, key=lambda r: (r[0][0], to[r[0][1]], r[2])); tex = [list(self.tex[t]) for t in used]
        for t in {k[1] for k, _, _ in T if k[3] == SHADOW} - {k[1] for k, _, _ in T if k[3] != SHADOW} - {-1}: tex[to[t]][2] |= self.clamp()
        first = [sum(r[0][0] < l for r in S) for l in range(5)]; h = b''; blob = b''; mesh = []; body = []; at = 0; rec = []; word = []; grp = []; same = {}
        for w, hh, f, li, d in tex:
            if d not in same: same[d] = len(blob); blob += d
            h += struct.pack('<6I', w, hh, f, li, same[d], len(d))
        for i, ((li, t, group, piece, what), ids, far) in enumerate(S):
            Q = [V[j] for j in ids]; n = len(Q); c = [math.fsum(q[k] for q in Q) / n for k in range(3)]; r = math.sqrt(max(math.fsum((q[k] - c[k]) ** 2 for k in range(3)) for q in Q))
            mesh.append(struct.pack('<4f2I2i', *c, r, at, n, to[t], piece << 8 | (BEHIND if far else 0))); body += [struct.pack('<5fI', *q[:6]) for q in Q]; at += n
            if group: grp.append((i, group))
            if what:
                rec.append((i, *what, len(word)))
                for q in Q:
                    N = q[6]; l = math.sqrt(N[0] * N[0] + N[1] * N[1] + N[2] * N[2]) or 1; N = [v / l for v in N]; word.append(sum((round(v * 127) & 255) << 8 * k for k, v in enumerate(N)) | round(255 * lit(N)) << 24)
        road = b'CEX2' + struct.pack('<5I', 8, len(self.paints), len(rec), len(word), len(grp)) + b''.join(struct.pack('<8I', *c) for _, c in self.paints) + b''.join(struct.pack('<IIiII', *r) for r in rec)
        road += struct.pack('<%dI' % len(word), *word) + b''.join(struct.pack('<2I', *g) for g in grp) + self.solids(slices) + self.moving() + self.ghost()
        o = b'ORD7' + struct.pack('<13I', len(S), at, len(road) // 4, 1, len(tex), *first, 0, 0, 0) + h + b''.join(mesh) + b''.join(body) + road; return o + bytes(-len(o) % 32) + blob

    def clamp(self):
        """whether the flat shadow's texture does not repeat"""
        key = self.X.u(self.at + 0xc); b = self.X.block(key >> 16); R = b.regs[key & 0xffff]; both = 3
        for k in range(R[4][0]):
            s = struct.unpack_from('<i', b.d, 16 + R[4][1] + 36 * k + 16)[0]
            if not 0 <= s < R[7][0]: return 0
            c = struct.unpack_from('<Q', b.d, 16 + R[7][1] + 48 * s + 24)[0]; both &= (c & 3 == 1) | (c >> 2 & 3 == 1) << 1
        return both << 12

    def moving(self):
        """the pieces that move: where, and two numbers of each"""
        X = self.X; g = struct.unpack_from('<17f', X.elf, MODELS + 0x44 * self.m - 0x100000 + 0x80); P = [(0,) * 5 for _ in range(12)]
        P[STEER] = *self.f(0x4c), self.f(0x58, 1)[0], 0; P[WING] = *self.f(0x1c), 0, 0
        if X.u(self.at + 0x64) != NONE: P[LAMPS] = *self.f(0x68), self.f(0x78, 1)[0], self.f(0x74, 1)[0]
        for k in range(4): P[CALIPER + k] = P[HUB + k] = *self.f(0x98 + 0x20 * k), self.f(0xa4 + 0x20 * k, 1)[0], 0
        return b'ANI1' + struct.pack('<2I6f', 69, self.m, g[2], g[7] / 2, *g[8:12]) + b''.join(struct.pack('<5f', *p) for p in P)

    # ---- what casts its shadow: closed meshes, here cut into convex pieces (the engine's shadow needs them so)
    def solids(self, slices):
        self.hulls = []; self.cuts = []; out = []; turn = iter(slices) if slices else None
        for o in 8, 16:
            key = self.X.u(self.at + o)
            if key == NONE: continue
            b = self.X.block(key >> 16); r = key & 0xffff; P = []; at = {}; tris = []
            for _, _, _, groups, _ in b.nodes(r):
                for g in groups:
                    for row in b.group(r, g)[1]:
                        for s in b.strips(r, row):
                            ids = [at.setdefault(q, len(at)) for q in (tuple(round(c, 4) for c in p) for p in s[0x68])]; tris += [ids[j - 2:j + 1] for j in range(2, len(ids)) if not s['hid'][j]]
            P = list(at); up = list(range(len(P)))
            def root(i):
                while up[i] != i: i = up[i]
                return i
            for t in tris:
                for k in t[1:]: up[root(k)] = root(t[0])
            parts = {}
            for t in tris: parts.setdefault(root(t[0]), []).append(t)
            for T in parts.values():
                ids = sorted({i for t in T for i in t})
                if len(ids) < 4: continue
                cut = next(turn) if turn else None; Z, join = self.sliced(P, T, ids, cut); self.cuts.append(join)
                for V in Z:
                    V = list({tuple(round(c, 5) for c in p): p for p in V}.values()); H = hull(V)
                    if H: self.hulls.append((V, H)); out.append(edges(V, H))
        return b'SVL1' + struct.pack('<I', len(out)) + b''.join(out)

    def sliced(self, P, T, ids, join):
        """the part between each two of its heights along the car, joined while that adds next to nothing; join: how many of
        them each piece takes, if it is known"""
        zs = sorted({P[i][2] for i in ids}); slab = []
        def cut(z):
            Q = []
            for t in T:
                for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                    za, zb = P[a][2] - z, P[b][2] - z
                    if za * zb < 0: k = za / (za - zb); Q.append(tuple(P[a][j] + (P[b][j] - P[a][j]) * k for j in range(3)))
            return Q
        for z0, z1 in zip(zs, zs[1:]): slab.append([P[i] for i in ids if z0 - 1e-5 <= P[i][2] <= z1 + 1e-5] + cut(z0) + cut(z1))
        if not slab: return [[P[i] for i in ids]], [1]
        if join:
            at = 0; out = []
            for n in join: out.append([p for s in slab[at:at + n] for p in s]); at += n
            return out, join
        L = [(s, volume(s), 1) for s in slab]
        while len(L) > 1:
            best = None
            for i in range(len(L) - 1):
                V = L[i][0] + L[i + 1][0]; s = L[i][1] + L[i + 1][1]; more = volume(V) - s
                if more <= max(.03 * s, .005) and (best is None or more / max(s, 1e-9) < best[0]): best = more / max(s, 1e-9), i, V, s
            if best is None: break
            _, i, V, s = best; L[i:i + 2] = [(V, s, L[i][2] + L[i + 1][2])]
        return [s for s, _, _ in L], [n for _, _, n in L]

    def ghost(self):
        """the time attack's ghost: the faces of those pieces but where two of them meet"""
        F = [(k, n, d, [V[i] for i in t]) for k, (V, H) in enumerate(self.hulls) for t, n, d in H]; out = []
        for k, n, d, T in F:
            if any(k2 != k and abs(d + d2) < .01 and n[0] * n2[0] + n[1] * n2[1] + n[2] * n2[2] < -.999 for k2, n2, d2, _ in F): continue
            out.append(struct.pack('<9hH', *(max(-32767, min(32767, round(c * 1000))) for p in T for c in p), round(255 * (.45 + .55 * max(0, math.fsum(a * b for a, b in zip(n, SUN)))))))
        d = b''.join(out); d += bytes(-len(d) % 4); return b'GHO1' + struct.pack('<2I', 3 + len(d) // 4, len(out)) + d


ROUND = {}; PACKED = {}


def spread(b, t):
    """the reflection's picture with the colour of its edge all around, and no alpha"""
    pal, idx = b.pixels(t); w, h = b.size(t); k = tuple(pal), bytes(idx) if isinstance(idx, bytes) else tuple(idx), w
    if k not in ROUND:
        order = pmt.twiddled(w, h); at = dict(zip(order, idx)); inner = [p for p, i in at.items() if pal[i][3] >= 128]; out = dict(at)
        if inner and len(inner) < w * h:
            cx, cy = (sum(p[j] for p in inner) / len(inner) for j in (0, 1)); r = .97 * math.sqrt(max((x - cx) ** 2 + (y - cy) ** 2 for x, y in inner))
            for (x, y), i in at.items():
                if pal[i][3] < 128: d = max(math.hypot(x - cx, y - cy), 1e-6); out[x, y] = at[min(w - 1, max(0, round(cx + (x - cx) * r / d))), min(h - 1, max(0, round(cy + (y - cy) * r / d)))]
        ROUND[k] = [(r, g, b, 255) for r, g, b, _ in pal], [out[p] for p in order]
    return ROUND[k]


# ---- the PowerVR's compressed textures: up to 256 squares of 2x2 texels, found by halving again and again the group whose squares
# differ most, at the mean of what varies most in it. Whoever wants them better can take longer; the car menu shows no difference. The
# sums are of whole numbers, or fsum's: since 3.12 Python adds up the others in another way, and the file would not be the same
def packed(pal, idx, w, h, fmt):
    """(the texels, what the format gets); as they are if they are few or would be off by more than 9 of 255"""
    k = tuple(pal), bytes(idx) if isinstance(idx, bytes) else tuple(idx), w, fmt
    if k not in PACKED: PACKED[k] = squares(pal, idx, w * h // 4, fmt) if w * h >= 1024 and min(w, h) >= 8 else None
    if PACKED[k]: return PACKED[k]
    c = [pmt.texel(p, fmt, 128) for p in pal]; return struct.pack('<%dH' % len(idx), *[c[i] for i in idx]), 0


def squares(pal, idx, n, fmt):
    many = Counter(zip(idx[0::4], idx[1::4], idx[2::4], idx[3::4])); S = list(many); size = 256 if n >= 1024 else max(16, n // 4 + 3 & ~3); col = list(zip(*S))
    Y, U, V, A = ([f(*p) for p in pal] for f in (lambda r, g, b, a: (r + g + b) * 115., lambda r, g, b, a: (r - b) * 71., lambda r, g, b, a: (r - 2 * g + b) * 41., lambda r, g, b, a: a * 200.))
    F = [[Y[i] for i in c] for c in col] + [[T[a] + T[b] + T[c] + T[d] for a, b, c, d in S] for T in (U, V)] + ([[A[i] for i in c] for c in col] if fmt != 1 else [])
    def group(F, W, ids):
        t = sum(W); best = 0, 0, 0; err = 0
        for k, c in enumerate(F):
            m = list(map(mul, W, c)); s = sum(m); e = sum(map(mul, m, c)) - s * s / t; err += e
            if e > best[0]: best = e, k, s / t
        return -err, ids[0], F, W, ids, best
    G = [group(F, list(many.values()), list(range(len(S))))]
    while len(G) < size and G[0][0] < -40000:
        _, _, F, W, ids, (_, k, m) = heapq.heappop(G); up = [v > m for v in F[k]]
        for side in up, list(map(not_, up)): heapq.heappush(G, group([list(compress(c, side)) for c in F], list(compress(W, side)), list(compress(ids, side))))
    book = []; at = {}; off = 0; top = ((31, 31, 31, 1), (31, 63, 31, 1), (15, 15, 15, 15))[fmt]; size = max(16, len(G) + 3 & ~3) if n < 1024 else 256
    for k, (_, _, _, W, ids, _) in enumerate(G):
        t = sum(W)
        for c in zip(*(S[i] for i in ids)):
            q = [pal[i] for i in c]; r, g, b, a = zip(*q); m = list(map(mul, W, a)) if fmt != 1 else W; s = sum(m); v = [sum(map(mul, m, x)) / s if s else 0 for x in (r, g, b)] + [s / t if fmt != 1 else 255]
            r, g, b, a = (int(x * y / 255 + .5) for x, y in zip(v, top)); book.append(r << 11 | g << 5 | b if fmt == 1 else a << 15 | r << 10 | g << 5 | b if fmt == 0 else a << 12 | r << 8 | g << 4 | b)
            off += math.fsum(w * ((p[0] - v[0]) ** 2 + (p[1] - v[1]) ** 2 + (p[2] - v[2]) ** 2) for w, p in zip(W, q) if fmt == 1 or p[3] >= 128)
        for i in ids: at[S[i]] = k + 256 - size
    if off > 81 * 12 * n: return None
    return struct.pack('<%dH' % (4 * size), *book, *[0] * (4 * size - len(book))) + bytes(map(at.__getitem__, zip(idx[0::4], idx[1::4], idx[2::4], idx[3::4]))), 0x100 | size - 1 << 16


# ---- convex hulls of a few points
def hull(P):
    """[((a, b, c) outwards, normal, distance)], or None if they are flat"""
    P0 = P[0]; dist = lambda p, q: (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2
    def cross(a, b, c): u = [b[k] - a[k] for k in range(3)]; v = [c[k] - a[k] for k in range(3)]; return u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]
    a = max(range(len(P)), key=lambda i: dist(P[i], P0)); b = max(range(len(P)), key=lambda i: dist(P[i], P[a])); c = max(range(len(P)), key=lambda i: dist(cross(P[a], P[b], P[i]), (0, 0, 0)))
    n = cross(P[a], P[b], P[c]); l = math.sqrt(dist(n, (0, 0, 0)))
    if l < 1e-9: return None
    far = lambda i: math.fsum(n[k] * (P[i][k] - P[a][k]) for k in range(3)) / l; d = max(range(len(P)), key=lambda i: abs(far(i)))
    if abs(far(d)) < 1e-6: return None
    F = {}
    def face(i, j, k, out):
        """a face, and which of those points are over it"""
        m = cross(P[i], P[j], P[k]); s = math.sqrt(dist(m, (0, 0, 0))) or 1; x, y, z = m[0] / s, m[1] / s, m[2] / s; e = x * P[i][0] + y * P[i][1] + z * P[i][2]; mine = []; rest = []
        for q in out: h = x * P[q][0] + y * P[q][1] + z * P[q][2] - e; mine.append((h, q)) if h > 1e-6 else rest.append(q)
        F[i, j, k] = (x, y, z), e, mine; return rest
    left = [i for i in range(len(P)) if i not in (a, b, c, d)]
    for i, j, k, o in ((a, b, c, d), (a, b, d, c), (a, c, d, b), (b, c, d, a)):
        m = cross(P[i], P[j], P[k]); left = face(*((i, j, k) if math.fsum(m[q] * (P[o][q] - P[i][q]) for q in range(3)) < 0 else (i, k, j)), left)
    while True:
        t = next((t for t, f in F.items() if f[2]), None)
        if t is None: break
        i = max(F[t][2])[1]; p = P[i]; see = [t for t, (m, e, _) in F.items() if m[0] * p[0] + m[1] * p[1] + m[2] * p[2] - e > 1e-6]; E = {e for t in see for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))}
        left = [q for t in see for _, q in F.pop(t)[2] if q != i]
        for x, y in sorted(E):
            if (y, x) not in E: left = face(x, y, i, left)
    return [(t, m, e) for t, (m, e, _) in F.items()]


def volume(P):
    H = hull(P); return math.fsum(P[t[0]][0] * (P[t[1]][1] * P[t[2]][2] - P[t[1]][2] * P[t[2]][1]) + P[t[0]][1] * (P[t[1]][2] * P[t[2]][0] - P[t[1]][0] * P[t[2]][2]) + P[t[0]][2] * (P[t[1]][0] * P[t[2]][1] - P[t[1]][1] * P[t[2]][0]) for t, _, _ in H) / 6 if H else 0


def edges(P, H):
    used = sorted({i for t, _, _ in H for i in t}); at = {i: k for k, i in enumerate(used)}; E = {}
    for t, n, _ in H:
        for x, y in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            if (y, x) in E: E[y, x].append(n)
            else: E[x, y] = [n]
    q = lambda n: [max(-127, min(127, round(127 * c))) for c in n]
    return struct.pack('<2I', len(used), len(E)) + b''.join(struct.pack('<3f', *P[i]) for i in used) + b''.join(struct.pack('<2H3bB3bx', at[x], at[y], *q(n[0]), len(n), *q(n[1] if len(n) > 1 else (0, 0, 0))) for (x, y), n in E.items())


# ---- TUNED.DAT: 'TUN1' and, for each model from 15 on, u32 bytes and that many of zlib: u16 vertices of the whole car, u16 parts of
# its shadow's mesh, for each u8 pieces and u8 how many heights each takes; u16 strips, each strip's u8 vertices (0: 256) and
# u8 whether it is only seen from the front, and the vertices' numbers, each as its difference with the one before
def light(car, d):
    p = [0]
    def get(form): v = struct.unpack_from('<' + form, d, p[0]); p[0] += struct.calcsize('<' + form); return v
    nv, parts = get('2H'); cuts = [list(get('%dB' % get('B')[0])) for _ in range(parts)]; n = get('H')[0]
    if nv != len(car.verts): raise ValueError('TUNED.DAT is for another disc')
    head = [get('2B') for _ in range(n)]; look = {}; runs = []; v = 0
    for k, at, m, _ in car.runs:
        for i in range(at, at + m): look[i] = k
    for m, far in head:
        ids = []
        for q in get('%dh' % (m or 256)): v = v + q & 0xffff; ids.append(v)
        runs.append((look[ids[0]], ids, far))
    return runs, cuts


def tuned(X, table, which):
    """some of the fifteen, whole for the menus and light for the race"""
    if table[:4] != b'TUN1': raise ValueError('TUNED.DAT')
    at = 4; D = []
    for _ in range(15): n = struct.unpack_from('<I', table, at)[0]; D.append(zlib.decompress(table[at + 4:at + 4 + n])); at += 4 + n
    for card, m in [(k, CARDS[k]) for k in which]:
        c = Car(X, m + 15); runs, cuts = light(c, D[m]); X.put('XCOCHE%d' % (card + 15), c.out(None, cuts)); X.put('XCOCHE%dL' % (card + 15), c.out(runs, cuts))
