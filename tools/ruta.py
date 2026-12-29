"""ruta.py: la RUTA ESPANOLA (docs/RUTA_ESPANOLA.md): una carrera sin bifurcaciones que empieza en MADRID DREAM. Hace
la A-3 por La Mancha (SEG68, ruta_mancha.py), Murcia (SEG69, ruta_murcia.py), la costa de Levante (SEG70, ruta_levante.py) Valencia (SEG71,
ruta_valencia.py), la Costa Dorada (SEG72, ruta_dorada.py) y Barcelona de noche (SEG73, ruta_barcelona.py), sus colisiones, las uniones (BK904, un tunel; BK905..BK909, al aire libre: ruta_union.py), la hora de cada etapa (ruta_luz.py), la meta (BK910) y el arbol 404 de CURSO.DAT. Lo llama madrid.py (main); una
etapa nueva: su modulo, una fila en ETAPAS y su cartel de tunel."""
import os, struct
import numpy as np
import ruta_traza as rt, ruta_tex, ruta_luz

ARBOL, SEG = 404, 68
BK_UNION, BK_META = 904, 910                                    # la union de la etapa k (desde 0, Madrid) con la siguiente es BK_UNION + k
ETAPAS = [(68, 'ruta_mancha', 'ruta_tex', rt.a3, b'MNCH'), (69, 'ruta_murcia', 'ruta_tex_mu', rt.mu, b'MURC'),
          (70, 'ruta_levante', 'ruta_tex_lv', rt.lv, b'LEVA'), (71, 'ruta_valencia', 'ruta_tex_va', rt.va, b'VALE'),
          (72, 'ruta_dorada', 'ruta_tex_do', rt.do, b'DORA'), (73, 'ruta_barcelona', 'ruta_tex_ba', rt.ba, b'BARC')]      # despues de Madrid: SEG, modulo, texturas, trazado, zona


def propias(e, tex='ruta_tex'):
    """las texturas de la ruta y las de MADRID DREAM que usan las curvas"""
    import importlib, madrid_tex as mt, madrid_tex2 as m2, ruta_tex_pz
    P = e.prop; P.update({q: (f(), li) for q, (f, li) in ruta_tex_pz.todas().items()}); T = m2.todas(); P['liso'] = mt.liso((214, 208, 196)), 0; P['arcen'] = ruta_tex.arcen(), 0
    for q in ('franjas', 'flechaI', 'flechaD'): P[q] = T[q][0](), 0
    for q, (f, li) in importlib.import_module(tex).todas().items(): P[q] = f(), li


def escribe(e, t, fn):
    import modelo
    m = modelo.Modelo(); m.mallas, m.verts, m.nv, m.texs, m.blob, m.nodos = e.mallas, e.verts, e.nv, e.texs, e.blob, e.nodos; m._comprimido = m._ajustadas = True
    if t is not None:
        import madrid
        m.ruta = madrid.ruta(t)
    return m


LEJANIA = {5: (800, 1600)}                                      # etapa: metros a los que dejan de dibujarse (casas y plantas, monumentos)
FOCAL = 1 / np.tan(np.radians(33) * .75)

def lejania(e, k):
    """desde la recta de entrada de Barcelona se ve la ciudad entera (60.000 vertices, 28 FPS): lo que mide menos de 130 m deja de
    dibujarse a partir de esa distancia (el escalon del motor es de una octava: entre una y dos veces), y detras siguen los telones"""
    if k not in LEJANIA: return
    comun, hito = LEJANIA[k]; telon = {e.tx.get(q) for q in ('manzanas', 'telon_bcn')}; son = {m[7] for m in e.mallas if m[1] in telon}
    for i, nd in enumerate(e.nodos):
        if i in son or not .1 < nd[1] < 130: continue
        nd[2] = min(nd[2], max(1, int(np.ceil(np.log2((comun if nd[2] < 12 else hito) / (nd[1] * FOCAL)))) + 1))


def etapa(D, sal, k=0):
    """una etapa propia de la ruta: ETAPAS[k]"""
    import importlib, madrid as md, grupos_nodos
    seg, mod, tex, traza = ETAPAS[k][:4]
    e = md.Escena(md.Puerto(D)); propias(e, tex); t = traza(); ruta_luz.cielo(e, k); M = importlib.import_module(mod); M.todo(e, t); md.valla(e, t); ruta_luz.etapa(e, t, k); e.cierra(); lejania(e, k); m = escribe(e, t, None); fn = os.path.join(sal, 'SEG%d.DAT' % seg); m.escribe(fn); grupos_nodos.aplica(fn)
    if os.environ.get('PVS', '1') != '0': md.visibilidad(fn, False)
    print('SEG%d: %d tiras, %d vertices, %d nodos, %d texturas (%d KB), %d KB' % (seg, len(m.mallas), m.nv, len(m.nodos), len(m.texs), len(m.blob) >> 10, os.path.getsize(fn) >> 10))


