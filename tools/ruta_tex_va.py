"""ruta_tex_va.py: texturas propias de VALENCIA (RUTA ESPANOLA, ruta_valencia.py), dibujadas aqui, sin fotos: la Ciudad de las Artes,
la estacion, los mercados, la Lonja, el Micalet, las torres de Serranos y de Quart, la falla, el puerto y las fachadas del ensanche.
RGBA con la fila 0 arriba, como ruta_tex.py; las fachadas, con el relieve de madrid_tex3.py."""
import numpy as np
from PIL import Image, ImageDraw
import madrid_tex as mt, madrid_tex3 as m3
from madrid_tex import R, K, baja, lienzo, mul
from madrid_tex2 import rotulos, texto
from madrid_tex3 import Relieve, tono, sillares, hiladas, reja, balcon, S
from ruta_tex import suelo, recorta, pintado, ruido, HIERBA
import ruta_falla, ruta_tex, ruta_tex_mu as tm, ruta_tex_lv as tl, ruta_planta as pl
from ruta_tex_lv import G, L

PIEDRA, BLANCO = (222, 198, 156), (246, 246, 242)


# ---------------------------------------------------------------- la Ciudad de las Artes
def trencadis(n=64):
    """el mosaico de azulejo blanco roto"""
    im, d = lienzo(n, n, (206, 210, 212, 255)); r = np.random.RandomState(3); P = [(i * 8 + r.uniform(-2.4, 2.4), j * 8 + r.uniform(-2.4, 2.4)) for j in range(9) for i in range(9)]; q = lambda i, j: (lambda p: (p[0] + (n if i == 8 else 0), p[1] + (n if j == 8 else 0)))(P[(j % 8) * 9 + i % 8])
    for j in range(8):
        for i in range(8): a = [q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1)]; c = np.mean(a, 0); G(d, mul((250, 250, 248), r.uniform(.93, 1.02)), *[tuple(c + (np.array(v) - c) * .92) for v in a])
    return baja(im, 2, 3)


def cristalera(n=128):
    """vidrio azul entre costillas blancas"""
    q = Relieve(64, 64, (250, 250, 250), F=3, semilla=5)
    for i in range(4):
        for j in range(4): q.cristal(i * 16 + 1.6, j * 16 + .6, i * 16 + 14.4, j * 16 + 15.4, -8, .5, (120, 160, 186), 0)
    [q.R(i * 16 - 1.6, 0, i * 16 + 1.6, 64, BLANCO, 12) for i in range(5)]; return q.textura(suciedad=.03, grano=1.4, manchas=.01)


def costillas(w=128, h=128):
    """un tramo del museo: el pilar que se abre en ramas, la cristalera y los arbotantes; blanco sobre vidrio"""
    q = Relieve(w, h, (120, 160, 186), semilla=6)
    for i in range(16):
        for j in range(12): q.cristal(i * 8 + .5, j * 10.7 + .4, i * 8 + 7.5, j * 10.7 + 10.3, -12, .5, (104, 150, 184), 0)
    b = BLANCO
    for cx in (32, 96):
        q.P([(cx - 5, 128), (cx + 5, 128), (cx + 3.2, 78), (cx - 3.2, 78)], b, 16)
        for u, x in ((-30, 4), (-15, 3.4), (0, 3.2), (15, 3.4), (30, 4)): q.P([(cx - 2.2, 84), (cx + 2.2, 84), (cx + u + x * .5, 22), (cx + u - x * .5, 22)], tono(b, 1.0 if u <= 0 else .92), 14)
        q.E(cx, 82, 4.6, 6, b, 18); [q.P([(cx + s * 32, 128), (cx + s * 28.6, 128), (cx + s * 31, 60), (cx + s * 32, 60)], tono(b, .95), 12) for s in (-1, 1)]
    q.R(0, 0, 128, 7, b, 20); q.R(0, 7, 128, 9, tono(b, .8), 6); q.R(0, 19, 128, 23, b, 15); [q.P([(x, 19), (x + 5.4, 8), (x + 7, 8), (x + 2, 19)], b, 12) for x in np.arange(0, 128, 8)]; q.R(0, 119, 128, 128, tono(b, .93), 13); return q.textura(suciedad=.04, grano=1.4, manchas=.01)


def cables(w=128, h=64):
    """los tirantes del puente: abanico de cables sobre transparente"""
    im, d = lienzo(w, h); [L(d, (246, 248, 250), .8, (6 + 7.8 * i, h), (6 + 7.8 * i, 0)) for i in range(16)]; return recorta(baja(im), 70)


