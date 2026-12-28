"""ruta_planta.py: la vegetacion de la RUTA ESPANOLA (Rev 2.15.88), dibujada hoja a hoja, sin fotos: copas en volumen (elipsoides)
iluminadas desde arriba a la izquierda, con el interior en sombra, ramas y huecos. RGBA con la fila 0 arriba; en las recortadas, lo
transparente lleva el verde de la planta, para que el filtrado no saque un borde negro."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

K = 4
SOL = np.array([-.50, -.70, .51])                               # hacia la luz: izquierda, arriba (y hacia abajo) y hacia quien mira


def lienzo(w, h, c=(0, 0, 0, 0)): im = Image.new('RGBA', (w * K, h * K), c); return im, ImageDraw.Draw(im)


def paleta(P, f):
    """color entre los tres de P (sombra, medio, luz) para f de 0 a 1"""
    P = np.asarray(P, float); f = float(np.clip(f, 0, 1)) * 2; i = min(1, int(f)); return P[i] + (P[i + 1] - P[i]) * (f - i)


def rgba(c): return tuple(int(v) for v in np.clip(c, 0, 255)) + (255,)


def reduce(im, corte=112, fondo=None, nitido=70):
    """a su tamano, con algo de nitidez; el recorte, a un bit, y lo transparente, del color de lo que tiene al lado"""
    w, h = im.width // K, im.height // K; a = np.asarray(im).astype(float); al = a[..., 3:] / 255; p = np.concatenate([a[..., :3] * al, a[..., 3:]], 2).reshape(h, K, w, K, 4).mean((1, 3)); A = p[..., 3:]; c = p[..., :3] / np.maximum(A / 255, 1e-3)
    if corte is None: o = np.asarray(Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(1, nitido, 0))); return np.dstack([o, np.full((h, w), 255, np.uint8)])
    m = A[..., 0] > corte; f = c.copy(); v = m.copy()
    for _ in range(6):                                          # se extiende el color hacia fuera
        s = np.zeros_like(f); n = np.zeros((h, w, 1))
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): q = np.roll(v, (dy, dx), (0, 1))[..., None]; s += np.roll(f, (dy, dx), (0, 1)) * q; n += q
        z = ~v & (n[..., 0] > 0); f[z] = (s / np.maximum(n, 1))[z]; v |= z
    f[~v] = c[m].mean(0) if fondo is None and m.any() else fondo or 0
    o = np.asarray(Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(1, nitido, 0))); return np.dstack([o, np.where(m, 255, 0).astype(np.uint8)])


def hoja(d, x, y, a, l, g, c, sx=1.0):
    """una hoja: un rombo de largo l y ancho g; sx, por si la textura va estirada a lo ancho"""
    ca, sa = np.cos(a), np.sin(a); d.polygon([((x + (ca * u - sa * v) * sx) * K, (y + sa * u + ca * v) * K) for u, v in ((-l / 2, 0), (0, -g / 2), (l / 2, 0), (0, g / 2))], fill=rgba(c))


def rama(d, P, g0, g1, c, sx=1.0):
    """una rama que adelgaza, con la luz a la izquierda"""
    P = np.asarray(P, float); n = 14; t = np.linspace(0, len(P) - 1, n * (len(P) - 1) + 1); Q = np.stack([np.interp(t, range(len(P)), P[:, k]) for k in (0, 1)], 1)
    for i in range(len(Q) - 1):
        g = g0 + (g1 - g0) * i / len(Q); (x0, y0), (x1, y1) = Q[i], Q[i + 1]
        for o, w, f in ((0, g, .62), (-.16 * g, g * .62, 1.0), (-.28 * g, g * .22, 1.24)): r = w / 2; d.polygon([((x + s * r + o) * K * 1.0 if sx == 1 else (x + (s * r + o) * sx) * K, y * K) for x, y, s in ((x0, y0, -1), (x0, y0, 1), (x1, y1 - .5, 1), (x1, y1 - .5, -1))], fill=rgba(np.array(c) * f))


def copa(w, h, lob, P, n=2600, ho=(4.2, 2.0), ramas=(), tronco=(112, 86, 64), sem=5, fruta=None, nf=0, rf=2.0, caida=0.0, denso=1.0, aire=0.0, sx=1.0, corte=112):
    """un arbol: lob, los elipsoides (x, y, z, rx, ry, rz; z hacia quien mira); P, sombra / medio / luz; ho, largo y ancho de la hoja;
    caida: cuanto cuelgan; aire: huecos; fruta: color de nf frutos de radio rf"""
    im, d = lienzo(w, h); r = np.random.RandomState(sem); L = np.array(lob, float); ar = (L[:, 3] * L[:, 4]) ** .8; cen = np.average(L[:, :3], axis=0, weights=ar); lo, hi = (L[:, 1] - L[:, 4]).min(), (L[:, 1] + L[:, 4]).max()
    for p, g0, g1 in ramas: rama(d, p, g0, g1, tronco, sx)
    k = r.choice(len(L), n, p=ar / ar.sum()); N = r.normal(size=(n, 3)); N /= np.linalg.norm(N, axis=1, keepdims=True); f = 1 - .34 * r.rand(n) ** 2 + .06 * r.normal(size=n); C = L[k, :3] + N * L[k, 3:] * f[:, None]
    den = np.max([1 - (((C - q[:3]) / q[3:]) ** 2).sum(1) for q in L], 0)                                       # (cuanto queda dentro de otro lobulo)
    G = C - cen; G /= np.linalg.norm(G, axis=1, keepdims=True) + 1e-6; Q = N * .62 + G * .38; luz = (Q @ SOL) * .5 + .5; luz = (luz * 1.18 - .06) * (1 - .85 * np.clip(den, 0, 1) ** .7) * (1 - .30 * (C[:, 1] - lo) / (hi - lo)); prof = (C[:, 2] - C[:, 2].min()) / np.ptp(C[:, 2])
    hue = r.normal(0, 1, len(L))[k] if aire == 0 else r.rand(n) * 0
    for i in np.argsort(C[:, 2]):
        if aire and r.rand() < aire * (1 - prof[i]): continue
        v = luz[i] * 1.12 * (.42 + .58 * prof[i]) + r.normal(0, .085); c = paleta(P, v) * (1 + .03 * hue[i]) + r.normal(0, 4, 3) * [1, 1, .6]; a = r.uniform(0, np.pi) * (1 - caida) + caida * (np.pi / 2 + r.normal(0, .35)); e = r.uniform(.75, 1.25); hoja(d, C[i, 0], C[i, 1], a, ho[0] * e, ho[1] * e, c, sx)
    if fruta is not None:
        z = r.permutation(np.where((C[:, 2] > cen[2]) & (den < .35))[0]); pu = []
        for i in z:
            x, y = C[i, 0], C[i, 1]
            if len(pu) >= nf: break
            if any(np.hypot((x - a) / sx, y - b) < rf * 1.9 for a, b in pu): continue
            pu.append((x, y)); q = .55 + .5 * luz[i]
            for o, g, e in ((0, 1.0, .62), (-.12, .84, 1.0), (-.34, .34, 1.32)): d.ellipse([(x + (o - g) * rf * sx) * K, (y + (o - g) * rf) * K, (x + (o + g) * rf * sx) * K, (y + (o + g) * rf) * K], fill=rgba(np.array(fruta, float) * e * q + (45 if e > 1.2 else 0)))
            if r.rand() < .7: hoja(d, x + r.normal(0, rf * .5), y - rf * .9, r.uniform(-.6, .6), ho[0], ho[1], paleta(P, luz[i] + .1), sx)
    return reduce(im, corte)


CITRICO = ((20, 44, 18), (58, 112, 34), (150, 186, 72))
def naranjo(): return copa(128, 128, [(64, 52, 0, 42, 36, 38), (36, 60, 8, 25, 27, 24), (92, 60, 8, 25, 27, 24), (50, 32, 10, 25, 22, 24), (82, 32, 8, 24, 22, 24), (64, 68, 20, 30, 26, 26), (62, 44, 24, 24, 20, 20)], CITRICO, 4200, (6.2, 3.0), [([(64, 128), (63, 104), (52, 78)], 10, 4), ([(65, 106), (80, 76)], 6, 3)], (118, 92, 70), 6, (255, 138, 18), 46, 3.7)
def limonero(): return copa(128, 128, [(64, 54, 0, 40, 34, 36), (34, 54, 6, 25, 24, 22), (95, 58, 8, 24, 25, 22), (46, 30, 8, 22, 20, 22), (80, 26, 8, 24, 20, 22), (66, 72, 18, 30, 22, 24), (64, 46, 24, 22, 20, 20)], ((26, 54, 18), (84, 134, 40), (182, 206, 92)), 3900, (7.0, 3.0), [([(64, 128), (66, 106), (50, 80)], 9, 4), ([(66, 108), (86, 74)], 6, 3)], (132, 108, 82), 9, (252, 222, 40), 38, 3.5)
def encina(): return copa(128, 128, [(64, 50, 0, 46, 34, 40), (32, 56, 8, 27, 24, 24), (98, 54, 8, 26, 25, 24), (46, 30, 10, 26, 21, 24), (84, 28, 6, 25, 21, 24), (64, 18, 4, 22, 14, 20), (52, 66, 20, 26, 20, 22), (84, 66, 18, 24, 19, 20)], ((22, 34, 20), (66, 88, 44), (142, 156, 86)), 4800, (4.2, 2.6), [([(66, 128), (63, 100), (42, 72)], 12, 5), ([(65, 104), (88, 70)], 8, 4)], (86, 72, 60), 11)
def olivo(): return copa(128, 128, [(62, 44, 0, 36, 28, 32), (30, 54, 8, 24, 20, 20), (98, 50, 6, 24, 21, 20), (44, 26, 8, 22, 17, 18), (82, 24, 6, 24, 17, 18), (56, 62, 16, 24, 15, 18), (84, 62, 14, 20, 14, 16)], ((52, 66, 46), (124, 140, 100), (212, 218, 182)), 3300, (6.6, 1.7), [([(60, 128), (50, 104), (56, 88), (32, 62)], 13, 4), ([(70, 128), (78, 102), (70, 88), (92, 58)], 11, 4), ([(58, 96), (64, 60)], 6, 3)], (118, 104, 86), 4, aire=.45)
def chopo(): return copa(64, 128, [(32, y, z, q, 13, q) for y, z, q in ((104, 0, 14), (88, 4, 18), (72, 0, 20), (56, 4, 19), (42, 0, 17), (28, 4, 14), (16, 0, 9), (8, 0, 5))], ((30, 54, 24), (84, 120, 46), (168, 190, 94)), 1900, (4.4, 2.6), [([(32, 128), (31, 60)], 6, 2)], (168, 160, 142), 6, caida=.3, aire=.6)
def cipres(): return copa(32, 128, [(16, y, 0, q, 13, q) for y, q in ((112, 10), (96, 12), (78, 12.5), (60, 11.5), (44, 9.5), (30, 7), (17, 4.6), (8, 2.6))], ((16, 34, 24), (46, 76, 42), (112, 136, 76)), 2300, (5.4, 1.6), [([(16, 128), (16, 110)], 4, 3)], (92, 72, 56), 7, caida=.8)


def pino():
    """el pino carrasco: varios pisos de copa abiertos, con las ramas a la vista y las agujas en manojos"""
    LB = [(64, 24, 0, 34, 15, 28), (38, 34, 10, 24, 12, 20), (92, 32, 8, 25, 12, 20), (62, 13, 6, 22, 10, 18), (24, 50, 4, 20, 9.5, 16), (104, 50, 6, 20, 10, 16), (62, 44, 16, 25, 11, 18), (44, 62, 12, 17, 8, 12), (86, 63, 10, 17, 8, 12)]
    im, d = lienzo(128, 128); r = np.random.RandomState(8); T = (142, 98, 72); P = ((22, 42, 22), (72, 108, 48), (164, 188, 92))
    for p, a, b in (([(66, 128), (62, 92), (66, 58), (62, 20)], 9.5, 3), ([(63, 84), (44, 66), (24, 52)], 4.5, 2), ([(65, 78), (86, 66), (104, 52)], 4.5, 2), ([(65, 60), (40, 38)], 4, 2), ([(65, 56), (92, 36)], 4, 2)): rama(d, p, a, b, T)
    M = []
    for x, y, z, rx, ry, rz in LB:
        for _ in range(int(rx * ry * .20)): N = r.normal(size=3); N[1] -= .25; N /= np.linalg.norm(N); M.append((np.array([x, y, z]) + N * [rx, ry, rz] * r.uniform(.6, 1.0), N, (y - ry * 1.1)))
    M.sort(key=lambda m: m[0][2]); z0, z1 = M[0][0][2], M[-1][0][2]
    for c, N, _ in M:
        lu = (N @ SOL * .5 + .5) * (.5 + .5 * (c[2] - z0) / (z1 - z0))
        for i in range(17): a = r.uniform(-np.pi, 0) if i > 5 else r.uniform(0, np.pi); l = r.uniform(3.6, 6.4); hoja(d, c[0] + np.cos(a) * l * .45, c[1] + np.sin(a) * l * .4, a, l, 1.05, paleta(P, lu * (1.12 if a < 0 else .5) + r.normal(0, .07)))
    return reduce(im)


def palmera(w=128, h=128):
    """una palmera datilera (64 x 128, al doble de ancho): tronco con las cicatrices de las hojas, faldon de palmas secas, dos coronas de
    palmas arqueadas con sus foliolos y los racimos de datiles"""
    im, d = lienzo(w, h); r = np.random.RandomState(12); cx, cy = 32.0, 29.0; pt = lambda x, y: (x * 2 * K, y * K)
    for y in np.arange(32, 128, 1.0):
        g = 2.0 + .5 * (y - 32) / 96 + (.5 if y > 120 else 0); x = cx + .5 * np.sin((y - 30) / 30)
        for u in np.linspace(-1, .8, 10): f = .52 + .62 * np.sqrt(max(0, 1 - (u + .42) ** 2 / 1.9)); d.rectangle([*pt(x + u * g, y), *pt(x + (u + .2) * g, y + 1)], fill=rgba(np.array((158, 124, 88)) * f))
    for j, y in enumerate(np.arange(33, 127, 2.9)):
        for q in (-1, 0, 1): x = cx + .5 * np.sin((y - 30) / 30) + q * 1.5 + (j % 2) * .75; d.polygon([pt(x - .8, y), pt(x + .7, y), pt(x, y + 2.1)], fill=rgba(np.array((104, 78, 54)) * r.uniform(.8, 1.1))); d.line([pt(x - .8, y - .2), pt(x + .7, y - .2)], fill=(196, 160, 118, 255), width=2)
    def palma(a, L, cae, P, luz, sec=False):
        t = np.linspace(0, 1, 34); X = cx + np.cos(a) * L * (t - .10 * t * t); Y = cy - np.sin(a) * L * .84 * t + cae * t * t
        for j in range(3, 34):
            q = np.array([X[j] - X[j - 1], Y[j] - Y[j - 1]]); q /= np.hypot(*q) + 1e-6; n = np.array([-q[1], q[0]]); l = (4.0 if sec else 7.4) * np.sin(np.pi * (.12 + .82 * j / 34)) ** .7
            for sg in (-1, 1): v = n * sg * .55 + q * .66 + [0, .30 + .22 * t[j]]; v /= np.hypot(*v); b = np.array([X[j], Y[j]]); e = b + v * l; m = b + v * l * .45 + n * sg * .5; up = -v[1] * .5 + .5; c = paleta(P, luz * (.55 + .6 * up) + (.10 if sg * n[1] < 0 else -.10) + r.normal(0, .06)); d.polygon([pt(*(b - q * .55)), pt(*(m + q * .4)), pt(*e), pt(*(m - q * .55)), pt(*(b + q * .4))], fill=rgba(c))
        d.line([pt(x, y) for x, y in zip(X, Y)], fill=rgba(paleta(P, luz + .35)), width=int(.9 * K))
    V = ((24, 46, 20), (74, 114, 40), (174, 196, 92)); S = ((84, 60, 34), (150, 116, 68), (196, 164, 106))
    for a in np.linspace(-1.25, -.55, 5): palma(a, 13, 6, S, .5, True); palma(np.pi - a, 13, 6, S, .36, True)
    for a in (-.50, -.05, .42, .92, 1.40): palma(a, 27, 7, V, .30); palma(np.pi - a, 27, 7, V, .36)
    for x, y in ((27.6, 33), (36.2, 34), (30.4, 36), (34, 36.5)):
        d.line([pt(cx, 28), pt(x, y)], fill=(214, 168, 72, 255), width=K)
        for _ in range(26): u, v = x + r.normal(0, .9), y + r.uniform(-1, 5); d.ellipse([*pt(u - .5, v - .8), *pt(u + .5, v + .8)], fill=rgba(np.array((214, 126, 40)) * r.uniform(.65, 1.2)))
    for a in (-.26, .18, .66, 1.18): palma(a + r.normal(0, .05), r.uniform(30, 33), 15 - 4 * np.sin(a), V, .62); palma(np.pi - a + r.normal(0, .05), r.uniform(30, 33), 15 - 4 * np.sin(a), V, .74)
    return reduce(im, 88)


# ---------------------------------------------------------------- matas, filas y canas (casan a lo ancho)
def seguida(w, h, mata, n, sem=3, corte=112):
    """una franja que se repite: n plantas; mata(d, x, r) dibuja una y se repite a los dos lados"""
    im, d = lienzo(w, h); r = np.random.RandomState(sem)
    for i in range(n): x = r.uniform(0, w); s = r.randint(1 << 30); [mata(d, x + g, np.random.RandomState(s), i / n) for g in (-w, 0, w)]
    return reduce(im, corte)


def canas():
    P = ((70, 84, 34), (148, 162, 74), (224, 222, 142))
    def una(d, x, r, q):
        al = r.uniform(40, 60) * (.8 + .2 * q); t = r.normal(0, 4); f = .25 + .5 * q; Y = np.linspace(64, 64 - al, 7); X = x + t * ((64 - Y) / al) ** 2; d.line([(a * K, b * K) for a, b in zip(X, Y)], fill=rgba(paleta(P, f + .1)), width=int(1.3 * K))
        for i in range(1, 7): sg = 1 if i % 2 else -1; l = r.uniform(9, 15); [hoja(d, X[i] + sg * l * u * .8, Y[i] - 2 + 7 * (u - .35) ** 2 * 2.2, sg * (-.5 + 1.5 * u), l * .55, 2.8 * (1.2 - u), paleta(P, f + r.normal(.05, .12))) for u in (.18, .5, .82)]
        if r.rand() < .32:
            for _ in range(26): v = r.rand(); hoja(d, X[-1] + r.normal(0, 1.5 * (1 - v) + .3), Y[-1] - 8 * v + 4, 1.5 + r.normal(0, .3), 3, 1, np.array((214, 190, 148)) * r.uniform(.75, 1.15))
    return seguida(128, 64, una, 96, 4, 96)


def adelfas():
    P = ((30, 50, 26), (84, 118, 56), (170, 190, 104)); F = ((236, 84, 134), (250, 240, 242), (244, 138, 172))
    def una(d, x, r, q):
        c = F[r.randint(3)]; X = r.normal(0, 9, 150); Y = 64 - np.abs(r.normal(0, 1, 150)) * 20 - 4
        for a, b in zip(X, np.clip(Y, 14, 64)): hoja(d, x + a, b, np.pi / 2 + a * .05 + r.normal(0, .4), 8, 2.1, paleta(P, .2 + .55 * (64 - b) / 50 + .2 * q - .012 * a + r.normal(0, .08)))
        for _ in range(9):
            u, v = x + r.normal(0, 9), r.uniform(12, 38)
            for k in range(5): a = k * 1.257; d.ellipse([(u + 1.5 * np.cos(a) - 1.4) * K, (v + 1.4 * np.sin(a) - 1.3) * K, (u + 1.5 * np.cos(a) + 1.4) * K, (v + 1.4 * np.sin(a) + 1.3) * K], fill=rgba(np.array(c) * r.uniform(.84, 1.05)))
            d.ellipse([(u - .7) * K, (v - .7) * K, (u + .7) * K, (v + .7) * K], fill=(250, 214, 120, 255))
    return seguida(128, 64, una, 13, 5)


def cepas():
    """la fila de vides: troncos retorcidos y los pampanos, con algun racimo"""
    P = ((40, 62, 20), (104, 142, 42), (196, 204, 94))
    im, d = lienzo(128, 64); r = np.random.RandomState(7)
    for x in (16, 48, 80, 112): rama(d, [(x + 1, 64), (x - 2, 52), (x + 1, 38)], 4.6, 2.6, (104, 80, 60))
    for q in np.linspace(0, 1, 760):
        i = r.randint(4); x = 16 + 32 * i + r.normal(0, 10.5); y = 33 + r.normal(0, 8.5) + abs(x - 16 - 32 * i) * .35; y = min(y, 52)
        for g in (-128, 0, 128):
            a = r.uniform(0, 3.1); c = paleta(P, .12 + .52 * q + (30 - y) * .012 + r.normal(0, .08)); hoja(d, x + g, y, a, 5.4, 4.4, c); hoja(d, x + g, y, a + 1.3, 4.6, 3.4, c * 1.06)
        if r.rand() < .05:
            for _ in range(7): u, v = x + r.normal(0, 1.3), min(y + 3 + r.uniform(-1, 4), 58); c = rgba(np.array((84, 44, 92)) * r.uniform(.8, 1.5)); [d.ellipse([(u + g - 1.1) * K, (v - 1.1) * K, (u + g + 1.1) * K, (v + 1.1) * K], fill=c) for g in (-128, 0, 128)]
    return reduce(im)


def girasoles():
    P = ((44, 70, 22), (100, 142, 46), (182, 200, 92))
    def una(d, x, r, q):
        y = 32 - 14 * (1 - q) + r.normal(0, 3); d.line([(x * K, 64 * K), ((x + 1) * K, y * K)], fill=rgba(paleta(P, .4)), width=int(1.6 * K))
        for v in np.arange(y + 9, 64, 5.5): s = r.choice((-1, 1)); hoja(d, x + s * 4.2, v, s * .45, 10, 6, paleta(P, .25 + .5 * q + r.normal(0, .1) - (v - y) * .008)); hoja(d, x - s * 3.6, v + 2, -s * .4, 9, 5.4, paleta(P, .2 + .4 * q - (v - y) * .006))
        R = 5.0 + 1.9 * q
        for cap, (e, f) in enumerate(((1.0, .84), (.84, 1.04))):
            for k in range(15): a = k * 2 * np.pi / 15 + cap * .2; hoja(d, x + R * .66 * e * np.cos(a), y + R * .66 * e * np.sin(a), a, R * .78, R * .36, np.array((252, 194, 24)) * f * (1.05 - .14 * np.sin(a)))
        d.ellipse([(x - R * .46) * K, (y - R * .46) * K, (x + R * .46) * K, (y + R * .46) * K], fill=(74, 44, 22, 255)); d.ellipse([(x - R * .34) * K, (y - R * .36) * K, (x + R * .14) * K, (y + R * .12) * K], fill=(116, 74, 34, 255))
    return seguida(128, 64, una, 34, 3)


# ---------------------------------------------------------------- el suelo visto desde arriba (casa por los cuatro lados)
def vueltas(x, y, n, m): return [(x + a, y + b) for a in ((0, n) if x < m else (0, -n) if x > n - m else (0,)) for b in ((0, n) if y < m else (0, -n) if y > n - m else (0,))]


def hierba(base, P, cuantas=1500, sem=3, l=5.0, manchas=.55):
    """matas de hierba sobre un suelo: base, la textura; P, sus colores; manchas: cuanto se juntan"""
    from ruta_tex import ruido
    n = base.shape[0]; im = Image.fromarray(base).resize((n * K, n * K), Image.BICUBIC); d = ImageDraw.Draw(im); r = np.random.RandomState(sem); g = ruido(n, ((7, 1.0), (18, .8)), sem + 40); i = 0
    while i < cuantas:
        x, y = r.uniform(0, n, 2)
        if g[int(y) % n, int(x) % n] < r.uniform(-1, 1) * manchas + .05 and r.rand() < .85: continue
        i += 1; k = r.uniform(.25, .9); A = r.uniform(-.9, .9, 5) - np.pi / 2
        for u, v in vueltas(x, y, n, 8):
            hoja(d, u + 1, v + .8, 0, l * .9, l * .4, np.array(P[0]) * .9)
            for j, a in enumerate(A): hoja(d, u + np.cos(a) * l * .4, v + np.sin(a) * l * .4, a, l, l * .26, paleta(P, k + .1 * (j % 3 - 1)))
    return reduce(im, None)


def plantel(tierra, P, pos, rad, n=128, hojas=150, ho=(5, 2.6), sem=3, fruta=None, nf=0, rf=1.8, centro=None):
    """matas o copas vistas desde arriba, con su sombra en el suelo: pos, los centros"""
    im = Image.fromarray(tierra).resize((n * K, n * K), Image.BICUBIC); d = ImageDraw.Draw(im); r = np.random.RandomState(sem)
    for x, y in pos:                                            # la sombra, corrida hacia la derecha y abajo
        for _ in range(int(hojas * .5)):
            a, m = r.uniform(0, 6.28), rad * 1.02 * np.sqrt(r.rand()); X, Y = (x + rad * .30 + m * np.cos(a)) % n, (y + rad * .34 + m * np.sin(a)) % n; q = im.getpixel((int(X * K) % (n * K), int(Y * K) % (n * K)))
            for u, v in vueltas(X, Y, n, 8): hoja(d, u, v, r.uniform(0, 3), ho[0] * 1.5, ho[1] * 2, np.minimum(np.array(q[:3]), tierra[..., :3].mean((0, 1)) * .56))
    for x, y in pos:
        o = np.sqrt(np.sort(r.rand(hojas))[::-1])
        for m in o:
            a = r.uniform(0, 6.28); e = m * rad * r.uniform(.9, 1.08); N = np.array([m * np.cos(a), m * np.sin(a), np.sqrt(max(0, 1 - m * m))]); c = paleta(P, (N @ np.array([-.5, -.5, .7])) * .62 + .22 + r.normal(0, .09)); t = a + r.normal(0, .6)
            for u, v in vueltas((x + e * np.cos(a)) % n, (y + e * np.sin(a)) % n, n, 9): hoja(d, u, v, t, *ho, c)
        for _ in range(nf):
            a, m = r.uniform(0, 6.28), rad * .92 * np.sqrt(r.rand())
            for u, v in vueltas((x + m * np.cos(a)) % n, (y + m * np.sin(a)) % n, n, 6): [d.ellipse([(u + q - g) * K, (v + q - g) * K, (u + q + g) * K, (v + q + g) * K], fill=rgba(np.array(fruta) * f)) for q, g, f in ((0, rf, .66), (-rf * .15, rf * .8, 1.0), (-rf * .35, rf * .3, 1.25))]
        if centro is not None:
            for u, v in vueltas(x % n, y % n, n, 8): d.ellipse([(u - rad * .4) * K, (v - rad * .4) * K, (u + rad * .4) * K, (v + rad * .4) * K], fill=rgba(centro))
    return reduce(im, None)


def rejilla(kx, ky, n=128, tres=True, mueve=0.0, sem=1):
    r = np.random.RandomState(sem); return [((i + .5) * n / kx + r.normal(0, mueve), ((j + .5 + (i % 2) * .5 * tres) * n / ky + r.normal(0, mueve)) % n) for i in range(kx) for j in range(ky)]


def seto():
    P = ((22, 42, 20), (66, 102, 46), (138, 164, 80)); r = np.random.RandomState(31); im, d = lienzo(64, 64, rgba(P[0]))
    for q in np.linspace(0, 1, 2300): x, y = r.uniform(0, 64, 2); [hoja(d, u, v, r.uniform(0, 3.1), 4, 2.4, paleta(P, .12 + .62 * q + r.normal(0, .12))) for u, v in vueltas(x, y, 64, 5)]
    return reduce(im, None)