def meta(D, sal):
    """la meta de la ruta, en Barcelona y de noche (BK_META): la de NEWY sin su estatua (madrid.meta_base) entre las torres venecianas, con dos
    castells detras del publico y, al fondo, las letras, la fuente magica y el Palacio Nacional con sus haces de luz"""
    import madrid as md, ruta_barcelona as ba
    e = md.Escena(md.Puerto(D)); propias(e, 'ruta_tex_ba'); e.prop['bcn'] = importa('ruta_tex_do')['bcn'][0](), 1; m, k0 = md.meta_base(e); ruta_luz.sin_cielo(e); ruta_luz.cielo(e, len(ETAPAS) - 1); r = np.random.RandomState(8)
    def y(x, z): d = max(0.0, abs(x) - 30); return -.14 - .5 * min(1, d / 30) + 3 * np.clip((d - 80) / 160, 0, 1) ** 2 + 2 * np.clip((-z - 330) / 60, 0, 1) ** 2
    X = np.arange(-320, 321, 40.0); Z = np.arange(200, -651, -50.0)
    for i in range(len(X) - 1):
        for j0 in range(0, len(Z) - 1, 4):
            K = [(a, j) for j in range(j0, min(j0 + 5, len(Z))) for a in (i, i + 1)]; e.nodo(12); w = max(abs(X[i]), abs(X[i + 1])); u = 12 if w < 90 else 26; e.tira('baldosa' if w < 90 else 'cesped', [(X[a], y(X[a], Z[j]), Z[j]) for a, j in K], [(X[a] / u, Z[j] / u) for a, j in K], np.array([1, .99, .96]) * .97)
    q = [(-300, 190), (-270, 30), (-270, -140), (-270, -300), (-262, -450), (-190, -590), (0, -622), (190, -590), (262, -450), (270, -300), (270, -140), (270, 30), (300, 190)]
    for i in range(len(q) - 1): (a, b), (c, d) = q[i], q[i + 1]; e.nodo(12); [e.tira(tx, [(a, -4 + o, b) if k < 2 else (c, -4 + o, d) for k, o in enumerate((0, h, 0, h))], [(i * u, 0), (i * u, 1), ((i + 1) * u, 0), ((i + 1) * u, 1)], (1, 1, 1)) for tx, h, u in (('telon_sierra', 74, .29), ('manzanas', 52, .75))]
    for x in np.arange(-240, 241, 48.0):                        # las casas de los lados, detras de los arboles
        if abs(x) > 90: e.nodo(12); u = abs(x) / 131 % 1; [e.cuadro('manzanas', (x - 24, -4, z), (x + 24, -4, z), 44, (u, u + .25, 0, 1), (1, 1, 1)) for z in (-330 - abs(x) * .2,)]
    for sg in (-1, 1):
        for z in np.arange(200, -300, -50.0): e.nodo(12); u = (z / 173) % 1; e.cuadro('manzanas', *[(sg * 118, -4, z - 25 * k * sg) for k in (-1, 1)], 46, (u, u + .3, 0, 1), (1, 1, 1))
    for x in (-33, 33): z = -222; M = md.Marco((x, y(x, z), z), 0); e.nodo(11); e.caja('oro', M, -6, 6, -2, 4, -1, 2.4, 6, 6, techo='oro'); e.cuadro('castell', M.p(-5.5, 2.3, 0), M.p(5.5, 2.3, 0), 22, (0, 1, 0, 1), (1, 1, 1))
    for sg in (-1, 1): e.nodo(12); ba.veneciana(e, md.Marco((sg * 47, y(47, -285), -285), 0), .9)
    e.nodo(11); M = md.Marco((0, y(0, -326), -326), 0); e.cuadro('bcn', M.p(-24, 0, 0), M.p(24, 0, 0), 12, (0, 1, 0, 1), (1, 1, 1))
    ba.magica(e, md.Marco((0, y(0, -378), -378), 0)); ba.palacio(e, md.Marco((0, 24, -505), 0))
    for k, z in enumerate(np.arange(-10, -330, -15.0)):
        for sg in (-1, 1):
            x = sg * 41; e.nodo(8)
            if abs(z + 285) < 12: continue
            if k % 2: e.cruz('palmera', np.array([x, y(x, z) - .2, z]), 7, 14 + r.uniform(-1, 1), 1, r.uniform(0, 1.5))
            elif abs(z + 222) > 14: e.cruz('farola', np.array([x, y(x, z), z]), 2.1, 8.4, 1, 0); e.nodo(8); e.cruz('halo', np.array([x, y(x, z) + 4.8, z]), 5, 5, 1, 0, uno=True)
    ruta_luz.meta(e); fn = os.path.join(sal, 'BK%d.DAT' % BK_META); md.meta_cierra(e, m, k0, fn)


def importa(tex): import importlib; return importlib.import_module(tex).todas()


