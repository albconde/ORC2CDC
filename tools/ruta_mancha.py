"""ruta_mancha.py: la A-3 por La Mancha, segunda etapa de la RUTA ESPANOLA (docs/RUTA_ESPANOLA.md): SEG68.DAT. Todo hecho aqui: el
terreno (una rejilla de parcelas con cerros), la autovia con su mediana y la otra calzada, el Tajo, los vinedos, el toro, los
molinos, el area de servicio y el castillo. Trazado: ruta_traza.py; texturas: ruta_tex.py; piezas de base: madrid.py."""
import numpy as np
import ruta_traza as rt
from madrid import Marco, luz, rango, banda, SOL
from madrid_mon import circulo, rect

LADO = 40.0                                                     # m de la rejilla del terreno
LEJOS = 520.0                                                   # de la carretera a la silueta del horizonte
PUENTE = rt.A3_PUENTE; RIO_Y = -17.0
# un sitio: (s, d, l) = desde el eje en s, d m de frente y l a la derecha (de frente a la entrada de una curva: por fuera de ella)
# cerros: s, d, l, alto, radio (m)
CERROS = [(1290, 170, 0, 19, 72), (1960, 158, 0, 15, 66), (1500, 150, -10, 8, 62), (3930, 172, 0, 9, 70), (4360, 165, 0, 10, 60), (2640, 172, 0, 21, 88), (3040, 0, 96, 24, 92), (4540, 172, 0, 27, 86), (4420, 0, -120, 12, 60), (5030, 170, 0, 9, 70),
          (560, 0, -330, 26, 170), (1500, 0, 380, 30, 180), (2500, 0, 360, 28, 170), (3700, 0, -360, 28, 190), (4300, 0, 390, 30, 170), (5300, 0, 330, 28, 170), (5700, 0, -340, 26, 170)]
PARCELAS = ('cereal', 'cereal', 'rastrojo', 'arado', 'vina', 'olivar', 'barbecho', 'verde', 'girasol', 'cereal')
# (desde, hasta, lado o 0, cultivo) junto a la carretera
CULTIVOS = [(0, 290, 0, 'cereal'), (290, 700, 1, 'olivar'), (290, 700, -1, 'arado'), (700, 960, 1, 'vina'), (700, 960, -1, 'girasol'), (960, 1290, 0, 'monteB'), (1290, 1480, 1, 'monteB'), (1290, 1720, -1, 'vina'), (1480, 1720, 1, 'vina'),
            (1720, 1960, 1, 'cereal'), (1720, 1960, -1, 'olivar'), (1960, 2190, -1, 'monteB'), (1960, 2190, 1, 'girasol'), (2190, 2460, 1, 'rastrojo'), (2190, 2460, -1, 'verde'), (2460, 2640, -1, 'olivar'), (2460, 2640, 1, 'cereal'),
            (2640, 3400, 1, 'monteB'), (2640, 2860, -1, 'cereal'), (2860, 3250, -1, 'vina'), (3250, 3400, -1, 'arado'), (3400, 3930, 1, 'girasol'), (3400, 3930, -1, 'cereal'), (3930, 4160, -1, 'olivar'), (3930, 4160, 1, 'vina'),
            (4160, 4500, 1, 'cereal'), (4160, 4500, -1, 'monteB'), (4500, 4800, -1, 'monteB'), (4500, 4800, 1, 'girasol'), (4800, 5030, 0, 'vina'), (5030, 5210, -1, 'verde'), (5030, 5210, 1, 'olivar'), (5210, 5430, 1, 'cereal'), (5210, 5430, -1, 'olivar'),
            (5430, 6000, -1, 'girasol'), (5430, 6000, 1, 'olivar')]
# la carretera entre arboles: (desde, hasta, lado o 0, cual, cada, a cuanto de la valla)
ARBOLEDAS = [(300, 690, 0, 'pino', 18, 3.4), (1010, 1056, 0, 'chopo', 9, 3), (1244, 1290, 0, 'chopo', 9, 3), (1470, 1730, 1, 'chopo', 14, 3), (1580, 1720, -1, 'pino', 20, 5), (2010, 2160, -1, 'pino', 20, 5), (2880, 3200, -1, 'chopo', 17, 4), (3270, 3400, 1, 'pino', 18, 4), (4010, 4150, -1, 'pino', 19, 4), (4170, 4320, 1, 'chopo', 16, 4), (4370, 4500, 1, 'pino', 18, 4), (4610, 4780, -1, 'pino', 20, 5), (5100, 5200, -1, 'chopo', 15, 4), (2170, 2450, 0, 'pino', 18, 3.4), (3420, 3590, 0, 'chopo', 14, 3), (3760, 3920, 0, 'chopo', 14, 3), (4800, 5030, 0, 'pino', 18, 3.4), (5440, 5850, 0, 'chopo', 15, 3)]
# casas de labor sueltas: s, lado, cultivo de detras aparte
CASERIAS = [(150, 1), (420, 1), (640, -1), (930, 1), (1420, -1), (1560, 1), (1900, -1), (2130, 1), (2420, -1), (2600, 1), (2800, -1), (3180, -1), (3360, 1), (4130, 1), (4330, 1), (4700, 1), (4980, 1), (5180, 1), (5400, -1), (5560, 1), (5740, -1)]
OTRA = (3.4, 11.4)                                              # la otra calzada, a la izquierda: del borde de la nuestra a sus dos orillas (m)
PASOS = (610, 3480, 4900)                                       # pasos superiores


def lat_i(t, s, d): return -(t.ancho(s) + 2.1 + d)


def sitio(t, s, d, l):
    """el punto a d m de frente y l a la derecha del eje en s"""
    p = t.p(s); a = t.rumbo(s); return p + np.array([-np.sin(a) * d + np.cos(a) * l, 0, -np.cos(a) * d - np.sin(a) * l])


