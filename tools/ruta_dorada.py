"""ruta_dorada.py: la COSTA DORADA, sexta etapa de la RUTA ESPANOLA (docs/RUTA_ESPANOLA.md): SEG72.DAT. De Valencia a Barcelona mientras
anochece, con el mar a la derecha: los naranjos de Castellon, Peniscola en su penon, el delta del Ebro, Tarragona, el acueducto, el arco
de Bera, las vinas del Penedes, Sitges y el Garraf, con Montserrat al fondo. Sin tuneles. Todo hecho aqui. Trazado: ruta_traza.do;
texturas: ruta_tex_do.py; piezas de base: madrid.py, ruta_mancha.py, ruta_murcia.py y ruta_levante.py."""
import sys
import numpy as np
import ruta_traza as rt, ruta_mancha as rm, ruta_piezas as pz, ruta_murcia as mu, ruta_levante as lv
from madrid import Marco, cruzan
from madrid_mon import circulo, rect, cupula
from ruta_mancha import sitio, cartel, portico

YO = sys.modules[__name__]
MAR = lv.MAR; RIO_Y = -6.5
PUENTE = rt.DO_PUENTE; RIO = rt.DO_RIO
SALOU = (590, 215)                                              # (desde el m 2.480: al frente y a la derecha) el parque: a la derecha de la recta que sale del Ebro hacia Tarragona, junto al mar
C0, C1 = 2880, 3440                                             # Tarragona: paseo a la derecha, casas a la izquierda
COSTA = ((0, 700), (260, 420), (470, 118), (1120, 112), (1420, 170), (1800, 700), (2700, 640), (2830, 560), (2890, 470), (2960, 104), (3480, 100), (3800, 420), (4380, 420), (4640, 112), (5000, 96), (5760, 100), (6200, 110))      # a cuanto queda el agua
CERROS = [(270, 210, 0, 8, 90), (760, 215, 0, 30, 100), (1450, 205, 0, 14, 100), (3030, 190, 0, 16, 96), (3520, 200, 0, 10, 130), (4000, 215, 0, 12, 110), (4480, 205, 0, 14, 100), (4970, 205, 0, 22, 120), (5450, 205, 0, 34, 104), (5900, 215, 0, 30, 110),
          (900, 0, -330, 34, 180), (1250, 0, -340, 30, 170), (3650, 0, -330, 36, 180), (4150, 0, -350, 44, 190), (4750, 0, -300, 44, 160), (5150, 0, -260, 56, 150), (5400, 0, -330, 60, 170), (5700, 0, -270, 50, 150)]
# lo que se ve de frente al entrar en cada curva: s, d, media anchura que se le deja libre
VISTAS = [(270, 190, 46), (510, 260, 80), (760, 215, 64), (1450, 185, 54), (1690, 150, 40), (2290, 200, 60), (2790, 150, 56), (3030, 188, 56), (3270, 170, 40), (3520, 180, 84), (3760, 132, 34), (4000, 190, 60), (4240, 150, 40), (4480, 170, 54), (4720, 170, 54), (4970, 200, 60), (5450, 200, 60)]
# desde, hasta, lado o 0, lo que crece
HUERTA = [(0, 440, 0, 'huertoN'), (440, 1420, 1, 'costa'), (440, 700, -1, 'huertoL'), (700, 1200, -1, 'monteB'), (1200, 1700, -1, 'huertoN'), (1420, 1700, 1, 'huertoN'), (1700, 2495, 0, 'arrozal'), (2495, 2760, -1, 'huertoL'), (2495, 2880, 1, 'costa'), (2760, 2880, -1, 'huertoN'),
          (3440, 3760, 0, 'monteB'), (3760, 4600, 0, 'vina'), (4600, 6200, 1, 'costa'), (4600, 6200, -1, 'monteB')]
CAMPOS = ('huertoN', 'monteB', 'vina', 'huertoL', 'monteB')
ZONAS = [(2890, 3430, 'media', -1)]
EST = {'media': ('muA', 'muB', 'muE', 'muA', 'hotA')}
PLANTAS = {'media': (4, 8)}


