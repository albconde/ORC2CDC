"""ruta_tex_mu.py: texturas propias de MURCIA (RUTA ESPANOLA, ruta_murcia.py), dibujadas aqui, sin fotos: la catedral, el palacio, el
ayuntamiento, el teatro, la plaza de toros, el puente, las fachadas, la huerta y las palmeras. RGBA con la fila 0 arriba, como ruta_tex.py;
las fachadas, con el relieve de madrid_tex3.py."""
import numpy as np
from PIL import Image, ImageDraw
import madrid_tex as mt, madrid_tex3 as m3
from madrid_tex import R, K, baja, lienzo, mul
from madrid_tex2 import rotulos
from madrid_tex3 import Relieve, tono, sillares, balcon, hiladas, reja, S
from ruta_tex import suelo, recorta, pintado, ruido, CITRICO
import ruta_tex, ruta_planta as pl

ORO = (224, 196, 144)                                           # la piedra de la catedral, al sol


# ---------------------------------------------------------------- la huerta
def huerto(fruta, semilla):
    """las copas de los frutales vistas desde arriba, con su fruta, en su marco de plantacion"""
    return pl.plantel(suelo((172, 112, 70), semilla=semilla, surcos=4, hondo=.07), CITRICO, pl.rejilla(2, 2, mueve=1.5, sem=semilla), 21, hojas=420, ho=(6, 3), sem=semilla, fruta=fruta, nf=26, rf=1.7)


def bancal(P, semilla=3, r=8.4, P2=None):
    """hortalizas en ocho hileras; de lejos se tienen que ver las lineas: P2, la variedad de tres de ellas (o nada: el paso, de tierra)"""
    t = suelo((150, 96, 60), semilla=semilla, surcos=8, hondo=.20); o = pl.rejilla(8, 9, tres=False, mueve=.7, sem=semilla); b = [q for q in o if q[0] < 80 or P2 is None and q[0] < 104]; k = dict(hojas=34, ho=(6.4, 4.4), sem=semilla)
    t = pl.plantel(t, P, b, r, **k); return t if P2 is None else pl.plantel(t, P2, [q for q in o if q[0] >= 80], r, **k)


def paja(n=64):
    """la cubierta de una barraca: manojos de mantos, en hiladas"""
    im, d = lienzo(n, n, (150, 116, 66, 255)); r = np.random.RandomState(8)
    for y in range(0, n, 16):
        R(d, 0, y, n, y + 3, (96, 70, 40, 255))
        for _ in range(150): x = r.uniform(0, n); d.line([(x * K, (y + 1) * K), ((x + r.normal(0, .8)) * K, (y + 16) * K)], fill=mul((186, 150, 90), r.uniform(.7, 1.2)), width=int(.8 * K))
    return baja(im, 4, 3)


def barraca():
    """el hastial de una barraca, desplegado en un triangulo: la cal, la puerta, el ventanuco y la parra pintada"""
    c = (244, 240, 228); im, d = lienzo(64, 64, c + (255,)); r = np.random.RandomState(4)
    for _ in range(90): x, y = r.uniform(0, 64), r.uniform(0, 60); R(d, x, y, x + r.uniform(2, 7), y + r.uniform(1, 2.4), mul(c, r.uniform(.93, 1.02)))
    R(d, 0, 57, 64, 64, (96, 128, 168, 255)); R(d, 23, 32, 41, 64, mul(c, .72)); R(d, 24.4, 33.4, 39.6, 64, (74, 104, 74, 255)); [R(d, x, 33.4, x + .7, 64, (48, 70, 50, 255)) for x in (28, 32, 36)]; R(d, 24.4, 47, 39.6, 48, (48, 70, 50, 255))
    R(d, 28, 16, 36, 24, mul(c, .72)); R(d, 29, 17, 35, 23, (56, 60, 66, 255)); R(d, 46, 42, 54, 52, mul(c, .72)); R(d, 47, 43, 53, 51, (56, 60, 66, 255)); return baja(im, 3, 6)


def pena(n=128):
    """la pena de Monteagudo: caliza parda y agrietada, con matas"""
    q = suelo((186, 150, 108), n, 51, .16, .20).astype(float); g = ruido(n, ((2.2, 1.0), (7, 1.0)), 52); y, x = np.mgrid[0:n, 0:n]; v = np.sin((x + 9 * g) / n * 2 * np.pi * 6) * .5 + .5; q[..., :3] *= (1 - .30 * v ** 3 - .16 * np.clip(g, 0, 1))[..., None]
    m = np.clip((ruido(n, ((3, 1.0),), 53) - .5) * 4, 0, .8)[..., None]; q[..., :3] = q[..., :3] * (1 - m) + np.array([112, 118, 66]) * m; return np.clip(q, 0, 255).astype(np.uint8)


