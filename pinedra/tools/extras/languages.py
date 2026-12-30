"""languages.py PROGRAM PS2.iso OUT [en fr de it es]: LANG_EN.DAT, LANG_FR.DAT, LANG_DE.DAT, LANG_IT.DAT and LANG_ES.DAT, the disc's
files that carry texts or voices as each language of the player's own PS2 disc has them, for the game's Options to choose from.
PROGRAM: the folder "programa" of ArkRetro's converter, whose own Python has to run this (programa/python/python.exe
languages.py ...). The converter is only read: a copy of its tools, with the few lines below changed, does the work"""
import concurrent.futures, os, shutil, struct, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ps2_extras

LANGS = {'en': 'ENGLISHC', 'fr': 'FRENCH', 'de': 'GERMAN', 'it': 'ITALIAN', 'es': 'SPANISH'}
STEPS = ('sp PV', 'menu PV', 'hud PV PV', 'infarto', 'camp', 'sonido --idioma SPANISH', 'modo_video PV', 'fin PV', 'hud --c2c', 'c2c', 'salon', 'tablero')
# In English the voices are in one folder a mode and a girl (the table at 0x3527a0): each step takes a pack from the first that has it.
# OUTRUN2 SP's own, those of the arcade, are other files, of the steps SP_STEPS again
FOLDERS = {'sonido': 'ENGLISHJ ENGLISHC ENGLISHH', None: 'ENGLISHC ENGLISHH ENGLISHJ SPHAM SPRACE', 'SP': 'SPRACE SPHAM ENGLISHJ ENGLISHC ENGLISHH'}
SP_STEPS = ('infarto', 'sonido --idioma SPANISH'); SP_FILES = {'VOCES': 'VOCESS', 'VOCESH': 'VOCESHS', 'VOCESHC': 'VOCESHCS'}
FILES = '''C2C C2CH1 C2CH6 C2CHUD CAMP CAMPHUD CARGASP0 CARGASP1 CARGASP2 CARGASP3 FIN FINC2C GOALT GOVER GOVSP HAHUD HAOBJ HUD INFARTOX MENU
NOMTX RANKSP RUTASP SALON SPFE TABLERO VOCES VOCESC VOCESH VOCESHC VOCESM'''.split()
# The converter knows Spanish, and English but for the voices. Its text, instead
EDITS = {
    'conv_hud.py': [("letra = {'en': 'e', 'es': 's'}.get(", "letra = {'en': 'e', 'fr': 'f', 'de': 'g', 'it': 'i', 'es': 's'}.get(")],
    'conv_menu.py': [("IDIOMAS = {'en': (0, 'e'), 'es': (4, 's')}", "IDIOMAS = {'en': (0, 'e'), 'fr': (1, 'f'), 'de': (2, 'g'), 'it': (3, 'i'), 'es': (4, 's')}"),
                     # the languages' names, and every letter
                     ("TEXTOS_PAUSA + TEXTOS_GUARDAR if i not in TEXTOS]", "TEXTOS_PAUSA + TEXTOS_GUARDAR + [13, 14, 15, 16, 17] if i not in TEXTOS]"), ("usados = set(TECLADO.encode())", "usados = set(range(33, 127))")],
    'conv_infarto.py': [("\nIDIOMA = 4 ", "\nIDIOMA = ('en', 'fr', 'de', 'it', 'es').index(os.environ['OR2_IDIOMA']) "), ("off_d + len(blob)) + b'SPANISH\\0')", "off_d + len(blob)) + cs.MARCA.encode().ljust(8, b'\\0'))")],
    'conv_sonido.py': [("\ndef fichero_paquete(iso, paquete, nombre):\n", """
MARCA = %r[os.environ['OR2_IDIOMA']]
CARPETAS = os.environ['OR2_BANCOS'].split()


def fichero_paquete(iso, paquete, nombre):
    if nombre.startswith('\\\\SPANISH\\\\'):
        hay = {hh for hh, o, s in iso.paquete(paquete)}
        nombre = next((n for n in ('\\\\' + d + nombre[8:] for d in CARPETAS) if hash_nombre(n) in hay), nombre)
""" % LANGS), ("idioma.encode()[:8].ljust(8, b'\\0'))", "MARCA.encode().ljust(8, b'\\0'))")]}