def peniscola(e, M):
    """el penon sobre el agua: la muralla, las casas blancas en gradas y el castillo del Papa Luna"""
    lv.penon(e, M, [(82, -4), (74, 9), (68, 15)], 31, 'roca', 1.2, 14, (.90, 1.10), tapa=True); m = circulo(M, 0, 0, 66, 14); m = [M.o + (np.asarray(p) - M.o) * 1.0 for p in m]; e.nodo(12); e.prisma('papaluna', m, M.y + 8, M.y + 21, 8, 8); e.prisma('almenaP', circulo(M, 0, 0, 66.4, 14), M.y + 20.4, M.y + 23.6, 5, 3.4)
    e.nodo(12); e.prisma('monteB', circulo(M, 0, 6, 56, 12), M.y + 14, M.y + 34, 12, 12, pol2=circulo(M, 0, 8, 30, 12)); e.tapa('oro', circulo(M, 0, 8, 30, 12), M.y + 34); r = np.random.RandomState(32)
    for y, rad, n in ((15, 54, 15), (22, 45, 12), (28.5, 36, 9)):
        for a in np.linspace(-np.pi * 1.06, .06 * np.pi, n): p = M.p(rad * np.cos(a), y, 6 + rad * np.sin(a)); e.grupo(('pn', y, int(a * 1.5)), 11); N = Marco(p, M.ang + r.uniform(-.2, .2)); an = r.uniform(9, 13); N.o = N.o - N.ex * an / 2; rm.casa(e, N, an, 8, r.uniform(5.5, 8.5), 'casas')
    for x0, x1, z0, z1, h in ((-24, 22, -4, 22, 50), (-12, 14, -8, 14, 60), (-26, -14, -8, 6, 57)): e.nodo(12); e.caja('papaluna', M, x0, x1, z0, z1, 30, h, 9, 9, techo='oro'); e.caja('almenaP', M, x0 - .3, x1 + .3, z0 - .3, z1 + .3, h - .8, h + 2.6, 5, 3.4)


def fadri(e, M):
    """el campanario suelto de Castellon: ocho lados y cuatro cuerpos"""
    e.nodo(11); y = -5
    for h, r in ((15, 6.6), (13, 6.4), (12, 6.2)): c = circulo(M, 0, 0, r, 8, np.pi / 8); e.prisma('sillarT', c, M.y + y, M.y + y + h, 6, 6); y += h; e.prisma('cornisa', circulo(M, 0, 0, r + .6, 8, np.pi / 8), M.y + y - .7, M.y + y + .8, 5, 1.5)
    c = circulo(M, 0, 0, 6, 8, np.pi / 8); e.prisma('torreB', c, M.y + y, M.y + y + 9, 4.6, 9); y += 9; e.prisma('cornisa', circulo(M, 0, 0, 6.8, 8, np.pi / 8), M.y + y, M.y + y + 1.4, 5, 1.4); e.tapa('oro', circulo(M, 0, 0, 6.8, 8, np.pi / 8), M.y + y + 1.4); e.prisma('oro', circulo(M, 0, 0, 2.4, 6), M.y + y + 1.4, M.y + y + 6, 3, 4); cupula(e, 'azul', M, 0, 0, 2.7, y + 6, 3, 8, 3)


