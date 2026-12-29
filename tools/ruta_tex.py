"""ruta_tex.py: texturas propias de la RUTA ESPANOLA, dibujadas aqui (nada de fotos): los campos de La Mancha, los molinos, el
castillo, las casas encaladas, el toro, los arboles y la senalizacion de la autovia. RGBA con la fila 0 arriba, como las de madrid_tex.py."""
import numpy as np
from PIL import Image, ImageDraw
import madrid_tex as mt
import ruta_planta as pl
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


CITRICO, VID, OLIVAR, HIERBA, SECA = pl.CITRICO, ((40, 66, 20), (98, 142, 42), (184, 204, 92)), ((58, 70, 46), (122, 136, 92), (200, 208, 160)), ((74, 92, 32), (134, 150, 60), (204, 204, 112)), ((128, 104, 48), (190, 162, 84), (238, 216, 140))


def filas(tierra, mata, n=128, k=4, ancho=.42, semilla=3, bolas=0):
    """cepas u olivos vistos desde arriba: k filas por textura; bolas: matas sueltas en cada fila"""
    q = suelo(tierra, n, semilla, surcos=k * 2, hondo=.07).astype(float); y, x = np.mgrid[0:n, 0:n] / n; g = ruido(n, ((1.6, 1.0),), semilla + 7)
    d = abs((x * k) % 1 - .5) * 2
    if bolas: d = np.hypot(d, abs((y * bolas + np.floor(x * k) * .5) % 1 - .5) * 2)
    m = np.clip((ancho + .16 * g - d) * 7, 0, 1); so = np.clip((ancho + .2 - np.roll(d, 3, 1)) * 5, 0, 1) * .32; q[..., :3] *= (1 - so * (1 - m))[..., None]
    q[..., :3] = q[..., :3] * (1 - m[..., None]) + np.array(mata, float) * (.86 + .3 * g - .25 * d)[..., None] * m[..., None]; return np.clip(q, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- plantas (recortadas)
def recorta(a, u=120): a[..., 3] = np.where(a[..., 3] > u, 255, 0); return a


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


TUNELES = ('tunelA', 'tunelM', 'tunelL', 'tunelV', 'tunelC', 'tunelB')                                 # el cartel de la union que sale de la etapa k: adonde lleva (el primero, sobre la boca del tunel; los demas, en su portico)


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


def arcen(w=128, h=64):
    """(Rev 2.15.95) el arcen: 12 m a lo largo y 4,5 m a lo ancho, con el carril arriba: la linea blanca seguida, los resaltos, asfalto mas
    oscuro y menos pisado que el de los carriles y, en el borde, gravilla y polvo"""
    q = suelo((98, 95, 94), w, 47, .075, .05)[:h].astype(float); y = (np.arange(h) + .5) / h * 4.5; r = np.random.RandomState(48); q[..., :3] *= (1 - .07 * np.exp(-((y - 2.6) / .9) ** 2))[:, None, None]
    for k in range(20): x = int(k * w / 20); q[7:12, x:x + 3, :3] *= .74; q[7:12, x + 3, :3] *= 1.12      # (cada 60 cm)
    g = np.clip((y - 3.75) / .75, 0, 1)[:, None] * (.55 + .45 * r.rand(h, w)); q[..., :3] = q[..., :3] * (1 - g[..., None]) + np.array([150, 138, 116]) * g[..., None]
    q[1:5, :, :3] = np.array([240, 237, 226]) * (.94 + .06 * r.rand(4, w))[..., None]; q[..., 3] = 255; return np.clip(q, 0, 255).astype(np.uint8)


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


def tarjeta(w=256, h=256, banda=True):
    """la tarjeta de la GUIA BLOSTEMPSA en el menu: el toro en su loma, al atardecer, la carretera y una fallera de carton, con sus llamas (todo
    dibujado aqui). banda: el rotulo de arriba. Con las imagenes del autor (mascleta.py), su toro tal cual"""
    import mascleta
    a = mascleta.imagen('toro.png')
    if a is not None: assert a.shape == (h, w, 4); return a
    import ruta_tex_va as va
    im = Image.new('RGBA', (w * K, h * K)); d = ImageDraw.Draw(im); P = lambda *p: [(a * K, b * K) for a, b in p]; xs = range(-10, 270, 6); c0, c1, c2 = (92, 44, 118), (240, 108, 66), (255, 214, 120)
    for y in range(h): f = np.clip((y - 36) / 130, 0, 1); a, b, g = (c0, c1, f * 2) if f < .5 else (c1, c2, f * 2 - 1); d.rectangle([0, y * K, w * K, (y + 1) * K], fill=tuple(int(q * (1 - g) + r * g) for q, r in zip(a, b)) + (255,))
    d.ellipse([22 * K, 58 * K, 122 * K, 158 * K], fill=(255, 226, 140, 255)); d.ellipse([28 * K, 64 * K, 116 * K, 152 * K], fill=(255, 242, 186, 255))
    d.polygon(P((-9, 256), *[(x, 158 - 7 * np.sin(x * .045)) for x in xs], (270, 256)), fill=(150, 84, 96, 255)); d.polygon(P((-9, 256), *[(x, 150 + 34 * (max(x - 60, 0) / 196) ** 1.3) for x in xs], (270, 256)), fill=(122, 74, 44, 255))
    d.polygon(P((-9, 256), *[(x, 186 - 5 * np.sin(x * .03)) for x in xs], (270, 256)), fill=(214, 158, 70, 255)); d.polygon(P((150, 181), (156, 181), (176, 256), (62, 256)), fill=(66, 66, 74, 255)); [d.polygon(P((a - q, y), (a + q, y), (b + q * 1.6, y + l), (b - q * 1.6, y + l)), fill=(248, 244, 232, 255)) for y, l, q, a, b in ((187, 6, .5, 150, 147), (199, 11, .9, 144, 139), (217, 20, 1.6, 135, 127))]
    b = Image.fromarray(toro()); b = b.resize((136 * K, 136 * K), Image.LANCZOS); im.alpha_composite(b, (10 * K, 39 * K)); d = ImageDraw.Draw(im)
    for x, a, l, c in ((184, 11, 34, (214, 44, 40)), (240, 11, 38, (214, 44, 40)), (196, 10, 26, (246, 170, 44)), (228, 10, 28, (246, 170, 44))): d.polygon(P((x - a, 238), (x - a * .7, 238 - l * .5), (x - a * .1, 238 - l), (x + a * .2, 238 - l * .62), (x + a * .7, 238 - l * .8), (x + a, 238)), fill=c + (255,))
    d.rectangle([170 * K, 236 * K, 254 * K, 256 * K], fill=(246, 240, 222, 255)); d.rectangle([170 * K, 236 * K, 254 * K, 239 * K], fill=(232, 184, 60, 255)); [d.ellipse([(x - 4) * K, 243 * K, (x + 4) * K, 251 * K], fill=c) for x, c in zip(range(178, 254, 11), ((44, 84, 176, 255), (236, 122, 40, 255)) * 4)]
    q = Image.fromarray(va.ninot(1)); q = q.resize((86 * K, 172 * K), Image.LANCZOS); im.alpha_composite(q, (169 * K, 66 * K)); d = ImageDraw.Draw(im)
    if banda: d.rectangle([0, 0, w * K, 34 * K], fill=(178, 22, 30, 255)); d.rectangle([0, 34 * K, w * K, 38 * K], fill=(250, 200, 40, 255)); texto(d, 'GUIA BLOSTEMPSA', 128, 19, 3.0, BLANCO, 1.15); x = 128 - (15 * 5.4 - 1.4) * 1.5 + 2 * 5.4 * 3 + 2 * 3; d.line(P((x - 1, 7), (x + 4, 3.4)), fill=BLANCO, width=int(2.4 * K))
    return baja(im)


def todas():
    """{nombre: (funcion, lista 0 opaca / 1 recortada)}"""
    return {'cereal': (lambda: suelo((238, 190, 78), semilla=1, fino=.15, gordo=.10, surcos=8, hondo=.12, c2=(204, 146, 48), corte=.5), 0), 'rastrojo': (lambda: suelo((224, 184, 98), semilla=4, fino=.16, surcos=12, hondo=.16, c2=(178, 142, 70)), 0), 'arado': (lambda: suelo((178, 92, 54), semilla=7, fino=.16, surcos=10, hondo=.30, c2=(140, 70, 44), corte=.6), 0),
            'barbecho': (lambda: suelo((204, 142, 84), semilla=10, fino=.16, gordo=.12, c2=(140, 136, 58)), 0), 'verde': (lambda: pl.hierba(suelo((104, 136, 46), semilla=13, fino=.12, surcos=10, hondo=.12), ((56, 88, 26), (114, 156, 50), (182, 208, 94)), 1500, 13, 4.6, .2), 0), 'cuneta': (lambda: pl.hierba(pl.hierba(suelo((202, 160, 94), semilla=16, fino=.15, gordo=.10), SECA, 420, 16, 4.6), HIERBA, 460, 17, 5.2), 0), 'monteB': (lambda: pl.hierba(pl.hierba(suelo((186, 142, 86), semilla=19, fino=.17, gordo=.12), SECA, 260, 19, 4.2), ((50, 66, 34), (102, 116, 56), (164, 168, 92)), 400, 20, 5.6), 0),
            'vina': (lambda: pl.plantel(suelo((198, 108, 62), surcos=8, hondo=.07), VID, pl.rejilla(4, 7, tres=False, mueve=1.2), 9.6, hojas=95, ho=(5.4, 4.2)), 0), 'olivar': (lambda: pl.plantel(suelo((206, 132, 76), semilla=5, surcos=4, hondo=.07), OLIVAR, pl.rejilla(2, 2), 17.5, hojas=330, ho=(6, 2)), 0), 'girasol': (lambda: pl.plantel(suelo((104, 120, 44), semilla=8, surcos=8, hondo=.16), ((196, 128, 14), (248, 190, 26), (255, 226, 92)), pl.rejilla(8, 9, mueve=.8), 6.2, hojas=26, ho=(5, 2.6), centro=(82, 50, 24)), 0), 'rio': (rio, 0),
            **{q: (getattr(pl, q), 1) for q in ('olivo', 'encina', 'chopo', 'pino', 'cepas', 'girasoles', 'adelfas')},
            'molino': (molino, 0), 'aspas': (aspas, 1), 'cono': (cono, 0), 'sillarejo': (sillarejo, 0), 'almenas': (almenas, 1), 'casas': (casas, 0), 'teja': (teja, 0), 'cal': (lambda: mt.liso(CAL, 32, 32, 4), 0), 'tinaja': (tinaja, 0), 'hormigon': (hormigon, 0), 'celosia': (celosia, 1),
            'toro': (toro, 1), 'quijote': (quijote, 1), 'helice': (helice, 1), 'ovejas': (ovejas, 1), 'torreta': (torreta, 1), 'telon_sierra': (sierra, 1), 'asfalto': (asfalto, 0), 'telon_lomas': (lambda: sierra(lomas=True), 1),
            'rutaA': (lambda: rotulos(('A-3 VALENCIA', 'TARANCON', 'HONRUBIA', 'A-31 MURCIA')), 0), 'rutaB': (lambda: rotulos(('ALBACETE', 'MURCIA', 'VALENCIA', 'A-3')), 0), 'rutaC': (lambda: rotulos(('RIO TAJO', 'CASTILLO', 'MOLINOS', 'SERVICIO'), (112, 62, 34, 255), flecha=False), 0),
            'gasolina': (lambda: pintado('ARKRETRO OIL', (206, 26, 34), (250, 246, 236)), 0), 'venta': (lambda: pintado('VENTA RETROCARS', CAL, (150, 40, 34), borde=(58, 96, 168)), 0), 'bodega': (lambda: pintado('BODEGA', CAL, (112, 26, 44)), 0), 'tunelA': (lambda: pintado('A-3 LA MANCHA', AZUL[:3], BLANCO[:3], borde=BLANCO[:3]), 0), 'tunelM': (lambda: pintado('A-30 MURCIA', AZUL[:3], BLANCO[:3], borde=BLANCO[:3]), 0),
            'tunelL': (lambda: pintado('A-7 ALICANTE', AZUL[:3], BLANCO[:3], borde=BLANCO[:3]), 0), 'tunelV': (lambda: pintado('V-31 VALENCIA', AZUL[:3], BLANCO[:3], borde=BLANCO[:3]), 0), 'tunelC': (lambda: pintado('V-21 BARCELONA', AZUL[:3], BLANCO[:3], borde=BLANCO[:3]), 0), 'tunelB': (lambda: pintado('C-31 BARCELONA', AZUL[:3], BLANCO[:3], borde=BLANCO[:3]), 0)}


if __name__ == '__main__':
    import sys
    L = [(k, f()) for k, (f, _l) in todas().items()] + [('tarjeta', tarjeta())]; h = Image.new('RGB', (9 * 150, 150 * (len(L) // 9 + 1)), (110, 150, 200)); d = ImageDraw.Draw(h)
    for i, (k, a) in enumerate(L):
        im = Image.fromarray(a); f = min(142 / im.width, 128 / im.height); im = im.resize((int(im.width * f), int(im.height * f))); x, y = i % 9 * 150, i // 9 * 150; h.paste(im, (x, y), im); d.text((x + 2, y + 132), k, fill=(255, 255, 0))
    h.save(sys.argv[1])