def ojo():
    """la pupila del Hemisferic: la esfera entre los parpados de cristal"""
    im, d = lienzo(128, 64, (0, 0, 0, 0)); d.pieslice([2 * K, 3 * K, 126 * K, 125 * K], 180, 360, fill=(214, 226, 232, 255)); [L(d, (250, 252, 252), 1.1, (64, 64), (64 + 90 * np.cos(a), 64 - 90 * np.sin(a))) for a in np.linspace(.1, np.pi - .1, 22)]
    d.pieslice([30 * K, 16 * K, 98 * K, 112 * K], 180, 360, fill=(84, 104, 124, 255)); d.pieslice([34 * K, 20 * K, 94 * K, 108 * K], 180, 360, fill=(224, 228, 230, 255)); d.pieslice([44 * K, 32 * K, 84 * K, 96 * K], 180, 360, fill=(158, 176, 190, 255)); d.ellipse([48 * K, 26 * K, 58 * K, 33 * K], fill=(250, 250, 250, 255))
    a = baja(im); m = ((np.arange(128) - 64) / 63.0)[None] ** 2 + ((np.arange(64)[:, None] - 64) / 62.0) ** 2 < 1; a[..., 3] = m * 255; return a


# ---------------------------------------------------------------- el centro
def norte():
    """la estacion modernista: revoco claro, zocalo y greca de naranjas y hojas de ceramica, y la estrella"""
    c, v, o = (244, 234, 208), (64, 116, 70), (240, 132, 34); q = Relieve(128, 128, c, semilla=101)
    for i in range(4):
        cx = 16 + 32 * i; q.R(cx - 9, 52, cx + 9, 112, tono(c, 1.05), 6); q.A(cx, 54, 9, 8, tono(c, 1.07), 8); q.A(cx, 56, 7, 6.4, (56, 66, 78), -14); q.cristal(cx - 7, 56, cx + 7, 108, -14); [q.R(cx + a - .5, 50, cx + a + .5, 108, (92, 58, 40), -8) for a in (-2.4, 2.4)]; q.R(cx - 7, 76, cx + 7, 78, (92, 58, 40), -8)
        q.R(cx - 8, 22, cx + 8, 38, tono(c, 1.05), 5); [q.cristal(cx + a, 24, cx + a + 4, 36, -12) for a in (-6.6, -2, 2.6)]
        for x in ((cx - 16,) if i else (0, 128)): q.R(x - 3, 4, x + 3, 120, tono(c, 1.07), 9); [q.E(x, y, 2.1, 2.1, o, 13) for y in (14, 20, 26)]; [q.E(x + s * 2.4, y + 3, 1.6, 1.1, v, 11) for y in (12, 18, 24) for s in (-1, 1)]
    q.R(0, 41, 128, 49, (62, 116, 142), 7); [q.E(x + 4, 45, 2.7, 2.7, o, 11) or q.E(x + 8, 44, 2, 1.2, v, 9) or q.E(x + 8, 46.4, 2, 1.2, v, 9) for x in np.arange(0, 128, 8)]; q.R(0, 0, 128, 5, tono(c, 1.08), 18); [q.E(x, 2.4, 2, 2, v, 20) for x in np.arange(4, 128, 8)]; q.R(0, 112, 128, 128, (126, 150, 110), 8); q.R(0, 111, 128, 113, tono(c, 1.05), 11); return q.textura(suciedad=.08)


def ayuntamiento():
    """piedra clara: orden gigante de columnas pareadas sobre bajo almohadillado"""
    c = (238, 228, 206); q = Relieve(128, 128, c, semilla=102)
    for i in range(4):
        cx = 16 + 32 * i; balcon(q, cx, 48, 10, 30, c, tono(c, 1.05), 'triangulo' if i % 2 else 'curvo', vuelo=3.4); q.R(cx - 6.4, 14, cx + 6.4, 33, tono(c, 1.05), 6); q.cristal(cx - 4.6, 16, cx + 4.6, 31, -12)
        for x in ((cx - 18, cx - 13.6) if i else (0, 2.4, 125.6)): tm.columna(q, x, 1.7, 13, 87, tono(c, 1.04), 10)
    sillares(q, 0, 92, 128, 128, tono(c, .92), 16, 6, 4, junta=.8, var=.03)
    for i in range(4): cx = 16 + 32 * i; q.A(cx, 104, 7.6, 7.6, tono(c, 1.04), 8); q.A(cx, 104, 5.8, 5.8, (60, 52, 50), -18); q.R(cx - 5.8, 104, cx + 5.8, 128, (92, 70, 54), -16)
    q.R(0, 0, 128, 5, tono(c, 1.06), 20); q.R(0, 5, 128, 8, tono(c, .86), 7); q.R(0, 88, 128, 93, tono(c, 1.05), 15); return q.textura()