def cristo(w=64, h=128):
    """la estatua de lo alto de Monteagudo: una figura con tunica y los brazos abiertos hacia abajo, en piedra clara"""
    im, d = lienzo(w, h); c = (236, 230, 216); P = lambda f, *p: d.polygon([(a * K, b * K) for a, b in p], fill=mul(c, f))
    P(.92, (20, 122), (23, 60), (24, 34), (40, 34), (41, 60), (44, 122)); P(1.02, (24, 122), (27, 58), (28, 34), (34, 34), (34, 122)); P(.74, (38, 120), (36, 62), (39, 36), (41, 60), (44, 122))
    for sg in (-1, 1): X = lambda x: 32 + sg * x; P(.98 if sg < 0 else .82, (X(6), 33), (X(9), 34), (X(21), 56), (X(24), 66), (X(19), 68), (X(8), 50)); d.ellipse([(X(22.5) - 2.4) * K, 65 * K, (X(22.5) + 2.4) * K, 71 * K], fill=mul(c, .96))
    d.ellipse([27 * K, 19 * K, 37 * K, 33 * K], fill=mul(c, .84)); d.ellipse([28 * K, 20 * K, 35.4 * K, 32 * K], fill=mul(c, 1.03)); [d.line([(x * K, 60 * K), ((x + (x - 32) * .22) * K, 120 * K)], fill=mul(c, .72), width=int(.8 * K)) for x in (27, 31, 35, 38)]
    P(.86, (12, 128), (14, 119), (50, 119), (52, 128)); return recorta(baja(im))


def sierra(w=512, h=64):
    """las sierras de Murcia: dos lineas de monte pelado, pardas y malvas, con la umbria marcada"""
    r = np.random.RandomState(25); x = np.arange(w) / w * 2 * np.pi; o = np.zeros((h, w, 4)); y = np.arange(h)[:, None]
    def perfil(y0, L): v = y0 - sum(a * np.sin(k * x + r.uniform(0, 6.28)) for k, a in L); return v
    for p, c, f in ((perfil(22, ((1, 6), (3, 5), (5, 3), (9, 2), (17, 1))), (170, 158, 178), .16), (perfil(38, ((2, 6), (3, 4), (7, 2.6), (13, 1.4))), (196, 156, 122), .22)):
        d = np.gradient(p); m = y >= p[None]; g = (1 + f * np.clip((y - p[None]) / 26, 0, 1)) * (1 + np.clip(d[None] * .20 * np.exp(-(y - p[None]) / 14), -.16, .12) + .05 * np.sin(x * 9 + y * .35 + 2 * np.sin(x * 4)) * np.sin(y * .5 + x * 5)); o[m] = np.concatenate([np.array(c)[None, None] * g[..., None], np.full((h, w, 1), 255)], 2)[m]
    return recorta(np.clip(o, 0, 255).astype(np.uint8))


def telon(ciudad, w=512, h=64):
    """el fondo: (ciudad) terrazas, torres de iglesia, cupulas y palmeras, con la de la catedral; o la huerta, con casas y palmeras sueltas"""
    im, d = lienzo(w, h); r = np.random.RandomState(31 + ciudad); b = np.array([206, 200, 196.]); q = lambda c, f: tuple(int(v) for v in np.array(c) * (1 - f) + b * f) + (255,); C = ((232, 206, 158), (222, 172, 132), (240, 232, 214), (206, 146, 112), (226, 214, 190), (196, 178, 150))
    def torre(x, y, a, c): R(d, x - a, y, x + a, h, c); R(d, x - a - 1, y, x + a + 1, y + 1.4, mul(c, .86)); R(d, x - a * .7, y - 7, x + a * .7, y, c); d.pieslice([(x - a * .8) * K, (y - 12) * K, (x + a * .8) * K, (y - 2) * K], 180, 360, fill=mul(c, .8)); R(d, x - .4, y - 17, x + .4, y - 10, mul(c, .6)); R(d, x - 1.2, y + 4, x + 1.2, y + 9, mul(c, .5))
    for fila, (y0, dy, f, a0, a1) in enumerate(((20, 11, .42, 14, 30), (32, 9, .12, 16, 34)) if ciudad else ((44, 3, .25, 9, 18),)):
        if ciudad and fila == 0: torre(150, 14, 5, q(ORO, .30)); torre(402, 20, 4, q((226, 178, 140), .35))
        x = 0.0
        while x < w:
            an = min(r.uniform(a0, a1), w - x); an = w - x if w - x - an < 9 else an
            if ciudad or r.rand() < .34:
                y = y0 + r.uniform(-dy, dy); c = q(C[r.randint(6)], f); R(d, x, y, x + an, h, c); R(d, x + an - 1.4, y, x + an, h, mul(c, .8)); R(d, x, y, x + an, y + 1, mul(c, 1.06)); R(d, x + an * .3, y - 2.6, x + an * .6, y, mul(c, .92))
                for yy in np.arange(y + 3, h - 6, 4.0):
                    for xx in np.arange(x + 2, x + an - 3, 3.6): R(d, xx, yy, xx + 1.6, yy + 2.3, q((92, 100, 110), f))
            x += an
    for _ in range(150 if ciudad else 330): x = r.rand() * w; a = r.uniform(2.4, 5.2); y = h - 1 - r.rand() ** 1.7 * (9 if ciudad else 16); [d.ellipse([(x + g - a) * K, (y - a * .8) * K, (x + g + a) * K, (y + a * .8) * K], fill=tuple(int(v * f) for v in (84, 116, 58)) + (255,)) for f in (r.uniform(.72, 1.2),) for g in (-w, 0, w)]
    for _ in range(26 if ciudad else 34):
        x, y = r.uniform(8, w - 8), r.uniform(28, 46); R(d, x - .5, y, x + .5, h, (120, 98, 74, 255)); c = tuple(int(v * r.uniform(.8, 1.15)) for v in (78, 108, 54)) + (255,)
        for a in np.linspace(-.35, np.pi + .35, 9): d.line([(x * K, y * K), ((x + 3.6 * np.cos(a)) * K, (y - 2.6 * np.sin(a)) * K), ((x + 6.2 * np.cos(a)) * K, (y - 1.6 * np.sin(a) + 2.4) * K)], fill=c, width=int(1.1 * K))
    a = recorta(baja(im)); a[-3:, :, 3] = 255; return a