def colgante(e, t, P, x=70.0):
    """el puente colgante de Amposta, aguas arriba: los dos arcos de sillar, los cables y el tablero"""
    y0 = 1.0; V = 40; hw = 4.2; f = lambda v: y0 + 2.2 + 17.5 * (v / V) ** 2
    for v in (-V, V):
        e.nodo(10)
        for a, b in ((x - 7, x - 3), (x + 3, x + 7)): q = [P(a, v - 2.2, 0), P(b, v - 2.2, 0), P(b, v + 2.2, 0), P(a, v + 2.2, 0)]; e.prisma('sillarT', [(p[0], p[2]) for p in q], RIO_Y - 4, y0 + 16, 5, 5)
        q = [(p[0], p[2]) for p in (P(x - 7.4, v - 2.6, 0), P(x + 7.4, v - 2.6, 0), P(x + 7.4, v + 2.6, 0), P(x - 7.4, v + 2.6, 0))]; e.prisma('sillarT', q, y0 + 13, y0 + 22, 5, 5); e.tapa('sillarT', q, y0 + 22); e.tapa('sillarT', q, y0 + 13)
    W = np.linspace(-V - 34, V + 34, 9); e.nodo(10); e.tira('hormigon', [P(a, v, y0) for v in W for a in (x - hw, x + hw)], [(v / 8, i) for v in W for i in (0, 1)], (.9, .86, .8))
    for a in (x - hw, x + hw):
        e.nodo(10); e.tira('hormigon', [P(a, v, y) for v in W for y in (y0 - 1.2, y0 + 1.0)], [(v / 8, i * .3) for v in W for i in (0, 1)], (.7, .7, .74)); U = np.linspace(-V, V, 13); e.tira('cal', [P(a, v, f(v) + o) for v in U for o in (-.22, .22)], [(v, o) for v in U for o in (0, 1)], (.8, .8, .84))
        for sg in (-1, 1): e.tira('cal', [P(a, sg * v, y + o) for v, y in ((V, f(V)), (V + 32, y0)) for o in (-.22, .22)], [(v, o) for v in (0, 1) for o in (0, 1)], (.8, .8, .84))
        [e.tira('cal', [P(a, v + o, y) for y in (y0, f(v)) for o in (-.1, .1)], [(0, 0), (1, 0), (0, 1), (1, 1)], (.7, .7, .74)) for v in U[1:-1]]


def anfiteatro(e, M, R=44.0):
    """el anfiteatro junto al mar: media elipse de gradas, rota por un lado, y la arena"""
    r = np.random.RandomState(36); A = np.linspace(-.12 * np.pi, 1.12 * np.pi, 15); pt = lambda rad, a, y: M.p(rad * 1.25 * np.cos(a), y, 14 + rad * np.sin(a)); al = [1.0 if i < 9 else .55 + .3 * r.rand() for i in range(15)]
    e.nodo(12); e.tapa('arena', [M.q(R * .55 * 1.25 * np.cos(a), 14 + R * .55 * np.sin(a)) for a in np.arange(14) * np.pi / 7], M.y + .3)
    for k in range(5):
        ra, rb = R * (.55 + .09 * k), R * (.55 + .09 * (k + 1)); h = 2 + 4.2 * k; e.nodo(12)
        for i0, i1 in ((0, 8), (7, 15)): q = range(i0, i1); e.tira('sillarT', [pt(ra, A[i], y * al[i]) for i in q for y in (h - 4.4, h)], [(i * 1.6, v) for i in q for v in (0, .6)], (.46, .40, .44)); e.tira('sillarT', [pt(rad, A[i], h * al[i]) for i in q for rad in (ra, rb)], [(i * 1.6, v) for i in q for v in (0, .8)], (1, .98, .94))
    e.nodo(12); [e.tira('sillarT', [pt(R, A[i], y) for i in q for y in (-6, 18.8 * al[i] + 1)], [(i * 1.6, v) for i in q for v in (0, 2.6)], (.92, .88, .84)) for q in (range(0, 8), range(7, 15))]


def foro(e, M, h=17.0):
    """lo que queda del foro: ocho columnas, tres con su entablamento, y un par rotas"""
    e.nodo(11); e.caja('sillarT', M, -27, 27, -4, 5, -7, 1.4, 6, 6, techo='sillarT')
    for i, k in enumerate((1, 1, 1, .62, 1, 1, .34, 1)):
        x = -24 + i * 6.8; e.nodo(11); e.caja('sillarT', M, x - 1.7, x + 1.7, -1.7, 1.7, 1.4, 2.6, 4, 4, techo='sillarT'); e.prisma('sillarT', circulo(M, x, 0, 1.25, 8), M.y + 2.6, M.y + 2.6 + h * k, 3, 5, pol2=circulo(M, x, 0, 1.05, 8), tono=1.1)
        if k == 1: e.caja('sillarT', M, x - 1.8, x + 1.8, -1.8, 1.8, 2.6 + h, 4.4 + h, 4, 4, techo='sillarT')
    for a, b in ((0, 2), (4, 5)): e.nodo(11); e.caja('sillarT', M, -26 + a * 6.8, -22 + b * 6.8, -1.6, 1.6, 4.4 + h, 8 + h, 6, 4, techo='sillarT'); e.caja('cornisa', M, -26.6 + a * 6.8, -21.4 + b * 6.8, -2.2, 2.2, 8 + h, 9.4 + h, 6, 1.4, techo='sillarT')