def mercado():
    """el Mercado Central: hierro, ladrillo, vidrieras de colores y zocalo de ceramica"""
    b, l = (240, 228, 200), (196, 116, 78); q = Relieve(128, 128, l, semilla=103); hiladas(q, 0, 0, 128, 128, l); C = ((226, 166, 44), (66, 138, 96), (60, 112, 172), (202, 76, 52)); r = q.r
    for i in range(2):
        cx = 32 + 64 * i; q.A(cx, 56, 27, 34, b, 8); q.R(cx - 27, 56, cx + 27, 108, b, 8); q.A(cx, 56, 23, 29, (74, 96, 104), -14); q.R(cx - 23, 56, cx + 23, 104, (74, 96, 104), -14)
        for a in np.linspace(0, np.pi, 12)[:-1]:
            for k, (r0, r1) in enumerate(((.2, .55), (.6, .95))): q.P([(cx + 22 * u * np.cos(v), 55 - 27 * u * np.sin(v)) for u, v in ((r0, a + .04), (r1, a + .04), (r1, a + .23), (r0, a + .23))], C[r.randint(4)] if k else (232, 226, 196), -12)
        for x in np.arange(cx - 21, cx + 20, 7): q.cristal(x, 60, x + 5.6, 84, -13); q.R(x, 88, x + 5.6, 104, (112, 78, 52), -13)
        q.R(cx - 23, 84, cx + 23, 87.4, (74, 112, 96), -6)
        x = 64 * i; q.R(x - 4, 0, x + 4, 128, tono(b, 1.03), 13); [q.E(x, y, 2.6, 3.4, C[k % 4], 16) for k, y in enumerate((16, 28, 40))]
    q.R(124, 0, 128, 128, tono(b, 1.03), 13); q.R(0, 0, 128, 6, b, 18); q.R(0, 6, 128, 11, (66, 116, 150), 9); [q.E(x + 4, 8.6, 1.8, 1.8, C[0], 12) for x in np.arange(0, 128, 8)]; q.R(0, 108, 128, 128, (120, 160, 150), 9); q.R(0, 106, 128, 109, b, 13); return q.textura(suciedad=.08)


def lonja():
    """gotico civil: silleria dorada, ventanas geminadas con traceria y la puerta apuntada"""
    c = PIEDRA; q = Relieve(128, 128, c, semilla=104); sillares(q, 0, 0, 128, 128, c, 9, 5, junta=.4, var=.05)
    def ojiva(cx, y0, a, h, y1, col, z): q.P([(cx - a, y1), (cx - a, y0 + h)] + [(cx - a * np.cos(u) ** .8, y0 + h * (1 - np.sin(u) ** .9)) for u in np.linspace(0, np.pi / 2, 8)] + [(cx + a * np.cos(u) ** .8, y0 + h * (1 - np.sin(u) ** .9)) for u in np.linspace(np.pi / 2, 0, 8)] + [(cx + a, y0 + h), (cx + a, y1)], col, z)
    for cx in (22, 106): ojiva(cx, 22, 12, 14, 80, tono(c, 1.1), 9); ojiva(cx, 25, 9.6, 12, 78, (52, 54, 62), -14); [q.R(cx + a - .7, 34, cx + a + .7, 78, tono(c, 1.04), 4) for a in (-3.4, 3.4)]; q.E(cx, 36, 3.6, 3.6, tono(c, 1.06), 5); q.E(cx, 36, 1.8, 1.8, (52, 54, 62), -10); q.R(cx - 13, 80, cx + 13, 83, tono(c, 1.08), 12)
    ojiva(64, 44, 20, 26, 128, tono(c, 1.1), 11); ojiva(64, 49, 16, 23, 128, tono(c, .86), 2); ojiva(64, 54, 12, 20, 128, tono(c, 1.02), 5); ojiva(64, 60, 9, 16, 128, (88, 56, 38), -18); q.R(63.6, 62, 64.4, 128, (50, 32, 22), -20)
    for x in (41, 87): q.E(x, 34, 6, 7, tono(c, 1.12), 10); q.R(x - 3.6, 28, x + 3.6, 39, (188, 150, 78), 12); q.R(x - 1.2, 30, x + 1.2, 37, (172, 52, 44), 13)
    q.R(0, 0, 128, 4, tono(c, 1.08), 14); q.R(0, 90, 40, 93, tono(c, 1.06), 8); q.R(88, 90, 128, 93, tono(c, 1.06), 8); return q.textura(suciedad=.12)


