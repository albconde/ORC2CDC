#!/usr/bin/env python3
"""camp_cars.py PS2.iso DISC out: CAMPCARS.DAT, the cars of each championship request that the converted disc lacks.

The game (src/comun/campeonato.c) reads it from its own folder; it comes from the player's disc and is not distributed.
'CCR1', u32 n, then n x {u16 request (its index in CAMP.DAT), u8 type, u8 cars, s16 start, s16 end, cars x {s16 section
from the start, s8 lane, u8 kind}}: the list at +0x5c of the parameters (rows of 0x14 bytes, 100 at most, until a negative
section or lane; the kind picks the model in 0x22d0a0). DISC, the folder of the converted disc's image or its CAMP.DAT, is
only read to check that the requests are the same."""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..', 'tools'), os.path.join(HERE, '..')]
from ps2.assets import Assets, hash_nombre

LISTS = ('REQUEST_NORMAL', 'REQUEST_SPECIAL1', 'REQUEST_SPECIAL2', 'REQUEST_SPECIAL3')
TYPES = (3, 4, 11, 12, 13, 14, 20, 21)


def table(d, name):
    """(rows, offset) of a table of a script, found by its name's hash (0x2340f8); None if it is not there"""
    h = 0
    for c in name.encode(): h = (h * 0x83 + c) & 0xffffffff
    n, nr = struct.unpack_from('<2I', d, 0)
    return next(((r, o) for k, r, o in struct.iter_unpack('<3I', d[8 + 8 * nr:8 + 8 * nr + 12 * n]) if k == h), None)


def camp_dat(disc):
    if not os.path.isdir(disc): return open(disc, 'rb').read()
    import prepare
    t = prepare.Track(*prepare.tracks(disc)); return t.read(*prepare.root_files(t)['CAMP.DAT'])


def main(iso, disc, out):
    A = Assets(iso); u = A.elf.u32
    c = camp_dat(disc); npet, opet = struct.unpack_from('<2I', c, 8)
    files = {x.hash: x for x in A.paquete('SCRIPTS.PS2')}
    def text(p):
        s = b''
        while (b := u(p & ~3) >> 8 * (p & 3) & 255): s += bytes([b]); p += 1
        return s.decode()
    n = 0; rows = []
    for k in range(60):
        h = hash_nombre('\\bin\\%s.bin' % text(u(0x374010 + 4 * k)))
        if h not in files: continue
        d = bytes(A.datos(files[h])); nr = struct.unpack_from('<I', d, 4)[0]
        rel = dict(struct.unpack_from('<2I', d, 8 + 8 * q) for q in range(nr))
        for name in LISTS:
            count, o = table(d, name) or (0, 0)
            for q in range(count):
                r = o + 0x74 * q; ini, fin = struct.unpack_from('<2h', d, r); p = rel[r + 0x58]
                kind, relative = struct.unpack_from('<I', d, p)[0], struct.unpack_from('<I', d, p + 0x60)[0]
                assert (ini, fin, kind) == struct.unpack_from('<2hB', c, opet + 52 * n), 'request %d is not in CAMP.DAT' % n
                a = rel.get(p + 0x5c); cars = []
                while a and len(cars) < 100:
                    sec, lane = struct.unpack_from('<hb', d, a + 8)
                    if sec < 0 or lane < 0: break
                    cars.append(struct.pack('<hbB', sec - (0 if relative == 1 else ini), lane, struct.unpack_from('<I', d, a + 4)[0])); a += 0x14
                if cars and kind in TYPES:
                    rows.append(struct.pack('<H2B2h', n, kind, len(cars), ini, fin) + b''.join(cars))
                n += 1
    assert n == npet, '%d requests, CAMP.DAT has %d' % (n, npet)
    open(out, 'wb').write(b'CCR1' + struct.pack('<I', len(rows)) + b''.join(rows))
    print('%s: %d of %d requests, %d cars' % (out, len(rows), n, sum(r[3] for r in rows)))


if __name__ == '__main__':
    if len(sys.argv) != 4: sys.exit(__doc__)
    main(*sys.argv[1:])
