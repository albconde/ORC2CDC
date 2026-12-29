"""ruta_tex_pz.py: texturas de las piezas comunes de la RUTA ESPANOLA (ruta_piezas.py): el cuerpo de campanas, la puerta y el muro con
saeteras de los castillos, los arcos y la rueda de la noria, los focos del estadio y las atracciones de Salou. Dibujadas aqui, sin fotos
ni marcas. RGBA con la fila 0 arriba, como las de ruta_tex.py."""
import numpy as np
from madrid_tex import R, K, baja, lienzo, mul, liso
from madrid_tex3 import Relieve, tono, sillares
from ruta_tex import recorta

PIEDRA = (196, 170, 128)
BRONCE = (150, 112, 56)


def cuerpo_campanas(w=64, h=64):
    """un lado del cuerpo de campanas: dos arcos con su campana, las impostas y la cornisa"""
    c = (206, 182, 142); q = Relieve(w, h, c, semilla=301); sillares(q, 0, 0, w, h, c, 9, 5, junta=.4, var=.09)
    for y in (0, 56): q.R(0, y, w, y + 7, tono(c, 1.12), 12)
    for x in (19, 45):
        q.E(x, 25, 10.4, 10.4, tono(c, 1.14), 7); q.R(x - 10.4, 25, x + 10.4, 56, tono(c, 1.06), 7); q.E(x, 25, 8, 8, (42, 38, 40), -20); q.R(x - 8, 25, x + 8, 56, (42, 38, 40), -20)
        q.R(x - 8, 23, x + 8, 25, (92, 64, 44), -8); q.P([(x - 2.4, 26), (x + 2.4, 26), (x + 3.6, 36), (x + 6, 41), (x - 6, 41), (x - 3.6, 36)], BRONCE, -6); q.R(x - 2.6, 27, x - 1.4, 39, tono(BRONCE, 1.4), -5); q.E(x, 42, 1.3, 1.3, (70, 54, 36), -6)
    return q.textura(suciedad=.2)


def porton(w=64, h=64):
    """la puerta: el arco de dovelas, los herrajes y el escudo liso encima"""
    c = (190, 164, 124); q = Relieve(w, h, c, semilla=302); sillares(q, 0, 0, w, h, c, 10, 6, junta=.5, var=.1); r0, r1, y = 25, 17.5, 32
    for i in range(13):
        a, b = np.pi * i / 13, np.pi * (i + .9) / 13; q.P([(32 + r * np.cos(x), y - r * np.sin(x)) for r, x in ((r1, a), (r0, a), (r0, b), (r1, b))], tono(c, 1.02 + .14 * (i % 2)), 8)
    q.E(32, y, r1, r1, (74, 50, 34), -20); q.R(32 - r1, y, 32 + r1, h, (74, 50, 34), -20); q.R(31.4, y - r1, 32.6, h, (34, 24, 18), -22)
    for v in range(20, 62, 7): [q.E(x, v, .9, .9, (150, 140, 120), -17) for x in range(18, 48, 5) if (x - 32) ** 2 + min(0, v - y) ** 2 < 250]
    return q.textura(suciedad=.24)


def saeteras(n=128):
    """el muro del castillo de cerca: mamposteria, sillares en las hiladas maestras y unas pocas saeteras y ventanas"""
    from ruta_tex import sillarejo
    a = np.array(sillarejo(PIEDRA, n)).astype(float); y = np.arange(n)[:, None, None]; r = np.random.RandomState(303); a[..., :3] *= 1 + .07 * np.sin(y / n * 2 * np.pi)
    for x in range(0, n, 3): a[:, x:x + 3, :3] *= 1 - .10 * r.rand() ** 3
    for x, v, w, h in ((30, 26, 3, 14), (94, 88, 3, 14)): a[v - 2:v + h + 2, x - 2:x + w + 2, :3] = np.array(PIEDRA) * 1.08; a[v:v + h, x:x + w, :3] = (38, 34, 32)
    a[84:98, 26:36, :3] = np.array(PIEDRA) * 1.1; a[86:98, 28:34, :3] = (40, 36, 36); a[86:98, 31, :3] = np.array(PIEDRA) * .95
    return np.clip(a, 0, 255).astype(np.uint8)


