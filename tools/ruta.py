"""ruta.py: la RUTA ESPANOLA (docs/RUTA_ESPANOLA.md): una carrera sin bifurcaciones que empieza en MADRID DREAM. Hace, por ahora, la
segunda etapa, la A-3 por La Mancha (SEG68 / COL68, ruta_mancha.py), su union con Madrid (BK904), su meta (BK906) y el arbol 404 de
CURSO.DAT. Lo llama madrid.py (main); una etapa nueva: su modulo, una fila en ETAPAS y su union."""
import os, struct
import numpy as np
import ruta_traza as rt, ruta_tex

ARBOL, SEG = 404, 68
BK_UNION, BK_META = 904, 906


def propias(e):
    """las texturas de la ruta y las de MADRID DREAM que usan las curvas"""
    import madrid_tex as mt, madrid_tex2 as m2
    P = e.prop; T = m2.todas(); P['liso'] = mt.liso((214, 208, 196)), 0
    for q in ('franjas', 'flechaI', 'flechaD'): P[q] = T[q][0](), 0
    for q, (f, li) in ruta_tex.todas().items(): P[q] = f(), li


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


def etapa(D, sal):
    import madrid as md, ruta_mancha, grupos_nodos
    e = md.Escena(md.Puerto(D)); propias(e); t = rt.a3(); md.cielo(e); tarde(e); ruta_mancha.todo(e, t); md.valla(e, t); e.cierra(); m = escribe(e, t, None); fn = os.path.join(sal, 'SEG%d.DAT' % SEG); m.escribe(fn); grupos_nodos.aplica(fn)
    if os.environ.get('PVS', '1') != '0': md.visibilidad(fn, False)
    print('SEG%d: %d tiras, %d vertices, %d nodos, %d texturas (%d KB), %d KB' % (SEG, len(m.mallas), m.nv, len(m.nodos), len(m.texs), len(m.blob) >> 10, os.path.getsize(fn) >> 10))


def meta(D, sal):
    """BK906.DAT: la meta provisional: la de NEWY sin su estatua (madrid.meta_base), en un campo de cereal, con molinos y el castillo"""
    import madrid as md, ruta_mancha as rm
    e = md.Escena(md.Puerto(D)); propias(e); m, k0 = md.meta_base(e); tarde(e); r = np.random.RandomState(8)
    def y(x, z): d = max(0.0, abs(x) - 30); return -.14 - .5 * min(1, d / 30) + 9 * np.clip((d - 60) / 160, 0, 1) ** 2 + 10 * np.clip((-z - 300) / 160, 0, 1) ** 2
    T = ('cereal', 'vina', 'rastrojo', 'olivar', 'cereal', 'barbecho'); X = np.arange(-260, 261, 40.0); Z = np.arange(20, -521, -45.0)
    for i in range(len(X) - 1):
        for j0 in range(0, len(Z) - 1, 4):
            K = [(a, j) for j in range(j0, min(j0 + 5, len(Z))) for a in (i, i + 1)]; e.nodo(12); w = max(abs(X[i]), abs(X[i + 1])); e.tira('cuneta' if w < 50 else T[(i // 2 * 3 + j0 // 4) % 6], [(X[a], y(X[a], Z[j]), Z[j]) for a, j in K], [(X[a] / 24, Z[j] / 24) for a, j in K], np.array([1, .985, .95]) * .97)
    q = [(-300, 190), (-262, 30), (-262, -140), (-262, -300), (-200, -440), (-90, -515), (0, -520), (90, -515), (200, -440), (262, -300), (262, -140), (262, 30), (300, 190)]
    for i in range(len(q) - 1): (a, b), (c, d) = q[i], q[i + 1]; e.nodo(12); [e.tira(tx, [(a, y(a, b) + o * (b < 99), b) if k < 2 else (c, y(c, d) + o * (d < 99), d) for k, o in enumerate((-5, h, -5, h))], [(i * u, 0), (i * u, 1), ((i + 1) * u, 0), ((i + 1) * u, 1)], (1, 1, 1)) for tx, h, u in (('telon_sierra', 60, .29), ('telon_lomas', 22, .5))]
    for i, (x, z) in enumerate(((-58, -120), (-82, -165), (-66, -215), (-104, -250), (70, -190), (98, -235))): rm.molino(e, md.Marco((x, y(x, z) + 1.5, z), .25 * np.sign(x)), 1.35, .33 * i)
    rm.castillo(e, md.Marco((64, y(64, -355) + 6, -355), .3), 1.3); rm.toro(e, md.Marco((62, y(62, -118) + 1, -118), .2), 1.0)
    for z in np.arange(-10, -330, -19.0):
        for sg in (-1, 1): e.nodo(8); x = sg * r.uniform(40, 54); a = r.uniform(5, 7); e.cruz(('olivo', 'encina', 'pino')[r.randint(3)], np.array([x, y(x, z) - .2, z]), a, a, r.uniform(.9, 1.05), r.uniform(0, 1.5))
    fn = os.path.join(sal, 'BK%d.DAT' % BK_META); md.meta_cierra(e, m, k0, fn)


def arbol(regs, r, u, ue):
    """el arbol ARBOL: MADRID DREAM de dia (nivel 0) y la A-3 (nivel 1). regs: los de madrid.curso; u, ue: el eje de la union y su final"""
    import madrid as md
    t = rt.a3(); q = bytearray(regs[md.ARBOL + 2][15 * r:16 * r]); q[5:8] = struct.pack('<Bbb', 0, 1, 1); struct.pack_into('<h', q, md.Q_BK, BK_UNION)
    a = bytearray(regs[md.ARBOL]); fin = t.p(t.largo); struct.pack_into('<4sBBbb4f', a, 0, b'MNCH', SEG, 1, -1, -1, *fin, t.rumbo(t.largo)); struct.pack_into('<f', a, 56, t.largo / round(t.largo / 7.96)); struct.pack_into('<h', a, md.Q_BK, BK_META); return bytes(q) + bytes(a)


def trafico(ny):
    """las apariciones de trafico de la A-3 (madrid.trafico)"""
    import madrid as md
    return md.trafico(ny, rt.A3_LARGO, [(0, 5, 14), (900, 6, 13), (2600, 5, 14), (4200, 6, 13), (5600, 4, 17)],
                      [(8, 1, 9, 1), (360, 4, 0x25, 0), (820, 1, 8, 1), (1420, 0, 0x25, 0), (1980, 4, 9, 1), (2500, 1, 0x25, 0), (3150, 4, 8, 1), (3700, 0, 9, 1), (4250, 1, 0x25, 0), (4800, 4, 8, 1), (5300, 1, 9, 1)])


def colision(sal):
    import madrid as md
    t = rt.a3(); P = t.p(np.arange(0, t.largo, 8.0)); md.colision(t, os.path.join(sal, 'COL%d.DAT' % SEG), *(max(0, int(np.ceil((-3072 + 120 - P[i].min()) / 24))) for i in (2, 0)))