def converter(program, to):
    shutil.copytree(os.path.join(program, 'tools'), to, ignore=shutil.ignore_patterns('__pycache__'))
    for name, edits in EDITS.items():
        p = os.path.join(to, name); s = open(p, 'rb').read(); crlf = b'\r\n' in s; s = s.replace(b'\r\n', b'\n')
        for a, b in edits:
            if s.count(a.encode()) != 1: raise ps2_extras.Stop('this converter is another version: %s' % name)
            s = s.replace(a.encode(), b.encode())
        open(p, 'wb').write(s.replace(b'\n', b'\r\n') if crlf else s)


def step(program, iso, work, lang, k, sp=False):
    name, *args = (SP_STEPS if sp else STEPS)[k].split(); to = os.path.join(work, lang, ('sp%d' if sp else '%d') % k); seen = os.path.join(work, lang, 'seen'); cache = os.path.join(work, lang, 'cache')
    for d in (to, seen, cache): os.makedirs(d, exist_ok=True)
    env = dict(os.environ, OR2_ISO=iso, OR2_IDIOMA=lang, OR2_BANCOS=FOLDERS['SP' if sp else name if name in FOLDERS else None] if lang == 'en' else LANGS[lang], OR2_CACHE=cache, OR2_NATIVO=os.path.join(program, 'nativo'), TOOLS=os.path.join(work, 'tools'), PYTHONHASHSEED='0', PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1',
               OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1')
    r = subprocess.run([sys.executable, os.path.join(work, 'tools', 'conv_%s.py' % name), iso, to] + [seen if a == 'PV' else a for a in args], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       creationflags=getattr(subprocess, 'BELOW_NORMAL_PRIORITY_CLASS', 0))
    if r.returncode: raise ps2_extras.Stop('%s, conv_%s.py: %s' % (lang, name, r.stdout.decode('utf-8', 'replace').strip().split('\n')[-1]))
    print(lang, name, flush=True)


def spoken(iso, lang):
    """what of EXTRAS.DAT depends on the language: the grades, the end of a set of races and the voices"""
    X = ps2_extras.Extras(iso); X.sounds(lang); X.grades(lang); X.results(lang); X.prize(lang); return dict(X.items)


def main(program, iso, out, *langs):
    program, iso, out = map(os.path.abspath, (program, iso, out)); langs = langs or tuple(LANGS); os.makedirs(out, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='languages_', dir=out) as work:
        converter(program, os.path.join(work, 'tools'))
        with concurrent.futures.ThreadPoolExecutor(max(1, (os.cpu_count() or 2) * 3 // 4)) as pool:
            for r in [pool.submit(step, program, iso, work, l, k) for l in langs for k in range(len(STEPS))] + [pool.submit(step, program, iso, work, 'en', k, True) for k in range(len(SP_STEPS)) if 'en' in langs]: r.result()
        said = {l: spoken(iso, LANGS[l]) for l in LANGS}
        for l in langs:                                         # what is not the same in every language: EXTRAS.DAT may be in any of them
            X = ps2_extras.Extras(iso); X.items = [(n, d) for n, d in said[l].items() if any(o.get(n) != d for o in said.values())]; found = {}
            for k in range(len(STEPS)):
                d = os.path.join(work, l, str(k)); found.update((f[:-4], os.path.join(d, f)) for f in os.listdir(d) if f.endswith('.DAT'))
            for n in FILES: X.put('X' + n, open(found[n], 'rb').read())
            for k in range(len(SP_STEPS)) if l == 'en' else ():
                d = os.path.join(work, l, 'sp%d' % k)
                for n, own in SP_FILES.items():
                    if os.path.exists(os.path.join(d, n + '.DAT')): X.put('X' + own, open(os.path.join(d, n + '.DAT'), 'rb').read())
            name = os.path.join(out, 'LANG_%s.DAT' % l.upper()); print('%s: %d things, %d bytes' % (name, len(X.items), X.write(name)), flush=True)


if __name__ == '__main__':
    try: main(*sys.argv[1:])
    except (ps2_extras.Stop, OSError) as e: sys.exit('languages.py: %s' % e)