# ---------------------------------------------------------------- la ciudad
def manzanas(tejados=.45, w=256, h=64):
    """(Rev 2.15.93) la ciudad de detras, de dia: casas de distinta altura con sus ventanas, balcones, aleros y tejados"""
    im, d = lienzo(w, h); r = np.random.RandomState(231)
    for y0, dy, f in ((13, 7, 1.02), (27, 7, .95)):
        a = 0.0
        while a < w:
            an = min(r.uniform(17, 32), w - a); an = w - a if w - a - an < 12 else an; b = y0 + r.uniform(-dy, dy); c = np.array(((236, 206, 152), (222, 160, 126), (242, 234, 214), (196, 104, 78), (216, 196, 168))[r.randint(5)]) * f * r.uniform(.94, 1.04); R(d, a, b, a + an, h, mul(c, 1)); R(d, a + an - 1.4, b, a + an, h, mul(c, .66)); R(d, a, b + 1.6, a + an, b + 2.8, mul(c, .74))
            if r.rand() < tejados: d.polygon([(x * K, y * K) for x, y in ((a - .5, b), (a + 3, b - 4.5), (a + an - 3, b - 4.5), (a + an + .5, b))], fill=(186, 96, 62, 255)); R(d, a, b, a + an, b + .8, (128, 62, 42))
            else: R(d, a, b, a + an, b + 1.6, mul(c, 1.12)); u = a + r.uniform(2, an - 8); R(d, u, b - 3.5, u + 6, b, mul(c, .88))
            pe = r.rand() < .4
            for v in np.arange(b + 4.4, h - 2, 5.2):
                if pe: R(d, a + 2, v + 3.0, a + an - 3, v + 3.9, mul(c, .70))
                for u in np.arange(a + 2.6, a + an - 3.4, 4.6): R(d, u, v, u + 2.2, v + 3.0, (74, 84, 92)); R(d, u, v, u + 2.2, v + .8, (46, 52, 60))
            a += an
    a = recorta(baja(im)); a[-3:, :, 3] = 255; return a


def pisos(muro, toldo, n=4, plantas=4, semilla=2, visto=True):
    """un bloque de pisos con terrazas y toldos (los verdes de casi cualquier calle)"""
    q = Relieve(128, 128, muro, semilla=semilla); fh, fw = 128 / plantas, 128 / n; b = (232, 226, 212)
    if visto: hiladas(q, 0, 0, 128, 128, muro)
    for p in range(plantas):
        y = p * fh; q.R(0, y, 128, y + 2, b, 8)
        for i in range(n):
            x = i * fw; q.R(x + 3, y + 6, x + fw - 3, y + fh - 3, tono(b, .8), -8); q.cristal(x + 5, y + 8, x + fw - 5, y + fh - 4, -14, .5); q.R(x + fw / 2 - .5, y + 8, x + fw / 2 + .5, y + fh - 4, (214, 214, 210), -10)
            k = q.r.randint(5)
            if k < 3:
                v = y + (17, 13, 20)[k]; q.R(x + 1.6, y + 5, x + fw - 1.6, v, toldo, 14); [q.R(a, y + 5, a + 1.5, v, tono(toldo, 1.28), 14) for a in np.arange(x + 3, x + fw - 3, 4.4)]; q.R(x + 1.6, v - 1.4, x + fw - 1.6, v, tono(toldo, .74), 14)
            q.R(x + 1.6, y + fh - 11, x + fw - 1.6, y + fh - 1.5, tono(muro if i % 2 else b, 1.0), 15); q.R(x + 1.2, y + fh - 12.2, x + fw - 1.2, y + fh - 10.6, tono(b, 1.05), 18)
            if q.r.rand() < .5: [q.E(a, y + fh - 12.6, 2, 1.8, (76, 112, 54), 18) for a in np.arange(x + 5, x + fw - 4, 3.6)]
    return q.textura()


def columna(q, x, a, y0, y1, c, z=9):
    for k in range(8): t = (k + .5) / 4 - 1; q.R(x - a + k * a / 4, y0, x - a + (k + 1) * a / 4, y1, tono(c, .72 + .38 * np.sqrt(max(0, 1 - (t + .35) ** 2 / 1.9))), z * np.sqrt(1 - t * t) + 2)
    q.R(x - a - 1, y0 - 2.6, x + a + 1, y0, tono(c, 1.08), z + 4); q.R(x - a - .6, y0, x + a + .6, y0 + 1.2, tono(c, .9), z); q.R(x - a - 1, y1 - 1.6, x + a + 1, y1, tono(c, 1.02), z + 3)


