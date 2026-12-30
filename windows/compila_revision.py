#!/usr/bin/env python3
"""compila_revision.py [disc.gdi] [carpeta] [--sin-zip] [--parte MB] [--iso ISO de PS2]: la entrega completa de una revision de la clasica, en el PC del
usuario y desde su propio disco (COMPILA_REVISION.bat). Actualiza el ultimo disco que funciona (el que se le da; si no, el ultimo que
hizo este programa; si no, lo pide): sus mismos datos con el motor y el arranque de esta revision (tools/gdi.py); comprueba la imagen y deja en <carpeta>/Outrun_DC_Clasica_X.X.XX/ el disc.gdi, sus tres
pistas, SHA256.txt, LEEME.txt y CAMBIOS.txt, y al lado Outrun_DC_Clasica_X.X.XX.zip (en partes .001, .002... si pasa de --parte MB, 400).
Vale un disco de la 3.9.18 o posterior; lo nuevo de la 3.9.28 (corazones, frases y letrero del rival) se hace con los datos del
propio disco (tools/reacciones.py), menos dos gestos de la copiloto que solo salen de la ISO (--iso). En los de antes de la 3.9.19 avisa de los edificios (esos
solo se rehacen desde la ISO, OutRun2DC.bat). No admite un disco de RetroCars: son dos productos. Nunca toca el disco de entrada ni sobrescribe una entrega anterior (la siguiente es Outrun_DC_Clasica_X.X.XX_R2). Todo se queda en el PC."""
import hashlib, io, os, re, shutil, struct, sys, tempfile, time, zipfile

AQUI = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.dirname(AQUI)
TOOLS = next((x for x in (os.path.join(AQUI, 'tools'), os.path.join(BASE, 'tools')) if os.path.isdir(x)), AQUI)
sys.path[:0] = [AQUI, TOOLS]
NO_COPIA = {'1ST_READ.BIN', '0.0'}                              # el programa (va el del paquete) y el relleno del disco
RETROCARS = {'MUS67.ADP', 'BARIE.DAT'}                          # solo estan en los discos de RetroCars
PIDE = {'CURSO.DAT', 'SEGS.PAK', 'MENU.DAT', 'COCHES.DAT', 'LAMPARAS.DAT', 'COCHE00.DAT', 'COCHE08.DAT'}
PISTAS = ('disc.gdi', 'track01.iso', 'track02.raw', 'track03.iso')
FALLO = 'ERROR: %s'


def revision():
    """la revision del paquete, de la primera linea de INSTRUCCIONES.txt"""
    for f in (os.path.join(BASE, 'INSTRUCCIONES.txt'), os.path.join(AQUI, 'INSTRUCCIONES.txt')):
        if os.path.isfile(f):
            with open(f, encoding='utf-8', errors='replace') as h: m = re.search(r'Rev (\d+(?:\.\d+)+)', h.readline())
            if m: return m[1]
    raise SystemExit(FALLO % 'no se sabe que revision es (falta INSTRUCCIONES.txt)')


def recuerdo():
    return os.path.join(BASE, 'ultimo_disco.txt')


def ultimo():
    """el ultimo disc.gdi que hizo este programa, si sigue ahi"""
    try:
        with open(recuerdo(), encoding='utf-8') as f: g = f.read().strip()
    except OSError: return None
    return g if g and os.path.isfile(g) else None


def lee_gdi(g):
    """[(lba, tipo, sector, ruta)] de un disc.gdi, o un error claro"""
    with open(g, encoding='ascii', errors='replace') as f: L = [x.split() for x in f.read().splitlines() if x.strip()]
    if not L or not L[0][0].isdigit() or int(L[0][0]) != len(L) - 1: raise SystemExit(FALLO % ('%s no es un GDI correcto' % g))
    s = []
    for x in L[1:]:
        if len(x) < 6: raise SystemExit(FALLO % ('%s: linea incompleta' % g))
        n = ' '.join(x[4:-1]).strip('"'); r = os.path.join(os.path.dirname(g), n)
        if os.path.basename(n) != n: raise SystemExit(FALLO % ('%s: la pista %s esta fuera de su carpeta' % (g, n)))
        if not os.path.isfile(r): raise SystemExit(FALLO % ('falta la pista %s' % r))
        s.append((int(x[1]), int(x[2]), int(x[3]), r))
    return s


