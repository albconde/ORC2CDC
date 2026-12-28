"""ruta_tex_do.py: texturas propias de la COSTA DORADA (RUTA ESPANOLA, ruta_dorada.py), dibujadas aqui, sin fotos: el castillo de Peniscola,
el acueducto, el arco de Bera, la catedral de Tarragona, Sitges, los castells, Montserrat y el resplandor de Barcelona. RGBA con la fila 0
arriba, como ruta_tex.py. Las de NOCHE llevan ya las ventanas encendidas (madrid_tex.de_noche): ruta_luz.py no las apaga."""
import numpy as np
import madrid_tex as mt, madrid_tex3 as m3
from madrid_tex import R, K, baja, lienzo, mul, de_noche
from madrid_tex2 import rotulos
from madrid_tex3 import Relieve, tono, sillares
from ruta_tex import recorta, pintado, ruido
import ruta_tex, ruta_tex_mu as tm, ruta_tex_lv as tl
from ruta_tex_lv import G, L

NOCHE = ('muA', 'muB', 'muE', 'casas', 'tiendas', 'hotA', 'telon_costa', 'telon_bcn')      # con luz propia
FOCOS = ('papaluna', 'almenaP', 'acueducto', 'sillarT', 'bera', 'tarraco', 'sitges', 'sillarejo', 'almenas', 'castell', 'bcn', 'vl_ninot', 'vl_base')      # con focos


def silleria(c, semilla, hueco=False):
    """sillares grandes y gastados; con hueco, alguna saetera"""
    q = Relieve(64, 64, c, semilla=semilla); sillares(q, 0, 0, 64, 64, c, 11, 6.4, junta=.45, var=.10)
    if hueco: q.R(30, 18, 33, 32, (40, 36, 34), -16); q.A(31.5, 18, 1.5, 2, (40, 36, 34), -16)
    return q.textura(suciedad=.22)


def acueducto(w=128, h=128):
    """dos pisos de arcos de sillar, calados: un arco abajo y uno arriba por textura"""
    c = (218, 176, 116); q = Relieve(w, h, c, semilla=131); sillares(q, 0, 0, w, h, c, 14, 7, junta=.5, var=.11)
    for y in (0, 60): q.R(0, y, w, y + 5, tono(c, 1.1), 12)
    for x, y, b in ((32, 38, 59), (96, 38, 59), (32, 94, 129), (96, 94, 129)):
        q.E(x, y, 24.4, 24.4, tono(c, 1.12), 6); q.quita('E', x, y, 21, 21); q.quita('R', x - 21, y, x + 21, b)
    for x in (0, 64, 128): q.R(x - 11, 40, x + 11, 43, tono(c, 1.1), 10); q.R(x - 11, 96, x + 11, 99, tono(c, 1.1), 10)
    return recorta(q.textura(suciedad=.2))


def bera(w=128, h=128):
    """el arco romano: un vano, pilastras estriadas a los lados y el entablamento con su inscripcion"""
    c = (224, 188, 132); q = Relieve(w, h, c, semilla=132); sillares(q, 0, 0, w, h, c, 16, 8, junta=.4, var=.08); q.R(0, 0, w, 6, tono(c, 1.1), 18); q.R(0, 24, w, 28, tono(c, 1.1), 16); q.R(0, 6, w, 9, tono(c, .82), 4)
    for i in range(24): q.R(14 + i * 4.2, 14, 16.4 + i * 4.2, 19, tono(c, .7), -3)
    for x in (8, 26, 102, 120):
        q.R(x - 5, 28, x + 5, 34, tono(c, 1.12), 16); q.R(x - 4, 34, x + 4, 122, tono(c, 1.04), 10); [q.R(x + k - .5, 36, x + k + .5, 120, tono(c, .8), 4) for k in (-2, 0, 2)]; q.R(x - 5.4, 122, x + 5.4, 128, tono(c, 1.1), 16)
    q.E(64, 66, 27, 27, tono(c, 1.12), 8); q.quita('E', 64, 66, 23, 23); q.quita('R', 41, 66, 87, 129); return recorta(q.textura(suciedad=.18))


