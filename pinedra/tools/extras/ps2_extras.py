#!/usr/bin/env python3
"""ps2_extras.py PS2.iso FOLDER [en|fr|de|it|es]: what the player's own PS2 disc (SLES-53998) has and the converted one lacks, in
the engine's format: EXTRAS.DAT, and with it UVPLACES.DAT and CAMPCARS.DAT. Python's standard library alone; a line for
each thing done."""
import math, mmap, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))    # (a Python that does not, like the converter's own)
import cars, ends, flat, pmt
from ps2_data import Disc, Stop, camp_cars, name_hash, uv_places

NONE = 0xffffffff; GOAL = 0xffff; NEVER = 0xfffe       # (instead of a node: drawn from the goal on; drawn by no section of the road)
ASTRAY = {36, 37, 38, 39, 41, 42, 43, 47, 48}      # reversed stages whose sign the game itself has kilometres off the road: never seen


class Extras:
    def __init__(self, iso):
        self.D = Disc(iso); self.elf = self.D.at(*self.D.files['SLES_539.98']); self.items = []; self.blocks = {}

    def u(self, a, n=1):
        q = struct.unpack_from('<%dI' % n, self.elf, a - 0x100000 + 0x80); return q[0] if n == 1 else q

    def text(self, a):
        a += 0x80 - 0x100000; return self.elf[a:self.elf.index(b'\0', a)].decode('latin-1')

    def path(self, res):
        return self.text(self.u(0x369c38 + 4 * res))

    def block(self, res):
        """a resource of the game's table: the stages' own in STAGE.PS2, the drivers in DRIVER.PS2, the shared ones in COMMON.PS2"""
        if res not in self.blocks:
            p = self.path(res); top = p.split('\\')[1].upper()
            d = self.D.entry('STAGE.PS2', name_hash(p[6:])) if top == 'STAGE' else self.D.entry(top + '.PS2' if top in ('DRIVER', 'CARS') else 'COMMON.PS2', name_hash('\\' + p.split('\\')[-1]))
            if d is None: raise Stop('%s is not on the disc' % p)
            self.blocks[res] = pmt.Block(d)
        return self.blocks[res]

    def put(self, name, d):
        self.items.append((name.encode(), d)); print(name, flush=True)

    def model(self, name, parts, holes={}):
        """parts: [(resource << 16 | register, number for the engine)]"""
        m = pmt.Model()
        for key, tag in parts: m.add(self.block(key >> 16), key & 0xffff, tag, holes)
        self.put(name, m.out(len(holes)))

    # ---- the signs with the two ways' names before each junction, 0x172780: table 0x3fa1d0 (the sign, the textures that
    # are the left way's name, the right one's, the left one's picture, the right one's), 0x3f9da0 (each stage's three)
    def signs(self, stages):
        names = {}; kinds = bytearray(66)
        for k, (seg, desc) in enumerate(stages):
            key, *spots = self.u(0x3fa1d0 + 20 * k, 5); names.setdefault(self.u(0x3f9da0 + 16 * k), k); kinds[seg] = self.u(0x3f9da0 + 16 * k) - 502
            if seg not in ASTRAY: self.model('S%02d' % seg, [(key, 0)], {t & 0xffff: i for i, t in enumerate(spots)})
        names[self.u(0x3f9da0 + 16 * 66)] = 66          # a way that leads nowhere: N30, nothing to see
        for res, k in names.items():
            left, right, icon = self.u(0x3f9da0 + 16 * k + 4, 3); b = self.block(res); m = pmt.Model(); st = dict(aref=64, add=False)
            for t in (left, right, icon): m.texture(b, t & 0xffff, 1, st)
            self.put('N%02d' % (res - 502), m.out())
        self.put('NAMES', bytes(kinds))

    # ---- the START gate and its lights: PALM and BEAC have the gate in the stage
    def gate(self):
        self.model('GATE', [(0x1ef0004, 0), (0x1ef0001, 1), (0x1ef0002, 2), (0x1ef0003, 3)])
        self.model('L00', [(0x580002, 1), (0x580003, 2), (0x580004, 3)]); self.model('L17', [(0xfe0001, 1), (0xfe0002, 2), (0xfe0003, 3)])

    # ---- what a stage has placed on it (oso_cs_ZONE: {place, angles, class, type}); class: 0x40a958 {model, radius}
    def walls(self):
        """the junctions' two walls whole, which the converter makes 32 x 32: width, height, 565 in the PowerVR's order"""
        b = pmt.Block(self.D.entry('BK.PS2', name_hash('\\cs_BK_PALM_pmt')))
        for name, t in (('WALL1', 1), ('WALL2', 12)): self.put(name, struct.pack('<2I', *b.size(t)) + b.coded(t, 1))

    def shut(self):
        """a junction with one of its ways closed, 0x172ba0 and 0x1cfa40: the fence of arrows across it, and the ground and walls with the
        other way alone, which stop the car. 0: the left one is open; the file is the converted disc's COL1 for a junction, no corner shared"""
        for side in (0, 1): self.model('SHUT%d' % side, [(0x570000 | (0x18, 0x42)[side], 0)])
        four = lambda b: b + bytes(-len(b) % 4)
        for side in (0, 1):
            d = self.D.entry('BK.PS2', name_hash('\\coli_%s_PALM_bin' % ('LBK', 'RBK')[side])); n = struct.unpack_from('<I', d, 8)[0]; s = struct.unpack_from('<8I', d, 20)
            g = [(i & 255, i >> 8) for i, v in enumerate(struct.unpack_from('<65536H', d, 64)) if v]; x0, x1 = min(x for x, _ in g), max(x for x, _ in g); z0, z1 = min(z for _, z in g), max(z for _, z in g)
            o = b'COL1' + struct.pack('<12I', n, 4 * n, 4 * n, n, x0, z0, x1 - x0 + 1, z1 - z0 + 1, (s[1] - s[0]) // 2, 1, 0, 1) + b''.join(d[s[2] + 64 * i:s[2] + 64 * i + 48] for i in range(n)) + d[s[3]:s[3] + 48 * n]
            o += four(b''.join(struct.pack('<4H2B2H', 4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3, d[s[1] + i] & 31, d[s[2] + 64 * i + 60] & 15 | (d[s[4] + i] & 15) << 4, 0, i) for i in range(n))) + struct.pack('<%dH' % (4 * n), *range(4 * n))
            self.put('ROAD%d' % side, o + four(b''.join(d[64 + 2 * (256 * z + x0):66 + 2 * (256 * z + x1)] for z in range(z0, z1 + 1))) + four(d[s[0]:s[1]]))

    def placed(self, stages):
        for k, (seg, desc) in enumerate(stages):
            zone = self.zone(desc); d = self.D.entry('STAGE.PS2', name_hash('\\%s\\oso_cs_%s' % (zone, zone))) or b''; L = []
            for *p, ax, ay, az, cl, kind, a, b in struct.iter_unpack('<6f4I', d[:len(d) // 40 * 40]):
                if p[1] < -9999: break
                key = self.u(0x40a958 + 8 * cl)
                if kind == 5:                       # a windmill's sails, 0x1d3628: a turn takes 7 to 8 seconds
                    q = int(p[0] * p[2]); L.append((key, 1, az, 2 * math.pi / (60 * (7 + math.copysign(abs(q) % 100, q) / 100)), turned((0, ax), (1, ay), (2, az)), p))
                elif kind == 2: L.append((key, 4, 0, 0, turned((2, az), (0, ax), (1, ay)), p))      # a cone
                elif kind == 12 and k == 28:        # the moon, 0x1d1260: always as far from the car, and facing it
                    v = struct.unpack('<3f', struct.pack('<3I', *self.u(0x409bb0, 3))); h = math.hypot(v[0], v[2]); L.append((key, 2, 0, 0, turned((0, math.atan2(v[1], h)), (1, math.atan2(-v[0], -v[2]))), v))
            if k == 28: L.append((0x1010002, 3, 0, 0, turned(), (0, 0, 0)))    # the shuttle, 0x172780: before the goal
            if k in (28, 58): L.append((0x11a0002, 5, 0, 0, turned(), (0, 0, 0)))      # the sky's shooting stars
            if not L: continue
            out = struct.pack('<I', len(L))
            for key, kind, start, speed, axes, p in L:
                name = '%x' % key
                if name.encode() not in dict(self.items): self.stars(name, key) if kind == 5 else self.model(name, [(key, 0)])
                out += struct.pack('<8sI2f12f', name.encode(), kind, start, speed, *axes, *p)
            self.put('P%02d' % seg, out)

    # the sky's pieces that move: the strips of the 4 frames, a frame after the other, with their animation as the number
    def stars(self, name, key):
        m = pmt.Model(); b = self.block(key >> 16); r = key & 0xffff
        for f in range(4):
            for k, fl, *_ in b.nodes(r):
                kind, = struct.unpack_from('<i', b.d, 16 + b.regs[r][0][1] + 56 * k + 0x18)
                if fl & 0x20 and fl & 3 and kind >= 0: m.add(b, r, kind, only=(k,), frame=f)
        self.put(name, m.out())

    # ---- the vertices that move (flags, flames, smoke, fireworks): the Dreamcast's stages have their first frame only. A
    # strip: {the place of its node, if that one faces the camera, first vertex, vertices, node, animation, frames,
    # whether its colours are the disc's, whether its node faces the camera}; a node: a bit for each section of the road
    # where the original draws it; a vertex: a place for each of 4 frames; then a colour for each. The engine finds which of
    # the stage's own strips they are by the places of the first frame
    def moving(self, blocks, tables):
        S = []; V = []; seen = {}; N = []; n = 0; have = set(); secs = max([len(t[0]) for t in tables] + [1]); words = (secs + 31) // 32
        for b in sorted(blocks, key=lambda b: -len(b.d)):
            on = max((t for t in tables if len(t) == b.n), key=lambda t: sum(any(x) for r in t for x in r), default=None) if b is max(blocks, key=lambda b: len(b.d)) else None
            for r in range(b.n):
                for k, fl, M, groups, own in b.nodes(r):
                    kind, = struct.unpack_from('<i', b.d, 16 + b.regs[r][0][1] + 56 * k + 0x18)
                    if not fl & 0x20 or kind < 0 or kind >> 3 == 6: continue      # (48 to 55 is running water: CASCADAS.DAT)
                    faces = fl & 0x800 and M is not None; node = GOAL
                    if on:
                        w = sum(1 << i for i, m in enumerate(on[r]) if m[k >> 3] >> (k & 7) & 1)
                        node = len(N) if w else NEVER
                        if w: N.append(w.to_bytes(4 * words, 'little'))
                    for g in groups:
                        e, rows = b.group(r, g); mat, t, st = b.look(r, e); em = [255 * v for v in mat[12:15]] if mat and t >= 0 else (0, 0, 0)
                        for row in rows:
                            many = sum(1 for o in struct.unpack_from('<4I', b.d, 24 + b.regs[r][3][1] + 24 * row) if o)
                            for four in zip(*(b.strips(r, row, f) for f in range(4))):
                                P = [s[0x68] if faces or M is None else [pmt.moved(M, p) for p in s[0x68]] for s in four]; C = [s.get(0x6e) for s in four]; m = len(P[0])
                                if m < 3 or any(len(p) != m for p in P): continue
                                lit = any(c is None or len(c) != m for c in C); q = b''.join(struct.pack('<12f', *(x for f in range(4) for x in P[f][i])) for i in range(m))
                                c = b'' if lit else b''.join(struct.pack('<4I', *(colour(c[i], em) for c in C)) for i in range(m))
                                if (q, c) not in seen: seen[q, c] = n; n += m; V.append((q, c or bytes(16 * m)))
                                key = (*(M[12:15] if faces else (0, 0, 0)), seen[q, c], m, kind, many, not lit, bool(faces))
                                if node == NEVER and key in have: continue          # (a copy of one that is drawn)
                                have.add(key); S.append(struct.pack('<3fI2H4B', *key[:5], node, *key[5:]))
        return struct.pack('<4I', len(S), n, len(N), secs) + b''.join(S) + b''.join(N) + b''.join(q for q, c in V) + b''.join(c for q, c in V) if S else None

    def alive(self):
        b = self.D.files['STAGE.PS2'][0]; n = struct.unpack('<I', self.D.at(b, 4))[0]; seg = -1
        apart = {name_hash(self.path(r)[6:]) for r in (0x100, 0x11a)}      # PRIN's doves, which nothing places, and FLOR's sky
        for h, o, size, stored in sorted(struct.iter_unpack('<4I', self.D.at(b + 16, 16 * n)), key=lambda e: e[1]) + [(0, 0, 0, 0)]:
            if not size or self.D.at(b + o, 4) == b'COLI':
                d = self.moving(blocks, tables) if seg >= 0 else None
                if d: self.put('V%02d' % seg, d)
                seg += 1; blocks = []; tables = []; continue
            w = struct.unpack('<4I', self.D.at(b + o, 16)) if size >= 16 else (0, 0, 0, 0)
            if h in apart: continue
            if 1 <= w[0] <= 32 and w[2] + w[3] + 16 == size: blocks.append(pmt.Block(self.D.at(b + o, size)))
            elif w[:2] == (0, 0):
                t = drawn(self.D.at(b + o, size))
                if t: tables.append(t)
        a = 0x328aa8; n = self.u(a); p = a + 4
        for _ in range(n): p += 12 + 4 * self.u(p + 8)
        self.put('MOVES', struct.pack('<%dI' % ((p - a) // 4), *self.u(a, (p - a) // 4)))      # what frame each animation is at, 0x103018

    # ---- sounds, as the disc has them (16 bytes for 28 samples): the endings', by the numbers their scripts give (0x28d668),
    # those of what flies over the junctions (0x175250) and of the goal's table (0x1a05f8)
    def sounds(self, lang):
        irx = self.D.entry('SYSTEM.PS2', name_hash('\\IRX\\SOUNDCD.IRX')); at = section(irx, b'.data', 0x4b98); cues = self.u(0x3780d0, 39); used = set(); done = set()
        for end in (*self.u(0x3e9048, 10), *ends.HEART, *ends.TIME):
            scene = self.u(0x3e7910 + 0x4c * end); d = self.D.entry('AS.PS2', name_hash(self.text(self.u(0x3b5680 + 12 * scene + 4)).split('\\AS')[-1]))[4:]; w = lambda o: struct.unpack_from('<I', d, o)[0]
            for i in range(w(8)):
                kind, _, o = struct.unpack_from('<3I', d, w(12) + 12 * i)
                while kind == 3 and w(o) != NONE:
                    if w(o + 4) == 2 and w(o + 12) & 0xffff == 0x4a9: used.add(cues[w(o + 12) >> 16] & 0x7fff)
                    o += 4 * w(o + 8)
        girls = [('ENGLISHJ', 0), ('ENGLISHC', 0x1000), ('ENGLISHH', 0x2000), ('SPHAM', 0x3000)] if lang.startswith('ENGLISH') else [(lang, 0)]        # (in English each has her own voice, and OUTRUN2 SP's)
        for name, want, own in [('ENDS.PAK', used, 0)] + [(n + '.PAK', None, 0) for n in ('RBGR', 'RBMI', 'RFIG', 'RJET', 'RPAN', 'RPEG', 'RPRO', 'RUFO', 'RWAI', 'RFRA', 'RHAW')] + [('RES.PAK', {0xa8, 0xb0}, 0), ('SPANISH\\PERO.PAK', {0xad}, 0)] + [(g + '\\HEC.PAK', range(0x1cf, 0x1d6), o) for g, o in girls] \
                + [('PAS3.PAK', {0xa0}, 0)] + [('%s\\%s.PAK' % (girls[0][0], n), None, 0) for n in ('PERR', 'TRC')] \
                + [('%s\\REWARD.PAK' % ('ENGLISHC' if lang.startswith('ENGLISH') else lang), {0x16b}, 0)] \
                + [('Fe.PAK', set(range(4, 0x165)), 0), ('ENGLISHC\\SPRANK.PAK', {0x158}, 0), ('IGC.PAK', {0x52}, 0), ('ENGLISHC\\HAM_MIS\\PASS.PAK', {0xd8}, 0), ('ENGLISHC\\HAM_MIS\\UFO.PAK', {0x1d8}, 0)]:     # (C2C's missions, the end of a set, and OUTRUN2 SP's menu, in English only: 0x210cd0; Heart Attack's hearts, the cars passed, and the UFOs)
            for k, d in sorted(bank(self.D.entry('SOUND.PS2', name_hash('\\' + name))).items()):
                if k == 0x240 or want is not None and k not in want or k + own in done: continue    # (every bank has 240)
                done.add(k + own); pitch, volume = struct.unpack_from('<2H', irx, at + 12 * k)
                self.put('A%x' % (k + own), struct.pack('<4I', len(d) // 16, (pitch * 48000 + 2048) // 4096, volume, d[-15] >> 1 & 1) + d)

    # ---- the grade at the goal (0x19e6d0, 0x231998): the signs, the three girls and the flagman, a bank of 2D scenes each, in
    # the player's language or in English; and the girls' voices
    def pictures(self, number, lang):
        """a bank's animations and its textures, in the language or in English"""
        ani = re.findall(rb'\\SPRANI\\(ani_[A-Za-z0-9_]+)\.sz', self.elf)[number - 0x20].decode(); pics = None
        for tail in ('_%sxst' % lang[0].upper(), '_%sxst' % lang[0].lower(), '_Exst', '_exst', '_xst'):
            pics = pics or self.D.entry('SPRITE.PS2', name_hash('\\spr_%s%s.sz' % (ani[4:], tail)))
        return self.D.entry('SPRANI.PS2', name_hash('\\%s.sz' % ani)), pics

    def grades(self, lang):
        for number, want in ((0x2b, (*range(0x17, 0x1e), 0x50, 0x56, 0x62)), (0x2c, (0x66, *range(0x89, 0x90), 0xb9)), (0x3e, range(7)), (0x40, range(7)), (0x41, range(7)), (0x3f, range(7))):
            self.put('XG%02X' % number, flat.bank(number, *self.pictures(number, lang), want)[0])

    def font(self, number):
        """one of the PS2's fonts: the size of a letter, what is left of it, and how far the next one goes: numbers from the space's"""
        _, met, ker, cell, first, gap, _, n = self.u(next(q for q in self.u(0x344d18, 15) if q and self.u(q) == number), 8); n &= 0xffff; gap -= gap >> 31 << 32
        met = struct.unpack_from('<%db' % (2 * n), self.elf, met - 0xfff80); ker = struct.unpack_from('<%db' % (n * n), self.elf, ker - 0xfff80) if ker else None
        return cell & 0xffff, cell >> 16, met[::2], lambda k, then: met[2 * k + 1] - (ker[n * k + then] if ker and then > 0 else -gap) + gap

    # ---- the table at the goal of the missions with rivals (0x19f090, 0x1a0068): its frame, the letters of its names and those of its
    # times; and what each road is where a stage on its own ends (0x1c5228)
    def results(self, lang):
        ani, pics = self.pictures(0x2c, lang); S = flat.Sheet(pics); F = flat.Sheet(self.D.entry('SPRITE.PS2', name_hash('\\spr_font_xst.sz'))); left = []
        for scene, number, text, w, h in ((0, 14, range(1, 96), 256, 128), (1, 4, [c - 32 for c in b'0123456789\'"'], 128, 128)):
            cw, ch, gone, step = self.font(number); pal, sheet = F.flat(number); W = F.size(number)[0]; out = bytearray([min(range(len(pal)), key=lambda i: pal[i][3])]) * (w * h); at = []
            for i, k in enumerate(text):
                x, y = i % (w // cw) * cw, i // (w // cw) * ch; at.append((x, y)); left.append(gone[k])
                for r in range(ch): s = W * (ch * (k >> 4) + r) + cw * (k & 15); out[w * (y + r) + x:w * (y + r) + x + cw] = sheet[s:s + cw]
            t = S.add(w, h, pal, bytes(out)); ani = flat.frames(ani, scene, [(t, *p) for p in at], cw, ch, corner=True)
            if number == 14: wide = [step(k, then) for k in text for then in range(96)]
        self.put('XGRES', flat.bank(0x2c, ani, S, (0, 1, 0xf2))[0]); self.put('RES', struct.pack('<107b9120b16s', *left, *wide, self.words(982, lang)))
        self.put('XG2BS', flat.bank(0x2b, *self.pictures(0x2b, lang), (0x5c,))[0])

    def words(self, id, lang):
        d = self.D.entry('TEXT.PS2', name_hash('\\%s.bin' % ('english_us' if lang.startswith('ENGLISH') else lang.lower()))); o, = struct.unpack_from('<I', d, 8 + 4 * id); t = bytearray()
        while d[o] or d[o + 1]: t.append(d[o]); o += 2
        return bytes(t)

    # ---- the screen after a set of C2C is done with (0x1a0d78, 0x1a1008, 0x3ef4d8): its pictures, and what it says, written
    # with the PS2's letters (font 4), a line to a picture
    def prize(self, lang):
        ani, pics = self.pictures(0x42, lang); S = flat.Sheet(pics); F = flat.Sheet(self.D.entry('SPRITE.PS2', name_hash('\\spr_font_xst.sz')))
        cw, ch, gone, step = self.font(4)
        pal, sheet = F.flat(4); W = F.size(4)[0]; lines = []; table = []
        def write(t, space=int(cw * .3)):
            x = 0; put = []
            for c, then in zip(t, t[1:] + b'\0'):
                if c == 32: x += space; continue
                k = c - 32; put.append((x - gone[k], k)); x += step(k, then - 32)
            if x > 510 and space > 6: return write(t, space - 1)                                                                # (a line in German)
            out = bytearray(512 * 32); clear = min(range(len(pal)), key=lambda i: pal[i][3]); out[:] = bytes([clear]) * len(out); left = 256 - x // 2
            for x, k in put:
                for r in range(ch):
                    o = 512 * r + left + x; s = W * (ch * (k >> 4) + r) + cw * (k & 15)
                    for i in range(cw):
                        if 0 <= left + x + i < 512 and pal[sheet[s + i]][3] > pal[out[o + i]][3]: out[o + i] = sheet[s + i]
            return S.add(512, 32, pal, bytes(out))
        for row in range(9):
            r = []
            for id, y in (self.u(0x3ef508 + 72 * row + a, 2) for a in (0, 12)):
                if id >> 31: continue
                for i, part in enumerate(self.words(id, lang).split(b'\n')): r += [len(lines), y + 30 * i]; lines.append(write(part.strip()))
            table += (r + [-1] * 8)[:8]
        w, h = S.size(2); p, idx = S.flat(2); px = [p[i] for i in idx]                                                           # the pad here has an A for the cross
        for y in range(29):
            for x in range(29): px[y * w + x] = button(x - 14, y - 14)
        pal = sorted(set(px)); at = {c: i for i, c in enumerate(pal)}; S.add(w, h, pal, [at[c] for c in px], 2)
        self.put('XG42', flat.bank(0x42, flat.frames(ani, 2, lines, 512, 32), S, (0, 1, 2, 3, 4))[0]); self.put('WON', struct.pack('<72h', *table))

    # ---- the drivers of the rivals' cars, 0x1d8d08: the driver's seat and the other in each of the 30 cars; a model for each
    # rival with a name, by its number, and one for all the rest, whose texture goes by the car's colour (0x36bcc8)
    def drivers(self):
        seats = [v for t in range(30) for v in self.u(self.u(self.u(self.u(0x35ae08 + 68 * t))) + 0x20, 6)]; wear = [t & 0xffff for t in self.u(0x40b388, 9)]
        glass = []
        for t in range(30):                         # what its glass adds of the reflection to what is behind
            key = self.u(self.u(self.u(self.u(0x35ae08 + 68 * t)))); b = pmt.Block(self.D.entry('CARS.PS2', name_hash('\\' + self.path(key >> 16).split('\\')[-1]))); r = key & 0xffff
            look = [b.look(r, b.group(r, i)[0]) for n in b.nodes(r) for i in n[3]]; glass.append(max((int(m[0] * 255) for m, _, st in look if m and st and st['abe'] and st['add'] and m[3] < 1), default=0))
        self.put('SEATS', struct.pack('<180I9B30B', *seats, *wear, *glass))
        for n in (0, 2, 3, 4, 5, 6):                # (1: the ones of the races between consoles)
            key = self.u(0x40b2f8 + 20 * n); m = pmt.Model(); b = self.block(key >> 16)
            if n == 0:
                g = b.nodes(key & 0xffff)[0][3][0]; st = b.look(key & 0xffff, b.group(key & 0xffff, g)[0])[2]
                for t in range(max(wear) + 1): m.texture(b, t, 0, st)
            m.add(b, key & 0xffff); self.put('D%d' % n, m.out())

    def zone(self, desc):
        return self.text(self.u(desc + 0xc)).split('\\')[2]

    def stages(self):
        """[(SEGnn, descriptor)] of the 66 of the program's table: nn, its place among the collisions of STAGE.PS2"""
        b = self.D.files['STAGE.PS2'][0]; n = struct.unpack('<I', self.D.at(b, 4))[0]; order = {}
        for h, o, size, stored in sorted(struct.iter_unpack("<4I", self.D.at(b + 16, 16 * n)), key=lambda e: e[1]):
            if self.D.at(b + o, 4) == b'COLI': order[h] = len(order)
        out = []
        for k in range(66): d = self.u(0x3692a8 + 4 * k); out.append((order[name_hash(self.text(self.u(d + 0xc))[6:])], d))
        return out

    def cars(self, which):
        """tuned cars, if the list of their light versions' vertices is there"""
        table = os.path.join(os.path.dirname(os.path.abspath(cars.__file__)), 'TUNED.DAT')
        if os.path.exists(table):
            with open(table, 'rb') as f: cars.tuned(self, f.read(), which)

    # ---- the endings of Heart Attack and of the time attack in OUTRUN2 SP's own game
    def endings(self):
        E = ends.Ends(self); pairs = {}
        for i, girl in [(i, ends.OTHER) for i in ends.HEART] + [(i, girl) for i in ends.TIME for girl in (ends.GIRL, ends.OTHER)]:
            script, things, group, moves, objects = E.ending(i, girl); n = i + 0x40 * (girl == ends.OTHER); self.put('XFINAL%02X' % n, script)
            if things: self.put('XFINPR%02X' % n, E.things(things))
            p = pairs.setdefault(group, (girl, set(), {})); p[1].update(moves)
            for who, worn in objects.items(): p[2].setdefault(who, set()).update(worn)
        for group, p in sorted(pairs.items()): self.put('XFINCHR%02X' % group, E.pair(*p))

    def write(self, out):
        self.items.sort(key=lambda i: i[0][:1] == b'X')                       # (these stay in the file: they go last)
        at = (8 + 20 * len(self.items) + 31) & ~31; h = struct.pack('<4sI', b'EXT1', len(self.items)); body = []; seen = {}
        for name, d in self.items:
            if d not in seen: seen[d] = at; body.append(d); at += (len(d) + 31) & ~31
            h += struct.pack('<12s2I', name, seen[d], len(d))
        with open(out, 'wb') as f:                                                # (one by one: the MiSTer has 300 MB for everything)
            f.write(h + bytes(-len(h) % 32))
            for d in body: f.write(d); f.write(bytes(-len(d) % 32))
        return at


def section(d, name, addr):
    """where in an ELF's file the address of one of its sections is"""
    at, = struct.unpack_from('<I', d, 0x20); n, names = struct.unpack_from('<2H', d, 0x30); S = [struct.unpack_from('<10I', d, at + 40 * i) for i in range(n)]
    return next(s[4] + addr - s[3] for s in S if d.startswith(name + b'\0', S[names][4] + s[0]))


def button(x, y):
    """a point of a red button with an A, from its middle"""
    def near(ax, ay, bx, by): u = min(1, max(0, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2))); return math.hypot(x - ax - u * (bx - ax), y - ay - u * (by - ay))
    r = math.hypot(x, y); ink = min(1, max(0, 1.9 - min(near(-5, 6, 0, -7), near(5, 6, 0, -7), near(-3, 2, 3, 2)))); edge = min(1, max(0, 13.5 - r)); lit = (.6 if r > 11.5 else 1.1 - .018 * (y + 13))
    return tuple(int(min(255, c * lit) * (1 - ink) + 255 * ink) for c in (226, 46, 40)) + (int(255 * edge),)


def bank(d):
    """a bank of sounds: {number: its blocks, to the one that ends it}"""
    a, _, b, _ = struct.unpack_from('<4I', d); at = 16 + a + b; out = {}
    if -at & 0x3fff < 0x400: at += -at & 0x3fff             # the lists never begin in the last KB of 16
    for part in (16, 16 + a):
        n, = struct.unpack_from('<I', d, at) if at + 4 <= len(d) else (0,)
        for i in range(n):
            k, o = struct.unpack_from('<2I', d, at + 4 + 8 * i); s = e = part + o
            while not d[e + 1] & 1: e += 16
            out[k] = d[s:e + 16]
        at += 4 + 8 * n
    return out


def colour(c, em):
    return min(255, 2 * c[3]) << 24 | min(255, max(0, int(2 * c[0] + em[0]))) << 16 | min(255, max(0, int(2 * c[1] + em[1]))) << 8 | min(255, max(0, int(2 * c[2] + em[2])))


def drawn(d):
    """[register][section of the road] -> 256 bytes, a bit for each node that is drawn from there (0x1112f8: each section
    writes over some bytes of the one before); None if it is not one of these tables"""
    w = lambda o: struct.unpack_from('<I', d, o)[0]; out = []
    if len(d) < 16 or not 12 <= w(8) < len(d) - 4 or w(8) % 4: return None
    for r in range((w(8) - 8) // 4):
        p = w(8 + 4 * r); m = bytearray(256); S = []
        if p + 4 > len(d) or not 0 < w(p) // 4 < 5000 or p + w(p) > len(d): return None
        for k in range(w(p) // 4):
            o = p + w(p + 4 * k)
            if o + 2 > len(d): return None
            q = d[o + 2:o + 2 + 2 * (d[o] | d[o + 1] << 8)]
            for i in range(0, len(q) - 1, 2): m[q[i]] = q[i + 1]
            S.append(bytes(m))
        out.append(S)
    return out if len(set(map(len, out))) == 1 else None


def turned(*turns):
    """the three axes after some turns (axis, angle), the first one first"""
    out = []
    for v in ([1, 0, 0], [0, 1, 0], [0, 0, 1]):
        for k, a in turns: i, j = (k + 1) % 3, (k + 2) % 3; c, s = math.cos(a), math.sin(a); v[i], v[j] = v[i] * c - v[j] * s, v[i] * s + v[j] * c
        out += v
    return out


def parts(path):
    """the things of a file as write() leaves it, read from it when they are used"""
    f = open(path, 'rb'); d = memoryview(mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ))
    return [(n.rstrip(b'\0'), d[at:at + size]) for n, at, size in struct.iter_unpack('<12s2I', d[8:8 + 20 * struct.unpack_from('<I', d, 4)[0]])]


def extras(iso, out, lang):
    """the tuned cars are most of the work: twelve of them on the other processor, where there are two"""
    X = Extras(iso); S = X.stages(); half = out + '.half'; two = hasattr(os, 'fork') and os.cpu_count() > 1; pid = os.fork() if two else None
    if pid == 0:
        try: X.D.f = open(iso, 'rb'); X.cars(range(12)); X.write(half); os._exit(0)     # (its own place in the image)
        except BaseException as e: print('ps2_extras.py: %s' % e, flush=True); os._exit(1)
    X.signs(S); X.gate(); X.walls(); X.shut(); X.placed(S); X.alive(); X.sounds(lang); X.drivers(); X.grades(lang); X.results(lang); X.prize(lang); first = X.items; X.items = []
    X.cars(range(12 if two else 0, 15)); X.endings()
    if two:
        if os.waitpid(pid, 0)[1]: raise Stop('the tuned cars: failed')
        first += parts(half)
    X.items = first + X.items; n = X.write(out)
    if two: os.remove(half)
    return n


def main(iso, out, lang='SPANISH'):
    """out: EXTRAS.DAT, or a folder for the three files. lang: that of the voices in it, as the converted disc's (en fr de it es)"""
    lang = {'en': 'ENGLISHC', 'fr': 'FRENCH', 'de': 'GERMAN', 'it': 'ITALIAN', 'es': 'SPANISH'}.get(lang, lang); D = Disc(iso)
    if os.path.isdir(out):
        for name, make in (('UVPLACES.DAT', lambda: uv_places(D, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'places.bin'))), ('CAMPCARS.DAT', lambda: camp_cars(D))):
            with open(os.path.join(out, name), 'wb') as f: f.write(make())
            print(name, flush=True)
        out = os.path.join(out, 'EXTRAS.DAT')
    extras(iso, out + '.new', lang); os.replace(out + '.new', out); print('EXTRAS.DAT', flush=True)


if __name__ == '__main__':
    try: main(*sys.argv[1:])
    except (Stop, OSError) as e: sys.exit('ps2_extras.py: %s' % e)
