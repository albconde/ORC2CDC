"""mascleta.py: LA MASCLETA DELS 16 BITS, el ninot del autor del port, en la plaza del Ayuntamiento de VALENCIA y en la meta (Rev 2.15.91). La
pieza (un relieve frontal de 8 x 6 paños sobre una peana redonda) es la de su modulo Mascleta/falla.py; las imagenes son suyas y no estan
en el repositorio: van en el paquete cifrado (paquete_rc.py) y llegan en la carpeta que diga la variable MASCLETA. Sin ellas la forma
es la misma, asi que la visibilidad ya calculada vale, con una figura y unos colores propios. Tambien el toro de la tarjeta y de la portada."""
import os
import numpy as np
from PIL import Image

FICHEROS = ('ninot.png', 'ninot_base.png', 'toro.png', 'toro_ancho.png')
TEXTURAS = ('vl_ninot', 'vl_base')
ALTO = 12.23                                                    # m, con escala 1; el radio de la peana, 4,65


def imagen(n):
    """la imagen n del autor (RGBA) o None"""
    f = os.path.join(os.environ.get('MASCLETA', ''), n)
    return np.array(Image.open(f).convert('RGBA')) if os.environ.get('MASCLETA') and os.path.isfile(f) else None


def figura():
    a = imagen('ninot.png')
    if a is not None: return a
    import ruta_tex_va as va
    q = Image.new('RGBA', (256, 512)); f = Image.fromarray(va.ninot(1)).resize((216, 512), Image.NEAREST); q.paste(f, (20, 0)); return np.array(q)


def cenefa():
    a = imagen('ninot_base.png')
    if a is not None: return a
    y, x = np.mgrid[0:64, 0:128]; r = ((x // 16 + y // 16) % 2)[..., None]; return np.dstack([np.where(r, (44, 84, 176), (246, 240, 222)), np.full((64, 128), 255)]).astype(np.uint8)


def colocar(e, centro, frente, escala=1.0):
    """centro del suelo x y z (m); frente: vector x z hacia el que mira"""
    x, z = np.asarray(frente, float); r = np.hypot(x, z); assert r > 1e-6 and escala > 0; x, z = x / r, z / r; o = np.asarray(centro, float)
    P = lambda a, h, b: o + escala * np.array([a * z + b * x, h, -a * x + b * z])
    e.prop['vl_ninot'] = figura(), 1; e.prop['vl_base'] = cenefa(), 0; previo = e.fijo; e.fijo = True; e.nodo(11)
    try:
        A = [(4.5, -.12, (.12, .15, .22)), (4.65, .18, (.96, .6, .16)), (4.38, .33, (1, 1, 1)), (4.38, 1.15, (1, 1, 1)), (4.65, 1.27, (1, .66, .23)), (4.5, 1.46, (1, .88, .62)), (0, 1.46, (.63, .37, .15))]
        for lo, hi in zip(A, A[1:]):
            p, c = [], []
            for a in np.linspace(0, 2 * np.pi, 13):
                for rad, h, k in (lo, hi): p.append(P(rad * np.sin(a), h, rad * np.cos(a))); c.append(np.array(k) * (.82 + .18 * np.cos(a + .6)))
            e.tira('vl_base', p, [(k * 7 / 12, .015 + .97 * l) for k in range(13) for l in (0, 1)] if lo[1] == .33 else [(.07, .55)] * len(p), c)
        for j in range(6):
            p, uv, c = [], [], []
            for k in range(9):
                for l in (j, j + 1): u, v = k / 8, l / 6; p.append(P((u - .5) * 8.4, 1.29 + v * 10.94, (1 - (2 * u - 1) ** 2) * (.72 + .68 * np.sin(v * np.pi)))); uv.append((.002 + .996 * u, .001 + .998 * v)); c.append([1 - .12 * (2 * u - 1) ** 2] * 3)
            e.tira('vl_ninot', p, uv, c)
    finally: e.fijo = previo


def en_marco(e, M, escala, sube=0.0):
    """en un madrid.Marco, mirando a su -z, que es de donde se viene"""
    a, b = M.p(0, 0, 0), M.p(0, 0, -1); colocar(e, a + np.array([0, sube, 0]), (b - a)[[0, 2]], escala)
