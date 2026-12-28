"""ruta_barcelona.py: BARCELONA DE NOCHE, la ultima etapa de la RUTA ESPANOLA (docs/RUTA_ESPANOLA.md): SEG73.DAT. Todo hecho aqui, sin marcas:
Montjuic, las gruas y el crucero del puerto, Colon, la Boqueria, la catedral, el Palau de la Musica, el puerto olimpico con su pez, la
Barceloneta y el hotel de la vela, la torre de colores de Glories, la Sagrada Familia, el arco de Triunfo, las casas del paseo de Gracia, el
parque Guell, el Tibidabo, la plaza de Cataluna, las Arenas, la torre y el estadio de Montjuic y las torres venecianas. La meta, ante la
fuente magica y el Palacio Nacional, esta en ruta.meta. Trazado: ruta_traza.ba; texturas: ruta_tex_ba.py; piezas de base: madrid.py,
ruta_mancha.py, ruta_murcia.py, ruta_levante.py y ruta_valencia.py."""
import sys
import numpy as np
import ruta_traza as rt, ruta_mancha as rm, ruta_murcia as mu, ruta_levante as lv
from madrid import Marco, cruzan
from madrid_mon import circulo, rect, cupula, bulto, estatua
from ruta_mancha import sitio, cartel, portico
from ruta_murcia import grande

YO = sys.modules[__name__]
MAR, RIO_Y = lv.MAR, -6.0
C0, C1 = rt.BA_CIUDAD; PUENTE = rt.BA_PUENTE; RIO = rt.BA_RIO
COSTA = ((0, 780), (560, 700), (740, 250), (1000, 215), (1250, 270), (1720, 300), (1860, 560), (2140, 560), (2330, 270), (2480, 118), (2920, 118), (3120, 640), (6200, 800))      # el mar, a la derecha, a cuantos m del eje
CERROS = [(690, 330, -30, 58, 190), (4510, 520, -180, 110, 168)]
VISTAS = [(690, 190, 60), (930, 210, 90), (1170, 190, 80), (1400, 170, 40), (1640, 150, 36), (1880, 172, 46), (2110, 158, 40), (2350, 195, 80), (2590, 170, 44), (2810, 190, 60), (3060, 190, 44), (3300, 196, 66), (3550, 150, 40), (3790, 156, 50), (4030, 156, 50), (4270, 160, 56), (4510, 330, 66), (4750, 150, 56), (4990, 160, 42), (5230, 172, 52), (5470, 180, 60), (5720, 178, 80)]
HUERTA = [(0, 440, 0, 'huertoN'), (440, 700, 0, 'cesped'), (700, 1180, -1, 'monteB'), (700, 1180, 1, 'costa'), (1180, 6200, 0, 'cesped')]
CAMPOS = ('cesped', 'huertoN', 'huertoL', 'cesped')
ZONAS = [(C0 + 6, 1560, 'puerto'), (1560, 2290, 'gotic'), (2290, 2440, 'eixample'), (2440, 3080, 'nueva', -1), (3080, 3230, 'nueva'), (3230, 5960, 'eixample')]
EST = {'puerto': ('enC', 'gotA', 'enA', 'enB'), 'gotic': ('gotA', 'enC', 'gotA', 'enB', 'enA'), 'eixample': ('enA', 'enB', 'enC', 'enA', 'vbE', 'enC'), 'nueva': ('vbE', 'vbG', 'vbE')}
PLANTAS = {'puerto': (4, 6), 'gotic': (4, 6), 'eixample': (6, 8), 'nueva': (7, 11)}


def muro(e, tx, M, x0, x1, y0, y1, z, u=1.0, v0=0.0, v1=1.0, c=(1, 1, 1)): e.cuadro(tx, M.p(x0, y0, z), M.p(x1, y0, z), y1 - y0, (0, u, v0, v1), c)
def cuerda(e, P, g, tx, c, eje=(0, 1, 0)):
    """una barra fina a lo largo de P, ancha g segun eje"""
    d = np.array(eje, float) * g / 2; e.tira(tx, [np.array(p) + s * d for p in P for s in (-1, 1)], [(i * .7, k) for i in range(len(P)) for k in (0, .3)], c)


# ---------------------------------------------------------------- el puerto
def gruas(e, g):
    """el puerto: dos gruas, la explanada de contenedores y, atracado detras, el crucero"""
    for d, l, a, k in ((175, 20, .25, 54), (215, 66, .1, 60), (240, -22, .3, 52)): M = g.cara(930, d, l, giro=a); M.y = MAR + 2.4; e.nodo(12); muro(e, 'grua', M, -k / 2, k / 2, 0, k, 0); muro(e, 'grua', M, -k / 2, k / 2, 0, k, 7, c=(.62, .58, .66)); e.caja('hormigon', M, -k * .4, k * .4, -5, 16, -8, 0, 8, 8, techo='hormigon')
    for d, l, n, h in ((150, 48, 5, 3), (160, 0, 4, 2), (196, 44, 5, 2)):
        for i in range(n):
            M = g.cara(930, d, l + i * 9 - n * 4.5, giro=.15); M.y = max(M.y, MAR + 2.4) - .4; e.grupo(('co', d, l), 10); y = 2.7 * (h + (i * 7 + d) % 3); e.caja('contenedores', M, -4, 4, 0, 14, 0, y, 16, 21.6, techo='contenedores')


def montjuic(e, M):
    """el castillo de Montjuic: los baluartes bajos en talud, la plaza de armas y la atalaya, con sus focos"""
    P = [(-62, 4), (-46, -16), (-26, -8), (26, -8), (46, -16), (62, 4), (46, 44), (-46, 44)]; q = lambda k: [M.q(x * k, 14 + (z - 14) * k) for x, z in P]; e.nodo(12); e.prisma('sillarejo', q(1.12), M.y - 26, M.y + 11, 9, 9, pol2=q(1.0)); e.prisma('oro', q(1.03), M.y + 11, M.y + 12.6, 8, 4); e.tapa('monteB', q(1.0), M.y + 12.4, 14)
    e.nodo(12); e.caja('estadi', M, -28, 28, 6, 32, 10, 24, 15, 14, techo='oro'); e.caja('almenas', M, -28.3, 28.3, 5.7, 32.3, 23, 26, 4, 3); e.caja('sillarejo', M, 10, 20, 4, 14, 10, 39, 6, 6, techo='oro'); e.caja('almenas', M, 9.6, 20.4, 3.6, 14.4, 38, 41.4, 4, 3.4); e.caja('oro', M, 13, 17, 7, 11, 39, 46, 4, 4, techo='oro'); muro(e, 'cono', M, 14.8, 15.2, 46, 58, 9)
    for x in (-54, 54): e.nodo(12); e.prisma('oro', circulo(M, x * 1.1, 2, 2.4, 8), M.y + 9, M.y + 15, 4, 4); cupula(e, 'oro', M, x * 1.1, 2, 2.8, 15, 2.6, 8, 2)