def corona(w=64, h=64):
    """el remate de la torre de la Lonja y de las de Serranos: almenas con corona"""
    im, d = lienzo(w, h); c = PIEDRA; R(d, 0, 34, w, h, mul(c, .97)); R(d, 0, 33, w, 36, mul(c, 1.12)); R(d, 0, 56, w, 58, mul(c, .72))
    for x in (0, 16, 32, 48): G(d, mul(c, 1.06), (x + 2.4, 34), (x + 2.4, 12), (x + 7, 4), (x + 11.6, 12), (x + 11.6, 34)); G(d, mul(c, .8), (x + 8.6, 34), (x + 8.6, 7), (x + 11.6, 12), (x + 11.6, 34)); d.ellipse([(x + 5.4) * K, 0, (x + 8.6) * K, 5 * K], fill=mul(c, 1.1)); R(d, x + 6, 16, x + 8, 27, mul(c, .4)); R(d, x + 5, 40, x + 9, 52, mul(c, .5))
    return recorta(baja(im, 4, 5))


def micalet(alto):
    """una cara del Micalet: (alto) el cuerpo de campanas, o los de abajo, casi ciegos"""
    c = (218, 190, 142); q = Relieve(64, 64, c, semilla=105 + alto); sillares(q, 0, 0, 64, 64, c, 8, 4.6, junta=.45, var=.06); [q.R(x, 0, x + 5, 64, tono(c, 1.06), 8) for x in (-1, 60)]; q.R(0, 0, 64, 4, tono(c, 1.1), 14); q.R(0, 4, 64, 5.6, tono(c, .8), 4)
    if alto:
        P = lambda a, y: [(32 - a, 58), (32 - a, y + 14), (32 - a * .8, y + 6), (32, y), (32 + a * .8, y + 6), (32 + a, y + 14), (32 + a, 58)]
        q.P(P(17, 10), tono(c, 1.08), 9); q.P(P(12, 16), (42, 40, 44), -20); q.E(32, 34, 5.6, 6, (120, 100, 60), -8); q.P([(25, 43), (27.6, 34), (36.4, 34), (39, 43)], (134, 112, 66), -7); q.R(20, 51, 44, 58, tono(c, 1.02), 5); q.P([(26, 14), (32, 4), (38, 14)], tono(c, 1.1), 11)
    else: q.R(29.6, 24, 34.4, 40, tono(c, 1.08), 5); q.R(30.8, 26, 33.2, 40, (44, 42, 46), -12)
    return q.textura(suciedad=.14)


def hierros():
    """la puerta barroca de la catedral: cuerpos convexos de columnas y su remate"""
    c = (236, 216, 180); q = Relieve(64, 128, c, semilla=107); sillares(q, 0, 0, 64, 128, c, 8, 4, junta=.35, var=.03)
    for y0, y1 in ((76, 122), (34, 68)): [tm.columna(q, x, 2.6, y0, y1, c, 11) for x in (8, 17, 47, 56)]; q.R(0, y0 - 8, 64, y0 - 3, tono(c, 1.1), 18); q.R(0, y0 - 3, 64, y0 - 1.6, tono(c, .8), 6)
    q.R(22, 82, 42, 128, tono(c, 1.08), 7); q.A(32, 88, 8, 8, (66, 48, 38), -18); q.R(24, 88, 40, 128, (96, 62, 42), -18); q.R(31.7, 80, 32.3, 128, (52, 34, 26), -20); q.E(32, 50, 8, 11, tono(c, 1.1), 10); q.E(32, 50, 5.6, 8.4, (58, 60, 72), -14)
    q.A(32, 26, 30, 22, tono(c, 1.06), 8); q.E(32, 15, 6.6, 7.4, tono(c, 1.12), 14); q.E(32, 15, 4, 5, (186, 150, 84), 15); [q.E(x, 22, 2.6, 4, tono(c, 1.1), 12) for x in (12, 52)]; q.R(0, 123, 64, 128, tono(c, .92), 12); return q.textura(suciedad=.10)


def serranos():
    """la cara de las torres: silleria con la traceria gotica en lo alto y la moldura a media altura"""
    c = (224, 200, 158); q = Relieve(64, 128, c, semilla=108); sillares(q, 0, 0, 64, 128, c, 9, 5, junta=.5, var=.06); q.R(0, 44, 64, 48, tono(c, 1.1), 13); q.R(0, 48, 64, 49.6, tono(c, .8), 4)
    for i in range(4): cx = 8 + 16 * i; q.P([(cx - 6.4, 44), (cx - 6.4, 24), (cx, 12), (cx + 6.4, 24), (cx + 6.4, 44)], tono(c, 1.1), 7); q.P([(cx - 4.4, 43), (cx - 4.4, 26), (cx, 17), (cx + 4.4, 26), (cx + 4.4, 43)], tono(c, .84), -3); q.R(cx - .8, 20, cx + .8, 44, tono(c, 1.08), 5); q.E(cx, 27, 3, 3, tono(c, 1.1), 6); q.E(cx, 27, 1.5, 1.5, tono(c, .7), -3)
    q.R(0, 6, 64, 9, tono(c, 1.1), 12); q.R(29.4, 70, 34.6, 84, tono(c, 1.08), 5); q.R(30.8, 72, 33.2, 84, (46, 44, 48), -12); return q.textura(suciedad=.14)


