"""ruta_tex_lv.py: texturas propias del LEVANTE (RUTA ESPANOLA, ruta_levante.py), dibujadas aqui, sin fotos: el mar, las playas, los
penones, el palmeral y la dama de Elche, los rascacielos de Benidorm, las cupulas azules, los veleros, Cullera y los arrozales. RGBA
con la fila 0 arriba, como ruta_tex.py; las fachadas, con el relieve de madrid_tex3.py."""
import numpy as np
from PIL import Image, ImageDraw
import madrid_tex as mt, madrid_tex3 as m3
from madrid_tex import R, K, baja, lienzo, mul
from madrid_tex2 import rotulos, texto
from madrid_tex3 import Relieve, tono, sillares
from ruta_tex import suelo, recorta, pintado, ruido, HIERBA, SECA
import ruta_tex, ruta_tex_mu as tm, ruta_planta as pl

G = lambda d, c, *p: d.polygon([(x * K, y * K) for x, y in p], fill=tuple(c) if len(c) == 4 else mul(c, 1))
L = lambda d, c, w, *p: d.line([(x * K, y * K) for x, y in p], fill=mul(c, 1), width=max(1, int(w * K)), joint='curve')


# ---------------------------------------------------------------- el agua y la orilla
def mar(c=(38, 138, 178), luz=(150, 220, 232), n=128, semilla=61, k=1.0):
    """el mar: olas cortas cruzadas, con el lomo claro y algun brillo"""
    y, x = np.mgrid[0:n, 0:n] / n * 2 * np.pi; g = ruido(n, ((2.0, 1.0), (6, .8)), semilla); h = np.sin(5 * y + 1.6 * np.sin(2 * x) + 1.5 * g) * .6 + np.sin(9 * y + 3 * x + 2 * np.sin(x) + 1.3 * g) * .4
    a = np.clip(h, -1, 1) * .13 * k + .07 * g * k; b = np.clip((h - .62) * 2.2, 0, 1)[..., None] * .55 * k; o = np.array(c, float) * (1 + a)[..., None]; o = o * (1 - b) + np.array(luz, float) * b; q = np.full((n, n, 4), 255, np.uint8); q[..., :3] = np.clip(o, 0, 255); return q


def espuma(w=128, h=32):
    """la rompiente: dos lineas de espuma, rotas"""
    x = np.arange(w) / w * 2 * np.pi; y = np.arange(h)[:, None]; g = ruido(128, ((1.4, 1.0), (4, .6)), 63)[:h]; o = np.zeros((h, w, 4)); o[..., :3] = (244, 250, 250)
    f = np.exp(-((y - 20 - 3 * np.sin(3 * x) - 1.6 * np.sin(7 * x)) / 4.2) ** 2) + .8 * np.exp(-((y - 8 - 2.4 * np.sin(2 * x + 1)) / 2.4) ** 2); o[..., 3] = np.where(f + .42 * g > .62, 255, 0); return np.clip(o, 0, 255).astype(np.uint8)


def arena(): return suelo((240, 214, 160), semilla=64, fino=.06, gordo=.05, surcos=6, hondo=.035)


def roca(c=(202, 192, 174), semilla=65, vetas=5, mata=(104, 118, 74)):
    """el penon: caliza clara con grietas de arriba abajo, repisas en sombra y matas"""
    n = 128; q = suelo(c, n, semilla, .10, .12).astype(float); g = ruido(n, ((2.0, 1.0), (8, 1.1)), semilla + 1); y, x = np.mgrid[0:n, 0:n] / n * 2 * np.pi; v = np.clip(np.sin(vetas * x + 3.4 * g + .8 * np.sin(y)), 0, 1) ** 4; r = np.clip(np.sin(3 * y + 2.6 * g + np.sin(x)), 0, 1) ** 6
    q[..., :3] *= (1 - .36 * v - .26 * r + .10 * np.clip(-g, 0, 1))[..., None]; m = np.clip((ruido(n, ((2.6, 1.0),), semilla + 2) - .52) * 4, 0, .85)[..., None]; q[..., :3] = q[..., :3] * (1 - m) + np.array(mata) * m; return np.clip(q, 0, 255).astype(np.uint8)


