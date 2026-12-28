"""ruta_tex_ba.py: texturas propias de BARCELONA DE NOCHE (RUTA ESPANOLA, ruta_barcelona.py), dibujadas aqui, sin fotos ni marcas: la Sagrada
Familia, la torre de colores, el arco de Triunfo, las casas de Gaudi, la catedral, el Palau de la Musica, la Boqueria, el puerto, el parque
Guell y las fachadas del Ensanche. RGBA con la fila 0 arriba, como ruta_tex.py. Las de NOCHE llevan ya sus luces y las de FOCOS se ven
iluminadas (ruta_luz.con_luz): ninguna se apaga con la hora."""
import numpy as np
import madrid_tex as mt, madrid_tex3 as m3
from madrid_tex import R, K, baja, lienzo, mul, de_noche
from madrid_tex2 import rotulos
from madrid_tex3 import Relieve, tono, sillares, hiladas, reja, balcon
from ruta_tex import recorta, pintado
import ruta_tex_mu as tm, ruta_tex_lv as tl, ruta_tex_va as tv, ruta_tex_do as td, ruta_planta as pl
from ruta_tex_lv import G, L

LUZ, OSC = (255, 214, 132), (44, 42, 58)                        # una ventana encendida y una a oscuras
VIVO = ((226, 62, 66), (244, 166, 44), (250, 222, 96), (66, 170, 120), (52, 128, 206), (240, 240, 232), (150, 84, 170))
NOCHE = ('enA', 'enB', 'enC', 'vbE', 'vbG', 'gotA', 'tiendas', 'hotA', 'telon_bcn', 'manzanas', 'glories', 'vela', 'crucero', 'noria', 'agua_luz', 'haz', 'charco', 'llama', 'bcn', 'dragonG')      # con luz propia
FOCOS = ('sagT', 'sagF', 'sagN', 'pinaculo', 'triomf', 'ladrillo', 'batllo', 'amatller', 'escalones', 'lomo', 'pedrera', 'catB', 'cimbB', 'musica', 'boqueria', 'peix', 'cosoV', 'venec', 'mnac', 'trozos', 'gres', 'colom',
         'bronceB', 'punxes', 'estadi', 'castell', 'sillarejo', 'almenas', 'blanco', 'celosia', 'grua', 'oro', 'vl_ninot', 'vl_base')      # con focos


# ---------------------------------------------------------------- la Sagrada Familia
def campanar(w=64, h=128):
    """un campanario: nervios verticales y las lamas inclinadas entre ellos, con la luz calida saliendo de dentro"""
    c = (226, 190, 138); q = Relieve(w, h, c, semilla=201)
    for x in (0, 32):
        q.R(x + 7, 0, x + 25, h, (96, 66, 44), -16)
        for k, y in enumerate(np.arange(0, h, 8.0)): q.P([(x + 7, y + 1), (x + 25, y + 1), (x + 25, y + 5.4), (x + 7, y + 4)], tono(c, 1.02), 3); q.R(x + 8, y + 5.6, x + 24, y + 7.6, (255, 196, 110), -12)
        q.R(x - 2, 0, x + 3, h, tono(c, 1.12), 13); q.R(x + 14.6, 0, x + 17.4, h, tono(c, 1.06), 9)
    [q.R(0, y, w, y + 2.4, tono(c, 1.12), 14) for y in (0, 64)]; return q.textura(suciedad=.10)


def templo(n=128):
    """la fachada: tres portadas hondas bajo gabletes, llenas de figuras, y los ventanales con vidrieras encendidas"""
    c = (222, 184, 134); q = Relieve(n, n, c, semilla=202); r = q.r
    for _ in range(620): x, y = r.uniform(0, n, 2); a = r.uniform(1.2, 3.4); q.E(x, y, a, a * r.uniform(.8, 1.7), tono(c, r.uniform(.84, 1.14)), r.uniform(2, 10))
    for cx, a, y in ((64, 21, 34), (22, 14, 60), (106, 14, 60)):
        q.P([(cx - a - 6, n), (cx - a - 5, y + 30), (cx, y - 16), (cx + a + 5, y + 30), (cx + a + 6, n)], tono(c, 1.12), 15)
        for k in range(4): b = a - k * a * .17; q.P([(cx - b, n), (cx - b, y + 32 + k * 2), (cx - b * .55, y + 14 + k * 4), (cx, y + 4 + k * 5), (cx + b * .55, y + 14 + k * 4), (cx + b, y + 32 + k * 2), (cx + b, n)], tono(c, 1.02 - .16 * k), 9 - k * 7)
        b = a * .42; q.R(cx - b, n - 30, cx + b, n, (108, 70, 40), -20); q.E(cx, y + 34, b * .8, b, VIVO[4], -14); q.E(cx, y + 34, b * .5, b * .66, VIVO[2], -13)
        for _ in range(26): u, v = r.uniform(-1, 1) * a * .9, r.uniform(26, 62); v = y + v; q.E(cx + u, v, 1.1, 2.6, tono(c, 1.16), 11); q.E(cx + u, v - 3, 1, 1.1, tono(c, 1.2), 11)
    for x in (43, 85): q.P([(x - 4, 60), (x - 4, 32), (x, 22), (x + 4, 32), (x + 4, 60)], VIVO[int(x) % 5], -12); q.R(x - .5, 24, x + .5, 60, tono(c, 1.1), 3); [q.R(x - 4, y, x + 4, y + 1, tono(c, 1.1), 3) for y in (36, 44, 52)]
    return q.textura(suciedad=.12)