def quart(w=128, h=128):
    """mamposteria de cal y canto, con las huellas de los canonazos"""
    q = suelo((206, 178, 132), 128, 109, .12, .12).astype(float); r = np.random.RandomState(9); y, x = np.mgrid[0:128, 0:128]
    for _ in range(26): a, b, k = r.uniform(4, 124), r.uniform(8, 122), r.uniform(2, 4.4); d = np.hypot((x - a + 64) % 128 - 64, (y - b + 64) % 128 - 64) / k; q[..., :3] *= (1 - .55 * np.exp(-d ** 4))[..., None]; q[..., :3] *= (1 + .16 * np.exp(-((d - 1.5) / .3) ** 2) * ((y - b) > 0))[..., None]
    q[..., :3] *= (1 - .10 * (np.arange(128) % 16 < 1.6))[:, None, None]; return np.clip(q, 0, 255).astype(np.uint8)


def gablete():
    """el Mercado de Colon: el gran arco de ladrillo con el mosaico de la huerta y los pinaculos"""
    l, b = (194, 98, 66), (244, 226, 190); q = Relieve(128, 128, l, semilla=110); hiladas(q, 0, 0, 128, 128, l); q.d[3].rectangle([0, 0, 128 * S, 128 * S], fill=0)
    F = lambda x: 30 - 22 * np.cos((x - 64) / 64 * np.pi * .5) ** 2 + 10 * (abs(x - 64) / 64) ** 2; X = np.linspace(4, 124, 40); q.d[3].polygon([(x * S, F(x) * S) for x in X] + [(124 * S, 128 * S), (4 * S, 128 * S)], fill=255)
    q.A(64, 74, 46, 48, b, 9); q.A(64, 74, 41, 43, tono(l, .92), 2); q.A(64, 74, 38, 40, (108, 158, 190), 0); q.R(26, 74, 102, 128, (62, 62, 68), -20)
    r = np.random.RandomState(4); [q.E(64 + a * np.cos(u), 74 - a * 1.04 * np.sin(u), 1.7, 1.7, ((236, 142, 36), (74, 132, 66), (246, 232, 196), (204, 72, 50))[r.randint(4)], 3) for a in (24, 28, 32, 35.6) for u in np.linspace(.08, np.pi - .08, int(a * 1.1))]; q.A(64, 74, 20, 21, (62, 62, 68), -20); [q.R(x - .8, 66, x + .8, 128, (98, 128, 112), -8) for x in np.arange(32, 100, 8)]; q.R(26, 73, 102, 76, b, 8)
    for x in (12, 116): q.R(x - 8, 26, x + 8, 128, l, 8); hiladas(q, x - 8, 26, x + 8, 128, tono(l, 1.05)); [q.R(x - 8.6, y, x + 8.6, y + 3, b, 13) for y in (34, 62, 92)]; q.E(x, 78, 4.6, 6, b, 11); q.E(x, 78, 3, 4.4, (80, 146, 176), 12); q.R(x - 3.4, 44, x + 3.4, 58, (52, 54, 60), -12)
    for x, y in zip(X[:-1:3], X[1::3]): q.R(x, F(x) + .6, x + 2.4, F(x) + 5, b, 10)
    a = q.textura(suciedad=.08); m = np.asarray(q.a.resize((256, 256), Image.LANCZOS)); a[..., 3] = np.where(m > 127, 255, 0); return a


def coso(w=128, h=128):
    """la plaza de toros: cuatro pisos de arcos de medio punto en ladrillo con recercados claros"""
    l, b = (190, 104, 72), (238, 214, 170); q = Relieve(128, 128, l, semilla=111); hiladas(q, 0, 0, 128, 128, l)
    for p in range(4):
        y = p * 32; q.R(0, y, 128, y + 3.4, b, 13); q.R(0, y + 3.4, 128, y + 4.6, tono(b, .78), 5)
        for i in range(4): cx = 16 + 32 * i; q.A(cx, y + 16.6, 9.6, 9.4, b, 7); q.R(cx - 9.6, y + 16.6, cx + 9.6, y + 32, b, 7); q.A(cx, y + 17, 7.4, 7.4, (58, 44, 42), -20); q.R(cx - 7.4, y + 17, cx + 7.4, y + 32, (58, 44, 42), -20); p < 3 and reja(q, cx - 7.4, cx + 7, y + 25, y + 32); q.R(cx - 17.4 if i else -1.4, y + 4.6, cx - 14.6 if i else 1.4, y + 32, tono(l, 1.1), 7)
    return q.textura(suciedad=.08)