def tarraco(n=128):
    """la fachada de la catedral: el roseton, la portada gotica honda y los contrafuertes"""
    c = (216, 180, 124); q = Relieve(n, n, c, semilla=133); sillares(q, 0, 0, n, n, c, 10, 6, junta=.4, var=.08); o = (44, 46, 60)
    for x in (0, 20, 100, 120): q.R(x, 0, x + 8, n, tono(c, 1.06), 16)
    q.E(64, 32, 25, 25, tono(c, 1.14), 14); q.E(64, 32, 21, 21, o, -14)
    for a in np.arange(12) * np.pi / 6: u, v = np.cos(a), np.sin(a); q.P([(64 + 5 * u - v, 32 + 5 * v + u), (64 + 21 * u - v, 32 + 21 * v + u), (64 + 21 * u + v, 32 + 21 * v - u), (64 + 5 * u + v, 32 + 5 * v - u)], tono(c, 1.1), 2); q.E(64 + 17 * np.cos(a + .26), 32 + 17 * np.sin(a + .26), 2.4, 2.4, (196, 110, 70), -8)
    q.E(64, 32, 6, 6, tono(c, 1.12), 4); q.E(64, 32, 3.4, 3.4, (200, 150, 70), -8)
    for k in range(5): r = 25 - k * 3.2; q.P([(64 - r, n), (64 - r, 92), (64 - r * .62, 76 + k * 2.4), (64, 66 + k * 3), (64 + r * .62, 76 + k * 2.4), (64 + r, 92), (64 + r, n)], tono(c, 1.1 - k * .12), 12 - k * 5)
    q.R(53, 98, 75, n, (82, 52, 36), -18); q.R(63.4, 98, 64.6, n, (46, 32, 24), -20); return q.textura(suciedad=.16)


def sitges(n=128):
    """la fachada de la iglesia de Sitges: el enlucido rosado, el oculo y la puerta"""
    c = (226, 158, 118); b = (240, 216, 184); q = Relieve(n, n, c, semilla=134); q.R(0, 0, n, 5, b, 12); q.R(0, 62, n, 66, b, 10)
    for x in (0, 118): q.R(x, 0, x + 10, n, b, 10)
    q.E(64, 32, 15, 15, b, 10); q.E(64, 32, 11.4, 11.4, (52, 54, 70), -14); q.R(63, 21, 65, 43, b, -6); q.R(53, 31, 75, 33, b, -6)
    q.R(44, 76, 84, n, b, 10); q.R(40, 72, 88, 77, tono(b, 1.05), 16); q.A(64, 92, 14, 12, (84, 54, 40), -16); q.R(50, 92, 78, n, (84, 54, 40), -16); q.R(63.4, 82, 64.6, n, (48, 34, 28), -18)
    for x in (24, 104): q.R(x - 7, 82, x + 7, 108, b, 8); q.R(x - 5, 84, x + 5, 106, (56, 58, 72), -14)
    return q.textura(suciedad=.12)