def comprueba_imagen(g, motor, ip):
    """la imagen es la de esta revision: tres pistas de sectores enteros, el IP.BIN al principio de la LBA 45000 y el motor dentro"""
    P = lee_gdi(g)
    if len(P) != 3 or P[2][0] != 45000: raise SystemExit(FALLO % 'la imagen no tiene las tres pistas de un GD-ROM')
    for lba, _, sec, r in P:
        if os.path.getsize(r) == 0 or os.path.getsize(r) % sec: raise SystemExit(FALLO % ('%s no tiene sectores enteros' % r))
    fin = P[2][0] + os.path.getsize(P[2][3]) // P[2][2]
    if fin > 549150: raise SystemExit(FALLO % 'la imagen no cabe en un GD-ROM')
    if P[2][2] != 2048: raise SystemExit(FALLO % 'la pista 3 no es de 2048 bytes por sector')
    with open(P[2][3], 'rb') as f:
        if f.read(len(ip)) != ip: raise SystemExit(FALLO % 'el arranque (IP.BIN) no es el de esta revision')
        import mmap
        with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
            k = m.find(motor[:4096])                            # (el motor puede estar repetido por su principio: se mira entero)
            while k >= 0 and m[k:k + len(motor)] != motor: k = m.find(motor[:4096], k + 1)
    if k < 0: raise SystemExit(FALLO % 'el motor del disco (1ST_READ.BIN) no es el de esta revision')