def drassanes(e, M):
    """las atarazanas: las naves goticas de piedra, una junto a otra, con sus tejados a dos aguas"""
    for i in range(6):
        x = -45 + i * 18; h = 13 if i % 2 else 15; e.nodo(12); e.caja('oro', M, x - 9, x + 9, 0, 60, -4, h, 8, 8); e.tira('oro', [M.p(x - 9, h, 0), M.p(x, h + 7, 0), M.p(x + 9, h, 0)], [(0, 0), (1.1, 1), (2.2, 0)], (1, .98, .95)); [e.tira('teja', [M.p(x + sg * 9.6, h - .4, z) if k == 0 else M.p(x, h + 7.4, z) for z in (-.8, 60) for k in (0, 1)], [(0, 0), (0, 2), (12, 0), (12, 2)], c) for sg, c in ((-1, (1, .98, .95)), (1, (.8, .78, .78)))]
        A = np.linspace(0, np.pi, 9); e.tira('sagN', [M.p(x + 5.4 * np.cos(a), y, -.25) for a in A for y in (.2, 6 + 5.4 * np.sin(a))], [(.5 + np.cos(a) * .5, y) for a in A for y in (0, 1)], (1.1, 1, .9)); e.prisma('oro', rect(M, x - 9.8, x - 8.2, -1.4, .4), M.y - 4, M.y + h + 2, 3, 6)


def crucero(e, g, s, d, l, giro, k=150):
    M = g.cara(s, d, l, giro=giro); M.y = MAR - 1.0; e.nodo(12); muro(e, 'crucero', M, -k / 2, k / 2, 0, k / 4, 0); e.nodo(12); muro(e, 'crucero', M, -k / 2, k / 2, 0, k / 4, 9, c=(.6, .6, .7))


def colon(e, M):
    """la columna de Colon: las gradas, el pedestal ochavado con sus alas, el fuste, el capitel con la corona y la estatua"""
    e.nodo(12)
    for i, (r, h) in enumerate(((13, .9), (11.6, 1.8), (10.2, 2.7))): c = circulo(M, 0, 0, r, 12); e.prisma('oro', c, M.y - 3 if i == 0 else M.y + h - .9, M.y + h, 6, 6); e.tapa('oro', c, M.y + h)
    e.nodo(12); e.prisma('mnac', circulo(M, 0, 0, 6.4, 8, np.pi / 8), M.y + 2.7, M.y + 15, 5, 12.3); e.prisma('cornisa', circulo(M, 0, 0, 7, 8, np.pi / 8), M.y + 15, M.y + 16.6, 6, 1.6); e.tapa('oro', circulo(M, 0, 0, 7, 8, np.pi / 8), M.y + 16.6)
    for a in np.arange(4) * np.pi / 2: N = Marco(M.p(0, 0, 0), M.ang + a); e.caja('oro', N, -1.5, 1.5, -10, -6, 2.7, 9, 4, 4, techo='oro'); estatua(e, N, 0, -8, 9, 5.4, 'bronceB', 1.3)
    e.nodo(12); f = lambda r: circulo(M, 0, 0, r, 10); e.prisma('bronceB', f(3.4), M.y + 16.6, M.y + 20, 4, 4, pol2=f(2.4)); e.prisma('bronceB', f(2.3), M.y + 20, M.y + 52, 4, 8, pol2=f(1.9), tono=1.1); e.prisma('oro', f(1.9), M.y + 52, M.y + 56, 4, 4, pol2=f(3.7)); e.tapa('oro', f(3.7), M.y + 56)
    e.nodo(12); e.prisma('oro', f(2.3), M.y + 56, M.y + 59, 4, 4, pol2=f(2.7)); cupula(e, 'bronceB', M, 0, 0, 2.7, 59, 2.6, 10, 3); muro(e, 'colom', M, -4.4, 4.4, 61, 76, 0); muro(e, 'colom', M, -4.4, 4.4, 61, 76, .7, c=(.7, .7, .74))


def sebastia(e, M):
    """la torre de San Sebastian, con el cable del transbordador y una cabina"""
    e.nodo(12); f = lambda y: 9.5 - 5.6 * y / 70
    for y0, y1 in ((0, 14), (14, 28), (28, 42), (42, 56), (56, 70)): e.prisma('celosia', rect(M, -f(y0), f(y0), -f(y0), f(y0)), M.y + y0, M.y + y1, 40, 14, pol2=rect(M, -f(y1), f(y1), -f(y1), f(y1)))
    e.nodo(12); e.prisma('blanco', circulo(M, 0, 0, 7, 8), M.y + 70, M.y + 71.4, 4, 4); e.prisma('vela', circulo(M, 0, 0, 6.4, 8), M.y + 71.4, M.y + 76, 8, 8); e.prisma('blanco', circulo(M, 0, 0, 7.6, 8), M.y + 76, M.y + 77.4, 4, 4, pol2=circulo(M, 0, 0, 3, 8)); muro(e, 'cono', M, -.2, .2, 77, 92, 0, c=(.9, .5, .45))
    e.nodo(12); L = 230; C = lambda x: 73 - 34 * x / L - 22 * np.sin(np.pi * x / L) * .55; [cuerda(e, [M.p(x, C(x), z) for x in np.linspace(4, L, 9)], .35, 'blanco', (.55, .55, .62)) for z in (-1.4, 1.4)]
    x = 58; e.caja('cosoV', M, x - 4, x + 4, -2, 2, C(x) - 6.4, C(x) - 1.6, 8, 8, techo='blanco', tono=1.1); muro(e, 'cono', M, x - .2, x + .2, C(x) - 1.6, C(x) + .3, 0)


def olimpic(e, g, M):
    """el puerto olimpico: las dos torres gemelas y el pez dorado"""
    A, B = Marco(M.p(-30, 0, 22), M.ang + .25), Marco(M.p(16, 0, 36), M.ang + .1); lv.torre_(e, B, 24, 24, 84, 'hotA'); lv.torre_(e, A, 21, 21, 81, 'hotA', False); e.nodo(12); e.caja('celosia', A, -13, 13, -13, 13, 0, 86, 13, 12.3)
    N = Marco(M.p(42, 0, -26), M.ang - .12); e.nodo(12); muro(e, 'peix', N, -34, 34, 7, 41, -3); muro(e, 'peix', N, -34, 34, 7, 41, 3, c=(.72, .66, .66)); [e.caja('blanco', N, x - .8, x + .8, -.8, .8, -5, 16, 4, 4, tono=.7) for x in (-20, -6, 8, 20)]; e.caja('blanco', N, -30, 26, -9, 9, -5, 3.4, 12, 8, techo='blanco', tono=.8)


def hotel_vela(e, M):
    """el hotel de la vela, sobre su muelle"""
    N = 11; H = 104.0; Y = np.linspace(0, H, N); x1 = lambda y: 26 * np.sqrt(max(0, 1 - (y / 112) ** 2.1)) + 2; x0 = lambda y: -23 + 5 * (y / H) ** 2; zf = lambda y: 9 - 4 * (y / H) ** 2; e.nodo(12); e.caja('hormigon', M, -52, 56, -24, 30, -9, 1.6, 12, 8, techo='explanada'); e.caja('vela', M, -44, 44, -14, 20, 1.6, 9, 14, 14, techo='blanco')
    for i in range(N - 1): a, b = Y[i], Y[i + 1]; (e.nodo(12) if i % 4 == 0 else 0); e.prisma('vela', rect(M, x0(a), x1(a), -zf(a), zf(a)), M.y + a, M.y + b, 20, 20.8, v0=i * .5, pol2=rect(M, x0(b), x1(b), -zf(b), zf(b)), tono=1.1)
    e.nodo(12); e.tapa('blanco', rect(M, x0(H), x1(H), -zf(H), zf(H)), M.y + H); cuerda(e, [M.p(x1(y) + .3, y, -zf(y) - .2) for y in Y], 1.6, 'blanco', (1, 1, 1), M.p(1, 0, 0) - M.p(0, 0, 0)); cuerda(e, [M.p(x0(y) - .2, y, -zf(y) - .2) for y in Y], 1.6, 'blanco', (1, 1, 1), M.p(1, 0, 0) - M.p(0, 0, 0))