def velero(vela=(250, 248, 240), casco=(236, 240, 244), franja=(40, 84, 150)):
    im, d = lienzo(64, 64); G(d, vela, (30, 4), (30, 48), (8, 48)); G(d, mul(vela, .84), (30, 4), (30, 48), (22, 48)); G(d, mul(vela, .93), (33, 8), (33, 49), (54, 49)); R(d, 30.8, 2, 32.2, 54, (120, 96, 70, 255)); [L(d, mul(vela, .8)[:3], .5, (30 - (y - 4) * .5, y), (30, y)) for y in (18, 28, 38)]
    G(d, casco, (4, 52), (60, 51), (52, 61), (12, 61)); G(d, franja, (5, 53.6), (58.6, 53), (57, 56), (7, 56)); return recorta(baja(im))


def vela_latina():
    """la barca de la Albufera, con su vela y el barquero"""
    im, d = lienzo(64, 64); L(d, (120, 88, 56), 1.4, (28, 58), (28, 10)); L(d, (120, 88, 56), 1.2, (12, 30), (50, 3)); G(d, (246, 238, 218), (13, 30), (50, 4), (47, 48)); G(d, (222, 210, 184), (34, 15), (50, 4), (47, 48)); G(d, (66, 50, 40), (2, 52), (8, 56), (56, 56), (62, 50), (56, 62), (10, 62)); G(d, (150, 110, 70), (3, 52.6), (8, 56), (56, 56), (61, 51), (56, 58), (9, 58))
    R(d, 9, 40, 13, 54, (70, 84, 120, 255)); d.ellipse([9 * K, 35 * K, 13.4 * K, 40 * K], fill=(206, 158, 122, 255)); R(d, 8, 34.6, 14.4, 36, (226, 204, 150, 255)); L(d, (150, 120, 80), .8, (15, 26), (6, 60)); return recorta(baja(im))


def sombrilla(a=(226, 60, 48), b=(248, 246, 236)):
    im, d = lienzo(32, 32); R(d, 15.4, 8, 16.6, 32, (236, 236, 232, 255))
    for i in range(8): x0, x1 = 1 + i * 3.75, 1 + (i + 1) * 3.75; f = lambda x: 3 + 11 * (abs(x - 16) / 15) ** 2.1; G(d, (a, b)[i % 2], (x0, f(x0)), (x1, f(x1)), (x1, 15.4), ((x0 + x1) / 2, 17), (x0, 15.4))
    return recorta(baja(im))


def faro(w=128, h=128):
    """la torre del faro: revoco blanco con chorretones, las ventanas en fila con su marco de piedra y una franja roja arriba y otra abajo"""
    im, d = lienzo(w, h, (244, 242, 234, 255)); r = np.random.RandomState(68)
    for _ in range(150): x, y, l = r.uniform(0, w), r.uniform(0, h), r.uniform(8, 40); R(d, x, y, x + r.uniform(.5, 1.6), y + l, mul((226, 222, 210), r.uniform(.93, 1.05)))
    for y in range(0, h, 8): R(d, 0, y, w, y + .4, (226, 222, 212, 255))
    for a, b in ((5, 17), (104, 128)): R(d, 0, a, w, b, (190, 52, 44, 255)); R(d, 0, a, w, a + 1.4, (150, 38, 34, 255)); R(d, 0, b - 1.4, w, b, (150, 38, 34, 255))
    for x in (16, 80):
        for y in (28, 54, 80): R(d, x - 4, y - 5, x + 4, y + 8, (188, 170, 138, 255)); R(d, x - 2.4, y - 3.4, x + 2.4, y + 6.4, (46, 52, 64, 255)); R(d, x - .3, y - 3.4, x + .3, y + 6.4, (210, 208, 200, 255))
    return baja(im, 3, 4)