def montserrat(e, g):
    """la sierra de agujas, tierra adentro: de cara a la carretera del Penedes y a mas de 520 m de toda ella"""
    from scipy.spatial import cKDTree
    t = g.t; T = cKDTree(g.C[:, [0, 2]]); o = t.p(4000)[[0, 2]]; w = t.rumbo(4000); f = lambda a, d: o + d * np.array([-np.sin(a), -np.cos(a)])
    _, a, d = max((min(T.query(f(w + b, d) + u * np.array([np.cos(w + b), -np.sin(w + b)]))[0] for u in (-260, 0, 260)) - 900 * abs(b) - .6 * d, w + b, d) for b in np.arange(-.5, .51, .05) for d in range(560, 1500, 60) if min(T.query(f(w + b, d) + u * np.array([np.cos(w + b), -np.sin(w + b)]))[0] for u in (-260, 0, 260)) > 520)
    k = d / 700; p = f(a, d); M = Marco((p[0], -20.0, p[1]), a); e.nodo(12); e.cuadro('montserrat', M.p(-300 * k, 0, 0), M.p(300 * k, 0, 0), 190 * k, (0, 1, 0, 1), (1, 1, 1)); print('Montserrat: a %d m, %.2f' % (d, a - w))


def catedral(e, M):
    """la catedral de Tarragona: la fachada sin acabar, la nave y la torre de ocho lados"""
    e.nodo(12); e.caja('tarraco', M, -15, 15, -2, 5, -4, 30, 30, 34, tono=1.3); [e.caja('sillarT', M, x - 2.6, x + 2.6, -4, 4, -5, 34, 5, 5, techo='sillarT') for x in (-15, 15)]; [e.prisma('sillarT', rect(M, x - 2.6, x + 2.6, -4, 4), M.y + 34, M.y + 41, 5, 5, pol2=rect(M, x - .2, x + .2, -.2, .2)) for x in (-15, 15)]
    e.nodo(12); e.caja('sillarT', M, -24, 24, 5, 58, -6, 18, 8, 8, techo='teja'); e.caja('sillarT', M, -12, 12, 5, 58, 18, 25, 8, 8, techo='teja'); c = circulo(M, -16, 44, 7, 8, np.pi / 8); e.nodo(12); e.prisma('sillarT', c, M.y + 14, M.y + 34, 5, 5); e.prisma('torreB', c, M.y + 34, M.y + 46, 5.4, 12); e.prisma('cornisa', circulo(M, -16, 44, 7.6, 8, np.pi / 8), M.y + 46, M.y + 47.4, 5, 1.4); e.prisma('teja', circulo(M, -16, 44, 7.6, 8, np.pi / 8), M.y + 47.4, M.y + 52, 4, 4, pol2=circulo(M, -16, 44, .3, 8))


def acueducto(e, g, M, n=7, m=24.0, alto=29.0):
    """el Pont del Diable: dos pisos de arcos entre las dos laderas"""
    a = n * m / 2
    for i in range(n):
        x0, x1 = -a + i * m, -a + (i + 1) * m; e.nodo(12)
        for z, c in ((-1.9, (1, .98, .95)), (1.9, (.72, .68, .70))): e.cuadro('acueducto', M.p(x0, 0, z), M.p(x1, 0, z), alto, (0, 1, 0, 1), c)
        for x, w in ((x0 + m * .0, .086), (x0 + m * .5, .086), (x1, .086)):      # el grueso de los pilares, visto por el hueco
            for sg in (-1, 1): e.tira('sillarT', [M.p(x + sg * m * w, y, z) for y in (-1, alto * .52) for z in (-1.9, 1.9)], [(0, 0), (.6, 0), (0, 2), (.6, 2)], (.62, .56, .56))
        e.caja('sillarT', M, x0, x1, -1.9, 1.9, alto - .2, alto + 1.6, 6, 6, techo='sillarT'); e.caja('sillarT', M, x0, x1, -2.6, 2.6, -14, .3, 6, 6, techo='sillarT')
    for sg in (-1, 1): e.nodo(12); e.caja('sillarT', M, sg * (a + 13) - 13, sg * (a + 13) + 13, -2, 2, -14, alto + 1.6, 7, 7, techo='sillarT')


