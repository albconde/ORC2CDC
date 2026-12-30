"""voices.py PROGRAM PS2.iso OUT.BIN: where each song and each voice is on the PS2 disc (SLES-53998), in its five languages, so
that the game plays them from the player's own image (pnd/pnd_vox.h). Only numbers go into OUT.BIN: places, sizes, rates.
PROGRAM: as for languages.py. The converter's own steps say which voices each file has; a changed copy of them leaves the
samples as the disc has them, and here they are looked for in the image"""
import concurrent.futures, glob, os, struct, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import languages, ps2_extras
from ps2_data import Disc, name_hash

STEPS = ('infarto', 'camp', 'sonido --idioma SPANISH'); FILES = ('VOCES', 'VOCESC', 'VOCESH', 'VOCESHC', 'VOCESM')
GAP = 8192                                                      # nearer than this, two pieces are read as one
RAW = [('def dec_psx(d):\n', '''class Crudo:
    """a sample as the disc has it, 28 of its samples in 16 bytes"""
    __slots__ = ('b',)
    def __init__(self, b): self.b = bytes(b)
    def __len__(self): return len(self.b) // 16 * 28
    def __hash__(self): return hash(self.b)
    def __eq__(self, o): return self.b == o.b


def dec_psx(d):
'''), ('def enc_yamaha(pcm):\n', '''def enc_yamaha(pcm):
    return pcm.b if isinstance(pcm, Crudo) else _enc_yamaha(pcm)


def _enc_yamaha(pcm):
'''), ('return dec_psx(datos[desp:fin + 16])', 'return Crudo(datos[desp:fin + 16])'), ('        if hh == h:\n            return iso.m[o:o + s]\n', '''        if hh == h:
            if paquete == 'SOUND.PS2': open(os.environ['OR2_PACKS'], 'a').write('%d %d\\n' % (o, s))
            return iso.m[o:o + s]
''')]
LONG = [('conv_infarto.py', '(tuple(cs.muestra_banco(datos, o)),', '(cs.muestra_banco(datos, o),'), ('conv_infarto.py', 'if len(m[0]) >= 65536:', 'if len(m[0]) >= 1 << 20:'), ('conv_infarto.py', "assert len(pcm) < 65536, 'voz", "assert len(pcm) < 1 << 20, 'voz"),
        ('conv_camp.py', 'if len(m_) >= 65536:', 'if len(m_) >= 1 << 20:'), ('conv_camp.py', "assert len(pcm) < 65536, 'voz", "assert len(pcm) < 1 << 20, 'voz")]    # (only the Dreamcast's chip had that end)


