"""ruta.py: la RUTA ESPANOLA (docs/RUTA_ESPANOLA.md): una carrera sin bifurcaciones que empieza en MADRID DREAM. Hace, por ahora,
la A-3 por La Mancha (SEG68 / COL68, ruta_mancha.py) y Murcia (SEG69 / COL69, ruta_murcia.py), sus uniones (BK904 y BK905), la meta (BK906)
y el arbol 404 de CURSO.DAT. Lo llama madrid.py (main); una etapa nueva: su modulo, una fila en ETAPAS y su union."""
import os, struct
import numpy as np
import ruta_traza as rt, ruta_tex

ARBOL, SEG = 404, 68
BK_UNION, BK_META = 904, 906                                    # la union de la etapa k (desde 0, Madrid) con la siguiente es BK_UNION + k
ETAPAS = [(68, 'ruta_mancha', 'ruta_tex', rt.a3, b'MNCH'), (69, 'ruta_murcia', 'ruta_tex_mu', rt.mu, b'MURC')]      # despues de Madrid: SEG, modulo, texturas, trazado, zona


def propias(e, tex='ruta_tex'):
    """las texturas de la ruta y las de MADRID DREAM que usan las curvas"""
    import importlib, madrid_tex as mt, madrid_tex2 as m2
    P = e.prop; T = m2.todas(); P['liso'] = mt.liso((214, 208, 196)), 0
    for q in ('franjas', 'flechaI', 'flechaD'): P[q] = T[q][0](), 0
    for q, (f, li) in importlib.import_module(tex).todas().items(): P[q] = f(), li


def escribe(e, t, fn):
    import modelo
    m = modelo.Modelo(); m.mallas, m.verts, m.nv, m.texs, m.blob, m.nodos = e.mallas, e.verts, e.nv, e.texs, e.blob, e.nodos; m._comprimido = m._ajustadas = True
    if t is not None:
        import madrid
        m.ruta = madrid.ruta(t)
    return m


def tarde(e):
    """el cielo de la tarde manchega: el del port, dorado hacia el horizonte"""
    for x, v in zip(e.mallas, e.verts):
        if x[7] not in (-256, -257): continue
        c = v['c']; f = (.62 * np.exp(-np.maximum(v['y'], 0) / 260.0))[:, None]; g = np.stack([c >> 16 & 255, c >> 8 & 255, c & 255], 1); g = np.clip(g * (1 - f) + np.array([255, 224, 168]) * f, 0, 255).astype(np.uint32); v['c'] = (c & 0xff000000) | g[:, 0] << 16 | g[:, 1] << 8 | g[:, 2]


def etapa(D, sal, k=0):
    """una etapa propia de la ruta: ETAPAS[k]"""
    import importlib, madrid as md, grupos_nodos
    seg, mod, tex, traza = ETAPAS[k][:4]
    e = md.Escena(md.Puerto(D)); propias(e, tex); t = traza(); md.cielo(e); tarde(e); importlib.import_module(mod).todo(e, t); md.valla(e, t); e.cierra(); m = escribe(e, t, None); fn = os.path.join(sal, 'SEG%d.DAT' % seg); m.escribe(fn); grupos_nodos.aplica(fn)
    if os.environ.get('PVS', '1') != '0': md.visibilidad(fn, False)
    print('SEG%d: %d tiras, %d vertices, %d nodos, %d texturas (%d KB), %d KB' % (seg, len(m.mallas), m.nv, len(m.nodos), len(m.texs), len(m.blob) >> 10, os.path.getsize(fn) >> 10))