def imafronte():
    """la fachada barroca de la catedral: dos cuerpos de columnas, la portada grande con su hornacina, los lados con aletones y el
    remate curvo. 128 x 128 unidades para 36 x 36 m; lo de fuera de la silueta, transparente"""
    c = ORO; q = Relieve(128, 128, c, semilla=71); q.d[3].rectangle([0, 0, 128 * S, 128 * S], fill=0); r = q.r
    def B(x0, y0, x1, y1, f=1.0, z=0.0): q.R(x0, y0, x1, y1, tono(c, f), z)
    sillares(q, 3, 68, 125, 128, c, 8, 4, junta=.35, var=.03)
    al = [(3, 68), (3, 60)] + [(3 + 27 * u ** .72, 60 - 32 * u ** 2.0) for u in np.linspace(0, 1, 14)] + [(30, 68)]; q.P(al, tono(c, .96), 0); q.P([(128 - x, y) for x, y in al], tono(c, .96), 0)      # los aletones
    for sg in (0, 1):
        X = lambda x: 128 - x if sg else x
        for u in np.linspace(0, .94, 12): x, y = 3 + 27 * u ** .72, 60 - 32 * u ** 2; q.E(X(x + 1.4), y + 2, 2, 2, tono(c, 1.08), 9)
        q.E(X(12), 58, 5, 5, tono(c, 1.06), 8); q.E(X(12), 58, 3.3, 3.3, tono(c, .84), 2); q.E(X(12), 58, 1.6, 1.6, tono(c, 1.08), 7)
    sillares(q, 29, 22, 99, 66, c, 8, 4, junta=.35, var=.03)
    q.A(64, 23, 34, 20, tono(c, 1.0), 2); q.A(64, 23, 29, 15.6, tono(c, .84), -2); q.A(64, 23, 26, 13, tono(c, 1.0), 0); q.E(64, 14, 6, 6.4, tono(c, 1.1), 12); q.E(64, 14, 4, 4.4, tono(c, .8), 4); q.E(64, 5, 2.6, 4.4, tono(c, 1.1), 12); B(63.4, 0, 64.6, 3, 1.05, 8)
    for x in (47, 54, 74, 81): q.E(x, 17.5, 3, 2.6, tono(c, 1.08), 9)
    for x in (33, 95): B(x - 3, 11, x + 3, 22, 1.04, 6); q.E(x, 8.6, 2.4, 3.4, tono(c, 1.08), 9); q.E(x, 5, 1.6, 1.7, tono(c, 1.1), 9)
    B(28, 21.5, 100, 25, 1.08, 16); B(28, 25, 100, 26.4, .8, 6)                                                                 # cuerpo alto
    for x in (32.5, 39.5, 88.5, 95.5): columna(q, x, 2.2, 31, 60, c)
    q.R(47, 58, 81, 62, tono(c, 1.04), 8); q.E(64, 45, 13.4, 14.4, tono(c, 1.07), 9); q.E(64, 45, 11.2, 12.2, tono(c, .82), 0); q.E(64, 45, 9, 10, (50, 52, 60), -16); [q.R(64 + a - .4, 36, 64 + a + .4, 54.6, tono(c, .8), -8) for a in (-4.4, 0, 4.4)]; [q.R(55.4, y, 72.6, y + .7, tono(c, .8), -8) for y in (41, 47)]
    for x in (47.5, 80.5): B(x - 2.4, 34, x + 2.4, 56, .86, -3); q.E(x, 40.6, 1.5, 1.7, tono(c, 1.1), 8); q.P([(x - 1.9, 54), (x - 1.2, 42), (x + 1.2, 42), (x + 1.9, 54)], tono(c, 1.06), 8)
    B(2, 62, 126, 67, 1.08, 18); B(2, 67, 126, 69, .82, 7); [B(x, 69, x + 1.5, 70.6, 1.02, 11) for x in np.arange(3, 125, 3)]                         # la cornisa corrida
    for x in (6.5, 13.5, 34.5, 41.5, 86.5, 93.5, 114.5, 121.5): columna(q, x, 2.4, 77, 120, c, 11)
    q.R(48, 74, 80, 128, tono(c, 1.03), 5); q.A(64, 90, 14.4, 14.4, tono(c, 1.09), 13); q.A(64, 90, 11.4, 11.4, tono(c, .8), 0); q.A(64, 91, 9.4, 9.4, (56, 40, 30), -22); q.R(54.6, 91, 73.4, 128, (86, 54, 34), -22)                 # la puerta
    for y in np.arange(94, 127, 6.6): [q.R(x, y, x + 3.4, y + 5, tono((104, 66, 40), 1.1), -18) for x in (55.6, 59.8, 64.8, 69)]
    q.R(63.7, 91, 64.3, 128, (40, 26, 18), -24); q.E(64, 78, 3.4, 4, tono(c, 1.12), 15); [q.E(64 + a, 81, 2.2, 1.8, tono(c, 1.05), 12) for a in (-5.6, 5.6)]
    for x in (24, 104):
        q.R(x - 6.4, 88, x + 6.4, 128, tono(c, 1.06), 6); q.A(x, 90, 6.4, 6, tono(c, 1.08), 9); q.R(x - 4.4, 92, x + 4.4, 128, (78, 50, 32), -18); q.A(x, 92.6, 4.4, 4.2, (60, 42, 30), -18); q.R(x - .3, 92, x + .3, 128, (40, 26, 18), -20)
        q.E(x, 79, 3.6, 4.2, tono(c, 1.04), 8); q.E(x, 79, 2.4, 3, (58, 56, 60), -10)
    B(2, 121, 47, 128, .94, 10); B(81, 121, 126, 128, .94, 10); a = q.textura(suciedad=.10, grano=2); al = np.asarray(q.a.resize((256, 256), Image.LANCZOS)); a[..., 3] = np.where(al > 127, 255, 0); return a