def run(program, iso, work, lang, k, sp):
    name, *args = STEPS[k].split(); to = os.path.join(work, lang + ('sp' if sp else ''), str(k)); os.makedirs(to)
    banks = languages.FOLDERS['SP' if sp else name if name in languages.FOLDERS else None] if lang == 'en' else languages.LANGS[lang]
    env = dict(os.environ, OR2_ISO=iso, OR2_IDIOMA=lang, OR2_BANCOS=banks, OR2_CACHE=to, OR2_NATIVO=os.path.join(program, 'nativo'), OR2_PACKS=os.path.join(to, 'packs'), PYTHONDONTWRITEBYTECODE='1')
    r = subprocess.run([sys.executable, os.path.join(work, 'tools', 'conv_%s.py' % name), iso, to] + args, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if r.returncode: raise ps2_extras.Stop('%s, conv_%s.py: %s' % (lang, name, r.stdout.decode('utf-8', 'replace').strip().split('\n')[-1]))
    return to


class Table:
    def __init__(self, iso): self.D = Disc(iso); self.files = []; self.pieces = []; self.blob = bytearray(); self.seen = {}; self.packs = {}

    def own(self, b):
        """bytes of the table itself: they are not the disc's sound"""
        if b not in self.seen: self.seen[b] = len(self.blob); self.blob += b + bytes(-len(b) % 4)
        return self.seen[b]

    def place(self, raw, packs):
        for o, s in packs:
            if (o, s) not in self.packs: self.packs[o, s] = bytes(self.D.at(o, s))
            k = self.packs[o, s].find(raw)
            while k >= 0 and k % 16: k = self.packs[o, s].find(raw, k + 1)
            if k >= 0: return o + k
        raise ps2_extras.Stop('a sample is not in the image')

    def lay(self, d, rows, n, data, packs):
        """the samples of rows (their place is relative to data) as few pieces of the disc: the new rows, [(at, bytes, from)], how long"""
        R = [list(struct.unpack_from('<HH4I', d, rows + 20 * k)) for k in range(n)]; at = [self.place(d[data + r[2]:data + r[2] + r[3]], packs) for r in R]
        runs = []
        for a, b in sorted({(a, a + r[3]) for a, r in zip(at, R)}):
            if runs and a <= runs[-1][1] + GAP: runs[-1][1] = max(b, runs[-1][1])
            else: runs.append([a, b])
        got = []; p = 0
        for a, b in runs: got.append((p, b - a, a)); p += b - a + 31 & ~31
        for a, r in zip(at, R): r[2] = next(p + a - o for p, s, o in got if o <= a < o + s)
        return b''.join(struct.pack('<HH4I', *r) for r in R), got, p

    def add(self, name, lang, parts, size):
        self.files.append((name if isinstance(name, bytes) else name.encode(), lang, size, len(self.pieces), len(parts))); self.pieces += parts

    def voz1(self, name, lang, d, packs):
        n, om, ot, od, end = struct.unpack_from('<5I', d, 4); rows, got, size = self.lay(d, om, n, od, packs)
        head = d[:4] + struct.pack('<5I', n, om, ot, od, od + size) + d[24:om] + rows + d[om + 20 * n:od]
        assert len(head) == od; tail = d[end:]; parts = [(0, od, self.own(head) | 1 << 31)] + [(od + a, b, f) for a, b, f in got]
        if tail: parts.append((od + size, len(tail), self.own(tail) | 1 << 31))
        self.add(name, lang, parts, od + size + len(tail))

    def vzm1(self, name, lang, d, packs):
        nb, tab, _ = struct.unpack_from('<3I', d, 4); at = tab + 400; heads = []; parts = []
        for k in range(nb):
            o, n, size = struct.unpack_from('<3I', d, 28 + 24 * k); rows, got, size = self.lay(d, o, n, o + 20 * n + 2047 & ~2047, packs)
            at = at + 3 & ~3; o = at; at = at + 20 * n + 2047 & ~2047; heads.append(d[16 + 24 * k:28 + 24 * k] + struct.pack('<3I', o, n, size))
            if n: parts.append((o, 20 * n, self.own(rows) | 1 << 31))
            parts += [(at + a, b, f) for a, b, f in got]; at += size
        head = d[:4] + struct.pack('<3I', nb, tab, at) + b''.join(heads) + d[tab:tab + 400]; assert len(head) == tab + 400
        self.add(name, lang, [(0, len(head), self.own(head) | 1 << 31)] + parts, at)

    def write(self, name):
        dirs = []; songs = []
        for f in ('SOUND.PS2', 'MUSIC.PS2'):
            b = self.D.files[f][0]; size = 16 + 16 * struct.unpack('<I', self.D.at(b + 4, 4))[0]; h = 0x811c9dc5
            for c in self.D.at(b, size): h = (h ^ c) * 0x1000193 & 0xffffffff
            dirs += [b, size, h]
        b = self.D.files['MUSIC.PS2'][0]; T = {h: (b + o, s) for h, o, s, _ in struct.iter_unpack('<4I', self.D.at(b + 16, dirs[4] - 16))}
        for k in range(67):
            o, s = T.get(name_hash('\\%02d.ps2' % k), (0, 0)); assert not o % 2048 and not s % 0x4000; songs.append((o // 2048, s))
        self.files.sort(key=lambda f: (f[1], f[0])); base = 48 + 8 * 67 + 28 * len(self.files) + 12 * len(self.pieces)
        out = b'VOX1' + struct.pack('<11I', len(self.files), len(self.pieces), 67, base, len(self.blob), *dirs) + b''.join(struct.pack('<2I', *s) for s in songs) \
            + b''.join(n.ljust(12, b'\0') + struct.pack('<4I', *r) for n, *r in self.files) + b''.join(struct.pack('<3I', *p) for p in self.pieces) + self.blob
        assert len(out) == base + len(self.blob); open(name, 'wb').write(out)
        print('%s: %d bytes, %d songs, %d files in %d pieces' % (name, len(out), sum(s[0] > 0 for s in songs), len(self.files), len(self.pieces)))


def main(program, iso, out):
    program, iso, out = map(os.path.abspath, (program, iso, out)); LANGS = list(languages.LANGS); T = Table(iso)
    languages.EDITS['conv_sonido.py'] = languages.EDITS['conv_sonido.py'][1:] and RAW + languages.EDITS['conv_sonido.py']
    languages.EDITS['conv_infarto.py'] = languages.EDITS['conv_infarto.py'] + [(a, b) for f, a, b in LONG if f == 'conv_infarto.py']; languages.EDITS['conv_camp.py'] = [(a, b) for f, a, b in LONG if f == 'conv_camp.py']
    with tempfile.TemporaryDirectory(prefix='voices_', dir=os.path.dirname(out)) as work:
        languages.converter(program, os.path.join(work, 'tools'))
        with concurrent.futures.ThreadPoolExecutor(max(1, (os.cpu_count() or 2) * 3 // 4)) as pool:
            jobs = [(l, sp, pool.submit(run, program, iso, work, l, k, sp)) for l in LANGS for sp in ((False, True) if l == 'en' else (False,)) for k in range(3) if not (sp and k == 1)]
            done = [(l, sp, j.result()) for l, sp, j in jobs]
        for l, sp, d in done:
            packs = list(dict.fromkeys(tuple(map(int, x.split())) for x in open(os.path.join(d, 'packs'))))
            for f in FILES:
                own = languages.SP_FILES.get(f) if sp else f; p = os.path.join(d, f + '.DAT')
                if own and os.path.exists(p): (T.vzm1 if f == 'VOCESM' else T.voz1)(own, LANGS.index(l), open(p, 'rb').read(), packs)
    said = {}
    for l in LANGS: X = ps2_extras.Extras(iso); X.sounds(languages.LANGS[l]); said[l] = dict(X.items)
    whole = [T.D.files['SOUND.PS2']]
    for l in LANGS:
        for n, d in said[l].items():
            if any(o.get(n) != d for o in said.values()): T.add(n, LANGS.index(l), [(0, 16, T.own(d[:16]) | 1 << 31), (16, len(d) - 16, T.place(d[16:], whole))], len(d))
    T.write(out); return T


if __name__ == '__main__':
    try: main(*sys.argv[1:])
    except (ps2_extras.Stop, OSError) as e: sys.exit('voices.py: %s' % e)
