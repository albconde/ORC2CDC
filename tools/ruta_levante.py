"""ruta_levante.py: el LEVANTE, cuarta etapa de la RUTA ESPANOLA (docs/RUTA_ESPANOLA.md): SEG70.DAT. De Murcia a Valencia por la costa,
con el mar a la derecha: el palmeral y la dama de Elche, Alicante y su castillo, Benidorm, el Puig Campana, el penon de Ifach, Altea,
Denia y el Montgo, Xativa, el Jucar, Cullera y la Albufera. Todo hecho aqui. Trazado: ruta_traza.lv; texturas: ruta_tex_lv.py; piezas
de base: madrid.py, ruta_mancha.py y ruta_murcia.py. De aqui salen tambien el mar y el viaducto de ruta_valencia.py."""
import sys
import numpy as np
import ruta_traza as rt, ruta_mancha as rm, ruta_murcia as mu
from madrid import Marco, luz, rango, banda, cruzan
from madrid_mon import circulo, rect, cupula
from ruta_mancha import sitio, cartel, portico

YO = sys.modules[__name__]
TARDE = False                                                   # (cielo azul: es la costa)
MAR, RIO_Y = -7.0, -6.5                                         # el nivel del mar y el del Jucar
PUENTE = rt.LV_PUENTE; RIO = rt.LV_RIO
C0, C1 = 1190, 2640                                             # Alicante y Benidorm: paseo a la derecha, casas a la izquierda
COSTA = ((0, 760), (960, 760), (1230, 104), (2650, 96), (2820, 128), (4300, 118), (4440, 150), (4700, 118), (5560, 92), (5760, 240), (6000, 260))      # a cuanto queda el agua
LAGUNA = 4470                                                   # desde aqui, a la derecha, no es el mar: es la Albufera
CERROS = [(1150, 235, 0, 12, 120), (2100, 205, 0, 8, 110), (3080, 185, 0, 24, 96), (3570, 200, 0, 30, 92), (4050, 215, -20, 38, 112), (4720, 205, 0, 44, 116), (2590, 230, 0, 16, 120), (700, 0, -330, 26, 170), (1700, 0, -380, 40, 190), (2950, 0, -330, 46, 180), (3330, 0, -300, 40, 160), (4330, 0, -340, 34, 170), (3820, 150, 0, 11, 46), (3330, 156, 0, 12, 44)]
VISTAS = [(280, 180, 46), (500, 150, 30), (730, 165, 44), (930, 170, 50), (1150, 235, 90), (1640, 168, 42), (2100, 230, 84), (2590, 200, 60), (3080, 185, 60), (3570, 200, 60), (4050, 215, 70), (4720, 205, 70), (5200, 150, 60)]
# desde, hasta, lado o 0, lo que crece
HUERTA = [(0, 270, 1, 'huertoL'), (0, 270, -1, 'huertoN'), (270, 1190, 0, 'palmeral'), (2640, 3080, -1, 'monteB'), (2640, 3820, 1, 'costa'), (3080, 3420, -1, 'huertoL'), (3420, 4050, -1, 'huertoN'), (3820, 4060, 1, 'huertoN'), (4060, 4500, 1, 'costa'), (4050, 4500, -1, 'huertoL'),
          (4500, 4720, 1, 'arrozal'), (4500, 4960, -1, 'huertoN'), (4720, 5900, 1, 'arrozal'), (4960, 5900, -1, 'arrozal'), (5900, 6000, 0, 'huertoN')]
CAMPOS = ('huertoN', 'monteB', 'huertoL', 'huertoN', 'monteB')
ZONAS = [(1250, 1980, 'media', -1), (1990, 2630, 'playa', -1)]
EST = {'media': ('muA', 'muB', 'muE', 'muA', 'muE'), 'playa': ('hotA', 'hotB', 'muE', 'hotC')}
PLANTAS = {'media': (4, 8), 'playa': (7, 13)}


# ---------------------------------------------------------------- el mar
class Costa(rm.Terreno):
    """el terreno, con el mar a un lado (el derecho): costa, a cuantos m del eje esta el agua en cada s"""
    def __init__(g, t, cerros, rio, rio_y, izq, der, otra, llano, costa):
        super().__init__(t, cerros, rio, rio_y, izq, der, otra, llano); g.costa = costa; g.T = None; k = np.clip((g.a(g.G) + 46) / 74, 0, 1); k = k * k * (3 - 2 * k); H = g.H; H[:] = np.where(k > 0, np.minimum(H, H * (1 - k) + (MAR - 5.0) * k), H)
        q = H < MAR - 3; b = np.pad(q, 1, mode='edge'); g.hondo = np.logical_and.reduce([b[1 + i:b.shape[0] - 1 + i, 1 + j:b.shape[1] - 1 + j] for i in (-1, 0, 1) for j in (-1, 0, 1)])
    def a(g, P):
        """m mar adentro (negativo: tierra) de los puntos P (..., 2)"""
        if g.T is None:
            from scipy.spatial import cKDTree
            g.T = cKDTree(g.C[:, [0, 2]]); w = np.array([g.t.rumbo(s) for s in g.S]); g.R = np.stack([np.cos(w), -np.sin(w)], 1)
        i = g.T.query(P)[1]; return ((P - g.C[i][..., [0, 2]]) * g.R[i]).sum(-1) - np.interp(g.S[i], *zip(*g.costa))
    def mar(g, p, lejos=False):
        """agua hasta el horizonte (en el telon de cerca, la Albufera tiene otra orilla)"""
        p = np.asarray(p, float); s = g.S[g.T.query(p)[1]]; return bool(g.a(p) > (-140 if lejos else 0)) and (lejos or not g.laguna[0] < s < g.laguna[1])
    laguna = (9e9, 9e9); agua = MAR