def torre(bajo):
    """un lado de la torre de la catedral: (bajo) los dos cuerpos de abajo, con pilastras y ventana; o el de campanas, con su arco"""
    c = ORO; q = Relieve(64, 64, c, semilla=72 + bajo); sillares(q, 0, 0, 64, 64, c, 8, 4, junta=.35, var=.03)
    for x in (5, 59): q.R(x - 3.4, 6, x + 3.4, 60, tono(c, 1.05), 7); q.R(x - 4.4, 4.4, x + 4.4, 8, tono(c, 1.1), 11)
    if bajo:
        for x in (21, 43): q.R(x - 1.8, 6, x + 1.8, 60, tono(c, 1.04), 5); q.R(x - 2.6, 4.4, x + 2.6, 8, tono(c, 1.1), 9)
        q.R(26, 21, 38, 48, tono(c, 1.07), 7); q.A(32, 22, 6, 6, tono(c, 1.08), 9); q.R(28, 23, 36, 46, (52, 50, 54), -14); q.A(32, 23.4, 4, 4, (52, 50, 54), -14); q.R(31.7, 20, 32.3, 46, tono(c, .8), -6)
        for x in (13, 51): q.R(x - 3, 28, x + 3, 40, tono(c, .84), -4); q.E(x, 33, 2, 2.6, tono(c, 1.08), 5)
    else:
        for x in (17, 47): columna(q, x, 2.6, 16, 58, c, 8)
        q.A(32, 24, 11, 11, tono(c, 1.08), 8); q.R(21, 24, 43, 58, tono(c, 1.06), 6); q.A(32, 25, 8.6, 8.6, (44, 42, 46), -22); q.R(23.4, 25, 40.6, 58, (44, 42, 46), -22); q.E(32, 37, 4.6, 5, (124, 104, 62), -8); q.P([(26.4, 44), (28.6, 36), (35.4, 36), (37.6, 44)], (136, 114, 68), -7); q.R(23.4, 51, 40.6, 58, tono(c, 1.0), 4)
    q.R(0, 0, 64, 3.6, tono(c, 1.1), 18); q.R(0, 3.6, 64, 5, tono(c, .82), 6); q.R(0, 60, 64, 64, tono(c, .96), 11); return q.textura(suciedad=.10)


def episcopal():
    """el palacio: revoco de color teja con dibujo pintado, huecos con rocalla y balcones, y la planta baja de silleria"""
    m, b = (214, 124, 92), (240, 224, 192); q = Relieve(128, 128, m, semilla=81)
    for x in np.arange(0, 128, 8): [q.P([(x + 4, y), (x + 7, y + 4), (x + 4, y + 8), (x + 1, y + 4)], tono(m, 1.10), 0) for y in np.arange(8, 92, 8)]
    for i in range(4):
        cx = 16 + 32 * i; balcon(q, cx, 50, 10, 30, m, b, 'curvo' if i % 2 else 'triangulo', vuelo=3); q.R(cx - 7.4, 14, cx + 7.4, 33, b, 6); q.A(cx, 14.4, 7.4, 5, tono(b, 1.05), 8); q.cristal(cx - 4.8, 16.5, cx + 4.8, 31, -12); q.R(cx - .5, 16.5, cx + .5, 31, (226, 218, 200), -8); q.R(cx - 8, 32.4, cx + 8, 34.4, tono(b, 1.05), 11)
        q.R(cx - 16 - 2.2 if i else -2.2, 6, cx - 16 + 2.2 if i else 2.2, 92, tono(b, .98), 6)
    q.R(125.8, 6, 128, 92, tono(b, .98), 6); sillares(q, 0, 92, 128, 128, tono(b, .92), 16, 6, 4, junta=.7, var=.04)
    for i in range(4): cx = 16 + 32 * i; q.R(cx - 7, 98, cx + 7, 128, tono(b, 1.03), 8); q.A(cx, 101, 5.2, 4, (66, 44, 32), -14); q.R(cx - 5.2, 101, cx + 5.2, 128, (92, 60, 38), -14); q.R(cx - .3, 100, cx + .3, 128, (48, 32, 24), -16)
    q.R(0, 0, 128, 5, tono(b, 1.06), 20); q.R(0, 5, 128, 7, tono(b, .84), 7); q.R(0, 89, 128, 93, tono(b, 1.06), 15); return q.textura()


