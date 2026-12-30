#!/usr/bin/env python3
"""views.py DISC WORK OUT CARS...: CARLOOK.DAT, which triangles of the player's car show from around its rear.

Out is pnd/CARLOOK.DAT: the build puts it into the program (pnd/pnd_look.h), which goes by it for a car whose vertices are those it was made from.
It holds triangles' numbers and nothing of the game. DISC is a converted disc's track03.iso, for the light cars; CARS the folders with the others
(COCHEnn.DAT). look.c, built here with gcc (in WSL on Windows), looks from --looks places taken at random in each part of the directions, wheels and
suspension anywhere they go, in pictures three times as wide as the game's; the car's own opaque body is all that hides. With --check, as many other places
say how many pixels the lists would get wrong.
'LOOK', u32 cars, azimuths, elevations, float side, step, near, far, elevations x {from, to}, cars x {u32 sum of the vertices, their number, where, bytes},
then for each car u32 where[parts + 1] and a part's changes from the one before, coded as in pvs.py: a bit a triangle, by its first vertex."""
import argparse, glob, os, struct, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', 'vistas'), os.path.join(HERE, '..', '..', '..', 'tools')]
import numpy as np
import pvs
from vistas import Disc
BODY, WHEEL, FIRST, WHEELS, SHADOW, INSIDE = 0, 1, 2, range(4, 12), 12, 13
STEP, EDGE, SIDES = 10, 2., 60          # degrees
NEAR, FAR = 3., 12.                     # metres
RISES = ((-2, 8), (8, 16), (16, 24), (24, 34), (34, 48))
PARTS = [(a, a + STEP, *r) for r in RISES for a in range(-SIDES, SIDES, STEP)]
NOT_ALWAYS = 0x10000 | 0x20000          # main.c, NODO_CERCA, NODO_TRASERO


def total(b):
    """h = h * 31 + word, as look_take does"""
    w = np.frombuffer(b, '<u4'); k = np.full(len(w), 31, np.uint32); k[0] = 1
    return int((w * np.multiply.accumulate(k)[::-1]).sum(dtype=np.uint32))


def car(path):
    """triangles, their piece, their first vertex, what they are; the pieces' places"""
    b = open(path, 'rb').read(); h = struct.unpack_from('<13I', b, 4); nt = h[4]; T = [struct.unpack_from('<6I', b, 56 + 24 * k) for k in range(nt)]; mo = 56 + 24 * nt; vo = mo + 32 * h[0]
    V = np.frombuffer(b, '<f4', h[1] * 6, vo).reshape(-1, 6)[:, :3]; c = vo + 24 * h[1]; assert b[c:c + 4] == b'CEX2'
    w = struct.unpack_from('<6I', b, c); g = c + 24 + 32 * w[2] + 20 * w[3] + 4 * w[4]; switched = dict(struct.unpack_from('<2I', b, g + 8 * k) for k in range(w[5]))
    at = b.index(b'ANI1', g); pz = np.zeros((14, 4), '<f4'); q = np.frombuffer(b, '<f4', 60, at + 8 + 28).reshape(12, 5); pz[:12] = q[:, :4]
    tri = []; piece = []; first = []; how = []
    for k in range(h[0]):
        m = struct.unpack_from('<4fIIii', b, mo + 32 * k); node = m[7] if m[7] >= 0 else 0; p = node >> 8 & 255; solid = k < h[6]
        for i in range(m[5] - 2):
            v = V[m[4] + i:m[4] + i + 3]; tri.append(v.ravel()); piece.append(p); first.append(m[4] + i)
            how.append((p == BODY and solid and k not in switched and not node & NOT_ALWAYS) | (p not in (WHEEL, SHADOW, INSIDE)) << 1 | (solid and switched.get(k) == 1) << 2)
    tri = np.array(tri, '<f4'); how = np.array(how, np.uint8); none = np.linalg.norm(np.cross(tri[:, 3:6] - tri[:, :3], tri[:, 6:] - tri[:, :3]), axis=1) <= 0
    return dict(tri=tri, piece=np.array(piece, '<i4'), first=np.array(first), how=how, none=none, pz=pz, nv=h[1], sum=total(b[vo:c]))