# ---------------------------------------------------------------- terreno
class Terreno:
    """alturas en una rejilla de LADO m: junto a la carretera, algo por debajo de ella; lejos, lomas suaves y los CERROS"""
    def __init__(g, t, cerros=CERROS, rio=rt.A3_RIO, rio_y=RIO_Y, izq=24, der=9, otra=OTRA[1] + 1.6, llano=None):
        """cerros: (s, d, l, alto, radio); rio: donde lo cruza; izq, der: hasta donde se baja a los lados; otra: lo que ocupa, a la
        izquierda, la otra calzada; llano: (desde, hasta) sin lomas (la ciudad)"""
        g.otra = otra
        from scipy.spatial import cKDTree
        g.t = t; S = np.arange(0, t.largo + 1, 6.0); C = np.array([t.p(s) for s in S]); g.S, g.C = S, C; mar = LEJOS + 120
        lo = np.floor((C[:, [0, 2]].min(0) - mar) / LADO) * LADO; hi = C[:, [0, 2]].max(0) + mar; g.X, g.Z = np.arange(lo[0], hi[0], LADO), np.arange(lo[1], hi[1], LADO)
        G = np.stack(np.meshgrid(g.X, g.Z, indexing='ij'), -1); g.G = G; T = cKDTree(C[:, [0, 2]]); g.dc, g.ic = T.query(G); d, i = T.query(G.reshape(-1, 2), k=30); w = 1 / np.maximum(d, 25.0) ** 2
        base = ((C[:, 1][i] * w).sum(1) / w.sum(1)).reshape(g.dc.shape); x, z = G[..., 0], G[..., 1]
        n = 7 * np.sin(x / 210 + 1.1) * np.cos(z / 260) + 5 * np.sin(x / 95 - z / 140 + .6) + 3 * np.cos(z / 71 + x / 190); f = np.clip((g.dc - 60) / 260, 0, 1); f = f * f * (3 - 2 * f); f = f if llano is None else f * np.where((S[g.ic] > llano[0]) & (S[g.ic] < llano[1]), np.clip((g.dc - 240) / 200, 0, 1), 1); H = base - 2.6 + f * (n + 6)
        for s, d, l, h, r in cerros: p = sitio(t, s, d, l); k = np.hypot(x - p[0], z - p[2]) / r; H += h * np.exp(-k ** 2.6) * np.clip((g.dc - 24) / 40, 0, 1)
        a = t.p(rio); q = t.rumbo(rio); g.rio = (a, np.array([np.cos(q), -np.sin(q)])); ade = np.array([-np.sin(q), -np.cos(q)]); v = (G - a[[0, 2]]) @ ade; u = (G - a[[0, 2]]) @ g.rio[1]
        v = v - 30 * np.sin(u / 170) * np.clip(abs(u) / 120, 0, 1); g.v = v; k = np.clip((abs(v) - 48) / 46, 0, 1); k = k * k * (3 - 2 * k); H = np.where(abs(u) < 900, (rio_y - 2.6) * (1 - k) + H * k, H)
        g.H = H
        for _ in range(3):                                      # y nunca por encima de las calzadas: se baja la casilla que asome
            for s in range(0, t.largo + 1, 6):
                for l in np.linspace(-t.ancho(s) - izq, t.ancho(s) + der, 9):
                    p = t.p(s, l); m = g.y(p[[0, 2]]) - p[1] + .9
                    if m > 0: a, b = int((p[0] - g.X[0]) / LADO), int((p[2] - g.Z[0]) / LADO); H[a:a + 2, b:b + 2] -= m
    def y(g, p):
        """la altura del terreno en p (x, z), la de los triangulos"""
        i, j = (p[0] - g.X[0]) / LADO, (p[1] - g.Z[0]) / LADO; a, b = int(i), int(j); u, v = i - a, j - b; H = g.H; return float((1 - u) * (1 - v) * H[a, b] + u * (1 - v) * H[a + 1, b] + (1 - u) * v * H[a, b + 1] + u * v * H[a + 1, b + 1])
    def p(g, s, l, h=0.0): q = g.t.p(s, l); q[1] = g.y(q[[0, 2]]) + h; return q
    def marco(g, s, l, giro=0.0, h=0.0): return Marco(g.p(s, l, h), g.t.rumbo(s) + giro)
    def libre(g, p):
        """m de campo entre p (x, z) y la carretera mas cercana, contando la otra calzada"""
        if not hasattr(g, 'arb'): from scipy.spatial import cKDTree; g.arb = cKDTree(g.C[:, [0, 2]])
        d, i = g.arb.query(p); s = g.S[i]; w = g.t.rumbo(s); q = np.asarray(p) - g.C[i][[0, 2]]; return d - g.t.ancho(s) - 2.6 - (0 if q @ np.array([np.cos(w), -np.sin(w)]) > 0 else g.otra)
    def cara(g, s, d, l=0.0, desde=0.0, giro=0.0, h=0.0):
        """un marco en ese sitio, de cara a quien pasa por s + desde"""
        p = sitio(g.t, s, d, l); p[1] = g.y(p[[0, 2]]) + h; c = g.t.p(s + desde); return Marco(p, float(np.arctan2(c[0] - p[0], c[2] - p[2])) + giro)


def cultivo(s, sg):
    for a, b, l, c in CULTIVOS:
        if a <= s < b and l in (0, sg): return c
    return 'cereal'


