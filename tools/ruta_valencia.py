"""ruta_valencia.py: VALENCIA, quinta etapa de la RUTA ESPANOLA (docs/RUTA_ESPANOLA.md): SEG71.DAT. Todo hecho aqui: la Ciudad de las
Artes con su puente, el Mercado de Colon, la estacion del Norte y la plaza de toros, el Ayuntamiento con la falla plantada, el Mercado
Central, la Lonja, la catedral y el Micalet, las torres de Quart y de Serranos, el jardin del Turia, el estadio, el puerto y la
Malvarrosa. Trazado: ruta_traza.va; texturas: ruta_tex_va.py; piezas de base: madrid.py, ruta_mancha.py, ruta_murcia.py y ruta_levante.py."""
import sys
import numpy as np
import ruta_traza as rt, ruta_mancha as rm, ruta_murcia as mu, ruta_levante as lv, mascleta
from madrid import Marco, luz, cruzan
from madrid_mon import circulo, rect, cupula, bulto
from ruta_mancha import sitio, cartel, portico
from ruta_murcia import grande, fronton, frontal

YO = sys.modules[__name__]
MAR, RIO_Y = lv.MAR, -5.4                                       # el Turia es un jardin: su suelo
C0, C1 = rt.VA_CIUDAD; PUENTE = rt.VA_PUENTE; RIO = rt.VA_RIO
RIBERA = 'cesped'
COSTA = ((0, 780), (5120, 780), (5380, 132), (5640, 104), (6000, 104), (6100, 230), (6200, 250))
CERROS = [(300, 0, -430, 16, 190), (1200, 0, -420, 14, 180)]
VISTAS = [(260, 200, 70), (470, 200, 74), (740, 185, 74), (990, 190, 84), (1250, 200, 80), (1500, 165, 56), (1720, 190, 56), (2020, 162, 40), (2260, 166, 52), (2500, 170, 46), (2730, 170, 50), (3060, 155, 40), (3290, 172, 54), (3520, 160, 44), (3760, 172, 54), (4010, 160, 34), (4240, 160, 40), (4700, 158, 44), (4930, 190, 74), (5250, 165, 44)]
HUERTA = [(0, 230, 0, 'huertoN'), (230, 1900, 0, 'cesped'), (5180, 5330, -1, 'cesped'), (5330, 6010, -1, 'cesped'), (5180, 6010, 1, 'costa'), (6010, 6200, 0, 'huertoN')]
CAMPOS = ('huertoN', 'cesped', 'huertoL', 'huertoN', 'cesped')
ZONAS = [(C0 + 6, 2960, 'ensanche'), (2960, 4460, 'centro'), (4602, C1 - 6, 'moderna')]
EST = {'ensanche': ('enA', 'enB', 'enC', 'vbE', 'enD', 'enA'), 'centro': ('enC', 'enA', 'enD', 'enB', 'enC'), 'moderna': ('vbE', 'vbF', 'vbG', 'vbF')}
PLANTAS = {'ensanche': (5, 8), 'centro': (4, 6), 'moderna': (7, 12)}


# ---------------------------------------------------------------- la Ciudad de las Artes
def estanque(e, M, x0, x1, z0, z1):
    e.nodo(11); e.caja('trencadis', M, x0, x1, z0, z1, -9, .5, 12, 12); e.tapa('estanque', rect(M, x0 + 1.2, x1 - 1.2, z0 + 1.2, z1 - 1.2), M.y + .62, 26); e.tapa('trencadis', rect(M, x0, x1, z0, z1), M.y + .5, 12)


