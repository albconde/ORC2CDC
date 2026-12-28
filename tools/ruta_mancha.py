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
# cerros: s, desvio, alto, radio (m)
CERROS = [(1290, 190, 20, 85), (2430, 112, 18, 80), (3040, 142, 27, 105), (3190, 205, 25, 105), (2900, 230, 20, 110), (4600, 150, 34, 100),
          (700, -330, 22, 170), (1900, 360, 26, 180), (2500, -330, 24, 170), (3700, -380, 30, 190), (4300, 390, 26, 170), (5300, -330, 28, 170), (5700, 340, 24, 170)]
PARCELAS = ('cereal', 'cereal', 'rastrojo', 'arado', 'vina', 'olivar', 'barbecho', 'verde', 'girasol', 'cereal')
# (desde, hasta, lado o 0, cultivo) junto a la carretera
CULTIVOS = [(0, 500, 0, 'cereal'), (500, 960, -1, 'arado'), (500, 960, 1, 'olivar'), (960, 1300, 0, 'monteB'), (1300, 1960, 0, 'vina'), (1960, 2300, -1, 'cereal'), (1960, 2660, 1, 'rastrojo'), (2300, 2700, -1, 'olivar'),
            (2660, 3420, 1, 'monteB'), (2700, 3300, -1, 'cereal'), (3420, 4080, 1, 'girasol'), (3300, 3700, -1, 'barbecho'), (4080, 4380, -1, 'girasol'), (4380, 4900, 1, 'monteB'), (4380, 4900, -1, 'vina'), (4900, 5400, 0, 'cereal'), (5400, 6000, -1, 'olivar'), (5400, 6000, 1, 'rastrojo')]
OTRA = (10.0, 19.6)                                             # la otra calzada, a la izquierda: del borde de la nuestra a sus dos orillas (m)
PASOS = (560, 3560, 5120)                                       # pasos superiores


def lat_i(t, s, d): return -(t.ancho(s) + 2.1 + d)


# ---------------------------------------------------------------- terreno
class Terreno:
    """alturas en una rejilla de LADO m: junto a la carretera, algo por debajo de ella; lejos, lomas suaves y los CERROS"""
    def __init__(g, t):
        from scipy.spatial import cKDTree
        g.t = t; S = np.arange(0, t.largo + 1, 6.0); C = np.array([t.p(s) for s in S]); g.S, g.C = S, C; mar = LEJOS + 120
        lo = np.floor((C[:, [0, 2]].min(0) - mar) / LADO) * LADO; hi = C[:, [0, 2]].max(0) + mar; g.X, g.Z = np.arange(lo[0], hi[0], LADO), np.arange(lo[1], hi[1], LADO)
        G = np.stack(np.meshgrid(g.X, g.Z, indexing='ij'), -1); g.G = G; T = cKDTree(C[:, [0, 2]]); g.dc, g.ic = T.query(G); d, i = T.query(G.reshape(-1, 2), k=30); w = 1 / np.maximum(d, 25.0) ** 2
        base = ((C[:, 1][i] * w).sum(1) / w.sum(1)).reshape(g.dc.shape); x, z = G[..., 0], G[..., 1]
        n = 7 * np.sin(x / 210 + 1.1) * np.cos(z / 260) + 5 * np.sin(x / 95 - z / 140 + .6) + 3 * np.cos(z / 71 + x / 190); f = np.clip((g.dc - 60) / 260, 0, 1); f = f * f * (3 - 2 * f); H = base - 2.6 + f * (n + 6)
        for s, l, h, r in CERROS: p = t.p(s, l); k = np.hypot(x - p[0], z - p[2]) / r; H += h * np.exp(-k ** 2.6) * np.clip((g.dc - 30) / 45, 0, 1)
        a = t.p(rt.A3_RIO); q = t.rumbo(rt.A3_RIO); g.rio = (a, np.array([np.cos(q), -np.sin(q)])); ade = np.array([-np.sin(q), -np.cos(q)]); v = (G - a[[0, 2]]) @ ade; u = (G - a[[0, 2]]) @ g.rio[1]
        v = v - 30 * np.sin(u / 170) * np.clip(abs(u) / 120, 0, 1); g.v = v; k = np.clip((abs(v) - 48) / 46, 0, 1); k = k * k * (3 - 2 * k); H = np.where(abs(u) < 900, (RIO_Y - 2.6) * (1 - k) + H * k, H)
        g.H = H
    def y(g, p):
        """la altura del terreno en p (x, z), la de los triangulos"""
        i, j = (p[0] - g.X[0]) / LADO, (p[1] - g.Z[0]) / LADO; a, b = int(i), int(j); u, v = i - a, j - b; H = g.H; return float((1 - u) * (1 - v) * H[a, b] + u * (1 - v) * H[a + 1, b] + (1 - u) * v * H[a, b + 1] + u * v * H[a + 1, b + 1])
    def p(g, s, l, h=0.0): q = g.t.p(s, l); q[1] = g.y(q[[0, 2]]) + h; return q
    def marco(g, s, l, giro=0.0, h=0.0): return Marco(g.p(s, l, h), g.t.rumbo(s) + giro)


