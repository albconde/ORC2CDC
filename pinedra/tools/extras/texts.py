"""texts.py TRACE PS2.iso LANGS DISC_ES DISC_EN OUT.BIN: texts.bin for ps2make, from traced runs of the converter (languages.py --trace),
the LANG_xx.DAT it made (their folder) and the same files of a disc converted in Spanish and of one in English.

What it holds is only where things are: which bytes of a file are the converted disc's or TEXT.PS2's, and from which rectangles of
the PS2 disc's pictures each of the new pictures is put together.

TXT1: u32 sources, bakes, pictures, steps, files; then
  sources   {u32 the hash of the pack's entry in SPRITE.PS2 (0: that file of the disc's: MENU; under 256: that block of models), u32 texture}
  bakes     {u16 colour source, mask source; 4f its rectangle, 2f w, h; 4f the mask's, 2f w, h; 6f from the one to the other}
  pictures  {u16 w, h, fmt, how (0 put, 1 over), u32 rects, their count; the rects: {u16 source (bit 15: a bake), i16 sx, sy, w, h, x, y}}
  steps     {char lang[4], from[4]; files {char name[12]; u64 the sum of the old one's structure; u32 its size, size, structure's size,
             operations, pictures; operations as numbers of 7 bits: n << 1 | 1, at: n bytes of the old structure and the text one after
             the other from the last place + at (zigzag), n << 1: n bytes here (positions: of a picture, never); pictures {u32 the old one's place in its file, or
             bit 31 and which of the pictures}}}"""
import sys, os, re, glob, pickle, struct, zlib, hashlib, collections
import numpy as np

