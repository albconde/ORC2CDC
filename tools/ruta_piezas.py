"""ruta_piezas.py: las piezas de la RUTA ESPANOLA que se repiten o se rehicieron para que se parezcan mas a lo que representan (Rev
2.15.95, pedido del autor del port): las penas con la luz suavizada, los castillos con sus torres, puertas y saeteras, las iglesias de
pueblo con su cuerpo de campanas, los faros con linterna, la noria y, al fondo de Tarragona, las tres montanas rusas de Salou.
Texturas: ruta_tex_pz.py (y las de cada etapa). Todo hecho aqui, sin marcas ni rotulos de nadie."""
import numpy as np
from madrid import Marco, luz
from madrid_mon import circulo, rect, cupula


# ---------------------------------------------------------------- rocas
def malla(e, tx, G, u, v, tono=1.0, nodo=12):
    """una superficie de anillos G (alto x vuelta x 3, cerrada: la ultima columna repite la primera) con la luz por vertice. u, v: m por textura"""
    G = np.asarray(G, float); a = np.empty_like(G); Q = np.concatenate([G[:, -2:-1], G, G[:, 1:2]], 1); a = Q[:, 2:] - Q[:, :-2]; b = np.gradient(G, axis=0); N = np.cross(a, b); c = G[:, :-1].mean(1, keepdims=True); f = np.sign(((G - c) * N * [1, 0, 1]).sum(2, keepdims=True)); N = N * np.where(f == 0, 1, f)
    N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-9; C = np.array([[luz(n) for n in q] for q in N]) * tono; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[len(G) // 3], axis=0), axis=1))]); rep = max(1, round(L[-1] / u)) / L[-1]
    for i in range(len(G) - 1):
        if nodo and i % 2 == 0: e.nodo(nodo)
        P = np.stack([G[i], G[i + 1]], 1).reshape(-1, 3); e.tira(tx, P, [(x * rep, G[j].mean(0)[1] / v) for x in L for j in (i, i + 1)], np.stack([C[i], C[i + 1]], 1).reshape(-1, 3))


def pena(e, M, P, sem, tx='roca', el=1.25, n=13, mov=(.84, 1.18), uv=26, tono=1.03, tapa='monteB', inclina=None):
    """una pena: P = [(radio, altura), ...] de abajo arriba. Doble de lados y de anillos que las de antes, con repisas; el: cuanto mas
    larga que ancha; inclina(a): lo que se multiplica la altura en ese rumbo"""
    r = np.random.RandomState(sem); m = 2 * n; A = np.arange(m + 1) * 2 * np.pi / m; J = []
    for _ in P: q = r.uniform(*mov, n); f = np.empty(m); f[::2] = q; f[1::2] = (q + np.roll(q, -1)) / 2 * r.uniform(.95, 1.05, n); J.append(f)
    R_, Y = [], []
    for i, (rad, y) in enumerate(P):
        R_.append(rad * J[i]); Y.append(np.full(m, float(y)))
        if i + 1 < len(P): k = .62; R_.append((rad * J[i] * (1 - k) + P[i + 1][0] * J[i + 1] * k) * r.uniform(1.01, 1.09, m)); Y.append(y + (P[i + 1][1] - y) * (k + r.uniform(-.10, .10, m)))
    G = []
    for q, y in zip(R_, Y):
        q, y = np.append(q, q[0]), np.append(y, y[0]); y = y * (np.array([inclina(a) for a in A]) if inclina is not None else 1) if y.mean() > 0 else y; G.append([M.p(x * np.cos(a) * el, h, x * np.sin(a)) for x, h, a in zip(q, y, A)])
    malla(e, tx, G, uv, uv, tono)
    if tapa: e.nodo(12); T = np.array(G[-1][:-1]); c = T.mean(0) + [0, .5, 0]; e.tira(tapa, [p for k in range(m + 1) for p in (T[k % m], c)], [(p[0] / 14, p[2] / 14) for k in range(m + 1) for p in (T[k % m], c)], luz(np.array([0, 1.0, 0])) * tono)


def ifach(e, M):
    """el penon de Ifach: la falda de pinos, las paredes a pico con sus contrafuertes y la cumbre que cae hacia tierra"""
    alto = lambda a: 1.0 + .17 * np.cos(a - .35); pena(e, M, [(112, -8), (96, 10), (80, 30), (70, 40)], 41, 'monteB', 1.32, 13, (.93, 1.08), 16, 1.0, None, alto)
    pena(e, M, [(71, 32), (66, 58), (62, 84), (57, 108), (44, 124), (24, 133), (7, 137)], 42, 'roca', 1.32, 13, (.90, 1.11), 30, 1.07, 'monteB', alto)


# ---------------------------------------------------------------- castillos e iglesias
def almenado(e, pol, y, alto=2.6, vuelo=None): e.prisma('almenas', pol if vuelo is None else vuelo, y - .9, y + alto, 4.4, alto + .9)


def torre(e, M, x, z, r, y0, h, redonda=True, n=10, tx='muroS', k=1.0):
    """una torre: el pie en talud, el cuerpo con sus saeteras, el matacan y las almenas; de y0 a h"""
    f = (lambda q: circulo(M, x, z, q, n)) if redonda else (lambda q: rect(M, x - q, x + q, z - q, z + q)); y = M.y + y0; p = min(6.0, (h - y0) * .3)
    e.prisma('sillarejo', f(r * 1.16), y, y + p, 6, 6, base=.78, pol2=f(r)); e.prisma(tx, f(r), y + p, M.y + h - 1.6, 13 if tx == 'muroS' else 6, 13 if tx == 'muroS' else 6, base=.94); e.prisma('sillarejo', f(r), M.y + h - 1.6, M.y + h, 6, 6, pol2=f(r + .75 * k), tono=.80); e.tapa('sillarejo', f(r + .75 * k), M.y + h, 6, .85); almenado(e, f(r + .75 * k), M.y + h, 2.3 * k)


def castillo(e, M, k=1.0, redondas=True, homenaje=True):
    """fortaleza de planta cuadrada: el lienzo, las torres de las esquinas, la puerta entre dos cubos, el palacio y la del homenaje"""
    a, h, b = 18 * k, 11 * k, -18.0; e.nodo(11); e.caja('sillarejo', M, -a, a, -a, a, b, 1, 6, 6, base=.8); e.caja('muroS', M, -a, a, -a, a, 1, h, 13, 13); almenado(e, rect(M, -a - .3, a + .3, -a - .3, a + .3), M.y + h)
    for x, z in ((-a, -a), (a, -a), (a, a), (-a, a)): e.nodo(11); torre(e, M, x, z, 4.5 * k, b, (15.5 if z < 0 else 14) * k, redondas, k=k)
    e.nodo(11); e.caja('muroS', M, -9 * k, 11 * k, -2 * k, 13 * k, h - 4, 15 * k, 13, 13); q = rect(M, -9.6 * k, 11.6 * k, -2.6 * k, 13.6 * k); e.prisma('teja', q, M.y + 15 * k, M.y + 19 * k, 3, 4, pol2=rect(M, -4 * k, 6 * k, 5 * k, 6 * k))
    if homenaje:
        e.nodo(11); torre(e, M, -8 * k, 4 * k, 6 * k, 0, 25 * k, False, k=k); torre(e, M, -11.6 * k, .4 * k, 1.8 * k, 20 * k, 30 * k, True, 7, 'sillarejo', k * .7); e.cuadro('cono', M.p(-8.1 * k, 25 * k, 4 * k), M.p(-7.9 * k, 25 * k, 4 * k), 9 * k, (0, 1, 0, 1), (.5, .5, .5))
    e.nodo(11)
    for x in (-5.2, 5.2): torre(e, M, x * k, -a - .6 * k, 2.6 * k, b, 13 * k, redondas, 8, 'sillarejo', k * .8)
    e.caja('sillarejo', M, -3 * k, 3 * k, -a - 1.2 * k, -a + 1, b, 11.6 * k, 6, 6); almenado(e, rect(M, -3 * k, 3 * k, -a - 1.4 * k, -a + 1), M.y + 11.6 * k); e.cuadro('porton', M.p(-2.7 * k, -.4, -a - 1.2 * k - .12), M.p(2.7 * k, -.4, -a - 1.2 * k - .12), 7 * k, (0, 1, 0, 1), (1, .98, .95))


CRESTA = {'xativa': ((-74, 12), (-60, 25), (-45, 26), (-30, 15), (-14, 8), (2, 7), (18, 10), (34, 19), (50, 30), (64, 31), (76, 18)), 'xivert': ((-56, 8), (-42, 15), (-20, 17), (0, 16), (20, 12), (40, 10), (56, 5)), 'costa': ((-50, 9), (-34, 13), (-12, 14), (10, 15), (32, 13), (50, 8))}


def cresta(e, M, cual, w=1.0, alto=13.0):
    """un castillo tendido por la cumbre: el lienzo sube y baja con la loma y lleva una torre en cada quiebro, unas enteras y otras rotas"""
    r = np.random.RandomState(len(cual) * 7 + 3); C = [(x * w, y * w * .62 + 1, (i % 2) * 3.0 * w) for i, (x, y) in enumerate(CRESTA[cual])]; cima = max(range(len(C)), key=lambda i: C[i][1])
    for i, ((x0, y0, z0), (x1, y1, z1)) in enumerate(zip(C[:-1], C[1:])):
        e.nodo(12); n = max(1, round((x1 - x0) / 9)); X = np.linspace(x0, x1, n + 1); Z = np.linspace(z0, z1, n + 1); Y = np.linspace(y0, y1, n + 1)
        for a, b, za, zb, y in zip(X[:-1], X[1:], Z[:-1], Z[1:], (Y[:-1] + Y[1:]) / 2):
            for d, c in ((-1.3, (.88, .86, .82)), (1.3, (.66, .63, .64))): e.cuadro('sillarejo', M.p(a, -26, za + d), M.p(b, -26, zb + d), y + 26, (a / 7, b / 7, 0, (y + 26) / 7), c); e.cuadro('almenas', M.p(a, y - .8, za + d), M.p(b, y - .8, zb + d), 3.0, (a / 4.4, b / 4.4, 0, 1), c)
    for i, (x, y, z) in enumerate(C):
        e.nodo(12); red = i % 3 != 1; q = 3.4 if i % 2 else 4.4; h = y + r.uniform(3.5, 8) * w; torre(e, M, x, z, q * w, -26, h, red, 8 if red else 4, 'muroS' if i % 2 == 0 else 'sillarejo', .9)
    x, y, z = C[cima]; e.nodo(12); torre(e, M, x - 11 * w, 9 * w, 7.4 * w, -20, y + alto * w, False); e.caja('muroS', M, x - 5 * w, x + 13 * w, 5 * w, 17 * w, -20, y + 7 * w, 13, 13); e.prisma('teja', rect(M, x - 5.6 * w, x + 13.6 * w, 4.4 * w, 17.6 * w), M.y + y + 7 * w, M.y + y + 11 * w, 3, 4, pol2=rect(M, x - 1 * w, x + 9 * w, 10.6 * w, 11.4 * w))


def atalaya(e, M):
    """una torre vigia con lo que queda de su cerca: los panos rotos, cada vez mas bajos, y un cubo desmochado"""
    e.nodo(11); torre(e, M, 0, 0, 5, -4, 23, False); e.cuadro('porton', M.p(-1.6, 5.4, -5.12), M.p(1.6, 5.4, -5.12), 4.4, (0, 1, 0, 1), (1, 1, 1)); r = np.random.RandomState(12)
    for sg, L, h0 in ((1, 24, 9.0), (-1, 20, 7.0)):
        X = np.linspace(5, L, 8); Y = np.maximum(1.2, h0 * (1 - .10 * np.arange(8)) + r.uniform(-1.6, 1.4, 8))
        for z, c in ((-1.1, (.94, .92, .88)), (1.1, (.66, .64, .66))): e.tira('sillarejo', [M.p(sg * x, y, z) for x, t in zip(X, Y) for y in (-6, t)], [(x / 6, (y + 6) / 6) for x, t in zip(X, Y) for y in (-6, t)], c)
        e.tira('sillarejo', [M.p(sg * x, t, z) for x, t in zip(X, Y) for z in (-1.1, 1.1)], [(x / 6, v) for x in X for v in (0, .4)], (1, .98, .94))
    c = circulo(M, 24, 0, 3.2, 9); e.prisma('sillarejo', c, M.y - 6, M.y + 7.5, 6, 6); e.tapa('sillarejo', c, M.y + 7.5, 6, .8)


def santa_barbara(e, M):
    """el castillo de Santa Barbara: tres recintos escalonados en la roca, los baluartes del frente y el macho en lo mas alto"""
    for x0, x1, z0, z1, y0, y1, b in ((-56, 50, -32, 12, 34, 58, 6), (-40, 32, -20, 18, 50, 76, 5), (-26, 14, -9, 20, 66, 90, 4)):
        e.nodo(12); m = 3.2; e.prisma('sillarejo', rect(M, x0 - m, x1 + m, z0 - m, z1 + m), M.y + y0, M.y + y1 - 7, 8, 8, base=.85, pol2=rect(M, x0, x1, z0, z1)); e.caja('muroS', M, x0, x1, z0, z1, y1 - 7, y1, 13, 13, techo='explanada'); almenado(e, rect(M, x0, x1, z0, z1), M.y + y1)
        e.nodo(12); [torre(e, M, x, z0, b, y0 - 4, y1 + 4, i % 2 == 0, 8) for i, x in enumerate(np.linspace(x0, x1, 3 if x1 - x0 < 60 else 4))]
    e.nodo(12); e.caja('muroS', M, -18, 6, -4, 14, 88, 100, 13, 13); e.prisma('teja', rect(M, -18.6, 6.6, -4.6, 14.6), M.y + 100, M.y + 104, 3, 4, pol2=rect(M, -13, 1, 4, 6)); torre(e, M, -20, 4, 5.4, 84, 110, False); e.cuadro('cono', M.p(-20.2, 110, 4), M.p(-19.8, 110, 4), 12, (0, 1, 0, 1), (.5, .5, .5))


def iglesia(e, M, k, casa, azul=False):
    """la iglesia del pueblo: la nave con contrafuertes, la portada, el ojo de buey y la torre con su cuerpo de campanas. azul: el remate
    en cupula de teja vidriada, como en tierras valencianas"""
    e.nodo(11); N = Marco(M.p(-4, 0, 3), M.ang); casa(e, N, 10 * k, 24 * k, 9 * k, 'sillarejo'); [e.caja('sillarejo', N, x * k - .7 * k, x * k + .7 * k, z * k, z * k + 1.5 * k, -2, 7 * k, 5, 5, techo='sillarejo') for x in (-.5, 10.5) for z in (6, 12, 18)]
    e.cuadro('porton', N.p(5.6 * k, -.4, -.12), N.p(9 * k, -.4, -.12), 5.0 * k, (0, 1, 0, 1), (1, 1, 1)); e.cuadro('cornisa' if 'cornisa' in e.prop else 'hormigon', N.p(5.2 * k, 5.0 * k, -.3), N.p(9.4 * k, 5.0 * k, -.3), .5 * k, (0, 1, 0, 1), (1, 1, .96))
    c = [N.p((7.3 + .7 * np.cos(a)) * k, (7.0 + .7 * np.sin(a)) * k, -.14) for a in np.arange(8) * np.pi / 4]; e.tira('cono', [c[i] for i in (0, 1, 7, 2, 6, 3, 5, 4)], [(0, 0)] * 8, (.40, .42, .50))
    x0, x1, z0, z1 = -4 * k, 2 * k, -2 * k, 4 * k; q = lambda d: rect(M, x0 - d, x1 + d, z0 - d, z1 + d); e.nodo(11); e.prisma('sillarejo', q(.35 * k), M.y - 2, M.y + 3 * k, 6, 6, pol2=q(0), base=.8); e.prisma('muroS', q(0), M.y + 3 * k, M.y + 14 * k, 13, 13)
    for y in (14, 20.4): e.prisma('sillarejo', q(.05), M.y + y * k, M.y + (y + .5) * k, 5, 2, pol2=q(.55 * k), tono=1.1); e.tapa('sillarejo', q(.55 * k), M.y + (y + .5) * k, 5, 1.0)
    e.prisma('cuerpoC', q(-.1), M.y + 14.5 * k, M.y + 20.4 * k, 6 * k, 5.9 * k); x, z = -1 * k, 1 * k
    if azul: e.prisma('sillarejo', circulo(M, x, z, 2.7 * k, 8, np.pi / 8), M.y + 20.9 * k, M.y + 22.4 * k, 4, 4, tono=1.05); cupula(e, 'azul', M, x, z, 2.9 * k, 22.4 * k, 3.4 * k, 8, 3); y = 25.8 * k; [e.prisma('sillarejo', rect(M, u - .3 * k, u + .3 * k, v - .3 * k, v + .3 * k), M.y + 20.9 * k, M.y + 22.8 * k, 3, 3, pol2=rect(M, u - .05, u + .05, v - .05, v + .05)) for u in (x0, x1) for v in (z0, z1)]
    else: e.prisma('teja', q(.6 * k), M.y + 20.9 * k, M.y + 26 * k, 3, 4, pol2=q(-2.95 * k)); y = 26 * k
    e.cuadro('cono', M.p(x - .1, y, z), M.p(x + .1, y, z), 2.4 * k, (0, 1, 0, 1), (.3, .3, .3)); e.cuadro('cono', M.p(x - .6 * k, y + 1.5 * k, z), M.p(x + .6 * k, y + 1.5 * k, z), .2 * k, (0, 1, 0, 1), (.3, .3, .3))


# ---------------------------------------------------------------- faros y noria
def faro(e, M, k, casa):
    """un faro de los nuestros: la casa del farero, la torre blanca que se estrecha, los dos balcones y la linterna de cristal"""
    n = 12; f = lambda r: circulo(M, 0, 0, r * k, n); y = lambda h: M.y + h * k; e.nodo(11); e.prisma('sillarejo', f(4.4), M.y - 6, y(1.2), 6, 6, tono=1.1); e.prisma('faro', f(3.3), y(1.2), y(23), 20.7 * k, 21.8 * k, pol2=f(2.2))
    e.prisma('cal', f(2.2), y(23), y(24), 4, 2, pol2=f(3.3), tono=.9); e.tapa('cal', f(3.3), y(24)); e.prisma('cono', f(3.25), y(24.9), y(25.15), 4, 1, tono=.7); [e.prisma('cono', circulo(M, 3.2 * k * np.cos(a), 3.2 * k * np.sin(a), .07 * k, 3), y(24), y(25), 1, 1, tono=.7) for a in np.arange(8) * np.pi / 4]
    e.prisma('cal', f(1.9), y(24), y(25.2), 4, 2); e.prisma('intempo', f(1.6), y(25.2), y(28), 3, 3, tono=1.35); e.prisma('cal', f(1.7), y(28), y(28.3), 3, 1, pol2=f(2.0), tono=.9); cupula(e, 'cono', M, 0, 0, 2.0 * k, 28.3 * k, 1.7 * k, 10, 3, tono=1.3); e.cuadro('cono', M.p(-.08, 30 * k, 0), M.p(.08, 30 * k, 0), 2 * k, (0, 1, 0, 1), (.4, .4, .4))
    N = Marco(M.p(-8.5 * k, 0, 1.6 * k), M.ang); casa(e, N, 17 * k, 9 * k, 4.6 * k, 'cal'); [e.cuadro('cono', N.p(x * k, a * k, -.1), N.p((x + 1.3) * k, a * k, -.1), h * k, (0, 1, 0, 1), c) for x, a, h, c in ((2, 1.4, 1.8, (.3, .34, .42)), (4.6, 1.4, 1.8, (.3, .34, .42)), (11.2, 1.4, 1.8, (.3, .34, .42)), (13.8, 1.4, 1.8, (.3, .34, .42)), (15.4, 0, 2.6, (.34, .46, .62)))]
    if 'halo' in e.prop: e.cruz('halo', np.array(M.p(0, 21.6 * k, -2.2 * k)), 10 * k, 10 * k, 1, -M.ang, uno=True)


def noria(e, M, r=9.0):
    """la noria de la acequia mayor: la rueda de madera con sus cangilones entre dos pilares de ladrillo y los arcos que se llevan el agua"""
    e.nodo(11); y0 = r - 1.6; b = 1.1
    for z, c in ((-b, (1, .98, .94)), (b, (.74, .70, .68))): e.cuadro('ruedaN', M.p(-r, y0 - r, z), M.p(r, y0 - r, z), 2 * r, (0, 1, 0, 1), c)
    A = np.arange(17) * np.pi / 8
    for q in (.83, .925): e.tira('cono', [M.p(q * r * np.cos(a), y0 + q * r * np.sin(a), z) for a in A for z in (-b, b)], [(i / 2, v) for i in range(17) for v in (0, 1)], (.78, .60, .44) if q < .9 else (.66, .52, .40))
    for a in A[:-1]: e.tira('cono', [M.p(q * r * np.cos(a), y0 + q * r * np.sin(a), z) for q in (.8, 1.0) for z in (-b, b)], [(0, 0), (1, 0), (0, 1), (1, 1)], (.9, .72, .54))
    for z in (-2.6, 2.6): e.caja('sillarejo', M, -2.2, 2.2, z - .7, z + .7, -3, 1.5, 5, 5, techo='sillarejo'); e.caja('sillarejo', M, -1.3, 1.3, z - .7, z + .7, 1.5, y0 + .5, 5, 5, techo='sillarejo'); e.caja('cono', M, -.35, .35, z - .9, z + .9, y0 - .35, y0 + .35, 2, 2)
    h = r * 1.62; n = 6; w = 6.4; x0 = r * .72
    for i in range(n):
        e.nodo(11); a = x0 + i * w
        for z, c in ((-1.1, (1, .98, .95)), (1.1, (.72, .68, .68))): e.cuadro('arcosN', M.p(a, h - w * 1.02, z), M.p(a + w, h - w * 1.02, z), w * 1.02, (0, 1, 0, 1), c)
        e.caja('sillarejo', M, a - 1.05, a + 1.05, -1.1, 1.1, -3, h - w * .62, 5, 5)
    e.caja('sillarejo', M, x0 + n * w - 1.05, x0 + n * w + 4, -1.1, 1.1, -3, h, 5, 5, techo='sillarejo'); e.nodo(11); e.tapa('rio', rect(M, x0, x0 + n * w + 4, -.8, .8), M.y + h + .05, 6); e.tapa('rio', rect(M, -60, 14, -3.6, 3.6), M.y + .25, 9); [e.cruz('canas', np.array(M.p(x, -.2, z)), 9, 3.4, 1, .1) for x in range(-56, 12, 9) for z in (-5, 5.4)]


# ---------------------------------------------------------------- las montanas rusas de Salou, de fondo
def curva(P, paso):
    """una curva suave (Catmull-Rom) por los puntos P, a tramos de unos `paso` metros"""
    P = np.asarray(P, float); Q = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); o = []
    for a, b, c, d in zip(Q[:-3], Q[1:-2], Q[2:-1], Q[3:]):
        n = max(1, int(np.ceil(np.linalg.norm(c - b) / paso))); t = np.arange(n)[:, None] / n; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.concatenate([*o, P[-1:]])