def arcos(w=64, h=64):
    """un arco del acueducto de la huerta, calado"""
    c = (200, 164, 118); q = Relieve(w, h, c, semilla=304); sillares(q, 0, 0, w, h, c, 8, 4, junta=.5, var=.12); q.R(0, 0, w, 5, tono(c, 1.12), 10); q.R(0, 12, w, 14, tono(c, 1.08), 7)
    q.E(32, 40, 25, 24, tono(c, 1.14), 6); q.quita('E', 32, 40, 21, 20); q.quita('R', 11, 40, 53, 65); [q.R(x, 39, x + 8, 42, tono(c, 1.1), 8) for x in (3, 53)]; return recorta(q.textura(suciedad=.25))


def rueda_noria(n=128):
    """la rueda, de lado: dos llantas, dieciseis radios con sus riostras y los cangilones"""
    y, x = (np.mgrid[0:n * 3, 0:n * 3] / (n * 3 - 1.0) * 2 - 1); r = np.hypot(x, y); a = np.arctan2(y, x); m = np.zeros(r.shape, bool); g = np.zeros(r.shape)
    def pon(q, v): m[q] = True; g[q] = v
    for k in range(16):
        b = k * np.pi / 8; u, v = x * np.cos(b) + y * np.sin(b), -x * np.sin(b) + y * np.cos(b); pon((abs(v) < .017) & (u > .05) & (u < .9), .92 + .1 * (k % 2)); pon((abs(v) < .034) & (u > .84) & (u < .995), .74)
        c = np.cos(b + np.pi / 16); s = np.sin(b + np.pi / 16); pon((abs(x * c + y * s - .575) < .014) & (abs(-x * s + y * c) < .125), .8)
    for r0, r1, v in ((.80, .855, 1.0), (.91, .94, .85), (0, .13, .9), (0, .045, .35)): pon((r > r0) & (r < r1), v)
    o = np.zeros((n * 3, n * 3, 4)); o[..., :3] = np.array([134, 96, 62.]) * (g * (1 + .10 * np.sin(a * 41 + r * 60)))[..., None]; o[..., 3] = m * 255; return recorta(o.reshape(n, 3, n, 3, 4).mean((1, 3)).astype(np.uint8), 100)


def focos_estadio(w=64, h=32):
    """el panel de una torre de luz: cinco filas de proyectores en su bastidor"""
    im, d = lienzo(w, h, (62, 66, 74, 255))
    for j in range(4):
        for i in range(8): x, y = 4 + i * 8, 4 + j * 8; d.ellipse([(x - 3.2) * K, (y - 3.2) * K, (x + 3.2) * K, (y + 3.2) * K], fill=(196, 200, 204, 255)); d.ellipse([(x - 2.5) * K, (y - 2.5) * K, (x + 2.5) * K, (y + 2.5) * K], fill=(255, 250, 226, 255))
    return baja(im)


# ---------------------------------------------------------------- las atracciones
def caballete(c, w=64, h=64, cruz=True):
    """los apoyos de una montana rusa: los pies derechos, los travesanos y alguna riostra"""
    im, d = lienzo(w, h); q = tuple(c); L = lambda k, a, b, f=1.0: d.line([a[0] * K, a[1] * K, b[0] * K, b[1] * K], fill=mul(q, f), width=max(1, int(k * K)))
    for x in (8, 40): L(3.4, (x, 0), (x, h), 1.0); L(1.2, (x + 1.4, 0), (x + 1.4, h), .72)
    for y in (6, 38): L(2.0, (8, y), (40, y), .92)
    if cruz: L(1.7, (8, 38), (40, 6), .84); L(1.7, (8, 38), (40, 70), .84); L(1.7, (8, -26), (40, 6), .84)
    return recorta(baja(im), 96)