def ayuntamiento():
    """rosa y blanco, neoclasico: dos plantas de balcones sobre el bajo de arcos"""
    m, b = (232, 176, 150), (246, 240, 226); q = Relieve(128, 128, m, semilla=82)
    for i in range(4):
        cx = 16 + 32 * i; balcon(q, cx, 50, 10, 29, m, b, 'triangulo', vuelo=3.4); q.R(cx - 7, 13, cx + 7, 33, b, 6); q.cristal(cx - 4.8, 15, cx + 4.8, 31, -12); q.R(cx - .5, 15, cx + .5, 31, (226, 220, 206), -8); q.R(cx - 8, 31.6, cx + 8, 33.8, tono(b, 1.04), 11)
        for x in ((cx - 16,) if i else (0, 128)): q.R(x - 2.6, 7, x + 2.6, 90, b, 8); q.R(x - 3.6, 7, x + 3.6, 10, tono(b, 1.04), 12)
    sillares(q, 0, 92, 128, 128, tono(b, .94), 16, 6, 4, junta=.7, var=.03)
    for i in range(4): cx = 16 + 32 * i; q.A(cx, 105, 9, 9, tono(b, 1.04), 8); q.A(cx, 105, 7, 7, (58, 50, 48), -20); q.R(cx - 7, 105, cx + 7, 128, (58, 50, 48), -20); q.R(cx - 3, 110, cx + 3, 128, (106, 92, 78), -18)
    q.R(0, 0, 128, 5, tono(b, 1.04), 20); q.R(0, 5, 128, 7, tono(b, .84), 7); q.R(0, 88, 128, 93, tono(b, 1.04), 15); return q.textura()


def romea():
    """el teatro: tres ordenes de arcos en almagra y crema, con medallones"""
    m, b = (196, 92, 66), (244, 226, 190); q = Relieve(128, 128, m, semilla=83)
    for i in range(4):
        cx = 16 + 32 * i
        for y, al, f in ((12, 30, .5), (52, 32, .5)):
            q.R(cx - 8, y + 8, cx + 8, y + al, b, 6); q.A(cx, y + 8.6, 8, 8, tono(b, 1.03), 8); q.A(cx, y + 9, 5.6, 5.6, (60, 64, 74), -14); q.cristal(cx - 5.6, y + 9, cx + 5.6, y + al, -14, .8); q.R(cx - .5, y + 4, cx + .5, y + al, (232, 222, 200), -8); q.R(cx - 5.6, y + 9, cx + 5.6, y + 10, (232, 222, 200), -8); q.R(cx - 9.6, y + al, cx + 9.6, y + al + 2.6, tono(b, 1.05), 14); reja(q, cx - 8, cx + 7.6, y + al - 8, y + al)
        for x in ((cx - 16,) if i else (0, 128)): columna(q, x, 2.6, 13, 42, b, 8); columna(q, x, 2.6, 54, 86, b, 8)
        q.A(cx, 104, 9.4, 9, tono(b, 1.05), 8); q.R(cx - 9.4, 104, cx + 9.4, 128, tono(b, 1.02), 6); q.A(cx, 104.6, 7, 7, (84, 56, 40), -16); q.R(cx - 7, 104.6, cx + 7, 128, (104, 70, 46), -16); q.R(cx - .4, 98, cx + .4, 128, (54, 36, 28), -18); [q.R(cx + a - 2, 107, cx + a + 2, 119, (72, 80, 92), -20) for a in (-3.5, 3.5)]
    q.R(0, 0, 128, 6, tono(b, 1.05), 22); q.R(0, 6, 128, 8, tono(b, .82), 7); q.R(0, 45, 128, 49, tono(b, 1.03), 15); q.R(0, 89, 128, 94, tono(b, 1.05), 16); return q.textura()


def coso():
    """la plaza de toros: dos pisos de arcos de herradura en ladrillo, con las dovelas alternas"""
    l, b = (196, 104, 72), (240, 212, 158); q = Relieve(128, 64, l, semilla=84); hiladas(q, 0, 0, 128, 64, l, 1.6, 4)
    for i in range(4):
        cx = 16 + 32 * i
        for y, h, a in ((15, 27, 8), (45, 64, 9)):
            for k in range(11): u0, u1 = np.pi * k / 11, np.pi * (k + 1) / 11; q.P([(cx + (a + e) * np.cos(u), y - (a + e) * np.sin(u) * .9) for e, u in ((0, u0), (4, u0), (4, u1), (0, u1))], b if k % 2 == 0 else tono(l, .86), 6)
            q.A(cx, y, a, a * .9, (62, 44, 40), -22); q.R(cx - a + .8, y, cx + a - .8, h, (62, 44, 40), -22); q.R(cx - a - 1.4, y - .4, cx - a + 1.2, y + 1.6, b, 9); q.R(cx + a - 1.2, y - .4, cx + a + 1.4, y + 1.6, b, 9)
        q.R(cx - 16 - 2 if i else -2, 4, cx - 16 + 2 if i else 2, 64, tono(l, 1.08), 5)
    q.R(126, 4, 128, 64, tono(l, 1.08), 5); q.R(0, 0, 128, 3.4, b, 16); q.R(0, 3.4, 128, 4.6, tono(b, .8), 6); q.R(0, 29, 128, 32, b, 13); q.R(0, 32, 128, 33, tono(b, .8), 5); return q.textura()


