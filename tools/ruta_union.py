"""ruta_union.py: las uniones al aire libre de la RUTA ESPANOLA (Rev 2.15.90, pedido del autor del port: tuneles, solo en Madrid):
BK905 (La Mancha - Murcia), BK906 (Murcia - Levante) BK907 (Levante - Valencia), BK908 (Valencia - Costa Dorada) y BK909 (Costa Dorada - Barcelona), con sus colisiones COLBK91..95. Kilometro y medio de
carretera entre lomas: lo que tarda en leerse la etapa siguiente, que queda tapada por el monte hasta la ultima curva. El terreno casa
con el del final de una etapa y el del principio de la otra, y la luz pasa de la de una a la de la otra (ruta_luz.py)."""
import os
import numpy as np
import madrid_traza as mz, ruta_traza as rt, ruta_mancha as rm, ruta_luz
from madrid import Marco, banda, rango, SOL, luz

LARGO, LADO, ANCHO = 1560, 40.0, 262.0                          # m de carretera, de la rejilla y de terreno a cada lado
COL = 90                                                        # COLBKnn.DAT de la union k: COL + k - 1 (la 90, la del tunel de Madrid)
CURVAS = {2: [(.130, -38, 170), (.330, 62, 150), (.580, -74, 140), (.840, 66, 150), (1.090, -52, 150), (1.290, 30, 190)],
          3: [(.130, 40, 170), (.340, -64, 150), (.590, 70, 140), (.840, -66, 150), (1.090, 50, 150), (1.290, -28, 190)],
          4: [(.130, -34, 180), (.330, 58, 160), (.580, -72, 140), (.840, 70, 145), (1.090, -54, 150), (1.290, 28, 190)],
          5: [(.130, 36, 175), (.330, -60, 155), (.580, 68, 145), (.840, -70, 145), (1.090, 56, 150), (1.290, -30, 190)],
          6: [(.130, -36, 175), (.330, 62, 152), (.580, -70, 142), (.840, 68, 148), (1.090, -54, 150), (1.290, 30, 190)]}
ALTURA = {2: [(0, 0), (60, 0), (260, 9), (470, 5), (720, 19), (950, 11), (1180, 14), (1420, 1), (1500, 0), (1560, 0)],       # el puerto hacia la vega
          3: [(0, 0), (60, 0), (250, 6), (450, 2), (700, 14), (930, 7), (1170, 11), (1420, 1), (1500, 0), (1560, 0)],
          4: [(0, 0), (60, 0), (260, 5), (480, 1), (720, 9), (960, 3), (1180, 8), (1420, 1), (1500, 0), (1560, 0)],
          5: [(0, 0), (60, 0), (250, 6), (460, 2), (700, 12), (940, 4), (1170, 9), (1420, 1), (1500, 0), (1560, 0)],
          6: [(0, 0), (60, 0), (260, 7), (470, 3), (720, 15), (950, 6), (1180, 10), (1420, 1), (1500, 0), (1560, 0)]}         # el Garraf
ANCHOS = [(0, 17), (60, 17), (140, 16.5), (1460, 16.5), (1560, 17)]
# lo que cambia de una a otra. campo: (hasta s, cultivo a la izquierda, a la derecha); arbol: (hasta s, lo que crece en fila junto a la carretera);
# monte: lo que hay por las lomas; alto: el de las lomas a los lados
COSAS = {2: dict(cartel='tunelM', campo=[(330, 'cereal', 'vina'), (900, 'monteB', 'monteB'), (1250, 'huertoL', 'monteB'), (9999, 'lechugas', 'huertoN')], arbol=[(300, 'chopo'), (980, 'pino'), (9999, 'limonero')], monte=[(980, ('pino', 'encina', 'pino')), (9999, ('pino', 'limonero', 'palmera'))], alto=27, telon='telon_lomas'),
         3: dict(cartel='tunelL', campo=[(420, 'huertoL', 'huertoN'), (1000, 'monteB', 'monteB'), (9999, 'huertoN', 'huertoL')], arbol=[(360, 'limonero'), (900, 'pino'), (9999, 'palmera')], monte=[(420, ('limonero', 'naranjo', 'palmera')), (900, ('pino', 'pino', 'palmera')), (9999, ('palmera', 'palmera', 'limonero'))], alto=24, telon='telon_huerta'),
         4: dict(cartel='tunelV', campo=[(300, 'arrozal', 'huertoN'), (640, 'huertoN', 'monteB'), (1000, 'monteB', 'huertoN'), (9999, 'huertoN', 'huertoN')], arbol=[(300, 'palmera'), (640, 'naranjo'), (1000, 'pino'), (9999, 'naranjo')], monte=[(9999, ('pino', 'naranjo', 'naranjo', 'palmera'))], alto=20, telon='telon_huerta'),
         5: dict(cartel='tunelC', campo=[(360, 'huertoN', 'huertoN'), (900, 'huertoN', 'monteB'), (9999, 'huertoN', 'huertoN')], arbol=[(360, 'palmera'), (900, 'pino'), (9999, 'naranjo')], monte=[(9999, ('naranjo', 'pino', 'palmera', 'naranjo'))], alto=22, telon='telon_huerta'),
         6: dict(cartel='tunelB', campo=[(380, 'huertoN', 'monteB'), (1080, 'monteB', 'monteB'), (9999, 'huertoN', 'monteB')], arbol=[(1100, 'pino'), (9999, 'palmera')], monte=[(9999, ('pino', 'pino', 'encina', 'pino'))], alto=30, telon='telon_lomas')}