def bera(e, M, an=26.0, h=26.0):
    """el arco de Bera, a un lado de la carretera"""
    e.nodo(12); a = an / 2; v = an * .18
    for z, c in ((-3.2, (1, 1, .98)), (3.2, (.74, .70, .70))): e.cuadro('bera', M.p(-a, 0, z), M.p(a, 0, z), h, (0, 1, 0, 1), c)
    for x in (-a, a): e.tira('sillarT', [M.p(x, y, z) for y in (0, h) for z in (-3.2, 3.2)], [(0, 0), (1, 0), (0, 4), (1, 4)], (.86, .82, .8))
    A = np.linspace(0, np.pi, 9); q = [(v, 0)] + [(v * np.cos(x), h * .484 + v * np.sin(x)) for x in A] + [(-v, 0)]; e.tira('sillarT', [M.p(x, y, z) for x, y in q for z in (-3.2, 3.2)], [(i * .8, k) for i in range(len(q)) for k in (0, 1)], (.60, .54, .54)); e.caja('cornisa', M, -a - .8, a + .8, -4, 4, h, h + 1.8, 6, 1.8, techo='sillarT'); e.caja('sillarT', M, -a - 1, a + 1, -4.2, 4.2, -6, .2, 6, 6, techo='sillarT')


def sitges(e, M):
    """la iglesia sobre la punta: la fachada, la nave, la torre del campanario y la del reloj, y la escalinata"""
    e.nodo(12); e.caja('sillarT', M, -34, 34, -10, 44, -16, 0, 8, 8, techo='explanada'); e.nodo(12); e.caja('sitges', M, -13, 13, 0, 42, 0, 24, 26, 24, caras=(0,)); e.caja('oro', M, -13, 13, 0, 42, 0, 22, 8, 8, caras=(1, 2, 3), techo='teja'); mu.fronton(e, M, 26, 24, 6, -.3); e.tira('sitges', [M.p(-13, 24, .2), M.p(0, 30, .2), M.p(13, 24, .2)], [(0, .9), (.2, .96), (.4, .9)], (1, 1, 1))
    c = circulo(M, 19, 8, 5.4, 8, np.pi / 8); e.nodo(12); e.prisma('sillarT', c, M.y - 1, M.y + 30, 5, 5); e.prisma('torreB', c, M.y + 30, M.y + 39, 4.2, 9); e.prisma('cornisa', circulo(M, 19, 8, 6, 8, np.pi / 8), M.y + 39, M.y + 40.4, 5, 1.4); e.tapa('oro', c, M.y + 40.4); cupula(e, 'azul', M, 19, 8, 3.4, 40.4, 4, 8, 3); N = Marco(M.p(-18, 0, 6), M.ang); e.nodo(12); e.caja('sitges', N, -4, 4, -4, 4, 0, 27, 26, 24, techo='teja'); e.caja('cornisa', N, -4.6, 4.6, -4.6, 4.6, 27, 28.4, 5, 1.4, techo='oro')
    for i in range(5): e.caja('oro', M, -12 - i * 1.2, 12 + i * 1.2, -10 - (i + 1) * 2.6, -10 - i * 2.6, -16, -1 - i * 2.4, 8, 4, techo='cal')


