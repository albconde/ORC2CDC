"""The endings that OUTRUN2 SP's own game has for Heart Attack and the time attack (0x19bae0) and the port skips, in the engine's
format, with Python's standard library alone: the script of each scene (AS.PS2), the things in it (OBJ.PS2) and its two people
with their movements (CHR.PS2, ANIMS.PS2). The engine knows an ending by its number, +0x40 when the girl is the other one."""
import math, struct
import cars, pmt
from ps2_data import name_hash

IDS, SCENES = 0x26, 0x38                                         # how many endings, how many scenes
ROWS, SPRITES, FILES, PLACES, SKIES = 0x3e7910, 0x35c5c8, 0x3b5680, 0x3e7780, 0x3e7820
HEART = (0, 1, 3, 5, 9, 0xb, 0xd, 0x16, 0x17, 0x18, 0x19, 0x1a, 0x1b, 0x1c, 0x1e, 0x21, 0x23, 0x24, 0x25)
TIME = (0xe, 0xf)
MAN, GIRL, OTHER = 0, 1, 2                                       # CHR_MAL, CHR_FAL, CHR_GAL_USA: 0x28d1e8
WHO = ((0x10, 0x40f478, 0x27, 'MAL', ''), (0xd, 0x40f4f0, 0x28, 'FAL', ''), (0xf, 0x40f5e0, 0x28, 'GAL', '_USA'))   # its number, face, left hand's bone, names
MASK = (0x20, 0x10, 0x8, 0x4, 0x2, 0x1, 0x100, 0x80, 0x40)
NONE = 0xffffffff