# ---------------------------------------------------------------- la falla
def ninot(k):
    """las figuras de carton piedra de la falla (invencion nuestra): 0, un gigante con baston; 1, una fallera; 2, un cocinero con paella; 3, un dragon"""
    im, d = lienzo(64, 128); E = lambda x, y, a, b, c: d.ellipse([(x - a) * K, (y - b) * K, (x + a) * K, (y + b) * K], fill=mul(c, 1)); pi = (246, 196, 160)
    def cara(x, y, a, pelo): E(x, y, a, a * 1.12, pi); E(x + a * .1, y + a * .16, a * .24, a * .22, (236, 120, 96)); [E(x + s * a * .4, y - a * .2, a * .2, a * .26, (250, 250, 250)) or E(x + s * a * .4, y - a * .16, a * .1, a * .14, (30, 40, 70)) for s in (-1, 1)]; d.arc([(x - a * .5) * K, (y) * K, (x + a * .5) * K, (y + a * .8) * K], 20, 160, fill=(170, 40, 50, 255), width=int(1.2 * K)); d.pieslice([(x - a * 1.06) * K, (y - a * 1.24) * K, (x + a * 1.06) * K, (y + a * .7) * K], 185, 355, fill=mul(pelo, 1))
    if k == 0:
        G(d, (40, 92, 176), (14, 118), (20, 56), (44, 56), (50, 118)); G(d, (250, 206, 60), (27, 58), (37, 58), (40, 118), (24, 118)); [E(32, y, 1.6, 1.6, (200, 50, 50)) for y in (66, 78, 90)]; G(d, (206, 48, 60), (12, 62), (22, 56), (18, 92), (8, 90)); G(d, (206, 48, 60), (42, 56), (52, 62), (58, 86), (50, 90)); E(12, 94, 4, 4, pi); E(55, 90, 4, 4, pi); L(d, (110, 70, 40), 2.2, (57, 78), (58, 126)); cara(32, 40, 13, (90, 56, 34)); G(d, (36, 36, 44), (18, 30), (46, 30), (43, 27), (42, 6), (22, 6), (21, 27)); R(d, 21, 22, 43, 26, (214, 60, 60, 255)); R(d, 18, 118, 30, 128, (60, 40, 34, 255)); R(d, 34, 118, 46, 128, (60, 40, 34, 255))
    elif k == 1:
        G(d, (222, 92, 142), (4, 126), (20, 62), (44, 62), (60, 126)); [E(x, y, 3, 3, c) for x, y, c in ((16, 112, (250, 220, 110)), (32, 104, (120, 196, 220)), (48, 112, (250, 220, 110)), (24, 88, (250, 250, 240)), (40, 88, (250, 250, 240)), (32, 120, (250, 250, 240)))]; G(d, (250, 246, 230), (24, 64), (40, 64), (46, 100), (32, 108), (18, 100)); G(d, (196, 60, 116), (18, 50), (46, 50), (44, 66), (20, 66)); G(d, pi, (24, 50), (40, 50), (36, 60), (28, 60)); cara(32, 36, 11, (70, 42, 30)); [E(32 + s * 12, 36, 5, 6, (70, 42, 30)) or E(32 + s * 12, 36, 2.6, 3.4, (236, 190, 70)) for s in (-1, 1)]; G(d, (240, 194, 74), (22, 26), (24, 8), (32, 3), (40, 8), (42, 26)); [E(x, 14, 1.4, 4, (190, 130, 40)) for x in (27, 32, 37)]
    elif k == 2:
        G(d, (248, 248, 246), (16, 118), (18, 60), (46, 60), (48, 118)); [E(x, y, 1.4, 1.4, (60, 60, 80)) for x in (28, 36) for y in (68, 78, 88)]; G(d, (232, 232, 230), (8, 66), (20, 60), (22, 78), (12, 84)); G(d, (232, 232, 230), (44, 60), (56, 66), (52, 84), (42, 78)); E(32, 92, 25, 7, (50, 50, 56)); E(32, 90, 23, 5.4, (244, 190, 60)); [E(32 + 17 * np.cos(a), 90 + 3.4 * np.sin(a), 2, 1.3, c) for a, c in zip(np.arange(9) * .7, ((206, 60, 44), (90, 150, 60), (240, 130, 60)) * 3)]; cara(32, 42, 12, (60, 44, 36)); E(32, 14, 15, 10, (250, 250, 250)); R(d, 21, 16, 43, 31, (250, 250, 250, 255)); L(d, (60, 44, 36), 2.6, (24, 48), (32, 46), (40, 48)); R(d, 20, 118, 31, 128, (50, 50, 60, 255)); R(d, 33, 118, 44, 128, (50, 50, 60, 255))
    else:
        for i, u in enumerate(np.linspace(0, 1, 16)): x, y, a = 32 + 17 * np.sin(u * 7.4), 122 - 92 * u, 12 - 5 * u; E(x, y, a, a * .8, ((56, 164, 96), (76, 190, 112))[i % 2]); E(x, y + a * .3, a * .55, a * .34, (248, 218, 110)); G(d, (232, 82, 52), (x + a * .5, y - a * .6), (x + a * 1.5, y - a * .9), (x + a * .9, y + a * .1))
        x = 32 + 17 * np.sin(7.4); E(x - 6, 22, 14, 10, (56, 164, 96)); G(d, (244, 180, 50), (x - 18, 24), (x - 30, 14), (x - 26, 25), (x - 31, 34), (x - 17, 28)); E(x - 5, 17, 3.6, 4, (250, 250, 250)); E(x - 6, 17, 1.8, 2.2, (30, 30, 40)); [G(d, (250, 240, 220), (x + a, 14), (x + a + 7, 2), (x + a + 5, 15)) for a in (-2, 5)]
    return recorta(baja(im))