def mar(e, t, g):
    """el agua: losas de 80 m cerca y de 320 lejos, hasta 2,6 km; y la rompiente"""
    from madrid_fondo import curvas
    n = 0; C = g.C[:, [0, 2]]
    for L, d0, d1, tx, m in ((80.0, -1, 560, 'mar', 46.0), (320.0, 420, 2600, 'marL', 150.0)):
        lo, hi = np.floor((C.min(0) - d1) / L) * L, C.max(0) + d1; X, Z = np.arange(lo[0], hi[0], L), np.arange(lo[1], hi[1], L); G = np.stack(np.meshgrid(X, Z, indexing='ij'), -1); A = g.a(G); D, I = g.T.query(G); S = g.S[I]; la = (S > g.laguna[0]) & (S < g.laguna[1]) & (D > 600)
        def vale(i, j): c = np.s_[i:i + 2, j:j + 2]; return A[c].max() > -60 and D[c].min() < d1 and D[c].max() > d0 and not la[c].any()
        for i in range(len(X) - 1):
            j = 0
            while j < len(Z) - 1:
                if not vale(i, j): j += 1; continue
                j0 = j
                while j < len(Z) - 1 and vale(i, j) and j - j0 < 6: j += 1
                K = [(i + a, b) for b in range(j0, j + 1) for a in (0, 1)]; e.nodo(12); y = MAR - (0 if L < 100 else .5); f = lambda a: np.array([.98, 1, .93]) * (1 - a) + np.array([.62, .80, 1.0]) * a if L < 100 else np.array([.80, .94, 1.0]) * (1 - a) + np.array([1, 1, 1]) * a
                e.tira(tx, [(X[a], y, Z[b]) for a, b in K], [(X[a] / m, Z[b] / m) for a, b in K], [f(float(np.clip(A[a, b] / 380 if L < 100 else (D[a, b] - 500) / 1200, 0, 1))) for a, b in K]); n += 1
    for p, cerrada in curvas(g.X, g.Z, g.H - MAR):              # la linea donde el agua toca la tierra
        p = np.concatenate([p, p[:1]]) if cerrada else p; d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        if d[-1] < 60: continue
        q = np.arange(0, d[-1], 20.0); p = np.stack([np.interp(q, d, p[:, i]) for i in (0, 1)], 1); u = np.gradient(p, axis=0); u /= np.hypot(*u.T)[:, None] + 1e-9; v = np.stack([-u[:, 1], u[:, 0]], 1)
        if np.mean(g.a(p + v * 14) > g.a(p - v * 14)) < .5: v = -v
        ok = (g.T.query(p)[0] < 420) & (g.a(p) > -60) & (g.a(p) < 90)
        for i in range(0, len(p) - 1, 8):
            w = range(i, min(i + 9, len(p)))
            if len(w) > 1 and ok[list(w)].all(): e.nodo(9); e.tira('espuma', [(*(p[k] + v[k] * o),)[:1] + (MAR + .16,) + (*(p[k] + v[k] * o),)[1:] for k in w for o in (-2, 8)], [(k * .7, o) for k in w for o in (0, 1)], (1, 1, 1))
    print('mar: %d losas' % n)


