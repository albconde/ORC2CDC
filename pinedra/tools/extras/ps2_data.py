#!/usr/bin/env python3
"""The packs of the PS2 disc. By itself, ps2_data.py PS2.iso PLACES OUTDIR: UVPLACES.DAT and CAMPCARS.DAT from the player's own PS2 disc, with Python's
standard library alone (the MiSTer's Python 3.9 has no numpy). PLACES says where on the disc each piece is, no game data."""
import hashlib, os, struct, sys, time, zlib

WANT = {'UVPLACES.DAT': '76761b2946d786eb557415dad022f62f', 'CAMPCARS.DAT': '3b16392b48a025a53eb0daf00dc55c87'}


class Stop(Exception):
    pass


class Disc:
    def __init__(self, path):
        self.f = open(path, 'rb'); d = self.at(16 * 2048, 2048)
        if d[1:6] != b'CD001': raise Stop('not a disc image')
        at, n = struct.unpack_from('<I', d, 158)[0], struct.unpack_from('<I', d, 166)[0]; d = self.at(at * 2048, n); self.files = {}; i = 0
        while i < len(d):
            if d[i] == 0: i = (i // 2048 + 1) * 2048; continue
            self.files[d[i + 33:i + 33 + d[i + 32]].decode('latin-1').split(';')[0].upper()] = (struct.unpack_from('<I', d, i + 2)[0] * 2048, struct.unpack_from('<I', d, i + 10)[0]); i += d[i]
        if 'SLES_539.98' not in self.files: raise Stop('not the European disc of OutRun 2006 Coast 2 Coast (SLES-53998)')
        self.packs = {}

    def at(self, o, n):
        self.f.seek(o); return self.f.read(n)

    def entry(self, pack, h):
        if pack not in self.packs:
            b = self.files[pack][0]; n = struct.unpack('<I', self.at(b, 4))[0]
            self.packs[pack] = {q[0]: (b + q[1], q[3]) for q in struct.iter_unpack('<4I', self.at(b + 16, 16 * n))}
        q = self.packs[pack].get(h)
        if q is None: return None
        d = self.at(*q)
        while d[:1] == b'\x78' and d[1] in (0x01, 0x5e, 0x9c, 0xda): d = zlib.decompress(d)
        return d


def name_hash(s):
    h = 0
    for c in reversed(s.upper().encode('latin-1')): h = (h * 131 + c) & 0xffffffff
    return h


def uv_places(D, places):
    t = open(places, 'rb').read(); n = struct.unpack_from('<I', t)[0]; p = 4; head = []; body = []; stage0 = D.files['STAGE.PS2'][0]; last = None; d = None
    for _ in range(n):
        stage, pack, runs, h, a, k, pos = struct.unpack_from('<bbBxIHHI', t, p); p += 16; uv = [struct.unpack_from('<2I', t, p + 8 * i) for i in range(runs)]; p += 8 * runs
        if pack >= 0 and (pack, h) != last: d = D.entry(('BK.PS2', 'OBJ.PS2')[pack], h); last = (pack, h)
        take = (lambda o, m: D.at(stage0 + o, m)) if pack < 0 else (lambda o, m: d[o:o + m])
        P = take(pos + 12 * a, 12 * k); U = b''.join(take(o, 16 * m) for o, m in uv); r = []
        for i in range(k):
            u, v = struct.unpack_from('<2i', U, 16 * (a + i)); r.append(P[12 * i:12 * i + 12] + struct.pack('<2f', u / 4096, v / 4096))
        head.append(struct.pack('<iI', stage, k)); body.append(b''.join(r))
    return struct.pack('<4s2I', b'UVP1', n, sum(len(b) for b in body) // 20) + b''.join(head) + b''.join(body)


def camp_cars(D):
    elf = D.at(*D.files['SLES_539.98'])
    u = lambda a: struct.unpack_from('<I', elf, a - 0x100000 + 0x80)[0]
    out = []; n = 0
    for k in range(60):
        a = u(0x374010 + 4 * k) - 0x100000 + 0x80; d = D.entry('SCRIPTS.PS2', name_hash('\\bin\\%s.bin' % elf[a:elf.index(b'\0', a)].decode()))
        if d is None: continue
        nt, nr = struct.unpack_from('<2I', d, 0); rel = dict(struct.iter_unpack('<2I', d[8:8 + 8 * nr])); tab = {q[0]: q[1:] for q in struct.iter_unpack('<3I', d[8 + 8 * nr:8 + 8 * nr + 12 * nt])}
        for name in (b'REQUEST_NORMAL', b'REQUEST_SPECIAL1', b'REQUEST_SPECIAL2', b'REQUEST_SPECIAL3'):
            h = 0
            for c in name: h = (h * 0x83 + c) & 0xffffffff
            count, o = tab.get(h, (0, 0))
            for q in range(count):
                r = o + 0x74 * q; ini, fin = struct.unpack_from('<2h', d, r); p = rel[r + 0x58]; kind, relative = struct.unpack_from('<I', d, p)[0], struct.unpack_from('<I', d, p + 0x60)[0]
                x = rel.get(p + 0x5c); cars = []
                while x and len(cars) < 100:
                    sec, lane = struct.unpack_from('<hb', d, x + 8)
                    if sec < 0 or lane < 0: break
                    cars.append(struct.pack('<hbB', sec - (0 if relative == 1 else ini), lane, struct.unpack_from('<I', d, x + 4)[0])); x += 0x14
                if cars and kind in (3, 4, 11, 12, 13, 14, 20, 21): out.append(struct.pack('<H2B2h', n, kind, len(cars), ini, fin) + b''.join(cars))
                n += 1
    return b'CCR1' + struct.pack('<I', len(out)) + b''.join(out)


def main(iso, places, out):
    t = time.time(); D = Disc(iso); bad = 0
    for name, make in (('UVPLACES.DAT', lambda: uv_places(D, places)), ('CAMPCARS.DAT', lambda: camp_cars(D))):
        t0 = time.time(); d = make(); ok = hashlib.md5(d).hexdigest() == WANT[name]; bad |= not ok
        if ok: open(os.path.join(out, name), 'wb').write(d)
        print('%s: %d bytes, %s, %.2f s' % (name, len(d), 'the very same file' if ok else 'DIFFERENT', time.time() - t0), flush=True)
    print('all: %.2f s' % (time.time() - t)); return bad


if __name__ == '__main__':
    try: sys.exit(main(*sys.argv[1:]))
    except (Stop, OSError) as e: sys.exit('ps2_data.py: %s' % e)