# ---------------------------------------------------------------- la ciudad vieja
def boqueria(e, M):
    """el mercado, al fondo de la Rambla: la portada de hierro y las naves"""
    e.nodo(12); muro(e, 'boqueria', M, -17, 17, 0, 34, 0); muro(e, 'boqueria', M, -17, 17, 0, 34, 1, c=(.6, .6, .66)); A = np.linspace(0, np.pi, 9); P = [M.p(16 * np.cos(a), 15 + 15 * np.sin(a) * .8, z) for a in A for z in (1.2, 34)]; e.tira('teja', P, [(i // 2, i % 2 * 5) for i in range(len(P))], (.62, .56, .6))
    for sg in (-1, 1): e.nodo(11); e.caja('tiendas', M, sg * 31 - 14, sg * 31 + 14, 1, 24, 0, 6, 14, 6); e.caja('gotA', M, sg * 31 - 14, sg * 31 + 14, 1, 24, 6, 24, 11, 7.2); e.caja('cornisa', M, sg * 31 - 14.4, sg * 31 + 14.4, .5, 24.4, 24, 25.6, 6, 1.6, techo='cal')


def catedral(e, M):
    """la catedral: la portada con sus dos agujas, el cimborrio calado y las torres de atras"""
    ag = lambda x, z, y, r, h, n=8: (e.prisma('cimbB', circulo(M, x, z, r, n), M.y + y, M.y + y + h, 2 * r * np.sin(np.pi / n), h, pol2=circulo(M, x, z, .25, n)), muro(e, 'cimbB', M, x - r * .9, x + r * .9, y, y + h * 1.04, z))
    e.nodo(12); muro(e, 'catB', M, -21, 21, -1, 41, 0); e.caja('oro', M, -21, 21, .2, 10, -4, 36, 8, 8, techo='oro'); e.caja('oro', M, -30, 30, 8, 78, -4, 20, 8, 8, techo='teja'); e.caja('sagN', M, -15, 15, 8, 74, 18, 32, 16, 14, techo='teja')
    e.nodo(12)
    for x in (-19.5, 19.5): e.prisma('oro', circulo(M, x, 3, 3.6, 8), M.y - 3, M.y + 44, 6, 6); ag(x, 3, 44, 3.6, 17)
    for x in (-10.4, 10.4): ag(x, 1, 36, 1.7, 13, 6)
    e.nodo(12); e.prisma('catB', circulo(M, 0, 10, 8, 8, np.pi / 8), M.y + 34, M.y + 50, 6.2, 16, v0=0); e.tapa('oro', circulo(M, 0, 10, 8, 8, np.pi / 8), M.y + 50); ag(0, 10, 50, 7, 31); [ag(8 * np.cos(a), 10 + 8 * np.sin(a), 48, 1.2, 9, 4) for a in np.arange(4) * np.pi / 2 + np.pi / 4]; e.cuadro('cono', M.p(-.2, 80, 10), M.p(.2, 80, 10), 6, (0, 1, 0, 1), (.9, .8, .6))
    for x in (-20, 20): e.nodo(12); c = circulo(M, x, 52, 5.4, 8, np.pi / 8); e.prisma('oro', c, M.y + 16, M.y + 44, 6, 6); e.prisma('catB', c, M.y + 44, M.y + 58, 6, 28); e.tapa('oro', c, M.y + 58); e.prisma('almenas', circulo(M, x, 52, 5.7, 8, np.pi / 8), M.y + 57, M.y + 60, 4, 3)


def musica(e, M):
    """el Palau de la Musica: la esquina redonda, las columnas de mosaico y la cupula de colores"""
    e.nodo(12); e.caja('musica', M, -24, 24, 0, 34, -2, 32, 24, 34); e.caja('cornisa', M, -24.6, 24.6, -.6, 34.6, 32, 34, 6, 2, techo='teja'); e.nodo(12); c = circulo(M, -24, 1, 8, 14); e.prisma('musica', c, M.y - 2, M.y + 34, 7, 36); e.prisma('trozos', circulo(M, -24, 1, 8.6, 14), M.y + 34, M.y + 36, 5, 5); cupula(e, 'trozos', M, -24, 1, 8, 36, 10, 14, 5, 5); e.prisma('oro', circulo(M, -24, 1, 1, 6), M.y + 45, M.y + 50, 3, 5, pol2=circulo(M, -24, 1, .1, 6))
    e.nodo(12); e.caja('sagN', M, -12, 24, 6, 30, 34, 42, 12, 8, techo='teja'); A = np.linspace(0, np.pi, 9); [e.tira('trozos', [M.p(x + q * np.cos(a), 34 + q * np.sin(a) * 1.1, -.7) for a in A for q in (0, 7)], [(q * np.cos(a) / 5, q * np.sin(a) / 5) for a in A for q in (0, 7)], (1, 1, 1)) for x in (-6, 9)]


# ---------------------------------------------------------------- Glories, la Sagrada Familia y el arco
def glories(e, M):
    """la torre redonda de Glories, encendida de abajo arriba"""
    H = 118.0; P = [(17, 0), (17.6, 24), (17.6, 48), (16.8, 66), (14.6, 84), (11.2, 98), (7, 108), (2.6, 115), (.3, 118)]; e.nodo(12); c = circulo(M, 0, 0, 30, 14); e.prisma('explanada', c, M.y - 6, M.y + .6, 8, 6); e.tapa('explanada', c, M.y + .6)
    for i, ((r0, y0), (r1, y1)) in enumerate(zip(P[:-1], P[1:])): (e.nodo(12) if i % 4 == 0 else 0); e.prisma('glories', circulo(M, 0, 0, r0, 16), M.y + y0, M.y + y1, 40, H, v0=y0 / H, pol2=circulo(M, 0, 0, r1, 16), tono=1.18)


def campana(e, M, x, z, r, y0, y1, n=8, pin=True, m=4):
    """un campanario de perfil parabolico, con su remate"""
    f = lambda u: r * np.sqrt(max(.02, 1 - u ** 1.9)); U = np.linspace(0, .93, m + 1); H = y1 - y0
    for a, b in zip(U[:-1], U[1:]): e.prisma('sagT', circulo(M, x, z, f(a), n, np.pi / n), M.y + y0 + a * H, M.y + y0 + b * H, r * .8 * 2, 22, v0=a * H / 22, pol2=circulo(M, x, z, f(b), n, np.pi / n))
    if pin: h = r * 3.4; e.prisma('trozos', circulo(M, x, z, f(.93), 6), M.y + y0 + .93 * H, M.y + y1 + h * .2, 3, 3, pol2=circulo(M, x, z, r * .12, 6)); e.cruz('pinaculo', M.p(x, y1 - h * .1, z), h * .5, h, 1, -M.ang)


def sagrada(e, M):
    """la Sagrada Familia, acabada: la fachada con sus cuatro campanarios, las naves, los de atras, los evangelistas y la torre de la cruz"""
    e.nodo(12); muro(e, 'sagF', M, -25, 25, 0, 48, -2.4); e.caja('sagN', M, -25, 25, -2.2, 14, -4, 34, 25, 38); e.tira('sagN', [M.p(-25, 0, -2.4), M.p(-25, 34, -2.4), M.p(-25, 0, 0), M.p(-25, 34, 0)], [(0, 0), (0, 1), (1, 0), (1, 1)], (.8, .8, .8)); e.caja('oro', M, -44, 44, -8, 84, -5, .6, 10, 8, techo='explanada')
    for x, h in ((-19, 92), (-6.6, 102), (6.6, 102), (19, 92)): e.nodo(12); campana(e, M, x, 3, 6.0, 26, h)
    e.nodo(12); e.caja('sagN', M, -34, 34, 14, 66, 0, 30, 17, 30, techo='teja'); e.caja('sagN', M, -17, 17, 10, 80, 30, 50, 17, 20, techo='teja')
    for x in np.linspace(-30, 30, 6): e.prisma('sagT', circulo(M, x, 13, 1.6, 6), M.y + 30, M.y + 41, 3, 22, pol2=circulo(M, x, 13, .2, 6)); e.cruz('pinaculo', M.p(x, 40, 13), 2.4, 4.8, 1, -M.ang)
    for x, z, h in ((-15, 28, 124), (15, 28, 124), (-15, 54, 124), (15, 54, 124)): e.nodo(12); campana(e, M, x, z, 6.4, 40, h)
    e.nodo(12); campana(e, M, 0, 41, 9.6, 44, 150, 10, False, 5); y = 144; e.prisma('trozos', circulo(M, 0, 41, 2.9, 8), M.y + y - 1, M.y + y + 6, 4, 4, pol2=circulo(M, 0, 41, 1.4, 8)); e.caja('blanco', M, -1.5, 1.5, 39.5, 42.5, y + 5, y + 23, 4, 4, techo='blanco', tono=1.2); e.caja('blanco', M, -6, 6, 39.6, 42.4, y + 13, y + 16, 4, 4, techo='blanco', tono=1.2); e.cruz('halo', M.p(0, y + 2, 39), 34, 30, 1, -M.ang, uno=True)
    e.nodo(12); campana(e, M, 0, 74, 8, 40, 128, 8, False); e.cruz('pinaculo', M.p(0, 122, 74), 9, 18, 1, -M.ang)
    for x in (-19, -6.6, 6.6, 19): e.nodo(12); campana(e, M, x, 84, 5.6, 20, 94, 6)


def triomf(e, M, an=34.0, h=34.0):
    """el arco de Triunfo, de ladrillo"""
    e.nodo(12); a = an / 2; v = an * .18; z = 4.2
    for q, c in ((-z, (1, 1, 1)), (z, (.7, .66, .68))): e.cuadro('triomf', M.p(-a, 0, q), M.p(a, 0, q), h, (0, 1, 0, 1), c)
    for x in (-a, a): e.tira('ladrillo', [M.p(x, y, q) for y in (0, h) for q in (-z, z)], [(0, 0), (1.4, 0), (0, 5), (1.4, 5)], (.84, .8, .8))
    A = np.linspace(0, np.pi, 9); y0 = h * (1 - 74 / 128); q = [(v, 0)] + [(v * np.cos(x), y0 + v * np.sin(x)) for x in A] + [(-v, 0)]; e.tira('ladrillo', [M.p(x, y, w) for x, y in q for w in (-z, z)], [(i * .8, k) for i in range(len(q)) for k in (0, 1.4)], (.66, .58, .58)); e.caja('cornisa', M, -a - .7, a + .7, -z - .7, z + .7, h, h + 1.8, 6, 1.8, techo='oro')
    for x in (-a + 1.6, -a + 8.4, a - 8.4, a - 1.6): e.prisma('ladrillo', circulo(M, x, -z + 1.6, 1.5, 6), M.y + h + 1.8, M.y + h + 4.6, 4, 4); e.prisma('oro', circulo(M, x, -z + 1.6, 1.7, 6), M.y + h + 4.6, M.y + h + 6.6, 4, 2, pol2=circulo(M, x, -z + 1.6, .8, 6))
    e.caja('oro', M, -a - 1, a + 1, -z - 1, z + 1, -6, .3, 6, 6, techo='oro')


# ---------------------------------------------------------------- el paseo de Gracia
def batllo(e, M):
    """la manzana de la casa de los huesos: su tejado de dragon con la torre de la cruz, la vecina del pinon escalonado y otra modernista"""
    e.nodo(12); muro(e, 'batllo', M, -14, 14, 0, 34, -.4); e.caja('oro', M, -14, 14, 0, 24, -3, 34, 8, 8); A = np.linspace(-1, 1, 11); Y = lambda u: 34 + 9.5 * np.sqrt(max(0, 1 - ((u - .15) / 1.18) ** 2)) * (1 + .10 * np.sin(u * 6)); X = lambda u: 14.4 * u
    e.tira('lomo', [M.p(X(u), y, -.6) for u in A for y in (33.4, Y(u))], [(u * 1.2, v) for u in A for v in (0, 1)], (1, 1, 1)); e.tira('lomo', [M.p(X(u), Y(u) if z < 12 else 34, z) for u in A for z in (-.6, 18)], [(u * 1.2, v) for u in A for v in (0, 2)], (.8, .8, .86)); e.nodo(12); [e.prisma('trozos', circulo(M, X(u), -.6, .9, 6), M.y + Y(u) - .8, M.y + Y(u) + .8, 2, 2) for u in A[1:-1]]
    e.prisma('trozos', circulo(M, -8.6, 1, 2.6, 8), M.y + 32, M.y + 44, 4, 4, pol2=circulo(M, -8.6, 1, 2.1, 8)); cupula(e, 'blanco', M, -8.6, 1, 2.8, 44, 4, 8, 3); e.caja('blanco', M, -9, -8.2, .6, 1.4, 47, 53, 4, 4); e.caja('blanco', M, -10.6, -6.6, .6, 1.4, 49, 50.4, 4, 4)
    e.nodo(12); muro(e, 'amatller', M, -40, -14.6, 0, 29, 0); e.caja('oro', M, -40, -14.6, .2, 24, -3, 29, 8, 8, techo='teja'); muro(e, 'escalones', M, -40, -14.6, 29, 42, -.1); e.nodo(12); muro(e, 'enC', M, 14.6, 40, 5, 34, 0, 2, 0, 4); e.caja('tiendas', M, 14.6, 40, -.1, 24, 0, 5, 13, 5); e.caja('enC', M, 14.6, 40, .1, 24, 5, 34, 13, 7.2); e.caja('cornisa', M, 14.2, 40.4, -.8, 24.4, 34, 36, 6, 2, techo='cal'); e.prisma('trozos', circulo(M, 34, 5, 4.6, 8), M.y + 36, M.y + 42, 5, 5); cupula(e, 'lomo', M, 34, 5, 5, 42, 7, 10, 4)


def pedrera(e, M):
    """la cantera: la fachada que ondula por los tres lados, el desvan y las chimeneas de guerrero"""
    n = 22; U = np.linspace(-1, 1, n); f = lambda y: [M.q(32 * u, -1 + 2.4 * np.sin(u * 9.5 + .4) + 15 * abs(u) ** 5) for u in U] + [M.q(33, 34), M.q(-33, 34)]; c = f(0)
    e.nodo(12); D = np.r_[0, np.cumsum([np.hypot(*(b - a)) for a, b in zip(c[:-1], c[1:])])]; L = [np.array([.5 + .5 * np.clip(-(b - a) @ M.ez / (np.hypot(*(b - a)) + 1e-9) * .6 + .55, 0, 1)] * 3) * [1, .98, .95] for a, b in zip(c[:n - 1], c[1:n])]; L = [L[0], *L]
    for k in (0, 1): e.tira('pedrera', [(c[i][0], M.y + 34 * h, c[i][1]) for i in range(k * 11, min(n, k * 11 + 12)) for h in (0, 1)], [(D[i] / 34, h) for i in range(k * 11, min(n, k * 11 + 12)) for h in (0, 1)], [L[i] for i in range(k * 11, min(n, k * 11 + 12)) for _ in (0, 1)])
    e.nodo(12); [e.tira('pedrera', [(c[i % (n + 2)][0], M.y + 34 * h, c[i % (n + 2)][1]) for i in (a, a + 1) for h in (0, 1)], [(q, h) for q in (0, 1) for h in (0, 1)], (.66, .64, .66)) for a in (n - 1, n, n + 1)]; T = lambda k, y, w: [M.q(32 * u * k, 4 + 1.6 * np.sin(u * 9.5 + .4) + 12 * abs(u) ** 5 + w) for u in U] + [M.q(30 * k, 31), M.q(-30 * k, 31)]
    e.nodo(12); e.prisma('blanco', T(.97, 0, 0), M.y + 33.8, M.y + 39, 8, 8, pol2=T(.93, 0, 1.4), tono=.92); [e.tapa('oro', [q[i] for i in (0, 4, 8, 13, 17, 21, 22, 23)], M.y + y, 8, .8) for q, y in ((c, 34), (T(.93, 0, 1.4), 39))]; e.nodo(12)
    for x, z, k in ((-22, 9, 1.0), (-15, 14, .8), (-5, 8, 1.2), (3, 15, .85), (11, 8, 1.0), (20, 12, 1.2)): c1 = lambda r, a: circulo(M, x, z, r * k, 6, a); e.prisma('blanco', c1(2.4, 0), M.y + 38, M.y + 38 + 5.4 * k, 4, 4, pol2=c1(1.5, .7)); e.prisma('blanco', c1(1.5, .7), M.y + 38 + 5.4 * k, M.y + 38 + 7 * k, 4, 4, pol2=c1(2.1, 1.0)); e.prisma('blanco', c1(2.1, 1.0), M.y + 38 + 7 * k, M.y + 38 + 10.4 * k, 4, 4, pol2=c1(.3, 1.4), tono=1.1)


def punxes(e, M):
    """la casa de las puntas: seis torres con capirote y los pinones entre ellas"""
    e.nodo(12); e.caja('punxes', M, -28, 28, 0, 30, -2, 29, 22, 29); e.caja('cornisa', M, -28.5, 28.5, -.5, 30.5, 29, 30.6, 6, 1.6); e.prisma('teja', rect(M, -28.5, 28.5, -.5, 30.5), M.y + 30.6, M.y + 40, 5, 4, pol2=rect(M, -18, 18, 13, 17), tono=.8)
    for x, z, r, h, p in ((-28, 1, 5, 33, 17), (28, 1, 5, 33, 17), (0, -1, 5.6, 38, 22), (-28, 29, 4.6, 32, 15), (28, 29, 4.6, 32, 15)): e.nodo(12); e.prisma('punxes', circulo(M, x, z, r, 10), M.y - 2, M.y + h, r * 2.6, 29); e.prisma('cornisa', circulo(M, x, z, r + .5, 10), M.y + h, M.y + h + 1.4, 5, 1.4); e.prisma('lomo', circulo(M, x, z, r + .7, 10), M.y + h + 1.4, M.y + h + p, 5, 5, pol2=circulo(M, x, z, .15, 10)); e.cuadro('cono', M.p(x - .15, h + p - .3, z), M.p(x + .15, h + p - .3, z), 4, (0, 1, 0, 1), (.9, .8, .6))
    e.nodo(12); [e.tira('punxes', [M.p(x - 8, 29, -.7), M.p(x, 41, -.7), M.p(x + 8, 29, -.7)], [(0, 0), (.36, .5), (.72, 0)], (1, 1, 1)) for x in (-14, 14)]


# ---------------------------------------------------------------- el parque, el monte y la plaza
def guell(e, M):
    """el parque: los dos pabellones con tejado de mosaico, la torre de la cruz, la escalinata del dragon y la sala de columnas con su banco"""
    def seta(x, z, a, b, h, k):                                 # un pabellon: muro pardo, alero de almenas y tejado abombado
        P = lambda q, w=0: [M.q(x + a * q * np.cos(t) * (1 + .10 * np.sin(3 * t + k)), z + b * q * np.sin(t)) for t in np.arange(14) * np.pi / 7]; e.nodo(12); e.prisma('gres', P(1), M.y - 4, M.y + h, 9, h + 4); y = h
        for q0, q1, dy in ((1.16, 1.02, 2.2), (1.02, .74, 3.0), (.74, .40, 2.2), (.40, .12, 2.4)): e.prisma('trozos', P(q0), M.y + y, M.y + y + dy, 6, 6, pol2=P(q1)); y += dy
        e.prisma('trozos', circulo(M, x, z, 1.8, 8), M.y + y - .4, M.y + y + 2.6, 4, 4, pol2=circulo(M, x, z, 1.2, 8)); cupula(e, 'batllo' if k > 1 else 'blanco', M, x, z, 2.6, y + 2.4, 2.8, 10, 3); return y
    seta(-25, -4, 11, 8, 11, 0); seta(25, -4, 12, 8.6, 12, 2); e.nodo(12); f = lambda r: circulo(M, 34, 4, r, 8); e.prisma('trozos', f(3), M.y + 8, M.y + 40, 5, 5, pol2=f(1.7)); e.prisma('blanco', f(2.4), M.y + 40, M.y + 42.4, 4, 4, pol2=f(.5)); e.caja('blanco', M, 33.6, 34.4, 3.6, 4.4, 42, 49, 4, 4); e.caja('blanco', M, 31.8, 36.2, 3.6, 4.4, 44.6, 46, 4, 4)
    e.nodo(12)
    for i in range(6): e.caja('oro', M, -11, 11, 2 + i * 3.2, 5.6 + i * 3.2, -4, 1 + i * 1.25, 8, 8, techo='explanada')
    for sg in (-1, 1): e.caja('trozos', M, sg * 12 - 1.2, sg * 12 + 1.2, 0, 22, -4, 9.4, 6, 6, techo='trozos')
    e.nodo(12); N = Marco(M.p(0, 0, 4), M.ang); e.caja('gres', N, -3.4, 3.4, -.4, 5, 0, 3.4, 8, 8, techo='trozos'); muro(e, 'dragonG', N, -8, 8, 2.8, 10.8, -1.0)
    e.nodo(12); [e.prisma('blanco', circulo(M, x, z, 1.25, 8), M.y + 7, M.y + 18, 4, 11, tono=1.0 - .012 * (z - 24)) for z in (25, 33) for x in np.linspace(-26, 26, 8)]; e.caja('oro', M, -29, 29, 23, 60, 18, 20.6, 8, 4, techo='explanada'); X = np.linspace(-29, 29, 25); e.tira('trozos', [M.p(x, y, 23.6 + 1.3 * np.sin(x * .62)) for x in X for y in (20.4, 23)], [(x / 5, y) for x in X for y in (0, .6)], (1, 1, 1)); e.caja('gres', M, -44, 44, 40, 64, -5, 18, 9, 9); e.caja('gres', M, -60, -29, 24, 62, -5, 14, 9, 9, techo='monteB'); e.caja('gres', M, 29, 60, 24, 62, -5, 14, 9, 9, techo='monteB')
    for x in (-50, -42, -34, 34, 42, 50): e.nodo(11); e.cruz('pino', M.p(x, 13.6, 36 + abs(x) % 9), 12, 12, .9, x)


def tibidabo(e, g):
    """la cumbre: el templo con su figura, la noria encendida y, en la loma de al lado, la torre de comunicaciones"""
    M = g.cara(4510, 520, -178, h=-1); M.y += 3; e.nodo(12); e.caja('sagN', M, -21, 21, 0, 40, -30, 12, 14, 14, techo='explanada'); e.caja('estadi', M, -15, 15, 4, 36, 12, 32, 15, 20, techo='oro'); e.caja('estadi', M, -8, 8, 10, 28, 32, 46, 16, 18, techo='oro'); [e.prisma('catB', circulo(M, x, z, 2.6, 6), M.y + y, M.y + y + 12, 3, 12) or e.prisma('oro', circulo(M, x, z, 2.8, 6), M.y + y + 12, M.y + y + 20, 3, 6, pol2=circulo(M, x, z, .2, 6)) for x, z, y in ((-14, 5, 32), (14, 5, 32), (-14, 34, 32), (14, 34, 32))]
    e.nodo(12); e.prisma('estadi', circulo(M, 0, 19, 5, 8), M.y + 46, M.y + 57, 8, 11); estatua(e, M, 0, 19, 57, 13, 'bronceB', 1.5); muro(e, 'bronceB', M, -5, 5, 66.6, 68.6, 19); e.cruz('halo', M.p(0, 10, -2), 90, 74, 1, -M.ang, uno=True)
    e.nodo(12); muro(e, 'noria', M, 28, 70, 0, 42, 6); muro(e, 'noria', M, 28, 70, 0, 42, 8, c=(.7, .7, .7)); e.caja('blanco', M, 47.4, 50.6, 4, 10, -22, 21, 5, 5, tono=.7); [e.caja('tiendas', M, x, x + 16, 0, 12, -18, 4, 16, 6, techo='teja') for x in (24, 60, -44)]
    N = g.cara(4510, 560, -262, h=0); f = lambda r: circulo(N, 0, 0, r, 8); N.y = M.y - 34; e.nodo(12); e.prisma('blanco', f(2.6), N.y - 30, N.y + 88, 6, 8, pol2=f(1.8)); e.prisma('vela', f(5), N.y + 58, N.y + 76, 8, 16, pol2=f(10)); e.prisma('blanco', f(10), N.y + 76, N.y + 80, 8, 4, pol2=f(9)); e.tapa('blanco', f(9), N.y + 80); e.prisma('cosoV', f(1.6), N.y + 88, N.y + 132, 40, 40, pol2=f(.4)); [e.cruz('halo', N.p(0, y - 6, 0), 12, 12, 1, 0, uno=True) for y in (131, 108, 80)]; [cuerda(e, [N.p(0, 74, 0), N.p(70 * np.cos(a), -34, 70 * np.sin(a))], .8, 'blanco', (.5, .5, .56), N.p(1, 0, 0) - N.p(0, 0, 0)) for a in (.5, 2.6, 4.7)]


def pinar(e, g):
    """los pinos de la ladera del Tibidabo que se ve desde la carretera"""
    r = np.random.RandomState(21); n = 0
    for i in range(260):
        p = sitio(g.t, 4510, r.uniform(250, 470), r.uniform(-300, 60)); p[1] = g.y(p[[0, 2]]) - .6
        if g.libre(p[[0, 2]]) < 60 or p[1] < g.t.p(4510)[1] + 9: continue
        e.grupo(('ptb', int(p[0]) // 90, int(p[2]) // 90), 12); h = r.uniform(12, 18); e.cruz('pino', p, h * .95, h, r.uniform(.8, 1), r.uniform(0, 3)); n += 1
        if n >= 110: break


def fuente(e, M, r, h, c, n=8):
    """un estanque con sus chorros, encendidos de color c"""
    e.prisma('oro', circulo(M, 0, 0, r, 16), M.y - 3, M.y + 1.1, 5, 3); e.tapa('marL', circulo(M, 0, 0, r - .5, 16), M.y + .9, 9, 1.3)
    for i, a in enumerate(np.arange(n) * 2 * np.pi / n): k = h * (.62 + .2 * (i % 2)); chorro(e, M.p(r * .68 * np.cos(a), .9, r * .68 * np.sin(a)), k * .34, k, c[i % len(c)], a)
    chorro(e, M.p(0, .9, 0), h * .5, h * 1.5, c[0], .4)


def chorro(e, p, an, h, c, ang=0.0):
    for q in (0, np.pi / 2): d = np.array([np.cos(ang + q), 0, np.sin(ang + q)]) * an / 2; e.cuadro('agua_luz', p - d, p + d, h, (0, 1, 0, 1), c)


AZUL, ROSA, ORO_, VERDE = (.45, .68, 1), (1, .42, .72), (1, .82, .42), (.45, 1, .72)
def cataluna(e, M):
    """la plaza: las dos fuentes de luz, la rosa del suelo, las estatuas y el gran edificio del reloj"""
    e.nodo(12); c = circulo(M, 0, 8, 38, 18); e.prisma('explanada', c, M.y - 6, M.y + .5, 8, 6); e.tapa('explanada', c, M.y + .5, 8); s = circulo(M, 0, 8, 15, 8); [e.tapa('trozos', [M.q(0, 8), s[i], s[i + 1]], M.y + .56, 9) for i in range(0, 8, 2) if i + 1 < 8]
    for x, k in ((-21, (AZUL, VERDE)), (21, (ROSA, ORO_))): e.nodo(12); fuente(e, Marco(M.p(x, .5, 0), M.ang), 10, 12, k)
    for x in (-36, -8, 8, 36): e.nodo(11); e.caja('oro', M, x - 1.6, x + 1.6, 20, 23.2, .5, 5, 4, 4, techo='oro'); estatua(e, M, x, 21.6, 5, 7, 'bronceB', 1.4)
    e.nodo(12); e.caja('tiendas', M, -44, 44, 44, 74, -2, 7, 15, 9); e.caja('estadi', M, -44, 44, 44, 74, 7, 40, 22, 33); e.caja('cornisa', M, -44.6, 44.6, 43.4, 74.6, 40, 42, 6, 2, techo='oro'); e.nodo(12); e.caja('mnac', M, -9, 9, 42, 58, 7, 58, 18, 36); e.caja('cornisa', M, -9.7, 9.7, 41.3, 58.7, 58, 60, 6, 2, techo='oro'); e.prisma('mnac', circulo(M, 0, 50, 6, 8), M.y + 60, M.y + 69, 5, 9); cupula(e, 'cupula', M, 0, 50, 6.6, 69, 7, 10, 4)


def arenas(e, M, r=34.0):
    """la plaza de toros vieja: los arcos moriscos de ladrillo, el portal y la cupula nueva encima"""
    n = 24; a = circulo(M, 0, 0, r, n); e.nodo(12); e.prisma('oro', a, M.y - 6, M.y + .4, 8, 6); e.prisma('cosoV', a, M.y + .4, M.y + 27, 2 * np.pi * r / 6, 26.6); e.prisma('blanco', circulo(M, 0, 0, r + .8, n), M.y + 27, M.y + 29, 6, 4); e.nodo(12); e.tapa('explanada', circulo(M, 0, 0, r + .8, n), M.y + 29); e.prisma('vela', circulo(M, 0, 0, r * .74, 16), M.y + 29, M.y + 34, 8, 8); cupula(e, 'blanco', M, 0, 0, r * .78, 34, 10, 16, 3)
    e.nodo(12); N = Marco(M.p(0, 0, -r - 2), M.ang); e.caja('ladrillo', N, -12, 12, 0, 6, -5, 33, 8, 8, techo='oro'); muro(e, 'triomf', N, -12, 12, 0, 33, -.3); e.cuadro('halo', N.p(-7, 2, -.8), N.p(7, 2, -.8), 16, (0, 1, 0, 1), (1, .9, .7)); [e.prisma('ladrillo', circulo(N, x, 2, 1.8, 6), N.y + 33, N.y + 39, 4, 4, pol2=circulo(N, x, 2, .3, 6)) for x in (-10, 10)]


def torre_mont(e, M):
    """la torre blanca de Montjuic, inclinada, con su aro y la aguja; y la cupula baja del palacio de deportes"""
    e.nodo(12); e.caja('trozos', M, -13, 13, -9, 9, -5, 2.4, 8, 8, techo='blanco'); bulto(e, 'blanco', M, [(-4, 1, 0, 5.4, 4), (-9, 18, 0, 4.4, 3.4), (-11, 36, 0, 3.8, 3), (-10, 54, 0, 3.2, 2.6), (-9.2, 66, 0, 2.6, 2.2)], 8, 1.1); e.nodo(12)
    A = np.linspace(-.5, np.pi + .75, 13); bulto(e, 'blanco', M, [(2 + 15 * np.cos(a), 74 + 15 * np.sin(a), 0, 2.2 * np.sin(np.clip((a + .8) / 4.6, .1, 1) * np.pi * .9) + .5, 1.8) for a in A], 7, 1.15); e.nodo(12); f = lambda r: circulo(M, 2, 0, r, 6); e.prisma('blanco', f(1.3), M.y + 60, M.y + 132, 5, 8, pol2=f(.25), tono=1.1); e.cruz('halo', M.p(2, 126, 0), 12, 12, 1, 0, uno=True); e.cruz('halo', M.p(-6, 0, -10), 46, 40, 1, -M.ang, uno=True)
    N = Marco(M.p(62, 0, 40), M.ang); e.nodo(12); e.prisma('estadi', circulo(N, 0, 0, 40, 18), N.y - 6, N.y + 13, 15, 19); cupula(e, 'hormigon', N, 0, 0, 42, 13, 17, 18, 4, 12, 1.1)


def estadio(e, M):
    """el estadio Olimpico: la fachada con sus dos torres, los arcos y el pebetero encendido"""
    e.nodo(12); e.caja('estadi', M, -74, 74, 0, 40, -6, 25, 24, 31); e.caja('cornisa', M, -74.6, 74.6, -.6, 40.6, 25, 27, 6, 2, techo='oro'); e.nodo(12); e.caja('estadi', M, -22, 22, -5, 6, -6, 31, 22, 37, techo='oro')
    for x in (-24, 24): e.nodo(12); e.caja('estadi', M, x - 5.4, x + 5.4, -8, 3, -6, 40, 11, 46); e.caja('cornisa', M, x - 6, x + 6, -8.6, 3.6, 40, 41.6, 6, 1.6, techo='oro'); e.caja('mnac', M, x - 3.6, x + 3.6, -6.2, 1.2, 41.6, 48, 7, 14); e.prisma('oro', rect(M, x - 4, x + 4, -6.6, 1.6), M.y + 48, M.y + 54, 4, 4, pol2=rect(M, x - .4, x + .4, -2.9, -2.1))
    e.nodo(12); f = lambda r: circulo(M, 44, -10, r, 8); e.prisma('blanco', f(1.5), M.y - 5, M.y + 34, 4, 8, pol2=f(1.1)); e.prisma('blanco', f(1.1), M.y + 34, M.y + 38, 4, 4, pol2=f(5)); e.cruz('llama', M.p(44, 37, -10), 8, 15, 1, -M.ang); e.cruz('halo', M.p(44, 27, -11), 34, 34, 1, -M.ang, uno=True)
    for x in np.linspace(-66, 66, 8): e.nodo(11); muro(e, 'cono', M, x - .16, x + .16, 27, 37, 1, c=(.7, .7, .7)); e.tira('trozos', [M.p(x + .2, 33, 1), M.p(x + .2, 36.6, 1), M.p(x + 6, 33.4, .4), M.p(x + 6, 36.2, .4)], [(0, 0), (0, .4), (.6, 0), (.6, .4)], (1, 1, 1))


def veneciana(e, M, k=1.0):
    """una de las dos torres de la plaza de Espana"""
    a = 3.9 * k; e.caja('oro', M, -a - .8, a + .8, -a - .8, a + .8, -5, 2.4, 6, 6, techo='oro'); q = lambda r: rect(M, -r, r, -r, r); e.prisma('venec', q(a), M.y + 2.4, M.y + 44 * k, 2 * a, 44 * k - 2.4); e.caja('cornisa', M, -a - .7, a + .7, -a - .7, a + .7, 44 * k, 44 * k + 1.6, 6, 1.6, techo='oro'); e.prisma('oro', q(a * .62), M.y + 44 * k + 1.6, M.y + 49 * k, 4, 4); e.prisma('teja', q(a * .76), M.y + 49 * k, M.y + 57 * k, 4, 5, pol2=q(.15), tono=.9)


# ---------------------------------------------------------------- la meta: la fuente magica y el Palacio Nacional
def palacio(e, M):
    """el Palacio Nacional en lo alto de su escalinata: el cuerpo largo, el central con la gran cupula, las cuatro torres y los haces de luz"""
    e.nodo(12); e.caja('mnac', M, -92, 92, 6, 60, -8, 27, 28, 35, techo='oro'); e.caja('cornisa', M, -92.6, 92.6, 5.4, 60.6, 27, 29, 6, 2); e.nodo(12); e.caja('mnac', M, -34, 34, -4, 60, -8, 34, 22, 42, techo='oro'); e.caja('cornisa', M, -34.6, 34.6, -4.6, 60.6, 34, 36, 6, 2)
    e.nodo(12); c = circulo(M, 0, 24, 17, 16); e.prisma('mnac', c, M.y + 34, M.y + 50, 14, 32, v0=.4); e.prisma('cornisa', circulo(M, 0, 24, 17.8, 16), M.y + 50, M.y + 52, 6, 2); cupula(e, 'estadi', M, 0, 24, 17.6, 52, 19, 16, 5, 9, 1.05); e.prisma('mnac', circulo(M, 0, 24, 3.4, 8), M.y + 70, M.y + 77, 4, 14); cupula(e, 'oro', M, 0, 24, 3.8, 77, 4.4, 8, 3)
    for x, z, k in ((-34, 2, 1), (34, 2, 1), (-90, 12, .82), (90, 12, .82)): e.nodo(12); a = 6 * k; e.caja('mnac', M, x - a, x + a, z - a, z + a, -8, 48 * k, 12, 28); e.caja('cornisa', M, x - a - .7, x + a + .7, z - a - .7, z + a + .7, 48 * k, 48 * k + 1.8, 6, 1.8, techo='oro'); e.prisma('mnac', circulo(M, x, z, a * .7, 8), M.y + 48 * k + 1.8, M.y + 57 * k, 5, 16); cupula(e, 'estadi', M, x, z, a * .78, 57 * k, 6 * k, 8, 3)
    e.nodo(12)
    for a in np.linspace(-1.1, 1.1, 7): p, q = M.p(26 * a, 40, 46), M.p(26 * a + 190 * np.sin(a), 40 + 190 * np.cos(a), 60); d = (M.p(1, 0, 0) - M.p(0, 0, 0)); u = d * np.cos(a) - np.array([0, 1, 0]) * np.sin(a); e.tira('haz', [p - u * 3, q - u * 19, p + u * 3, q + u * 19], [(.2, 0), (0, 1), (.8, 0), (1, 1)], (1, 1, 1))
    for i in range(6): (e.nodo(12) if i % 3 == 0 else 0); e.caja('oro', M, -46 + 4 * i, 46 - 4 * i, -64 + 9 * i, -52 + 9 * i, -30, -22 + 4 * i, 8, 8, techo='explanada'); e.caja('marL', M, -7, 7, -64.3 + 9 * i, -60 + 9 * i, -30, -21.8 + 4 * i, 8, 8, tono=1.5)


def magica(e, M):
    """la fuente magica: tres coronas de chorros, del rosa al azul, y el surtidor de en medio"""
    e.nodo(12); e.prisma('oro', circulo(M, 0, 0, 27, 20), M.y - 4, M.y + 1.6, 6, 4); e.tapa('marL', circulo(M, 0, 0, 26.4, 20), M.y + 1.3, 9, 1.5); e.prisma('oro', circulo(M, 0, 0, 17, 16), M.y + 1, M.y + 3.4, 6, 4); e.tapa('marL', circulo(M, 0, 0, 16.4, 16), M.y + 3.2, 9, 1.6)
    for r, n, h, y, C in ((23, 14, 13, 1.4, (ROSA, ORO_)), (14, 9, 22, 3.2, (AZUL, ROSA)), (6, 5, 32, 3.2, (VERDE, AZUL))): e.nodo(12); [chorro(e, M.p(r * np.cos(a), y, r * np.sin(a)), h * .30, h * (1 - .12 * (i % 2)), C[i % 2], a) for i, a in enumerate(np.arange(n) * 2 * np.pi / n)]
    chorro(e, M.p(0, 3.2, 0), 16, 46, (1, .94, .86), .3); e.cruz('halo', M.p(0, -4, -4), 90, 56, 1, -M.ang, uno=True)


# ---------------------------------------------------------------- las luces
def luces(e, t):
    """el halo de cada farola y su luz en el suelo"""
    for s in range(20, t.largo - 40, 4):
        for sg in (-1, 1):
            if (s // 4 + (sg > 0) * 2) % 8 == 2 and C0 <= s < C1 and (s // 4 + (sg > 0) * 2) % (3 if palmas(s, sg) else 5): e.grupo(('h', s // 128), 7); e.cruz('halo', t.p(s, sg * (t.ancho(s) + 3.1), 4.9), 5, 5, 1, t.rumbo(s), uno=True); a = t.ancho(s); e.grupo(('q', s // 96), 6); q = [t.p(s + z, sg * (a + x), .045 + .012 * (x < 0)) for z in (-7, 7) for x in (-6.4, 1.9)]; e.tira('charco', q if sg > 0 else [q[1], q[0], q[3], q[2]], [(0, 0), (.62, 0), (0, 1), (.62, 1)] if sg > 0 else [(.62, 0), (0, 0), (.62, 1), (0, 1)], (1, 1, 1))
    for sg in (-1, 1):
        for s in np.linspace(PUENTE[0] + 4, PUENTE[1] - 4, 6): e.grupo(('h', sg, 0), 7); e.cruz('halo', t.p(s, sg * (t.ancho(s) + 2.6), 5.2), 5, 5, 1, t.rumbo(s), uno=True)


def palmas(s, sg): return sg > 0 and 1180 <= s < 1560 or sg > 0 and 2420 <= s < 3080


def todo(e, t):
    g = lv.Costa(t, CERROS, RIO, RIO_Y, 34, 34, 0.0, (C0 - 60, C1 + 40), COSTA); lv.suelo(e, t, YO, g); lv.mar(e, t, g); rm.horizonte(e, g, lambda s: 'telon_bcn'); mu.calles(e, t, YO); lv.paseo(e, t, 2440, 3040, 1); lv.viaducto(e, t, g, YO, agua='rio'); r = np.random.RandomState(14); cara = g.cara; oc = []
    m = cara(690, 290, -10, h=-2); montjuic(e, m); gruas(e, g); crucero(e, g, 1400, 400, 40, .2); drassanes(e, cara(1170, 186, 0, h=.3))
    grande(e, .92, colon, cara(1400, 176, 0, h=.3)); boqueria(e, cara(1640, 146, 0, h=.3)); grande(e, 1.12, catedral, cara(1880, 172, 0, h=.6)); musica(e, cara(2110, 158, 4, h=.3)); olimpic(e, g, cara(2350, 205, 4, h=.3)); grande(e, .8, sebastia, cara(2590, 170, -4, h=.2)); h = cara(2810, 215, 18, giro=.35); h.y = MAR + 1; grande(e, .76, hotel_vela, h)
    grande(e, .7, glories, cara(3060, 196, 0, h=.2)); grande(e, .72, sagrada, cara(3300, 212, 0, h=.8)); triomf(e, cara(3550, 148, 0, h=.4)); batllo(e, cara(3790, 152, 0, h=.3)); pedrera(e, cara(4030, 152, 0, h=.3)); grande(e, 1.25, guell, cara(4270, 158, 0, h=1.4)); tibidabo(e, g); pinar(e, g); cataluna(e, cara(4750, 146, 0, h=.2)); punxes(e, cara(4990, 156, 0, h=.2)); arenas(e, cara(5230, 178, 0, h=.3)); grande(e, .64, torre_mont, cara(5470, 170, -14, h=.4)); estadio(e, cara(5720, 178, 0, h=.4))
    for sg in (-1, 1): e.nodo(12); M = Marco(t.p(6040, sg * (t.ancho(6040) + 11.5), 0), t.rumbo(6040)); veneciana(e, M, 1.0); oc.append(rect(M, -9, 9, -9, 9))
    for s, d, w in VISTAS: oc.append([sitio(t, s, a, l)[[0, 2]] for a, l in ((-30, -13), (-30, 13), (d - 20, w), (d + 75, w + 6), (d + 75, -w - 6), (d - 20, -w))])
    mu.ciudad(e, t, g, oc, YO); lv.flota(e, t, g, ((1000, 1700, 14, 40, 300), (2300, 3000, 20, 40, 320)), r); lv.orilla(e, t, g, YO, palmas); luces(e, t); mu.telones(e, t, g, YO, 'manzanas', (1400, 2350, 2810), lejos=(.78, .78, .9))
    portico(e, t, 200, 'barA', (0,)); portico(e, t, 1080, 'barA', (0, 1)); portico(e, t, 1560, 'barA', (2,)); portico(e, t, 2280, 'barA', (3,)); portico(e, t, 2980, 'barB', (0,)); portico(e, t, 3220, 'barB', (1,)); portico(e, t, 3720, 'barB', (2,)); portico(e, t, 4200, 'barB', (3,)); portico(e, t, 4440, 'barC', (0,)); portico(e, t, 4680, 'barC', (1,)); portico(e, t, 5400, 'barC', (2,)); portico(e, t, 5900, 'barC', (3,))
    cartel(e, t, 640, 'barA', 0); cartel(e, t, 5160, 'barC', 3); return g