# ---------------------------------------------------------------- Elche y Alicante
def dama():
    """el busto de la dama de Elche (la escultura ibera), en caliza dorada: la mitra, los rodetes, los collares y el manto"""
    im, d = lienzo(128, 128); c = (222, 186, 134); E = lambda x, y, a, b, f: d.ellipse([(x - a) * K, (y - b) * K, (x + a) * K, (y + b) * K], fill=mul(c, f))
    G(d, mul(c, .86), (14, 127), (20, 96), (34, 82), (94, 82), (108, 96), (114, 127)); G(d, mul(c, 1.0), (22, 127), (28, 98), (42, 84), (86, 84), (100, 98), (104, 127)); [G(d, mul(c, .66), (a, 127), (b, 92), (b + 2.4, 92), (a + 5, 127)) for a, b in ((30, 38), (44, 46), (80, 80), (92, 88))]
    G(d, mul(c, .9), (40, 34), (46, 12), (64, 5), (82, 12), (88, 34)); G(d, mul(c, 1.05), (46, 34), (51, 14), (64, 7), (74, 12), (78, 34))                                       # la mitra
    for sg in (-1, 1):                                          # los rodetes
        x = 64 + sg * 31; E(x, 49, 19, 21, .72); E(x, 48, 17.6, 19.6, 1.02 if sg < 0 else .88); E(x, 48, 13.6, 15.4, .74); E(x, 48, 12, 13.8, .96); E(x, 48, 5.4, 6.2, .7); E(x, 48, 4, 4.8, 1.1)
        for a in np.arange(12) * np.pi / 6: E(x + 9 * np.cos(a), 48 + 10.4 * np.sin(a), 1.7, 1.9, .72); E(x + 15.6 * np.cos(a), 48 + 17.4 * np.sin(a), 1.4, 1.5, 1.14)
        [E(64 + sg * (17.4 + k * 1.2), 70 + k * 5, 2.2, 2.8, 1.08) for k in range(4)]
    G(d, mul(c, 1.0), (47, 34), (81, 34), (80, 58), (73, 71), (64, 76), (55, 71), (48, 58)); G(d, mul(c, .88), (68, 34), (81, 34), (80, 58), (73, 71), (66, 75.4)); R(d, 45, 31, 83, 36, mul(c, 1.1)); [E(x, 33.4, 1.4, 1.7, .74) for x in np.arange(48, 82, 4.0)]
    for x in (56, 72): L(d, mul(c, .6)[:3], 1.5, (x - 5, 44), (x, 42), (x + 5, 44)); E(x, 48.4, 4, 2.1, .62); E(x, 48.6, 3, 1.3, 1.06)
    G(d, mul(c, 1.1), (62, 45), (66, 45), (67.6, 57), (64, 59), (60.4, 57)); G(d, mul(c, .7), (66, 45), (68.6, 58), (65, 59)); G(d, (178, 104, 84), (57, 64), (64, 62.4), (71, 64), (64, 67))
    G(d, mul(c, .84), (56, 71), (72, 71), (74, 82), (54, 82))
    for k, (y, n) in enumerate(((86, 9), (94, 11), (103, 11))):                                       # los collares
        for i in range(n): u = (i - (n - 1) / 2) / (n - 1) * 2; E(64 + u * (17 + 4.4 * k), y + 8 * (1 - u * u) - 4, 2.3 + .3 * k, 2.8 + .5 * k, 1.14 if i % 2 else .96); E(64 + u * (17 + 4.4 * k), y + 8 * (1 - u * u) - 1.6 + k * .4, 1.6, .9, .66)
    return recorta(baja(im, 4, 5))


def azul(n=64):
    """teja vidriada azul, en escamas, con sus nervios blancos"""
    im, d = lienzo(n, n, (28, 62, 140, 255)); r = np.random.RandomState(6)
    for j in range(9):
        for i in range(-1, 9): x, y = i * 8 + (j % 2) * 4, j * 8 - 8; d.pieslice([x * K, (y - 1) * K, (x + 7.6) * K, (y + 15) * K], 0, 180, fill=mul((44, 98, 190), r.uniform(.78, 1.25)))
    R(d, 0, 0, 3, n, (240, 240, 232, 255)); R(d, n / 2, 0, n / 2 + 3, n, (240, 240, 232, 255)); return baja(im, 3, 3)


def santamaria():
    """la portada barroca de una basilica: columnas pareadas, hornacina y oculo"""
    c = (230, 204, 156); q = Relieve(64, 64, c, semilla=86); sillares(q, 0, 0, 64, 64, c, 8, 4, junta=.35, var=.03); q.R(0, 0, 64, 4, tono(c, 1.08), 16); q.R(0, 33, 64, 37, tono(c, 1.08), 14); q.E(32, 18, 8, 8.6, tono(c, 1.1), 8); q.E(32, 18, 5.8, 6.4, (54, 58, 70), -14)
    q.R(22, 42, 42, 64, tono(c, 1.1), 8); q.A(32, 46, 8.4, 8, (70, 46, 34), -18); q.R(23.6, 46, 40.4, 64, (98, 64, 42), -18); q.R(31.7, 38, 32.3, 64, (54, 36, 26), -20); [tm.columna(q, x, 2, 40, 62, c, 9) for x in (13, 18.6, 45.4, 51)]; [tm.columna(q, x, 1.8, 8, 31, c, 8) for x in (18.6, 45.4)]
    for x in (7, 57): q.R(x - 2.4, 12, x + 2.4, 27, (58, 60, 68), -12); q.R(x - 2.4, 44, x + 2.4, 57, (58, 60, 68), -12)
    return q.textura(suciedad=.10)