def castell(w=64, h=128):
    """la torre humana: la pina, cinco pisos de camisa roja y faja negra y la enxaneta con el brazo en alto"""
    im, d = lienzo(w, h); r = np.random.RandomState(135); P = ((196, 140, 104), (226, 176, 138), (168, 114, 82)); C = lambda f=1: mul((206, 38, 44), f * r.uniform(.86, 1.12)); E = lambda x, y, a, b, c: d.ellipse([(x - a) * K, (y - b) * K, (x + a) * K, (y + b) * K], fill=c)
    def uno(x, y, k, lado):
        c = mul(P[r.randint(3)], 1); [L(d, (238, 236, 228), 2.4 * k, (x + s * 1.6 * k, y), (x + s * 2 * k, y - 8 * k)) for s in (-1, 1)]; R(d, x - 3 * k, y - 10 * k, x + 3 * k, y - 7.6 * k, (28, 26, 30, 255)); G(d, C(), (x - 3 * k, y - 10 * k), (x + 3 * k, y - 10 * k), (x + 3.8 * k, y - 17 * k), (x - 3.8 * k, y - 17 * k))
        L(d, C(.9)[:3], 1.9 * k, (x - 3 * k, y - 16 * k), (x - 6.4 * k, y - 15 * k)); L(d, C(.9)[:3], 1.9 * k, (x + 3 * k, y - 16 * k), (x + 6.4 * k, y - 15 * k)); E(x, y - 19 * k, 2 * k, 2.4 * k, c); d.pieslice([(x - 2.2 * k) * K, (y - 21.8 * k) * K, (x + 2.2 * k) * K, (y - 16.6 * k) * K], 180, 360, fill=mul((54, 36, 26), 1))
    y = 112
    for n, k in ((3, 1.0), (3, .98), (3, .94), (2, .86), (1, .72)):
        for i in range(n): uno(32 + (i - (n - 1) / 2) * 9.6 * k, y, k, i)
        y -= 17.6 * k
    L(d, P[1], 1.5, (33, y + 1), (36, y - 5)); E(36, y - 5, 1, 1, mul(P[1], 1))
    for j in range(4):                                          # la pina: cabezas y brazos apretados
        for x in np.arange(-2 + (j % 2) * 3, w + 3, 5.6): y0 = 108 + j * 6 + 3 * abs(x - 32) / 32; G(d, C(.92), (x - 3.4, y0 + 22), (x - 3, y0 + 3), (x + 3, y0 + 3), (x + 3.4, y0 + 22)); E(x, y0, 2.1, 2.5, mul(P[r.randint(3)], r.uniform(.9, 1.05))); d.pieslice([(x - 2.3) * K, (y0 - 2.8) * K, (x + 2.3) * K, (y0 + 2.4) * K], 180, 360, fill=mul((50, 34, 26), 1))
    return recorta(baja(im))


def flamencos(w=128, h=64):
    im, d = lienzo(w, h); r = np.random.RandomState(136)
    for x, k in ((14, 1.0), (32, .84), (50, 1.08), (70, .9), (88, 1.0), (108, .86)):
        c = mul((246, 156, 164), r.uniform(.92, 1.08)); y = 62; e = 1 if r.rand() < .5 else -1; [L(d, (214, 96, 104), 1.1, (x + a, y), (x + a * .6, y - 24 * k)) for a in (-2, 2)]; d.ellipse([(x - 9 * k) * K, (y - 35 * k) * K, (x + 9 * k) * K, (y - 23 * k) * K], fill=c); G(d, mul((226, 96, 110), 1), (x - 9 * k * e, y - 28 * k), (x - 15 * k * e, y - 24 * k), (x - 4 * k * e, y - 25 * k))
        L(d, c[:3], 2.3 * k, (x + 7 * k * e, y - 30 * k), (x + 12 * k * e, y - 40 * k), (x + 8 * k * e, y - 48 * k), (x + 11 * k * e, y - 54 * k)); L(d, (40, 34, 40), 1.9 * k, (x + 12 * k * e, y - 54 * k), (x + 15 * k * e, y - 50 * k))
    return recorta(baja(im))


def montserrat(w=256, h=128):
    """la sierra de agujas redondas, en malva: de fondo, sola"""
    x = np.arange(w) / w; r = np.random.RandomState(137); p = np.zeros(w); base = 58 * np.clip(1 - np.abs((x - .5) / .5) ** 2.4, 0, 1)
    for _ in range(46): c = r.uniform(.07, .93); a = r.uniform(.018, .042); b = (.45 + .55 * np.sin(np.pi * c) ** .7) * r.uniform(74, 116); p = np.maximum(p, b * np.sqrt(np.clip(1 - ((x - c) / a) ** 2, 0, 1)) ** .5)
    p = np.maximum(p, base); p[[0, -1]] = 0; y0 = h - 2 - np.clip(p, 0, h - 4); y = np.arange(h)[:, None]; m = y >= y0[None]; dy = np.gradient(y0); g = ruido(256, ((2.2, 1.0), (9, 1.0)), 138)[:h]; al = np.clip((h - y) / 100.0, 0, 1)[..., None]
    c = np.array([112, 108, 92.]) * (1 - al) + np.array([206, 170, 150.]) * al; f = 1 + np.clip(dy * .22, -.30, .16)[None] + .08 * g - .10 * np.clip(np.sin(y * .5 + 2 * g), 0, 1); o = np.zeros((h, w, 4)); o[..., :3] = np.clip(c * f[..., None], 0, 255) * .84 + np.array([170, 160, 190]) * .16; o[..., 3] = m * 255; return o.astype(np.uint8)