PLANTA = {'pino': (9, 11), 'encina': (7, 7.6), 'chopo': (4.4, 14.5), 'limonero': (5.4, 5.4), 'naranjo': (5.4, 5.4), 'palmera': (7, 14)}


def traza(k): return mz.Traza(CURVAS[k], ALTURA[k], ANCHOS, LARGO, 0, ((0, rt.ARCEN),))
def tramo(L, s): return next(q[1:] for q in L if s < q[0])
def paso(a, b, x): q = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return q * q * (3 - 2 * q)
def gira(a): c, s = np.cos(a), np.sin(a); return np.array([[c, s], [-s, c]])      # (x, z) girado a como el rumbo del juego


def terreno_de(k):
    """el terreno de la etapa k (ETAPAS), sin dibujarla: su trazado y sus alturas"""
    import importlib, ruta
    class Nada:                                                 # una escena que no guarda nada
        def __getattr__(s, _n): return lambda *a, **q: None
    t = ruta.ETAPAS[k][3](); m = importlib.import_module(ruta.ETAPAS[k][1])
    if k == 0: return t, rm.terreno(Nada(), t)
    if k == 1: return t, m.suelo(Nada(), t)
    import ruta_levante as lv
    return t, lv.Costa(t, m.CERROS, m.RIO, m.RIO_Y, 34, 34, 0.0, (m.C0 - 60, m.C1 + 40), m.COSTA)


class Lomas(rm.Terreno):
    """el terreno de la union, en su marco (el del final de la etapa que se deja): lomas a los dos lados que tapan lo de detras"""
    def __init__(g, t, k):
        from scipy.spatial import cKDTree
        g.t = t; g.k = k; S = np.arange(0, LARGO + 1, 6.0); g.S = S; g.C = np.array([t.p(s) for s in S]); g.otra = 0.0
        C = g.C[:, [0, 2]]; lo = np.floor((C.min(0) - ANCHO - 60) / LADO) * LADO; hi = C.max(0) + ANCHO + 60; g.X, g.Z = np.arange(lo[0], hi[0], LADO), np.arange(lo[1], hi[1], LADO)
        g.G = np.stack(np.meshgrid(g.X, g.Z, indexing='ij'), -1); g.dc, g.ic = cKDTree(C).query(g.G); s = S[g.ic]; x, z = g.G[..., 0], g.G[..., 1]; y = g.C[g.ic, 1]
        al = COSAS[k]['alto'] * (1 + .30 * np.sin(x / 83 + z / 61 + k) + .22 * np.sin(z / 47 - x / 120)); H = y - 2.6 + al * paso(30, 118, g.dc) - 7 * paso(170, 260, g.dc)
        (ta, A), (tb, B) = terreno_de(k - 2), terreno_de(k - 1); a = ta.rumbo(ta.largo); e = ta.p(ta.largo); b = t.rumbo(LARGO); f = t.p(LARGO)
        def en(q, P): P = np.clip(P, [q.X[0], q.Z[0]], [q.X[-2] - 1, q.Z[-2] - 1]); return np.array([q.y(p) for p in P.reshape(-1, 2)]).reshape(P.shape[:-1])
        g.a, g.b, g.ea, g.fb = a, b, e, f; ya = en(A, g.G @ gira(a).T + e[[0, 2]]) - e[1] - .7; yb = en(B, (g.G - f[[0, 2]]) @ gira(-b).T) + f[1] - .7
        u = -g.G[..., 1]; v = ((g.G - f[[0, 2]]) @ gira(-b).T)[..., 1]      # m pasado el final de la etapa que se deja, y m antes de la entrada de la otra
        wa = 1 - paso(30, 210, u); wb = 1 - paso(20, 200, v); g.H = H = (H * (1 - wa) + ya * wa) * (1 - wb) + yb * wb; g.u, g.v2 = u, v
        for _ in range(3):
            for s in range(0, LARGO + 1, 6):
                for l in np.linspace(-t.ancho(s) - 22 - izquierda(k, s), t.ancho(s) + 22, 9):
                    p = t.p(s, l); m = g.y(p[[0, 2]]) - p[1] + .9
                    if m > 0: i, j = int((p[0] - g.X[0]) / LADO), int((p[2] - g.Z[0]) / LADO); H[i:i + 2, j:j + 2] -= m