def mira(g, s, l, d):
    """un marco en (s, l) de cara a quien llega, d m antes"""
    p = g.p(s, l); c = g.t.p(s - d); return Marco(p, float(np.arctan2(c[0] - p[0], c[2] - p[2])))


def cultivo(s, sg):
    for a, b, l, c in CULTIVOS:
        if a <= s < b and l in (0, sg): return c
    return 'cereal'


def terreno(e, t):
    g = Terreno(t); X, Z, H, dc, ic = g.X, g.Z, g.H, g.dc, g.ic; r = np.random.RandomState(12); par = r.randint(len(PARCELAS), size=(len(X) // 4 + 2, len(Z) // 5 + 2)); n = 0
    a = t.rumbo(t.largo); fin = g.C[-1][[0, 2]]; ade = np.array([-np.sin(a), -np.cos(a)]); lad = np.array([-ade[1], ade[0]]); rel = g.G - fin; u, v = rel @ ade, rel @ lad; g.fuera = (u > -10) & (abs(v) < 130) & (u < 900) | (g.G[..., 1] > 8) & (abs(g.G[..., 0]) < 64) & (g.G[..., 1] < 170)
    dx, dz = np.gradient(H, LADO); N = np.stack([-dx, np.ones_like(H), -dz], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True); L = np.clip(.62 + .50 * np.maximum(0, N @ SOL), 0, 1.06)
    def lado(i, j): s = g.S[ic[i, j]]; q = g.G[i, j] - g.C[ic[i, j]][[0, 2]]; w = t.rumbo(s); return s, 1 if q @ np.array([np.cos(w), -np.sin(w)]) > 0 else -1
    def tex(i, j):
        k = np.s_[i:i + 2, j:j + 2]
        if abs(g.v[k]).min() < 80 and g.dc[k].min() < 900: return 'monteB'
        if np.ptp(H[k]) > 13: return 'monteB'
        if dc[k].min() < 130: return cultivo(*lado(i, j))
        return PARCELAS[par[(i + j // 9) // 4, j // 5]]
    for i in range(len(X) - 1):
        j = 0
        while j < len(Z) - 1:
            def vale(j): c = np.s_[i:i + 2, j:j + 2]; return dc[c].min() < LEJOS + 30 and dc[c].max() > 14 and not g.fuera[c].any()
            if not vale(j): j += 1; continue
            c = tex(i, j); j0 = j
            while j < len(Z) - 1 and vale(j) and j - j0 < 8 and tex(i, j) == c: j += 1
            K = [(i + a, b) for b in range(j0, j + 1) for a in (0, 1)]; e.grupo(('terreno', i // 6, j0 // 6), 12); m = 20.0 if c in ('vina', 'olivar') else 32.0
            e.tira(c, [(X[a], H[a, b], Z[b]) for a, b in K], [(X[a] / m, Z[b] / m) for a, b in K], [np.array([1, .985, .95]) * L[a, b] for a, b in K]); n += 1
    print('terreno: %d tiras' % n); return g


def horizonte(e, g):
    from madrid_fondo import curvas
    n = 0
    for p, cerrada in curvas(g.X, g.Z, g.dc - LEJOS):
        if cerrada: p = np.concatenate([p, p[:1]])
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; k = max(1, int(round(d[-1] / 420))); q = np.linspace(0, d[-1], k * 8 + 1); p = np.stack([np.interp(q, d, p[:, i]) for i in (0, 1)], 1)
        for b in range(k):
            r = p[b * 8:b * 8 + 9]; c = r - g.C[-1][[0, 2]]; a = g.t.rumbo(g.t.largo); u, v = c @ np.array([-np.sin(a), -np.cos(a)]), c @ np.array([np.cos(a), -np.sin(a)])
            if ((u > 0) & (u < 480) & (abs(v) < 130)).all(): continue
            e.nodo(12); e.tira('telon_lomas', [(x, g.y((x, z)) + o, z) for x, z in r for o in (-6, 28)], [(o / 8, v) for o in range(9) for v in (0, 1)], (1, 1, 1)); n += 1
    # la sierra, detras: un anillo convexo (visto desde dentro no se pliega nunca), mas alto cuanto mas lejos queda de la carretera
    from scipy.spatial import ConvexHull, cKDTree
    c = np.concatenate([g.C[:, [0, 2]] + (LEJOS + 110) * np.array([np.cos(a), np.sin(a)]) for a in np.arange(24) * np.pi / 12]); q = c[ConvexHull(c).vertices]; q = np.concatenate([q, q[:1]]); d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    k = int(round(d[-1] / 620)); s = np.linspace(0, d[-1], k * 4 + 1); p = np.stack([np.interp(s, d, q[:, i]) for i in (0, 1)], 1); D, I = cKDTree(g.C[:, [0, 2]]).query(p); al = 150 * np.maximum(1, D / 640) ** .7; y = g.C[I, 1] - 22; al, y = (np.convolve(np.concatenate([v[-7:-1], v, v[1:7]]), np.ones(13) / 13, 'valid') for v in (al, y))
    for b in range(k): e.nodo(12); w = range(b * 4, b * 4 + 5); e.tira('telon_sierra', [(p[i, 0], y[i] + o * al[i], p[i, 1]) for i in w for o in (0, 1)], [((i - b * 4) / 4, o) for i in w for o in (0, 1)], (1, 1, 1))
    print('horizonte: %d panos y %d de sierra' % (n, k))


# ---------------------------------------------------------------- la autovia
def en_puente(s, m=0): return PUENTE[0] - m < s < PUENTE[1] + m


def autovia(e, t, g):
    import madrid as md
    C = sorted(set(list(range(0, t.largo, 64)) + [t.largo, *PUENTE])); w0, w1 = OTRA; cu = luz(np.array([0, 1.0, 0]))
    for s0, s1 in zip(C[:-1], C[1:]):
        pu = en_puente((s0 + s1) / 2); e.nodo(6); md.calzada(e, t, s0, s1); e.nodo(6)
        f = [lambda s, d=d: lat_i(t, s, d) for d in (0, w0 - 1.6, w0, (w0 + w1) / 2, w1, w1 + 1.6)]
        banda(e, t, 'hormigon' if pu else 'cuneta', s0, s1, f[0], f[1], .02, .02, lambda s, l: (s / 9, l), paso=16)       # la mediana
        for a, b in ((1, 2), (4, 5)): banda(e, t, (30, 4), s0, s1, f[a], f[b], .02, .02, lambda s, l: (s / 48, l), paso=16)
        for a, b in ((2, 3), (3, 4)): banda(e, t, (30, 5), s0, s1, f[a], f[b], .02, .02, lambda s, l, a=a: ((a - 2 + l) * .5, s / 48), paso=16)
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
        e.grupo(('m', s // 72)); al = 1.7 + .5 * ((s * 7) % 5) / 5; e.cuadro('adelfas', t.p(s, lat_i(t, s, 4.2), 0), t.p(s + 6, lat_i(t, s + 6, 4.2), 0), al, (0, 1, 0, 1), (.98, .98, .95)); k += 1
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
    for x in (x0 + 5, -(t.ancho(s) + 2.1 + 4.2), x1 - 5):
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
    a, h = 17 * k, 11 * k; e.nodo(11); e.caja('sillarejo', M, -a, a, -a, a, -6, h, 6, 6, base=.85); e.caja('almenas', M, -a - .3, a + .3, -a - .3, a + .3, h - 1, h + 1.9, 3.8, 2.9)
    for x, z, r, w in ((-a, -a, 4.6, 15), (a, -a, 4.6, 15), (a, a, 4.6, 14), (-a, a, 6.4, 22)): e.nodo(11); torre(e, M, x, z, r * k, -6, w * k + 6)
    e.nodo(11)
    for x in (-4, 4): torre(e, M, x * k, -a, 2.4 * k, -6, 13 * k + 6, n=8)
    e.cuadro('cono', M.p(-1.7 * k, -.5, -a - .15), M.p(1.7 * k, -.5, -a - .15), 5 * k, (0, 1, 0, 1), (.35, .32, .3))


def casa(e, M, an, fo, al, tx='casas', rep=None):
    """una casa encalada con tejado a dos aguas"""
    e.caja(tx, M, 0, an, 0, fo, -1.2, al, 14 if tx == 'casas' else 6, al + 1.2, base=1.0); h = al + min(2.4, fo * .24); y = al - .05; v = .45
    for z0, z1 in ((-v, fo / 2), (fo + v, fo / 2)): e.tira('teja', [M.p(-v, y - .12, z0), M.p(-v, h, z1), M.p(an + v, y - .12, z0), M.p(an + v, h, z1)], [(0, 0), (0, 1.6), (an / 3, 0), (an / 3, 1.6)], (1.0, .98, .95) if z0 < fo / 2 else (.8, .78, .76))
    for x in (0, an): e.tira('cal', [M.p(x, al, 0), M.p(x, h, fo / 2), M.p(x, al, fo)], [(0, 0), (.5, 1), (1, 0)], (.95, .94, .9))


def iglesia(e, M, k=1.0):
    e.nodo(11); casa(e, Marco(M.p(-4, 0, 3), M.ang), 9 * k, 24 * k, 8 * k, 'sillarejo'); e.caja('sillarejo', M, -4 * k, 2 * k, -2 * k, 4 * k, -1, 19 * k, 6, 6); e.caja('cono', M, -2.2 * k, .2 * k, -2.05 * k, -2 * k, 13.6 * k, 16.8 * k, 2, 3, tono=.4); q = lambda d: rect(M, -4 * k - d, 2 * k + d, -2 * k - d, 4 * k + d)
    e.prisma('teja', q(.4), M.y + 19 * k, M.y + 25 * k, 3, 4, pol2=q(-2.95 * k)); e.cuadro('cono', M.p(-1.1 * k, 25 * k, 1 * k), M.p(-.9 * k, 25 * k, 1 * k), 2, (0, 1, 0, 1), (.3, .3, .3))


def pueblo(e, g, s, l, n, r, torre_=True, ancho=90):
    """casas apinadas en torno a la iglesia"""
    t = g.t; k = 0
    if torre_: iglesia(e, g.marco(s, l, .3), 1.0)
    puestos = [np.array([0.0, 0.0])]
    for _ in range(n * 12):
        q = np.array([r.uniform(-ancho, ancho), r.uniform(-34, 34)])
        if k == n or min(np.hypot(*(q - p)) for p in puestos) < 15.5: continue
        puestos.append(q); e.grupo(('pu', s, int(q[0]) // 45), 10); an, fo = r.uniform(10, 16), r.uniform(8, 11); M = g.marco(s + q[0], l + q[1], (np.pi / 2 if l > 0 else -np.pi / 2) * (1 if r.rand() < .7 else 0) + r.uniform(-.2, .2)); casa(e, M, an, fo, r.uniform(3.6, 6.2)); k += 1


def tinaja(e, M, x, z, h=3.4):
    P = [(.34, 0), (.78, .28), (1.0, .55), (.86, .82), (.42, 1.0)]
    for (r0, y0), (r1, y1) in zip(P[:-1], P[1:]): e.prisma('tinaja', circulo(M, x, z, r0 * h * .36, 8), M.y + y0 * h, M.y + y1 * h, 2, 2, pol2=circulo(M, x, z, r1 * h * .36, 8))


def bodega(e, g, s, l):
    M = g.marco(s, l, np.pi / 2 if l < 0 else -np.pi / 2); M = Marco((M.o[0], M.y + 1.0, M.o[1]), g.t.rumbo(s) + (np.pi / 2 if l < 0 else -np.pi / 2)); e.nodo(10); casa(e, M, 34, 13, 6.4, 'cal'); e.nodo(10); casa(e, Marco(M.p(36, 0, 2), M.ang), 14, 10, 4.4)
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


def campo(e, t, g):
    """las plantas de cerca, segun el cultivo de cada lado"""
    r = np.random.RandomState(17); n = 0; w1 = OTRA[1] + 1.6
    for s in range(24, t.largo - 40, 12):
        if en_puente(s, 40) or any(abs(s - q) < 26 for q in PASOS): continue
        for sg in (-1, 1):
            c = cultivo(s, sg); d0 = t.ancho(s) + 2.1 + (w1 if sg < 0 else 0)
            if 3770 < s < 3890 and sg > 0: continue
            def pon(tx, d, al, an, k=1.0):
                l = sg * (d0 + d)
                if abs(t.hueco(s, l)) < abs(l) - 3: return
                e.grupo(('v', s // 48, sg, d > 28), 9 if al > 3 else 8); e.cruz(tx, g.p(s + r.uniform(-4, 4), l, -.25), an, al, r.uniform(.88, 1.06), r.uniform(0, 1.5))
            if c == 'vina':                                     # hileras a lo largo de la carretera
                for d in (17, 20.2, 23.4, 26.6, 31, 36):
                    a, b = (g.p(q, t.hueco(q, sg * (d0 + d)), -.2) for q in (s, s + 12)); a[1], b[1] = (max(p[1], t.p(q)[1] - .3 - (d - 7) * 4.1 / 23 - .15) for p, q in ((a, s), (b, s + 12))); e.grupo(('v', s // 48, sg, d > 28), 8); e.cuadro('cepas', a, b, 1.75, (0, 2.6, 0, 1), (1.0, 1.0, .96)); n += 1
            elif c == 'girasol':
                for d in (9, 11.5, 14, 17):
                    a, b = (t.p(q, sg * (d0 + d), -.4 - max(0, d - 7) * 4.1 / 23) for q in (s, s + 12)); e.grupo(('v', s // 48, sg, 0), 8); e.cuadro('girasoles', a, b, 2.0, (0, 3, 0, 1), (1, 1, .97)); n += 1
            elif c == 'olivar':
                for d in (14, 25, 36, 47) if s % 24 == 0 else (): pon('olivo', d, r.uniform(4.4, 5.6), r.uniform(4.8, 6)); n += 1
            elif c == 'monteB':
                for d in (r.uniform(11, 24), r.uniform(30, 62)):
                    if r.rand() < .6: a = r.uniform(4.4, 7.5); pon('encina' if r.rand() < .6 else 'pino', d, a, a * r.uniform(.9, 1.1)); n += 1
            elif c == 'rastrojo':
                if r.rand() < .30: l = sg * (d0 + r.uniform(24, 50)); e.grupo(('v', s // 48, sg, 1), 9); paca(e, g.marco(s, l, r.uniform(0, 3))); n += 1
            if c in ('cereal', 'arado', 'barbecho', 'rastrojo') and r.rand() < .14: a = r.uniform(6, 8.5); pon('encina', r.uniform(14, 48), a, a * 1.08); n += 1
    print('campo: %d plantas' % n)


def todo(e, t):
    g = terreno(e, t); horizonte(e, g); autovia(e, t, g); puente(e, t, g); r = np.random.RandomState(5)
    for s in PASOS: paso_superior(e, t, g, s)
    M = g.marco(1290, 190, -np.pi / 2 - .3); e.nodo(11); e.caja('sillarejo', M, -4, 4, -4, 4, -3, 15, 6, 6); e.caja('almenas', M, -4.2, 4.2, -4.2, 4.2, 14, 16.4, 3.6, 2.4); e.caja('sillarejo', M, 4, 20, -.8, .8, -3, 5, 6, 6, techo='sillarejo'); e.caja('sillarejo', M, -15, -4, -.8, .8, -3, 3.4, 6, 6, techo='sillarejo')       # la torre de los Piquillos, en su cerro
    pueblo(e, g, 1360, 112, 15, r); bodega(e, g, 1700, -78)
    toro(e, mira(g, 2430, 108, 260), 1.75)
    for i, (s, l) in enumerate(((2905, 116), (2960, 142), (3010, 128), (3062, 150), (3118, 140), (3172, 168), (3225, 160))): molino(e, mira(g, s, l, 150), 1.75, .3 * i)
    e.nodo(9); M = Marco(g.p(2842, 62), t.rumbo(2842) - .25); e.cuadro('quijote', M.p(-6.5, -.3, 0), M.p(6.5, -.3, 0), 6.5, (0, 1, 0, 1), (1, 1, 1))
    servicio(e, g, 3830, t.ancho(3830) + 2.1 + 24); pueblo(e, g, 3690, -170, 12, r); castillo(e, g.marco(4600, 150, -np.pi / 2 - .5), 1.25); pueblo(e, g, 4500, 96, 9, r, False, 60); pueblo(e, g, 5330, 150, 12, r)
    for i, (s, l) in enumerate(((3380, -330), (3500, -350), (3620, -385), (3740, -390), (3860, -380), (3980, -350), (5200, -300), (5300, -330), (5420, -335), (5540, -310))): aerogenerador(e, g, s, l, t.rumbo(s) + .5 + .13 * i)
    for s in range(200, t.largo - 100, 170):                     # la linea electrica
        if not en_puente(s, 60): e.nodo(11); p = g.p(s, 86 if not 2350 < s < 3300 and not 4400 < s < 4800 else -92, -.5); e.cruz('torreta', p, 6, 24, 1, t.rumbo(s) + np.pi / 2, uno=False)
    for s, l in ((2120, -62), (5010, 66)): e.nodo(9); a, b = g.p(s, l, -.1), g.p(s + 16, l * 1.1, -.1); e.cuadro('ovejas', a, b, 2.3, (0, 1, 0, 1), (1, 1, 1))
    portico(e, t, 210, 'rutaA', (0,)); portico(e, t, 860, 'rutaA', (1, 2)); portico(e, t, 4960, 'rutaB', (2, 1)); portico(e, t, 5330, 'rutaA', (0, 3)); portico(e, t, 5700, 'rutaB', (0, 1))
    for s, q in ((960, 0), (2700, 2), (3500, 3), (4260, 1)): cartel(e, t, s, 'rutaC', q)
    campo(e, t, g); return g