TR, ISO, LG, DES, DEN, OUT = map(os.path.abspath, sys.argv[1:7])
sys.path.insert(0, os.path.join(TR, 'tools')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import conv_hud as ch
FILES = '''MENU C2C C2CH1 C2CH6 C2CHUD CAMP CAMPHUD CARGASP0 CARGASP1 CARGASP2 CARGASP3 FIN FINC2C GOALT GOVER GOVSP HAHUD HAOBJ HUD INFARTOX
NOMTX RANKSP RUTASP SALON SPFE TABLERO'''.split()
TEXT = {'en': 'english_us', 'fr': 'french', 'de': 'german', 'it': 'italian', 'es': 'spanish'}


def lang_file(l):
    d = open(os.path.join(LG, 'LANG_%s.DAT' % l.upper()), 'rb').read(); n, = struct.unpack_from('<I', d, 4); o = {}
    for i in range(n):
        nm, a, s = struct.unpack_from('<12s2I', d, 8 + 20 * i); nm = nm.rstrip(b'\0').decode()
        if nm[1:] in FILES and nm[0] == 'X': o[nm[1:]] = d[a:a + s]
    return o


def folder(p): return {f: open(os.path.join(p, f + '.DAT'), 'rb').read() for f in FILES}


def table(d):
    if d[:4] == b'ORD7':                                        # a file of models: its textures are at the end
        h = struct.unpack_from('<13I', d, 4); T = [struct.unpack_from('<6I', d, 56 + 24 * i) for i in range(h[4])]; at = len(d) - max(t[4] + t[5] for t in T)
        return [(*t[:4], at + t[4], t[5]) for t in T]
    if d[:4] != b'HUD1': return []
    n, = struct.unpack_from('<I', d, 4); o, = struct.unpack_from('<I', d, 24); return [struct.unpack_from('<4H2I', d, o + 16 * i) for i in range(n)]


def first(d): return min([t[4] for t in table(d)] or [len(d)])


def fnv(b):
    """ps2make's mix()"""
    M = (1 << 64) - 1; h = 0x9e3779b97f4a7c15 ^ len(b); n = len(b) // 8
    for v in struct.unpack_from('<%dQ' % n, b): h = (h ^ v) * 0xff51afd7ed558ccd & M; h ^= h >> 32
    for c in b[8 * n:]: h = (h ^ c) * 0x100000001b3 & M
    return h ^ h >> 29


def num(o, v):
    while v > 127: o.append(v & 127 | 128); v >>= 7
    o.append(v)


MOST = 128                      # positions come in short runs
def delta(old, new, seed=8):
    """new as pieces of old and bytes of its own"""
    at = {}
    for i in range(len(old) - seed, -1, -1): at.setdefault(old[i:i + seed], []).append(i)
    o = bytearray(); ops = 0; i = 0; lit = 0; last = 0; N = len(new)
    def literal(a, b):
        nonlocal ops
        for m in re.finditer(rb'[A-Za-z]{4,}', new[a:b]):          # a word: from where the disc has it
            w = old.find(m.group())
            if w >= 0: literal(a, a + m.start()); same(w, len(m.group())); return literal(a + m.end(), b)
        if b - a > MOST: raise SystemExit('%d bytes that are not on the disc, at %d' % (b - a, a))
        if b > a: num(o, (b - a) << 1); o.extend(new[a:b]); ops += 1
    def same(w, n):
        nonlocal ops, last
        d = w - last; num(o, n << 1 | 1); num(o, d << 1 if d >= 0 else (-d << 1) - 1); ops += 1; last = w + n
    def length(a, b):
        n = 0; m = min(len(old) - a, N - b)
        while n + 64 <= m and old[a + n:a + n + 64] == new[b + n:b + n + 64]: n += 64
        while n < m and old[a + n] == new[b + n]: n += 1
        return n
    while i < N:
        best = 0; w = 0
        # where the last one would go on is almost free
        if last + (i - lit) <= len(old) and last >= 0:
            n = length(last + (i - lit), i)
            if n >= 3: best = n + 4; w = last + (i - lit)
        c = at.get(new[i:i + seed])
        if c and best < 200:
            for a in c[-24:] + c[:8]:
                n = length(a, i)
                if n > best: best = n; w = a
        if best:
            n = length(w, i); literal(lit, i); same(w, n); i += n; lit = i
        else: i += 1
    literal(lit, N); return ops, bytes(o)


D = ch.Disco(ISO); SHEET = {}; ARR = {}; NAMES = {}
def hash_of(s):
    h = 0
    for c in reversed(s.upper().encode()): h = (h * 131 + c) & 0xffffffff
    return h
def sheets():
    """md5 of an entry of SPRITE.PS2 -> its hash in the pack, its pictures"""
    for h, o, s in D.p_spr:
        try: b = zlib.decompress(D.iso.m[o:o + s])
        except zlib.error: continue
        SHEET.setdefault(hashlib.md5(b).hexdigest(), (h, b))
def picture(src):
    if src not in ARR: ARR[src] = ch.texturas(SHEET[src[0]][1]) if (src[0], 'all') not in ARR else ARR[src[0], 'all']; ARR[src[0], 'all'] = ARR[src]; ARR[src] = ARR[src][src[1]]
    return ARR[src]


def decoded(d, t):
    """an uncompressed picture of a file's"""
    from modelo import twiddle
    w, h, f, _, o, n = t; v = np.frombuffer(d[o:o + 2 * w * h], '<u2')[twiddle(w, h).ravel()].reshape(h, w).astype(int)
    if f == 2: c = [(v >> 8 & 15) * 17, (v >> 4 & 15) * 17, (v & 15) * 17, (v >> 12) * 17]
    elif f == 0: c = [(v >> 10 & 31) * 255 // 31, (v >> 5 & 31) * 255 // 31, (v & 31) * 255 // 31, (v >> 15) * 255]
    else: c = [(v >> 11) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v & 31) * 255 // 31, v * 0 + 255]
    return np.stack(c, -1).astype(np.uint8)


def from_block(d, t, res=0x57):
    """which texture of a block of models a compressed picture of 5 bits a channel is"""
    from modelo import twiddle
    from ps2.assets import Assets
    import conv_coche
    w, h, f, _, o, n = t; assert f == 0xff0900 and n == 2048 + w * h // 4, t
    if 'block' not in ARR: A = Assets(ISO); ARR['block'] = [p for _, p in A.texturas_bloque(A.entrada('COMMON.PS2', A.elf.cadena(A.elf.u32(conv_coche.recursos(A) + 4 * res)).split('\\')[-1]))]
    v = np.frombuffer(d[o:o + 2048], '<u2').reshape(256, 4)[np.frombuffer(d[o + 2048:o + n], 'u1')].ravel()[twiddle(w, h).ravel()].reshape(h, w).astype(int)
    on = v >> 15; c = np.stack([(v >> s & 31) * 255 // 31 for s in (10, 5, 0)], -1); near = []
    for k, p in enumerate(ARR['block']):
        if p.shape[:2] != (h, w): continue
        q = np.asarray(p).astype(int); near.append((float(np.sqrt((((q[..., :3] - c) ** 2).sum(-1) * on).sum() / max(1, on.sum()))), k))
    near.sort(); assert near[0][0] < 8 and near[0][0] * 2 < next(e for e, _ in near if e != near[0][0]), near[:4]      # (some are on the disc twice)
    return [(('BLOCK', res, near[0][1]), 0, 0, w, h, 0, 0)]


class Recipe:
    def __init__(s): s.src = []; s.bake = []; s.pic = []; s.nr = 0; s.key = {}; s.img = {}
    def source(s, k):
        """k: (entry's md5, texture) or ('MENU', step, texture)"""
        if k[0] == 'MENU': e = (0, k[2])
        elif k[0] == 'BLOCK': e = k[1:]
        else: e = (SHEET[k[0]][0], k[1])
        if e not in s.key: s.key[e] = len(s.src); s.src.append(e)
        return s.key[e]
    def baked(s, b):
        k = ('b', repr(b[1:]))
        if k not in s.key: s.key[k] = len(s.bake); s.bake.append(struct.pack('<2H12f6f', s.source(b[1]), s.source(b[2]), *b[3], b[4], b[5], *b[6], b[7], b[8], *[v for r in b[9] for v in r]))
        return s.key[k] | 0x8000
    def picture(s, w, h, fmt, how, rects):
        d = struct.pack('<4HI', w, h, fmt, how, len(rects)) + b''.join(struct.pack('<H6h', *r) for r in rects)
        if d not in s.key: s.key[d] = len(s.pic); s.pic.append(d); s.nr += len(rects)
        return s.key[d]


def cells(img, fonts):
    """rectangles of a picture made of letters: the same cells in one of the fonts' sheets"""
    H, W = img.shape[:2]
    for k, T in fonts:
        n = 16
        for cw, chh in FONT[k[1]]:
            if H % chh: continue
            grid = {T[y:y + chh, x:x + cw].tobytes(): (x, y) for y in range(0, T.shape[0] - chh + 1, chh) for x in range(0, 16 * cw, cw) if x + cw <= T.shape[1]}; r = []
            for y in range(0, H, chh):
                for x in range(0, W - cw + 1, cw):
                    c = img[y:y + chh, x:x + cw]; q = grid.get(c.tobytes())
                    if q is None:
                        if c.any(): break
                        continue
                    r.append((k, *q, cw, chh, x, y))
                else: continue
                break
            else:
                if r: return r
    return None


FONT = collections.defaultdict(list)
for q in D.elf32(ch_font := 0x344d18, 15):
    if q: w = D.elf32(q, 8); FONT[w[0]].append((w[3] & 0xffff, w[3] >> 16))


def sources(tr):
    """the sheets that a file's other pictures come from"""
    return {s[0] for img, whole, rects, _, _ in tr for s in [r[0] for r in rects] + [whole] if s and not isinstance(s, bytes) and s[0] not in ('BAKE', 'OVER')}


def whole_in(img, entries):
    H, W = img.shape[:2]; cy, cx = H // 2, W // 2
    for e in entries:
        for t in range(len(ch.texturas(SHEET[e][1])) if (e, 'all') not in ARR else len(ARR[e, 'all'])):
            T = picture((e, t))
            if T.shape[0] < H or T.shape[1] < W: continue
            for y, x in zip(*np.nonzero((T[:T.shape[0] - H + 1, :T.shape[1] - W + 1] == img[0, 0]).all(2) & (T[cy:cy + T.shape[0] - H + 1, cx:cx + T.shape[1] - W + 1] == img[cy, cx]).all(2))):
                if (T[y:y + H, x:x + W] == img).all(): return [((e, t), int(x), int(y), W, H, 0, 0)]
    return None


def traced(l):
    o = {}
    for p in glob.glob(os.path.join(TR, l, '*', '*.tx')):
        n = os.path.basename(p)[:-7]
        if n in FILES: o[n] = pickle.loads(zlib.decompress(open(p, 'rb').read()))
    p = os.path.join(TR + '_salon', l, '10', 'SALON.DAT.tx')
    if os.path.exists(p): o['SALON'] = pickle.loads(zlib.decompress(open(p, 'rb').read()))
    return o


def main():
    sheets(); R = Recipe(); L = {l: lang_file(l) for l in TEXT}; T = {l: traced(l) for l in TEXT}; steps = []; stat = collections.Counter(); odd = []
    fk = next(k for k, v in SHEET.items() if v[0] == hash_of('\\spr_font_xst.sz')); fonts = [((fk, t), picture((fk, t))) for t in FONT if t < len(ch.texturas(SHEET[fk][1]))]
    text = {}
    for l, f in TEXT.items():
        h = hash_of('\\%s.bin' % f); o, s = next((o, s) for hh, o, s in D.iso.paquete('TEXT.PS2') if hh == h); text[l] = bytes(D.iso.m[o:o + s])[::2]
    bases = [('es', 'ES', folder(DES)), ('es', 'EN', folder(DEN))] + [(l, 'es', L['es']) for l in ('en', 'fr', 'de', 'it')]
    for lang, frm, old in bases:
        body = []; menu = None
        for f in FILES:
            a, b = old[f], L[lang][f]; fa, fb = first(a), first(b)
            ops, d = delta(a[:fa] + text[lang], b[:fb]); ta, tb = table(a), table(b); tr = T[lang].get(f); pics = []; hit = {}
            for t in ta: hit.setdefault((t[2], a[t[4]:t[4] + t[5]]), t[4])
            for i, t in enumerate(tb):
                w, h, fmt, lst, o, n = t; same = hit.get((fmt, b[o:o + n]))
                if same is not None: pics.append(same); stat['same'] += 1; continue
                if a[:4] == b'ORD7':
                    pics.append(1 << 31 | R.picture(w, h, fmt & 0xffff, 0, [(R.source(r[0]), *r[1:]) for r in from_block(b, t)])); stat['models'] += 1; continue
                img, whole, rects, _, _ = tr[i]; H, W = img.shape[:2]; how = 0
                assert (max(8, 1 << (W - 1).bit_length()), max(8, 1 << (H - 1).bit_length())) == (w, h), (f, i, img.shape, w, h)
                if whole and whole[0] == 'OVER': how = 1; rects = whole[1]
                elif whole: rects = [(whole, 0, 0, W, H, 0, 0)]
                elif not rects: rects = cells(img, fonts)
                if not rects: rects = whole_in(img, sources(tr))
                if not rects: odd.append((lang, frm, f, i, img.shape)); pics.append(0); continue
                out = []; back = np.zeros((H, W, 4), float if how else np.uint8)
                for s, sx, sy, rw, rh, x, y in rects:
                    if isinstance(s, bytes):                    # a button of the menus': from the old MENU's help bars, as they are there
                        c = np.frombuffer(zlib.decompress(s), np.uint8).reshape(rh, rw, 4); q = button(old['MENU'], c)
                        if q is None: odd.append((lang, frm, f, i, 'button', rw, rh)); break
                        s = R.source(('MENU', 0, q[0])); sx, sy = q[1:]; p = c
                    elif s[0] == 'BAKE': p = R.img.setdefault(repr(s), bake(s))[sy:sy + rh, sx:sx + rw]; s = R.baked(s); stat['baked'] += 1
                    else: p = picture(s)[sy:sy + rh, sx:sx + rw]; s = R.source(s)
                    x0, y0 = max(0, -x), max(0, -y); p = p[y0:H - y, x0:W - x]; q = back[y + y0:y + y0 + p.shape[0], x + x0:x + x0 + p.shape[1]]
                    if how: al = p[..., 3:4] / 255.; q[..., :3] = p[..., :3] * al + q[..., :3] * (1 - al); q[..., 3:4] = al * 255 + q[..., 3:4] * (1 - al)
                    else: q[...] = p
                    out.append((s, sx + x0, sy + y0, p.shape[1], p.shape[0], x + x0, y + y0))
                else:
                    if how: back = np.clip(np.round(back), 0, 255).astype(np.uint8)
                    e = np.abs(back.astype(int) - img).max()
                    if e: stat['off'] += 1; odd.append((lang, frm, f, i, 'off', int(e), float((back != img).any(2).mean())))
                pics.append(1 << 31 | R.picture(w, h, fmt, how, out)); stat['made'] += 1; stat['made %s K' % lang] += n / 1024
                CHECK.append((lang, frm, f, i, R.key and pics[-1] & 0x7fffffff, img))
            body.append(struct.pack('<12sQ5I', f.encode(), fnv(a[:fa]), fa, len(b), fb, ops, len(pics)) + d + bytes(-len(d) % 4) + struct.pack('<%dI' % len(pics), *pics)); stat['delta %s' % lang] += len(zlib.compress(d, 9))
        steps.append(struct.pack('<4s4s', lang.encode(), frm.encode()) + b''.join(body)); print(lang, frm, len(steps[-1]), len(zlib.compress(steps[-1], 9)), flush=True)
    out = struct.pack('<4s5I', b'TXT1', len(R.src), len(R.bake), len(R.pic), len(steps), len(FILES)) + b''.join(struct.pack('<2I', *e) for e in R.src) + b''.join(R.bake) + b''.join(b + bytes(-len(b) % 4) for b in R.pic) + b''.join(steps)
    z = zlib.compressobj(9, zlib.DEFLATED, 15); z = z.compress(out) + z.flush(); open(OUT, 'wb').write(struct.pack('<I', len(out)) + z)
    pickle.dump(CHECK, open(OUT + '.check', 'wb')); print(dict(stat)); print(len(R.src), len(R.bake), len(R.pic), R.nr, 'whole', len(out), 'packed', len(z)); print(len(odd), odd[:40])


CHECK = []; BUT = {}
def button(menu, c):
    """where in the uncompressed pictures of a MENU a button is, as 4 bits a channel"""
    k = c.tobytes()
    if (id(menu), k) in BUT: return BUT[id(menu), k]
    H, W = c.shape[:2]; r = None
    q = c.astype(int) // 16 * 17
    for i, t in enumerate(table(menu)):
        if t[2] != 2 or r: continue
        p = decoded(menu, t).astype(int); ys, xs = np.nonzero((p[:t[1] - H + 1, :t[0] - W + 1] == q[0, 0]).all(2)) if t[1] >= H and t[0] >= W else ((), ())
        cy, cx = H // 2, W // 2
        for y, x in zip(ys, xs):
            if (p[y + cy, x + cx] == q[cy, cx]).all() and np.abs(p[y:y + H, x:x + W] - q).max() <= 17: r = (i, int(x), int(y)); break
    BUT[id(menu), k] = r; return r


def bake(b):
    """hornea() again, from its numbers"""
    _, cs, ms, (l, t, r, bb), pw, ph, (ml, mt, mr, mb), mw, mh, rel = b; C, Mk = picture(cs), picture(ms); rel = np.array(rel)
    L, T = max(0, int(np.floor(l))), max(0, int(np.floor(t))); Rr, B = min(C.shape[1], int(np.ceil(r))), min(C.shape[0], int(np.ceil(bb)))
    y, x = np.mgrid[T:B, L:Rr] + 0.5; q = np.stack([(x - l) * pw / (r - l), (y - t) * ph / (bb - t), np.ones_like(x)], -1) @ rel
    u = ml + q[..., 0] * (mr - ml) / mw - 0.5; v = mt + q[..., 1] * (mb - mt) / mh - 0.5; u0, v0 = np.floor(u).astype(int), np.floor(v).astype(int); fu, fv = u - u0, v - v0
    def al(yy, xx):
        ok = (xx >= int(np.floor(ml))) & (xx < int(np.ceil(mr))) & (yy >= int(np.floor(mt))) & (yy < int(np.ceil(mb))) & (xx >= 0) & (yy >= 0) & (xx < Mk.shape[1]) & (yy < Mk.shape[0])
        return np.where(ok, Mk[np.clip(yy, 0, Mk.shape[0] - 1), np.clip(xx, 0, Mk.shape[1] - 1), 3] / 255.0, 0.0)
    k = al(v0, u0) * (1 - fu) * (1 - fv) + al(v0, u0 + 1) * fu * (1 - fv) + al(v0 + 1, u0) * (1 - fu) * fv + al(v0 + 1, u0 + 1) * fu * fv
    img = C[T:B, L:Rr].copy(); img[..., 3] = np.round(img[..., 3] * k).astype(np.uint8); return img


main()