class Ends:
    def __init__(self, X):
        self.X = X; self.people = {}; self.parts = {}; self.motion = {}; self.names = {}; D = X.D
        d = self.common('object_db_bin.sz')[4:]
        for g in range(0, 0xac, 4):
            at = struct.unpack_from('<I', d, g)[0]
            while True:
                o, key = struct.unpack_from('<2I', d, at); at += 8
                if key == NONE: break
                self.names[d[o:d.index(b'\0', o)].decode('latin1').upper()] = key
        s = []; a = 0x422438                                     # the car's pieces, by a part of their name
        while len(s) < 28: s.append(X.text(a)); a += len(s[-1]) + 8 & ~7
        self.car = list(zip(s[1:], (0, 1, 2, 3, 4, 5, 6, 0x1a, *range(7, 0x1a))))
        at = D.files['ANIMS.PS2'][0]; n = struct.unpack('<I', D.at(at, 4))[0]; self.groups = [q[0] for q in sorted(struct.iter_unpack('<4I', D.at(at + 16, 16 * n)), key=lambda q: q[1])]
        self.bones = self.common('bone.bin')

    def common(self, name): return self.X.D.entry('COMMON.PS2', name_hash('\\' + name))

    # ---- a scene's script, with the names of its things changed for their numbers (0x28d...: the original does it when it starts)
    def script(self, i, girl):
        """(its bytes, the things in it, {person: movements}, {person: {(object, kind of event, which hand)}})"""
        X = self.X; scene = X.u(ROWS + 0x4c * i); d = X.D.entry('AS.PS2', name_hash('\\' + X.text(X.u(FILES + 12 * scene + 4)).split('\\')[-1]))
        d = bytearray(d[4:]); u = lambda o: struct.unpack_from('<I', d, o)[0]; text = lambda o: d[o:d.index(b'\0', o)].decode('latin1')
        things = set(); moves = set(); objects = {}
        def node(o):
            if u(o + 0xc):
                name = text(u(o + 0xc)).upper(); key = self.names.get(name, NONE)
                if 'CAR' in name: key = next((0xbd0000 | k for part, k in self.car if part in name), key)
                if 'EYE' in name: key = next((0xbd001c + 2 * (who != 'MAL') + right for who in ('MAL', 'FAL', 'GAL') for right in (0, 1) if '_%s_%s' % (who, 'LR'[right]) in name), key)
                if 'KEM' in name: key = 0xbd0020
                struct.pack_into('<I', d, o + 8, key)
                if key >> 16 == 0xd0: things.add(key & 0xffff)
            for k in range(struct.unpack_from('<i', d, o + 0x3c)[0]): node(u(o + 0x40) + 0x44 * k)
        for k, a, b in struct.iter_unpack('<3I', d[u(0xc):u(0xc) + 12 * u(8)]):
            if k == 1: node(a)
            if k != 2: continue
            who = min(1, u(a + 4)); o = b; struct.pack_into('<I', d, a + 4, who)     # (1 and 2: the girl, the engine knows only 1)
            while o and u(o) != NONE:
                kind, arg = u(o + 4), u(o + 0xc)
                if kind == 1: moves.add(arg)
                if kind in (6, 7) and not (0xbe <= arg >> 16 <= 0xcf or 0x1eb <= arg >> 16 <= 0x1ed):
                    name = text(arg).upper()
                    if who: name = name[:5] + WHO[girl][3] + name[8:] + WHO[girl][4]
                    key = self.names[name]; struct.pack_into('<I', d, o + 0xc, key); objects.setdefault(who, set()).add((key, kind, u(o + 0x10)))
                o += 4 * u(o + 8)
        return bytes(d), things, moves, objects

    def ending(self, i, girl):
        """FINAL.DAT with that ending alone, whatever the place"""
        X = self.X; d, things, moves, objects = self.script(i, girl); scene, group = X.u(ROWS + 0x4c * i), X.u(ROWS + 0x4c * i + 0x44) + 0x20 * girl * (girl == OTHER)
        out = b'FNL1' + struct.pack('<I', IDS); place = min(scene, SCENES - 1)      # (the last ending's is one more than the engine has places for)
        for k in range(IDS): r = X.u(ROWS + 0x4c * k, 19); out += struct.pack('<4I', place if k == i else r[0], group if k == i else r[17], r[18], X.u(SPRITES + 4 * k))
        out += struct.pack('<10I', *[i] * 10) + b''.join(struct.pack('<2I', X.u(PLACES + 16 * c), 0) for c in range(10)) + struct.pack('<I', SCENES)
        at = len(out) + 8 * SCENES; out += b''.join(struct.pack('<2I', at, len(d)) if k == place else bytes(8) for k in range(SCENES)) + d + bytes(-len(d) % 4); at = len(out); out += b'FRB1'
        for who in (MAN, girl):                                 # what each has at first: face, eyes, hands, and where its eyes go
            kind, face, left, name, tail = WHO[who]; t = X.u(face, 16)
            out += struct.pack('<17I', *(self.names[X.text(v).upper()] for v in t[1:4]), *(self.names['HAND_%s_DEFORUT_%s%s' % (name, s, tail)] for s in 'LR'), *t[4:])
        for c in range(5, 10): out += struct.pack('<4I', *X.u(SKIES + 24 * c + 8, 4))
        return out + struct.pack('<I', at), things, group, moves, objects

    # ---- people
    def person(self, who):
        """what its CHR_*.bin says: bones, rigid pieces, pieces with weights, the inverse of the bones' places, its block"""
        if who in self.people: return self.people[who]
        X = self.X; kind = WHO[who][0]; path, _, res, _ = X.u(0x36f7d8 + 16 * kind, 4); name = X.text(path).split('\\')[-1]; d = X.D.entry('CHR.PS2', name_hash('\\' + name)); h = struct.unpack_from('<4H6I', d)
        ids = struct.unpack_from('<%dH' % h[3], d, h[6]); b = pmt.Block(X.D.entry('CHR.PS2', name_hash('\\obj_' + name[:-4].lower() + '_pmt.sz')))
        rigid = [struct.unpack_from('<2I', d, h[4] + 8 * i) for i in range(h[1])]; soft = []
        for i in range(h[2]): q = struct.unpack_from('<8HI', d, h[5] + 0x14 * i); soft.append((q[2:2 + q[1]], q[8]))
        p = dict(kind=kind, res=res, block=b, rigid=rigid, soft=soft, ids=ids, inverse=d[h[8]:h[8] + 64 * h[3]], count=h[3], hair=self.hair(kind, d, h[9]) if h[9] else None, knots=0)
        if p['hair']: p['knots'] = p['hair'][0][1]
        a = X.u(0x40e3f0 + 4 * (kind - 3)); w = X.u(a, 4); entry = next((v & 0xffff for v in w if v >> 16 == 0x2403), 0)   # 0x205038: li v1, entry
        n = struct.unpack_from('<2H', self.bones, 16 * entry)[1]; o = struct.unpack_from('<I', self.bones, 16 * entry + 8)[0]; out = b''; more = b''; p['bones'] = n
        for i in range(n):
            q = struct.unpack_from('<IBBBBI9f2I', self.bones, o + 0x38 * i); kids = struct.unpack_from('<%dH' % q[15], self.bones, q[16]); at = 0
            if len(kids) > 6: at = 48 * n + len(more); more += bytes(kids)
            out += struct.pack('<4B6BH9f', q[1], q[3], q[4], len(kids), *(list(kids[:6]) + [0xff] * (6 - min(6, len(kids)))), at, *q[6:15])
        p['skeleton'] = out + more; self.people[who] = p; return p

    def hair(self, kind, d, o):
        """the strands that swing (0x208b58): tables OSG and OSA"""
        X = self.X; n, _, a, b, c = struct.unpack_from('<5I', d, o); S = [struct.unpack_from('<3I6I', d, a + 0x24 * i) for i in range(n)]; knots = sum(s[2] for s in S); index = struct.unpack_from('<%dI' % max(s[1] + s[2] for s in S), d, c)
        case = X.u(0x40f680 + 4 * (kind - 5)) if kind < 16 else 0x208d74; balls, damp = {0x208d38: (0x40f6b0, 0), 0x208d48: (0x40f730, 0x36fb30), 0x208d5c: (0x40f7b0, 0x36fbb0), 0x208d74: (0, 0)}[case]
        v = [n, knots, X.u(0x378368), X.u(0x328708), X.u(0x36fb08), *X.u(0x422990, 3), *X.u(0x36fb20, 3)]; first = 0
        for s in S: v += [s[0], s[2], *s[3:9], first]; first += s[2]
        for s in S:
            for k in range(s[2]):
                e = []; p = X.u(balls + 4 * index[s[1] + k]) if balls else 0
                while p and X.u(p + 4): e += [*X.u(p, 2), X.u(p + 8), *X.u(p + 0xc, 3)]; p += 0x20
                v += [struct.unpack_from('<I', d, b + 4 + 8 * k)[0], len(e) // 6] + e + [0] * (18 - len(e))
        return v, [X.u(damp + 4 * (index[s[1]] + k)) for s in S for k in range(s[2])] if damp else None

    def part(self, who, r):
        """the strips of a register of its block: (texture, material, vertices, the same for the skin: normal and weights, centre, radius)"""
        if (who, r) in self.parts: return self.parts[who, r]
        b = self.person(who)['block']; d = b.d; R = b.regs[r]; out = []
        for i in range(R[3][0]):
            e = struct.unpack_from('<6I', d, 16 + R[3][1] + 24 * i); mat, t, _ = b.look(r, struct.unpack_from('<i', d, 16 + R[2][1] + 16 * i)[0]); key = e[0] & 0xff; tint = key == 8
            if mat is None: mat = [1] * 8 + [0] * 8
            if key & 0xf0 or key not in (0, 2, 3, 4, 8): raise ValueError('a strip of kind %x' % e[0])
            for s in pmt.unpacked(d, 16 + e[2], 16 + b.a):
                q = [v for _, v in s['seq']]; P = q.pop(0); C = q.pop(0) if tint else None; N = q.pop(0); n = len(P); hid = s['hid']
                if key in (0, 8): W = ((255, 0, 0, 0),) * n
                else:
                    W = []
                    for w in q.pop(0):
                        w = [c / 32767 for c in w[:key - 1]]; w.append(1 - math.fsum(w)); W.append(tuple(round(255 * min(1, max(0, c))) for c in w) + (0,) * (4 - key))
                T = [(c[0] / 4096, c[1] / 4096) for c in q[0]] if q else [(0, 0)] * n
                V = [struct.pack('<5fI', *P[k], *T[k], (min(255, 2 * C[k][3]) << 24 | min(255, 2 * C[k][0]) << 16 | min(255, 2 * C[k][1]) << 8 | min(255, 2 * C[k][2])) if C else NONE) for k in range(n)]
                S = [struct.pack('<3bx4B', *(max(-127, min(127, round(c * 127 / 32768))) for c in N[k]), *W[k]) for k in range(n)]; k = 2
                while k < n:
                    if hid[k]: k += 1; continue
                    a = k - 2
                    while k < n and not hid[k]: k += 1
                    c = [math.fsum(p[j] for p in P[a:k]) / (k - a) for j in range(3)]
                    out.append((t, tuple(mat[0:3] + mat[4:7] + mat[12:15]), b''.join(V[a:k]), b''.join(S[a:k]), k - a, (*c, math.sqrt(max(math.fsum((p[j] - c[j]) ** 2 for j in range(3)) for p in P[a:k])))))
        self.parts[who, r] = out; return out

    def movement(self, key):
        """(header, channels, keys) of a movement, as the disc has them (0x28b..., 522EE0: the end of the keys is found walking them)"""
        if key not in self.motion:
            X = self.X; g = key >> 16
            if ('g', g) not in self.motion: self.motion['g', g] = X.D.entry('ANIMS.PS2', self.groups[g])[4:]
            d = self.motion['g', g]; e = struct.unpack_from('<4H4I', d, 0x18 * (key & 0x7fff)); c, p = e[5], e[7]; half = lambda o: struct.unpack_from('<H', d, o)[0]; wide = e[1] & 2
            for o in range(c, c + e[4], 4 if wide else 2):
                mask = half(o + 2) if wide else d[o + 1]
                for m in MASK:
                    first = True
                    while mask & m:
                        w = half(p)
                        if w & 0x3fff == 0x2001 or (not first and not w & 0x1fff): break
                        p += 2; first = False
                        if w & 0x3fff == 0x2000: p += 2; break
                        p += (w >> 14) * 2
            self.motion[key] = e[2], e[1], bytes(d[c:c + e[4]]), bytes(d[e[7]:min(len(d), p + 2)])
        return self.motion[key]

    def tables(self):
        """the race's own tables: the engine wants them there"""
        X = self.X; t = [('MODC', X.u(0x40e638, 30)), ('MIRA', X.u(0x40e728, 120)), ('AGAR', sorted(X.u(0x36f658, 34))), ('CHQE', [6 if v == 0x2020d0 else 7 for v in X.u(0x40e230, 15)]), ('CHQ7', X.u(0x40e938, 4)), ('CHQ6', X.u(0x40e918, 4)),
                         ('CERR', [int(0 <= m - 2 < 23 and X.u(0x3efd00 + 4 * (m - 2)) == 0x1aa3d8) for m in range(30)])]
        for name, at in (('LISA', 0x40eb28), ('LISC', 0x40eb68)):
            v = []
            for k in range(8): p, n = X.u(at + 8 * k, 2); q = [X.u(p + 4 * j) for j in range(min(n, 4))] if p else []; v += [n] + q + [NONE] * (4 - len(q))
            t.append((name, v))
        t.append(('ASNT', [v for m in range(30) for o in (0x108, 0x118) for v in X.u(cars.LAYOUT + 0x128 * m + o, 3)])); t.append(('METR', X.u(0x40e9b8, 30))); v = []
        for at in (0x40e958, 0x40e978, 0x40e998):
            for k in range(8): r = X.u(at + 4 * k); v += [0xfffffffe] * 3 if not r else X.u(r, 3)
        return t + [('METE', v)]

    def pair(self, girl, moves, objects):
        """FINCHRnn.DAT: the two of them with what they wear and do in a scene"""
        X = self.X; P = []; strips = []; table = self.tables(); T = []; tex = {}
        for n, who in enumerate((MAN, girl)):
            p = self.person(who); kind, face, left, name, tail = WHO[who]; f = X.u(face, 4); b = p['block']; bone = lambda v: p['bones'] + (v & 0x7fff) if v & 0x8000 else v
            if p['hair']:
                table.append(('OSG%d' % n, p['hair'][0]))
                if p['hair'][1]: table.append(('OSA%d' % n, p['hair'][1]))
            L = [(o & 0xffff, 0, [bone(v)], [0xffff]) for v, o in p['rigid']] + [(o & 0xffff, 1, [bone(v) for v in B], [p['ids'].index(v) for v in B]) for B, o in p['soft']]
            wear = {(self.names[X.text(f[1]).upper()], 4, f[0]), (self.names[X.text(f[2]).upper()], 5, f[0]), (self.names[X.text(f[3]).upper()], 6, f[0])}
            wear |= {(self.names['HAND_%s_DEFORUT_%s%s' % (name, s, tail)], 7 + k, (left, 0x38)[k]) for k, s in enumerate('LR')}
            for key, ev, hand in objects.get(n, ()): wear.add((key, 4, f[0]) if ev == 6 else (key, 8 if hand else 7, 0x38 if hand else left))
            for key, kind, v in sorted(wear):
                if key >> 16 != p['res']: continue              # (a scene puts the girl's face on the man: 0x2071b8 does nothing)
                L.append((key & 0xffff, kind, [v], [0xffff, key & 0xffff]))
            for r, kind, B, I in L:
                at = len(P); P.append(struct.pack('<4B4H4H', n, kind, len(B), 0, *(B + [0xffff] * (4 - len(B))), *(I + [0xffff] * (4 - len(I)))))
                for s in self.part(who, r): strips.append((at, who, *s))
        for _, who, t, *_ in strips: tex.setdefault((who, t), None)
        for who, t in sorted(tex):                               # its textures, in the disc's order; the list goes by their alpha
            if t < 0: continue
            b = self.person(who)['block']; al = b.alphas(t); n = sum(c for _, c in al); w, h = b.size(t); lo, hi = min(a for a, _ in al), max(a for a, _ in al)
            fmt, li = (1, 0) if lo >= 240 or hi - lo < 64 else (0, 1) if sum(c for a, c in al if a < 16 or a >= 240) > .97 * n else (2, 2)
            d, more = cars.packed(*b.pixels(t), w, h, fmt); tex[who, t] = len(T), li; T.append((w, h, fmt | more, li, d + bytes(-len(d) % 32)))
        mats = []; per = []; at = 0; M = []; count = {}; order = []
        for k, (piece, who, t, mat, V, S, n, c) in enumerate(strips):
            mat = struct.pack('<9f', *mat)
            if mat not in mats: mats.append(mat)
            per.append(struct.pack('<2H', piece, mats.index(mat))); i, li = tex[who, t] or (-1, 0); M.append((li, i, k, struct.pack('<4f2I2i', *c, at, n, i, k))); at += n
            order.append(count.get(piece, 0)); count[piece] = order[-1] + 1
        table += [('MATE', struct.unpack('<%dI' % (9 * len(mats)), b''.join(mats))), ('MORF', order)]
        # the movements, the bones, the pieces, each strip's piece and material, the vertices' normals and weights, the tables
        keys = sorted(moves); body = bytearray(); off = 36 + 2 * 32 + 24 * len(keys); H = b''; two = b''
        for key in keys:
            frames, flags, c, q = self.movement(key); body += bytes(-len(body) % 4); a = len(body); body += c; body += bytes(-len(body) % 2)
            H += struct.pack('<I2H4I', key, frames, flags, off + a, len(c), off + len(body), len(q)); body += q
        for n, who in enumerate((MAN, girl)):
            p = self.person(who); body += bytes(-len(body) % 4); a = len(body); body += p['skeleton'] + bytes(-len(p['skeleton']) % 4)
            two += struct.pack('<8I', p['kind'], p['bones'], off + a, p['count'], off + len(body), WHO[who][2], 0x38, n); body += p['inverse']
        body += bytes(-len(body) % 4); at = [off + len(body)]
        for part in (P, per, [s[5] for s in strips]): body += b''.join(part); at.append(off + len(body))
        for name, v in table: body += name.encode() + struct.pack('<%dI' % (1 + len(v)), len(v), *(c & NONE for c in v))
        route = b'RBT1' + struct.pack('<8I', 2, len(keys), len(P), len(strips), *at) + two + H + bytes(body) + b'FIN \0\0\0\0'; route += bytes(-len(route) % 4)
        M.sort(key=lambda m: m[:2]); first = [sum(m[0] < l for m in M) for l in range(5)]
        out = b'ORD7' + struct.pack('<13I', len(M), sum(s[6] for s in strips), len(route) // 4, 1, len(T), *first, 0, 0, 0); blob = b''
        for w, h, f, li, d in T: out += struct.pack('<6I', w, h, f, li, len(blob), len(d)); blob += d
        out += b''.join(m[3] for m in M) + b''.join(s[4] for s in strips) + route
        return out + bytes(-len(out) % 32) + blob

    def things(self, want):
        """FINPROP.DAT with those things: the strips of each go by its number"""
        b = pmt.Block(self.X.D.entry('OBJ.PS2', name_hash('\\obj_end_property_pmt.sz'))); T = []; tex = {}; M = []; body = []; at = 0
        for r in sorted(want):
            for i in range(b.regs[r][2][0]):
                e, rows = b.group(r, i); mat, t, _ = b.look(r, e)
                if t < 0 and mat is None: continue
                if t >= 0 and t not in tex:
                    al = b.alphas(t); n = sum(c for _, c in al); w, h = b.size(t); lo, hi = min(a for a, _ in al), max(a for a, _ in al)
                    fmt, li = (1, 0) if lo >= 240 or hi - lo < 64 else (0, 1) if sum(c for a, c in al if a < 16 or a >= 240) > .97 * n else (2, 2)
                    d, more = cars.packed(*b.pixels(t), w, h, fmt); tex[t] = len(T), li; T.append((w, h, fmt | more, li, d + bytes(-len(d) % 32)))
                i, li = tex[t] if t >= 0 else (-1, 0 if mat[3] >= 127 / 128 else 2); glow = [255 * v for v in mat[12:15]] if mat and t >= 0 else (0, 0, 0)
                for row in rows:
                    for s in b.strips(r, row):
                        P = s[0x68]; n = len(P); hid = s['hid']; uv = next((s[k] for k in (0x6d, 0x65, 0x64) if k in s and len(s[k]) == n), None); N = s.get(0x69); C = s.get(0x6e); k = 2
                        if N is None or len(N) != n: N = [(0, 0, 0)] * n
                        N = [[c / 32768 for c in v] for v in N]; V = []
                        for j in range(n):
                            if C and len(C) == n: c = [min(255, 2 * C[j][q] + glow[q]) for q in range(3)]
                            else: c = [min(255, (255 if t >= 0 else 128 * mat[q]) * cars.lit(N[j])) for q in range(3)]
                            a = min(255, int(256 * mat[3])) if t < 0 and li == 2 else 255
                            V.append(struct.pack('<5fI', *P[j], *((uv[j][0] / 4096, uv[j][1] / 4096) if uv else (0, 0)), a << 24 | int(c[0]) << 16 | int(c[1]) << 8 | int(c[2])))
                        while k < n:
                            if hid[k]: k += 1; continue
                            a = k - 2
                            while k < n and not hid[k]: k += 1
                            c = [math.fsum(p[j] for p in P[a:k]) / (k - a) for j in range(3)]; M.append((li, i, struct.pack('<4f2I2i', *c, math.sqrt(max(math.fsum((p[j] - c[j]) ** 2 for j in range(3)) for p in P[a:k])), at, k - a, i, r))); at += k - a; body += V[a:k]
        M.sort(key=lambda m: m[:2]); out = b'ORD7' + struct.pack('<13I', len(M), at, 0, 5, len(T), *[sum(m[0] < l for m in M) for l in range(5)], 0, 0, 0); blob = b''
        for w, h, f, li, d in T: out += struct.pack('<6I', w, h, f, li, len(blob), len(d)); blob += d
        out += b''.join(m[2] for m in M) + b''.join(body); return out + bytes(-len(out) % 32) + blob