def fuensanta():
    """la portada del santuario: dos cuerpos entre pilastras, remate mixtilineo y revoco rosado"""
    m, b = (236, 190, 156), (246, 234, 208); q = Relieve(64, 64, m, semilla=85)
    q.R(0, 0, 64, 3, tono(b, 1.05), 16); q.R(0, 28, 64, 31.4, tono(b, 1.05), 14); [q.R(x - 2, 3, x + 2, 64, b, 7) for x in (2, 20, 44, 62)]
    q.R(24, 36, 40, 64, b, 8); q.A(32, 41, 6, 6, (74, 48, 34), -16); q.R(26, 41, 38, 64, (100, 64, 40), -16); q.R(31.7, 36, 32.3, 64, (56, 36, 26), -18); q.E(32, 16, 6.4, 7, b, 8); q.E(32, 16, 4.4, 5, (58, 62, 70), -14); q.R(26, 25, 38, 27, b, 10)
    for x in (11, 53): q.R(x - 4, 36, x + 4, 50, b, 6); q.R(x - 2.6, 38, x + 2.6, 49, (60, 62, 68), -12); q.R(x - 3, 10, x + 3, 22, b, 6); q.R(x - 1.8, 12, x + 1.8, 21, (60, 62, 68), -12)
    q.R(0, 60, 64, 64, tono(b, .84), 8); return q.textura()


def peligros(w=256, h=64):
    """el puente viejo: dos ojos grandes de canteria, el tajamar entre ellos y el pretil; el hueco, transparente"""
    im, d = lienzo(w, h); r = np.random.RandomState(9); c = (206, 180, 136); R(d, 0, 0, w, h, mul(c, .7))
    for j, y in enumerate(np.arange(5, h, 5.4)):
        for x in np.arange(-(j % 2) * 5, w, 10.6): R(d, x + .3, y + .3, x + 10.2, y + 5, mul(c, r.uniform(.86, 1.1)))
    for cx in (70, 186):
        for k in range(23): a0, a1 = np.pi * k / 23, np.pi * (k + 1) / 23; d.polygon([((cx + (50 + e) * np.cos(a)) * K, (62 - (45 + e) * np.sin(a)) * K) for e, a in ((0, a0), (7, a0), (7, a1), (0, a1))], fill=mul(c, 1.12 if k % 2 else .94))
        d.pieslice([(cx - 50) * K, 17 * K, (cx + 50) * K, 107 * K], 180, 360, fill=(0, 0, 0, 0))
    d.polygon([(v[0] * K, v[1] * K) for v in ((119, 64), (121, 30), (128, 24), (135, 30), (137, 64))], fill=mul(c, 1.05)); d.polygon([(v[0] * K, v[1] * K) for v in ((128, 24), (135, 30), (137, 64), (128, 64))], fill=mul(c, .78)); R(d, 0, 0, w, 3, mul(c, 1.15)); R(d, 0, 3, w, 5, mul(c, .62)); return recorta(baja(im, 3, 4))


def sardina():
    """la sardina de chapa que asoma en el rio: el lomo azul, el costado de plata y las escamas"""
    im, d = lienzo(128, 64); r = np.random.RandomState(3); t = np.linspace(0, 1, 40); m = lambda u: 19 * np.sin(np.pi * u ** .72) ** .8
    P = [(6 + 98 * u, 32 - m(u)) for u in t] + [(6 + 98 * u, 32 + m(u) * .92) for u in t[::-1]]; d.polygon([(x * K, y * K) for x, y in P], fill=(196, 206, 214, 255))
    for u in np.linspace(.2, .96, 24):
        for f in np.linspace(-.82, .82, 9): x, y = 6 + 98 * u, 32 + m(u) * f; g = 1.08 - .3 * abs(f) + r.uniform(-.09, .09); c = (92, 126, 156) if f < -.42 else (206, 214, 220); d.pieslice([(x - 3.4) * K, (y - 2.7) * K, (x + 3.4) * K, (y + 2.7) * K], 90, 270, fill=mul(c, g), outline=mul(c, .66))
    d.polygon([(v[0] * K, v[1] * K) for v in ((100, 32), (124, 12), (117, 32), (124, 52))], fill=(120, 146, 168, 255)); d.polygon([(v[0] * K, v[1] * K) for v in ((52, 14), (66, 3), (72, 15))], fill=(104, 134, 160, 255)); d.polygon([(v[0] * K, v[1] * K) for v in ((44, 48), (54, 60), (60, 48))], fill=(120, 146, 168, 255))
    d.pieslice([5 * K, 17 * K, 34 * K, 47 * K], 270, 90, fill=(150, 170, 186, 255)); d.ellipse([12 * K, 24 * K, 19 * K, 31 * K], fill=(246, 240, 220, 255)); d.ellipse([14 * K, 26 * K, 17.6 * K, 29.6 * K], fill=(26, 30, 36, 255)); d.line([(6 * K, 34 * K), (14 * K, 37 * K)], fill=(70, 88, 104, 255), width=K); return recorta(baja(im))


def muro_rio(): return m3.piedra((198, 188, 168), 64, 64, 16, 8, semilla=9)


def chorro(w=32, h=64):
    im, d = lienzo(w, h); r = np.random.RandomState(5)
    for _ in range(420): u = r.rand(); x = 16 + r.normal(0, 1.4 + 6.5 * u); y = 4 + 58 * u; l = r.uniform(.6, 1.5); d.ellipse([(x - l) * K, (y - l * 1.8) * K, (x + l) * K, (y + l * 1.8) * K], fill=(236, 246, 252, 255))
    return recorta(baja(im), 90)