def sha256(r):
    h = hashlib.sha256()
    with open(r, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


class Partes(io.RawIOBase):
    """escritura seguida en base.001, base.002... de tam bytes"""
    def __init__(self, base, tam): self.base, self.tam, self.n, self.f, self.q, self.r = base, tam, 0, None, 0, []
    def writable(self): return True
    def write(self, b):
        b = memoryview(b).cast('B'); t = len(b)
        while len(b):
            if not self.q:
                if self.f: self.f.close()
                self.n += 1; self.r.append('%s.%03d' % (self.base, self.n)); self.f = open(self.r[-1], 'wb'); self.q = self.tam
            c = min(self.q, len(b)); self.f.write(b[:c]); self.q -= c; b = b[c:]
        return t
    def close(self):
        if self.f: self.f.close(); self.f = None
        super().close()


class Union(io.RawIOBase):
    """las partes leidas como un solo fichero (para comprobar el zip sin unirlo)"""
    def __init__(self, L):
        self.F = [open(x, 'rb') for x in L]; self.T = [os.path.getsize(x) for x in L]; self.p = 0
    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.p
    def seek(self, o, w=0): self.p = o if w == 0 else self.p + o if w == 1 else sum(self.T) + o; return self.p
    def readinto(self, b):
        k, q = 0, self.p
        while k < len(self.T) and q >= self.T[k]: q -= self.T[k]; k += 1
        if k == len(self.T): return 0
        self.F[k].seek(q); n = self.F[k].readinto(memoryview(b)[:self.T[k] - q]); self.p += n; return n
    def close(self):
        for f in self.F: f.close()
        super().close()


def empaqueta(car, zipn, parte):
    """car en zipn (.zip, o .zip.001... si pasa de parte bytes); lo relee entero (CRC). Devuelve los ficheros hechos"""
    nom = os.path.basename(car); P = Partes(zipn, parte)
    with zipfile.ZipFile(P, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for f in sorted(os.listdir(car)): z.write(os.path.join(car, f), '%s/%s' % (nom, f))
    P.close(); U = Union(P.r)
    try:
        with zipfile.ZipFile(io.BufferedReader(U, 1 << 20)) as z: mal = z.testzip()
    finally: U.close()
    if mal: raise SystemExit(FALLO % ('el zip ha salido mal: %s' % mal))
    if len(P.r) > 1: return P.r
    os.replace(P.r[0], zipn); return [zipn]


def libre(base, nom):
    """el primer nombre sin usar: nom, nom_R2, nom_R3..."""
    k, n = 1, nom
    while any(os.path.exists(os.path.join(base, n + x)) for x in ('', '.zip', '.zip.001')): k += 1; n = '%s_R%d' % (nom, k)
    return n


def leeme(rev):
    t = ['OUTRUN DC CLASICA, Rev %s (OutRun 2006 Coast 2 Coast para Dreamcast)' % rev, '', 'disc.gdi, track01.iso, track02.raw y track03.iso son el disco.',
         '- Flycast: abre disc.gdi.', '- GDEMU: copia los cuatro ficheros a una carpeta numerada de la tarjeta SD.', '',
         'Comprobar la copia (PowerShell): Get-FileHash track03.iso   y compara con SHA256.txt.',
         '',
         'Comprobado al hacerlo: pistas enteras, arranque y motor de esta revision, y los datos iguales a los de tu disco. No se ha probado en una consola.', '',
         'Uso personal. El disco lleva datos de tu juego: no lo compartas.']
    return '\r\n'.join(t) + '\r\n'


def elige():
    import outrun2dc as o
    r = o.powershell(o.DIALOGO + """$d = New-Object System.Windows.Forms.OpenFileDialog
$d.Title = 'Elige el disc.gdi de tu OutRun clasico de Dreamcast (3.9.18 o posterior)'
$d.Filter = 'Disco de Dreamcast (*.gdi)|*.gdi'
if ($d.ShowDialog($f) -eq 'OK') { Write-Output $d.FileName }""")
    return r or o.pregunta('Ruta de tu disc.gdi: ')


def indice(g):
    """(pista, LBA, bytes por sector, {nombre: (LBA, bytes)}) de los datos del disco (ISO 9660, todo en la raiz)"""
    P = [p for p in lee_gdi(g) if p[1] == 4 and p[0] >= 45000]
    if not P or P[0][2] not in (2048, 2352): raise SystemExit(FALLO % ('%s no tiene la pista de datos de un GD-ROM' % g))
    base, _, tam, r = P[0]
    with open(r, 'rb') as f:
        v = lee(f, base, tam, base + 16, 2048)
        if v[1:6] != b'CD001': raise SystemExit(FALLO % ('%s no es un disco de datos' % r))
        d = lee(f, base, tam, *struct.unpack('<I4xI', v[158:170])); i = 0; F = {}
    while i < len(d):
        n = d[i]
        if not n: i = (i // 2048 + 1) * 2048; continue
        x = d[i:i + n]; i += n; nom = x[33:33 + x[32]]
        if nom not in (b'\0', b'\1') and not x[25] & 2: F[nom.decode('latin1').split(';')[0].upper()] = struct.unpack('<I4xI', x[2:14])
    return r, base, tam, F


def lee(f, base, tam, lba, n):
    """n bytes desde la LBA lba"""
    f.seek((lba - base) * tam)
    if tam == 2048: b = f.read(n)
    else: b = b''.join(f.read(tam)[16:2064] for _ in range(-(-n // 2048)))[:n]
    if len(b) != n: raise SystemExit(FALLO % 'la pista de datos esta cortada')
    return b


def admite(F):
    """el disco es de la clasica y tiene lo que lee este motor"""
    if RETROCARS & set(F): raise SystemExit(FALLO % 'ese disco es de RetroCars: usa el programa de RetroCars. Aqui va uno de la clasica')
    falta = sorted(PIDE - set(F))
    if falta: raise SystemExit(FALLO % ('ese disco no es de la clasica (le falta %s)' % ', '.join(falta)))


def saca(g, D):
    """los datos del disco a la carpeta D"""
    r, base, tam, F = indice(g); admite(F)
    with open(r, 'rb') as f:
        for nom, (lba, n) in F.items():
            if nom in NO_COPIA: continue
            with open(os.path.join(D, nom), 'wb') as o:
                for k in range(0, n, 1 << 22): o.write(lee(f, base, tam, lba + k // 2048, min(1 << 22, n - k)))
    with open(os.path.join(D, 'LAMPARAS.DAT'), 'rb') as f:
        if f.read(4) != b'LMP2': raise SystemExit(FALLO % 'ese disco es anterior a la 3.9.18: hay que rehacerlo desde la ISO (OutRun2DC.bat)')
    print('  %d ficheros de tu disco (%.0f MB)' % (len(F) - len(NO_COPIA & set(F)), sum(n for x, (_, n) in F.items() if x not in NO_COPIA) / 1048576), flush=True)


def edificios_pendientes(D):
    """True si PALM (SEG00) aun no lleva el arreglo de los edificios de cerca de la 3.9.19 (tools/edificios.py)"""
    import edificios, pak_union
    b = pak_union.lee(os.path.join(D, 'SEG00.DAT'))
    if b[:4] == b'PAKD': b = pak_union.recompone(b, pak_union.mapa(os.path.join(D, 'SEGS.PAK')))
    return edificios.entorno(b)[0] is not None


def comprueba_datos(g, D):
    """los ficheros de la imagen nueva son los de D, byte a byte"""
    r, base, tam, F = indice(g); L = set(os.listdir(D))
    if set(F) - NO_COPIA != L: raise SystemExit(FALLO % 'en la imagen faltan o sobran ficheros')
    with open(r, 'rb') as f:
        for nom in L:
            lba, n = F[nom]
            with open(os.path.join(D, nom), 'rb') as h:
                for k in range(0, n, 1 << 22):
                    if lee(f, base, tam, lba + k // 2048, min(1 << 22, n - k)) != h.read(1 << 22): raise SystemExit(FALLO % ('%s no ha quedado bien en la imagen' % nom))
                if h.read(1): raise SystemExit(FALLO % ('%s ha quedado cortado en la imagen' % nom))


def main(a=None):
    a = list(sys.argv[1:] if a is None else a); pos = []; parte = 400; iso = None; hazzip = True; t0 = time.time()
    while a:
        x = a.pop(0)
        if x == '--sin-zip': hazzip = False
        elif x == '--parte': parte = int(a.pop(0))
        elif x == '--iso': iso = os.path.abspath(a.pop(0))
        else: pos.append(x)
    rev = revision(); print('Outrun DC Clasica Rev %s: compila esta revision' % rev, flush=True)
    g = pos[0] if pos else ultimo()
    if g and not pos: print('Desde el ultimo disco que hizo este programa: %s' % g, flush=True)
    g = os.path.abspath(g or elige()); lee_gdi(g)
    base = os.path.abspath(pos[1]) if len(pos) > 1 else os.path.join(BASE, 'entregas')
    os.makedirs(base, exist_ok=True)
    tam = sum(os.path.getsize(p[3]) for p in lee_gdi(g)); pide = 4 * tam if hazzip else 3 * tam
    if shutil.disk_usage(base).free < pide: raise SystemExit(FALLO % ('hacen falta %.1f GB libres en %s' % (pide / 1e9, base)))
    with open(os.path.join(AQUI, 'dc', '1ST_READ.BIN'), 'rb') as f: motor = f.read()
    with open(os.path.join(AQUI, 'dc', 'IP.BIN'), 'rb') as f: ip = f.read()
    tmp = tempfile.mkdtemp(prefix='haciendo_', dir=base)
    try:
        import gdi
        D = os.path.join(tmp, 'datos'); hecho = os.path.join(tmp, 'disco'); os.makedirs(D)
        print('== los datos de %s' % g, flush=True); saca(g, D)
        import reacciones
        if reacciones.hace(D, iso):
            print('AVISO: la copiloto no hara dos gestos de las bifurcaciones: salen de la ISO de PS2 (opcion --iso, o un disco ya hecho con ellos).', flush=True)
        import radio
        if os.path.isfile(radio.PNG): radio.hace(os.path.join(D, 'RADIO.DAT'))
        elif not os.path.isfile(os.path.join(D, 'RADIO.DAT')): print('AVISO: falta programa/tools/radio/radio.png: la carrera sale sin el dibujo de la radio.', flush=True)
        if not gdi.pon_caratula(os.path.join(AQUI, 'caratula', gdi.CARATULA), D) and not os.path.isfile(os.path.join(D, gdi.CARATULA)):
            print('AVISO: falta programa/caratula/0GDTEX.PVR: el disco sale sin caratula en el menu de GDEMU.', flush=True)
        if edificios_pendientes(D):
            print('AVISO: ese disco es anterior a la 3.9.19: en algunas etapas los edificios de cerca siguen con menos detalle.')
            print('       Ese arreglo sale de la ISO (OutRun2DC.bat). Todo lo demas queda como en esta revision.', flush=True)
        print('== el disco, con el motor de esta revision', flush=True)
        gdi.escribe(hecho, os.path.join(AQUI, 'dc', '1ST_READ.BIN'), os.path.join(AQUI, 'dc', 'IP.BIN'), D, volumen='OUTRUN_DC')
        print('== comprobando la imagen', flush=True)
        comprueba_imagen(os.path.join(hecho, 'disc.gdi'), motor, ip); comprueba_datos(os.path.join(hecho, 'disc.gdi'), D)
        nom = libre(base, 'Outrun_DC_Clasica_%s' % rev); car = os.path.join(base, nom); listo = os.path.join(tmp, nom); os.makedirs(listo)
        for f in PISTAS: os.replace(os.path.join(hecho, f), os.path.join(listo, f))
        with open(os.path.join(listo, 'SHA256.txt'), 'w', encoding='ascii', newline='') as f:
            for x in PISTAS: f.write('%s  %s\r\n' % (sha256(os.path.join(listo, x)), x))
        with open(os.path.join(listo, 'LEEME.txt'), 'w', encoding='utf-8', newline='') as f: f.write(leeme(rev))
        c = os.path.join(AQUI, 'CAMBIOS.txt')
        if os.path.isfile(c): shutil.copyfile(c, os.path.join(listo, 'CAMBIOS.txt'))
        os.replace(listo, car)
    finally: shutil.rmtree(tmp, ignore_errors=True)
    try:
        with open(recuerdo(), 'w', encoding='utf-8') as f: f.write(os.path.join(car, 'disc.gdi'))
    except OSError: pass
    z = []
    if hazzip:
        print('== %s.zip (partes de %d MB)' % (nom, parte), flush=True); z = empaqueta(car, car + '.zip', parte * 1000 * 1000)
    print('\nENTREGA LISTA en %.0f s\n  %s' % (time.time() - t0, car))
    for x in z: print('  %s (%.0f MB)' % (x, os.path.getsize(x) / 1e6))
    if len(z) > 1: print('  (abre la parte .001 con 7-Zip)')


if __name__ == '__main__': main()