def rizo(x, r, z, dz, n=10, y=4.0): return [(x + r * .92 * np.sin(a), y + r - r * np.cos(a), z + dz * k / n) for k, a in enumerate(np.linspace(0, 2 * np.pi, n + 1))]


def montana(e, M, P, via, pie, paso=9.0, g=1.5, k=1.0, cada=16.0, tramo=24.0, suelo=-16.0):
    """una montana rusa: la via (dos cintas en cruz, para que se vea por todos lados) y debajo sus caballetes. En los rizos, sin apoyos"""
    C = curva(P, paso) * k; W = np.array([M.p(*p) for p in C]); d = np.gradient(W, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; pl = np.hypot(d[:, 0], d[:, 2]); u = np.stack([-d[:, 1] * d[:, 0] / (pl + .05), pl, -d[:, 1] * d[:, 2] / (pl + .05)], 1); u /= np.linalg.norm(u, axis=1, keepdims=True); h = np.cross(d, u); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(W, axis=0), axis=1))])
    for i in range(0, len(W) - 1, 26):
        e.nodo(12); j = range(i, min(i + 27, len(W)))
        for o, c in ((u, (1, 1, 1)), (h, (.82, .82, .86))): e.tira(via, [W[q] + f * g * o[q] for q in j for f in (-1, 1)], [(s[q] / 7, f) for q in j for f in (0, 1)], c)
    x = C[:, 0]; e.nodo(12); n = 0
    for i in range(len(W) - 1):
        a, b = W[i], W[i + 1]
        if abs(x[i + 1] - x[i]) < .8 or pl[i] < .16 or u[i][1] < .2 or min(a[1], b[1]) - M.y < 5: continue
        if any(abs(x[q] - x[i]) < 6 and C[q][1] < C[i][1] - 4 and abs(C[q][2] - C[i][2]) < 9 and 3 < abs(q - i) < 14 for q in range(max(0, i - 13), min(len(C), i + 14))): continue
        y = M.y + suelo; e.tira(pie, [(a[0], y, a[2]), a, (b[0], y, b[2]), b], [(s[i] / tramo, 0), (s[i] / tramo, (a[1] - y) / tramo), (s[i + 1] / tramo, 0), (s[i + 1] / tramo, (b[1] - y) / tramo)], (.94, .94, .96)); n += 1
        if n % 26 == 0: e.nodo(12)