def meta(D, sal):
    """BK906.DAT: la meta provisional, a la salida de Murcia: la de NEWY sin su estatua (madrid.meta_base) entre naranjos y palmeras, con
    barracas a los lados, la torre de la catedral y Monteagudo al fondo"""
    import madrid as md, ruta_murcia as mu
    e = md.Escena(md.Puerto(D)); propias(e, 'ruta_tex_mu'); m, k0 = md.meta_base(e); tarde(e); r = np.random.RandomState(8)
    def y(x, z): d = max(0.0, abs(x) - 30); return -.14 - .5 * min(1, d / 30) + 8 * np.clip((d - 80) / 160, 0, 1) ** 2 + 10 * np.clip((-z - 300) / 160, 0, 1) ** 2
    T = ('huertoN', 'lechugas', 'huertoL', 'pimientos', 'huertoN', 'huertoL'); X = np.arange(-260, 261, 40.0); Z = np.arange(20, -521, -45.0)
    for i in range(len(X) - 1):
        for j0 in range(0, len(Z) - 1, 4):
            K = [(a, j) for j in range(j0, min(j0 + 5, len(Z))) for a in (i, i + 1)]; e.nodo(12); w = max(abs(X[i]), abs(X[i + 1])); u = 24 if w < 50 else 14; e.tira('cuneta' if w < 50 else T[(i // 2 * 3 + j0 // 4) % 6], [(X[a], y(X[a], Z[j]), Z[j]) for a, j in K], [(X[a] / u, Z[j] / u) for a, j in K], np.array([1, .985, .95]) * .97)
    q = [(-300, 190), (-262, 30), (-262, -140), (-262, -300), (-200, -440), (-90, -515), (0, -520), (90, -515), (200, -440), (262, -300), (262, -140), (262, 30), (300, 190)]
    for i in range(len(q) - 1): (a, b), (c, d) = q[i], q[i + 1]; e.nodo(12); [e.tira(tx, [(a, y(a, b) + o * (b < 99), b) if k < 2 else (c, y(c, d) + o * (d < 99), d) for k, o in enumerate((-5, h, -5, h))], [(i * u, 0), (i * u, 1), ((i + 1) * u, 0), ((i + 1) * u, 1)], (1, 1, 1)) for tx, h, u in (('telon_sierra', 60, .29), ('telon_ciudad', 24, .5))]
    mu.catedral(e, md.Marco((-52, y(-52, -330), -330), .16), 1.0); mu.monteagudo(e, md.Marco((92, y(92, -390) - 4, -390), -.2))
    for i, (x, z) in enumerate(((-66, -110), (-84, -150), (68, -165), (92, -205))): e.nodo(9); mu.barraca(e, md.Marco((x, y(x, z) + .5, z), .35 * -np.sign(x)), 1.8)
    for k, z in enumerate(np.arange(-10, -330, -15.0)):
        for sg in (-1, 1):
            e.nodo(8); x = sg * 41
            if k % 2: e.cruz('palmera', np.array([x, y(x, z) - .2, z]), 7, 14 + r.uniform(-1, 1), 1, r.uniform(0, 1.5))
            else: [e.cruz(('naranjo', 'limonero')[sg > 0], np.array([sg * v, y(v, z) - .2, z]), 5, 5, r.uniform(.92, 1.05), r.uniform(0, 1.5)) for v in (43, 50)]
    fn = os.path.join(sal, 'BK%d.DAT' % BK_META); md.meta_cierra(e, m, k0, fn)


def arbol(regs, r, u, ue):
    """el arbol ARBOL: MADRID DREAM de dia (nivel 0) y, seguidas, las ETAPAS. regs: los de madrid.curso; u, ue: el eje de la union (el
    mismo tunel para todas) y su final"""
    import madrid as md
    con = regs[md.ARBOL + 2][15 * r:16 * r]; q = bytearray(con); q[5:8] = struct.pack('<Bbb', 0, 1, 1); struct.pack_into('<h', q, md.Q_BK, BK_UNION); o = [bytes(q)]
    for k, (seg, _m, _x, traza, zona) in enumerate(ETAPAS, 1):
        ult = k == len(ETAPAS); t = traza(); a = bytearray(regs[md.ARBOL] if ult else con); h = -1 if ult else k + 1; struct.pack_into('<4sBBbb4f', a, 0, zona, seg, k, h, h, *t.p(t.largo), t.rumbo(t.largo)); struct.pack_into('<f', a, 56, t.largo / round(t.largo / 7.96)); struct.pack_into('<h', a, md.Q_BK, BK_META if ult else BK_UNION + k); o.append(bytes(a))
    return b''.join(o)


TRAFICO = [([(0, 5, 14), (900, 6, 13), (2600, 5, 14), (4200, 6, 13), (5600, 4, 17)],                          # la A-3
            [(8, 1, 9, 1), (360, 4, 0x25, 0), (820, 1, 8, 1), (1420, 0, 0x25, 0), (1980, 4, 9, 1), (2500, 1, 0x25, 0), (3150, 4, 8, 1), (3700, 0, 9, 1), (4250, 1, 0x25, 0), (4800, 4, 8, 1), (5300, 1, 9, 1)]),
           ([(0, 5, 14), (1200, 5, 15), (3150, 6, 13), (3700, 5, 15), (4650, 6, 13), (5400, 4, 17)],          # Murcia
            [(8, 4, 8, 1), (420, 1, 0x25, 0), (900, 4, 9, 1), (1340, 1, 0x25, 0), (1900, 0, 8, 1), (2450, 4, 0x25, 0), (3180, 1, 9, 1), (3500, 4, 0x25, 0), (4150, 1, 8, 1), (4650, 0, 0x25, 0), (5250, 4, 9, 1)])]


def trafico(ny):
    """las apariciones de trafico de las ETAPAS, una tabla tras otra (madrid.trafico)"""
    import madrid as md
    return b''.join(md.trafico(ny, x[3]().largo, *f) for x, f in zip(ETAPAS, TRAFICO))


def colision(sal):
    import madrid as md
    for seg, _m, _x, traza, _z in ETAPAS: t = traza(); P = t.p(np.arange(0, t.largo, 8.0)); md.colision(t, os.path.join(sal, 'COL%d.DAT' % seg), *(max(0, int(np.ceil((-3072 + 120 - P[i].min()) / 24))) for i in (2, 0)))