def arbol(regs, r, u, ue):
    """el arbol ARBOL: MADRID DREAM de dia (nivel 0) y, seguidas, las ETAPAS. regs: los de madrid.curso; u, ue: el eje del tunel
    de Madrid y su final; las demas uniones, al aire libre, son de ruta_union.py"""
    import madrid as md, ruta_union as ru
    cast = next(q[j:j + r] for q in regs.values() for j in range(0, len(q), r) if q[j:j + 4] == b'CAST')
    con = regs[md.ARBOL + 2][15 * r:16 * r]; q = bytearray(con); q[5:8] = struct.pack('<Bbb', 0, 1, 1); struct.pack_into('<h', q, md.Q_BK, BK_UNION); o = [bytes(q)]
    for k, (seg, _m, _x, traza, zona) in enumerate(ETAPAS, 1):
        ult = k == len(ETAPAS); t = traza(); a = bytearray(regs[md.ARBOL] if ult else con); h = -1 if ult else k + 1; struct.pack_into('<4sBBbb4f', a, 0, zona, seg, k, h, h, *t.p(t.largo), t.rumbo(t.largo)); struct.pack_into('<f', a, 56, t.largo / round(t.largo / 7.96)); struct.pack_into('<h', a, md.Q_BK, BK_META if ult else BK_UNION + k)
        if not ult: w = ru.traza(k + 1); struct.pack_into('<8f', a, 24, *([*w.p(w.largo), w.rumbo(w.largo)] * 2)); a[md.Q_BK + 2] = ru.COL + k
        ruta_luz.registro(a, k - 1, con, cast, ult); o.append(bytes(a))
    return b''.join(o)


TRAFICO = [([(0, 5, 14), (900, 6, 13), (2600, 5, 14), (4200, 6, 13), (5600, 4, 17)],                          # la A-3
            [(8, 1, 9, 1), (360, 4, 0x25, 0), (820, 1, 8, 1), (1420, 0, 0x25, 0), (1980, 4, 9, 1), (2500, 1, 0x25, 0), (3150, 4, 8, 1), (3700, 0, 9, 1), (4250, 1, 0x25, 0), (4800, 4, 8, 1), (5300, 1, 9, 1)]),
           ([(0, 5, 14), (1200, 5, 15), (3150, 6, 13), (3700, 5, 15), (4650, 6, 13), (5400, 4, 17)],          # Murcia
            [(8, 4, 8, 1), (420, 1, 0x25, 0), (900, 4, 9, 1), (1340, 1, 0x25, 0), (1900, 0, 8, 1), (2450, 4, 0x25, 0), (3180, 1, 9, 1), (3500, 4, 0x25, 0), (4150, 1, 8, 1), (4650, 0, 0x25, 0), (5250, 4, 9, 1)]),
           ([(0, 5, 14), (1300, 5, 15), (2650, 6, 13), (4300, 5, 14), (5600, 4, 17)],                          # la costa de Levante
            [(8, 1, 9, 1), (450, 4, 8, 1), (980, 1, 0x25, 0), (1500, 4, 9, 1), (2050, 0, 8, 1), (2600, 1, 0x25, 0), (3150, 4, 9, 1), (3700, 1, 8, 1), (4250, 4, 0x25, 0), (4800, 0, 9, 1), (5350, 1, 8, 1)]),
           ([(0, 5, 14), (1900, 5, 15), (4450, 6, 13), (5200, 5, 14), (5800, 4, 17)],                          # Valencia
            [(8, 4, 8, 1), (430, 1, 9, 1), (960, 4, 0x25, 0), (1480, 1, 8, 1), (2030, 0, 0x25, 0), (2600, 4, 9, 1), (3200, 1, 0x25, 0), (3780, 4, 8, 1), (4400, 1, 9, 1), (5000, 0, 0x25, 0), (5550, 4, 8, 1)]),
           ([(0, 5, 14), (1300, 5, 15), (2700, 6, 13), (3700, 5, 14), (5000, 5, 13), (5800, 4, 17)],                          # la Costa Dorada
            [(8, 1, 9, 1), (440, 4, 0x25, 0), (980, 1, 8, 1), (1520, 0, 9, 1), (2060, 4, 0x25, 0), (2660, 1, 8, 1), (3200, 4, 9, 1), (3760, 1, 0x25, 0), (4320, 0, 8, 1), (4900, 4, 9, 1), (5480, 1, 0x25, 0)]),
           ([(0, 5, 14), (1180, 5, 15), (2440, 6, 13), (3200, 5, 15), (4600, 5, 14), (5800, 4, 17)],          # Barcelona
            [(8, 4, 8, 1), (430, 1, 9, 1), (960, 0, 0x25, 0), (1480, 4, 8, 1), (2030, 1, 0x25, 0), (2600, 4, 9, 1), (3200, 0, 8, 1), (3780, 1, 0x25, 0), (4400, 4, 9, 1), (5000, 1, 8, 1), (5550, 4, 0x25, 0)])]


def trafico(ny):
    """las apariciones de trafico de las ETAPAS, una tabla tras otra (madrid.trafico)"""
    import madrid as md
    return b''.join(md.trafico(ny, x[3]().largo, *f) for x, f in zip(ETAPAS, TRAFICO))


def colision(sal):
    import madrid as md
    for seg, _m, _x, traza, _z in ETAPAS: t = traza(); P = t.p(np.arange(0, t.largo, 8.0)); md.colision(t, os.path.join(sal, 'COL%d.DAT' % seg), *(max(0, int(np.ceil((-3072 + 120 - P[i].min()) / 24))) for i in (2, 0)))