def flota(e, t, g, donde, r, tx='velero', al=(11, 17)):
    """barcos sueltos: donde = (s0, s1, cuantos, d0, d1), d desde la orilla"""
    for s0, s1, n, d0, d1 in donde:
        for _ in range(n):
            s = r.uniform(s0, s1); p = t.p(s, np.interp(s, *zip(*g.costa)) + r.uniform(d0, d1)); a = float(g.a(p[[0, 2]]))
            if a < 22: continue
            h = r.uniform(*al); w = r.uniform(-.7, .7) + t.rumbo(s); q = np.array([np.cos(w), 0, -np.sin(w)]) * h / 2; p[1] = MAR - .5; e.grupo(('b', int(p[0]) // 160, int(p[2]) // 160), 9); e.cuadro(tx, p - q, p + q, h, (0, 1, 0, 1), (1, 1, 1))


def playa(e, t, g, zonas, r):
    """sombrillas en la arena, en hileras"""
    n = 0
    for a, b in zonas:
        for s in np.arange(a, b, 9.0):
            for k in range(3):
                d = np.interp(s, *zip(*g.costa)); l = d - 44 + k * 9 + r.uniform(-2, 2); p = t.p(s + r.uniform(-2, 2), l); p[1] = g.y(p[[0, 2]])
                if not MAR + .5 < p[1] < MAR + 7 or g.libre(p[[0, 2]]) < 34 or r.rand() < .2: continue
                e.grupo(('so', int(s) // 60), 5); e.cruz(('sombrilla', 'sombrillaA')[int(s // 90) % 2], p - [0, .1, 0], 3.6, 3.1, 1, r.uniform(0, 1.5)); n += 1
    print('sombrillas: %d' % n)


# ---------------------------------------------------------------- el terreno y los bordes
def suelo(e, t, Q, g, corte=130):
    """las texturas de la rejilla: la arena junto al agua, la roca donde cae a pico, y lo que diga Q"""
    r = np.random.RandomState(24); par = r.randint(len(Q.CAMPOS), size=(len(g.X) // 3 + 2, len(g.Z) // 4 + 2)); A = g.a(g.G)
    def tex(i, j):
        k = np.s_[i:i + 2, j:j + 2]; s = g.S[g.ic[i, j]]; q = g.G[i, j] - g.C[g.ic[i, j]][[0, 2]]; w = t.rumbo(s); sg = 1 if q @ np.array([np.cos(w), -np.sin(w)]) > 0 else -1
        if A[k].max() > -44 and A[k].min() < 80 and not g.laguna[0] < s < g.laguna[1]: return 'roca' if np.ptp(g.H[k]) > 19 else 'arena'
        if abs(g.v[k]).min() < 80 and g.dc[k].min() < 900: return Q.RIBERA if hasattr(Q, 'RIBERA') else 'monteB'
        if np.ptp(g.H[k]) > 13: return 'monteB'
        if mu.en_ciudad(s, Q) and g.dc[k].min() < 250: return 'baldosa'
        c = mu.cultivo(s, sg, Q); c = 'monteB' if c in ('palmeral', 'costa') else c; return c if g.dc[k].min() < corte or c == 'arrozal' else Q.CAMPOS[par[i // 3, j // 4]]
    return rm.terreno(e, t, g, tex)


def paseo(e, t, a, b, sg, tx='explanada'):
    """el paseo maritimo: la acera de olas y su pretil"""
    for s0 in range(a, b, 64):
        s1 = min(b, s0 + 64); e.nodo(7); f = [lambda s, d=d: mu.lat(t, s, sg, d) for d in (1.2, 11.8)]; banda(e, t, tx, s0, s1, f[0], f[1], .19, .19, lambda s, l: (s / 9, l * 1.2), paso=16); h = [lambda s, d=d: mu.lat(t, s, sg, d) for d in (12.2, 12.7)]
        banda(e, t, 'cal', s0, s1, h[0], h[0], .1, 1.0, lambda s, l: (s / 6, l), paso=16, luzv=(.97, .96, .92)); banda(e, t, 'cal', s0, s1, h[0], h[1], 1.0, 1.0, lambda s, l: (s / 6, l), paso=16)


def viaducto(e, t, g, Q, tx='oro', pilas=(-23, 0, 23), y0=None, largo=700, agua='rio', orillas=True):
    """el puente de la carretera: pretiles con farolas y pilas; debajo, el agua (o lo que se diga) y sus muros"""
    a, b = Q.PUENTE; R = lambda s: t.ancho(s) + 2.5; o, u = g.rio; ade = np.array([u[1], -u[0]]); y0 = Q.RIO_Y if y0 is None else y0; P = lambda x, v, y: np.array([(o[[0, 2]] + u * x + ade * v)[0], y, (o[[0, 2]] + u * x + ade * v)[1]])
    for sg in (1, -1):
        W = rango(a - 6, b + 6, 16); e.nodo(8); e.tira(tx, [t.p(s, sg * R(s), h) for s in W for h in (-1.9, .15)], [(s / 8, h) for s in W for h in (0, .3)], (.92, .9, .85)); e.tira(tx, [t.p(s, sg * R(s), h) for s in W for h in (.15, 1.15)], [(s / 6, h) for s in W for h in (0, .5)], (1, .98, .94))
        for s in np.linspace(a + 4, b - 4, 6): e.grupo(('pf', sg)); e.cruz('farola', t.p(s, sg * (R(s) + .1), 1.1), 2.1, 7.6, 1, t.rumbo(s))
    for v in pilas: e.nodo(8); M = Marco(P(0, v, 0), t.rumbo(Q.RIO)); e.caja(tx, M, -R(a), R(a), -1.4, 1.4, y0 - 4, -1.8, 6, 6, tono=.92)
    if agua:
        xs = np.arange(-largo, largo + 1, 50.0)
        for i in range(0, len(xs) - 1, 5): q = xs[i:i + 6]; e.nodo(11); e.tira(agua, [P(x, v, y0) for x in q for v in (-46, 46)], [(x / 40, v) for x in q for v in (0, 2.4)], (.96, 1, 1))
    for sg in (-1, 1): e.nodo(8); s = (a, b)[sg > 0]; e.cuadro(tx, t.p(s, -R(s) - 3, y0 - 3 - t.p(s)[1]), t.p(s, R(s) + 3, y0 - 3 - t.p(s)[1]), t.p(s)[1] - y0 + 3, (0, 6, 0, 1.6), (.86, .84, .8))
    return P


def orilla(e, t, g, Q, palmas=lambda s, sg: True, sem=29):
    """lo que hay junto a la carretera: arboles y farolas en la ciudad y el paseo; fuera, lo que crezca en cada sitio"""
    r = np.random.RandomState(sem); n = 0; pas = [(sitio(t, a, 0, 0)[[0, 2]], t.rumbo(a), d, w) for a, d, w in Q.VISTAS]
    def tapa(p):                                                # delante de lo que hay que ver al entrar en una curva
        return any(12 < u < d + 10 and abs(l) < 9 + (w - 9) * .62 * u / d for u, l, d, w in ((-(p[0] - o[0]) * np.sin(a) - (p[2] - o[1]) * np.cos(a), (p[0] - o[0]) * np.cos(a) - (p[2] - o[1]) * np.sin(a), d, w) for o, a, d, w in pas))
    for s in range(20, t.largo - 40, 4):
        for sg in (-1, 1):
            if mu.en_puente(s, 14, Q): continue
            d0 = t.ancho(s) + 2.1; k = (s // 4 + (sg > 0) * 2)
            if mu.en_ciudad(s, Q):
                pa = palmas(s, sg)
                if k % (3 if pa else 5) == 0:
                    p = t.p(s, sg * (d0 + 3.0), .1)
                    if pa and tapa(p): continue
                    e.grupo(('a', s // 48, sg), 6)
                    if pa: h = r.uniform(11, 14); e.cruz('palmera', p, h * .5, h, r.uniform(.94, 1.05), r.uniform(0, 1.5))
                    else: h = r.uniform(4.6, 5.8); e.cruz('naranjo', p, h * .96, h, r.uniform(.94, 1.05), r.uniform(0, 1.5))
                    n += 1
                elif k % 8 == 2: e.grupo(('f', s // 64, sg), 5); e.cruz('farola', t.p(s, sg * (d0 + 1.0), .1), 2.1, 8.4, 1, t.rumbo(s))
                continue
            c = mu.cultivo(s, sg, Q); alto = lambda d: -.3 - max(0, d - 6) * 4.1 / 24
            def cabe(v, d): l = sg * (t.ancho(v) + 2.1 + d); return v < t.largo - 10 and abs(t.hueco(v, l)) >= abs(l) - 3 and g.libre(t.p(v, l)[[0, 2]]) >= d - 3 and not mu.en_puente(v, 14, Q)
            def pie(v, d, o=.3): l = sg * (t.ancho(v) + 2.1 + d); q = t.p(v, l); y = g.y(q[[0, 2]]); q[1] = (max(y, q[1] + alto(d)) if d < 32 else y) - o; return q
            def pon(tx, d, h, an, o=.25):
                if not cabe(s, d): return 0
                p = pie(s, d, o)
                if p[1] < MAR + .4 or h > 6 and tapa(p): return 0
                e.grupo(('v', s // 48, sg, d > 24), 5 if d < 40 else 6); e.cruz(tx, p, an, h, r.uniform(.9, 1.06), r.uniform(0, 1.5)); return 1
            if c in ('huertoN', 'huertoL') and k % 2 == 0:
                h = r.uniform(4.2, 5.2); tx = 'naranjo' if c == 'huertoN' else 'limonero'; n += pon(tx, 7.5 + (k % 4) * .8, h, h * .98)
                if s % 24 < 8:
                    for i, d in enumerate((14, 21, 29)):
                        if cabe(s, d) and cabe(s + 24, d): f = i * .37 + k * .13; e.grupo(('v', s // 48, sg, d > 24), 5); e.cuadro(tx, pie(s, d), pie(s + 24, d), 5.2 + .3 * i, (f, f + 5, 0, 1), np.array([1, .99, .96]) * (.98 - .05 * i)); n += 5
            elif c == 'palmeral':
                if k % 2 == 0: h = r.uniform(10, 16); n += pon('palmera', 3.2 + (k % 4) * 1.4, h, h * .52, .1)
                for d in (r.uniform(9, 16), r.uniform(18, 30), r.uniform(32, 52)):
                    if r.rand() < .34: h = r.uniform(11, 18); n += pon('palmera', d, h, h * .5)
            elif c == 'arrozal':
                if k % 3 == 0:
                    for d in (6.2, 13, 20):
                        if cabe(s, d) and cabe(s + 12, d): e.grupo(('v', s // 48, sg, 0), 5); f = d * .31; e.cuadro('espigas', pie(s, d, .5), pie(s + 12, d, .5), 1.7, (f, f + 2, 0, 1), (1, 1, .95)); n += 1
                if k % 9 == 4 and cabe(s, 27) and cabe(s + 12, 27): e.grupo(('v', s // 48, sg, 1), 6); e.cuadro('canas', pie(s, 27), pie(s + 12, 27), 3.6, (0, 1.4, 0, 1), (1, 1, .96)); n += 1
            elif c == 'costa':                                  # adelfas bajas, y algun pino o palmera: que se vea el mar
                if k % 3 == 0 and cabe(s, 4.4) and cabe(s + 10, 4.4): e.grupo(('v', s // 48, sg, 0), 5); e.cuadro('adelfas', pie(s, 4.4), pie(s + 10, 4.4), r.uniform(1.3, 1.9), (0, 1.4, 0, 1), (1, 1, .97)); n += 1
                if k % 13 == 0: h = r.uniform(7, 10); n += pon('pino', r.uniform(9, 26), h, h * .95)
                if k % 17 == 5: h = r.uniform(11, 14); n += pon('palmera', 5, h, h * .5, .1)
            elif c == 'monteB' and k % 2 == 0:
                for d in (r.uniform(4.5, 9), r.uniform(12, 22), r.uniform(22, 38)):
                    if r.rand() < .62: h = r.uniform(7, 11); n += pon('pino', d, h, h * .95)
            if c in ('huertoN', 'huertoL') and k % 9 == 0: h = r.uniform(11, 14); n += pon('palmera', 3.4, h, h * .5, .1)
    print('orilla: %d plantas' % n)


# ---------------------------------------------------------------- piezas
def penon(e, M, P, sem, tx='roca', el=1.25, n=13, mov=(.84, 1.18), tapa=True, uv=26, tono=1.03):
    """una pena en gradas irregulares: P = [(radio, altura), ...]; el: cuanto mas larga que ancha"""
    r = np.random.RandomState(sem); A = np.arange(n) * 2 * np.pi / n; J = [r.uniform(*mov, n) for _ in P]; an = lambda i: [M.q(P[i][0] * J[i][k] * np.cos(a) * el, P[i][0] * J[i][k] * np.sin(a)) for k, a in enumerate(A)]
    for i in range(len(P) - 1): e.nodo(12); e.prisma(tx, an(i), M.y + P[i][1], M.y + P[i + 1][1], uv, uv, pol2=an(i + 1), tono=tono)
    if tapa: e.nodo(12); e.tapa('monteB', an(len(P) - 1), M.y + P[-1][1], 14)


def basilica(e, M):
    """Santa Maria de Elche: la portada, la nave, la torre y la gran cupula azul"""
    e.nodo(11); e.caja('santamaria', M, -11, 11, -1.4, 3, -4, 22, 22, 26); e.caja('cornisa', M, -11.6, 11.6, -2, 3.4, 22, 23.6, 6, 1.6, techo='oro'); mu.fronton(e, M, 20, 23.6, 5, -1.8); e.caja('oro', M, -14, 14, 3, 44, -6, 17, 8, 8, techo='teja'); e.nodo(11); e.caja('oro', M, -9, 9, 3, 44, 17, 21, 8, 8, techo='teja')
    e.prisma('oro', circulo(M, 0, 30, 8.6, 8), M.y + 20, M.y + 27, 7, 7); cupula(e, 'azul', M, 0, 30, 9, 27, 9, 12, 4); e.prisma('oro', circulo(M, 0, 30, 1.6, 6), M.y + 35.4, M.y + 40, 3, 4); cupula(e, 'azul', M, 0, 30, 1.8, 40, 2, 6, 2)
    N = Marco(M.p(-17, 0, 5), M.ang); e.nodo(11); e.caja('oro', N, -5, 5, -5, 5, -6, 26, 10, 8); e.caja('cornisa', N, -5.6, 5.6, -5.6, 5.6, 26, 27.6, 6, 1.6, techo='oro'); e.caja('torreB', N, -4.4, 4.4, -4.4, 4.4, 27.6, 37, 8.8, 9.4); e.caja('cornisa', N, -5, 5, -5, 5, 37, 38.4, 6, 1.4, techo='oro'); cupula(e, 'azul', N, 0, 0, 3.8, 38.4, 4.6, 8, 3)


def dama(e, M, k=1.0):
    """el busto, en grande, sobre su pedestal"""
    e.nodo(11); e.caja('oro', M, -5 * k, 5 * k, -3 * k, 3 * k, -4, 3 * k, 6, 6, techo='oro'); e.caja('cornisa', M, -5.6 * k, 5.6 * k, -3.6 * k, 3.6 * k, 3 * k, 3.9 * k, 6, 1.2, techo='oro'); e.nodo(11); e.cuadro('dama', M.p(-6.6 * k, 3.8 * k, 0), M.p(6.6 * k, 3.8 * k, 0), 13.2 * k, (0, 1, 0, 1), (1, 1, 1))


def benacantil(e, M):
    """el monte de Alicante con el castillo de Santa Barbara: murallas a tres alturas y la torre del homenaje"""
    P = [(104, -14), (86, 16), (76, 36), (60, 50), (50, 66), (38, 72)]; penon(e, M, P, 14, 'pena', 1.15, 15, (.76, 1.2), uv=17, tono=1.2)
    for x0, x1, z0, z1, y0, h in ((-54, 48, -30, 10, 48, 12), (-40, 30, -18, 16, 60, 18), (-24, 10, -8, 18, 72, 16)): e.nodo(12); e.caja('sillarejo', M, x0, x1, z0, z1, y0 - 6, y0 + h, 9, 9, techo='sillarejo'); e.caja('almenas', M, x0 - .3, x1 + .3, z0 - .3, z1 + .3, y0 + h - 1, y0 + h + 2.4, 5, 3.4)
    for x, z, a, y0, h in ((-54, -30, 6, 40, 26), (48, -30, 6, 40, 24), (-8, 2, 7, 80, 22), (30, -18, 5, 56, 28), (-40, -18, 5, 56, 26)): e.nodo(12); e.caja('sillarejo', M, x - a, x + a, z - a, z + a, y0, y0 + h, 8, 8, techo='sillarejo'); e.caja('almenas', M, x - a - .3, x + a + .3, z - a - .3, z + a + .3, y0 + h - 1, y0 + h + 2.4, 5, 3.4)


def carbonell(e, M):
    """el edificio noble del paseo, con sus dos torreones de cupula"""
    mu.frontal(e, M, 'carbonell', 50, 24, 25, 22); e.nodo(11); e.caja('tiendas', M, -25.2, 25.2, -.3, 1, 0, 5, 14, 5, caras=(0,))
    for x in (-21, 21): e.nodo(11); e.caja('carbonell', M, x - 4.6, x + 4.6, -1, 8, 0, 31, 11, 25); e.caja('cornisa', M, x - 5.2, x + 5.2, -1.6, 8.6, 31, 32.8, 6, 1.8, techo='cal'); e.prisma('cal', circulo(M, x, 3.5, 3.8, 8), M.y + 32.8, M.y + 36, 4, 4); cupula(e, 'azul', M, x, 3.5, 4.2, 36, 5.4, 10, 4); e.cuadro('cono', M.p(x - .1, 41, 3.5), M.p(x + .1, 41, 3.5), 3, (0, 1, 0, 1), (.4, .4, .4))


def torre_(e, M, an, fo, h, tx, corona=True):
    """un rascacielos: el cuerpo, los testeros lisos y el remate"""
    e.nodo(11); a, f = an / 2, fo / 2; e.caja(tx, M, -a, a, -f, f, -6, h, 25.6, 25.6); e.caja('cal', M, -a - .5, a + .5, -f - .5, f + .5, h, h + 1.6, 8, 4, techo='cal')
    if corona: e.caja('cal', M, -a * .45, a * .45, -f * .6, f * .6, h + 1.6, h + 7, 8, 6, techo='cal')


def bali(e, M):
    """el hotel mas alto, escalonado y curvo"""
    for x, an, h in ((-19, 15, 104), (-4, 16, 150), (12, 16, 128), (27, 14, 82)): torre_(e, Marco(M.p(x, 0, .012 * x * x), M.ang + x * .008), an, 17, h, 'hotC', x == -4)


def intempo(e, M):
    """las dos torres doradas unidas en lo alto por un diamante"""
    for x in (-15, 15): e.nodo(12); e.caja('intempo', M, x - 7, x + 7, -8, 8, -6, 168, 24, 24, techo='intempo')
    e.nodo(12)
    for z, c in ((-6, (1.05, 1, .92)), (6, (.8, .76, .7))): e.tira('intempo', [M.p(0, 92, z), M.p(-8.2, 122, z), M.p(8.2, 122, z), M.p(-8.2, 156, z), M.p(8.2, 156, z)], [(.5, 0), (0, 1.2), (.7, 1.2), (0, 2.6), (.7, 2.6)], c)
    e.tapa('intempo', rect(M, -8, 8, -6, 6), M.y + 156, 24)


def rascacielos(e, t, g, r, donde, puestos):
    """los demas, detras de la primera linea"""
    n = 0
    for s0, s1, k, d0, d1 in donde:
        for _ in range(k * 6):
            s = r.uniform(s0, s1); l = -r.uniform(d0, d1); p = t.p(s, l); an, fo = r.uniform(20, 32), r.uniform(15, 20); M = Marco((p[0], g.y(p[[0, 2]]), p[2]), t.rumbo(s) + np.pi / 2 + r.uniform(-.5, .5)); q = rect(M, -an / 2 - 4, an / 2 + 4, -fo / 2 - 4, fo / 2 + 4)
            if k == 0 or g.libre(M.o) < 44 or any(cruzan(q, o) for o in puestos): continue
            puestos.append(q); torre_(e, M, an, fo, r.uniform(56, 122), ('hotA', 'hotB', 'hotC')[r.randint(3)]); n += 1; k -= 1
    print('rascacielos: %d' % n)


def ifach(e, M):
    """el penon de Ifach: paredes a pico, la cumbre inclinada y el istmo"""
    r = np.random.RandomState(4); n = 15; A = np.arange(n) * 2 * np.pi / n; J = r.uniform(.88, 1.12, n); alto = lambda a: 1.0 + .20 * np.cos(a - .5)
    P = [(92, -6), (76, 26), (62, 40), (56, 108), (40, 126), (16, 134)]; pt = lambda i, k: M.p(P[i][0] * J[k % n] * np.cos(A[k % n]) * 1.34, P[i][1] * alto(A[k % n]) if i else -6, P[i][0] * J[k % n] * np.sin(A[k % n]))
    for i in range(len(P) - 1):
        e.nodo(12)
        for k in range(n): N = np.array([np.cos(A[k]), .35, np.sin(A[k])]); W = M.ex * N[0] + M.ez * N[2]; v = pt(i, k); w = [v, pt(i + 1, k), pt(i, k + 1), pt(i + 1, k + 1)]; tx = 'monteB' if i in (0, 4) else 'roca'; e.tira(tx, w, [(k * 1.3, P[i][1] / 30), (k * 1.3, P[i + 1][1] / 30), (k * 1.3 + 1.3, P[i][1] / 30), (k * 1.3 + 1.3, P[i + 1][1] / 30)], luz(np.array([W[0], .35, W[1]]) / 1.06) * 1.05)
    c = M.p(0, 138, 0); e.nodo(12)
    for k in range(n): e.tira('roca', [pt(5, k), c, pt(5, k + 1)], [(0, 0), (.4, .8), (.8, 0)], (.98, .96, .92))


def altea(e, g, M, r):
    """la iglesia de las dos cupulas azules y blancas, en lo alto del pueblo"""
    e.nodo(11); e.caja('cal', M, -9, 9, 0, 30, -8, 14, 8, 8, techo='teja'); e.caja('santamaria', M, -8, 8, -.6, 1, -1, 16, 16, 17); mu.fronton(e, M, 17, 16, 4, -.7); e.nodo(11); e.prisma('cal', circulo(M, 0, 19, 8.4, 8), M.y + 13, M.y + 20, 7, 7); cupula(e, 'azul', M, 0, 19, 8.8, 20, 9.4, 14, 4); e.prisma('cal', circulo(M, 0, 19, 1.4, 6), M.y + 29, M.y + 33, 3, 4); cupula(e, 'azul', M, 0, 19, 1.6, 33, 2, 6, 2)
    for x, h in ((-12.4, 25), (12.4, 17)): N = Marco(M.p(x, 0, 4), M.ang); e.nodo(11); e.caja('oro', N, -3.4, 3.4, -3.4, 3.4, -8, h - 7, 6.8, 7); e.caja('torreB', N, -3.2, 3.2, -3.2, 3.2, h - 7, h, 6.4, 7); e.caja('cornisa', N, -3.8, 3.8, -3.8, 3.8, h, h + 1.2, 6, 1.2, techo='oro'); cupula(e, 'azul', N, 0, 0, 3.2, h + 1.2, 4, 8, 3)


def faro_(e, M, k=1.0):
    e.nodo(11); a, b = circulo(M, 0, 0, 3.4 * k, 10), circulo(M, 0, 0, 2.3 * k, 10); e.prisma('faro', a, M.y - 1, M.y + 24 * k, 4 * k, 24 * k, pol2=b); e.prisma('cal', circulo(M, 0, 0, 3.4 * k, 10), M.y + 24 * k, M.y + 25.2 * k, 4, 2); e.tapa('cal', circulo(M, 0, 0, 3.4 * k, 10), M.y + 25.2 * k); e.prisma('intempo', circulo(M, 0, 0, 1.7 * k, 8), M.y + 25.2 * k, M.y + 29 * k, 4, 4); cupula(e, 'teja', M, 0, 0, 2.1 * k, 29 * k, 1.8 * k, 8, 2); rm.casa(e, Marco(M.p(6 * k, 0, 0), M.ang), 13 * k, 8 * k, 4.4 * k, 'cal')


def castillo(e, M, w=1.0):
    """un castillo tendido en la loma: dos recintos y el lienzo que los une"""
    e.nodo(12); e.caja('sillarejo', M, -58 * w, 58 * w, -2, 2, -22, 9, 8, 8, techo='sillarejo'); e.caja('almenas', M, -58 * w, 58 * w, -2.3, 2.3, 8, 11.4, 5, 3.4)
    for x, a, h in ((-46, 13, 16), (40, 16, 20)): x *= w; e.nodo(12); e.caja('sillarejo', M, x - a, x + a, -a * .6, a * .6, -22, h, 8, 8, techo='sillarejo'); e.caja('almenas', M, x - a - .3, x + a + .3, -a * .6 - .3, a * .6 + .3, h - 1, h + 2.4, 5, 3.4); [rm.torre(e, M, x + u * a, -a * .6, 4, -22, h + 30, n=8) for u in (-1, 1)]
    for x in (-24, 0, 20): e.nodo(12); rm.torre(e, M, x * w, -1, 3.6, -22, 38, n=8)


def cullera(e, g, M):
    """el monte de Cullera: el castillo, el santuario y las letras blancas en la ladera"""
    N = Marco(M.p(18, 8, 4), M.ang); mu.santuario(e, N, 1.0); K = Marco(M.p(-34, 6, 0), M.ang); e.nodo(12); rm.castillo(e, K, 1.0); e.nodo(12); y = max(g.y(M.p(u, 0, -73)[[0, 2]]) for u in range(-30, 33, 4)) - M.y + .5; e.cuadro('letras', M.p(-30, y, -73), M.p(32, y, -73), 14, (0, 1, 0, 1), (1, 1, 1))


def embarcadero(e, M, l=16):
    e.nodo(9); y = MAR + 1.3 - M.y; e.caja('oro', M, -1.6, 1.6, 0, l, y - .4, y, 4, 4, tono=.7, techo='oro'); [e.prisma('oro', rect(M, x - .2, x + .2, z, z + .4), M.y + y - 3, M.y + y + 1.3, 1, 3, tono=.55) for z in np.arange(1, l, 5) for x in (-1.6, 1.6)]


# ---------------------------------------------------------------- todo
def todo(e, t):
    g = Costa(t, CERROS, RIO, RIO_Y, 34, 34, 0.0, (C0 - 60, C1 + 40), COSTA); g.laguna = (LAGUNA, 9e9); suelo(e, t, YO, g); mar(e, t, g)
    rm.horizonte(e, g, lambda s: 'telon_costa' if 1050 < s < 2750 else 'telon_albufera' if 4300 < s < 5500 else 'telon_valencia' if s >= 5500 else 'telon_costa'); mu.calles(e, t, YO); paseo(e, t, C0, C1, 1); viaducto(e, t, g, YO, agua='mar'); r = np.random.RandomState(10); cara = g.cara; oc = []
    mu.grande(e, 1.3, basilica, cara(280, 176, 0, h=1)); dama(e, cara(500, 132, 0, h=2.4), 2.5); rm.pueblo(e, g, 730, 168, 0, 12, r); mu.grande(e, 1.5, rm.iglesia, cara(930, 165, 0, h=0))
    e.grupo(('pl', 0), 10); [e.cruz('palmera', np.array(cara(500, d, l).p(0, -.4, 0)), h * .5, h, 1, l) for d, l, h in ((132, -22, 18), (134, 21, 20), (166, 32, 19), (160, -34, 21), (176, 6, 22), (172, -14, 20))]
    benacantil(e, cara(1150, 262, 0, h=-6)); mu.grande(e, 1.3, carbonell, cara(1640, 160, 0, h=2))
    p = cara(1390, 300, 20); p.y = MAR; penon(e, p, [(26, -3), (22, 4), (18, 6)], 5, tapa=True); faro_(e, Marco(p.p(0, 6, 0), p.ang), 1.5)
    mu.grande(e, .72, bali, cara(2100, 214, 30, h=0)); mu.grande(e, .5, intempo, cara(2100, 200, -24, h=0)); q = cara(2340, 470, 30); q.y = MAR; penon(e, q, [(60, -4), (52, 8), (30, 34), (10, 52)], 8, 'roca', 1.6)
    m = cara(2590, 500, -170); e.nodo(12); e.cuadro('campana', m.p(-200, -14, 0), m.p(200, -14, 0), 175, (0, 1, 0, 1), (1, 1, 1)); rm.pueblo(e, g, 2590, 200, 0, 12, r, True)
    i = cara(2840, 330, 26); i.y = MAR; ifach(e, i); altea(e, g, cara(3080, 186, 0, h=-1), r); rm.pueblo(e, g, 3080, 186, 0, 16, r, False, 58, 46); faro_(e, cara(3330, 156, 0, h=-.5), 1.2)
    m = cara(3570, 500, -110); e.nodo(12); e.cuadro('montgo', m.p(-290, -14, 0), m.p(290, -14, 0), 200, (0, 1, 0, 1), (1, 1, 1)); rm.castillo(e, cara(3570, 200, 0, giro=.3, h=-1), 1.35); rm.pueblo(e, g, 3570, 160, 0, 14, r, False, 60, 30)
    for a, l, f in ((140, -12, 0), (156, 16, .5)): rm.molino(e, cara(3820, a, l, h=-.5), 1.9, f)
    castillo(e, cara(4050, 215, -20, h=0)); rm.pueblo(e, g, 4050, 160, 0, 13, r, True, 58, 26); cullera(e, g, cara(4720, 205, 0, h=0))
    for d, l, a in ((122, -17, .4), (128, 15, -.3), (148, 36, -.6), (146, -36, .3), (152, 1, .1)): e.nodo(10); mu.barraca(e, cara(5200, d, l, giro=a, h=1.4), 2.6)
    for s, d, w in VISTAS: oc.append([sitio(t, s, a, l)[[0, 2]] for a, l in ((-30, -13), (-30, 13), (d - 20, w), (d + 75, w + 6), (d + 75, -w - 6), (d - 20, -w))])
    puestos = mu.ciudad(e, t, g, oc, YO); rascacielos(e, t, g, r, ((1990, 2640, 15, 60, 190), (1300, 1960, 4, 90, 190)), puestos); k = 0
    for s, sg in ((150, 1), (210, -1), (3150, -1), (3420, -1), (3660, -1), (3740, -1), (3900, -1), (3960, 1), (4160, -1), (4200, 1), (4360, -1), (4420, 1), (4660, -1), (4840, 1), (4900, -1), (5040, 1), (5090, -1), (5130, 1), (5330, 1), (5400, -1), (5520, 1), (5600, -1), (5720, 1), (5780, -1), (5860, 1)):
        l = sg * (t.ancho(s) + 18); M = g.marco(s, l, -sg * np.pi / 2 + r.uniform(-.25, .25), 1.2)
        if g.libre(M.o) > 11 and not any(cruzan(rect(M, -11, 15, 0, 10), o) for o in oc):
            if s > 4600: e.nodo(9); mu.barraca(e, M, 1.25)
            else: mu.casa_huerta(e, M, r)
            k += 1
    for s in (4860, 5010, 5160, 5300, 5450): l = np.interp(s, *zip(*COSTA)) - 16; embarcadero(e, Marco(t.p(s, l), t.rumbo(s) - np.pi / 2), 30)
    flota(e, t, g, ((1230, 1900, 26, 30, 260), (1980, 2640, 9, 60, 300), (2700, 3900, 16, 60, 320), (3950, 4400, 5, 80, 300)), r); flota(e, t, g, ((4700, 5560, 15, 24, 240),), r, 'latina', (9, 12)); playa(e, t, g, ((1960, 2660), (4300, 4430)), r); orilla(e, t, g, YO); print('casas: %d' % k)
    portico(e, t, 200, 'levA', (0, 1)); portico(e, t, 1080, 'levA', (0,)); portico(e, t, 1960, 'levA', (2,)); portico(e, t, 2720, 'levB', (0, 1)); portico(e, t, 3480, 'levB', (2,)); portico(e, t, 4420, 'levC', (0,)); portico(e, t, 5010, 'levC', (1, 2)); portico(e, t, 5760, 'levC', (3,))
    cartel(e, t, 860, 'levA', 3); cartel(e, t, 3980, 'levB', 3); return g
