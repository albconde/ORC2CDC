"""ruta_falla.py: la falla de la plaza del Ayuntamiento de VALENCIA (Rev 2.15.90, con la composicion que pidio el autor del port): el erizo azul
saltando por el aro de oro con la traca, el luchador de la cinta en su bidon, el ninja de blanco sobre el tejado, el enano del hacha a lomos
del dragon azul, y la peana de azulejos. Esculpida aqui con elipsoides, tubos y conos pintados, sin ninguna imagen ni modelo ajeno.
Las medidas van sobre un plano de frente de 1024 x 1536 unidades (x, y hacia abajo) y z en metros (- hacia quien mira)."""
import numpy as np
from madrid import SOL

U = .0315                                                       # m por unidad del plano
AZ, PIEL, BLANCO, ROJO, ORO = (34, 62, 186), (246, 192, 146), (250, 248, 242), (206, 28, 36), (250, 190, 44)
NEGRO, HUMO, TELA, HUESO = (24, 24, 32), (176, 164, 196), (240, 234, 220), (246, 232, 196)


class Taller:
    def __init__(s, e, M, k=1.0): s.e = e; s.M = M; s.k = k * U; s.nv = 0
    def q(s, x, y, z=0.0): return np.array([(x - 495) * s.k, (1480 - y) * s.k, z * s.k / U])
    def pon(s, P, N, c):
        """una tira: P y N en el marco (x a la derecha, y arriba, z al fondo)"""
        P, N = np.asarray(P), np.asarray(N); M = s.M; ex, ez = M.ex, M.ez; W = np.stack([M.o[0] + P[:, 0] * ex[0] + P[:, 2] * ez[0], M.y + P[:, 1], M.o[1] + P[:, 0] * ex[1] + P[:, 2] * ez[1]], 1)
        n = np.stack([N[:, 0] * ex[0] + N[:, 2] * ez[0], N[:, 1], N[:, 0] * ex[1] + N[:, 2] * ez[1]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        l = .60 + .22 * np.maximum(0, n @ SOL) + .12 * n[:, 1] + .20 * np.maximum(0, -N[:, 2] / (np.linalg.norm(N, axis=1) + 1e-9)) + .08 * np.maximum(0, -N[:, 0]); c = np.asarray(c, float) / 255; c = c if c.ndim == 2 else np.broadcast_to(c, (len(P), 3))
        s.e.tira('carton', W, W[:, [0, 1]] / 6, np.clip(c * np.clip(l, .42, 1.06)[:, None], 0, 1)); s.nv += len(P)
    def malla(s, A, N, c):
        """anillos A (n x m x 3), cerrados: una sola tira. Sin lo que mira hacia atras: a la falla se llega de frente"""
        P, Q, K = [], [], []; n, m = A.shape[:2]; c = np.asarray(c, float); c = np.broadcast_to(c, (n, 3)) if c.ndim == 1 else c
        for i in range(n - 1):
            z = N[i:i + 2, :, 2] / (np.linalg.norm(N[i:i + 2], axis=2) + 1e-9); ve = (np.minimum(z, np.roll(z, -1, 1)).min(0) < .45); j0 = next((j for j in range(m) if ve[j] and not ve[j - 1]), 0); L = []
            for j in range(m):
                j = j0 + j
                if not ve[j % m]: continue
                q = [(i + o, w % m) for w in (j, j + 1) for o in (0, 1)]
                if L and L[-1] == q[1]: L += q[2:]
                else: L += ([L[-1], q[0]] if L else []) + q
            if not L: continue
            if P: L = [last, L[0]] + L
            last = L[-1]; P += [A[a, b] for a, b in L]; Q += [N[a, b] for a, b in L]; K += [c[a] for a, _b in L]
        if not P: return
        s.pon(P, Q, K)
    def el(s, x, y, z, a, b, c, col, giro=0.0, n=8, m=5, vuelta=0.0):
        """elipsoide de semiejes a, b (unidades del plano) y c (m, de fondo), girado en el plano (grados) y alrededor de la vertical"""
        n, m = (min(n, 6), min(m, 4)) if max(a, b) < 34 else (n, m); g, w = np.radians(giro), np.radians(vuelta); R = np.array([[np.cos(g), np.sin(g), 0], [-np.sin(g), np.cos(g), 0], [0, 0, 1]]); R = R @ np.array([[np.cos(w), 0, np.sin(w)], [0, 1, 0], [-np.sin(w), 0, np.cos(w)]]); r = np.array([a * s.k, b * s.k, c * s.k / U]); o = s.q(x, y, z)
        A = np.array([[(np.sin(f) * np.cos(t), np.cos(f), np.sin(f) * np.sin(t)) for t in np.arange(n) * 2 * np.pi / n] for f in np.linspace(0, np.pi, m)]); s.malla(o + (A * r) @ R.T, (A / r) @ R.T, col)
    def tubo(s, L, col, n=6):
        """tubo por los puntos L = (x, y, z, radio); radio 0: punta"""
        n = min(n, 5 if max(p[3] for p in L) < 17 else n); C = np.array([s.q(*p[:3]) for p in L]); r = np.array([p[3] for p in L]) * s.k; T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9; A, N = [], []
        for i in range(len(C)):
            u = np.cross(T[i], [0, 0, 1.0]); u = u / np.linalg.norm(u) if np.linalg.norm(u) > .05 else np.array([1.0, 0, 0]); v = np.cross(T[i], u); q = np.array([np.cos(t) * u + np.sin(t) * v for t in np.arange(n) * 2 * np.pi / n]); A.append(C[i] + q * r[i]); N.append(q)
        s.malla(np.array(A), np.array(N), col)
    def cono(s, x0, y0, z0, r, x1, y1, z1, col, n=5, comba=(0, 0)):
        """una punta, con algo de comba"""
        xm, ym = (x0 + x1) / 2 + comba[0], (y0 + y1) / 2 + comba[1]; s.tubo([(x0, y0, z0, r), (xm, ym, (z0 + z1) / 2, r * .62), (x1, y1, z1, 0)] if n > 4 or any(comba) else [(x0, y0, z0, r), (x1, y1, z1, 0)], col, n)
    def aro(s, x, y, z, R, r, col, n=20, m=6, plano=0.0):
        """un toro de frente (plano 0) o tumbado (1)"""
        o = s.q(x, y, z); R, r = R * s.k, r * s.k; A, N = [], []
        for f in np.linspace(0, 2 * np.pi, n + 1): d = np.array([np.cos(f), np.sin(f), 0]) if not plano else np.array([np.cos(f), 0, np.sin(f)]); w = np.array([0, 0, 1.0]) if not plano else np.array([0, 1.0, 0]); q = np.array([np.cos(t) * d + np.sin(t) * w for t in np.arange(m) * 2 * np.pi / m]); A.append(o + R * d + r * q); N.append(q)
        s.malla(np.array(A), np.array(N), col)
    def ojos(s, x, y, z, a, d, col=(40, 40, 60), mira=(0, 0), b=1.25):
        for sg in (-1, 1): s.el(x + sg * d, y, z, a, a * b, a * U * .7, (252, 252, 250), n=6, m=4); s.el(x + sg * d + mira[0], y + mira[1], z - a * U * .55, a * .42, a * .5 * b, a * U * .3, col, n=5, m=3)
    def boca(s, x, y, z, a, b): s.el(x, y, z, a, b, a * U * .5, (110, 16, 26), n=7, m=4); s.el(x, y - b * .62, z - a * U * .36, a * .72, b * .26, a * U * .22, BLANCO, n=5, m=3)
    def chispa(s, x, y, z, r, n=8):
        for i in range(n): f = i * 2 * np.pi / n + .2; L = r * (1 if i % 2 else .66); s.cono(x, y, z, r * .24, x + L * np.cos(f), y + L * np.sin(f), z - .2, (255, 226, 96) if i % 2 else (255, 168, 40), 3)


def erizo(t, dx=0, dy=0):
    """el erizo, con su aro"""
    T = Taller(t.e, t.M, t.k / U); q0 = T.q; T.q = lambda x, y, z=0.0: q0(x + dx, y + dy, z); e = t.e
    e.nodo(11); T.aro(460, 292, .4, 232, 25, ORO, 22, 6); e.nodo(11)
    for x0, y0, r, x1, y1, z, c in ((452, 150, 62, 352, 104, .4, (4, -26)), (436, 186, 70, 292, 232, .6, (8, -40)), (444, 236, 60, 336, 338, .6, (-6, -10)), (480, 128, 54, 404, 76, .9, (10, -14)), (420, 296, 28, 356, 330, .2, (0, 0))): T.cono(x0, y0, -.2, r, x1, y1, z, AZ, 6, c)      # las puas
    T.el(508, 186, -1.5, 86, 80, 2.4, AZ, 14, 10, 7); T.cono(462, 150, -1.9, 30, 446, 92, -2.0, AZ, 5); T.cono(464, 150, -2.7, 18, 450, 108, -2.6, (240, 168, 130), 4); T.cono(578, 168, -1.6, 24, 616, 142, -1.6, AZ, 5); T.cono(580, 170, -2.2, 13, 606, 150, -2.1, (240, 168, 130), 4)
    T.el(500, 252, -2.5, 66, 38, 1.7, PIEL, 14, 9, 5); T.el(494, 208, -3.0, 32, 40, 1.0, BLANCO, 10, 8, 5); T.el(556, 226, -2.9, 27, 36, 1.0, BLANCO, 10, 8, 5); T.el(527, 226, -3.0, 24, 28, .95, BLANCO, 0, 6, 4)       # el hocico y los ojos, juntos
    T.tubo([(456, 168, -3.0, 9), (500, 186, -3.9, 13), (534, 208, -4.0, 9)], AZ, 5); T.tubo([(592, 190, -3.0, 7), (562, 200, -3.8, 11), (536, 210, -4.0, 9)], AZ, 5)       # el ceno
    T.el(514, 226, -3.95, 9, 18, .35, NEGRO, 0, 6, 4); T.el(564, 238, -3.85, 8, 16, .35, NEGRO, 0, 6, 4); T.el(549, 264, -4.35, 14, 10, .5, NEGRO, 0, 7, 4); T.boca(484, 260, -4.0, 25, 14)
    e.nodo(11); T.el(456, 314, -.9, 44, 60, 1.35, AZ, 22, 9, 6); T.el(470, 318, -1.65, 27, 36, .9, PIEL, 22, 8, 5); T.cono(424, 350, .1, 16, 392, 356, .6, AZ, 5)
    T.tubo([(434, 280, -1.0, 13), (400, 258, -1.6, 12), (372, 256, -2.0, 12)], PIEL); T.aro(362, 258, -2.1, 22, 11, BLANCO, 9, 5); T.el(322, 270, -2.3, 42, 38, 1.2, BLANCO, 0, 8, 6); [T.el(300 + 5 * i, 250 + 17 * i, -3.1, 17, 11, .5, (232, 230, 226), 0, 5, 4) for i in range(3)]       # el puno
    T.tubo([(512, 296, -1.2, 13), (570, 282, -1.6, 12), (612, 264, -1.8, 12)], PIEL); T.aro(628, 256, -1.9, 24, 12, BLANCO, 9, 5); T.el(678, 218, -2.0, 38, 40, 1.2, BLANCO, 20, 8, 6); [T.el(700 + 4 * i, 190 + 20 * i, -2.8, 24, 11, .5, (232, 230, 226), 0, 5, 4) for i in range(3)]
    T.tubo([(436, 356, -.9, 19), (420, 380, -.4, 16), (398, 388, .2, 15)], AZ); T.aro(384, 394, .3, 28, 14, BLANCO, 9, 5); T.el(346, 404, .5, 34, 62, 1.3, ROJO, 24, 8, 6); T.el(336, 416, .1, 22, 26, 1.35, ORO, 24, 6, 4); T.el(318, 424, .8, 14, 60, 1.2, BLANCO, 24, 7, 5)      # la pierna de atras
    T.tubo([(470, 356, -1.4, 21), (520, 334, -2.3, 18), (512, 372, -3.2, 16)], AZ); T.aro(506, 386, -3.3, 32, 15, BLANCO, 9, 5); T.el(552, 414, -4.0, 90, 48, 1.5, ROJO, -48, 9, 6); T.el(566, 422, -4.6, 96, 46, 1.0, BLANCO, -48, 9, 5); T.el(573, 426, -5.1, 86, 36, .8, (92, 70, 62), -48, 9, 5)        # y la de delante, con la suela
    for i in range(5): a = np.radians(48); d = (i - 2) * 25; T.tubo([(573 + d * np.cos(a) - 22 * np.sin(a), 426 - d * np.sin(a) - 22 * np.cos(a), -5.8, 3.4), (573 + d * np.cos(a) + 22 * np.sin(a), 426 - d * np.sin(a) + 22 * np.cos(a), -5.8, 3.4)], (60, 44, 40), 3)
    return T


def traca(t):
    e = t.e; e.nodo(11); L = np.array([(704, 190), (740, 260), (790, 310), (796, 366), (740, 396), (670, 420), (600, 456), (540, 500), (512, 552), (540, 600), (584, 640), (598, 684)], float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]; q = np.linspace(0, d[-1], 25); X, Y = (np.interp(q, d, L[:, i]) for i in (0, 1))
    t.tubo([(x, y, -3.3, 7) for x, y in L], (176, 140, 92), 4)
    for i, (x, y) in enumerate(zip(X, Y)):
        a = np.arctan2(*(np.array([Y[min(i + 1, 24)] - Y[max(i - 1, 0)], X[min(i + 1, 24)] - X[max(i - 1, 0)]]))) + np.pi / 2
        if i % 8 == 0: e.nodo(11)
        for sg in (-1, 1): c, s = np.cos(a + sg * .22) * sg, np.sin(a + sg * .22) * sg; t.tubo([(x + 4 * c, y + 4 * s, -3.7, 11), (x + 45 * c, y + 45 * s, -3.9, 11)], [ROJO, (232, 60, 60)], 5)
    t.tubo([(724, 172, -2.6, 6), (752, 160, -2.6, 5), (780, 158, -2.6, 4)], (120, 80, 50), 4); t.chispa(792, 154, -2.7, 52); [t.chispa(x, y, -2.7, 15, 5) for x, y in ((830, 86), (850, 128), (866, 176), (782, 106))]; t.chispa(580, 704, -4.2, 50); [t.chispa(x, y, -4.2, 13, 5) for x, y in ((500, 712), (540, 672), (630, 742))]


def luchador(t):
    """camiseta blanca, cinta azul y vaqueros, sentado en el bidon"""
    e = t.e; e.nodo(11); t.tubo([(92, 1076, -1.6, 0), (92, 1074, -1.6, 72), (92, 990, -1.6, 70), (92, 904, -1.6, 72), (92, 822, -1.6, 70), (92, 821, -1.6, 0)], [(110, 58, 38), (128, 68, 44), (150, 84, 50), (128, 68, 44), (156, 90, 56), (84, 46, 34)], 10); [t.aro(92, y, -1.6, 72, 6, (170, 104, 66), 10, 4, 1) for y in (1064, 990, 904, 826)]
    V = (72, 104, 160); PB = (238, 176, 132); e.nodo(11); t.el(268, 680, -3.0, 78, 88, 2.0, BLANCO, 8, 9, 7); t.el(262, 640, -3.9, 62, 36, 1.4, (232, 230, 228), 0, 8, 5); t.tubo([(214, 772, -3.2, 52), (330, 772, -3.0, 50)], (70, 48, 36), 8); t.el(268, 772, -4.8, 18, 16, .3, ORO, 0, 5, 3)
    t.tubo([(300, 790, -3.0, 46), (220, 800, -4.8, 40), (168, 812, -5.4, 34), (166, 862, -5.2, 28)], V, 7); t.el(166, 806, -5.7, 30, 24, 1.0, PB, 0, 7, 4); t.tubo([(166, 850, -5.2, 20), (164, 880, -5.2, 19)], PB, 6); t.el(168, 912, -5.6, 46, 34, 1.7, ROJO, 8, 8, 5); t.el(160, 938, -5.8, 60, 18, 1.9, BLANCO, 8, 8, 4); t.el(150, 906, -7.0, 18, 26, .5, BLANCO, 0, 6, 4)
    t.tubo([(330, 800, -2.8, 44), (372, 830, -4.0, 38), (360, 880, -4.0, 32)], V, 7)
    t.el(350, 624, -3.2, 58, 56, 1.6, PB, 0, 8, 6); t.tubo([(362, 640, -3.4, 42), (410, 670, -4.2, 34), (366, 692, -5.0, 28)], PB, 7); t.tubo([(376, 690, -5.0, 32), (336, 700, -5.6, 27)], ROJO, 7); t.el(312, 702, -5.8, 30, 24, .9, PB, 0, 7, 5); [t.tubo([(300, 700 + 9 * i, -6.2, 8), (268, 696 + 16 * i, -6.5, 7), (266, 696 + 16 * i, -6.5, 0)], PB, 4) for i in (-1, 0, 1)]
    t.el(180, 660, -2.8, 40, 44, 1.3, PB, 0, 7, 5); t.tubo([(170, 670, -3.0, 30), (118, 760, -3.6, 28)], PB, 6); t.el(126, 712, -4.2, 44, 48, 1.2, ROJO, 20, 8, 5); t.aro(106, 752, -3.8, 26, 7, ORO, 8, 4, 1); [t.tubo([(128 + 13 * i, 690, -4.8, 9), (134 + 20 * i, 656, -5.2, 7), (134 + 20 * i, 654, -5.2, 0)], PB, 4) for i in (-1, 0, 1)]
    e.nodo(11); PE = (250, 206, 70); t.tubo([(206, 640, -3.2, 26), (196, 610, -3.4, 26)], PB, 6); t.el(196, 588, -3.8, 50, 58, 1.7, PB, -8, 9, 6); t.el(178, 548, -3.4, 62, 44, 1.9, PE, 0, 9, 5); t.tubo([(142, 578, -4.4, 13), (196, 552, -5.3, 14), (244, 540, -4.4, 13)], (40, 84, 170), 5)
    for x0, y0, x1, y1 in ((150, 540, 104, 600), (140, 530, 100, 556), (160, 516, 130, 490), (190, 510, 176, 480), (214, 516, 226, 488), (232, 530, 250, 552), (180, 540, 150, 596)): t.cono(x0, y0, -4.0, 20, x1, y1, -4.4, PE, 4)
    t.cono(140, 582, -3.2, 14, 20, 600, -2.2, (40, 84, 170), 4, (0, 16)); t.cono(140, 590, -3.2, 13, 74, 670, -2.4, (30, 66, 144), 4, (-8, 0)); t.ojos(204, 576, -5.35, 11, 17, mira=(3, 0)); t.boca(212, 622, -5.2, 18, 20); t.el(210, 598, -5.6, 7, 9, .3, (226, 156, 116), 0, 5, 4)


def ninja(t):
    """el ninja de blanco, con la cinta roja, sobre el tejado de la puerta"""
    e = t.e; RJ = (170, 30, 36); G = (70, 74, 84); e.nodo(11)
    for x in (742, 868): t.tubo([(x, 1200, -.6, 30), (x, 900, -.6, 27)], RJ, 6)
    for y, a, b, r in ((968, 700, 912, 17), (1040, 716, 896, 15), (906, 640, 950, 20)): t.tubo([(a, y, -.8, r), (b, y + 8, -.8, r)], (186, 36, 40), 5)
    e.nodo(11)
    for i in range(7): x = 690 + 44 * i; y = 760 + 26 * i; t.tubo([(x + 24, y - 30, 2.4, 20), (x, y + 30, -1.6, 20), (x - 12, y + 62, -3.4, 21)], [(58, 64, 78), (84, 92, 110), (96, 104, 124)], 5); t.el(x - 13, y + 64, -3.6, 21, 21, .35, ORO, 0, 7, 3)
    t.tubo([(662, 744, .6, 26), (820, 820, .6, 22), (980, 900, .6, 26)], G, 6); t.el(664, 744, .2, 30, 30, 1.0, ORO, 0, 7, 5); t.el(984, 894, .2, 30, 30, 1.0, ORO, 0, 7, 5)
    e.nodo(11); t.el(820, 590, -1.9, 68, 86, 1.8, TELA, 24, 9, 7); t.tubo([(778, 640, -2.6, 30), (850, 668, -2.8, 32)], RJ, 6); t.tubo([(800, 540, -3.0, 16), (850, 620, -3.6, 15), (846, 662, -3.4, 13)], (222, 214, 200), 5)
    t.tubo([(800, 540, -2.6, 38), (770, 560, -3.8, 34), (742, 540, -4.4, 24)], TELA, 7); t.tubo([(748, 552, -4.4, 26), (736, 520, -4.8, 22)], RJ, 6); t.el(734, 506, -5.0, 28, 26, .8, PIEL, 0, 7, 5); [t.tubo([(728 + 9 * i, 496, -5.2, 7), (716 + 17 * i, 464, -5.6, 6), (716 + 17 * i, 462, -5.6, 0)], PIEL, 4) for i in (-1, 0, 1, 2)]
    t.tubo([(860, 610, -2.2, 34), (900, 652, -2.6, 28), (950, 620, -3.0, 20)], TELA, 7); t.tubo([(920, 646, -3.0, 24), (956, 618, -3.2, 22)], RJ, 6); t.el(970, 606, -3.4, 22, 24, .7, PIEL, 0, 7, 5)
    for i in range(4): f = i * np.pi / 2 + .5; t.cono(968, 582, -4.2, 17, 968 + 50 * np.cos(f), 582 + 50 * np.sin(f), -4.2, (206, 212, 224), 4)      # la estrella
    t.tubo([(790, 672, -2.4, 52), (700, 660, -4.0, 46), (742, 720, -4.4, 34)], TELA, 8); t.tubo([(742, 660, -5.0, 30), (780, 762, -4.6, 26)], RJ, 7); [t.aro(752 + 9 * i, 690 + 30 * i, -4.8, 28, 5, ORO, 8, 4, 1) for i in (0, 2)]; t.el(812, 822, -5.2, 52, 26, 1.0, BLANCO, -16, 8, 5)
    t.tubo([(840, 680, -2.0, 52), (930, 716, -2.4, 46), (886, 776, -2.6, 30)], TELA, 8); t.tubo([(900, 762, -2.8, 26), (862, 806, -3.0, 24)], RJ, 6); t.el(852, 822, -3.4, 40, 22, .9, BLANCO, 20, 7, 4)
    e.nodo(11); t.el(872, 500, -2.6, 58, 64, 1.8, BLANCO, -8, 9, 7); t.el(856, 502, -4.0, 38, 22, .75, PIEL, -6, 8, 5); t.el(854, 532, -3.7, 43, 28, .95, (222, 216, 202), -8, 8, 5); t.tubo([(822, 470, -4.0, 11), (872, 462, -4.5, 13), (930, 482, -3.0, 11)], ROJO, 5); t.ojos(850, 498, -4.7, 10, 15, mira=(-3, 1), b=1.0); [t.tubo([(850 + sg * 24, 482 - 2 * sg, -5.1, 3), (850 + sg * 6, 490, -5.2, 4)], NEGRO, 3) for sg in (-1, 1)]
    t.tubo([(930, 478, -2.4, 13), (972, 440, -2.0, 12), (948, 424, -1.8, 9), (1000, 400, -1.6, 0)], ROJO, 4); t.tubo([(932, 486, -2.4, 13), (990, 478, -2.0, 14), (1022, 540, -1.8, 0)], (180, 24, 32), 4)


def enano(t):
    """el enano barbudo del hacha"""
    e = t.e; V = (54, 98, 58); CU = (112, 72, 44); PB = (240, 180, 136); e.nodo(11); t.el(410, 1012, -6.4, 82, 74, 2.1, V, 0, 9, 6); t.tubo([(342, 1046, -7.6, 18), (410, 1050, -8.6, 18), (478, 1030, -7.6, 18)], CU, 5); t.el(414, 1048, -9.0, 24, 20, .35, ORO, 0, 5, 3)
    t.tubo([(380, 1060, -7.4, 42), (350, 1120, -8.6, 36), (346, 1160, -8.8, 38)], [CU, (150, 100, 66), (96, 60, 40)], 7); t.el(346, 1166, -9.0, 44, 26, 1.4, (96, 60, 40), 0, 8, 4)
    t.tubo([(340, 980, -6.8, 40), (276, 1010, -7.8, 38), (262, 1060, -8.4, 32), (318, 1040, -9.2, 24)], PB, 7); t.aro(262, 1072, -8.4, 34, 8, ORO, 8, 4, 1); t.el(312, 1050, -9.6, 32, 28, .9, PB, 0, 7, 5)
    t.tubo([(462, 960, -6.6, 34), (486, 880, -7.0, 30), (478, 840, -7.2, 26)], PB, 7); t.aro(482, 852, -7.2, 28, 8, CU, 8, 4, 1); t.el(480, 812, -7.4, 32, 28, .9, PB, 0, 7, 5); t.tubo([(484, 800, -7.6, 10), (486, 768, -7.8, 9), (486, 764, -7.8, 0)], PB, 4)
    t.tubo([(190, 930, -9.0, 9), (362, 1086, -10.2, 9)], (196, 140, 50), 5); t.el(362, 1086, -10.2, 16, 16, .5, ORO, 0, 6, 4); t.el(200, 1000, -9.6, 34, 62, .3, ORO, 38, 8, 5); t.el(278, 930, -9.6, 34, 62, .3, ORO, 38, 8, 5); t.el(238, 964, -9.8, 20, 20, .45, (206, 150, 50), 0, 6, 4)       # el hacha doble
    e.nodo(11); t.el(410, 890, -7.4, 58, 56, 1.8, PB, 0, 9, 6); t.el(418, 950, -8.2, 72, 56, 1.3, BLANCO, 0, 9, 6); [t.cono(418 + 30 * i, 965, -8.6, 26, 414 + 36 * i, 1010 - 6 * abs(i), -8.9, (244, 242, 238), 5) for i in (-2, -1, 0, 1, 2)]; [t.cono(420 + sg * 16, 904, -9.4, 18, 420 + sg * 76, 916, -8.6, BLANCO, 5, (0, -10)) for sg in (-1, 1)]
    t.boca(430, 928, -9.3, 26, 24); t.el(420, 888, -9.5, 15, 13, .5, (232, 120, 104), 0, 6, 4); t.ojos(408, 860, -9.0, 12, 19, mira=(4, -2)); [t.el(408 + sg * 22, 840, -9.2, 18, 6, .3, BLANCO, -sg * 18, 5, 3) for sg in (-1, 1)]
    t.el(382, 836, -7.4, 72, 48, 2.0, (86, 134, 112), -14, 9, 6); t.tubo([(316, 862, -8.2, 11), (386, 838, -9.4, 12), (444, 818, -8.4, 11)], ORO, 5); t.tubo([(364, 790, -7.6, 8), (384, 838, -9.4, 9)], ORO, 4); t.tubo([(330, 860, -7.4, 24), (276, 868, -7.4, 21), (268, 820, -7.6, 13), (298, 800, -7.8, 0)], HUESO, 6); t.tubo([(432, 810, -7.4, 20), (440, 780, -7.4, 14), (402, 772, -7.4, 0)], HUESO, 6)       # el casco y sus cuernos


def dragon(t):
    e = t.e; A, CR = (58, 104, 176), (236, 206, 142); e.nodo(11); t.el(480, 1130, -6.2, 108, 76, 2.4, A, 16, 10, 7); t.el(520, 1130, -7.4, 66, 66, 1.6, CR, 16, 8, 6)
    t.tubo([(500, 1130, -6.6, 62), (526, 1056, -7.4, 48), (548, 990, -7.8, 36), (572, 940, -8.0, 32)], A, 8); t.tubo([(522, 1130, -7.6, 46), (548, 1050, -8.4, 34), (568, 984, -8.7, 24), (590, 950, -8.8, 16)], CR, 6); t.tubo([(446, 1090, -7.4, 14), (500, 1150, -9.0, 14), (570, 1140, -8.4, 14)], (120, 74, 46), 5); t.el(472, 1126, -9.0, 18, 18, .4, ORO, 0, 6, 3)
    e.nodo(11); t.el(562, 930, -8.4, 44, 40, 1.4, A, 0, 8, 6); t.cono(566, 916, -8.8, 30, 566, 874, -9.0, A, 6); t.tubo([(584, 960, -8.8, 24), (614, 960, -9.0, 20), (622, 930, -9.0, 9)], A, 6); t.el(594, 936, -9.2, 24, 26, .8, (190, 60, 50), 30, 7, 4); t.ojos(540, 934, -9.5, 13, 0, mira=(2, -2), b=1.05); t.cono(520, 950, -8.0, 18, 464, 960, -7.6, A, 4); t.cono(520, 970, -8.0, 16, 480, 1004, -7.8, CR, 4)
    [t.cono(x, y, -8.0, 9, x + dx, y - 26, -8.0, CR, 4) for x, y, dx in ((536, 896, -12), (554, 890, -6))]
    for r, c, z, w in ((34, (242, 104, 34), -8.8, 1.0), (23, (255, 176, 44), -9.4, .82), (12, (255, 236, 130), -9.9, .6)): t.tubo([(594, 926, z, r * .5), (606, 870, z, r), (612 + 20 * w, 820, z, r * 1.2), (640, 800 - 20 * w, z, r * .7), (600 + 70 * w, 820 - 90 * w, z, 0)], c, 6)      # la llamarada
    t.cono(600, 850, -8.8, 18, 576, 744, -8.8, (242, 104, 34), 4, (-14, 0)); t.cono(650, 820, -8.8, 16, 700, 770, -8.8, (255, 150, 40), 4, (10, 14))
    e.nodo(11)
    for P, zz in (((552, 1096, 628, 992, 716, 962, 700, 1040, 676, 1112, 590, 1124), -5.4), ((310, 1150, 262, 1112, 158, 1210, 214, 1196, 250, 1216, 290, 1196), -7.4)):       # las alas, de una sola hoja por cara
        Q = [t.q(P[i], P[i + 1], zz - .1 * i) for i in range(0, 12, 2)]
        for z, n in ((0, -1.0), (.25, 1.0)): o = [0, 1, 5, 2, 4, 3]; t.pon([Q[i] + [0, 0, z] for i in o], [(0, .2, n)] * 6, [(222, 160, 60) if i in (1, 2) else (240, 190, 90) for i in o])
        t.tubo([(P[0], P[1], zz - .3, 12), (P[2], P[3], zz - .4, 9), (P[4], P[5], zz - .5, 0)], A, 5)
    for x0, y0, x1, y1, sg in ((420, 1150, 368, 1240, -1), (560, 1150, 650, 1222, 1), (330, 1190, 262, 1246, -1)): t.tubo([(x0, y0, -7.0, 42), ((x0 + x1) / 2 + sg * 14, (y0 + y1) / 2, -8.2, 32), (x1, y1, -9.2, 24)], A, 7); t.el(x1 + sg * 8, y1 + 8, -9.6, 38, 18, 1.1, A, 0, 7, 4); [t.cono(x1 + sg * 8 + 24 * i, y1 + 8, -10.3, 11, x1 + sg * 8 + 32 * i, y1 + 34, -10.9, HUESO, 4) for i in (-1, 0, 1)]
    t.tubo([(400, 1170, -5.6, 44), (300, 1180, -6.0, 34), (230, 1190, -6.8, 28), (226, 1240, -7.6, 22), (268, 1270, -8.4, 14), (320, 1262, -8.8, 0)], A, 7)


def adorno(t):
    """el humo, las rocas y las llamas de carton de la peana"""
    e = t.e; r = np.random.RandomState(4); e.nodo(11); t.tubo([(500, 1300, 1.4, 330), (490, 1120, 1.6, 250), (480, 900, 2.0, 170), (520, 640, 2.0, 110), (500, 520, 1.8, 70), (500, 516, 1.8, 0)], [(120, 112, 116), (132, 124, 132), (150, 140, 162), (168, 156, 190), HUMO, HUMO], 9)
    for x, y, z, a in ((196, 462, 1.4, 62), (258, 500, 1.0, 74), (330, 520, .8, 70), (404, 566, .4, 66), (440, 660, -.4, 74), (470, 760, -1.2, 72), (590, 560, .8, 78), (640, 470, 1.6, 60), (590, 690, .4, 70), (150, 500, 2.0, 44)): t.el(x, y, z, a, a * .82, a * U * .9, tuple(int(v) for v in np.array(HUMO) * r.uniform(.92, 1.12)), r.uniform(-20, 20), 8, 5)
    e.nodo(11)
    for x, y, z, a, b in ((112, 1120, -3.0, 96, 60), (240, 1270, -7.6, 86, 38), (450, 1262, -8.6, 130, 46), (640, 1262, -7.6, 110, 48), (690, 1180, -4.0, 74, 62), (590, 1200, -4.4, 80, 60)): t.el(x, y, z, a, b, a * U * .7, (148, 140, 132), r.uniform(-14, 14), 6, 4)
    e.nodo(11)
    for x, y, h, g, z, c in ((92, 1290, 150, -26, -5.6, ORO), (120, 1296, 120, 30, -6.8, ROJO), (176, 1300, 100, 40, -8.0, ROJO), (150, 1300, 74, -24, -8.2, ORO), (740, 1300, 130, 40, -7.6, ORO), (760, 1296, 180, -50, -6.0, ROJO), (830, 1290, 220, -26, -4.8, ORO), (860, 1296, 130, 34, -6.0, ROJO), (900, 1290, 176, 24, -4.0, ORO), (800, 1300, 84, 30, -8.0, ORO)): t.tubo([(x, y, z, 34), (x + g, y - h * .42, z, 30), (x + g * .2, y - h * .8, z, 17), (x - g * .9, y - h, z, 0)], [c, c, tuple(int(v * .92) for v in c), c], 6)


def peana(e, M):
    from madrid_mon import circulo
    e.nodo(11); R = 14.0; c = circulo(M, 0, 0, R, 20); e.prisma('azulejo', c, M.y + .7, M.y + 5.2, 2 * np.pi * R / 20, 4.5, tono=1.06); e.prisma('liso', circulo(M, 0, 0, R + .5, 20), M.y - 3, M.y + .7, 4, 4); e.tapa('liso', c, M.y + 5.2)
    T = Taller(e, M); T.aro(495, 1480 - 5.2 / U, 0, R / U, 13, ORO, 20, 5, 1); T.aro(495, 1480 - .8 / U, 0, (R + .3) / U, 12, ORO, 20, 5, 1)


def falla(e, M):
    """la falla entera, de unos 46 m"""
    peana(e, M); t = Taller(e, M); adorno(t); T = erizo(t); traca(t); luchador(t); ninja(t); enano(t); dragon(t); print('falla: %d vertices' % (t.nv + T.nv))


def remate(e, M, k=.62):
    """solo el erizo y su aro, para la meta"""
    t = Taller(e, M, k); T = erizo(t, 35, 916); T.tubo([(425, 580, .4, 60), (440, 540, .4, 34), (456, 524, .4, 28), (456, 523, .4, 0)], HUMO, 8)


# ---------------------------------------------------------------- texturas
def carton():
    import madrid_tex as mt
    return mt.liso((250, 248, 244), 32, 32, 5, semilla=121)


def azulejo():
    """la cenefa de la peana: roleos azules y flores naranjas sobre blanco"""
    import madrid_tex as mt
    im, d = mt.lienzo(64, 64); K = mt.K; B, Z, N = (246, 240, 224, 255), (36, 66, 170, 255), (238, 130, 40, 255); d.rectangle([0, 0, 64 * K, 64 * K], fill=B); d.rectangle([0, 0, 64 * K, 3 * K], fill=Z); d.rectangle([0, 61 * K, 64 * K, 64 * K], fill=Z)
    H = lambda x, y, a, r, g, c: d.polygon([((x + u * np.cos(a) - v * np.sin(a)) * K, (y + u * np.sin(a) + v * np.cos(a)) * K) for u, v in ((0, -g * .3), (r * .45, -g), (r, 0), (r * .5, g * .55), (0, g * .3))], fill=c)      # una hoja
    for sg in (-1, 1):
        for y0, k, r0 in ((40, 1, 12.5), (22, -1, 8.5)):        # dos roleos a cada lado: una espiral que adelgaza y sus hojas
            c = np.array([32 + sg * 16.5, y0]); W = np.linspace(0, 8.6, 60); P = [c + [sg * k * -np.cos(w) * r0 * (1 - w / 10.4), k * np.sin(w) * r0 * (1 - w / 10.4)] for w in W]
            for a, b, w in zip(P[:-1], P[1:], W): d.line([tuple(a * K), tuple(b * K)], fill=Z, width=int((3.4 - .24 * w) * K)); d.ellipse([(a[0] - 1.6 + .11 * w) * K, (a[1] - 1.6 + .11 * w) * K, (a[0] + 1.6 - .11 * w) * K, (a[1] + 1.6 - .11 * w) * K], fill=Z)
            for w, c2 in ((.9, Z), (2.2, N), (3.4, Z), (4.6, N)): q = P[int(w / 8.6 * 59)]; v = q - c; H(*q, np.arctan2(v[1], v[0]) - .5 * sg * k, 8, 2.6, c2)
    for u in (-.5, 0, .5): H(32, 60, -np.pi / 2 + u, 17 - 10 * abs(u), 3.4, N if u == 0 else Z)
    for x, y, r in ((32, 14, 7), (0, 32, 7), (64, 32, 7)): [d.ellipse([(x + r * .8 * np.cos(a) - r * .52) * K, (y + r * .8 * np.sin(a) - r * .52) * K, (x + r * .8 * np.cos(a) + r * .52) * K, (y + r * .8 * np.sin(a) + r * .52) * K], fill=N) for a in np.arange(6) * np.pi / 3]; d.ellipse([(x - r * .36) * K, (y - r * .36) * K, (x + r * .36) * K, (y + r * .36) * K], fill=(250, 214, 90, 255))
    return mt.baja(im)
