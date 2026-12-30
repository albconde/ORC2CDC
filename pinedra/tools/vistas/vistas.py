#!/usr/bin/env python3
"""vistas.py DISC WORK out SEGnn...: VISTAS.DAT, which strips show from each section of those stages, to the pixel.

Out is pnd/VISTAS.DAT: the build puts it into the program (pnd/pnd_vis.h), which goes by it where a stage has the strips it
was made from. It holds the strips' numbers and nothing of the game; DISC is a converted disc's track03.iso. vistas.c, built here with gcc (in WSL on Windows), looks around from places taken at random along
each 8 m of road, with what the game draws from there in front, and counts the pixels of every strip; WORK keeps those
counts, NAME_SEED.npz. A section's list has what shows from it and from the sections beside it, from farther if it shows
4 pixels or more, and nothing that the game does not draw without this file: some things are left out of the stages on
purpose.
--seeds 2,3 (one more set of places each; SEGnn:2,3,4 for one stage), --places 100 (a section and a set), --threads 12.
'VIS5', u32 stages, parts, float from[29], stages x {char name[16], u32 strips, sections, sum of the strips, where, bytes},
then for each stage u32 where[sections + parts + 1] and the lists as pvs.py codes them: the changes from the section before;
the last ones, whole, are what shows from each part of the junction before the stage (from: BEFORE), the nearest first,
without the specks (LITTLE)."""
import argparse, os, struct, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'tools'))
import numpy as np
import pak_union, pvs, vq
from lod_grande import NODO_LEJ3D
from lod_veg import NODO_LEJ
from rehace_pvs import guardada

K = 427.                    # pixels a unit of the faces: the race's widest view on 640 x 480
FADE_IN = 40.               # a node that comes on at a distance fades in while the car goes this far
FAR_FROM = K / 48 / 1.5     # a flat far version stands in from this many radii (main.c, LOD_LEJ_PX)
NOT_NEAR = (8, 41)          # CAST: near, the game does not go by the disc's lists (main.c, PVS_IGNORA_ZONA)
BACK, AHEAD = -3, 51        # the sections whose lists the game puts together (main.c, PVS_VENTANA, PVS_MAS)
STAYS = 54                  # and a node that they switch off stays 4 s, this many sections at full speed (main.c, PVS_GRACIA)
LARGE = 1000                # a mountain, which may be out of the picture part of that time: the 4 s count only while it is in it
SMALL, CLOSE = 80, 372.     # the nodes under this radius are drawn whole from this close (main.c, PVS_CERCA: 256 m ahead, so up to 372 to a side)
MEADOW = 28, 20, -204.4, -1073.4, 240   # YOSE's hillside, whose far edge the engine keeps low up to this section (main.c, prado_busca): there it is on and hides nothing
SIDE, SIDE_PX = 4, 4        # what shows this many pixels is on this many sections to each side
GAP, GAP_PX = 32, 16        # and what shows this many, between two sections no farther apart than this
WHOLE = 100.                # but a building this small whose middle is not, whole (DETRAS_ENTERO)
BEHIND = 40.                # what has its middle this far behind the start is not drawn before it (main.c, DETRAS_MARGEN)
BEFORE = 0, 16, 32, 48, 64, 80, 96, 112, 128, 144, 160, 192, 224, 256, 512, 1000   # the junction's parts, by the metres to the stage's start in a straight line
JUNCTIONS = 'BK00', 'BK10'      # the junctions' roads: this one, with either arm of the fork, or a straight one
SPECK = .1                  # what never shows SIDE_PX at once, nor this many pixels a place in a section, is not there: a far strip that comes and goes
LITTLE = .02, .05, 64           # from there, what shows fewer pixels a place than this (the second, from so many metres), never SIDE_PX at once, is left out