def palau(e, M):
    """el Palau de les Arts: el casco blanco, abierto por los lados, y la pluma que lo cubre"""
    estanque(e, M, -92, 92, -34, 34)
    for y, a, b, h, tx in ((.5, 62, 22, 8, 'cristalera'), (8.5, 60, 21, 3, 'trencadis'), (11.5, 54, 19, 9, 'cristalera'), (20.5, 52, 18.4, 3, 'trencadis'), (23.5, 44, 16, 9, 'cristalera'), (32.5, 42, 15, 3, 'trencadis'), (35.5, 32, 12, 10, 'cristalera')):
        c = [M.q(a * np.cos(k), b * np.sin(k)) for k in np.arange(14) * np.pi / 7]; e.nodo(12); e.prisma(tx, c, M.y + y, M.y + y + h, 9, 9); e.tapa('trencadis', c, M.y + y + h, 12)
    X = np.linspace(-1, 1, 13)
    for sg in (-1, 1):                                          # las dos valvas del casco: del suelo, a proa y a popa, hasta la cresta
        e.nodo(12); P = []; C = []
        for u in X: w = np.sqrt(max(0, 1 - u * u)); P += [M.p(80 * u, 3 + 13 * abs(u) ** 3 + 26 * w ** 3 * (u > -.55), sg * (3 + 23 * w)), M.p(80 * u, 14 + 44 * w, sg * (1 + 9 * w))]; N = np.array([.3 * u, .45, sg * 1.0]); W = M.ex * N[0] + M.ez * N[2]; C += [luz(np.array([W[0], .45, W[1]]) / 1.14)] * 2
        e.tira('trencadis', P, [(i // 2, i % 2 * 2) for i in range(len(P))], C); Q = [M.p(80 * u, 14 + 44 * np.sqrt(max(0, 1 - u * u)) + o * 5 * np.sqrt(max(0, 1 - u * u)), sg * (1 + 9 * np.sqrt(max(0, 1 - u * u))) * (1 - o)) for u in X for o in (0, 1)]; e.tira('trencadis', Q, [(i // 2, i % 2) for i in range(len(Q))], (1, 1, 1) if sg < 0 else (.86, .87, .9))
    U = np.linspace(-.98, .74, 12); f = lambda u: 22 + 52 * np.sqrt(max(0, 1 - u * u)); e.nodo(12)            # la pluma
    for y, c in ((0, (.84, .86, .9)), (2.2, (1, 1, 1))): e.tira('trencadis', [M.p(96 * u, f(u) + y, v * (2 + 8 * np.sqrt(max(0, 1 - u * u)))) for u in U for v in (-1, 1)], [(i // 2, i % 2) for i in range(2 * len(U))], c)
    e.tira('trencadis', [M.p(96 * u, f(u) + y, -(2 + 8 * np.sqrt(max(0, 1 - u * u)))) for u in U for y in (0, 2.2)], [(i // 2, i % 2 / 4) for i in range(2 * len(U))], (.96, .97, .98)); e.caja('trencadis', M, 58, 62, -3, 3, 0, 60, 8, 8, tono=.95)


def hemisferic(e, M):
    """el Hemisferic: el ojo, con su parpado y el estanque"""
    estanque(e, M, -78, 78, -40, 30); a, h = 56, 33; A = np.linspace(0, np.pi, 17)
    e.nodo(12); e.cuadro('ojo', M.p(-a, .7, -3), M.p(a, .7, -3), h * 1.02, (0, 1, 0, 1), (1, 1, 1)); r = lambda z: np.sqrt(max(0, 1 - (z / 27.0) ** 2))
    for z0, z1 in ((-3, 10), (10, 18), (18, 24), (24, 26.6)):
        e.nodo(12); P = [M.p(a * r(z) * np.cos(k) * (1.05 if z == -3 else 1), .5 + h * r(z) * np.sin(k) * (1.05 if z == -3 else 1), z) for k in A for z in (z0, z1)]; e.tira('trencadis', P, [(i // 2 * .6, i % 2) for i in range(len(P))], [luz(np.array([(M.ex * np.cos(k))[0], np.sin(k), (M.ex * np.cos(k))[1]])) for k in A for _ in (0, 1)])
    e.nodo(12)                                                 # el parpado, abierto: un arco que vuela por delante
    for k0, k1 in ((1, 6), (10, 15)): P = [M.p(a * 1.03 * np.cos(k), .5 + h * 1.05 * np.sin(k), z) for k in A[k0:k1 + 1] for z in (-3, -11 * np.sin(k) - 3)]; e.tira('trencadis', P, [(i // 2 * .6, i % 2) for i in range(len(P))], (.98, .98, .99))
    for x in (-66, 66): e.nodo(11); e.tira('trencadis', [M.p(x, .5, -8), M.p(x * .8, 12, 0), M.p(x, .5, 14)], [(0, 0), (1, 1), (2, 0)], (.92, .93, .95))


def museu(e, M):
    """el museo: las costillas blancas, los contrafuertes y la cubierta en dientes"""
    estanque(e, M, -104, 104, -30, -2); L, h, f = 96, 36, 34; e.nodo(12); e.caja('trencadis', M, -L - 3, L + 3, -2, f + 6, -8, 1, 12, 12, techo='trencadis')
    e.nodo(12); e.caja('costillas', M, -L, L, 0, f, 1, h, 32, h - 1)
    for i in range(12): x0, x1 = -L + i * 16, -L + (i + 1) * 16; e.nodo(12); e.tira('trencadis', [M.p(x0, h, -1), M.p(x0, h, f + 1), M.p((x0 + x1) / 2, h + 9, 6), M.p((x0 + x1) / 2, h + 5, f), M.p(x1, h, -1), M.p(x1, h, f + 1)], [(0, 0), (0, 3), (1, 0), (1, 3), (2, 0), (2, 3)], [(.96, .97, 1)] * 2 + [(1, 1, 1)] * 2 + [(.86, .87, .9)] * 2); e.tira('trencadis', [M.p(x0, h, -1), M.p((x0 + x1) / 2, h + 9, 6), M.p(x1, h, -1)], [(0, 0), (1, 1), (2, 0)], (1, 1, 1))
    for i in range(13):
        x = -L + i * 16
        if i % 4 == 0: e.nodo(12)
        for d, c in ((-.8, (.98, .98, 1)), (.8, (.78, .8, .84))): e.tira('trencadis', [M.p(x + d, .5, -13), M.p(x + d, h - 2, -.2), M.p(x + d, .5, -.2)], [(0, 0), (0, 3), (1, 0)], c)
        e.tira('trencadis', [M.p(x - .8, .5, -13), M.p(x + .8, .5, -13), M.p(x - .8, h - 2, -.2), M.p(x + .8, h - 2, -.2)], [(0, 0), (.2, 0), (0, 3), (.2, 3)], (1, 1, 1))


def agora(e, M):
    """el Agora: la almendra azul con sus costillas blancas"""
    P = [(1.0, -6), (1.0, 8), (.95, 22), (.80, 38), (.55, 52), (.24, 63), (.02, 68)]; n = 14; c = lambda k: [M.q(41 * k * np.cos(a), 25 * k * np.sin(a)) for a in np.arange(n) * 2 * np.pi / n]
    for (k0, y0), (k1, y1) in zip(P[:-1], P[1:]): e.nodo(12); e.prisma('agora', c(k0), M.y + y0, M.y + y1, 12, 12, pol2=c(k1), tono=1.12)
    for q in range(2):
        e.nodo(12)
        for i in range(q, n, 2): a = i * 2 * np.pi / n; u, v = np.cos(a), np.sin(a); t = np.array([-v, u]) * .9; e.tira('trencadis', [M.p(41 * k * 1.02 * u + s * t[0], y + .3, 25 * k * 1.02 * v + s * t[1]) for k, y in P for s in (-1, 1)], [(i // 2, i % 2 * .2) for i in range(2 * len(P))], (1, 1, 1) if v < 0 else (.8, .82, .86))


def assut(e, M, k=1.0):
    """el puente de l'Assut de l'Or: el mastil curvo y el abanico de tirantes"""
    e.nodo(12); e.caja('trencadis', M, -92 * k, 92 * k, -8, 8, 9, 12, 12, 12, techo='asfalto'); [e.caja('trencadis', M, x * k - 3, x * k + 3, -5, 5, -10, 9, 8, 8, tono=.9) for x in (-80, -28, 30, 80)]
    P = [(28, 10, 5.6), (31, 30, 5.0), (31, 50, 4.4), (28, 72, 3.6), (22, 94, 2.8), (12, 116, 1.6)]
    for (x0, y0, a0), (x1, y1, a1) in zip(P[:-1], P[1:]): e.nodo(12); e.prisma('trencadis', rect(M, (x0 - a0) * k, (x0 + a0) * k, -a0 * .7, a0 * .7), M.y + y0 * k, M.y + y1 * k, 8, 8, pol2=rect(M, (x1 - a1) * k, (x1 + a1) * k, -a1 * .7, a1 * .7))
    for z in (-6, 6):                                          # los cables: un abanico (la textura, estrecha arriba y ancha abajo)
        e.nodo(12); n = 9
        for i in range(n): x0, x1 = (-90 + 100 * i / n) * k, (-90 + 100 * (i + 1) / n) * k; u0, u1 = i / n, (i + 1) / n; h = lambda u: (13 + (96 - 66 * u) * 1.0) * k; X = lambda u: (13.5 + 16 * u) * k; e.tira('cables', [M.p(x0, 12, z), M.p(X(u0), h(u0), 0), M.p(x1, 12, z), M.p(X(u1), h(u1), 0)], [(u0, 0), (u0, 1), (u1, 0), (u1, 1)], (1, 1, 1))
    e.nodo(12); [e.tira('cables', [M.p(82 * k, 12, z), M.p(14 * k, 112 * k, 0), M.p(90 * k, 12, z), M.p(17 * k, 106 * k, 0)], [(0, 0), (0, 1), (.25, 0), (.25, 1)], (1, 1, 1)) for z in (-4, 4)]


def oceano(e, M):
    """el restaurante del Oceanografic: ocho petalos de paraboloide sobre el agua"""
    estanque(e, M, -34, 34, -32, 40); n = 8; e.nodo(12); V = lambda a, r, y: M.p(r * np.cos(a), y, r * np.sin(a)); e.prisma('cristalera', circulo(M, 0, 0, 15, 16), M.y + .5, M.y + 9, 8, 8)
    for k in range(n):
        a = k * 2 * np.pi / n; h = np.pi / n; e.nodo(12); c, v0, v1, p0, p1, t = V(a, .1, 9), V(a - h, 19, 2.4), V(a + h, 19, 2.4), V(a - h * .45, 27, 15), V(a + h * .45, 27, 15), V(a, 30, 21)
        for q, f in (((v0, c, p0), .92), ((p0, c, t), 1.03), ((t, c, p1), .99), ((p1, c, v1), .86)): W = (q[0] + q[2]) / 2 - M.p(0, 0, 0); e.tira('trencadis', q, [(0, 0), (1, 1.4), (2, 0)], np.array([.98, .99, 1.0]) * f)
        e.tira('cristalera', [v0, p0, V(a - h * .4, 17, 2), t, V(a + h * .4, 17, 2), p1, v1], [(0, 0), (.4, .8), (.5, 0), (1, 1), (1.5, 0), (1.6, .8), (2, 0)], (.94, .97, 1))
    e.nodo(12); e.prisma('trencadis', circulo(M, 34, 26, 9, 12), M.y - 4, M.y + 6, 8, 8); cupula(e, 'cristalera', M, 34, 26, 9, 6, 9, 12, 4)


# ---------------------------------------------------------------- el centro
def colon(e, M):
    """el Mercado de Colon: el arco de ladrillo y, detras, la nave de hierro"""
    e.nodo(12); e.cuadro('gablete', M.p(-24, -.4, 0), M.p(24, -.4, 0), 44, (0, 1, 0, 1), (1, 1, 1)); e.nodo(11); A = np.linspace(0, np.pi, 9); P = [M.p(18 * np.cos(a), 16 + 11 * np.sin(a), z) for a in A for z in (1, 62)]; e.tira('teja', P, [(i // 2, i % 2 * 8) for i in range(len(P))], [luz(np.array([(M.ex * np.cos(a))[0], np.sin(a), (M.ex * np.cos(a))[1]])) for a in A for _ in (0, 1)])
    for sg in (-1, 1): e.nodo(11); e.tira('cristalera', [M.p(sg * 18, y, z) for z in np.linspace(1, 62, 7) for y in (0, 16)], [(i // 2, i % 2 * 2) for i in range(14)], (.9, .92, .94)); e.caja('enB', M, sg * 24 - 4, sg * 24 + 4, 1, 9, -4, 22, 8, 7.2, techo='teja'); e.tira('teja', [M.p(sg * 18, 13, 4), M.p(sg * 18, 13, 60), M.p(sg * 27, 8, 4), M.p(sg * 27, 8, 60)], [(0, 0), (8, 0), (0, 2), (8, 2)], (1, .98, .95))


def norte(e, M):
    """la estacion del Norte: el cuerpo largo, el central con el reloj y las torres, y la marquesina"""
    frontal(e, M, 'norte', 84, 24, 17, 21); e.nodo(11); e.caja('norte', M, -13, 13, -2.4, 4, -4, 22.5, 26, 26.5); e.caja('cornisa', M, -13.6, 13.6, -3, 4.4, 22.5, 24.3, 6, 1.8, techo='cal'); fronton(e, M, 20, 24.3, 6, -3); e.cuadro('esfera', M.p(-2.4, 24.8, -3.3), M.p(2.4, 24.8, -3.3), 4.8, (0, 1, 0, 1), (1, 1, 1)); e.cuadro('rotE', M.p(-10, 9.4, -2.6), M.p(10, 9.4, -2.6), 3.2, (0, 1, 0, 1), (1, 1, 1))
    for x in (-37, 37, -15.6, 15.6): a = 5 if abs(x) > 20 else 2.6; e.nodo(11); e.caja('norte', M, x - a, x + a, -1.4, 2 * a - 1.4, -4, 24, 2 * a, 28); e.caja('cornisa', M, x - a - .5, x + a + .5, -1.9, 2 * a - .9, 24, 25.6, 6, 1.6); e.prisma('teja', rect(M, x - a - .5, x + a + .5, -1.9, 2 * a - .9), M.y + 25.6, M.y + 31, 4, 4, pol2=rect(M, x - .3, x + .3, a - 1.7, a - 1.1))
    e.nodo(12); A = np.linspace(0, np.pi, 11); P = [M.p(32 * np.cos(a), 6 + 25 * np.sin(a), z) for a in A for z in (26, 120)]; e.tira('chapaV' if False else 'cristalera', P, [(i // 2, i % 2 * 8) for i in range(len(P))], (.72, .78, .8)); e.tira('cristalera', [M.p(0, 6, 26)] and [M.p(32 * np.cos(a) * o, 6 + 25 * np.sin(a) * o, 26) for a in A for o in (0, 1)], [(np.cos(a) * o * 2, np.sin(a) * o * 2) for a in A for o in (0, 1)], (.95, .97, 1))


def toros(e, M, r=30.0):
    n = 24; e.nodo(12); a, b = circulo(M, 0, 0, r, n), circulo(M, 0, 0, r - 9, n); e.prisma('oro', a, M.y - 6, M.y, 8, 6); e.prisma('cosoV', a, M.y, M.y + 23, 2 * np.pi * r / 6, 23); e.nodo(12); e.prisma('teja', circulo(M, 0, 0, r + .9, n), M.y + 22.8, M.y + 26, 5, 5, pol2=b); e.prisma('oro', b, M.y + 14, M.y + 26, 8, 8, tono=.7); e.cuadro('rotT', M.p(-9, 5.4, -r - .6), M.p(9, 5.4, -r - .6), 3, (0, 1, 0, 1), (1, 1, 1)); e.nodo(11)
    for x in np.linspace(-27, 27, 7): z = -np.sqrt(r * r - x * x); e.cuadro('cono', M.p(x, 24, z), M.p(x + .2, 24, z), 7, (0, 1, 0, 1), (.7, .7, .7)); e.cuadro('franjas', M.p(x + .2, 28.6, z), M.p(x + 3.6, 28.6, z), 2.2, (0, .5, 0, 1), (1, .9, .4))


def ayuntamiento(e, M):
    """el Ayuntamiento: el cuerpo de piedra clara, la torre del reloj y las cupulas de las esquinas"""
    frontal(e, M, 'aytoV', 72, 30, 22, 24, techo='cupula'); e.nodo(11); e.caja('aytoV', M, -12, 12, -3, 3, -4, 25, 24, 29); e.caja('cornisa', M, -12.7, 12.7, -3.7, 3.4, 25, 27, 6, 2, techo='cal'); [e.prisma('cal', circulo(M, x, -4.4, .8, 8), M.y + .5, M.y + 9, 3, 9, tono=1.02) for x in (-8, -3, 3, 8)]; e.caja('cornisa', M, -10, 10, -5.8, -2.8, 9, 10.6, 6, 1.6, techo='oro'); e.nodo(11)
    e.caja('oro', M, -4.6, 4.6, -1.6, 7.6, 27, 40, 9.2, 9); e.cuadro('esfera', M.p(-3.2, 31.6, -1.8), M.p(3.2, 31.6, -1.8), 6.4, (0, 1, 0, 1), (1, 1, 1)); e.caja('cornisa', M, -5.3, 5.3, -2.3, 8.3, 40, 41.8, 6, 1.8, techo='cal'); e.prisma('torreB', circulo(M, 0, 3, 3.4, 8), M.y + 41.8, M.y + 48, 5, 6.2); cupula(e, 'cupula', M, 0, 3, 3.8, 48, 4.6, 8, 3); e.cuadro('cono', M.p(-.12, 52, 3), M.p(.12, 52, 3), 5, (0, 1, 0, 1), (.4, .4, .4))
    for x in (-30, 30): e.nodo(11); e.caja('aytoV', M, x - 7, x + 7, -1.6, 12.4, 0, 27, 14, 27); e.caja('cornisa', M, x - 7.7, x + 7.7, -2.3, 13.1, 27, 29, 6, 2, techo='cal'); e.prisma('oro', circulo(M, x, 5.4, 5.6, 8), M.y + 29, M.y + 33, 4, 4); cupula(e, 'cupula', M, x, 5.4, 6, 33, 7, 12, 4); e.prisma('cal', circulo(M, x, 5.4, .9, 6), M.y + 39.6, M.y + 43, 2, 3)


def falla(e, M):
    """la falla plantada: el remate y las escenas de alrededor, sobre su base de colores"""
    e.nodo(11); c = circulo(M, 0, 0, 13, 12); e.prisma('franjas', c, M.y - 3, M.y + 1.6, 6.8, 2.3); e.tapa('agora', c, M.y + 1.6); e.prisma('agora', circulo(M, 0, 0, 7, 8), M.y + 1.6, M.y + 9, 6, 6); e.tapa('liso', circulo(M, 0, 0, 7.4, 8), M.y + 9); e.nodo(11); q = lambda i, x, y, z, h: e.cuadro('ninot%d' % i, M.p(x - h / 4, y, z), M.p(x + h / 4, y, z), h, (0, 1, 0, 1), (1, 1, 1)); q(0, 0, 9, 0, 32); q(3, -7.6, 7, -1, 25); q(1, 8, 6.6, -1.4, 21)
    e.nodo(11); [q(*v) for v in ((2, -6.4, 1.6, -8, 13), (1, 6, 1.6, -9, 11), (0, 11.4, 1.6, -3, 12), (2, 0, 1.6, -11, 9), (3, -12, 1.6, -2, 13))]; e.cuadro('rotF', M.p(-8, -1, -13.6), M.p(8, -1, -13.6), 3.4, (0, 1, 0, 1), (1, 1, 1))


def mercado(e, M):
    """el Mercado Central: las naves de hierro y vidrieras, la cupula grande y las veletas"""
    e.nodo(11); e.caja('mercado', M, -40, 40, 0, 44, -4, 17, 20, 21); e.caja('cornisa', M, -40.6, 40.6, -.6, 44.6, 17, 18.6, 6, 1.6); e.prisma('teja', rect(M, -40.6, 40.6, -.6, 44.6), M.y + 18.6, M.y + 24, 5, 4, pol2=rect(M, -30, 30, 14, 30)); e.nodo(11); e.caja('mercado', M, -12, 12, -4, 4, -4, 24, 24, 28); fronton(e, M, 25, 24, 8, -4.4); e.cuadro('rotM', M.p(-9, 18.6, -4.3), M.p(9, 18.6, -4.3), 3.6, (0, 1, 0, 1), (1, 1, 1))
    e.nodo(12); e.prisma('mercado', circulo(M, 0, 24, 13, 12), M.y + 20, M.y + 29, 13.6, 13, v0=.3); cupula(e, 'cristalera', M, 0, 24, 13.4, 29, 13, 16, 5); e.prisma('torreB', circulo(M, 0, 24, 2.2, 8), M.y + 41, M.y + 46, 4, 5); cupula(e, 'cupula', M, 0, 24, 2.6, 46, 3.4, 8, 3); e.cuadro('cono', M.p(-.12, 49, 24), M.p(.12, 49, 24), 6, (0, 1, 0, 1), (.4, .4, .4)); e.tira('agora', [M.p(-2.4, 52, 24), M.p(.4, 54.4, 24), M.p(3, 52.6, 24)], [(0, 0), (1, 1), (2, 0)], (.5, 1, .5))
    for x in (-27, 27): e.nodo(11); e.prisma('mercado', circulo(M, x, 10, 7, 10), M.y + 17, M.y + 23.6, 11, 9, v0=.3); cupula(e, 'cristalera', M, x, 10, 7.3, 23.6, 7, 12, 4); e.prisma('cal', circulo(M, x, 10, .9, 6), M.y + 30, M.y + 34, 2, 3)


def corona(e, M, x0, x1, z0, z1, y, h=6.0): e.caja('corona', M, x0, x1, z0, z1, y, y + h, h * 1.25, h)


def lonja(e, M):
    """la Lonja de la Seda: el salon almenado, la torre y el Consulado"""
    e.nodo(11); e.caja('lonja', M, -8, 30, 0, 26, -4, 21, 38, 25); corona(e, M, -8.4, 30.4, -.4, 26.4, 19.6, 6.6); e.tapa('oro', rect(M, -8, 30, 0, 26), M.y + 21); e.nodo(11); e.caja('lonja', M, -40, -18, 0, 26, -4, 19, 22, 23); corona(e, M, -40.4, -17.6, -.4, 26.4, 18, 6.6); e.tapa('oro', rect(M, -40, -18, 0, 26), M.y + 19)
    e.nodo(11); e.caja('micA', M, -18, -8, -1, 20, -4, 34, 10, 10); corona(e, M, -18.4, -7.6, -1.4, 20.4, 32.6, 6.6); e.tapa('oro', rect(M, -18, -8, -1, 20), M.y + 34); e.cuadro('micB', M.p(-16.6, 22, -1.2), M.p(-9.4, 22, -1.2), 9, (0, 1, 0, 1), (1.04, 1.04, 1.04))


def catedral(e, M):
    """la catedral: la puerta barroca, la nave, el cimborrio gotico y, a la izquierda, el Micalet"""
    e.nodo(12); e.caja('hierros', M, -10, 10, -2, 4, -3, 38, 20, 41); e.caja('cornisa', M, -10.6, 10.6, -2.6, 4.4, 38, 39.6, 6, 1.6, techo='oro'); fronton(e, M, 16, 39.6, 5, -2.4); e.nodo(12); e.caja('oro', M, -22, 22, 4, 62, -4, 20, 8, 8, techo='teja'); e.caja('oro', M, -12, 12, 4, 62, 20, 27, 8, 8, techo='teja')
    e.nodo(12); c = circulo(M, 0, 38, 10, 8, np.pi / 8); e.prisma('micB', c, M.y + 26, M.y + 36, 7.7, 10); e.prisma('micB', c, M.y + 36, M.y + 46, 7.7, 10); e.prisma('corona', circulo(M, 0, 38, 10.3, 8, np.pi / 8), M.y + 45, M.y + 50, 7.7, 5); e.tapa('teja', c, M.y + 46)
    x, z, r = -28, 6, 8.2; o = circulo(M, x, z, r, 8, np.pi / 8)
    for y0, y1, tx in ((-4, 9, 'micA'), (9, 22, 'micA'), (22, 35, 'micA'), (35, 49, 'micB')): e.nodo(12); e.prisma(tx, o, M.y + y0, M.y + y1, 6.4, y1 - y0)
    e.nodo(12); e.prisma('corona', circulo(M, x, z, r + .5, 8, np.pi / 8), M.y + 48, M.y + 53, 6.6, 5); e.tapa('oro', o, M.y + 49); e.caja('micB', Marco(M.p(x, 0, z), M.ang), -4, 4, -1.6, 1.6, 49, 59, 8, 10); fronton(e, Marco(M.p(x, 0, z), M.ang), 8.6, 59, 4, -1.7); e.cuadro('cono', M.p(x - .1, 62, z), M.p(x + .1, 62, z), 4, (0, 1, 0, 1), (.35, .35, .35))


def catalina(e, M):
    """la torre de Santa Catalina: hexagonal, barroca, en cinco cuerpos"""
    e.nodo(11); e.caja('oro', M, -16, 16, 5, 40, -5, 15, 8, 8, techo='teja'); y = -4
    for h, r, tx in ((14, 6.4, 'micA'), (11, 6.1, 'micA'), (11, 5.8, 'hierros'), (11, 5.5, 'torreB')): e.nodo(11); e.prisma(tx, circulo(M, 0, 0, r, 6), M.y + y, M.y + y + h, r, h, v0=.5 if tx == 'hierros' else 0); y += h; e.prisma('cornisa', circulo(M, 0, 0, r + .7, 6), M.y + y - .6, M.y + y + 1, 6, 1.6); e.tapa('oro', circulo(M, 0, 0, r + .7, 6), M.y + y + 1)
    e.nodo(11); e.prisma('torreB', circulo(M, 0, 0, 3, 6), M.y + y + 1, M.y + y + 8, 3, 7); cupula(e, 'azul', M, 0, 0, 3.4, y + 8, 4.4, 8, 3); e.cuadro('cono', M.p(-.1, y + 12, 0), M.p(.1, y + 12, 0), 4, (0, 1, 0, 1), (.35, .35, .35))


def puerta(e, M, tx, r, h, ancho, n=12, fase=0.0, k=1.0):
    """una puerta de la muralla: dos torres, por delante redondas, y el cuerpo del arco entre ellas"""
    a = ancho / 2; e.nodo(11); e.caja(tx, M, -a - 1, a + 1, -2, 9, -4, h * .82, 8, h, techo='oro'); corona(e, M, -a - 1, a + 1, -2.4, 9, h * .82 - 1.4, 6); A = np.linspace(0, np.pi, 11); e.tira('cono', [M.p(3.4 * np.cos(t) * 1.0, y, -2.2) for t in A for y in (0, 7 + 3.4 * np.sin(t))], [(i // 2 / 5, i % 2) for i in range(22)], (.36, .3, .26))
    for t0, t1 in zip(A[:-1], A[1:]): e.tira('oro', [M.p(q * np.cos(t), 7 + q * np.sin(t), -2.4) for t in (t0, t1) for q in (3.4, 5)], [(0, 0), (0, .2), (.2, 0), (.2, .2)], (1.08, 1.06, 1.02))
    for sg in (-1, 1): x = sg * (a + r * .86); c = circulo(M, x, 0, r, n, fase); e.nodo(11); e.prisma(tx, c, M.y - 4, M.y + h, 2 * r * np.sin(np.pi / n) * (2 if tx == 'quart' else 1), h + 4 if tx != 'quart' else 16); e.prisma('corona', circulo(M, x, 0, r + .5, n, fase), M.y + h - 1.4, M.y + h + 5.4, 8, 6.8); e.tapa('oro', c, M.y + h)


def estadio(e, M):
    """el campo de futbol, por fuera: la grada alta, los contrafuertes y las torres de luz"""
    P = lambda k, n=20: [M.q(62 * k * np.sign(np.cos(a)) * abs(np.cos(a)) ** .7, 46 * k * np.sign(np.sin(a)) * abs(np.sin(a)) ** .7) for a in np.arange(n) * 2 * np.pi / n + .1]; e.nodo(12); e.prisma('grada', P(1.0), M.y - 5, M.y + 20, 25, 25, v0=0, pol2=P(1.04)); e.prisma('grada', P(1.04), M.y + 20, M.y + 31, 25, 25, v0=.76, pol2=P(1.14)); e.nodo(12); e.prisma('cal', P(1.14), M.y + 31, M.y + 32.4, 8, 4, pol2=P(1.14)); e.prisma('grada', P(1.14)[::-1], M.y + 31, M.y + 14, 25, 25, pol2=P(.8)[::-1], tono=.8)
    for x in (-56, -20, 20, 56): e.nodo(11); e.cuadro('cono', M.p(x - .5, 30, -44), M.p(x + .5, 30, -44), 15, (0, 1, 0, 1), (.7, .7, .7)); e.caja('cono', M, x - 5.4, x + 5.4, -44.3, -43.4, 42.6, 49.6, 4, 4, tono=.6); e.cuadro('focosE', M.p(x - 5.2, 42.9, -44.4), M.p(x + 5.2, 42.9, -44.4), 6.4, (0, 1, 0, 1), (1, 1, 1))


def reloj(e, M):
    """el edificio del Reloj, en el puerto"""
    frontal(e, M, 'reloj', 46, 20, 18, 16, techo='cupula'); e.nodo(11); e.caja('reloj', M, -6, 6, -1.6, 9, -3, 24, 12, 27); e.caja('cornisa', M, -6.6, 6.6, -2.2, 9.6, 24, 25.6, 6, 1.6, techo='cal'); e.caja('cal', M, -4, 4, -.6, 7, 25.6, 33, 8, 8); e.cuadro('esfera', M.p(-3, 26.4, -.9), M.p(3, 26.4, -.9), 6, (0, 1, 0, 1), (1, 1, 1)); e.prisma('cupula', rect(M, -4.8, 4.8, -1.4, 7.8), M.y + 33, M.y + 40, 4, 5, pol2=rect(M, -.4, .4, 2.8, 3.6)); e.cuadro('cono', M.p(-.1, 40, 3.2), M.p(.1, 40, 3.2), 4, (0, 1, 0, 1), (.4, .4, .4))


def veles(e, M):
    """Veles e Vents: cuatro losas blancas voladas, corridas unas sobre otras"""
    for i, (x0, x1, z0, z1) in enumerate(((-26, 26, -4, 26), (-40, 30, -10, 22), (-28, 44, -6, 28), (-44, 26, -12, 20))): y = .4 + i * 7.6; e.nodo(12); e.caja('cristalera', M, -17, 17, 2, 18, y, y + 6.2, 7, 6.2); e.caja('trencadis', M, x0, x1, z0, z1, y + 6.2, y + 7.6, 12, 6, techo='trencadis'); e.tira('trencadis', [M.p(x, y + 6.2, z) for x in (x0, x1) for z in (z0, z1)], [(0, 0), (0, 2), (5, 0), (5, 2)], (.72, .74, .78))


# ---------------------------------------------------------------- el Turia y el parque
def turia(e, t, g):
    """el jardin en el cauce viejo: senderos, estanque, pinos, palmeras y naranjos, y el puente antiguo aguas arriba"""
    P = lv.viaducto(e, t, g, YO, agua=None, y0=RIO_Y - 2); r = np.random.RandomState(12); n = 0
    for sg in (-1, 1):
        for i in range(5): q = [sg * (24 + 64 * i + 16 * j) for j in range(5)]; e.nodo(9); e.tira('muroR', [P(x, v * 45, y) for v in (1,) for x in sorted(q) for y in (RIO_Y - 3, .2)], [(x / 8, y) for x in sorted(q) for y in (0, 1)], (.98, .95, .9)); e.tira('muroR', [P(x, -45, y) for x in sorted(q) for y in (RIO_Y - 3, .2)], [(x / 8, y) for x in sorted(q) for y in (0, 1)], (.84, .82, .79))
    xs = np.arange(-420, 421, 40.0)
    for i in range(0, len(xs) - 1, 7): q = xs[i:i + 8]; e.nodo(10); y = lambda x: RIO_Y - 1.6; e.tira('cesped', [P(x, v, y(x)) for x in q for v in (-46, 46)], [(x / 22, v) for x in q for v in (0, 4.2)], (.98, 1, .95)); w = lambda x: 9 * np.sin(x / 38); e.tira('arena', [P(x, w(x) + v, y(x) + .12) for x in q for v in (-3, 3)], [(x / 14, v) for x in q for v in (0, .4)], (1, .97, .9))
    for x in np.arange(-400, 401, 9.0):
        for v in (-34, -21, 21, 34):
            if abs(x) < 22 or r.rand() < .3: continue
            tx = ('pino', 'palmera', 'naranjo', 'pino')[r.randint(4)]; h = {'pino': 11, 'palmera': 13, 'naranjo': 5}[tx] * r.uniform(.85, 1.1); e.grupo(('tu', int(x) // 80, v > 0), 7); e.cruz(tx, P(x + r.uniform(-3, 3), v + r.uniform(-4, 4), RIO_Y - 1.8), h * (.5 if tx == 'palmera' else .96), h, r.uniform(.9, 1.05), r.uniform(0, 1.5)); n += 1
    e.nodo(10); M = Marco(P(70, 0, 0), t.rumbo(RIO)); [e.caja('oro', M, -4, 4, v - 3, v + 3, RIO_Y - 4, -1, 6, 6) for v in (-36, -18, 0, 18, 36)]; e.caja('oro', M, -4.4, 4.4, -48, 48, -2, 1.6, 8, 4, techo='baldosa'); print('turia: %d arboles' % n)


def parque(e, t, g):
    """entre los edificios de la Ciudad de las Artes: palmeras en hilera, setos y farolas"""
    n = 0; r = np.random.RandomState(3); pas = [(sitio(t, a, 0, 0)[[0, 2]], t.rumbo(a), d) for a, d, w in VISTAS]
    for s in range(250, C0 - 6, 8):
        for sg in (-1, 1):
            d0 = t.ancho(s) + 2.1; k = s // 8 + (sg > 0); q = t.p(s, sg * (d0 + 3.4), -.3)
            if k % 2 == 0 and s + 8 < C0: e.grupo(('pq', s // 48, sg), 5); e.cuadro('adelfas', t.p(s, sg * (d0 + 2.6), -.3), t.p(s + 9, sg * (t.ancho(s + 9) + 4.7), -.3), 1.3, (0, 1.4, 0, 1), (1, 1, .97)); n += 1
            if any(12 < u < d + 10 and abs(l) < 9 + 30 * u / d for u, l, d in ((-(q[0] - o[0]) * np.sin(a) - (q[2] - o[1]) * np.cos(a), (q[0] - o[0]) * np.cos(a) - (q[2] - o[1]) * np.sin(a), d) for o, a, d in pas)): continue
            if k % 2: h = r.uniform(10, 13); e.grupo(('pq', s // 48, sg), 6); e.cruz('palmera', q, h * .5, h, 1, r.uniform(0, 1.5)); n += 1
            elif k % 6 == 0: e.grupo(('pf', s // 64, sg), 5); e.cruz('farola', t.p(s, sg * (d0 + 1), 0), 2.1, 8.4, 1, t.rumbo(s))
            if k % 3 == 0:
                for d in (12, 21): p = g.p(s, t.hueco(s, sg * (d0 + d)), -.3); e.grupo(('pq', s // 48, sg), 5); h = r.uniform(4.6, 5.6); g.libre(p[[0, 2]]) > 9 and e.cruz('naranjo', p, h, h, 1, r.uniform(0, 1.5)); n += 1
    print('parque: %d' % n)


# ---------------------------------------------------------------- todo
def todo(e, t):
    import madrid as md
    g = lv.Costa(t, CERROS, RIO, RIO_Y, 34, 34, 0.0, (C0 - 60, C1 + 40), COSTA); lv.suelo(e, t, YO, g); lv.mar(e, t, g); rm.horizonte(e, g, lambda s: 'telon_valencia'); mu.calles(e, t, YO); lv.paseo(e, t, 5360, 5990, 1); turia(e, t, g); r = np.random.RandomState(16); cara = g.cara; oc = []
    grande(e, .95, palau, cara(470, 205, 0, h=3)); grande(e, 1.1, hemisferic, cara(740, 176, 0, h=2.6)); grande(e, .92, museu, cara(990, 172, 0, h=2.6)); agora(e, cara(1250, 176, 20, h=2)); assut(e, cara(1250, 262, -52, giro=.35, h=2), .95); grande(e, 1.15, oceano, cara(1500, 156, -6, h=2.6))
    for x, d, h, tx in ((-24, 0, 58, 'vbG'), (2, 14, 72, 'vbG'), (27, 4, 48, 'hotC')): lv.torre_(e, Marco(cara(1720, 184 + d, x, h=0).p(0, 0, 0), cara(1720, 184, 0).ang), 22, 17, h, tx)
    for d, l, a in ((128, -13, .4), (134, 18, -.4), (150, 2, .1)): e.nodo(10); mu.barraca(e, cara(260, d, l, giro=a, h=1.2), 2.3)
    grande(e, 1.15, colon, cara(2020, 152, 0, h=2.6)); grande(e, 1.12, norte, cara(2260, 160, 0, h=2.6)); grande(e, 1.15, toros, cara(2500, 172, 0, h=2.6)); grande(e, 1.1, ayuntamiento, cara(2730, 162, 0, h=2.8)); mascleta.en_marco(e, cara(3060, 138, 0, h=3.2), 3.6); grande(e, 1.15, mercado, cara(3290, 160, 0, h=2.8)); grande(e, 1.3, lonja, cara(3520, 152, 4, h=2.8)); grande(e, 1.2, catedral, cara(3760, 164, 10, h=2.8)); grande(e, 1.2, catalina, cara(4010, 150, 0, h=3))
    grande(e, 1.2, puerta, cara(4240, 156, 0, h=2.6), 'quart', 9.5, 32, 10, 16); grande(e, 1.25, puerta, cara(4700, 154, 0, h=2.6), 'serranos', 9.5, 31, 10, 8, np.pi / 8); estadio(e, cara(4930, 200, 0, h=3)); grande(e, 1.2, reloj, cara(5250, 160, 0, h=2.6)); grande(e, 1.0, veles, cara(5480, 158, 0, h=2))
    for x, z in ((-22, -34), (22, -34), (-32, -22), (32, -22)): M = cara(3060, 138, 0, h=.6); e.grupo(('pfa', 0), 10); e.cruz('palmera', np.array(M.p(x, 0, z + 30)), 7, 14, 1, x)
    for s, d, w in VISTAS + [(5480, 158, 60)]: oc.append([sitio(t, s, a, l)[[0, 2]] for a, l in ((-30, -13), (-30, 13), (d - 20, w), (d + 75, w + 6), (d + 75, -w - 6), (d - 20, -w))])
    puestos = mu.ciudad(e, t, g, oc, YO); lv.rascacielos(e, t, g, r, ((5560, 6000, 5, 60, 170),), puestos)
    for s, sg in ((110, 1), (170, -1), (200, 1), (6060, -1), (6120, -1)):
        l = sg * (t.ancho(s) + 18); M = g.marco(s, l, -sg * np.pi / 2 + r.uniform(-.25, .25), 1.2)
        if g.libre(M.o) > 11 and not any(cruzan(rect(M, -11, 15, 0, 10), o) for o in oc): mu.casa_huerta(e, M, r)
    mu.telones(e, t, g, YO, 'manzanas'); parque(e, t, g); lv.flota(e, t, g, ((5300, 6150, 24, 30, 300),), r); lv.playa(e, t, g, ((5420, 6060),), r); lv.orilla(e, t, g, YO, lambda s, sg: 2960 < s < 3240 or 4600 < s or (s // 220) % 3 == 0, 37)
    portico(e, t, 190, 'valA', (0,)); portico(e, t, 1190, 'valA', (1, 2)); portico(e, t, 1960, 'valA', (2,)); portico(e, t, 2430, 'valB', (0, 1)); portico(e, t, 3180, 'valB', (2,)); portico(e, t, 4150, 'valB', (3,)); portico(e, t, 4660, 'valC', (2,)); portico(e, t, 5190, 'valC', (0, 1)); portico(e, t, 6060, 'valC', (3,)); cartel(e, t, 5400, 'valA', 3, sg=-1); return g