def nave(n=64):
    """los muros de la nave: ventanales altos con vidriera y rosetones"""
    c = (218, 184, 138); q = Relieve(n, n, c, semilla=203); q.R(0, 0, n, 4, tono(c, 1.12), 14)
    for i in range(2):
        cx = 16 + 32 * i; q.P([(cx - 9, n), (cx - 9, 22), (cx, 8), (cx + 9, 22), (cx + 9, n)], tono(c, 1.1), 7)
        for j in range(7): v = 16 + j * 7; [q.R(cx - 7 + k * 4.8, v, cx - 2.8 + k * 4.8, v + 6, tono(VIVO[(i * 3 + j // 2 + k) % 6], 1.0), -10) for k in range(3) if j or k == 1]
        q.R(cx + 14, 0, cx + 18, n, tono(c, 1.1), 15); q.R(cx - 18, 0, cx - 14, n, tono(c, 1.1), 15)
    return q.textura(suciedad=.10)


def pinaculo(w=32, h=64):
    """el remate de los campanarios: mosaico de colores, los bastones y la corona blanca"""
    im, d = lienzo(w, h); r = np.random.RandomState(204); E = lambda x, y, a, b, c: d.ellipse([(x - a) * K, (y - b) * K, (x + a) * K, (y + b) * K], fill=mul(c, 1)); G(d, (232, 182, 70), (10, h), (13, 30), (19, 30), (22, h))
    for y in np.arange(33, h, 3.4): a = 3 + (y - 30) / 34 * 3; [R(d, x, y, x + 1.7, y + 2.3, mul(VIVO[r.randint(5)], 1)) for x in np.arange(16 - a, 16 + a - 1, 2.4)]
    E(16, 18, 11, 11, (244, 240, 226)); E(16, 18, 8, 8, (214, 60, 56)); R(d, 14.4, 9, 17.6, 27, (250, 226, 120, 255)); R(d, 7, 16.4, 25, 19.6, (250, 226, 120, 255)); [E(16 + 11.4 * np.cos(a), 18 + 11.4 * np.sin(a), 2.5, 2.5, (255, 250, 236)) for a in np.arange(12) * np.pi / 6]; G(d, (250, 226, 120), (13, 8), (16, 0), (19, 8)); return recorta(baja(im))


# ---------------------------------------------------------------- la torre de colores y las del mar
def colores(w=64, h=128):
    """el alumbrado de la torre redonda: lamas de vidrio, roja abajo y azul arriba, a parches"""
    im, d = lienzo(w, h, (16, 16, 34, 255)); r = np.random.RandomState(205); P = [(0, (70, 110, 255)), (.3, (90, 80, 240)), (.55, (190, 60, 190)), (.8, (240, 50, 84)), (1, (250, 60, 44))]
    for j in range(43):
        for i in range(16): v = np.clip((j + r.normal(0, 5)) / 42, 0, 1); c = np.array([np.interp(v, [p[0] for p in P], [p[1][k] for p in P]) for k in range(3)]) * r.uniform(.42, 1.06); c = (255, 220, 150) if r.rand() < .035 else c; R(d, i * 4 + .4, j * 3 + .3, i * 4 + 3.8, j * 3 + 2.6, mul(c, 1), True)
    return baja(im, 2, 3)


def vela(n=64):
    """el vidrio del hotel de la vela: bandas de planta y habitaciones encendidas"""
    im, d = lienzo(n, n, (28, 44, 78, 255)); r = np.random.RandomState(206)
    for j in range(8):
        R(d, 0, j * 8, n, j * 8 + 1.6, (120, 150, 190, 255), True)
        for i in range(8): R(d, i * 8 + .8, j * 8 + 2.2, i * 8 + 7.4, j * 8 + 7.6, mul(((255, 216, 150), (250, 236, 206))[r.randint(2)], r.uniform(.8, 1)) if r.rand() < .46 else mul((40, 66, 112), r.uniform(.7, 1.3)), True)
    return baja(im)


def peix(w=128, h=64):
    """el gran pez de malla dorada frente al mar"""
    im, d = lienzo(w, h); c = (236, 170, 84); X = np.linspace(4, 112, 30); s = lambda x: 30 - 21 * np.sin(np.clip((x - 2) / 112, 0, 1) ** .72 * np.pi) ** .8; f = lambda x: 40 + 13 * np.sin(np.clip((x - 2) / 112, 0, 1) ** .9 * np.pi)
    G(d, mul(c, .9), *[(x, s(x)) for x in X], (124, 12), (118, 32), (126, 52), *[(x, f(x)) for x in X[::-1]])
    for k in range(-14, 34): [L(d, tono(c, 1.24 if q > 0 else .66), .8, (k * 5, 0), (k * 5 + q * 34, h)) for q in (1, -1)]
    a = baja(im); m, dm = lienzo(w, h); G(dm, c, *[(x, s(x)) for x in X], (124, 12), (118, 32), (126, 52), *[(x, f(x)) for x in X[::-1]]); a[..., 3] = baja(m)[..., 3]; return recorta(a)


def celosia(w=64, h=64):
    """el armazon blanco de acero por fuera de la torre del hotel, calado"""
    im, d = lienzo(w, h); c = (226, 228, 236); [L(d, c, 3.4, a, b) for a, b in (((0, 0), (w, h)), ((w, 0), (0, h)), ((0, 1), (w, 1)), ((1, 0), (1, h)), ((w - 1, 0), (w - 1, h)), ((0, h / 2), (w, h / 2)))]; return recorta(baja(im))


# ---------------------------------------------------------------- el centro
def triomf(n=128):
    """el arco de Triunfo: ladrillo rojo con dibujos, el friso de piedra, los pilares con corona y los murcielagos"""
    l, b = (206, 92, 60), (238, 210, 168); q = Relieve(n, n, l, semilla=207); hiladas(q, 0, 0, n, n, l)
    for x in (0, 26, 90, 116): q.R(x, 14, x + 12, n, tono(l, 1.1), 12); [q.R(x + 1, y, x + 11, y + 1.4, b, 13) for y in np.arange(40, n, 9.0)]; q.R(x - 1, 9, x + 13, 15, b, 18); [q.E(x + 1.6 + 3 * k, 8, 1.6, 3.4, b, 18) for k in range(4)]
    q.R(0, 20, n, 34, b, 9); [q.E(x, 27, 1.7, 5, tono(b, .84), 13) for x in np.arange(3, n, 4.4) if not (26 < x < 38 or 90 < x < 102)]; q.R(0, 0, n, 5, b, 16); q.R(0, 18, n, 20, tono(b, 1.06), 14); q.R(0, 34, n, 36, tono(b, 1.06), 14)
    q.E(64, 74, 29, 29, b, 9); q.E(64, 74, 26, 26, tono(l, 1.2), 7); [q.E(64 + 27.4 * np.cos(a), 74 - 27.4 * np.sin(a), 1.4, 1.4, VIVO[4], 10) for a in np.linspace(0, np.pi, 17)]; q.quita('E', 64, 74, 23, 23); q.quita('R', 41, 74, 87, n + 1)
    [q.E(x, 48, 4.6, 5.4, b, 13) or q.E(x, 48, 2.8, 3.4, VIVO[0], 14) for x in (45, 83)]; return recorta(q.textura(suciedad=.10))


def batllo(n=128):
    """la casa de los huesos: la tribuna de piedra ondulada, los balcones como antifaces y el mosaico de colores"""
    c = (150, 176, 178); q = Relieve(n, n, c, semilla=208); r = q.r
    for _ in range(1500): x, y = r.uniform(0, n), r.uniform(0, 100); q.E(x, y, 1.3, 1.1, tono(VIVO[(3, 4, 4, 5, 2, 6, 5)[r.randint(7)]], r.uniform(.8, 1.1)), 0)
    for j in range(4):                                          # las plantas de balcones
        y = 8 + j * 18
        for i in range(4):
            x = 16 + 32 * i; q.R(x - 6.4, y, x + 6.4, y + 13, (240, 224, 188), 4); q.R(x - 5, y + 1.6, x + 5, y + 13, LUZ if r.rand() < .62 else OSC, -12); q.R(x - .5, y + 1.6, x + .5, y + 13, (120, 84, 50), -6)
            if j < 3: q.E(x, y + 12.4, 9, 4.6, (246, 234, 206), 16); [q.E(x + s * 3.8, y + 12, 2.5, 1.7, (70, 60, 56), 12) for s in (-1, 1)]; q.R(x - 8, y + 14.8, x + 8, y + 16.6, tono((246, 234, 206), .8), 14)
    b = (242, 220, 176); q.R(0, 82, n, n, b, 6)                 # la tribuna, de huesos
    for cx, a in ((64, 27), (17, 12), (111, 12)): q.E(cx, 96, a + 2.4, 11.4, tono(b, 1.06), 13); q.E(cx, 96, a, 9, LUZ, -14); [q.R(cx + x - 1.1, 87, cx + x + 1.1, 106, tono(b, 1.04), 8) or q.E(cx + x, 96, 1.7, 2.4, tono(b, 1.06), 9) for x in ((-14, -5, 5, 14) if a > 20 else (-3.6, 3.6))]
    for x in np.arange(8, n, 22.4): q.E(x + 1, 119, 7.6, 9.4, (96, 62, 40), -16); q.R(x - 5, 119, x + 7, n, (250, 200, 120), -15)
    return q.textura(suciedad=.05)


def amatller(n=128):
    """la vecina del pinon escalonado: el esgrafiado, las ventanas goticas y los azulejos de arriba"""
    c = (226, 170, 124); q = Relieve(n, n, c, semilla=209); r = q.r; pa = (182, 104, 82)
    for y in np.arange(38, 96, 8.0): [q.E(x + (y // 8 % 2) * 4, y, 2.4, 2.8, pa, 1) for x in np.arange(2, n, 8.0)]
    for y in np.arange(0, 38, 5.0): [q.R(x, y, x + 4.4, y + 4.4, ((236, 226, 196), (74, 120, 160), (196, 90, 66))[int(x // 5 + y // 5) % 3], 1) for x in np.arange(0, n, 5.0)]
    for y, w in ((14, 3), (44, 4), (70, 4)):
        for i in range(w): x = (i + .5) * n / w; q.P([(x - 8, y + 20), (x - 8, y + 3), (x, y - 5), (x + 8, y + 3), (x + 8, y + 20)], (244, 222, 184), 10); q.R(x - 5.4, y + 2, x + 5.4, y + 19, LUZ if r.rand() < .6 else OSC, -12); q.R(x - .6, y, x + .6, y + 19, (244, 222, 184), 5); q.R(x - 9.6, y + 18, x + 9.6, y + 21, (236, 210, 168), 15)
    q.R(0, 95, n, n, (214, 182, 138), 6); [q.A(x, 114, 11, 12, (250, 196, 112), -14) or q.R(x - 11, 114, x + 11, n, (250, 196, 112), -14) for x in (22, 64, 106)]; return q.textura(suciedad=.08)


def escalones(n=64):
    """el pinon escalonado de azulejo, recortado"""
    im, d = lienzo(n, n); r = np.random.RandomState(210)
    for k in range(6): y = n - (k + 1) * 10.6; a = 32 - k * 5; R(d, 32 - a, y, 32 + a, n, (232, 206, 160, 255)); [R(d, x, y + 2.4, x + 4, y + 6.8, mul(((74, 120, 160), (200, 92, 66), (240, 226, 190))[r.randint(3)], 1)) for x in np.arange(32 - a + 1, 32 + a - 4, 5)]
    return recorta(baja(im))


def lomo(n=64):
    """las escamas del tejado del dragon"""
    im, d = lienzo(n, n, (54, 96, 120, 255)); r = np.random.RandomState(211)
    for j in range(9, -2, -1):
        for i in range(-1, 9): x, y = i * 8 + (j % 2) * 4, j * 8; v = np.interp(x / n, [0, .4, .7, 1], [0, 1, 2, 3]); c = np.array([np.interp(v, range(4), [p[k] for p in ((62, 164, 168), (98, 182, 122), (214, 160, 84), (62, 164, 168))]) for k in range(3)]) * r.uniform(.84, 1.14); d.ellipse([x * K, y * K, (x + 8) * K, (y + 11) * K], fill=mul(c, 1), outline=(40, 62, 84, 255), width=K)
    return baja(im)


def pedrera(w=128, h=128):
    """la cantera: olas de piedra con los huecos hondos y las barandas de hierro retorcido"""
    c = (232, 212, 178); q = Relieve(w, h, c, semilla=212); r = q.r; Y = lambda x, p: p * 25.6 + 3.2 * np.sin(x / w * 2 * np.pi * 2 + p * 1.3)
    for p in range(5):
        X = np.arange(0, w + 1, 4.0); q.P([(x, Y(x, p) - 1) for x in X] + [(x, Y(x, p) + 5) for x in X[::-1]], tono(c, 1.1), 15); q.P([(x, Y(x, p) + 5) for x in X] + [(x, Y(x, p) + 7.4) for x in X[::-1]], tono(c, .8), 3)
        for i in range(4):
            x = 16 + 32 * i + (p % 2) * 5; y = Y(x, p); on = r.rand() < .6; q.E(x, y + 13, 9.6, 6, tono(c, .92), -2); q.R(x - 8, y + 11, x + 8, y + 24, LUZ if on else OSC, -14); q.E(x, y + 11.6, 8, 3.8, LUZ if on else OSC, -14); q.R(x - .6, y + 8, x + .6, y + 24, (120, 90, 60), -8)
            for _ in range(20): u, v = r.uniform(-11, 11), r.uniform(18, 24.4); q.E(x + u, y + v, r.uniform(.6, 1.6), r.uniform(.5, 1.2), (58, 60, 62), 14)
    return q.textura(suciedad=.12)


def catedral(n=128):
    """la portada gotica de la catedral: el gran arco apuntado, los ventanales de traceria y las agujas ciegas"""
    c = (220, 200, 164); q = Relieve(n, n, c, semilla=213); sillares(q, 0, 0, n, n, c, 9, 5, junta=.35, var=.05); O = lambda cx, y, a, y1, k, z: q.P([(cx - a, y1), (cx - a, y + a * 1.3), (cx - a * .6, y + a * .5), (cx, y), (cx + a * .6, y + a * .5), (cx + a, y + a * 1.3), (cx + a, y1)], k, z)
    for x in (0, 30, 90, 120): q.R(x, 0, x + 8, n, tono(c, 1.1), 16); [q.P([(x, y + 12), (x + 4, y), (x + 8, y + 12)], tono(c, 1.2), 20) for y in (6, 42, 78)]
    for cx, a, y in ((19, 9, 20), (109, 9, 20), (19, 9, 74), (109, 9, 74)): O(cx, y, a, y + 40, tono(c, 1.12), 8); O(cx, y + 3, a - 2.4, y + 38, (250, 190, 110) if y < 50 else (74, 66, 78), -12); [q.R(cx + k - .7, y + 8, cx + k + .7, y + 38, tono(c, 1.1), 4) for k in (-2.6, 2.6)]; q.E(cx, y + 12, 3, 3, tono(c, 1.1), 5)
    q.P([(38, 58), (64, 6), (90, 58)], tono(c, 1.14), 14); O(64, 16, 13, 50, (250, 196, 120), -10); [q.R(64 + k - .8, 26, 64 + k + .8, 50, tono(c, 1.1), 5) for k in (-6, 0, 6)]; q.E(64, 28, 5, 5, tono(c, 1.1), 6); q.E(64, 28, 2.6, 2.6, VIVO[4], -8)
    for k in range(6): O(64, 52 + k * 5, 26 - k * 3, n, tono(c, 1.14 - k * .1), 13 - k * 5)
    q.R(54, 96, 74, n, (120, 76, 44), -20); q.R(63.4, 96, 64.6, n, (64, 40, 26), -22); return q.textura(suciedad=.12)


def aguja(w=64, h=128):
    """la aguja calada del cimborrio, con sus ganchos: recortada"""
    im, d = lienzo(w, h); c = (232, 212, 172); G(d, mul(c, 1), (6, h), (32, 0), (58, h)); G(d, mul(c, .74), (32, 0), (58, h), (36, h))
    for y in np.arange(18, h - 4, 11.0): a = 26 * y / h; d.ellipse([(32 - a * .34) * K, y * K, (32 + a * .34) * K, (y + 8) * K], fill=(64, 58, 66, 255)); L(d, mul(c, 1.1)[:3], 1.2, (32, y), (32, y + 8)); [d.ellipse([(32 + s * a - 2.2) * K, (y - 1) * K, (32 + s * a + 2.2) * K, (y + 3.4) * K], fill=mul(c, 1.12)) for s in (-1, 1)]
    return recorta(baja(im))


def musica(n=128):
    """el Palau de la Musica: ladrillo, columnas forradas de mosaico, arcos y los ventanales de vidriera"""
    l = (200, 88, 60); q = Relieve(n, n, l, semilla=214); hiladas(q, 0, 0, n, n, l); r = q.r; b = (244, 226, 186); q.R(0, 0, n, 8, b, 14); [q.E(x, 4, 2.4, 2.4, VIVO[int(x // 8) % 7], 15) for x in np.arange(4, n, 8.0)]
    for y0, y1 in ((12, 60), (68, 126)):
        for i in range(4):
            cx = 16 + 32 * i; q.A(cx, y0 + 13, 12, 12, b, 8); q.A(cx, y0 + 13, 9.8, 9.8, (255, 206, 120), -12); q.R(cx - 9.8, y0 + 13, cx + 9.8, y1 - 5, (255, 206, 120), -12)
            for _ in range(22): u, v = r.uniform(-8, 8), r.uniform(4, y1 - y0 - 18); q.E(cx + u, y0 + v + 4, 1.9, 1.9, VIVO[r.randint(7)], -11)
            q.R(cx - .6, y0 + 2, cx + .6, y1 - 5, (90, 60, 40), -6); reja(q, cx - 9.8, cx + 9.8, y1 - 13, y1 - 5)
            for x in ((cx - 16, cx + 16) if i == 0 else (cx + 16,)): tm.columna(q, x, 3.2, y0 + 8, y1 - 2, b, 12); [q.E(x + r.uniform(-2.6, 2.6), y, 1.1, 1.1, VIVO[r.randint(7)], 16) for y in np.arange(y0 + 11, y1 - 5, 1.7)]
        q.R(0, y1 - 4, n, y1 + 1, b, 13)
    return q.textura(suciedad=.06)


def boqueria(w=128, h=128):
    """la entrada del mercado de la Rambla: el arco de hierro con su vidriera de colores y el rotulo"""
    im, d = lienzo(w, h); V = (92, 112, 128); C = lambda x, y, a, c, i=180, j=360: d.pieslice([(x - a) * K, (y - a) * K, (x + a) * K, (y + a) * K], i, j, fill=mul(c, 1))
    C(64, 62, 60, V); C(64, 62, 56, (30, 34, 52)); r = np.random.RandomState(215)
    for j, (a0, a1) in enumerate(((54, 44), (43, 34), (33, 24))):
        for i in range(20): C(64, 62, a0, VIVO[(i * 3 + j) % 6], 180 + i * 9 + .8, 180 + (i + 1) * 9 - .8)
        C(64, 62, a1, V)
    C(64, 62, 22, (252, 236, 190)); C(64, 62, 13, VIVO[0]); C(64, 62, 8, VIVO[2]); R(d, 0, 62, w, 82, (46, 58, 84, 255)); R(d, 2, 64, w - 2, 80, (236, 212, 150, 255))
    from madrid_tex2 import texto; texto(d, 'LA BOQUERIA', 64, 72, 1.95, (132, 36, 44, 255)); [R(d, x, 82, x + 5, h, (78, 96, 112, 255)) for x in (1, 40, 83, 122)]
    for x in (4, 45, 86): R(d, x + 2, 84, x + 36, h, (252, 214, 140, 255)); [d.ellipse([u * K, v * K, (u + 4.6) * K, (v + 4.6) * K], fill=mul(VIVO[r.randint(4)], 1)) for u in np.arange(x + 2, x + 33, 5) for v in (106, 111, 116, 121)]; R(d, x + 2, 84, x + 36, 91, mul(VIVO[(x // 40) % 4], .9))
    return recorta(baja(im))


def got(sem=216):
    """las casas del barrio gotico: sillares oscuros, balcones de hierro y ventanas con parteluz"""
    c = (190, 166, 130); q = Relieve(128, 128, c, semilla=sem); sillares(q, 0, 0, 128, 128, c, 8, 4.6, junta=.5, var=.09)
    for p in (0, 64):
        q.R(0, p, 128, p + 2.4, tono(c, 1.1), 10)
        for i in range(3):
            x = 21.3 + 42.6 * i
            if (i + p // 64) % 2: balcon(q, x, p + 14, 16, 38, c, tono(c, 1.14), 'recto', None)
            else: q.R(x - 10, p + 16, x + 10, p + 46, tono(c, 1.14), 6); [q.cristal(x + a, p + 19, x + a + 7.6, p + 44, -13) for a in (-8.4, .8)]; [q.A(x + a + 3.8, p + 19.2, 3.8, 4, OSC, -13) for a in (-8.4, .8)]; q.R(x - 11, p + 45, x + 11, p + 48, tono(c, 1.1), 14)
    return q.textura(suciedad=.2)


# ---------------------------------------------------------------- el puerto
def colom(w=64, h=128):
    """la estatua de lo alto de la columna: el brazo tendido hacia el mar"""
    im, d = lienzo(w, h); c = (150, 130, 96); g = lambda *p, f=1.0: G(d, mul(c, f), *p); E = lambda x, y, a, b, f=1.0: d.ellipse([(x - a) * K, (y - b) * K, (x + a) * K, (y + b) * K], fill=mul(c, f))
    g((16, h), (19, 52), (24, 38), (40, 38), (44, 54), (48, h), f=.8); g((24, h), (25, 60), (31, 44), (38, 60), (38, h), f=1.16); g((14, 118), (18, 46), (26, 40), (24, 118), f=.96); L(d, tono(c, 1.24), 7, (39, 44), (60, 36)); E(61, 35, 3, 3, 1.3); L(d, tono(c, .92), 6, (22, 46), (18, 72)); E(31, 28, 7.4, 9, 1.2); g((21, 24), (24, 14), (39, 14), (42, 24), (31, 20), f=.9); E(26, 34, 3.6, 7, .8); R(d, 10, 121, 54, h, mul(c, .9)); return recorta(baja(im))


def grua(w=128, h=128):
    """una grua de contenedores del puerto, recortada, con sus luces"""
    im, d = lienzo(w, h); c = (208, 74, 58); l = lambda a, b, q=3.0, f=1.0: L(d, tono(c, f), q, a, b)
    for x in (34, 72): l((x, h), (x, 40), 4.4); l((x + 4, h), (x + 4, 40), 1.6, .6)
    l((34, 100), (72, 100), 3.4); l((34, 100), (72, 62), 2, .8); l((34, 62), (72, 62), 3); l((2, 44), (124, 44), 5); l((2, 40), (124, 40), 1.4, .7); l((52, 6), (34, 44), 3); l((52, 6), (72, 44), 3); l((52, 6), (6, 41), 1.4, 1.2); l((52, 6), (118, 41), 1.4, 1.2); R(d, 76, 34, 98, 50, (226, 222, 214, 255)); R(d, 20, 44, 28, 52, (232, 226, 200, 255)); [L(d, (60, 60, 66), 1.0, (x, 50), (x, 76)) for x in (22, 26)]; R(d, 16, 75, 32, 82, (62, 128, 190, 255))
    for x, y in ((52, 5), (3, 42), (123, 42), (34, 62), (72, 62), (48, 44), (98, 44)): d.ellipse([(x - 2.2) * K, (y - 2.2) * K, (x + 2.2) * K, (y + 2.2) * K], fill=(255, 238, 180, 255))
    return recorta(baja(im))


def contenedores(n=128):
    im, d = lienzo(n, n, (40, 40, 52, 255)); r = np.random.RandomState(217)
    for j in range(8):
        for i in range(-1, 4): x, y = i * 42.7 + (j % 2) * 9, j * 16; c = ((190, 66, 48), (54, 102, 160), (74, 130, 88), (208, 150, 56), (150, 154, 160), (120, 66, 60))[r.randint(6)]; R(d, x + .6, y + .6, x + 42, y + 15.4, mul(c, .8)); [R(d, u, y + 1.6, u + 1.4, y + 14.4, mul(c, .64)) for u in np.arange(x + 3, x + 40, 3)]
    a = baja(im); return a


def crucero(w=256, h=64):
    """un barco de pasajeros atracado, con las cubiertas encendidas"""
    im, d = lienzo(w, h); r = np.random.RandomState(218); b = (214, 220, 234); G(d, b, (6, 40), (250, 40), (240, h), (22, h)); G(d, (40, 60, 110), (14, 52), (246, 52), (240, h), (22, h)); y = 40
    for x0, x1 in ((14, 232), (20, 226), (28, 218), (38, 208), (52, 190)): y -= 6; R(d, x0, y, x1, y + 6, mul(b, .94)); R(d, x0, y, x1, y + 1, mul(b, 1.1)); [R(d, u, y + 2, u + 2.6, y + 4.8, (255, 216, 140, 255) if r.rand() < .8 else (70, 80, 110, 255)) for u in np.arange(x0 + 3, x1 - 4, 4.4)]
    G(d, (52, 92, 170), (160, y), (164, y - 9), (182, y - 9), (184, y)); G(d, mul(b, 1), (50, y), (56, y - 5), (72, y - 5), (76, y)); [R(d, u, 44.6, u + 2.4, 47, (255, 226, 160, 255)) for u in np.arange(20, 240, 6.0)]; L(d, b, 1.4, (100, y), (100, 1)); return recorta(baja(im))


# ---------------------------------------------------------------- el parque Guell, el Tibidabo y Montjuic
def trozos(n=64):
    """el mosaico de trozos de azulejo, de colores"""
    im, d = lienzo(n, n, (226, 222, 206, 255)); r = np.random.RandomState(219); P = [(i * 8 + r.uniform(-2.4, 2.4), j * 8 + r.uniform(-2.4, 2.4)) for j in range(8) for i in range(8)]; q = lambda i, j: (lambda p: (p[0] + n * (i == 8), p[1] + n * (j == 8)))(P[(j % 8) * 8 + i % 8])
    for j in range(8):
        for i in range(8): a = [q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1)]; c = np.mean(a, 0); G(d, mul(VIVO[r.randint(7)] if r.rand() < .74 else (248, 246, 236), r.uniform(.86, 1.06)), *[tuple(c + (np.array(v) - c) * .88) for v in a])
    return baja(im)


def gres(n=64):
    """la piedra parda sin labrar de los pabellones, con su cinta de mosaico"""
    c = (196, 148, 98); q = Relieve(n, n, c, semilla=220); r = q.r
    for _ in range(130): x, y = r.uniform(0, n, 2); q.E(x, y, r.uniform(2.4, 5), r.uniform(1.8, 3.6), tono(c, r.uniform(.78, 1.2)), r.uniform(3, 11))
    q.R(0, 0, n, 7, (240, 236, 224), 13); [q.R(x + .5, 1.4, x + 4.2, 5.8, VIVO[int(x // 5) % 5], 14) for x in np.arange(0, n, 5.3)]; return q.textura(suciedad=.12)


def dragon(w=128, h=64):
    """la salamandra de mosaico de la escalinata"""
    im, d = lienzo(w, h); r = np.random.RandomState(221); X = np.linspace(8, 122, 34); y = lambda x: 34 - 9 * np.sin((x - 8) / 114 * np.pi) + 6 * np.sin(x / 15); a = lambda x: np.interp(x, [8, 20, 34, 58, 84, 122], [4, 10, 7, 13, 9, 1.4]); [L(d, (60, 146, 190), 5.4, (x, y(x)), (x + s * 10, y(x) + 15), (x + s * 17, y(x) + 17)) for x, s in ((38, -1), (46, 1), (72, -1), (80, 1))]
    G(d, (70, 160, 200), *[(x, y(x) - a(x)) for x in X], *[(x, y(x) + a(x)) for x in X[::-1]])
    for _ in range(300): x = r.uniform(12, 116); v = r.uniform(-.82, .82); c = VIVO[(1, 2, 3, 4, 0)[int((x * .11 + v * 1.4) % 5)]]; d.ellipse([(x - 1.7) * K, (y(x) + a(x) * v - 1.4) * K, (x + 1.7) * K, (y(x) + a(x) * v + 1.4) * K], fill=mul(c, r.uniform(.85, 1.1)))
    d.ellipse([12 * K, 24 * K, 18 * K, 30 * K], fill=(250, 246, 220, 255)); d.ellipse([13.6 * K, 25.6 * K, 16.6 * K, 28.8 * K], fill=(20, 20, 30, 255)); return recorta(baja(im))


def noria(n=64):
    """la rueda del parque de atracciones, encendida"""
    im, d = lienzo(n, n); c = n / 2; [d.ellipse([(c - a) * K, (c - a) * K, (c + a) * K, (c + a) * K], outline=k + (255,), width=int(1.7 * K)) for a, k in ((27, (255, 214, 110)), (21, (240, 90, 120)))]
    for i, a in enumerate(np.arange(12) * np.pi / 6): x, y = c + 27 * np.cos(a), c + 27 * np.sin(a); L(d, (250, 226, 170), 1.1, (c, c), (x, y)); d.ellipse([(x - 3) * K, (y - 3) * K, (x + 3) * K, (y + 3) * K], fill=mul(VIVO[i % 5], 1.1))
    return recorta(baja(im))


def punxes(n=128):
    """la casa de las puntas: ladrillo visto, ventanas goticas en tribuna y tallas de piedra"""
    l, b = (196, 108, 74), (240, 218, 176); q = Relieve(n, n, l, semilla=222); hiladas(q, 0, 0, n, n, l); r = q.r
    for p in range(4):
        y = p * 32; q.R(0, y, n, y + 3, b, 12)
        for i in range(4): x = 16 + 32 * i; q.P([(x - 10, y + 29), (x - 10, y + 9), (x, y + 4), (x + 10, y + 9), (x + 10, y + 29)], b, 8); [q.R(x + a, y + 10, x + a + 5, y + 27, LUZ if r.rand() < .55 else OSC, -12) for a in (-8.4, -2.5, 3.4)]; q.R(x - 11, y + 26.6, x + 11, y + 30, tono(b, .96), 15); reja(q, x - 10, x + 10, y + 21, y + 27)
    return q.textura(suciedad=.08)


def venec(w=64, h=128):
    """las torres de la plaza: ladrillo con lesenas y saeteras y, arriba, la galeria blanca"""
    l, b = (204, 98, 64), (242, 226, 194); q = Relieve(w, h, l, semilla=223); hiladas(q, 0, 0, w, h, l); [q.R(x, 34, x + 7, h, tono(l, 1.12), 9) for x in (0, 18.8, 38, 57)]; [q.R(x - 1, y, x + 1, y + 7, (60, 40, 40), -10) for x in (13, 32, 51) for y in np.arange(46, 118, 18.0)]; q.R(0, 0, w, 34, b, 8); q.R(0, 0, w, 4, tono(b, 1.06), 16); q.R(0, 30, w, 35, tono(b, 1.06), 16)
    for x in (10.6, 32, 53.4): q.A(x, 14, 7, 7, (255, 200, 110), -14); q.R(x - 7, 14, x + 7, 29, (255, 200, 110), -14); q.R(x - .8, 8, x + .8, 29, b, 4)
    return q.textura(suciedad=.08)


def mnac(n=128):
    """el Palacio Nacional: el orden de columnas, los arcos y la balaustrada"""
    c = (238, 208, 156); q = Relieve(n, n, c, semilla=224); sillares(q, 0, 0, n, n, c, 14, 6, junta=.3, var=.04); q.R(0, 0, n, 6, tono(c, 1.1), 16); [q.R(x, 1.4, x + 1.6, 5, tono(c, .7), 4) for x in np.arange(1, n, 4.0)]; q.R(0, 14, n, 18, tono(c, 1.08), 13); q.R(0, 78, n, 83, tono(c, 1.08), 13)
    for i in range(4): cx = 16 + 32 * i; q.A(cx, 38, 8.6, 9, tono(c, 1.1), 7); q.R(cx - 8.6, 38, cx + 8.6, 78, tono(c, 1.1), 7); q.A(cx, 39, 6.4, 7, (92, 72, 66), -14); q.R(cx - 6.4, 39, cx + 6.4, 76, (92, 72, 66), -14); q.R(cx - 6.4, 58, cx + 6.4, 60, c, 0); q.R(cx - 6, 90, cx + 6, 118, tono(c, 1.1), 6); q.R(cx - 4, 92, cx + 4, 116, (86, 68, 62), -12); [tm.columna(q, x, 2.8, 22, 76, c, 11) for x in ((0, cx + 16) if i == 0 else (cx + 16,))]
    return q.textura(suciedad=.08)


def estadi(n=128):
    """el estadio Olimpico, por fuera: el muro liso con su zocalo, los huecos en hilera y la puerta de arcos"""
    c = (236, 200, 150); q = Relieve(n, n, c, semilla=225); q.R(0, 0, n, 7, tono(c, 1.1), 14); q.R(0, 92, n, n, tono(c, .86), 8); sillares(q, 0, 96, n, n, tono(c, .86), 16, 8, junta=.5)
    for i in range(4): x = 16 + 32 * i; q.R(x - 9, 16, x + 9, 34, tono(c, 1.06), 5); [q.R(x + a, 19, x + a + 4.4, 32, (255, 206, 126) if (i + a) % 2 else OSC, -12) for a in (-7, -1, 4)]; q.A(x, 56, 9, 9, tono(c, 1.08), 7); q.R(x - 9, 56, x + 9, 92, tono(c, 1.08), 7); q.A(x, 57, 6.6, 7, (120, 80, 56), -14); q.R(x - 6.6, 57, x + 6.6, 92, (120, 80, 56), -14); q.R(x + 14, 7, x + 18, 92, tono(c, 1.05), 10)
    return q.textura(suciedad=.08)


# ---------------------------------------------------------------- luces
def agua_luz(w=32, h=64):
    """un chorro de la fuente magica, iluminado desde abajo (translucido)"""
    y, x = np.mgrid[0:h, 0:w]; u = (x - w / 2 + .5) / (w / 2); v = 1 - y / (h - 1.0); r = np.random.RandomState(226); a = np.zeros((h, w, 4), np.uint8); an = .22 + .62 * np.sin(np.clip(v, 0, 1) * np.pi * .86) ** .8; f = np.clip(1 - (np.abs(u) / an) ** 2, 0, 1) * np.clip((1 - v) * 3.4, 0, 1); hilos = .74 + .26 * np.sin(u * 21 / an.clip(.2) + 5 * v) + r.normal(0, .06, (h, w))
    a[..., :3] = 255; a[..., 3] = np.clip(238 * f * hilos * (1 - .42 * v), 0, 255); return a


def haz(w=32, h=64):
    """un foco hacia el cielo"""
    y, x = np.mgrid[0:h, 0:w]; u = abs((x - w / 2 + .5) / (w / 2)); v = 1 - y / (h - 1.0); a = np.zeros((h, w, 4), np.uint8); a[..., :3] = (206, 220, 255); a[..., 3] = 120 * np.clip(1 - u / (.2 + .7 * v), 0, 1) * (1 - v) ** 1.2; return a


def charco(n=32):
    """la luz de una farola en el suelo"""
    y, x = np.mgrid[0:n, 0:n]; r = np.hypot(x - n / 2 + .5, y - n / 2 + .5) / (n / 2); a = np.zeros((n, n, 4), np.uint8); a[..., :3] = (255, 204, 128); a[..., 3] = 92 * np.clip(1 - r, 0, 1) ** 1.2; return a


def llama(w=32, h=64):
    """el fuego del pebetero"""
    im, d = lienzo(w, h); [G(d, c, (16 - a, h), (16 - a * 1.2, h - b * .4), (16 - a * .5, h - b * .72), (16 + a * .2, h - b), (16 + a * .5, h - b * .66), (16 + a * 1.2, h - b * .36), (16 + a, h)) for a, b, c in ((11, 60, (240, 96, 34)), (7.6, 44, (252, 168, 48)), (4.2, 28, (255, 238, 170)))]; return recorta(baja(im))


def manzanas(w=256, h=64):
    """la ciudad de detras: casas de distinta altura, con las azoteas y las ventanas encendidas"""
    im, d = lienzo(w, h); r = np.random.RandomState(229)
    for y0, dy, f in ((13, 8, .72), (27, 7, 1.0)):
        a = 0.0
        while a < w:
            an = min(r.uniform(17, 34), w - a); an = w - a if w - a - an < 12 else an; b = y0 + r.uniform(-dy, dy); c = np.array(((96, 74, 62), (84, 60, 56), (80, 74, 78), (104, 84, 66))[r.randint(4)]) * f * r.uniform(.85, 1.1); R(d, a, b, a + an, h, mul(c, 1)); R(d, a, b, a + an, b + 1.2, mul(c, 1.45)); R(d, a + an - 1, b, a + an, h, mul(c, .6))
            if r.rand() < .6: u = a + r.uniform(2, an - 7); R(d, u, b - 3, u + 5, b, mul(c, .9))
            for v in np.arange(b + 3.4, h - 2, 4.6):
                for u in np.arange(a + 2.4, a + an - 3, 4.4): R(d, u, v, u + 2, v + 2.7, mul(((255, 206, 116), (255, 230, 172), (244, 184, 92))[r.randint(3)], f ** .5) if r.rand() < .42 else mul(c, .5))
            a += an
    a = recorta(baja(im)); a[-3:, :, 3] = 255; return a


def alumbrada(a):
    """una fachada de noche, con el resplandor de las farolas de la calle"""
    a = a.astype(float); a[..., :3] *= np.array([1.85, 1.55, 1.12]); return np.clip(a, 0, 255).astype(np.uint8)


def platano():
    """el arbol de paseo de la ciudad, con la luz de las farolas en la copa"""
    return pl.copa(128, 128, [(64, 46, 0, 42, 36, 38), (34, 56, 8, 25, 25, 24), (94, 54, 8, 25, 26, 24), (48, 28, 10, 25, 20, 24), (82, 26, 8, 24, 20, 24), (64, 66, 20, 30, 20, 26)], ((26, 44, 24), (92, 116, 48), (196, 188, 96)), ramas=[([(64, 128), (64, 104), (58, 74)], 8, 5), ([(64, 104), (78, 74)], 5, 3)], tronco=(168, 150, 116), sem=227)


def todas():
    """{nombre: (funcion, lista 0 opaca / 1 recortada / 2 translucida)}; lo que comparte con las otras etapas sale de sus modulos"""
    O, V, A = td.todas(), tl.todas(), tv.todas(); v = (246, 240, 224); n = lambda f, s: (lambda: de_noche(f, s), 0); f_ = lambda f, s: (lambda: alumbrada(de_noche(f, s)), 0); T = {q: O[q] for q in ('cuneta', 'monteB', 'pino', 'canas', 'adelfas', 'cono', 'sillarejo', 'almenas', 'teja', 'cal', 'hormigon', 'asfalto', 'huertoN', 'huertoL', 'limonero', 'palmera', 'muroR', 'farola', 'cornisa', 'oro', 'torreB', 'cupula', 'espuma', 'arena', 'roca', 'velero', 'azul', 'explanada', 'baldosa', 'rio', 'tiendas', 'hotA', 'telon_sierra', 'telon_bcn', 'halo', 'castell', 'casas')}
    T['manzanas'] = manzanas, 1
    T.update({'mar': (td.al_anochecer(V['mar'][0], (.86, .52, .80)), 0), 'marL': (td.al_anochecer(V['marL'][0], (.70, .52, .82)), 0), 'naranjo': (platano, 1), 'cesped': A['cesped'],
              'enA': f_(lambda: m3.estuco((222, 192, 146), v, semilla=230, remates=('curvo', 'triangulo')), 241), 'enB': f_(lambda: m3.estuco((206, 150, 116), v, semilla=231, arco=True), 242), 'enC': f_(lambda: m3.estuco((232, 220, 196), (212, 188, 146), semilla=232, sillar=True), 243), 'vbE': f_(lambda: tm.pisos((186, 112, 78), (56, 116, 78), semilla=233), 244), 'vbG': n(lambda: m3.vidrio((104, 152, 184), (190, 198, 206), 8, 8, semilla=234), 245), 'gotA': f_(got, 246),
              'sagT': (campanar, 0), 'sagF': (templo, 0), 'sagN': (nave, 0), 'pinaculo': (pinaculo, 1), 'glories': (colores, 0), 'vela': (vela, 0), 'peix': (peix, 1), 'celosia': (celosia, 1), 'triomf': (triomf, 1), 'ladrillo': (lambda: tl_ladrillo((206, 92, 60)), 0), 'batllo': (batllo, 0), 'amatller': (amatller, 0), 'escalones': (escalones, 1), 'lomo': (lomo, 0), 'pedrera': (pedrera, 0),
              'catB': (catedral, 0), 'cimbB': (aguja, 1), 'musica': (musica, 0), 'boqueria': (boqueria, 1), 'colom': (colom, 1), 'bronceB': (lambda: mt.liso((132, 108, 76), 32, 32, 8), 0), 'blanco': (lambda: mt.liso((240, 238, 232), 32, 32, 4), 0), 'grua': (grua, 1), 'contenedores': (contenedores, 0), 'crucero': (crucero, 1),
              'trozos': (trozos, 0), 'gres': (gres, 0), 'dragonG': (dragon, 1), 'noria': (noria, 1), 'punxes': (punxes, 0), 'cosoV': (tv.coso, 0), 'venec': (venec, 0), 'mnac': (mnac, 0), 'estadi': (estadi, 0), 'agua_luz': (agua_luz, 2), 'haz': (haz, 2), 'charco': (charco, 2), 'llama': (llama, 1),
              'barA': (lambda: rotulos(('B-10 PORT', 'COLOM', 'LA RAMBLA', 'BARCELONETA')), 0), 'barB': (lambda: rotulos(('GLORIES', 'SAGR. FAMILIA', 'PG. DE GRACIA', 'PARK GUELL')), 0), 'barC': (lambda: rotulos(('TIBIDABO', 'PL. CATALUNYA', 'MONTJUIC', 'PL. ESPANYA')), 0)})
    return T


def tl_ladrillo(c, n=64): q = Relieve(n, n, c, semilla=228); hiladas(q, 0, 0, n, n, c); return q.textura(suciedad=.08)


if __name__ == '__main__':
    import sys
    tl.muestra(todas(), (set(td.todas()) | {'cesped'}) - {'naranjo', 'mar'}, sys.argv[1])