def izquierda(k, s):
    """(k = 2) la otra calzada de la A-3, que se junta con la nuestra: lo que ocupa todavia a la izquierda en s"""
    return float((rm.OTRA[1] + 1.6) * (1 - paso(50, 330, s))) if k == 2 else 0.0


def suelo(e, t, g, k):
    X, Z, H, dc = g.X, g.Z, g.H, g.dc; q = COSAS[k]['campo']; dx, dz = np.gradient(H, LADO); N = np.stack([-dx, np.ones_like(H), -dz], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True); L = 0
    for a, w in ((g.a, 1 - paso(300, 1200, g.S[g.ic])), (-g.b, paso(300, 1200, g.S[g.ic]))): r = gira(-a) @ SOL[[0, 2]]; L = L + w * np.clip(.44 + .72 * np.maximum(0, N @ np.array([r[0], SOL[1], r[1]])), .4, 1.0)      # (el sol de cada etapa, en este marco)
    def lado(i, j): s = g.S[g.ic[i, j]]; d = g.G[i, j] - g.C[g.ic[i, j]][[0, 2]]; w = t.rumbo(s); return s, int(d @ np.array([np.cos(w), -np.sin(w)]) > 0)
    def tex(i, j): return 'monteB' if np.ptp(H[i:i + 2, j:j + 2]) > 12 else tramo(q, lado(i, j)[0])[lado(i, j)[1]]
    def vale(i, j): c = np.s_[i:i + 2, j:j + 2]; return dc[c].min() < ANCHO and dc[c].max() > 14 and g.u[c].min() > -70 and g.v2[c].min() > -45
    n = 0
    for i in range(len(X) - 1):
        j = 0
        while j < len(Z) - 1:
            if not vale(i, j): j += 1; continue
            c = tex(i, j); j0 = j
            while j < len(Z) - 1 and vale(i, j) and j - j0 < 6 and tex(i, j) == c: j += 1
            K = [(i + a, b) for b in range(j0, j + 1) for a in (0, 1)]; e.grupo(('terreno', i // 5, j0 // 5), 12); m = 32.0 if c in ('monteB', 'cereal') else 20.0 if c == 'vina' else 14.0
            e.tira(c, [(X[a], H[a, b], Z[b]) for a, b in K], [(X[a] / m, Z[b] / m) for a, b in K], [np.array([1, .97, .90]) * L[a, b] + np.array([0, .01, .05]) * (1 - L[a, b]) for a, b in K]); n += 1
    print('terreno: %d tiras' % n)


def fondo(e, t, g, k):
    """detras de las lomas: una silueta y la sierra, a los dos lados (nada en el pasillo de la entrada de la etapa siguiente)"""
    from madrid_fondo import curvas
    for tx, d, h, pie in ((COSAS[k]['telon'], ANCHO - 6, 24, 9), ('telon_sierra', ANCHO + 34, 62, 14)):
        for p, _c in curvas(g.X, g.Z, g.dc - d):
            q = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; n = max(1, int(round(q[-1] / 320))); w = np.linspace(0, q[-1], n * 6 + 1); p = np.stack([np.interp(w, q, p[:, i]) for i in (0, 1)], 1)
            for b in range(n):
                r = p[b * 6:b * 6 + 7]; u = -r[:, 1]; v = ((r - g.fb[[0, 2]]) @ gira(-g.b).T)[:, 1]
                if u.min() < 90 or v.min() < 60: continue
                y = [g.y(np.clip(c, [g.X[0], g.Z[0]], [g.X[-2], g.Z[-2]])) for c in r]; e.nodo(12); m = 8 if h < 30 else 12
                e.tira(tx, [(c[0], y[i] - pie + o, c[1]) for i, c in enumerate(r) for o in (0, h)], [((i + b * 6) / m, o) for i in range(7) for o in (0, 1)], (1, 1, 1))


def carretera(e, t, k):
    import madrid as md
    iz = lambda s: izquierda(k, s); C = list(range(0, LARGO, 60))
    for s0 in C:
        s1 = min(s0 + 60, LARGO); m = (s0 + s1) / 2; e.nodo(6); md.calzada(e, t, s0, s1, tx='asfalto')
        if iz(s0) > .05:                                        # la calzada de vuelta, que se acaba: la mediana y su asfalto, en cuna
            f = [lambda s, q=q: -(t.ancho(s) + 2.1 + iz(s) * q) for q in (0, .25, .62, 1.0)]; e.nodo(6)
            for a, b, tx in ((0, 1, 'cuneta'), (1, 2, 'asfalto'), (2, 3, 'asfalto')): banda(e, t, tx, s0, s1, f[a], f[b], .02, .02, (lambda s, l: (s / 9, l)) if a == 0 else (lambda s, l, a=a: ((a - 1 + l) * .5, s / 48)), paso=12)
        for sg in (-1, 1):
            e.nodo(7); F = [lambda s, d=d, sg=sg: t.hueco(s, sg * (t.ancho(s) + 2.1 + d + (iz(s) if sg < 0 else 0))) for d in (0, 6, 30)]
            banda(e, t, 'cuneta', s0, s1, F[0], F[1], .0, -.3, lambda s, l: (s / 14, l * .5), paso=15); banda(e, t, 'cuneta', s0, s1, F[1], F[2], -.3, -4.4, lambda s, l: (s / 14, .5 + l * 1.7), paso=15, tono=.94)


def plantas(e, t, g, k):
    """los arboles: una fila a cada lado, mas en las cunetas y los de las lomas, que cierran la vista"""
    r = np.random.RandomState(40 + k); c = COSAS[k]; n = 0
    def pon(tx, s, l, gr, esc=1.0):
        nonlocal n
        if abs(t.hueco(s, l)) < abs(l) - 1: return
        w = g.t.p(s, l)[[0, 2]]
        if g.libre(w) < 2.4: return
        p = g.p(s, l, -.3); lim = t.p(s)[1] - .3 - max(0, abs(l) - t.ancho(s) - 8) * 4.1 / 24; p[1] = max(p[1], lim) if abs(l) < t.ancho(s) + 30 else p[1]      # (en el talud de la cuneta)
        an, al = PLANTA[tx]; q = esc * r.uniform(.86, 1.12); cl, gi = r.uniform(.88, 1.05), r.uniform(0, 1.5); n += 1
        if gr[0] == 'f' or gr[3] < 30: e.grupo(gr, 9); e.cruz(tx, p, an * q, al * q, cl, gi)
        else:                                                   # los de las lomas, de una sola hoja cara a quien viene: la mitad de vertices
            w = t.rumbo(s) + (gi - .75) * .4; u = np.array([np.cos(w), 0, -np.sin(w)]) * an * q / 2; e.grupo(gr, 8); e.cuadro(tx, p - u, p + u, al * q, (0, 1, 0, 1), (cl, cl, cl))
    for s in range(24, LARGO - 16, 15):
        tx, = tramo(c['arbol'], s)
        for sg in (-1, 1): d = t.ancho(s) + 6.4 + (izquierda(k, s) if sg < 0 else 0); pon(tx, s + r.uniform(-2, 2), sg * (d + r.uniform(0, 1.6)), ('f', s // 60, sg))
    for s in range(30, LARGO - 30, 13):
        for sg in (-1, 1):
            o = tramo(c['monte'], s)[0]; b = t.ancho(s) + (izquierda(k, s) if sg < 0 else 0)
            for a, z, q in ((16, 34, .8), (36, 62, .8), (64, 100, .7)):
                if r.rand() < q: pon(o[r.randint(len(o))], s + r.uniform(-6, 6), sg * (b + r.uniform(a, z)), ('m', s // 78, sg, a), 1.0 if a < 30 else 1.25)
    print('plantas: %d' % n)


def detalles(e, t, g, k):
    """lo que se reconoce: el portico con adonde se va y, en cada tramo, lo de su tierra"""
    import ruta_murcia as mu
    r = np.random.RandomState(5 + k); tx = COSAS[k]['cartel']; h = 6.3; s = 400 if k == 2 else 120
    e.nodo(8); a = t.ancho(s) + 2.8; M = Marco(t.p(s), t.rumbo(s))
    for x in (-a, a): e.prisma('hormigon', [M.q(x + i, z) for i, z in ((-.2, .1), (.2, .1), (.2, .5), (-.2, .5))], M.y - .5, M.y + h + 2.4, 1, 8, tono=1.05)
    e.caja('hormigon', M, -a, a, .15, .45, h + .4, h + .8, 8, 1); e.cuadro(tx, M.p(-4.4, h - .3, 0), M.p(4.4, h - .3, 0), 2.3, (0, 1, 0, 1), (1, 1, 1))
    if k == 2:
        for s, l in ((210, 150), (330, 175), (560, -150), (690, -170)): rm.aerogenerador(e, g, s, l, t.rumbo(s) + .5 + s / 300)
        e.nodo(9); u, v = g.p(170, 44, -.1), g.p(188, 48, -.1); e.cuadro('ovejas', u, v, 2.4, (0, 1, 0, 1), (1, 1, 1))
        L = [(1010, -1, 0), (1130, 1, 0), (1330, -1, 1), (1420, 1, 0)]
    elif k == 3: L = [(150, -1, 1), (230, 1, 0), (1040, 1, 0), (1180, -1, 0), (1370, 1, 0)]
    elif k == 6: L = [(120, -1, 0), (240, -1, 0), (1260, -1, 0), (1390, 1, 0)]
    else: L = [(110, -1, 1), (210, -1, 1), (280, 1, 0), (420, 1, 1), (560, -1, 0), (1060, 1, 1), (1200, -1, 0), (1390, 1, 0)]
    for s, sg, q in L:
        M = g.marco(s, sg * (t.ancho(s) + 19), -sg * np.pi / 2 + r.uniform(-.2, .2), 1.2)
        if g.libre(M.o) < 10: print('casa fuera', s); continue
        if q: e.nodo(9); mu.barraca(e, M, 1.25)
        else: mu.casa_huerta(e, M, r)


def texturas(e, k):
    """solo las que hacen falta, con las mismas claves y hojas que en las etapas (en la VRAM se comparten)"""
    import importlib, ruta
    ruta.propias(e, ruta.ETAPAS[k - 1][2]); T = importlib.import_module('ruta_tex').todas()
    for q in ('ovejas', 'helice', 'telon_lomas', 'cereal', 'vina', 'chopo', 'encina', COSAS[k]['cartel']): e.prop[q] = T[q][0](), T[q][1]
    M = importlib.import_module('ruta_tex_mu').todas(); L = importlib.import_module('ruta_tex_lv').todas()
    for q in ('telon_huerta', 'lechugas', 'limonero', 'naranjo', 'palmera', 'paja', 'barraca'): e.prop[q] = M[q][0](), M[q][1]
    e.prop['arrozal'] = L['arrozal'][0](), L['arrozal'][1]


def union(D, sal, k):
    """BK(903 + k).DAT y COLBK(COL + k - 1).DAT: de la etapa k - 1 de la ruta (1, la A-3) a la k"""
    import madrid as md, modelo, ruta
    t = traza(k); e = md.Escena(md.Puerto(D)); texturas(e, k); ruta_luz.cielo(e, k - 2); g = Lomas(t, k); suelo(e, t, g, k); fondo(e, t, g, k); carretera(e, t, k); md.valla(e, t); plantas(e, t, g, k); detalles(e, t, g, k); ruta_luz.union(e, t, k); e.cierra()
    m = ruta.escribe(e, None, None); m.ruta = md.ruta(t); bk = 903 + k; fn = os.path.join(sal, 'BK%d.DAT' % bk); m.escribe(fn)
    md.colision(t, os.path.join(sal, 'COLBK%d.DAT' % (COL + k - 1)), *(max(0, int(np.ceil((-3072 + 120 - g.C[:, i].min()) / 24))) for i in (2, 0)), 1); print('BK%d: %d tiras, %d vertices, %d nodos, %d KB' % (bk, len(m.mallas), m.nv, len(m.nodos), os.path.getsize(fn) >> 10))