def salou(e, g, M, k=1.0):
    """el parque de Salou, a la espalda de la autopista: la blanca de las cinco jorobas (76 m), la roja de los rizos (45 m) y la torre del
    lanzamiento (112 m), con los paseos encendidos al pie"""
    montana(e, M, [(-132, 5, 26), (-120, 9, 26), (-66, 70, 26), (-57, 76, 26), (-49, 68, 26), (-37, 16, 26), (-28, 5, 26), (-16, 22, 26), (-2, 58, 26), (6, 61, 26), (14, 57, 26), (28, 14, 27), (36, 6, 27), (46, 24, 27), (57, 46, 27), (66, 45, 27), (80, 14, 26), (92, 7, 20), (106, 16, 8), (104, 24, -4), (90, 30, -10), (76, 8, -12), (64, 20, -12), (54, 36, -12), (46, 35, -12), (32, 8, -12), (18, 27, -12), (10, 27, -12), (-4, 7, -12), (-18, 21, -12), (-27, 20, -12), (-42, 6, -12), (-80, 7, -10), (-110, 6, 4)], 'viaA', 'pvA', 9, 1.5, k)
    montana(e, M, [(-34, 4, -60), (-26, 6, -60), (10, 42, -60), (18, 45, -60), (26, 40, -60), (36, 12, -58), *rizo(48, 17, -56, 9), (62, 6, -46), (72, 22, -44), (80, 34, -42), (88, 30, -36), (84, 14, -34), (78, 8, -34), *rizo(66, 11, -34, 8, 8, 5.0), *rizo(48, 10, -26, 8, 8, 5.0), (34, 6, -20), (18, 15, -22), (4, 10, -26), (-8, 16, -30), (-20, 7, -34), (-32, 5, -44)], 'viaB', 'pvB', 7, 1.4, k)
    x = -158; montana(e, M, [(x - 84, 3, 0), (x - 30, 4, 0), (x - 17, 12, 0), (x - 11, 34, 0), (x - 8, 70, 0), (x - 6.5, 100, 0), (x - 3.5, 110, 0), (x, 112, 0), (x + 3.5, 110, 0), (x + 6.5, 100, 0), (x + 8, 70, 0), (x + 11, 34, 0), (x + 17, 12, 0), (x + 30, 4, 0), (x + 56, 5, 0)], 'viaC', 'pvC', 9, 1.7, k)
    for y0, y1, a in ((-6, 56, 9.5), (52, 104, 7.4)):              # la celosia roja que la sujeta
        e.nodo(12)
        for z in (-3.2, 3.2): e.cuadro('pvC', M.p((x - a) * k, y0 * k, z), M.p((x + a) * k, y0 * k, z), (y1 - y0) * k, (.05, 1.05 if a > 8 else .8, 0, (y1 - y0) / 20), (1, 1, 1))
    for i, (a, b, z, h) in enumerate(((-200, -76, -30, 24), (-84, 40, -74, 26), (32, 152, -70, 24), (-60, 90, 50, 30))): e.nodo(12); e.cuadro('parque', M.p(a * k, -2, z * k), M.p(b * k, -2, z * k), h * k, (.13 * i, .13 * i + .92, 0, 1), (1, 1, 1))
    if 'halo' in e.prop:
        for q in ((-57, 76, 26), (4, 61, 26), (61, 46, 27), (50, 36, -12), (14, 27, -12), (18, 45, -60), (48, 38, -52), (80, 34, -42), (-158, 112, 0), (-158, 70, -4), (-120, 8, -30), (-40, 8, -74), (30, 8, -76), (100, 8, -70)): e.grupo(('pv', int(q[0]) // 90), 12); e.cruz('halo', np.array(M.p(q[0] * k, q[1] * k - 6, q[2] * k - 2)), 12, 12, 1, -M.ang, uno=True)
