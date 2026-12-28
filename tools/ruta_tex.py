"""ruta_tex.py: texturas propias de la RUTA ESPANOLA, dibujadas aqui (nada de fotos): los campos de La Mancha, los molinos, el
castillo, las casas encaladas, el toro, los arboles y la senalizacion de la autovia. RGBA con la fila 0 arriba, como las de madrid_tex.py."""
import numpy as np
from PIL import Image, ImageDraw
import madrid_tex as mt
from madrid_tex import R, K, baja, lienzo, mul
from madrid_tex2 import texto, rotulos, BLANCO, AZUL


# ---------------------------------------------------------------- suelo (se repiten sin costura)
def ruido(n, escalas, semilla):
    """ruido de -1 a 1 que casa por los bordes"""
    r = np.random.RandomState(semilla); o = np.zeros((n, n)); f = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None])
    for e, p in escalas:
        q = np.fft.ifft2(np.fft.fft2(r.normal(size=(n, n))) * np.exp(-(f * e) ** 2 * 8)).real; o += p * q / q.std()
    return np.clip(o / 2.2, -1, 1)


def suelo(c, n=128, semilla=1, fino=.10, gordo=.09, surcos=0, hondo=.16, c2=None, corte=.55):
    """tierra o cultivo: color, manchas y grano; surcos: cuantos por textura (a lo largo de v); c2: matas de otro color"""
    a, b = ruido(n, ((1.2, 1.0),), semilla), ruido(n, ((9, 1.0), (20, .8)), semilla + 1); f = 1 + fino * a + gordo * b
    if surcos: f += hondo * np.sin(np.arange(n) / n * 2 * np.pi * surcos)[None] * (1 + .3 * a)
    o = np.array(c, float)[None, None] * f[..., None]
    if c2 is not None: m = np.clip((ruido(n, ((2.6, 1.0),), semilla + 2) - corte + .35) * 1.7, 0, .75)[..., None]; o = o * (1 - m) + np.array(c2, float) * f[..., None] * m
    q = np.full((n, n, 4), 255, np.uint8); q[..., :3] = np.clip(o, 0, 255); return q