# ---------------------------------------------------------------- Mestalla, el puerto y el fondo
def grada(w=128, h=64):
    """el estadio por fuera: vomitorios, la rampa en diagonal y la grada alta naranja y negra (sin escudos ni nombres)"""
    q = Relieve(w, h, (206, 200, 190), semilla=112); q.R(0, 0, w, 15, (232, 116, 36), 14); [q.R(x, 0, x + 1, 15, tono((232, 116, 36), .8), 14) for x in np.arange(0, w, 8)]; q.R(0, 15, w, 18, (40, 40, 44), 8)
    for i in range(8): x = i * 16; q.R(x, 18, x + 3, h, (222, 216, 206), 14); q.R(x + 4, 22, x + 15, 34, (54, 58, 66), -12); q.R(x + 4, 40, x + 15, 52, (54, 58, 66), -12); q.P([(x + 3, 40), (x + 16, 34), (x + 16, 37), (x + 3, 43)], (232, 226, 216), 6); q.R(x + 5, 55, x + 14, h, (96, 60, 40), -8)
    return q.textura(suciedad=.10)


def reloj():
    """el edificio del Reloj, en el puerto: blanco, de pabellon, con balcones y el reloj arriba"""
    c = (246, 242, 230); q = Relieve(128, 128, c, semilla=113)
    for i in range(4): cx = 16 + 32 * i; balcon(q, cx, 46, 11, 32, c, tono(c, 1.02), 'curvo', vuelo=3); q.R(cx - 7, 12, cx + 7, 33, tono(c, 1.02), 6); q.cristal(cx - 5, 14, cx + 5, 31, -12); q.A(cx, 102, 9, 9, tono(c, 1.04), 8); q.A(cx, 102, 7, 7, (62, 60, 64), -16); q.cristal(cx - 7, 102, cx + 7, 128, -16); [q.R(x - 2.6, 5, x + 2.6, 128, tono(c, 1.04), 9) for x in ((cx - 16,) if i else (0, 128))]
    q.R(0, 0, 128, 5, tono(c, 1.04), 20); q.R(0, 86, 128, 91, tono(c, 1.04), 15); q.R(0, 5, 128, 7, tono(c, .84), 7); return q.textura()


def esfera(n=64):
    im, d = lienzo(n, n); d.ellipse([K, K, (n - 1) * K, (n - 1) * K], fill=(70, 74, 82, 255)); d.ellipse([4 * K, 4 * K, (n - 4) * K, (n - 4) * K], fill=(250, 248, 238, 255)); [L(d, (40, 40, 46), 1.8, (32 + 23 * np.sin(a), 32 - 23 * np.cos(a)), (32 + 27 * np.sin(a), 32 - 27 * np.cos(a))) for a in np.arange(12) * np.pi / 6]; L(d, (30, 30, 36), 2.6, (32, 32), (32, 12)); L(d, (30, 30, 36), 3, (32, 32), (45, 38)); return recorta(baja(im))