def telon_bcn(w=512, h=64):
    """Barcelona a lo lejos, ya encendida: Collserola con su torre, las torres del puerto, las agujas del templo y las casas"""
    im, d = lienzo(w, h); r = np.random.RandomState(139); x = np.arange(0, w + 1, 4); y = 27 - 9 * np.sin(x / w * 2 * np.pi * 1 + .6) - 3 * np.sin(x / w * 2 * np.pi * 3); G(d, (54, 46, 78, 255), *zip(x, y), (w, h), (0, h)); c = (44, 40, 70, 255)
    R(d, 87, 1, 88.4, 24, c); R(d, 85, 8, 90.4, 13, c); G(d, c, (70, 23), (76, 16), (82, 12), (82, 23)); [R(d, a, b, a + 1.2, b + 1, (255, 90, 70, 255), True) for a, b in ((87, 1), (87, 7))]
    for a, b in ((250, 12), (255, 7), (260, 4), (265, 7), (270, 12)): G(d, (92, 70, 78, 255), (a - 2.4, h), (a - 2, b + 14), (a, b), (a + 2, b + 14), (a + 2.4, h)); R(d, a - .5, b - 1, a + .6, b + .6, (255, 214, 120, 255), True)
    for a in (400, 414): R(d, a, 8, a + 9, h, (48, 48, 80, 255)); [R(d, a + 1 + 2 * i, 10 + 3 * j, a + 2 + 2 * i, 11.4 + 3 * j, (255, 220, 150, 255), True) for i in range(4) for j in range(14) if r.rand() < .5]
    d.pieslice([318 * K, 14 * K, 332 * K, 60 * K], 180, 360, fill=(70, 60, 110, 255)); R(d, 318, 36, 332, h, (70, 60, 110, 255)); [R(d, u, v, u + 1.5, v + 1.5, ((230, 80, 110, 255), (90, 130, 240, 255))[r.randint(2)], True) for u, v in zip(r.uniform(319, 329, 34), r.uniform(20, 58, 34))]
    for y0, dy, t in ((42, 6, 58), (51, 4, 40)):
        a = 0.0
        while a < w:
            an = min(r.uniform(8, 18), w - a); an = w - a if w - a - an < 6 else an; b = y0 + r.uniform(-dy, dy); R(d, a, b, a + an, h, mul((t, t * .9, t * 1.4), r.uniform(.85, 1.2)))
            [R(d, u, v, u + 1.3, v + 1.3, mul(((255, 206, 120), (255, 232, 180), (240, 180, 90))[r.randint(3)], 1), True) for v in np.arange(b + 2, h - 2, 3.4) for u in np.arange(a + 1.4, a + an - 1.6, 2.8) if r.rand() < .42]; a += an
    a = recorta(baja(im)); a[-3:, :, 3] = 255; return a


def casas():
    """las casas encaladas de las otras etapas, al caer la noche y con alguna ventana encendida"""
    from scipy import ndimage
    a = tl.todas()['casas'][0]().copy(); g = a[..., :3].sum(2); o = a[..., :3] * np.array([.80, .70, .78]); r = np.random.RandomState(148); m, n = ndimage.label(g < 230)
    for i, q in enumerate(ndimage.find_objects(m), 1):
        h, w = q[0].stop - q[0].start, q[1].stop - q[1].start; k = m[q] == i
        if 3 < h < a.shape[0] * .30 and 3 < w < a.shape[1] * .16 and k.mean() > .5 and r.rand() < .55: o[q][k] = np.array((255, 208, 124)) * r.uniform(.85, 1)
    a[..., :3] = np.clip(o, 0, 255); return a