def explanada(n=128):
    """el paseo de las olas: teselas rojas, crema y negras"""
    y, x = np.mgrid[0:n, 0:n] / n; v = (y * 4 + .30 * np.sin(x * 2 * np.pi * 2)) % 1 * 3; C = np.array([(176, 62, 50), (238, 222, 190), (52, 50, 56)], float); o = C[v.astype(int) % 3] * (1 + .05 * ruido(n, ((1.2, 1.0),), 66))[..., None]; q = np.full((n, n, 4), 255, np.uint8); q[..., :3] = np.clip(o, 0, 255); return q


def carbonell(): return m3.estuco((240, 226, 196), (250, 246, 234), arco=True, n=4, semilla=87, remates=('curvo', 'triangulo'))


# ---------------------------------------------------------------- Benidorm
def hotel(muro, toldo, semilla, corrido=True):
    """una torre de apartamentos: ocho plantas de terrazas corridas, con la barandilla de cristal y los toldos"""
    q = Relieve(128, 128, muro, semilla=semilla); r = q.r
    for p in range(8):
        y = p * 16; q.R(0, y, 128, y + 3, tono(muro, 1.06), 12); q.R(0, y + 3, 128, y + 16, tono(muro, .62), -10)
        for i in range(8):
            x = i * 16; q.cristal(x + 1.4, y + 4.4, x + 14.6, y + 16, -14, .5); q.R(x + 7.6, y + 4, x + 8.4, y + 16, (222, 222, 218), -11)
            if r.rand() < .34: q.R(x + 1, y + 3, x + 15, y + (6, 8)[r.randint(2)], toldo, 10)
            if not corrido or i % 4 == 0: q.R(x - .8, y, x + 1.2, y + 16, tono(muro, 1.02), 13)
        q.R(0, y + 11.4, 128, y + 16, (150, 184, 196) if corrido else tono(muro, .98), 12); q.R(0, y + 11, 128, y + 11.8, (236, 236, 232), 15)
    return q.textura(suciedad=.08)


def intempo(): return m3.vidrio((206, 150, 62), (120, 86, 44), 8, 8, semilla=88)


# ---------------------------------------------------------------- Altea, Denia, Cullera
def letras(txt='CULLERA', w=256, h=64):
    """las letras blancas de la ladera"""
    im, d = lienzo(w, h); texto(d, txt, w / 2, h / 2, min((w - 12) / (len(txt) * 5.4), h / 8.6), (252, 252, 248, 255)); return recorta(baja(im))


def montes(que, w=256, h=128):
    """un monte de fondo, solo: el Puig Campana con su tajo, o el Montgo, largo y de cumbre llana"""
    x = np.arange(w) / w; r = np.random.RandomState(71 + (que == 'campana')); pico = lambda c, a, b, k=1.0: b * np.clip(1 - np.abs((x - c) / a) ** k, 0, 1)
    if que == 'campana': p = np.maximum.reduce([pico(.36, .36, 100, .82), pico(.60, .40, 118, .86), pico(.80, .20, 60)]); p = np.where(abs(x - .468) < .013, p - 26, p)
    else: p = np.maximum(pico(.42, .44, 92, 2.6), pico(.70, .30, 78, 1.7))
    p = p + 2.2 * np.sin(x * 60) + 1.4 * np.sin(x * 131 + 1) + r.normal(0, .5, w); p[[0, -1]] = 0; y0 = h - 2 - np.clip(p, 0, h - 4); y = np.arange(h)[:, None]; m = y >= y0[None]; d = np.gradient(np.convolve(np.pad(y0, 4, 'edge'), np.ones(9) / 9, 'valid')); g = ruido(256, ((2.2, 1.0), (9, 1.0)), 73)[:h]
    alto = np.clip((h - y) / 90.0, 0, 1); c = np.array([104, 118, 70.]) * (1 - alto[..., None]) + np.array([184, 148, 124.]) * alto[..., None]; veta = np.clip(np.sin(x[None] * 70 + 2.4 * g + y * .05), 0, 1) ** 3; f = 1 + np.clip(d * .28, -.26, .16)[None] + .10 * g - .18 * veta * alto; o = np.zeros((h, w, 4)); o[..., :3] = np.clip(c * f[..., None], 0, 255) * .90 + np.array([160, 184, 210]) * .10; o[..., 3] = m * 255; return o.astype(np.uint8)