def filas(tierra, mata, n=128, k=4, ancho=.42, semilla=3, bolas=0):
    """cepas u olivos vistos desde arriba: k filas por textura; bolas: matas sueltas en cada fila"""
    q = suelo(tierra, n, semilla, surcos=k * 2, hondo=.07).astype(float); y, x = np.mgrid[0:n, 0:n] / n; g = ruido(n, ((1.6, 1.0),), semilla + 7)
    d = abs((x * k) % 1 - .5) * 2
    if bolas: d = np.hypot(d, abs((y * bolas + np.floor(x * k) * .5) % 1 - .5) * 2)
    m = np.clip((ancho + .16 * g - d) * 7, 0, 1); so = np.clip((ancho + .2 - np.roll(d, 3, 1)) * 5, 0, 1) * .32; q[..., :3] *= (1 - so * (1 - m))[..., None]
    q[..., :3] = q[..., :3] * (1 - m[..., None]) + np.array(mata, float) * (.86 + .3 * g - .25 * d)[..., None] * m[..., None]; return np.clip(q, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- plantas (recortadas)
def recorta(a, u=120): a[..., 3] = np.where(a[..., 3] > u, 255, 0); return a


def copa(w, h, motas, tronco=None, semilla=5):
    """arbol o mata de manchas: motas = [(x, y, radio, color)] de atras adelante"""
    im, d = lienzo(w, h); r = np.random.RandomState(semilla)
    if tronco:
        for p in tronco: d.line([(a * K, b * K) for a, b in p[0]], fill=p[2], width=int(p[1] * K), joint='curve')
    for x, y, q, c in motas:
        for _ in range(int(9 + q * 1.4)):
            a, m = r.uniform(0, 2 * np.pi), q * np.sqrt(r.rand()); u = x + m * np.cos(a); v = y + m * np.sin(a) * .85; l = max(1.1, q * r.uniform(.16, .36)); f = r.uniform(.72, 1.22) * (1.12 - .42 * (v - y + q) / (2 * q))
            d.ellipse([(u - l) * K, (v - l * .8) * K, (u + l) * K, (v + l * .8) * K], fill=tuple(int(np.clip(k * f, 0, 255)) for k in c) + (255,))
    return recorta(baja(im))


def olivo():
    v, o = (112, 124, 84), (78, 92, 58); return copa(64, 64, [(20, 27, 13, o), (44, 26, 14, o), (32, 18, 15, v), (17, 24, 10, v), (47, 23, 10, v), (32, 28, 13, v)], [([(32, 64), (29, 50), (20, 36)], 6, (92, 78, 62)), ([(33, 64), (35, 50), (44, 34)], 6, (78, 66, 52))], 4)


def encina():
    v, o = (74, 92, 48), (48, 62, 34); return copa(64, 64, [(32, 26, 23, o), (20, 24, 14, v), (44, 24, 14, v), (32, 15, 15, v), (32, 30, 14, v)], [([(32, 64), (32, 40)], 5, (70, 58, 46))], 9)


def chopo():
    v, o = (108, 136, 58), (70, 96, 42); return copa(32, 128, [(16, y, q, o) for y, q in ((96, 9), (76, 12), (54, 12), (34, 10), (18, 7))] + [(14, y, q, v) for y, q in ((88, 8), (66, 10), (44, 9), (26, 7), (12, 5))], [([(16, 128), (16, 40)], 3.4, (142, 134, 116))], 6)


def pino():
    v, o = (70, 100, 50), (44, 68, 36); return copa(64, 64, [(32, 20, 20, o), (15, 22, 11, o), (49, 22, 11, o), (32, 13, 15, v), (18, 18, 11, v), (46, 18, 11, v)], [([(32, 64), (31, 30)], 4.4, (120, 78, 54))], 8)


def cepas():
    """una hilera de vides de perfil (se repite a lo largo)"""
    r = np.random.RandomState(2); im, d = lienzo(128, 32)
    for x in range(8, 128, 16):
        d.line([(x * K, 32 * K), ((x + 1) * K, 14 * K)], fill=(74, 56, 40, 255), width=2 * K)
        for _ in range(26):
            u = x + r.normal(0, 4.6); v = 13 + r.normal(0, 4.4); l = r.uniform(1.6, 3.4); f = r.uniform(.7, 1.25)
            for g in (-128, 0, 128): d.ellipse([(u + g - l) * K, (v - l) * K, (u + g + l) * K, (v + l) * K], fill=tuple(int(k * f) for k in (92, 128, 42)) + (255,))
    return recorta(baja(im))


def girasoles():
    r = np.random.RandomState(3); im, d = lienzo(128, 64)
    for x in np.arange(0, 128, 2.2): R(d, x, 24 + r.uniform(0, 8), x + 1.5, 64, tuple(int(v * r.uniform(.7, 1.1)) for v in (78, 112, 40)) + (255,))
    for _ in range(80): x, y = r.uniform(0, 128), r.uniform(26, 62); d.ellipse([(x - 4) * K, (y - 2) * K, (x + 4) * K, (y + 2) * K], fill=tuple(int(v * r.uniform(.7, 1.15)) for v in (84, 122, 44)) + (255,))
    for _ in range(46):
        x, y, q = r.uniform(5, 123), r.uniform(6, 34), r.uniform(3.6, 5.4); d.ellipse([(x - q) * K, (y - q) * K, (x + q) * K, (y + q) * K], fill=(250, int(r.uniform(186, 212)), 24, 255)); q *= .46; d.ellipse([(x - q) * K, (y - q) * K, (x + q) * K, (y + q) * K], fill=(86, 52, 24, 255))
    return recorta(baja(im))


def adelfas():
    v = (72, 104, 52); a = copa(64, 32, [(x, 20, 9, v) for x in (6, 18, 30, 42, 56)], None, 5); r = np.random.RandomState(6); im = Image.fromarray(a).resize((64 * K, 32 * K)); d = ImageDraw.Draw(im)
    for _ in range(60): x, y = r.uniform(2, 62), r.uniform(9, 24); c = ((232, 96, 140), (246, 236, 238), (240, 140, 170))[r.randint(3)]; d.ellipse([(x - 1.3) * K, (y - 1.1) * K, (x + 1.3) * K, (y + 1.1) * K], fill=c + (255,))
    return recorta(baja(im))


# ---------------------------------------------------------------- construcciones
CAL = (240, 236, 226)


def molino():
    """el cuerpo de un molino, desplegado: cal con el zocalo anil, la puerta y los ventanucos de arriba"""
    im, d = lienzo(128, 128, CAL + (255,)); r = np.random.RandomState(4)
    for _ in range(170): x, y = r.uniform(0, 128), r.uniform(0, 112); R(d, x, y, x + r.uniform(3, 10), y + r.uniform(1, 3), mul(CAL, r.uniform(.93, 1.03)))
    R(d, 0, 112, 128, 128, (62, 98, 168, 255)); R(d, 0, 111, 128, 112.4, (44, 72, 130, 255)); R(d, 0, 0, 128, 3, mul(CAL, .72))
    for x in range(8, 128, 16): R(d, x - 2.4, 13, x + 2.4, 21, (52, 44, 40, 255)); R(d, x - 3.2, 21, x + 3.2, 22.4, mul(CAL, .78))
    R(d, 55, 83, 73, 128, mul(CAL, .72)); R(d, 57, 85, 71, 128, (86, 54, 34, 255)); [R(d, x, 85, x + .6, 128, (58, 36, 24, 255)) for x in (60, 64, 68)]; R(d, 60, 52, 68, 64, (52, 44, 40, 255)); R(d, 59, 64, 69, 65.6, mul(CAL, .76)); return baja(im, 3, 7)


def aspas():
    """las cuatro aspas en cruz: el madero, los travesanos y el lienzo recogido a un lado"""
    im, d = lienzo(128, 128); c = (74, 52, 38, 255)
    for q in range(4):
        a = np.radians(33 + 90 * q); u = np.array([np.cos(a), np.sin(a)]); n = np.array([-u[1], u[0]]); P = lambda r, s: tuple((np.array([64, 64]) + u * r + n * s) * K)
        d.polygon([P(16, 0), P(62, 0), P(62, 5.6), P(16, 5.6)], fill=(226, 216, 196, 255))
        for g in np.arange(16, 63, 5.7): d.line([P(g, -5), P(g, 12)], fill=c, width=int(1.1 * K))
        for s in (-5, 6, 12): d.line([P(16, s), P(62, s)], fill=c, width=int(1.1 * K))
        d.line([P(0, 0), P(63, 0)], fill=c, width=int(2.5 * K))
    d.ellipse([60 * K, 60 * K, 68 * K, 68 * K], fill=c); return recorta(baja(im), 105)


def cono():
    im, d = lienzo(64, 64, (66, 62, 64, 255)); r = np.random.RandomState(4)
    for y in range(0, 64, 5):
        for x in np.arange(0, 64, 4): R(d, x, y, x + 3.7, y + 4.6, mul((78, 72, 72), r.uniform(.78, 1.16)))
    return baja(im, 3, 5)


def sillarejo(c=(196, 170, 128), n=128):
    """muro de castillo: mampuestos desiguales con la junta hundida"""
    im, d = lienzo(n, n, mul(c, .66)); r = np.random.RandomState(21); y = 0
    while y < n:
        h = min(r.uniform(6, 10), n - y); h = n - y if n - y - h < 5 else h; x = -r.uniform(0, 9)
        while x < n - 1.5: w = r.uniform(8, 18); R(d, x + .5, y + .5, max(min(x + w, n) - .5, x + 1), y + h - .5, mul(np.array(c) + r.uniform(-9, 9), r.uniform(.84, 1.12))); x += w
        y += h
    return baja(im, 5, 6)


def almenas():
    im, d = lienzo(64, 32); c = (190, 164, 122)
    for x in (0, 32): R(d, x + 4, 4, x + 22, 32, mul(c, 1)); R(d, x + 4, 4, x + 22, 6, mul(c, 1.14)); R(d, x + 12, 13, x + 14, 24, mul(c, .4))
    R(d, 0, 23, 64, 32, mul(c, .9)); return recorta(baja(im, 5, 6))


def casas():
    """fachadas de pueblo manchego: cal, zocalo anil o almagre, rejas y puertas de madera"""
    im, d = lienzo(128, 64, CAL + (255,)); r = np.random.RandomState(9)
    for i, z in enumerate(((58, 96, 168), (150, 66, 44), (58, 96, 168))):
        x = i * 43; q = (CAL, (236, 222, 190), (246, 244, 238))[i]; R(d, x, 0, x + 43, 64, mul(q, 1)); R(d, x, 55, x + 43, 64, z + (255,)); R(d, x + 42.4, 0, x + 43, 64, mul(q, .7)); R(d, x, 0, x + 43, 2, mul(q, .74))
        for u, v in ((8, 11), (27, 11), (27, 36)): R(d, x + u - 1, v - 1, x + u + 10, v + 14, mul(q, .8)); R(d, x + u, v, x + u + 9, v + 13, (54, 58, 66, 255)); [R(d, x + u + g, v, x + u + g + .6, v + 13, (24, 24, 26, 255)) for g in (1.5, 4, 6.5)]
        R(d, x + 7, 33, x + 19, 64, mul(q, .78)); R(d, x + 8, 34, x + 18, 64, (104, 66, 40, 255)); R(d, x + 12.8, 34, x + 13.2, 64, (60, 38, 24, 255))
    return baja(im, 3, 11)


def teja(n=64):
    im, d = lienzo(n, n, (176, 98, 62, 255)); r = np.random.RandomState(5)
    for x in range(0, n, 8):
        for y in range(0, n, 8): f = r.uniform(.8, 1.15); R(d, x, y, x + 5, y + 7.4, mul((196, 116, 74), f)); R(d, x + 5, y, x + 8, y + 8, mul((120, 62, 42), f)); R(d, x, y + 7.2, x + 5, y + 8, mul((110, 58, 40), f))
    return baja(im, 4, 3)


def tinaja():
    """barro cocido, con las marcas del torno"""
    q = suelo((186, 112, 72), 64, 8, .06, .06).astype(float); q[..., :3] *= (1 + .07 * np.sin(np.arange(64) / 64 * 2 * np.pi * 8))[:, None, None]; return np.clip(q, 0, 255).astype(np.uint8)


def hormigon(): return suelo((190, 184, 172), 64, 12, .05, .05)


def pintado(txt, fondo, c, w=128, h=32, e=None, borde=None):
    im = Image.new('RGBA', (w * K, h * K), fondo + (255,)); d = ImageDraw.Draw(im)
    if borde: d.rectangle([K, K, (w - 1) * K, (h - 1) * K], outline=borde + (255,), width=2 * K)
    texto(d, txt, w / 2, h / 2, e or min((w - 10) / (len(txt) * 5.4), h / 9.5), c + (255,)); return baja(im)


def celosia():
    """la viga de un puente de hierro: cordones, montantes y aspas"""
    im, d = lienzo(64, 32); c = (72, 92, 84, 255); R(d, 0, 0, 64, 3.4, c); R(d, 0, 28.6, 64, 32, c)
    for x in (0, 32): R(d, x, 0, x + 2.6, 32, c); d.line([(x * K, 2 * K), ((x + 33) * K, 30 * K)], fill=c, width=int(2.4 * K)); d.line([(x * K, 30 * K), ((x + 33) * K, 2 * K)], fill=c, width=int(2.4 * K))
    return recorta(baja(im), 90)


def rio(n=64):
    q = suelo((92, 122, 104), n, 33, .05, .10).astype(float); g = ruido(n, ((3, 1.0),), 34); q[..., :3] += (np.clip(g - .45, 0, 1) * 150)[..., None]; return np.clip(q, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- siluetas
def toro():
    """un toro bravo de perfil, a la izquierda, dibujado aqui: silueta negra de chapa"""
    im = Image.new('RGBA', (128 * K, 128 * K), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = (16, 16, 18, 255)
    p = [(12, 47), (15, 41), (21, 37), (26, 33), (31, 26), (39, 22), (49, 23), (60, 31), (74, 35), (90, 34), (103, 34), (111, 38), (115, 45), (115, 56), (112, 66), (110, 74), (112, 83), (110, 92), (109, 108), (111, 114), (103, 114), (102, 107), (101, 93), (97, 84), (93, 94), (91, 108), (93, 114), (85, 114), (85, 106), (86, 91), (85, 78), (72, 76), (58, 78), (50, 80), (50, 92), (49, 108), (51, 114), (43, 114), (43, 106), (43, 91), (40, 83), (37, 94), (35, 108), (37, 114), (29, 114), (29, 106), (31, 91), (31, 80), (28, 70), (25, 61), (22, 57), (17, 56), (13, 53)]
    def suaviza(p, n=2):
        p = np.array(p, float)
        for _ in range(n): q = np.roll(p, -1, 0); p = np.stack([p * .75 + q * .25, p * .25 + q * .75], 1).reshape(-1, 2)
        return [tuple(v * K) for v in p]
    d.polygon(suaviza(p), fill=c)
    for q in ([(23, 38), (17, 36), (11, 31), (9, 23), (12, 30), (18, 33), (26, 34)], [(28, 33), (23, 29), (20, 22), (21, 13), (24, 22), (29, 27), (33, 28)]): d.polygon(suaviza(q, 1), fill=c)
    d.polygon(suaviza([(30, 36), (38, 33), (40, 37), (33, 40)], 1), fill=c); d.line([(v[0] * K, v[1] * K) for v in ((112, 39), (118, 46), (120, 60), (118, 74), (120, 84))], fill=c, width=int(2.6 * K), joint='curve'); d.ellipse([117 * K, 80 * K, 123 * K, 95 * K], fill=c)
    return recorta(baja(im), 110)


def quijote():
    """un caballero flaco con lanza y su escudero en burro: siluetas de hierro, dibujadas aqui"""
    im = Image.new('RGBA', (128 * K, 64 * K), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = (44, 34, 30, 255)
    L = lambda p, w: d.line([(a * K, b * K) for a, b in p], fill=c, width=int(w * K), joint='curve'); E = lambda x, y, a, b: d.ellipse([(x - a) * K, (y - b) * K, (x + a) * K, (y + b) * K], fill=c)
    E(36, 36, 13, 4.6); L([(26, 34), (17, 23)], 4.6); E(14.5, 22.5, 5, 2.2); L([(48, 34), (52, 40), (53, 48)], 1.6)                      # Rocinante
    for a, b, f in ((26, 24, 23), (29, 31, 30), (45, 43, 42), (47, 50, 49)): L([(a, 38), (b, 50), (f, 63)], 1.9)
    L([(37, 34), (36, 17)], 4.2); E(35.6, 11.5, 2.6, 3.4); d.polygon([(v[0] * K, v[1] * K) for v in ((30, 8.6), (41, 8.6), (38, 5.6), (33, 5.6))], fill=c); L([(34, 14), (32.4, 18)], 1.6); L([(37, 33), (33, 42), (34, 50)], 2.2); L([(36, 19), (31, 26), (28, 25)], 1.8); L([(22, 1), (32, 54)], 1.2); E(43, 24, 3.4, 5.2)
    E(92, 44, 12, 5.4); L([(82, 42), (75, 34)], 5); E(72.5, 34.5, 4.6, 2.4); L([(76, 32), (75, 25)], 1.8); L([(78, 32), (79, 26)], 1.8); L([(103, 42), (107, 52)], 1.4)      # y el rucio
    for a, b in ((84, 83), (88, 89), (97, 96), (101, 102)): L([(a, 47), (b, 63)], 2.3)
    E(92, 31, 6.4, 8); E(91.4, 20, 3.6, 3.8); d.polygon([(v[0] * K, v[1] * K) for v in ((84.5, 18.4), (98.5, 18.4), (95, 14), (88, 14))], fill=c); L([(92, 38), (86, 48)], 3.6); L([(89, 28), (83, 34)], 2.4)
    return recorta(baja(im), 90)


def helice():
    """el rotor de un aerogenerador"""
    im, d = lienzo(64, 64); c = (238, 240, 242, 255)
    for q in range(3):
        a = np.radians(-90 + 120 * q); u = np.array([np.cos(a), np.sin(a)]); n = np.array([-u[1], u[0]]); P = lambda r, s: tuple((np.array([32, 32]) + u * r + n * s) * K); d.polygon([P(0, -1.6), P(8, -2.9), P(31, -1.2), P(31, 1.2), P(8, 2.2), P(0, 1.6)], fill=c)
    d.ellipse([29.6 * K, 29.6 * K, 34.4 * K, 34.4 * K], fill=c); return recorta(baja(im), 80)


def ovejas():
    im, d = lienzo(128, 32); r = np.random.RandomState(6)
    for x in np.arange(9, 120, 10.5):
        y = 19 + r.uniform(-1, 1); f = r.uniform(.86, 1.02); g = 1 if r.rand() < .6 else -1; [R(d, x + u, y + 3, x + u + 1.2, 31.5, (70, 60, 52, 255)) for u in (-4, -2, 2.4, 4)]; d.ellipse([(x - 6.4) * K, (y - 5.4) * K, (x + 6.4) * K, (y + 5.4) * K], fill=tuple(int(v * f) for v in (228, 218, 196)) + (255,)); d.ellipse([(x + g * 7 - 2.3) * K, (y - 5.6) * K, (x + g * 7 + 2.3) * K, (y - .4) * K], fill=(96, 82, 70, 255))
    return recorta(baja(im))


def torreta():
    """apoyo de una linea electrica"""
    im, d = lienzo(32, 128); c = (112, 118, 122, 255); L = lambda *p: d.line([(a * K, b * K) for a, b in p], fill=c, width=int(1.3 * K))
    L((8, 128), (14, 40), (14, 2)); L((24, 128), (18, 40), (18, 2)); [L((3, y), (29, y)) for y in (12, 24, 36)]; [L((3, y), (14, y - 6)) for y in (12, 24, 36)]; [L((29, y), (18, y - 6)) for y in (12, 24, 36)]
    y = 128.0; k = 0
    while y > 42: a = (128 - y) / 88 * 6; b = (128 - y + 12) / 88 * 6; L((8 + a, y), (24 - b, y - 12)); L((24 - a, y), (8 + b, y - 12)); y -= 12
    return recorta(baja(im), 70)


def asfalto(n=256):
    """dos carriles (7,6 m) y 48 m de largo: asfalto gris calido, las roderas mas claras y pulidas, juntas, parches y marcas nitidas"""
    q = suelo((112, 108, 104), n, 41, .085, .05).astype(float); x = np.arange(n) / n; f = np.ones(n)
    for c in (.25, .75):
        for d in (-.115, .115): f += .10 * np.exp(-((x - c - d) / .045) ** 2)
        f -= .085 * np.exp(-((x - c) / .035) ** 2)
    q[..., :3] *= f[None, :, None]; im = Image.fromarray(np.clip(q, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); r = np.random.RandomState(42)
    for a, b, l in ((22, 150, 46),): d.rectangle([a, b, a + 80, b + l], fill=(101, 97, 94, 255))
    for _ in range(4):
        x, y = r.uniform(0, n), r.uniform(0, n); P = [(x, y)]
        for _ in range(7): x += r.uniform(-7, 7); y += r.uniform(6, 18); P.append((x, y))
        d.line(P, fill=(88, 85, 82, 255), width=1)
    for y in (18, 103, 188):
        for x in (0, 128, 256): d.rectangle([x - 4, y, x + 3, y + 38], fill=(244, 241, 230, 255))
    a = np.asarray(im).copy(); g = ruido(n, ((1.2, 1.0),), 44)[..., None]; a[..., :3] = np.clip(a[..., :3] * (1 + .05 * g), 0, 255); return a


def sierra(w=512, h=64, lomas=False):
    """el horizonte: dos lineas de cerros con bruma o (lomas) el campo con sus encinas, la mitad de abajo; por arriba, transparente"""
    r = np.random.RandomState(14); x = np.arange(w) / w * 2 * np.pi; o = np.zeros((h, w, 4)); y = np.arange(h)[:, None]
    def perfil(y0, L): return y0 - sum(a * np.sin(k * x + r.uniform(0, 6.28)) for k, a in L)
    capas = ((perfil(24, ((1, 7), (2, 5), (3, 3.4), (7, 1.4))), (150, 166, 186), .10), (perfil(36, ((2, 4.6), (3, 3), (5, 2), (11, .8))), (164, 162, 146), .12), (perfil(47, ((1, 2), (4, 1.6), (9, .8))), (212, 176, 96), .12))
    for p, c, f in capas[2:] if lomas else capas[:2]:
        m = y >= p[None]; g = 1 + f * np.clip((y - p[None]) / 26, 0, 1); o[m] = np.concatenate([np.array(c)[None, None] * g[..., None], np.full((h, w, 1), 255)], 2)[m]
    im = Image.fromarray(np.clip(o, 0, 255).astype(np.uint8)).resize((w * 2, h * 2)); d = ImageDraw.Draw(im)
    for _ in range(150 * lomas): u = r.uniform(0, w); v = r.uniform(49, 62); q = r.uniform(1.2, 2.6); f = r.uniform(.85, 1.15); [d.ellipse([(u + g - q) * 2, (v - q * .8) * 2, (u + g + q) * 2, (v + q * .8) * 2], fill=tuple(int(k * f) for k in (112, 120, 84)) + (255,)) for g in (-w, 0, w)]
    return recorta(np.asarray(im.resize((w, h), Image.LANCZOS)).copy()[h // 2 * lomas:])


def tarjeta(w=256, h=256):
    """la tarjeta de la ruta en el menu: la carretera, un molino, el toro y las siete etapas"""
    im = Image.new('RGBA', (w * K, h * K)); d = ImageDraw.Draw(im)
    for y in range(h): f = min(1, y / 150); d.rectangle([0, y * K, w * K, (y + 1) * K], fill=tuple(int(a * (1 - f) + b * f) for a, b in zip((38, 104, 190), (250, 214, 150))) + (255,))
    d.ellipse([168 * K, 60 * K, 216 * K, 108 * K], fill=(255, 238, 180, 255)); xs = range(-10, 270, 10)
    for c, y0, a, k in (((150, 158, 170), 138, 9, .031), ((206, 168, 92), 150, 6, .05), ((222, 188, 104), 164, 4, .04)): d.polygon([(0, h * K)] + [(x * K, (y0 - a * np.sin(x * k + y0)) * K) for x in xs] + [(w * K, h * K)], fill=c + (255,))
    d.polygon([(v[0] * K, v[1] * K) for v in ((132, 166), (138, 166), (210, 256), (58, 256))], fill=(70, 72, 78, 255)); [d.polygon([(v[0] * K, v[1] * K) for v in ((135 - b, y), (135 + b, y), (135 + b * 1.5, y + l), (135 - b * 1.5, y + l))], fill=(246, 244, 236, 255)) for y, l, b in ((172, 5, .5), (184, 9, .9), (202, 15, 1.5), (228, 24, 2.4))]
    P = lambda *p: [(a * K, b * K) for a, b in p]; d.polygon(P((44, 98), (76, 98), (80, 172), (40, 172)), fill=(246, 242, 232, 255)); d.polygon(P((66, 98), (76, 98), (80, 172), (68, 172)), fill=(214, 208, 198, 255)); d.polygon(P((40, 162), (80, 162), (80, 172), (40, 172)), fill=(62, 98, 168, 255)); d.polygon(P((38, 99), (60, 72), (82, 99)), fill=(66, 60, 64, 255)); d.rectangle([55 * K, 146 * K, 65 * K, 172 * K], fill=(92, 58, 36, 255))
    a = Image.fromarray(aspas()).resize((104 * K, 104 * K), Image.LANCZOS); im.alpha_composite(a, (8 * K, 40 * K)); b = Image.fromarray(toro()).resize((58 * K, 58 * K), Image.LANCZOS); im.alpha_composite(b, (188 * K, 108 * K)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w * K, 34 * K], fill=(178, 22, 30, 255)); d.rectangle([0, 34 * K, w * K, 38 * K], fill=(250, 200, 40, 255)); texto(d, 'RUTA ESPAÑOLA'.replace('Ñ', 'N'), 128, 18, 3.1, BLANCO, 1.15); n = 128 + ((13 * 5.4 - 1.4) * -3.1) / 2 + 9 * 5.4 * 3.1; d.line([((n + 1) * K, 5 * K), ((n + 5) * K, 3.6 * K), ((n + 8) * K, 5.4 * K), ((n + 12) * K, 4 * K)], fill=BLANCO, width=2 * K, joint='curve'); return baja(im)


def todas():
    """{nombre: (funcion, lista 0 opaca / 1 recortada)}"""
    return {'cereal': (lambda: suelo((238, 190, 78), semilla=1, fino=.15, gordo=.10, surcos=8, hondo=.12, c2=(204, 146, 48), corte=.5), 0), 'rastrojo': (lambda: suelo((224, 184, 98), semilla=4, fino=.16, surcos=12, hondo=.16, c2=(178, 142, 70)), 0), 'arado': (lambda: suelo((178, 92, 54), semilla=7, fino=.16, surcos=10, hondo=.30, c2=(140, 70, 44), corte=.6), 0),
            'barbecho': (lambda: suelo((204, 142, 84), semilla=10, fino=.16, gordo=.12, c2=(140, 136, 58)), 0), 'verde': (lambda: suelo((116, 152, 48), semilla=13, fino=.16, surcos=10, hondo=.14, c2=(86, 122, 38), corte=.6), 0), 'cuneta': (lambda: suelo((206, 166, 96), semilla=16, fino=.17, gordo=.11, c2=(122, 132, 52), corte=.32), 0), 'monteB': (lambda: suelo((190, 146, 86), semilla=19, fino=.17, gordo=.12, c2=(104, 116, 52), corte=.28), 0),
            'vina': (lambda: filas((198, 108, 62), (82, 130, 34)), 0), 'olivar': (lambda: filas((206, 132, 76), (88, 108, 56), k=2, bolas=2, ancho=.5, semilla=5), 0), 'girasol': (lambda: filas((142, 140, 48), (244, 196, 34), k=8, ancho=.7, semilla=8), 0), 'rio': (rio, 0),
            'olivo': (olivo, 1), 'encina': (encina, 1), 'chopo': (chopo, 1), 'pino': (pino, 1), 'cepas': (cepas, 1), 'girasoles': (girasoles, 1), 'adelfas': (adelfas, 1),
            'molino': (molino, 0), 'aspas': (aspas, 1), 'cono': (cono, 0), 'sillarejo': (sillarejo, 0), 'almenas': (almenas, 1), 'casas': (casas, 0), 'teja': (teja, 0), 'cal': (lambda: mt.liso(CAL, 32, 32, 4), 0), 'tinaja': (tinaja, 0), 'hormigon': (hormigon, 0), 'celosia': (celosia, 1),
            'toro': (toro, 1), 'quijote': (quijote, 1), 'helice': (helice, 1), 'ovejas': (ovejas, 1), 'torreta': (torreta, 1), 'telon_sierra': (sierra, 1), 'asfalto': (asfalto, 0), 'telon_lomas': (lambda: sierra(lomas=True), 1),
            'rutaA': (lambda: rotulos(('A-3 VALENCIA', 'TARANCON', 'HONRUBIA', 'A-31 MURCIA')), 0), 'rutaB': (lambda: rotulos(('ALBACETE', 'MURCIA', 'VALENCIA', 'A-3')), 0), 'rutaC': (lambda: rotulos(('RIO TAJO', 'CASTILLO', 'MOLINOS', 'SERVICIO'), (112, 62, 34, 255), flecha=False), 0),
            'gasolina': (lambda: pintado('ARKRETRO OIL', (206, 26, 34), (250, 246, 236)), 0), 'venta': (lambda: pintado('VENTA RETROCARS', CAL, (150, 40, 34), borde=(58, 96, 168)), 0), 'bodega': (lambda: pintado('BODEGA', CAL, (112, 26, 44)), 0), 'tunelA': (lambda: pintado('A-3 LA MANCHA', AZUL[:3], BLANCO[:3], borde=BLANCO[:3]), 0)}


if __name__ == '__main__':
    import sys
    L = [(k, f()) for k, (f, _l) in todas().items()] + [('tarjeta', tarjeta())]; h = Image.new('RGB', (9 * 150, 150 * (len(L) // 9 + 1)), (110, 150, 200)); d = ImageDraw.Draw(h)
    for i, (k, a) in enumerate(L):
        im = Image.fromarray(a); f = min(142 / im.width, 128 / im.height); im = im.resize((int(im.width * f), int(im.height * f))); x, y = i % 9 * 150, i // 9 * 150; h.paste(im, (x, y), im); d.text((x + 2, y + 132), k, fill=(255, 255, 0))
    h.save(sys.argv[1])