def al_anochecer(f, c):
    """la textura f con el color c encima"""
    def g(): a = np.array(f()); a[..., :3] = np.clip(a[..., :3] * np.array(c), 0, 255); return a
    return g


def todas():
    """{nombre: (funcion, lista 0 opaca / 1 recortada)}; lo que comparte con las otras etapas sale de sus modulos"""
    T, V, M = tm.todas(), tl.todas(), ruta_tex.todas()
    O = {q: V[q] for q in ('cuneta', 'monteB', 'pino', 'canas', 'adelfas', 'cono', 'sillarejo', 'almenas', 'teja', 'cal', 'hormigon', 'asfalto', 'huertoN', 'huertoL', 'naranjo', 'limonero', 'palmera', 'paja', 'barraca', 'telon_sierra', 'muroR', 'farola', 'cornisa', 'oro', 'pena', 'torreB', 'cupula', 'mar', 'marL', 'espuma', 'arena', 'roca', 'velero', 'latina', 'faro', 'azul', 'explanada', 'arrozal', 'espigas', 'telon_albufera', 'intempo')}
    O.update({q: M[q] for q in ('vina', 'cepas', 'tinaja', 'telon_lomas')}); n = lambda f, s: (lambda: de_noche(f, s), 0)
    O.update({'baldosa': T['baldosa'], 'rio': T['rio'] if 'rio' in T else M['rio'], 'muA': n(V['muA'][0], 141), 'muB': n(V['muB'][0], 142), 'muE': n(V['muE'][0], 143), 'casas': (casas, 0), 'telon_sierra': (al_anochecer(V['telon_sierra'][0], (.58, .50, .70)), 1), 'telon_lomas': (al_anochecer(M['telon_lomas'][0], (.80, .76, .84)), 1), 'mar': (al_anochecer(V['mar'][0], (1.5, .70, .84)), 0), 'marL': (al_anochecer(V['marL'][0], (1.1, .70, .86)), 0), 'tiendas': n(V['tiendas'][0], 145), 'hotA': n(V['hotA'][0], 146), 'telon_costa': (lambda: de_noche(V['telon_costa'][0], 147), 1), 'telon_bcn': (telon_bcn, 1),
              'papaluna': (lambda: silleria((214, 176, 122), 130, True), 0), 'almenaP': (lambda: V['almenas'][0](), 1), 'acueducto': (acueducto, 1), 'sillarT': (lambda: silleria((218, 176, 116), 140), 0), 'bera': (bera, 1), 'tarraco': (tarraco, 0), 'sitges': (sitges, 0), 'castell': (castell, 1), 'flamencos': (flamencos, 1), 'montserrat': (al_anochecer(montserrat, (.86, .78, .92)), 1), 'bcn': (lambda: tl.letras('BARCELONA'), 1),
              'bodega': (lambda: pintado('CAVES', (240, 228, 200), (112, 26, 44)), 0), 'halo': (mt.halo, 2),
              'dorA': (lambda: rotulos(('AP-7 CASTELLON', 'PENISCOLA', 'TARRAGONA', 'BARCELONA')), 0), 'dorB': (lambda: rotulos(('DELTA EBRO', 'TARRAGONA', 'ARCO DE BERA', 'SITGES')), 0), 'dorC': (lambda: rotulos(('C-32 SITGES', 'GARRAF', 'MONTSERRAT', 'BARCELONA')), 0)})
    return O


if __name__ == '__main__':
    import sys
    P = (set(tm.todas()) | set(tl.todas()) | set(ruta_tex.todas())) - {'muA', 'muB', 'muE', 'casas', 'tiendas', 'hotA', 'telon_costa', 'bodega'}; tl.muestra(todas(), P, sys.argv[1])