# ---------------------------------------------------------------- los arrozales y la Albufera
def arrozal():
    """el arroz de cerca: matas en hilera sobre el agua"""
    t = mar((112, 146, 132), (196, 216, 200), semilla=74, k=.4); return pl.hierba(t, ((52, 104, 28), (112, 170, 50), (190, 222, 98)), 2100, 74, 6.4, .25)


def espigas(w=128, h=32):
    """la orilla del bancal: el arroz de canto"""
    im, d = lienzo(w, h); r = np.random.RandomState(75)
    for _ in range(620): x = r.uniform(-4, w + 4); a = r.uniform(.45, 1) * h; v = r.normal(0, 4); c = mul(((74, 128, 36), (128, 178, 56), (196, 208, 96))[r.randint(3)], r.uniform(.8, 1.15)); [d.line([((x + g) * K, h * K), ((x + g + v * .4) * K, (h - a * .6) * K), ((x + g + v) * K, (h - a) * K)], fill=c, width=int(.9 * K)) for g in (-w, 0, w)]
    a = recorta(baja(im)); a[-4:, :, 3] = 255; return a


def telon(que, w=512, h=64):
    """el fondo: 'costa', apartamentos y pinos; 'albufera', la otra orilla con la pinada; 'valencia', la ciudad con el Micalet y sus cupulas"""
    im, d = lienzo(w, h); r = np.random.RandomState({'costa': 91, 'albufera': 92, 'valencia': 93}[que]); C = ((244, 238, 224), (232, 212, 184), (214, 224, 230), (238, 204, 170), (226, 228, 220)); q = lambda c, f: tuple(int(v) for v in np.array(c) * (1 - f) + np.array([198, 208, 216.]) * f) + (255,)
    if que == 'valencia':
        tm_ = q((206, 178, 132), .1); R(d, 176, 6, 190, h, tm_); R(d, 175, 5, 191, 7, mul(tm_, .8)); R(d, 180, -1, 186, 6, tm_); R(d, 180.6, 11, 185.4, 19, mul(tm_, .5)); [R(d, 175.6, y, 190.4, y + 1, mul(tm_, .82)) for y in (22, 34, 46)]
        for x, a, c in ((214, 9, (52, 98, 176)), (330, 11, (52, 98, 176)), (92, 7, (60, 110, 170))): R(d, x - a, 32, x + a, h, q((226, 204, 164), .1)); d.pieslice([(x - a) * K, (32 - a) * K, (x + a) * K, (32 + a) * K], 180, 360, fill=q(c, .1)); R(d, x - .8, 32 - a - 5, x + .8, 33 - a, q((226, 204, 164), .1))
        for k in range(17): u = k / 16; L(d, (240, 242, 244), .5, (432, 5), (390 + 40 * u, 58))
        L(d, (248, 248, 248), 2.2, (420, 60), (428, 30), (432, 3))
    for fila, (y0, dy, f, p) in enumerate({'costa': ((30, 16, .36, .7), (44, 8, .1, .6)), 'albufera': ((52, 2, .3, .10),), 'valencia': ((34, 12, .4, 1), (44, 7, .12, 1))}[que]):
        x = 0.0
        while x < w:
            an = min(r.uniform(8, 20) if que != 'valencia' else r.uniform(12, 28), w - x); an = w - x if w - x - an < 7 else an
            if r.rand() < p and not (que == 'valencia' and fila == 0 and (165 < x + an and x < 200 or 380 < x + an and x < 440)):
                y = y0 + r.uniform(-dy, dy); c = q(C[r.randint(5)], f); R(d, x, y, x + an, h, c); R(d, x + an - 1.4, y, x + an, h, mul(c, .8)); R(d, x, y, x + an, y + 1, mul(c, 1.05))
                for yy in np.arange(y + 2.6, h - 5, 3.2): R(d, x + 1.4, yy, x + an - 2.4, yy + 1.4, q((96, 112, 128), f))
            x += an
    for _ in range({'costa': 260, 'albufera': 900, 'valencia': 170}[que]): x = r.rand() * w; a = r.uniform(2.4, 5.4); y = h - 1 - r.rand() ** 1.5 * (40 if que == 'albufera' else 12); c = tuple(int(v * r.uniform(.72, 1.2)) for v in (76, 108, 56)) + (255,); [d.ellipse([(x + g - a) * K, (y - a * .7) * K, (x + g + a) * K, (y + a * .7) * K], fill=c) for g in (-w, 0, w)]
    a = recorta(baja(im)); a[-3:, :, 3] = 255; return a