def run(line, *a):
    def there(p):
        if not isinstance(p, str) or p.startswith('~'): return p
        p = os.path.abspath(p); return '"%s"' % ('/mnt/%s%s' % (p[0].lower(), p[2:].replace('\\', '/')) if os.name == 'nt' else p)
    subprocess.check_call((['wsl', '-e'] if os.name == 'nt' else []) + ['bash', '-c', 'nice -n 10 ' + line % tuple(map(there, a))], env=dict(os.environ, MSYS_NO_PATHCONV='1'))


def look(c, work, samples=64, seed=1, threads=12, lists=None, K=1000., near=NEAR - .1, far=FAR + 1, parts=PARTS, edge=EDGE):
    """a row a part: the triangles that show from it; with lists, the most pixels of a picture that they leave wrong, and in how many"""
    if not look.ready: run('gcc -O3 -march=native -ffast-math -o %s %s -lm -lpthread', '~/carlook', os.path.join(HERE, 'look.c')); look.ready = True
    p = np.array(parts, '<f4'); p = p if lists is not None else p + np.array([-edge, edge, -edge, edge], '<f4'); n = len(c['tri'])
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        a, b = os.path.join(tmp, 'in'), os.path.join(tmp, 'out')
        with open(a, 'wb') as f:
            f.write(struct.pack('<5i3f', n, len(p), samples, seed, lists is not None, K, near, far) + c['pz'].tobytes() + p.tobytes() + c['tri'].tobytes() + c['piece'].tobytes() + c['how'].tobytes())
            if lists is not None: f.write(np.ascontiguousarray(lists, np.uint8).tobytes())
        run('~/carlook %s %s %d', a, b, threads); return np.fromfile(b, '<i4').reshape(-1, 2) if lists is not None else np.fromfile(b, np.uint8).reshape(len(p), n)
look.ready = False


def pack(c, S):
    """a car's rows: what is never looked at always shows"""
    B = np.zeros((len(S), c['nv']), bool); B[:, c['first']] = (S > 0) | ((c['how'] & 2) == 0); was = np.zeros(c['nv'], bool); at = [0]; o = bytearray()
    for r in B: o += pvs.codifica(np.nonzero(r ^ was)[0]); at.append(len(o)); was = r
    o = np.array(at, '<u4').tobytes() + bytes(o); return o + b'\0' * (-len(o) % 4)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for q in ('disc', 'work', 'out'): a.add_argument(q)
    a.add_argument('cars', nargs='+'); a.add_argument('--looks', type=int, default=256); a.add_argument('--check', type=int, default=0); a.add_argument('--threads', type=int, default=12); a.add_argument('--only', default=''); a = a.parse_args()
    os.makedirs(a.work, exist_ok=True); d = Disc(a.disc); F = [os.path.join(q, 'COCHE%02d.DAT' % i) for i in range(30) for q in a.cars]
    for i in range(30):
        n = 'COCHE%02dL.DAT' % i; p = os.path.join(a.work, n)
        if n in d.files and not os.path.exists(p): open(p, 'wb').write(d.read(*d.files[n]))
        F.append(p)
    T = []; B = []; F = [f for f in F if os.path.exists(f) and (not a.only or os.path.basename(f)[:-4] in a.only.split(','))]
    for f in F:
        c = car(f); p = os.path.join(a.work, 'look_%08x_%d.npy' % (c['sum'], a.looks))
        if not os.path.exists(p): np.save(p, np.packbits(look(c, a.work, a.looks, 1, a.threads), axis=1))
        S = np.unpackbits(np.load(p), axis=1)[:, :len(c['tri'])]; use = ((c['how'] & 2) > 0) & ~c['none']; b = pack(c, S); T.append((c['sum'], c['nv'], len(b))); B.append(b)
        print(os.path.basename(f), '%d of %d triangles, %d KB' % (S[:, use].sum(1).mean(), use.sum(), len(b) >> 10), end='')
        if a.check: e = look(c, a.work, a.check, 99, a.threads, lists=S); print('; wrong in %d of %d pictures, %d pixels at most, %d in the middle one of a part' % (e[:, 1].sum(), a.check * len(S), e[:, 0].max(), np.median(e[:, 0])), end='')
        print(flush=True)
    h = struct.pack('<4s3I4f', b'LOOK', len(T), 2 * SIDES // STEP, len(RISES), SIDES, STEP, NEAR, FAR) + np.array(RISES, '<f4').tobytes(); at = len(h) + 16 * len(T)
    for s, n, l in T: h += struct.pack('<4I', s, n, at, l); at += l
    open(a.out, 'wb').write(h + b''.join(B))


if __name__ == '__main__': main()