def cesped():
    """el jardin del Turia: hierba con sus senderos"""
    return pl.hierba(suelo((110, 146, 60), semilla=114, fino=.10, gordo=.10), ((58, 96, 30), (112, 160, 54), (176, 208, 96)), 1700, 114, 4.8, .2)


def acera(n=64):
    q = Relieve(n, n, (208, 198, 180), F=6, semilla=6); sillares(q, 0, 0, n, n, (208, 198, 180), 8, 8, junta=.5, var=.04); [q.R(a, 0, a + 2.4, n, (168, 152, 134), 0) for a in (0, 32)]; return q.textura(suciedad=0, grano=3)


def todas():
    """{nombre: (funcion, lista 0 opaca / 1 recortada)}; lo que comparte con las otras etapas sale de sus modulos"""
    T, V = tm.todas(), tl.todas(); v = (246, 240, 224); O = {q: T[q] for q in ('cuneta', 'monteB', 'pino', 'adelfas', 'cono', 'teja', 'cal', 'hormigon', 'asfalto', 'huertoN', 'huertoL', 'naranjo', 'limonero', 'palmera', 'paja', 'barraca', 'telon_sierra', 'muroR', 'farola', 'tiendas', 'cornisa', 'oro', 'casas', 'cupula', 'torreB')}
    O.update({q: V[q] for q in ('mar', 'marL', 'espuma', 'arena', 'roca', 'velero', 'sombrilla', 'sombrillaA', 'azul', 'explanada', 'hotA', 'hotB', 'hotC', 'telon_valencia')})
    O.update({'trencadis': (trencadis, 0), 'cristalera': (cristalera, 0), 'costillas': (costillas, 0), 'cables': (cables, 1), 'ojo': (ojo, 1), 'norte': (norte, 0), 'aytoV': (ayuntamiento, 0), 'mercado': (mercado, 0), 'lonja': (lonja, 0), 'corona': (corona, 1), 'micA': (lambda: micalet(0), 0), 'micB': (lambda: micalet(1), 0), 'hierros': (hierros, 0), 'serranos': (serranos, 0), 'quart': (quart, 0), 'gablete': (gablete, 1), 'cosoV': (coso, 0),
              **{'ninot%d' % k: (lambda k=k: ninot(k), 1) for k in range(4)}, 'grada': (grada, 0), 'reloj': (reloj, 0), 'esfera': (esfera, 1), 'cesped': (cesped, 0), 'baldosa': (acera, 0), 'estanque': (lambda: tl.mar((92, 196, 208), (206, 240, 240), semilla=115, k=.5), 0), 'agora': (lambda: mt.liso((44, 78, 168), 32, 32, 6), 0),
              'enA': (lambda: m3.estuco((236, 206, 150), v, semilla=116, remates=('curvo', 'triangulo')), 0), 'enB': (lambda: m3.estuco((214, 150, 112), v, semilla=117, arco=True), 0), 'enC': (lambda: m3.estuco((240, 234, 218), (224, 200, 156), semilla=118, postigo=(92, 122, 96)), 0), 'enD': (lambda: m3.estuco((190, 206, 190), v, semilla=119), 0), 'vbE': (lambda: tm.pisos((186, 112, 78), (56, 116, 78), semilla=120), 0), 'vbF': (lambda: tm.pisos((236, 228, 212), (224, 126, 44), semilla=121, visto=False), 0), 'vbG': (lambda: m3.vidrio((104, 152, 184), (222, 226, 228), 8, 8, semilla=122), 0),
              'valA': (lambda: rotulos(('VALENCIA', 'CIUDAD ARTES', 'CENTRO', 'LA MARINA')), 0), 'valB': (lambda: rotulos(('ESTACION', 'AYUNTAMIENTO', 'CATEDRAL', 'SERRANOS')), 0), 'valC': (lambda: rotulos(('PUERTO', 'MALVARROSA', 'MESTALLA', 'V-21 BARCELONA')), 0),
              'rotE': (lambda: pintado('ESTACION DEL NORTE', (244, 234, 208), (60, 100, 70)), 0), 'rotM': (lambda: pintado('MERCADO CENTRAL', (240, 228, 200), (150, 60, 40)), 0), 'rotT': (lambda: pintado('PLAZA DE TOROS', (238, 214, 170), (150, 40, 34)), 0), 'rotF': (lambda: pintado('FALLA RETROCARS', (250, 206, 60), (190, 40, 60), borde=(40, 92, 176)), 0)})
    O.update({'carton': (ruta_falla.carton, 0), 'azulejo': (ruta_falla.azulejo, 0)}); return O


if __name__ == '__main__':
    import sys
    tl.muestra(todas(), set(tm.todas()) - {'baldosa'} | set(tl.todas()) - {'baldosa'}, sys.argv[1])