def baldosa(n=64):
    """el suelo de las plazas: losas claras con cinta de color teja"""
    q = Relieve(n, n, (222, 210, 186), F=6, semilla=6); sillares(q, 0, 0, n, n, (222, 210, 186), 8, 8, junta=.5, var=.03)
    for a in (0, 32): q.R(a, 0, a + 3, n, (196, 130, 96), 0); q.R(0, a, n, a + 3, (196, 130, 96), 0)
    return q.textura(suciedad=0, grano=3)


def todas():
    """{nombre: (funcion, lista 0 opaca / 1 recortada)}; las del campo que tambien usa La Mancha salen de ruta_tex"""
    T = ruta_tex.todas(); v = (238, 230, 210); O = {q: T[q] for q in ('cuneta', 'monteB', 'pino', 'encina', 'olivo', 'chopo', 'adelfas', 'cono', 'sillarejo', 'almenas', 'casas', 'teja', 'cal', 'hormigon', 'asfalto', 'rio')}
    O.update({'huertoN': (lambda: huerto((250, 146, 26), 5), 0), 'huertoL': (lambda: huerto((250, 220, 54), 7), 0), 'lechugas': (lambda: bancal(((66, 112, 32), (134, 186, 66), (204, 230, 128)), P2=((62, 28, 40), (126, 62, 66), (176, 132, 96))), 0), 'pimientos': (lambda: bancal(((34, 66, 24), (80, 128, 46), (142, 180, 84)), 9, 9.4), 0),
              **{q: (getattr(pl, q), 1) for q in ('naranjo', 'limonero', 'palmera', 'canas')}, 'paja': (paja, 0), 'barraca': (barraca, 0), 'pena': (pena, 0), 'cristo': (cristo, 1),
              'telon_sierra': (sierra, 1), 'telon_ciudad': (lambda: telon(1), 1), 'telon_huerta': (lambda: telon(0), 1), 'manzanas': (manzanas, 1),
              'muA': (lambda: m3.estuco((236, 200, 134), v, semilla=41), 0), 'muB': (lambda: m3.estuco((224, 142, 112), v, semilla=42, remates=('curvo', 'recto'), postigo=(74, 112, 84)), 0), 'muC': (lambda: m3.estuco((244, 236, 216), (222, 190, 142), arco=True, semilla=43), 0), 'muD': (lambda: m3.estuco((190, 88, 66), v, semilla=44, remates=('recto', 'triangulo')), 0),
              'muE': (lambda: pisos((190, 116, 82), (46, 112, 72), semilla=45), 0), 'muF': (lambda: pisos((238, 230, 212), (52, 120, 78), semilla=46, visto=False), 0), 'muG': (lambda: pisos((224, 186, 132), (226, 120, 40), semilla=47, visto=False), 0),
              'tiendas': (m3.tiendas, 0), 'cornisa': (lambda: m3.cornisa((236, 222, 194)), 0), 'imafronte': (imafronte, 1), 'torreA': (lambda: torre(True), 0), 'torreB': (lambda: torre(False), 0), 'oro': (lambda: m3.piedra(ORO, semilla=12, var=.03), 0), 'cupula': (lambda: suelo((92, 122, 158), 32, 6, .10, .08), 0), 'episcopal': (episcopal, 0), 'ayto': (ayuntamiento, 0), 'romea': (romea, 0), 'coso': (coso, 0), 'fuensanta': (fuensanta, 0), 'rosa': (lambda: mt.liso((236, 190, 156), 32, 32, 6), 0),
              'peligros': (peligros, 1), 'sardina': (sardina, 1), 'farola': (mt.farola, 1), 'muroR': (muro_rio, 0), 'chorro': (chorro, 1), 'baldosa': (baldosa, 0),
              'murA': (lambda: rotulos(('MURCIA', 'CENTRO CIUDAD', 'CATEDRAL', 'GRAN VIA')), 0), 'murB': (lambda: rotulos(('MONTEAGUDO', 'RIO SEGURA', 'FUENSANTA', 'VALENCIA')), 0), 'murC': (lambda: rotulos(('A-30 MURCIA', 'A-7 VALENCIA', 'ALICANTE', 'PLAZA DE TOROS')), 0),
              'cartelR': (lambda: pintado('TEATRO ROMEA', (244, 226, 190), (150, 40, 34)), 0), 'cartelT': (lambda: pintado('PLAZA DE TOROS', (240, 212, 158), (150, 40, 34)), 0)})
    return O


if __name__ == '__main__':
    import sys
    X = ruta_tex.todas(); L = [(k, f()) for k, (f, _l) in todas().items() if k not in X or X[k][0] is not f]; h = Image.new('RGB', (8 * 190, 206 * ((len(L) + 7) // 8)), (110, 150, 200)); d = ImageDraw.Draw(h)
    for i, (k, a) in enumerate(L):
        im = Image.fromarray(a); f = min(184 / im.width, 184 / im.height); im = im.resize((int(im.width * f), int(im.height * f))); x, y = i % 8 * 190, i // 8 * 206; h.paste(im, (x, y), im); d.text((x + 2, y + 190), k, fill=(255, 255, 0))
    h.save(sys.argv[1])