def todas():
    """{nombre: (funcion, lista 0 opaca / 1 recortada)}; lo que comparte con las otras etapas sale de ruta_tex y ruta_tex_mu"""
    T = tm.todas(); v = (244, 240, 228); O = {q: T[q] for q in ('cuneta', 'monteB', 'pino', 'canas', 'adelfas', 'cono', 'sillarejo', 'almenas', 'casas', 'teja', 'cal', 'hormigon', 'asfalto', 'huertoN', 'huertoL', 'naranjo', 'limonero', 'palmera', 'paja', 'barraca', 'telon_sierra', 'muroR', 'farola', 'tiendas', 'cornisa', 'baldosa', 'oro', 'pena', 'torreB', 'rosa', 'fuensanta', 'cupula')}
    M = ruta_tex.todas(); O.update({q: M[q] for q in ('molino', 'aspas')})
    O.update({'mar': (mar, 0), 'marL': (lambda: mar((78, 150, 190), (150, 200, 220), semilla=62, k=.5), 0), 'espuma': (espuma, 1), 'arena': (arena, 0), 'roca': (roca, 0), 'velero': (velero, 1), 'latina': (vela_latina, 1), 'sombrilla': (sombrilla, 1), 'sombrillaA': (lambda: sombrilla((40, 104, 190), (250, 214, 80)), 1), 'faro': (faro, 0),
              'dama': (dama, 1), 'azul': (azul, 0), 'santamaria': (santamaria, 0), 'explanada': (explanada, 0), 'carbonell': (carbonell, 0), 'hotA': (lambda: hotel((246, 242, 230), (62, 130, 180), 94), 0), 'hotB': (lambda: hotel((236, 206, 168), (226, 120, 40), 95, False), 0), 'hotC': (lambda: hotel((206, 220, 230), (240, 240, 236), 96), 0), 'intempo': (intempo, 0),
              'letras': (letras, 1), 'campana': (lambda: montes('campana'), 1), 'montgo': (lambda: montes('montgo'), 1), 'arrozal': (arrozal, 0), 'espigas': (espigas, 1), 'telon_costa': (lambda: telon('costa'), 1), 'telon_albufera': (lambda: telon('albufera'), 1), 'telon_valencia': (lambda: telon('valencia'), 1),
              'muA': (lambda: m3.estuco((246, 238, 220), (226, 206, 168), semilla=97), 0), 'muB': (lambda: m3.estuco((240, 206, 150), v, semilla=98, remates=('curvo', 'recto'), postigo=(60, 110, 160)), 0), 'muE': (lambda: tm.pisos((244, 238, 226), (48, 112, 176), semilla=99, visto=False), 0),
              'levA': (lambda: rotulos(('A-7 ALICANTE', 'ELCHE', 'BENIDORM', 'VALENCIA')), 0), 'levB': (lambda: rotulos(('ALTEA', 'CALPE', 'DENIA', 'GANDIA')), 0), 'levC': (lambda: rotulos(('CULLERA', 'ALBUFERA', 'EL PALMAR', 'V-31 VALENCIA')), 0)})
    return O


def muestra(todas_, previas, sal):
    """las texturas nuevas de una etapa, en una hoja"""
    N = [(k, f()) for k, (f, _l) in todas_.items() if k not in previas]; h = Image.new('RGB', (8 * 190, 206 * ((len(N) + 7) // 8)), (110, 150, 200)); d = ImageDraw.Draw(h)
    for i, (k, a) in enumerate(N):
        im = Image.fromarray(a); f = min(184 / im.width, 184 / im.height); im = im.resize((int(im.width * f), int(im.height * f))); x, y = i % 8 * 190, i // 8 * 206; h.paste(im, (x, y), im); d.text((x + 2, y + 190), k, fill=(255, 255, 0))
    h.save(sal)


if __name__ == '__main__':
    import sys
    P = set(tm.todas()) - {'muA', 'muB', 'muE'} | set(ruta_tex.todas()); muestra(todas(), P, sys.argv[1])