def terreno(e, t, g=None, propia=None):
    """las tiras del terreno; propia(i, j): la textura de esa casilla (de serie, los cultivos de La Mancha)"""
    g = g or Terreno(t); X, Z, H, dc, ic = g.X, g.Z, g.H, g.dc, g.ic; r = np.random.RandomState(12); par = r.randint(len(PARCELAS), size=(len(X) // 4 + 2, len(Z) // 5 + 2)); n = 0
    a = t.rumbo(t.largo); fin = g.C[-1][[0, 2]]; ade = np.array([-np.sin(a), -np.cos(a)]); lad = np.array([-ade[1], ade[0]]); rel = g.G - fin; u, v = rel @ ade, rel @ lad; g.fuera = (u > -10) & (abs(v) < 130) & (u < 900) | (g.G[..., 1] > 8) & (abs(g.G[..., 0]) < 64) & (g.G[..., 1] < 170)
    if hasattr(g, 'hondo'): g.fuera |= g.hondo                  # (lo que queda bajo el mar: ruta_levante.py)
    dx, dz = np.gradient(H, LADO); N = np.stack([-dx, np.ones_like(H), -dz], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True); L = np.clip(.44 + .72 * np.maximum(0, N @ SOL), .4, 1.0)
    def lado(i, j): s = g.S[ic[i, j]]; q = g.G[i, j] - g.C[ic[i, j]][[0, 2]]; w = t.rumbo(s); return s, 1 if q @ np.array([np.cos(w), -np.sin(w)]) > 0 else -1
    def tex(i, j):
        k = np.s_[i:i + 2, j:j + 2]
        if abs(g.v[k]).min() < 80 and g.dc[k].min() < 900: return 'monteB'
        if np.ptp(H[k]) > 13: return 'monteB'
        if dc[k].min() < 130: return cultivo(*lado(i, j))
        return PARCELAS[par[(i + j // 9) // 4, j // 5]]
    tex = propia or tex
    for i in range(len(X) - 1):
        j = 0
        while j < len(Z) - 1:
            def vale(j): c = np.s_[i:i + 2, j:j + 2]; return dc[c].min() < LEJOS + 30 and dc[c].max() > 14 and not g.fuera[c].any()
            if not vale(j): j += 1; continue
            c = tex(i, j); j0 = j
            while j < len(Z) - 1 and vale(j) and j - j0 < 8 and tex(i, j) == c: j += 1
            K = [(i + a, b) for b in range(j0, j + 1) for a in (0, 1)]; e.grupo(('terreno', i // 6, j0 // 6), 12); m = 20.0 if c in ('vina', 'olivar') else 14.0 if propia and (c[:3] == 'hue' or c in ('lechugas', 'pimientos', 'baldosa')) else 32.0
            e.tira(c, [(X[a], H[a, b], Z[b]) for a, b in K], [(X[a] / m, Z[b] / m) for a, b in K], [np.array([1, .97, .90]) * L[a, b] + np.array([0, .01, .05]) * (1 - L[a, b]) for a, b in K]); n += 1
    print('terreno: %d tiras' % n); return g


def horizonte(e, g, telon=lambda s: 'telon_lomas'):
    from madrid_fondo import curvas
    n = 0
    for p, cerrada in curvas(g.X, g.Z, g.dc - LEJOS):
        if cerrada: p = np.concatenate([p, p[:1]])
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; k = max(1, int(round(d[-1] / 420))); q = np.linspace(0, d[-1], k * 8 + 1); p = np.stack([np.interp(q, d, p[:, i]) for i in (0, 1)], 1)
        for b in range(k):
            r = p[b * 8:b * 8 + 9]; c = r - g.C[-1][[0, 2]]; a = g.t.rumbo(g.t.largo); u, v = c @ np.array([-np.sin(a), -np.cos(a)]), c @ np.array([np.cos(a), -np.sin(a)])
            if ((u > 0) & (u < 480) & (abs(v) < 130)).all(): continue
            if hasattr(g, 'mar') and all(g.mar(q) for q in r): continue
            e.nodo(12); e.tira(telon(g.S[np.argmin(np.hypot(*(g.C[:, [0, 2]] - r[4]).T))]), [(x, max(g.y((x, z)), getattr(g, 'agua', -99)) + o, z) for x, z in r for o in (-6, 28)], [(o / 8, v) for o in range(9) for v in (0, 1)], (1, 1, 1)); n += 1
    # la sierra, detras: un anillo convexo (visto desde dentro no se pliega nunca), mas alto cuanto mas lejos queda de la carretera
    from scipy.spatial import ConvexHull, cKDTree
    c = np.concatenate([g.C[:, [0, 2]] + (LEJOS + 110) * np.array([np.cos(a), np.sin(a)]) for a in np.arange(24) * np.pi / 12]); q = c[ConvexHull(c).vertices]; q = np.concatenate([q, q[:1]]); d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    k = int(round(d[-1] / 620)); s = np.linspace(0, d[-1], k * 4 + 1); p = np.stack([np.interp(s, d, q[:, i]) for i in (0, 1)], 1); D, I = cKDTree(g.C[:, [0, 2]]).query(p); al = 150 * np.maximum(1, D / 640) ** .7; y = g.C[I, 1] - 22; al = al if not hasattr(g, 'mar') else al * np.array([not g.mar(q, True) for q in p]); al, y = (np.convolve(np.concatenate([v[-7:-1], v, v[1:7]]), np.ones(13) / 13, 'valid') for v in (al, y))
    for b in range(k):
        w = range(b * 4, b * 4 + 5)
        if al[list(w)].max() < 9: continue                      # (mar abierto)
        e.nodo(12); e.tira('telon_sierra', [(p[i, 0], y[i] + o * al[i], p[i, 1]) for i in w for o in (0, 1)], [((i - b * 4) / 4, o) for i in w for o in (0, 1)], (1, 1, 1))
    print('horizonte: %d panos y %d de sierra' % (n, k))


# ---------------------------------------------------------------- la autovia
def en_puente(s, m=0): return PUENTE[0] - m < s < PUENTE[1] + m


def autovia(e, t, g):
    import madrid as md
    C = sorted(set(list(range(0, t.largo, 64)) + [t.largo, *PUENTE])); w0, w1 = OTRA; cu = luz(np.array([0, 1.0, 0]))
    for s0, s1 in zip(C[:-1], C[1:]):
        pu = en_puente((s0 + s1) / 2); e.nodo(6); md.calzada(e, t, s0, s1, tx='asfalto'); e.nodo(6)
        f = [lambda s, d=d: lat_i(t, s, d) for d in (0, w0 - 1.6, w0, (w0 + w1) / 2, w1, w1 + 1.6)]
        banda(e, t, 'hormigon' if pu else 'cuneta', s0, s1, f[0], f[1], .02, .02, lambda s, l: (s / 9, l), paso=16)       # la mediana
        for a, b in ((1, 2), (4, 5)): banda(e, t, (30, 4), s0, s1, f[a], f[b], .02, .02, lambda s, l: (s / 48, l), paso=16)
        for a, b in ((2, 3), (3, 4)): banda(e, t, 'asfalto', s0, s1, f[a], f[b], .02, .02, lambda s, l, a=a: ((a - 2 + l) * .5, s / 48), paso=16)
        if pu: continue
        e.nodo(7)
        for sg in (-1, 1):                                      # la cuneta y el talud, hasta meterse en el terreno
            o = w1 + 1.6 if sg < 0 else 0; q = [lambda s, sg=sg, d=d: t.hueco(s, sg * (t.ancho(s) + 2.1 + o + d)) for d in (0, 7, 30)]
            banda(e, t, 'cuneta', s0, s1, q[0], q[1], .0, -.3, lambda s, l: (s / 14, l * .5), paso=16); banda(e, t, 'cuneta', s0, s1, q[1], q[2], -.3, -4.4, lambda s, l: (s / 14, .5 + l * 1.7), paso=16, tono=.94)
    z = 23.6; e.nodo(8); a = t.ancho(0) + 2.1                     # la boca de la otra calzada, en el muro del tunel (madrid_union.py)
    e.cuadro('hormigon', (-a - w1 - 2.6, .02, z - .2), (-a - w0 + 2.6, .02, z - .2), 7.6, (0, 3, 0, 1.6), (.9, .88, .84)); e.cuadro('cono', (-a - w1 - 1.4, .02, z - .3), (-a - w0 + 1.4, .02, z - .3), 6.4, (0, 1, 0, 1), (.12, .12, .13))
    for x0, x1, tx in ((-a - w1 - 1.6, -a - w0 + 1.6, (30, 4)), (-60, -a - w1 - 1.6, 'cuneta'), (-a - w0 + 1.6, -a, 'cuneta'), (a, 60, 'cuneta')): e.tira(tx, [(x0, .02, z), (x1, .02, z), (x0, .02, 0), (x1, .02, 0)], [(0, 0), (1, 0), (0, 2), (1, 2)], cu)
    k = 0
    for s in range(20, t.largo - 10, 9):                         # las adelfas de la mediana y la bionda del otro lado
        if en_puente(s, 8) or any(abs(s - q) < 9 for q in PASOS): continue
        e.grupo(('m', s // 72)); al = 1.2 + .4 * ((s * 7) % 5) / 5; e.cuadro('adelfas', t.p(s, lat_i(t, s, .9), 0), t.p(s + 6, lat_i(t, s + 6, .9), 0), al, (0, 1, 0, 1), (.98, .98, .95)); k += 1
    for s0 in range(0, t.largo, 64):
        s1 = min(s0 + 64, t.largo); e.nodo(6)
        for d in (w0 - 1.7, w1 + 1.7): P = [t.p(s, lat_i(t, s, d), h) for s in rango(s0, s1, 16) for h in (0, 1.0)]; e.tira((25, 96), P, [(s / 4, h) for s in rango(s0, s1, 16) for h in (0, 1)], (.95, .95, .93))
    print('adelfas: %d' % k)


def puente(e, t, g):
    """el viaducto del Tajo (tablero, pilas y estribos), el rio y, aguas abajo, el puente de hierro de celosia"""
    a, b = PUENTE; w1 = OTRA[1] + 1.6; R = lambda s: t.ancho(s) + 2.5; Lf = lambda s: -(t.ancho(s) + 2.1 + w1 + .4); luzp = (.80, .78, .73)
    for sg, f in ((1, R), (-1, Lf)):
        e.nodo(8); P = [t.p(s, f(s), h) for s in rango(a - 6, b + 6, 16) for h in (-2.0, .15)]; e.tira('hormigon', P, [(s / 8, h) for s in rango(a - 6, b + 6, 16) for h in (0, .3)], (.92, .9, .85))
    for s in np.linspace(a + 28, b - 28, 5):
        e.nodo(8); M = Marco(t.p(s), t.rumbo(s)); x0, x1 = Lf(s), R(s)
        for x in (x0 + 5, (x0 + x1) / 2, x1 - 5): e.prisma('hormigon', circulo(M, x, 0, 1.3, 7), RIO_Y - 4, M.y - 2, 4, 8, tono=.95)
        e.caja('hormigon', M, x0 + .6, x1 - .6, -1.2, 1.2, -3.4, -1.9, 8, 4)
    for s in (a, b):                                             # estribos: un muro bajo el tablero y su talud
        e.nodo(8); y = t.p(s)[1]; e.cuadro('hormigon', t.p(s, Lf(s) - 3, -20), t.p(s, R(s) + 3, -20), 20, (0, 6, 0, 2.4), luzp)
    o, u = g.rio; ade = np.array([u[1], -u[0]]); E = lambda x: o[[0, 2]] + u * x + ade * (30 * np.sin(x / 170) * np.clip(abs(x) / 120, 0, 1))
    xs = np.arange(-900, 901, 50.0); xs = [x for x in xs if abs(x) < 720]
    for i in range(0, len(xs) - 1, 6):
        q = xs[i:i + 7]; e.nodo(10); e.tira('rio', [(*(E(x) + ade * d),) for x in q for d in (-50, 50)] and [np.array([(E(x) + ade * d)[0], RIO_Y, (E(x) + ade * d)[1]]) for x in q for d in (-50, 50)], [(x / 40, d) for x in q for d in (0, 2.4)], (1, 1, 1))
    for d in (0, 6):                                            # el de hierro (de 1871): dos vigas de celosia sobre pilas de piedra
        e.nodo(9); P = [np.array([*(o[[0, 2]] + u * (50 + d) + ade * v)]) for v in np.arange(-96, 97, 12.0)]; e.tira('celosia', [(p[0], RIO_Y + 13.4 + h, p[1]) for p in P for h in (0, 7.5)], [(i, h) for i in range(len(P)) for h in (0, 1)], (.98, .98, .98))
    A = [np.array([*(o[[0, 2]] + u * x + ade * v)]) for v in np.arange(-96, 97, 24.0) for x in (50, 56)]; e.tira('hormigon', [(p[0], RIO_Y + 13.8, p[1]) for p in A], [(i // 2, i % 2) for i in range(len(A))], (.7, .68, .64))
    for v in (-40, 0, 40): q = o[[0, 2]] + u * 53 + ade * v; M = Marco((q[0], RIO_Y - 3, q[1]), t.rumbo(rt.A3_RIO)); e.nodo(8); e.caja('sillarejo', M, -4.4, 4.4, -1.5, 1.5, 0, 16.4, 6, 6)
    r = np.random.RandomState(3); n = 0
    for x in np.arange(-640, 640, 11.0):                        # la chopera de las orillas
        for d in (-58, 58, 69):
            if abs(x + 8) < 46 or 34 < x < 74 or r.rand() < .3: continue
            p = E(x + r.uniform(-3, 3)) + ade * (d + r.uniform(-4, 4)); al = r.uniform(12, 18); e.grupo(('ch', int(x) // 70, d > 0), 9); e.cruz('chopo', np.array([p[0], g.y(p) - .3, p[1]]), al * .3, al, r.uniform(.85, 1.05), r.uniform(0, 1.5)); n += 1
    print('puente: %d chopos' % n)


def paso_superior(e, t, g, s):
    """un paso sobre la autovia: tablero, pilas en la mediana y a los lados, barandilla y sus rampas de tierra"""
    M = Marco(t.p(s), t.rumbo(s)); w1 = OTRA[1] + 1.6; x0, x1 = -(t.ancho(s) + 2.1 + w1 + 9), t.ancho(s) + 11; h = 6.6; e.nodo(8); e.caja('hormigon', M, x0, x1, -4.4, 4.4, h, h + 1.5, 8, 4); e.tapa((30, 4), rect(M, x0, x1, -4, 4), M.y + h + 1.52, 8)
    e.tira('hormigon', [M.p(x, h, z) for x in (x0, x1) for z in (-4.4, 4.4)], [(x / 8, z) for x in (x0, x1) for z in (0, 1)], (.5, .49, .47))
    for z in (-4.4, 4.4): e.cuadro((25, 96), M.p(x0, h + 1.5, z), M.p(x1, h + 1.5, z), 1.1, (0, (x1 - x0) / 4, 0, 1), (.95, .95, .92))
    for x in (x0 + 5, -(t.ancho(s) + 2.1 + .9), x1 - 5):
        e.nodo(8)
        for z in (-2.8, 2.8): e.prisma('hormigon', circulo(M, x, z, .55, 6), M.y - 1.5, M.y + h, 3, 8)
    for sg, x in ((-1, x0), (1, x1)):                           # las rampas
        e.nodo(9); L = 62; y1 = h + 1.5; f = min(-1.0, min(g.y(M.q(x + sg * L, z)) for z in (-5, 5)) - M.y - .5)
        for z in (-4.6, 4.6): Q = [M.p(x, -5, z * 2.6), M.p(x, y1, z), M.p(x + sg * L, f, z * 1.2), M.p(x + sg * L, f, z)]; e.tira('monteB', Q, [(0, 0), (0, .5), (2, 0), (2, .05)], (.95, .93, .88))
        e.tira('monteB', [M.p(x, -5, -12), M.p(x, y1, -4.6), M.p(x, -5, 12), M.p(x, y1, 4.6)], [(0, 0), (.25, .5), (.9, 0), (.65, .5)], (.86, .84, .79)); e.tira((30, 4), [M.p(x, y1, -4.6), M.p(x, y1, 4.6), M.p(x + sg * L, f, -4.6), M.p(x + sg * L, f, 4.6)], [(0, 0), (0, 1), (1.3, 0), (1.3, 1)], (.95, .95, .95))


def portico(e, t, s, tx, filas, n=4, ancho=6.4, alto=1.8, x0=None):
    e.nodo(8); a = t.ancho(s) + 2.8; M = Marco(t.p(s), t.rumbo(s)); h = 6.3; L = -a if x0 is None else x0
    for x in {L, a}: e.prisma('hormigon', rect(M, x - .2, x + .2, .1, .5), M.y - .5, M.y + h + 2.4, 1, 8, tono=1.05)
    for y in (h + .3, h + 1.7): e.caja('hormigon', M, L, a, .15, .42, y, y + .3, 8, 1, tono=1.05)
    for i, q in enumerate(filas): x = (L + a) / 2 + (i - (len(filas) - 1) / 2) * (ancho + .6); e.cuadro(tx, M.p(x - ancho / 2, h, 0), M.p(x + ancho / 2, h, 0), alto * 1.2, (0, 1, 1 - (q + 1) / n, 1 - q / n), (1, 1, 1))


def cartel(e, t, s, tx, q, n=4, ancho=4.6, alto=1.3, sg=1):
    """un panel lateral sobre dos postes"""
    e.nodo(7); M = Marco(t.p(s, sg * (t.ancho(s) + 6.2), -.3), t.rumbo(s) + sg * -.10); e.cuadro(tx, M.p(-ancho / 2, 2.6, 0), M.p(ancho / 2, 2.6, 0), alto, (0, 1, 1 - (q + 1) / n, 1 - q / n), (1, 1, 1))
    for x in (-ancho * .32, ancho * .32): e.cuadro((30, 125), M.p(x - .1, -.6, .06), M.p(x + .1, -.6, .06), 4.2, (0, .2, 0, 1), (.8, .8, .8))


# ---------------------------------------------------------------- lo que se ve
def molino(e, M, k=1.0, giro=0.0):
    """un molino de La Mancha: cuerpo cilindrico encalado, caperuza conica y las cuatro aspas, delante"""
    e.nodo(10); n = 12; a, b = circulo(M, 0, 0, 3.7 * k, n), circulo(M, 0, 0, 3.15 * k, n); h = 8.2 * k; f = 2
    for i in range(n):
        p, q, p2, q2 = a[i], a[(i + 1) % n], b[i], b[(i + 1) % n]; m = (np.array(p) + q) / 2 - M.o; c = luz(np.array([m[0], 0, m[1]]) / np.hypot(*m)); u0, u1 = ((i + 3.5) % n) / n, ((i + 3.5) % n + 1) / n
        e.tira('molino', [(p[0], M.y - 1, p[1]), (p2[0], M.y + h, p2[1]), (q[0], M.y - 1, q[1]), (q2[0], M.y + h, q2[1])], [(u0, 0), (u0, 1), (u1, 0), (u1, 1)], c)
    e.prisma('cono', circulo(M, 0, 0, 3.7 * k, n), M.y + h - .1, M.y + h + 3.9 * k, 2.4, 4 * k, pol2=circulo(M, 0, 0, .12, n)); e.nodo(11); y = h + 1.0 * k; r = 8.6 * k; c, s = np.cos(giro), np.sin(giro); z = -4.6 * k
    e.tira('aspas', [M.p(x * c - w * s, y + x * s + w * c, z) for x, w in ((-r, -r), (-r, r), (r, -r), (r, r))], [(0, 0), (0, 1), (1, 0), (1, 1)], (1, 1, 1)); e.caja('cono', M, -.22, .22, -4.6 * k, -2, y - .22, y + .22, 2, 2); e.cuadro('cono', M.p(0, .6, 9.5 * k), M.p(0, h, 3 * k), .35, (0, 1, 0, .1), (.8, .7, .6))


def toro(e, M, k=1.0):
    e.nodo(11); L, H = 15.5 * k, 15.5 * k; e.cuadro('toro', M.p(-L / 2, -1.7 * k, 0), M.p(L / 2, -1.7 * k, 0), H, (0, 1, 0, 1), (1, 1, 1))
    for x in (-3.4, 0, 3.6): e.tira('cono', [M.p(x * k, -1, 7 * k), M.p(x * k + .35, -1, 7 * k), M.p(x * k, 9 * k, .1), M.p(x * k + .35, 9 * k, .1)], [(0, 0), (.1, 0), (0, 1), (.1, 1)], (.42, .42, .45))


def torre(e, M, x, z, r, y0, h, tx='sillarejo', n=10, alm=True):
    c = circulo(M, x, z, r, n); e.prisma(tx, c, M.y + y0, M.y + y0 + h, 6, 6, base=.8); e.tapa(tx, c, M.y + y0 + h, 6, .8)
    if alm: e.prisma('almenas', circulo(M, x, z, r + .35, n), M.y + y0 + h - 1.0, M.y + y0 + h + 1.8, 3.6, 2.8)


def castillo(e, M, k=1.0):
    """fortaleza de planta cuadrada: cuatro cubos en las esquinas, la del homenaje mayor, y la puerta entre dos torres"""
    a, h = 17 * k, 11 * k; e.nodo(11); e.caja('sillarejo', M, -a, a, -a, a, -18, h, 6, 6, base=.85); e.caja('almenas', M, -a - .3, a + .3, -a - .3, a + .3, h - 1, h + 1.9, 3.8, 2.9)
    for x, z, r, w in ((-a, -a, 4.6, 15), (a, -a, 4.6, 15), (a, a, 4.6, 14), (-a, a, 6.4, 22)): e.nodo(11); torre(e, M, x, z, r * k, -18, w * k + 18)
    e.nodo(11)
    for x in (-4, 4): torre(e, M, x * k, -a, 2.4 * k, -18, 13 * k + 18, n=8)
    e.cuadro('cono', M.p(-1.7 * k, -.5, -a - .15), M.p(1.7 * k, -.5, -a - .15), 5 * k, (0, 1, 0, 1), (.35, .32, .3))


def casa(e, M, an, fo, al, tx='casas', rep=None):
    """una casa encalada con tejado a dos aguas"""
    e.caja(tx, M, 0, an, 0, fo, -1.2, al, 14 if tx == 'casas' else 6, al + 1.2, base=1.0); h = al + min(2.4, fo * .24); y = al - .05; v = .45
    for z0, z1 in ((-v, fo / 2), (fo + v, fo / 2)): e.tira('teja', [M.p(-v, y - .12, z0), M.p(-v, h, z1), M.p(an + v, y - .12, z0), M.p(an + v, h, z1)], [(0, 0), (0, 1.6), (an / 3, 0), (an / 3, 1.6)], (1.0, .98, .95) if z0 < fo / 2 else (.8, .78, .76))
    for x in (0, an): e.tira('cal', [M.p(x, al, 0), M.p(x, h, fo / 2), M.p(x, al, fo)], [(0, 0), (.5, 1), (1, 0)], (.95, .94, .9))


def iglesia(e, M, k=1.0):
    e.nodo(11); casa(e, Marco(M.p(-4, 0, 3), M.ang), 9 * k, 24 * k, 8 * k, 'sillarejo'); e.caja('sillarejo', M, -4 * k, 2 * k, -2 * k, 4 * k, -1, 19 * k, 6, 6); e.caja('cono', M, -2.2 * k, .2 * k, -2.05 * k, -2 * k, 13.6 * k, 16.8 * k, 2, 3, tono=.4); q = lambda d: rect(M, -4 * k - d, 2 * k + d, -2 * k - d, 4 * k + d)
    e.prisma('teja', q(.4), M.y + 19 * k, M.y + 25 * k, 3, 4, pol2=q(-2.95 * k)); e.cuadro('cono', M.p(-1.1 * k, 25 * k, 1 * k), M.p(-.9 * k, 25 * k, 1 * k), 2, (0, 1, 0, 1), (.3, .3, .3))


def pueblo(e, g, s, d0, l0, n, r, torre_=True, ancho=62, fondo=40):
    """casas apinadas en torno a la iglesia"""
    t = g.t; k = 0; O = g.cara(s, d0, l0); a = O.ang; ux, uz = np.array([np.cos(a), -np.sin(a)]), np.array([-np.sin(a), -np.cos(a)])
    if torre_: iglesia(e, O, 1.35)
    puestos = [np.array([0.0, 0.0])]
    for _ in range(n * 12):
        q = np.array([r.uniform(-ancho, ancho), r.uniform(-fondo, fondo)]); P = O.o + ux * q[0] + uz * q[1]
        if k == n or min(np.hypot(*(q - p)) for p in puestos) < 15 or g.libre(P) < 17: continue
        puestos.append(q); e.grupo(('pu', s, int(q[0]) // 45), 10); an, fo = r.uniform(10, 16), r.uniform(8, 11); M = Marco((P[0], g.y(P), P[1]), a + r.uniform(-.25, .25)); casa(e, M, an, fo, r.uniform(4.4, 7.4)); k += 1


def tinaja(e, M, x, z, h=3.4):
    P = [(.34, 0), (.78, .28), (1.0, .55), (.86, .82), (.42, 1.0)]
    for (r0, y0), (r1, y1) in zip(P[:-1], P[1:]): e.prisma('tinaja', circulo(M, x, z, r0 * h * .36, 8), M.y + y0 * h, M.y + y1 * h, 2, 2, pol2=circulo(M, x, z, r1 * h * .36, 8))


def bodega(e, g, M):
    e.nodo(10); casa(e, M, 34, 13, 6.4, 'cal'); e.nodo(10); casa(e, Marco(M.p(36, 0, 2), M.ang), 14, 10, 4.4)
    e.nodo(9); e.cuadro('bodega', M.p(8, 3.3, -.12), M.p(18, 3.3, -.12), 2.4, (0, 1, 0, 1), (1, 1, 1)); [e.cuadro('cono', M.p(x, -1, -.1), M.p(x + 3.2, -1, -.1), 4.0, (0, 1, 0, 1), (.62, .42, .3)) for x in (3, 22, 28)]
    e.nodo(9); [tinaja(e, M, x, -6 - (i % 2) * 2.4) for i, x in enumerate((2, 6, 10, 15, 20, 25, 30))]


def servicio(e, g, s, l):
    """el area de servicio: marquesina con surtidores, la venta y el poste con el rotulo"""
    t = g.t; M = Marco(t.p(s, l, -.9), t.rumbo(s) + (-np.pi / 2 if l > 0 else np.pi / 2)); e.nodo(9); e.tapa((30, 4), rect(M, -40, 44, -16, 34), M.y + .1, 9); e.caja('hormigon', M, -13, 13, -4, 6, 5.0, 6.2, 8, 2, techo='hormigon')
    e.cuadro('gasolina', M.p(-13, 5.0, -4.1), M.p(13, 5.0, -4.1), 1.25, (0, 2, 0, 1), (1, 1, 1)); [e.cuadro('gasolina', M.p(x, 5.0, 6 if x < 0 else -4), M.p(x, 5.0, -4 if x < 0 else 6), 1.25, (0, 1, 0, 1), (.9, .9, .9)) for x in (-13.1, 13.1)]
    e.tira('hormigon', [M.p(x, 4.98, z) for x in (-13, 13) for z in (-4, 6)], [(0, 0), (0, 1), (3, 0), (3, 1)], (.72, .72, .72))
    for x in (-8, 0, 8): e.nodo(8); e.prisma('hormigon', rect(M, x - .3, x + .3, .7, 1.3), M.y, M.y + 5, 2, 4); e.caja('gasolina', M, x - 2.2, x - 1.1, .6, 1.4, .1, 2, 3, 2, techo='hormigon'); e.caja('gasolina', M, x + 1.1, x + 2.2, .6, 1.4, .1, 2, 3, 2, techo='hormigon')
    N = Marco(M.p(-19, 0, 15), M.ang); e.nodo(9); casa(e, N, 38, 12, 5.4); e.cuadro('venta', N.p(10, 5.6, -.6), N.p(28, 5.6, -.6), 2.6, (0, 1, 0, 1), (1, 1, 1)); e.nodo(9); e.prisma('hormigon', rect(M, -31, -29.8, -12, -11.2), M.y, M.y + 13, 2, 6); K = Marco(M.p(-30.4, 9.5, -11.6), t.rumbo(s)); e.cuadro('gasolina', K.p(-4, 0, -.7), K.p(4, 0, -.7), 2.4, (0, 1, 0, 1), (1, 1, 1)); e.cuadro('gasolina', K.p(-4, 0, .7), K.p(4, 0, .7), 2.4, (1, 0, 0, 1), (.8, .8, .8))


def aerogenerador(e, g, s, l, giro):
    p = g.p(s, l); M = Marco(p, giro); e.nodo(12); e.prisma('cal', circulo(M, 0, 0, 1.7, 6), M.y - 2, M.y + 56, 4, 20, pol2=circulo(M, 0, 0, .9, 6)); e.caja('cal', M, -1.2, 1.2, -3, 4, 55, 57.6, 4, 4); a = giro * 3; r = 30; c, w = np.cos(a), np.sin(a); e.tira('helice', [M.p(x * c - y * w, 56.4 + x * w + y * c, -3.4) for x, y in ((-r, -r), (-r, r), (r, -r), (r, r))], [(0, 0), (0, 1), (1, 0), (1, 1)], (1, 1, 1))


def paca(e, M):
    c = circulo(M, 0, 0, 1, 9); n = 9; P = [M.p(x, 1.3 + 1.3 * np.sin(a), 1.3 * np.cos(a)) for a in np.linspace(0, 2 * np.pi, n + 1) for x in (-1, 1)]; e.tira('rastrojo', P, [(i // 2 / 5, i % 2 / 4) for i in range(len(P))], [luz(np.array([0, np.sin(a), 0])) for a in np.linspace(0, 2 * np.pi, n + 1) for _ in (0, 1)])
    for x in (-1, 1): e.tira('cereal', [M.p(x, 1.3 + 1.3 * np.sin(a), 1.3 * np.cos(a)) for i in range(5) for a in ((i * 2 * np.pi / 9), (-(i + 1) * 2 * np.pi / 9))][:9], [(i / 18, i / 18) for i in range(9)], (.92, .88, .78))


def caseria(e, g, s, sg, r):
    """una casa de labor junto a la carretera: la casa, el pajar, un par de tinajas y su arbol"""
    d = g.t.ancho(s) + 2.6 + (OTRA[1] + 1.6 if sg < 0 else 0); M = g.marco(s, sg * (d + 13), np.pi / 2 * (1 if sg < 0 else -1) + r.uniform(-.2, .2))
    if g.libre(M.o) < 10: return 0
    e.nodo(9); al = r.uniform(4.6, 6.6); casa(e, M, 15, 8.5, al); N = Marco(M.p(-13, 0, 3), M.ang); casa(e, N, 10, 7, 3.6, 'cal'); [tinaja(e, M, x, -2.4, 2.6) for x in (3.4, 11.8)]; e.cruz('encina', np.array(M.p(20, -.3, 2)), 7.5, 8.5, 1, .4); return 1


def arboledas(e, g):
    """los arboles de la orilla, en fila: son los que dan la velocidad"""
    t = g.t; r = np.random.RandomState(23); n = 0
    for a, b, l, c, paso, d in ARBOLEDAS:
        for s in np.arange(a, b, paso):
            for sg in (-1, 1) if l == 0 else (l,):
                q = sg * (t.ancho(s) + 2.6 + d + (OTRA[1] + 1.6 if sg < 0 else 0))
                if abs(t.hueco(s, q)) < abs(q) - .5 or any(abs(s - x) < 16 for x in PASOS): continue
                al = r.uniform(12, 16) if c == 'chopo' else r.uniform(8.5, 11); p = t.p(s, q, -1.2); e.grupo(('ar', int(s) // 48, sg), 9); e.cruz(c, p, al * (.3 if c == 'chopo' else .95), al, r.uniform(.88, 1.05), t.rumbo(s) * -1 + .6); n += 1
    print('arboledas: %d' % n)


def campo(e, t, g):
    """las plantas de cerca, segun el cultivo de cada lado"""
    r = np.random.RandomState(17); n = 0; w1 = OTRA[1] + 1.6
    for s in range(24, t.largo - 40, 12):
        if en_puente(s, 40) or any(abs(s - q) < 26 for q in PASOS): continue
        for sg in (-1, 1):
            c = cultivo(s, sg); d0 = t.ancho(s) + 2.1 + (w1 if sg < 0 else 0)
            if 3600 < s < 3730 and sg > 0 or any(abs(s - q) < 26 and sg == z for q, z in CASERIAS): continue
            def pon(tx, d, al, an, k=1.0):
                l = sg * (d0 + d)
                if abs(t.hueco(s, l)) < abs(l) - 3 or g.libre(g.t.p(s, l)[[0, 2]]) < d - 4: return
                e.grupo(('v', s // 48, sg, d > 28), 9 if al > 3 else 8); e.cruz(tx, g.p(s + r.uniform(-4, 4), l, -.25), an, al, r.uniform(.88, 1.06), r.uniform(0, 1.5))
            if c == 'vina':                                     # hileras a lo largo de la carretera
                for d in (9, 12.2, 15.4, 18.6, 23):
                    a, b = (g.p(q, t.hueco(q, sg * (d0 + d)), -.2) for q in (s, s + 12)); a[1], b[1] = (max(p[1], t.p(q)[1] - .3 - (d - 7) * 4.1 / 23 - .15) for p, q in ((a, s), (b, s + 12))); e.grupo(('v', s // 48, sg, d > 28), 8); e.cuadro('cepas', a, b, 1.75, (0, 2.6, 0, 1), (1.0, 1.0, .96)); n += 1
            elif c == 'girasol':
                for d in (9, 11.5, 14, 17):
                    a, b = (t.p(q, sg * (d0 + d), -.4 - max(0, d - 7) * 4.1 / 23) for q in (s, s + 12)); e.grupo(('v', s // 48, sg, 0), 8); e.cuadro('girasoles', a, b, 2.0, (0, 3, 0, 1), (1, 1, .97)); n += 1
            elif c == 'olivar':
                for d in (11, 21, 31) if s % 24 == 0 else (): pon('olivo', d, r.uniform(4.4, 5.6), r.uniform(4.8, 6)); n += 1
            elif c == 'monteB':
                for d in (r.uniform(8, 16), r.uniform(18, 34)):
                    if r.rand() < .62: a = r.uniform(5, 8.5); pon('encina' if r.rand() < .6 else 'pino', d, a, a * r.uniform(.9, 1.1)); n += 1
            elif c == 'rastrojo':
                if r.rand() < .30: l = sg * (d0 + r.uniform(12, 28)); e.grupo(('v', s // 48, sg, 1), 9); paca(e, g.marco(s, l, r.uniform(0, 3))); n += 1
            if c in ('cereal', 'arado', 'barbecho', 'rastrojo') and r.rand() < .30: a = r.uniform(6, 9); pon('encina', r.uniform(9, 26), a, a * 1.08); n += 1
    print('campo: %d plantas' % n)


def todo(e, t):
    g = terreno(e, t); horizonte(e, g); autovia(e, t, g); puente(e, t, g); r = np.random.RandomState(5); a = t.rumbo
    for s in PASOS: paso_superior(e, t, g, s)
    pueblo(e, g, 700, 172, 6, 13, r)                             # Tarancon, de frente al entrar en la curva
    M = g.cara(1290, 170, 0, h=-.6); e.nodo(11); e.caja('sillarejo', M, -5, 5, -5, 5, -3, 21, 6, 6); e.caja('almenas', M, -5.3, 5.3, -5.3, 5.3, 20, 23, 3.8, 3); e.caja('sillarejo', M, 5, 26, -1, 1, -5, 7, 6, 6, techo='sillarejo'); e.caja('sillarejo', M, -22, -5, -1, 1, -5, 5, 6, 6, techo='sillarejo')       # la torre de los Piquillos, en su cerro
    bodega(e, g, g.cara(1500, 134, -22, h=.8)); pueblo(e, g, 1740, 160, 0, 12, r)
    toro(e, g.cara(1960, 156, 0, h=-.4), 1.9); pueblo(e, g, 2200, 170, 0, 9, r, False, 50)
    # el cerro de los molinos: dos de frente al llegar y los demas alrededor, por dentro de la vuelta
    for i, (s, d, l, f) in enumerate(((2640, 150, -16, 0), (2640, 178, 14, 0), (2640, 136, 26, 0), (2930, 0, 60, -80), (3000, 0, 74, -90), (3060, 0, 62, -90), (3130, 0, 66, -90), (3040, 0, 112, -120))): molino(e, g.cara(s, d, l, f, h=-.5), 1.9, .3 * i)
    e.nodo(9); M = g.cara(2850, 0, 27, -70); e.cuadro('quijote', M.p(-7.5, -.3, 0), M.p(7.5, -.3, 0), 7.5, (0, 1, 0, 1), (1, 1, 1))
    servicio(e, g, 3665, t.ancho(3665) + 2.1 + 21); pueblo(e, g, 3930, 172, 0, 14, r)
    castillo(e, g.cara(4540, 170, 0, giro=.35, h=-1), 1.6); pueblo(e, g, 4360, 165, 0, 8, r, False, 46); pueblo(e, g, 5210, 172, 0, 12, r); molino(e, g.cara(5030, 150, -12, h=-.5), 1.9, .4); molino(e, g.cara(5030, 172, 16, h=-.5), 1.9, .9)
    k = sum(caseria(e, g, s, sg, r) for s, sg in CASERIAS); print('caserias: %d' % k); arboledas(e, g)
    for i, (s, l) in enumerate(((3330, -190), (3440, -170), (3550, -190), (3660, -165), (3770, -190), (3880, -210), (5480, -170), (5580, -190), (5690, -165), (5800, -190))): aerogenerador(e, g, s, l, a(s) + .5 + .13 * i)
    for s in range(200, t.largo - 100, 170):                     # la linea electrica
        p = sitio(t, s, 0, 70)
        if not en_puente(s, 60) and g.libre(p[[0, 2]]) > 40 and not 2600 < s < 3300 and not 4300 < s < 4800: e.nodo(11); p[1] = g.y(p[[0, 2]]) - .5; e.cruz('torreta', p, 6, 24, 1, a(s) + np.pi / 2, uno=False)
    for s, l in ((400, -40), (2290, -42), (3850, 30), (5120, -42)): e.nodo(9); u, v = g.p(s, l, -.1), g.p(s + 16, l * 1.1, -.1); e.cuadro('ovejas', u, v, 2.4, (0, 1, 0, 1), (1, 1, 1))
    portico(e, t, 210, 'rutaA', (0,)); portico(e, t, 860, 'rutaA', (1, 2)); portico(e, t, 3750, 'rutaB', (2, 1)); portico(e, t, 5420, 'rutaA', (0, 3)); portico(e, t, 5760, 'rutaB', (0, 1))
    for s, q in ((960, 0), (2560, 2), (3420, 3), (4300, 1)): cartel(e, t, s, 'rutaC', q)
    campo(e, t, g); return g