def vinas(e, t, g):
    """las cepas en hileras a los dos lados, y un cipres de cuando en cuando"""
    n = 0
    for s in range(3770, 4590, 12):
        for sg in (-1, 1):
            if mu.cultivo(s, sg, YO) != 'vina': continue
            for d in (6.4, 9.6, 12.8, 16, 20, 25):
                l = [sg * (t.ancho(q) + 2.1 + d) for q in (s, s + 12)]
                if any(abs(t.hueco(q, x)) < abs(x) - 2 or g.libre(t.p(q, x)[[0, 2]]) < d - 3 for q, x in zip((s, s + 12), l)): continue
                a, b = (t.p(q, x, -.35 - max(0, d - 6) * 4.1 / 24) for q, x in zip((s, s + 12), l)); e.grupo(('ce', s // 48, sg, d > 14), 5); e.cuadro('cepas', a, b, 1.75, (0, 2.6, 0, 1), (1, 1, .96)); n += 1
    print('cepas: %d' % n)


def bodega(e, g, M):
    """la de la A-3, con las tinajas solo de cerca (son 1.800 vertices que se dibujaban desde toda la etapa)"""
    n = len(e.nodos); rm.bodega(e, g, M)
    for x in e.nodos[n:]: x[2] = min(x[2], 6) if x[2] == 9 else x[2]


def luces(e, t):
    """el halo de las farolas, en Tarragona y en el puente"""
    for s in range(20, t.largo - 40, 4):
        for sg in (-1, 1):
            if (s // 4 + (sg > 0) * 2) % 8 == 2 and C0 <= s < C1 and (s // 4 + (sg > 0) * 2) % (3 if sg > 0 else 5): e.grupo(('h', s // 128), 7); e.cruz('halo', t.p(s, sg * (t.ancho(s) + 3.1), 4.9), 5, 5, 1, t.rumbo(s), uno=True)
    for sg in (-1, 1):
        for s in np.linspace(PUENTE[0] + 4, PUENTE[1] - 4, 6): e.grupo(('h', sg, 0), 7); e.cruz('halo', t.p(s, sg * (t.ancho(s) + 2.6), 5.2), 5, 5, 1, t.rumbo(s), uno=True)


def todo(e, t):
    g = lv.Costa(t, CERROS, RIO, RIO_Y, 34, 34, 0.0, (C0 - 60, C1 + 40), COSTA); g.laguna = (1760, 2780); lv.suelo(e, t, YO, g); lv.mar(e, t, g)
    rm.horizonte(e, g, lambda s: 'telon_bcn' if s >= 5150 else 'telon_lomas' if 3480 < s < 4600 else 'telon_albufera' if 1700 < s < 2700 else 'telon_costa'); mu.calles(e, t, YO); lv.paseo(e, t, C0, C1, 1); P = lv.viaducto(e, t, g, YO, agua='rio'); r = np.random.RandomState(12); cara = g.cara; oc = []
    mu.grande(e, 1.25, fadri, cara(270, 176, 0, h=0)); rm.pueblo(e, g, 270, 190, 0, 12, r, False, 56, 34)
    i = cara(510, 300, 8); i.y = MAR; peniscola(e, i); lv.castillo(e, cara(760, 215, 0, h=0), 1.0, 'xivert'); q = cara(980, 420, 60); q.y = MAR; lv.penon(e, q, [(44, -4), (38, 7), (24, 20), (8, 28)], 9, 'roca', 1.5); rm.pueblo(e, g, 1450, 178, 0, 14, r, azul=True); lv.faro_(e, cara(1210, 150, 10, h=-.5), 1.3)
    for d, l, a in ((124, -20, .4), (132, 14, -.3), (150, 38, -.6)): e.nodo(10); mu.barraca(e, cara(1690, d, l, giro=a, h=1.4), 2.6)
    e.nodo(11); rm.castillo(e, cara(2290, 205, 0, giro=.3, h=2), 1.35, redondas=False); rm.pueblo(e, g, 2290, 160, 0, 13, r, False, 58, 26); colgante(e, t, P)
    c = t.p(2480); a = t.rumbo(2480); p = c + np.array([-np.sin(a), 0, -np.cos(a)]) * SALOU[0] + np.array([np.cos(a), 0, -np.sin(a)]) * SALOU[1]; p[1] = 1.0; print('Salou: a %d m de la carretera mas cercana, mar: %s' % (np.hypot(*(g.C[:, [0, 2]] - p[[0, 2]]).T).min(), g.mar(p[[0, 2]]))); pz.salou(e, g, Marco(p, float(np.arctan2(c[0] - p[0], c[2] - p[2])) + .12), .86); cartel(e, t, 2440, 'salou', 0, 1, 7.4, 1.5)
    a = cara(2790, 150, 6, h=5); anfiteatro(e, a); foro(e, cara(2790, 122, 0, h=1.5)); mu.grande(e, 1.12, catedral, cara(3030, 184, 0, h=1)); f = cara(3270, 330, 30); f.y = MAR; lv.penon(e, f, [(26, -3), (22, 4), (18, 6)], 5, tapa=True); lv.faro_(e, Marco(f.p(0, 6, 0), f.ang), 1.6)
    M = cara(3520, 178, 0, h=0); M.y = min(g.y(M.q(x, 0)) for x in (-60, -30, 0, 30, 60)) + 1.5; acueducto(e, g, M); bera(e, cara(3760, 128, 0, h=.6)); montserrat(e, g)
    bodega(e, g, cara(4000, 150, -24, h=.8)); rm.pueblo(e, g, 4240, 176, 0, 13, r); c = cara(4240, 122, 24, h=.2); e.nodo(11); e.caja('sillarT', c, -9, 9, -2, 6, -5, 2, 6, 6, techo='sillarT'); e.cuadro('castell', c.p(-7, 1.9, 0), c.p(7, 1.9, 0), 28, (0, 1, 0, 1), (1, 1, 1))
    bodega(e, g, cara(4480, 150, 10, h=.8)); mu.grande(e, 1.1, sitges, cara(4720, 168, 0, h=5)); rm.pueblo(e, g, 4970, 176, 0, 15, r, True, 60, 34); lv.castillo(e, cara(5450, 205, 0, h=0), .95, 'costa')
    for s, d, w in VISTAS: oc.append([sitio(t, s, a, l)[[0, 2]] for a, l in ((-30, -13), (-30, 13), (d - 20, w), (d + 75, w + 6), (d + 75, -w - 6), (d - 20, -w))])
    mu.ciudad(e, t, g, oc, YO); k = 0
    for s, sg in ((120, -1), (190, 1), (390, -1), (660, -1), (1310, -1), (1390, 1), (1590, -1), (1640, 1), (1800, 1), (1850, -1), (2010, 1), (2100, -1), (2200, 1), (2680, -1), (3900, 1), (3960, -1), (4180, 1), (4420, -1), (4640, -1), (5060, -1), (5360, -1), (5620, -1), (5860, -1), (6020, -1)):
        l = sg * (t.ancho(s) + 18); M = g.marco(s, l, -sg * np.pi / 2 + r.uniform(-.25, .25), 1.2)
        if g.libre(M.o) > 11 and not any(cruzan(rect(M, -11, 15, 0, 10), o) for o in oc):
            if 1700 < s < 2495: e.nodo(9); mu.barraca(e, M, 1.25)
            else: mu.casa_huerta(e, M, r)
            k += 1
    n = 0
    for s in range(1780, 2460, 62):                             # los flamencos, en los arrozales
        for sg in (-1, 1):
            l = sg * (t.ancho(s) + r.uniform(20, 30))
            if abs(t.hueco(s, l)) >= abs(l) - 1 and g.libre(t.p(s, l)[[0, 2]]) > 14: e.nodo(9); u, v = g.p(s, l, -.2), g.p(s + 9, l * 1.05, -.2); e.cuadro('flamencos', u, v, 4.4, (0, 1, 0, 1), (1, 1, 1)); n += 1
    lv.flota(e, t, g, ((480, 1350, 14, 50, 320), (2900, 3480, 14, 30, 260), (4650, 6100, 22, 40, 320)), r); lv.orilla(e, t, g, YO); vinas(e, t, g); luces(e, t); print('casas: %d, flamencos: %d' % (k, n))
    portico(e, t, 200, 'dorA', (0, 1)); portico(e, t, 1100, 'dorA', (2,)); portico(e, t, 1890, 'dorB', (0,)); portico(e, t, 2720, 'dorB', (1,)); portico(e, t, 3480, 'dorB', (2, 3)); portico(e, t, 4660, 'dorC', (0,)); portico(e, t, 5160, 'dorC', (1, 3)); portico(e, t, 5860, 'dorC', (3,))
    cartel(e, t, 1380, 'dorA', 3); cartel(e, t, 3930, 'dorC', 2); return g