def via(c, luz_=None, w=32, h=32):
    """la via: los dos carriles, el tubo y, de noche, sus bombillas"""
    im, d = lienzo(w, h, mul(c, .62)); R(d, 0, 0, w, 7, mul(c, 1.12)); R(d, 0, 25, w, 32, mul(c, 1.0)); [R(d, x, 0, x + 3, h, mul(c, .9)) for x in (2, 13, 24)]
    if luz_: [d.ellipse([(x - 4) * K, 1 * K, (x + 4) * K, 9 * K], fill=tuple(luz_) + (255,)) for x in (8, 24)]
    return baja(im)


def parque(w=256, h=64):
    """el pie del parque, de lejos y al anochecer: pinos, tejados de colores, una pagoda y las luces de los paseos"""
    im, d = lienzo(w, h); r = np.random.RandomState(305); E = lambda x, y, a, b, c: d.ellipse([(x - a) * K, (y - b) * K, (x + a) * K, (y + b) * K], fill=c)
    for x, an, al, c in ((22, 16, 22, (186, 96, 70)), (64, 22, 18, (206, 176, 124)), (128, 14, 26, (176, 60, 52)), (168, 24, 17, (120, 150, 160)), (214, 18, 24, (214, 160, 84))):
        R(d, x - an / 2, h - al, x + an / 2, h, mul(c, .8)); d.polygon([((x - an / 2 - 2) * K, (h - al) * K), (x * K, (h - al - 9) * K), ((x + an / 2 + 2) * K, (h - al) * K)], fill=mul(c, .55)); [R(d, u, v, u + 1.8, v + 2.6, (255, 214, 130, 255)) for u in np.arange(x - an / 2 + 2, x + an / 2 - 2, 4) for v in np.arange(h - al + 3, h - 6, 5.5) if r.rand() < .7]
    for i, (a, y) in enumerate(((11, 38), (8.4, 28), (6, 19))): d.polygon([((96 - a - 3) * K, y * K), ((96 - a * .5) * K, (y - 6) * K), ((96 + a * .5) * K, (y - 6) * K), ((96 + a + 3) * K, y * K)], fill=(196, 52, 44, 255)); R(d, 96 - a * .7, y, 96 + a * .7, y + 5, (250, 206, 120, 255))
    R(d, 88, 38, 104, h, (170, 60, 50, 255)); R(d, 95.4, 6, 96.6, 14, (240, 200, 90, 255))
    for _ in range(210): x, k = r.uniform(-2, w + 2), r.uniform(3.4, 6.6); y = h - r.uniform(0, 13); E(x, y, k, k * .85, mul((52, 78, 48), r.uniform(.7, 1.25)))
    for _ in range(80): x, y = r.uniform(0, w), h - r.uniform(1, 20); E(x, y, .9, .9, ((255, 220, 130, 255), (255, 250, 220, 255), (255, 150, 90, 255), (130, 220, 255, 255))[r.randint(4)])
    return recorta(baja(im))


def todas():
    """{nombre: (funcion, lista)}: las ponen todas las etapas (ruta.propias); la que no se usa no va al fichero"""
    return {'cuerpoC': (cuerpo_campanas, 0), 'porton': (porton, 0), 'muroS': (saeteras, 0), 'arcosN': (arcos, 1), 'ruedaN': (rueda_noria, 1), 'focosE': (focos_estadio, 0),
            'pvA': (lambda: caballete((232, 236, 240)), 1), 'pvB': (lambda: caballete((58, 128, 150), cruz=False), 1), 'pvC': (lambda: caballete((206, 44, 38)), 1), 'viaA': (lambda: via((226, 240, 246), (255, 250, 226)), 0), 'viaB': (lambda: via((214, 44, 40), (255, 214, 150)), 0), 'viaC': (lambda: via((96, 98, 108), (255, 120, 90)), 0), 'parque': (parque, 1)}


LUZ = ('cuerpoC', 'porton', 'muroS', 'pvA', 'pvB', 'pvC')         # con focos al anochecer
PROPIA = ('viaA', 'viaB', 'viaC', 'parque')                       # con luz propia


if __name__ == '__main__':
    import sys, ruta_tex_lv as tl; tl.muestra(todas(), set(), sys.argv[1])