class Disc:
    """the files of a converted disc, whose extents count from sector 45000"""
    def __init__(self, path):
        self.f = open(path, 'rb'); self.f.seek(16 * 2048); v = self.f.read(2048); self.files = {}
        assert v[1:6] == b'CD001', path
        self.walk(*struct.unpack_from('<I4xI', v, 158))

    def read(self, sector, n, at=0):
        self.f.seek((sector - 45000) * 2048 + at); return self.f.read(n)

    def walk(self, sector, size):
        b = self.read(sector, size); i = 0
        while i < size:
            if not b[i]: i = (i // 2048 + 1) * 2048; continue
            name = b[i + 33:i + 33 + b[i + 32]]; e = struct.unpack_from('<I4xI', b, i + 2)
            if b[i + 25] & 2:
                if name not in (b'\0', b'\1'): self.walk(*e)
            else: self.files[name.decode('latin-1').split(';')[0]] = e
            i += b[i]

    def stage(self, name, work):
        """the path of a stage's file, put together from the disc's shared pack"""
        p = os.path.join(work, name + '.DAT')
        if not os.path.exists(p):
            b = self.read(*self.files[name + '.DAT'])
            if b[:4] == b'PAKD':
                sector = self.files[b[20:36].rstrip(b'\0').decode()][0]
                pack = type('', (), {'__getitem__': lambda _, k: self.read(sector, k.stop - k.start, k.start)})()
                b = pak_union.recompone(b, pack)
            open(p, 'wb').write(b)
        return p


def spread(S, a, b, step=1):
    """what is on in any of the sections a to b from each"""
    o = S.copy()
    for k in range(a, b + 1, step):
        if k: o |= S[np.clip(np.arange(len(S)) + k, 0, len(S) - 1)]
    return o


def drawn_now(G):
    """what the game shows from each section with the disc's lists, and last, before the first section"""
    before = np.zeros(G.shape[1], bool)
    for k in range(0, AHEAD + 1, 3): before |= G[min(k, len(G) - 1)]
    return np.concatenate([spread(G, BACK, AHEAD, 3), before[None]])


def plates(d):
    """the walls across the road that the game shows only from the side they face (main.c, tapas_busca)"""
    M, V, N, R = d['M'], d['V'], d['N'], d['R'][:, :3].astype(float); first = d['h'][5:10]; P = np.stack([V['x'], V['y'], V['z']], 1).astype(float); o = []
    n = M['n'].astype(int); g = M['nodo'].astype(int); q = (g >= 0) & (g < len(N)); j = np.where(q, g, 0); k = np.arange(len(M))
    k = np.where((k >= first[0]) & (k < first[3]) & (n >= 4) & (n <= 8) & ~(q & ((N['cartel'][j] >= 0) | ((N['fl'][j] & NODO_LEJ) != 0))))[0]
    v = M['v0'][k].astype(int); m = np.cross(P[v + 1] - P[v], P[v + 2] - P[v]); l = np.linalg.norm(m, axis=1); w = (l >= 1) & (np.abs(m[:, 1]) <= .5 * l)
    for i, m in zip(k[w], m[w] / l[w, None]):
        p = P[int(M['v0'][i]):][:n[i]]
        if np.abs((p - p[0]) @ m).max() > .5: continue
        a = ((R - p.mean(0))[:, [0, 2]] ** 2).sum(1); b = int(a.argmin())
        if a[b] > 3600 or not 2 <= b < len(R) - 1: continue
        t = R[b + 1] - R[b - 1]; t /= np.linalg.norm(t); side = (p - R[b]) @ (-t[2], 0, t[0]) / np.hypot(t[0], t[2]); y = p[:, 1] - R[b, 1]; f = m @ t
        if side.min() < -2 and side.max() > 2 and y.min() < 1 and y.max() > 3 and (f > .8 and (a[b] <= 400 or i < first[1]) or f < -.8 and i < first[1]): o.append(i)
    return o[:8]


def places(R, sections, n, rng):
    """n places in each section: anywhere across the road and 3 m to each side, most at the height of a car's cameras; at
    both ends four times as many, up to 32 m beyond"""
    P = []; S = []; nr = len(R); C = R[:, :3].astype(float); t = np.empty((nr, 3))
    t[1:-1] = C[2:] - C[:-2]; t[0] = C[1] - C[0]; t[-1] = C[-1] - C[-2]; t[:, 1] = 0; t /= np.linalg.norm(t, axis=1)[:, None]
    for s in range(sections):
        end = s == 0 or s == sections - 1; m = n * (4 if end else 1)
        k = np.minimum(2 * s + rng.integers(0, 2, m), nr - 1); w = rng.uniform(-.5, .5, m); u = rng.uniform(0, 1, m)
        a = np.where(rng.random(m) < .7, rng.uniform(.4, 2.6, m), rng.uniform(2.6, 6.2, m))
        for j in range(m):
            r = R[k[j]]; left, right = (r[pvs.C_LIM], r[pvs.C_LIM + 1]) if len(r) > pvs.C_LIM + 1 else (r[3], r[4])
            x = -left - 3 + u[j] * (left + right + 6); y = pvs.altura_punto(r, x) + a[j]; T = t[k[j]]
            q = min(max(k[j] + (1 if w[j] > 0 else -1), 0), nr - 1); f = abs(w[j]) if q != k[j] else 0
            c = C[k[j]] + (C[q] - C[k[j]]) * f; y += c[1] - C[k[j]][1]
            if end and rng.random() < .8: c = c + T * (rng.uniform(0, 32) * (-1 if s == 0 else 1))
            P.append((c[0] - x * T[2], y, c[2] + x * T[0])); S.append(s)
    return np.array(P, np.float32), np.array(S, np.int32)


def places_before(R, roads, n, rng):
    """n places in each part of the junction before the stage, on the last kilometre of its road"""
    Q = []
    for k, J in enumerate(roads):
        d = J[-1, [0, 2]] - J[:, [0, 2]].astype(float); t = d[-2] / np.linalg.norm(d[-2]); q = np.stack([d @ t, d @ (t[1], -t[0])], 1)[-252:]      # back, and to the right
        g = np.gradient(q, axis=0); g /= np.linalg.norm(g, axis=1)[:, None]; Q += [np.concatenate([q, g, J[-len(q):, 3:5]], 1) * (1, m, 1, m, 1, 1) for m in ((1, -1) if k == 0 else (1,))]
    Q = np.concatenate(Q); far = np.hypot(Q[:, 0], Q[:, 1]); t = R[1, :3].astype(float) - R[0, :3]; t[1] = 0; t /= np.linalg.norm(t); P = []
    for a, z in zip(BEFORE, BEFORE[1:]):
        q = Q[rng.choice(np.where((far >= a) & (far < z))[0], n)]; side = rng.uniform(0, 1, n) * (q[:, 4] + q[:, 5] + 6) - q[:, 4] - 3; q = q[:, :2] + q[:, 2:4] * rng.uniform(-2, 2, n)[:, None] + np.stack([-q[:, 3], q[:, 2]], 1) * side[:, None]
        y = np.where(rng.random(n) < .7, rng.uniform(.4, 2.6, n), rng.uniform(2.6, 6.2, n)); P.append(R[0, :3] + np.stack([-t[0] * q[:, 0] - t[2] * q[:, 1], y, t[0] * q[:, 1] - t[2] * q[:, 0]], 1))
    return np.concatenate(P).astype(np.float32), np.repeat(np.arange(len(P)), n)


ORDER = np.array([0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]).reshape(4, 4)


def small_copy(a, fmt):
    """the alpha of the small copy that pnd/ta.c makes of a texture (make): half its long side, square, level by level"""
    h, w = a.shape; n = max(w, h) // 2; levels = []
    a = a.reshape(h, n, w // n).sum(2) if w >= n else np.repeat(a, n // w, 1)
    if h >= n: a = a.reshape(n, h // n, n).sum(1) // ((h // n) * max(w // n, 1))
    else: a = np.repeat(a // max(w // n, 1), n // h, 0)
    while 1:
        m = len(a); s = np.tile(ORDER, (m // 4 + 1, m // 4 + 1))[:m, :m]
        if fmt == 0:
            c = np.bincount((a + s).ravel(), minlength=272)[::-1].cumsum()[::-1]; q = np.where(c >= (int(a.sum()) + 127) // 255)[0]
            levels.append(np.where((a > 0) & (a + s >= (int(q[-1]) if len(q) else 0)), 255, 0))
        else: levels.append((a >> 4) * 17)
        if m == 1: return levels
        a = (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) // 4


def masks(d, used):
    """the alpha of the cut-out list's textures, each followed by its small copy's"""
    nt = len(d['texs']) // 24; o = [np.zeros(1, np.uint8)]; at = np.zeros(max(nt, 1), np.int32); ws = np.ones(max(nt, 1), np.int32); hs = ws.copy(); p = 1
    for i in sorted(used):
        if not 0 <= i < nt: continue
        w, h, fmt, _, off, size = struct.unpack_from('<6I', d['texs'], 24 * i)
        if fmt & 0x200 or (fmt & 0xff) not in (0, 2) or w * h == 0: continue
        b = d['blob'][off:off + size]
        a = vq.decodifica(b, w, h, fmt & 255, ((fmt >> 16) & 255) + 1) if fmt & 0x100 else vq.decodifica16(b, w, h, fmt & 255)
        a = a[..., 3].astype(int); q = np.concatenate([a.ravel()] + [x.ravel() for x in small_copy(a, fmt & 255)]).astype(np.uint8)
        at[i] = p; ws[i] = w; hs[i] = h; o.append(q); p += len(q)
    return np.concatenate(o), at, ws, hs


class Stage:
    def __init__(self, path):
        d = self.d = pvs.lee(path); M, V, N, h = d['M'], d['V'], d['N'], d['h']; nn, nm = len(N), len(M); first = h[5:10]
        self.disc = guardada(path, nm); self.number = int(os.path.basename(path)[3:-4]); node = M['nodo'].astype(int); nv = M['n'].astype(int); k = np.arange(nm)
        self.used = used = (node >= 0) & (node < nn) & (nv >= 3); g = self.node = np.where(used, node, 0)
        sky = np.zeros(nm, bool); q = slice(first[3], first[4]); sky[q] = (node[q] <= -256) & (nv[q] >= 3); water = sky & (node == -258)
        turns = used & (N['cartel'][g] >= 0); branch = np.where(used, (N['fl'][g] >> 8) & 3, 0); far = self.far = used & ((N['fl'] & NODO_LEJ) != 0)[g]
        solid = (k >= first[0]) & (k < first[1]); holes = (k >= first[1]) & (k < first[2])
        # triangles
        nt = np.where((used & ~turns) | sky, nv - 2, 0); self.t0 = np.concatenate([[0], np.cumsum(nt)]).astype(np.int32); of = np.repeat(k, nt)
        i = M['v0'].astype(np.int64)[of] + (np.arange(self.t0[-1]) - self.t0[:-1][of])
        P = np.stack([V['x'], V['y'], V['z']], 1).astype(np.float32); UV = np.stack([V['u'], V['v']], 1).astype(np.float32)
        T = self.tri = np.stack([P[i], P[i + 1], P[i + 2]], 1).reshape(-1, 9); self.uv = np.stack([UV[i], UV[i + 1], UV[i + 2]], 1).reshape(-1, 6)
        tex = M['t'].astype(np.int32); self.masks = masks(d, set(tex[holes & used & ~turns].tolist())); tt = tex[of]; self.tex = np.maximum(tt, 0)
        read = self.masks[2] > 1; alpha = (V['c'] >> 24).astype(int); area = np.linalg.norm(np.cross(T[:, 3:6] - T[:, :3], T[:, 6:] - T[:, :3]), axis=1)
        whole = holes[of] & (tt >= 0) & read[np.clip(tt, 0, len(read) - 1)] & (alpha[i] == 255) & (alpha[i + 1] == 255) & (alpha[i + 2] == 255)
        self.kind = solid[of].astype(np.uint8) | (area <= 0).astype(np.uint8) << 1 | whole.astype(np.uint8) << 2 | (holes[of] & (tt >= 0) & ~whole).astype(np.uint8) << 3
        # strips
        self.balls = np.concatenate([M['c'], M['r'][:, None]], 1).astype(np.float32); self.nodes = np.concatenate([N['c'], N['r'][:, None]], 1).astype(np.float32); self.balls[turns] = self.nodes[g[turns]]
        self.flags = turns.astype(np.uint8) | ((solid | holes) & used & ~turns & (branch == 0) & ~far).astype(np.uint8) << 1 | ((~used & ~sky) | far).astype(np.uint8) << 2 \
            | np.where(water, 64, np.where(sky, 32, 0)).astype(np.uint8) | (holes & far).astype(np.uint8) << 3 | (holes & used).astype(np.uint8) << 4
        # up to where each surely hides what is behind: it is drawn, whole, and not by its far version
        u = (N['fl'] & 15).astype(int); lod = (320. / np.tan(pvs.FOV_MAX / 2)) / 240.
        on = np.minimum(np.where(u > 0, N['r'] * lod * np.exp2(np.maximum(u, 1) - 1), pvs.LEJOS), pvs.LEJOS - N['r']).clip(0)
        c = np.where(N['cartel'] <= -2)[0]; solid_far = (N['fl'][-2 - N['cartel'][c]] & NODO_LEJ3D) != 0
        on[c] = np.minimum(on[c], np.where(solid_far, 750., N['r'][c] * FAR_FROM))
        self.hides = np.where(used, (on[g] - np.linalg.norm(self.balls[:, :3] - N['c'][g], axis=1) - FADE_IN).clip(0), 0).astype(np.float32); self.hides[plates(d)] = 0
        v = M['v0'].astype(int).clip(max=len(V) - 1); self.meadow = (self.number == MEADOW[0]) & (nv == MEADOW[1]) & (abs(V['x'][v] - MEADOW[2]) < .5) & (abs(V['z'][v] - MEADOW[3]) < .5)
        self.hides[self.meadow] = 0
        # from the junction before the stage the game draws nothing with its middle this far behind the start, nor some backdrops (main.c, DETRAS_ENTRADA)
        R = d['R'][:2, :3].astype(float); t = R[1] - R[0]; t[1] = 0; t /= np.linalg.norm(t); beyond = lambda c: (c - R[0]) @ t
        self.late = used & (beyond(self.balls[:, :3]) < -BEHIND) & ~((N['r'] < WHOLE) & (beyond(N['c']) >= -BEHIND))[g]; q = ~((N['fl'] & NODO_LEJ) != 0); y = np.full(nn, 1e9); cut = np.ones(nn, bool)
        w = used[of]; np.minimum.at(y, node[of[w]], T[w, 1::3].min(1)); np.logical_and.at(cut, node[used], holes[used])
        sky_ahead = np.where(q & (N['r'] > 2000) & (beyond(N['c']) >= .5 * N['r']))[0][:8]; roof = np.where(q & (N['r'] >= 600) & (beyond(N['c']) - N['r'] <= -BEHIND) & cut & (y < 1e9) & (y - R[0][1] >= 150))[0][:8]
        self.late |= used & np.isin(node, np.concatenate([sky_ahead, roof]))
        # what the game draws from each section, and last before the first: the disc's lists, whole the nodes that they have just switched off and, close, the small ones
        a = self.shown = drawn_now(self.disc); ns = len(a) - 1; on = np.zeros((ns, nn), bool); k = np.where(used)[0]
        for s in range(ns): on[s, node[k[a[s, k]]]] = True
        a[:ns] |= (np.where(N['r'] >= LARGE, spread(on, -2 * STAYS, -1), spread(on, -STAYS, -1)) & ~on)[:, g] & used
        at = d['R'][:2 * ns + 1, :3].astype(float); c = np.stack([np.linalg.norm(N['c'] - p, axis=1) for p in at]) < CLOSE; c = c[np.minimum(np.arange(ns) * 2 + np.arange(3)[:, None], len(at) - 1)].any(0)
        self.close = ((on | spread(on, -STAYS, -1)) & c & (N['r'] < SMALL))[:, g] & used

    def look(self, pos, sec, allowed, threads, work):
        """the pixels of each strip from the places of each section, and from how many of them it shows"""
        ns, nn, nm = len(allowed), len(self.nodes), len(self.balls); k = np.where(self.used)[0]; nodes = np.zeros((ns, nn), np.uint8); m = self.masks
        for s in range(ns): nodes[s, self.node[k[allowed[s, k]]]] = 1
        with tempfile.TemporaryDirectory(dir=work) as tmp:
            a, b = os.path.join(tmp, 'in'), os.path.join(tmp, 'out')
            with open(a, 'wb') as f:
                f.write(struct.pack('<6if2i', nm, len(self.tri), len(pos), ns, len(m[1]), len(m[0]), K, nn, self.number in NOT_NEAR))
                for v, t in ((self.tri, '<f4'), (self.kind, 'u1'), (self.uv, '<f4'), (self.tex, '<i4'), (m[0], 'u1'), (m[1], '<i4'), (m[2], '<i4'), (m[3], '<i4'), (self.t0, '<i4'),
                             (self.balls, '<f4'), (self.flags, 'u1'), (self.hides, '<f4'), (pos, '<f4'), (sec, '<i4'), (self.node, '<i4'), (self.nodes, '<f4'),
                             (np.packbits(allowed, 1, bitorder='little'), 'u1'), (nodes, 'u1')): f.write(np.ascontiguousarray(v, t).tobytes())
            run('%s %s %s %d', program(), a, b, threads); o = np.fromfile(b, np.uint8)
        c = ns * nm; return o[:4 * c].view('<u4').reshape(ns, nm).copy(), o[4 * c:].view('<u2').reshape(ns, nm).copy()


def run(line, *a):
    """a command line of Linux, in WSL on Windows; the paths that start with ~ are of there"""
    def there(p):
        if not isinstance(p, str) or p.startswith('~'): return p
        p = os.path.abspath(p); return '"%s"' % ('/mnt/%s%s' % (p[0].lower(), p[2:].replace('\\', '/')) if os.name == 'nt' else p)
    subprocess.check_call((['wsl', '-e'] if os.name == 'nt' else []) + ['bash', '-c', 'nice -n 10 ' + line % tuple(map(there, a))], env=dict(os.environ, MSYS_NO_PATHCONV='1'))


def program():
    if not program.ready: run('gcc -O3 -march=native -o %s %s -lm -lpthread', '~/vistas_look', os.path.join(HERE, 'vistas.c')); program.ready = True
    return '~/vistas_look'
program.ready = False


def counts(name, st, roads, seed, n, threads, work):
    p = os.path.join(work, '%s_%d.npz' % (name, seed))
    if not os.path.exists(p):
        ns = len(st.disc); rng = np.random.default_rng(seed); pos, sec = places(st.d['R'], ns, n, rng); q, part = places_before(st.d['R'], roads, 10 * n, rng)
        now = st.shown; sec = np.concatenate([sec, ns + part]).astype(np.int32)
        px, pl = st.look(np.concatenate([pos, q]), sec, np.concatenate([now[:ns], np.repeat(now[ns:] & ~st.late, len(BEFORE) - 1, 0)]), threads, work)
        np.savez_compressed(p, px=px, pl=pl, n=np.bincount(sec, minlength=ns + len(BEFORE) - 1))
    return np.load(p)


def lists(st, Z):
    """the lists of every section, a row of strips each, and those of the junction's parts: what shows from each and from the ones beside it"""
    N = st.d['N']; px = sum(z['px'].astype(np.int64) for z in Z); pl = sum(z['pl'].astype(np.int64) for z in Z); shows = px > 0; ns = len(st.disc); n = sum(z['n'] for z in Z)[:, None]
    least = np.where(np.array(BEFORE[:-1]) < LITTLE[2], *LITTLE[:2]) * sum(z['n'] for z in Z)[ns:]
    before = spread((shows & ((px >= SIDE_PX * pl) | (px >= np.append(np.zeros(ns), least)[:, None])))[ns:], -1, 1); before[0] |= shows[0]
    shows &= (px >= SIDE_PX * pl) | (px >= SPECK * n)
    large = lambda least: spread((shows & (px >= least * pl))[:ns], -SIDE, SIDE)
    S = pvs.rellena(spread(shows[:ns], -1, 1) | large(SIDE_PX), 2) | pvs.rellena(large(GAP_PX), GAP)
    if st.number not in NOT_NEAR: S &= st.shown[:ns] | st.close
    node = st.d['M']['nodo'].astype(int)
    for i in np.where(N['cartel'] <= -2)[0]:                    # a far version, with any of its near one
        near = node == i; far = node == -2 - int(N['cartel'][i])
        if near.any() and far.any(): S[:, far] |= S[:, near].any(1, keepdims=True); before[:, far] |= before[:, near].any(1, keepdims=True)
    S[:MEADOW[4], st.meadow] = before[:, st.meadow] = True
    return S & st.used, before & st.used


def total(M):
    """h = h * 31 + word over the strips, as vis_take does"""
    w = np.frombuffer(M.tobytes(), '<u4'); k = np.full(len(w), 31, np.uint32); k[0] = 1
    return int((w * np.multiply.accumulate(k)[::-1]).sum(dtype=np.uint32))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for q in ('disc', 'work', 'out'): a.add_argument(q)
    a.add_argument('stages', nargs='+'); a.add_argument('--seeds', default='2,3'); a.add_argument('--places', type=int, default=100); a.add_argument('--threads', type=int, default=12); a = a.parse_args()
    os.makedirs(a.work, exist_ok=True); disc = Disc(a.disc); T = []; B = []; at = 128 + 36 * len(a.stages); roads = [pvs.lee(disc.stage(j, a.work))['R'] for j in JUNCTIONS]
    for name in a.stages:
        name, _, seeds = name.partition(':'); st = Stage(disc.stage(name, a.work)); ns = len(st.disc)
        S, before = lists(st, [counts(name, st, roads, int(s), a.places, a.threads, a.work) for s in (seeds or a.seeds).split(',')])
        was = np.zeros(S.shape[1], bool); first = [0]; b = bytearray()
        for s in range(ns): b += pvs.codifica(np.nonzero(S[s] ^ was)[0]); first.append(len(b)); was = S[s]
        for q in before: b += pvs.codifica(np.nonzero(q)[0]); first.append(len(b))
        b = np.array(first, '<u4').tobytes() + bytes(b); b += b'\0' * (-len(b) % 4)
        T.append(struct.pack('<16s5I', (name + '.DAT').encode(), S.shape[1], ns, total(st.d['M']), at + sum(map(len, B)), len(b))); B.append(b)
        print('%s: %d KB; %.0f strips on at a time, %.0f with the disc\'s lists; from the junction %s' % (name, len(b) >> 10, S.sum(1).mean(), (drawn_now(st.disc)[:ns] & st.used).sum(1).mean(), ' '.join(map(str, before.sum(1)))), flush=True)
    open(a.out, 'wb').write(struct.pack('<4s2I29f', b'VIS5', len(T), len(BEFORE) - 1, *BEFORE[:-1], *[0] * (30 - len(BEFORE))) + b''.join(T) + b''.join(B))


if __name__ == '__main__': main()
