"""ruta_murcia.py: MURCIA, tercera etapa de la RUTA ESPANOLA (docs/RUTA_ESPANOLA.md): SEG69.DAT. Todo hecho aqui: la huerta con sus
naranjos, barracas y la noria, Monteagudo, el Segura con el puente viejo y la sardina, la Glorieta, el palacio, la catedral, el teatro,
la Gran Via de palmeras, la plaza redonda, la de toros y la Fuensanta en su sierra. Trazado: ruta_traza.mu; texturas: ruta_tex_mu.py;
piezas de base: madrid.py y ruta_mancha.py."""
import sys
import numpy as np
import ruta_traza as rt, ruta_mancha as rm
from madrid import Marco, luz, rango, banda, cruzan
from madrid_mon import circulo, rect, cupula, rueda
from ruta_mancha import sitio, cartel, portico

YO = sys.modules[__name__]
RIO_Y = -8.0
C0, C1 = rt.MU_CIUDAD; PUENTE = rt.MU_PUENTE
CERROS = [(290, 205, 0, 26, 92), (5030, 195, 0, 30, 96), (5030, 330, 40, 46, 150), (4810, 230, 0, 24, 100), (5260, 235, 0, 30, 110), (5450, 210, 10, 22, 90), (4700, 0, -300, 40, 170), (5250, 0, -330, 46, 180), (5650, 0, 330, 34, 170), (500, 155, 0, 7, 62), (710, 158, 0, 6, 62), (930, 175, 0, 7, 60), (500, 0, -420, 40, 190), (1050, 0, 430, 34, 190)]
# lo que se ve de frente al entrar en cada curva: s, d, media anchura que se le deja libre
VISTAS = [(290, 205, 60), (500, 152, 34), (710, 150, 34), (930, 168, 50), (1560, 168, 42), (1800, 166, 44), (2030, 160, 34), (2360, 176, 56), (2830, 162, 42), (3640, 168, 44), (4330, 172, 50), (5030, 195, 50)]
# la huerta: desde, hasta, lado o 0, cultivo
HUERTA = [(0, 280, 1, 'huertoN'), (0, 280, -1, 'lechugas'), (280, 500, -1, 'huertoL'), (280, 500, 1, 'huertoN'), (500, 710, 1, 'pimientos'), (500, 710, -1, 'huertoN'), (710, 930, -1, 'lechugas'), (710, 930, 1, 'huertoL'), (930, 1130, 1, 'huertoN'), (930, 1130, -1, 'pimientos'), (1130, 1250, 0, 'huertoL'),
          (4640, 4830, 1, 'huertoL'), (4640, 4830, -1, 'huertoN'), (4830, 5480, 0, 'monteB'), (5480, 5800, 1, 'huertoN'), (5480, 5800, -1, 'huertoL')]
CAMPOS = ('huertoN', 'lechugas', 'huertoL', 'pimientos', 'huertoN', 'monteB', 'lechugas')


# Q, en las funciones de abajo: la etapa (el modulo) de la que salen C0, C1, PUENTE, HUERTA, ZONAS...: esta misma si no se dice otra (las
# de ruta_levante.py y ruta_valencia.py usan estas piezas)
def en_ciudad(s, Q=None): Q = Q or YO; return Q.C0 <= s < Q.C1
def en_puente(s, m=0, Q=None): Q = Q or YO; return Q.PUENTE[0] - m < s < Q.PUENTE[1] + m


def cultivo(s, sg, Q=None):
    for a, b, l, c in (Q or YO).HUERTA:
        if a <= s < b and l in (0, sg): return c
    return 'huertoN'


def suelo(e, t):
    g = rm.Terreno(t, CERROS, rt.MU_RIO, RIO_Y, 34, 34, 0.0, (C0 - 60, C1 + 40)); r = np.random.RandomState(14); par = r.randint(len(CAMPOS), size=(len(g.X) // 3 + 2, len(g.Z) // 4 + 2))
    def tex(i, j):
        k = np.s_[i:i + 2, j:j + 2]; s = g.S[g.ic[i, j]]; q = g.G[i, j] - g.C[g.ic[i, j]][[0, 2]]; w = t.rumbo(s); sg = 1 if q @ np.array([np.cos(w), -np.sin(w)]) > 0 else -1
        if abs(g.v[k]).min() < 80 and g.dc[k].min() < 900: return 'monteB'
        if np.ptp(g.H[k]) > 13: return 'monteB'
        if en_ciudad(s) and g.dc[k].min() < 250: return 'baldosa'
        return cultivo(s, sg) if g.dc[k].min() < 130 else CAMPOS[par[i // 3, j // 4]]
    return rm.terreno(e, t, g, tex)


def lat(t, s, sg, d): return t.hueco(s, sg * (t.ancho(s) + 2.1 + d))


def calles(e, t, Q=None):
    """la calzada y sus bordes: acera en la ciudad (Q.C0 a Q.C1); fuera, la cuneta y su talud"""
    import madrid as md
    Q = Q or YO
    C = sorted(set(list(range(0, t.largo, 64)) + [t.largo, *Q.PUENTE, Q.C0, Q.C1]))
    for s0, s1 in zip(C[:-1], C[1:]):
        m = (s0 + s1) / 2; e.nodo(6); md.calzada(e, t, s0, s1, tx='asfalto')
        if en_puente(m, 0, Q): continue
        for sg in (-1, 1):
            e.nodo(7); F = [lambda s, d=d, sg=sg: lat(t, s, sg, d) for d in ((0, 9, 34, 46) if en_ciudad(m, Q) else (0, 6, 30))]
            if en_ciudad(m, Q):
                banda(e, t, 'baldosa', s0, s1, F[0], F[1], .14, .14, lambda s, l: (s / 9, l), paso=16); banda(e, t, 'baldosa', s0, s1, F[1], F[2], .13, .02, lambda s, l: (s / 14, l * 1.8), paso=16); banda(e, t, 'baldosa', s0, s1, F[2], F[3], .02, -5, lambda s, l: (s / 14, l), paso=16, tono=.85)
            else: banda(e, t, 'cuneta', s0, s1, F[0], F[1], .0, -.3, lambda s, l: (s / 14, l * .5), paso=16); banda(e, t, 'cuneta', s0, s1, F[1], F[2], -.3, -4.4, lambda s, l: (s / 14, .5 + l * 1.7), paso=16, tono=.94)
    for s in (Q.C0, Q.C1, *Q.PUENTE):                                 # donde cambia el borde: un murete tapa el escalon
        e.nodo(8)
        for sg in (-1, 1): a, b = (t.p(s, lat(t, s, sg, d), -5) for d in (0, 46)); e.cuadro('muroR', a, b, 5.12, (0, 6, 0, .7), (.86, .84, .8))
    cu = luz(np.array([0, 1.0, 0])); a = t.ancho(0) + 2.1; e.nodo(8)                                       # el talud antes de la entrada, hasta la union (ruta_union.py)
    for sg in (-1, 1): e.tira('cuneta', [(sg * a, .0, 24), (sg * (a + 30), -4.4, 24), (sg * a, .0, 0), (sg * (a + 30), -4.4, 0)], [(0, 0), (4, 0), (0, 2), (4, 2)], cu)


# ---------------------------------------------------------------- el rio
def rio(e, t, g):
    """el Segura entre muros, con su paseo de palmeras; el puente nuestro, el viejo aguas arriba y, aguas abajo, la sardina"""
    a, b = PUENTE; R = lambda s: t.ancho(s) + 2.5; o, u = g.rio; ade = np.array([u[1], -u[0]]); Q = lambda x, v, y: np.array([*(o[[0, 2]] + u * x + ade * v)])[[0, 0, 1]] * [1, 0, 1] + [0, y, 0]
    for sg in (1, -1):
        e.nodo(8); W = rango(a - 6, b + 6, 16); e.tira('oro', [t.p(s, sg * R(s), h) for s in W for h in (-1.9, .15)], [(s / 8, h) for s in W for h in (0, .3)], (.92, .9, .85)); e.tira('oro', [t.p(s, sg * R(s), h) for s in W for h in (.15, 1.15)], [(s / 6, h) for s in W for h in (0, .5)], (1, .98, .94))
        for s in np.linspace(a + 4, b - 4, 6): e.grupo(('pf', sg)); e.cruz('farola', t.p(s, sg * (R(s) + .1), 1.1), 2.1, 7.6, 1, t.rumbo(s))
    for v in (-23, 0, 23): e.nodo(8); M = Marco(Q(0, v, 0), t.rumbo(rt.MU_RIO)); e.caja('oro', M, -R(a), R(a), -1.4, 1.4, RIO_Y - 4, -1.8, 6, 6, tono=.92)
    xs = np.arange(-700, 701, 50.0)
    for i in range(0, len(xs) - 1, 5): q = xs[i:i + 6]; e.nodo(11); e.tira('rio', [Q(x - 0, v + 0, RIO_Y) for x in q for v in (-46, 46)], [(x / 40, v) for x in q for v in (0, 2.4)], (.96, 1, 1))
    ho = R(rt.MU_RIO)                                           # los muros y el paseo: por debajo del puente, solo hasta el tablero
    for sg in (-1, 1):
        for q in ([-ho, ho], *(np.array([ho, 50, 100, 150, 200]) * k for k in (-1, 1)), *(np.array([200, 250, 300, 350, 400]) * k for k in (-1, 1))):
            q = sorted(q); bajo = abs(q[0]) == abs(q[-1]); y1 = -1.7 if bajo else .9
            e.nodo(9); e.tira('muroR', [Q(x, sg * 45, y) for x in q for y in (RIO_Y - 3, y1)], [(x / 8, y) for x in q for y in (0, 1.5)], (.98, .95, .9) if sg > 0 else (.84, .82, .79))
            if bajo: continue
            e.tira('muroR', [Q(x, sg * w, .9) for x in q for w in (45, 45.7)], [(x / 8, y) for x in q for y in (0, .1)], (1, 1, .97)); e.tira('baldosa', [Q(x, sg * w, y) for x in q for w, y in ((45.7, -.5), (98, -.9))], [(x / 14, y) for x in q for y in (0, 4)], (.98, .97, .94))
        for x in np.arange(-390, 391, 17.0):
            if abs(x) < 24 or 50 < x < 86: continue
            e.grupo(('pr', sg, int(x) // 90), 9); e.cruz('palmera', Q(x, sg * 52, -.7), 6.6, 13, 1, x)
    e.nodo(9); x0, x1 = 64, 73                                   # el puente viejo y el templete de su cabecera
    for x, c in ((x0, (1, 1, 1)), (x1, (.8, .78, .75))): e.tira('peligros', [Q(x, v, y) for v in (-46, 46) for y in (-14, 2.2)], [(i, h) for i in (0, 1) for h in (0, 1)], c)
    e.tira('baldosa', [Q(x, v, 1.4) for v in np.linspace(-46, 46, 5) for x in (x0, x1)], [(i, j) for i in range(5) for j in (0, .6)], (.95, .95, .92)); M = Marco(Q(68.5, 50, -.6), t.rumbo(rt.MU_RIO)); e.nodo(9); e.caja('muA', M, -4, 4, -3, 3, 0, 7.4, 11, 7.2); e.caja('cornisa', M, -4.4, 4.4, -3.4, 3.4, 7.4, 8.4, 6, 1.6, techo='teja'); e.caja('oro', M, -1.8, 1.8, -1.8, 1.8, 8.4, 11, 4, 4); cupula(e, 'cupula', M, 0, 0, 1.9, 11, 2.4, 8, 3); e.cuadro('cono', M.p(-.08, 13.2, 0), M.p(.08, 13.2, 0), 1.8, (0, 1, 0, 1), (.4, .4, .4))
    e.nodo(9); e.tira('sardina', [Q(x, 20, y) for x in (-68, -26) for y in (RIO_Y + .5, RIO_Y + 21.5)], [(i, h) for i in (0, 1) for h in (0, 1)], (1, 1, 1)); [e.cruz('chorro', Q(-47 + 17 * np.cos(k), 20 + 6 * np.sin(k), RIO_Y - .3), 5, 11, 1.02, k) for k in np.arange(6) * np.pi / 3]


# ---------------------------------------------------------------- la huerta
def monteagudo(e, M):
    """la pena en gradas irregulares, el castillo arabe y la estatua"""
    r = np.random.RandomState(6); n = 13; A = np.arange(n) * 2 * np.pi / n; P = [(46, -10), (38, 7), (33, 16), (24, 23), (19, 33), (13, 38)]; J = [r.uniform(.84, 1.18, n) for _ in P]; anillo = lambda i: [M.q(P[i][0] * J[i][k] * np.cos(a) * 1.25, P[i][0] * J[i][k] * np.sin(a)) for k, a in enumerate(A)]
    for i in range(len(P) - 1): e.nodo(12); e.prisma('pena', anillo(i), M.y + P[i][1], M.y + P[i + 1][1], 15, 15, pol2=anillo(i + 1), tono=1.04)
    e.nodo(12); e.tapa('pena', anillo(-1), M.y + P[-1][1], 14); y = P[-1][1]; e.nodo(12)
    for x, z, a, h in ((-13, -4, 3.4, 9), (12, -5, 3.6, 8), (-6, 7, 3, 8), (8, 7, 3, 7)): e.caja('sillarejo', M, x - a, x + a, z - a, z + a, y - 9, y + h, 6, 6, techo='sillarejo'); e.caja('almenas', M, x - a - .2, x + a + .2, z - a - .2, z + a + .2, y + h - .8, y + h + 1.6, 3.6, 2.4)
    e.caja('sillarejo', M, -13, 12, -5, 7, y - 9, y + 5.4, 6, 6, techo='sillarejo'); e.caja('sillarejo', M, -2.6, 2.6, -2.6, 2.6, y + 5, y + 11, 5, 5, techo='cal'); e.nodo(12); e.cuadro('cristo', M.p(-4.6, y + 11, 0), M.p(4.6, y + 11, 0), 18.4, (0, 1, 0, 1), (1, 1, 1))


def barraca(e, M, k=1.0, an=6.6, fo=11):
    """la barraca de la huerta: paredes bajas de cal, el tejado de manto hasta casi el suelo y la cruz en el caballete"""
    a, h, y = an / 2 * k, 1.9 * k, 7.0 * k; v = .7 * k; e.caja('cal', M, -a, a, 0, fo * k, -1.5, h, 6, 3)
    for z, c in ((-.02, (1, 1, 1)), (fo * k, (.8, .78, .76))): e.tira('barraca', [M.p(-a, 0, z), M.p(-a, h, z), M.p(0, 0, z), M.p(0, y - .5, z), M.p(a, 0, z), M.p(a, h, z)], [(0, 0), (0, h / y), (.5, 0), (.5, 1), (1, 0), (1, h / y)], c)
    for sg in (-1, 1): e.tira('paja', [M.p(sg * (a + v), h * .52, z) if i == 0 else M.p(0, y, z) for z in (-v, fo * k + v) for i in (0, 1)], [(0, 0), (0, 2.2), (3.4, 0), (3.4, 2.2)], (1.0, .97, .9) if sg < 0 else (.86, .82, .76))
    for z in (-v + .1, fo * k + v - .1): e.cuadro('cono', M.p(-.1, y - .2, z), M.p(.1, y - .2, z), 1.5, (0, 1, 0, 1), (.8, .6, .45)); e.cuadro('cono', M.p(-.45, y + .6, z), M.p(.45, y + .6, z), .2, (0, 1, 0, .2), (.8, .6, .45))


def noria(e, M, r=9.0):
    """la noria de la acequia mayor: la rueda entre dos pilares y el acueducto"""
    e.nodo(11); N = Marco(M.p(0, 0, 0), M.ang + np.pi / 2); rueda(e, 'cono', N, 0, r - 1.6, 0, r, .8); A = np.arange(17) * np.pi / 8
    for i in range(16): c, s = np.cos(A[i]), np.sin(A[i]); e.tira('canas' if False else 'hormigon', [N.p(x, r - 1.6 + (r + o) * s, (r + o) * c) for x in (-1, 1) for o in (-1.3, .5)], [(0, 0), (0, .3), (.4, 0), (.4, .3)], (.62, .44, .30))
    for z in (-2.4, 2.4): e.caja('sillarejo', M, -1.4, 1.4, z - .7, z + .7, -2, r + .4, 5, 5, techo='sillarejo')
    e.nodo(11)
    for i in range(5):
        x = 11 + i * 7.4; e.caja('sillarejo', M, x - 1, x + 1, -1, 1, -2, r * 1.5, 5, 5)
    e.caja('sillarejo', M, 6, 44, -1.2, 1.2, r * 1.5, r * 1.5 + 2.4, 5, 5, techo='rio'); e.nodo(11); e.tapa('rio', rect(M, -60, 14, -3.6, 3.6), M.y + .25, 9); [e.cruz('canas', np.array(M.p(x, -.2, z)), 9, 3.4, 1, .1) for x in range(-56, 12, 9) for z in (-5, 5.4)]


def casa_huerta(e, M, r):
    """una casa de la huerta, con su emparrado y la palmera"""
    e.nodo(9); al = r.uniform(5, 7); rm.casa(e, M, 13, 8.5, al, ('casas', 'cal')[r.randint(2)]); rm.casa(e, Marco(M.p(-9, 0, 2), M.ang), 9, 6, 3.4, 'cal'); e.grupo(('ph', int(M.o[0]) // 60, int(M.o[1]) // 60), 9); e.cruz('palmera', np.array(M.p(16, -.4, -2)), 6.4, 12.5, 1, .5); e.cruz('limonero', np.array(M.p(-12, -.3, -3)), 4.6, 4.8, 1, .2)


# ---------------------------------------------------------------- la ciudad
def bloque(e, M, an, fo, plantas, est, r, detras=False):
    """un edificio de la calle: tiendas, cuerpo por parejas de plantas, cornisa y terraza (o tejado) con su casetilla. detras: el de la
    segunda fila, sin tiendas ni casetilla, que las tapa el de delante"""
    e.nodo(6); hb = 5.0; h = hb + plantas * 3.6; ca = (0, 1, 3); mv = 7.2 if est < 'muE' else 14.4
    if detras: e.caja(est, M, 0, an, 0, fo, hb - mv, hb, 11 if est < 'muE' else 14, mv, caras=ca); r = r if r % 3 == 0 else 2
    else: e.caja('tiendas', M, 0, an, 0, fo, 0, hb, 14, hb, base=.78, caras=ca); e.caja('oro', M, 0, an, 0, fo, -4.5, 0, 8, 8, caras=ca)
    e.caja(est, M, 0, an, 0, fo, hb, h, 11 if est < 'muE' else 14, mv, caras=ca); e.caja('cornisa', M, -.4, an + .4, -.5, fo + .4, h, h + 1.5, 6, 1.5, techo=None if r % 3 == 0 else 'cal')
    if r % 3 == 0:
        a, b = rect(M, -.4, an + .4, -.5, fo + .4), rect(M, 2.5, an - 2.5, fo * .45, fo * .55); e.prisma('teja', a, M.y + h + 1.5, M.y + h + 5, 5, 4, pol2=b)
    elif r % 3 == 1: e.caja(est, M, an * .3, an * .68, 2, fo * .7, h + 1.5, h + 5, 11, mv, techo='cal')


ZONAS = [(C0 + 6, 1370, 'nueva'), (1494, 1600, 'media'), (1600, 2280, 'vieja'), (2280, 2560, 'vieja'), (2560, 3170, 'vieja'), (3170, 3650, 'gran'), (3650, 4300, 'media'), (4300, C1 - 4, 'nueva')]
EST = {'vieja': ('muA', 'muB', 'muC', 'muD', 'muA', 'muC'), 'media': ('muA', 'muC', 'muE', 'muF', 'muD', 'muG'), 'gran': ('muC', 'muA', 'muF', 'muC', 'muG'), 'nueva': ('muE', 'muF', 'muG', 'muE')}
PLANTAS = {'vieja': (3, 5), 'media': (4, 8), 'gran': (6, 10), 'nueva': (6, 11)}


def ciudad(e, t, g, ocupado, Q=None):
    Q = Q or YO; r = np.random.RandomState(33); puestos = list(ocupado); n = 0
    def libre(M, an, fo):
        q = rect(M, 0, an, 0, fo); m = [np.asarray(p) for p in q] + [M.q(an / 2, 0), M.q(an / 2, fo), M.q(0, fo / 2), M.q(an, fo / 2), M.q(an / 2, fo / 2)]
        if min(g.libre(p) for p in m) < 5.5: return False
        c = np.mean(q, 0); pp = [c + (np.asarray(p) - c) * .985 for p in q]; return not any(cruzan(pp, o) for o in puestos)
    def tapada(M, an, sg):
        """si delante de esa fachada, hacia la calle, hay casa en todo su ancho (Rev 2.15.93: si no la hay, lleva sus tiendas)"""
        return all(any(cruzan(rect(M, x - .5, x + .5, -26, -2), o) for o in puestos[len(ocupado):]) for x in (2, an * .3, an * .5, an * .7, an - 2))
    for a, b, z, *lados in Q.ZONAS:
        for sg in lados or (-1, 1):
            for fila in (0, 1):
                s = a
                while s < b - 6:
                    an = r.uniform(15, 25); fo = r.uniform(13, 17); d = (6.2 if z == 'vieja' else 8.6 if z != 'gran' else 11) + (fila * 25 + r.uniform(0, 5) * fila); m = s + an / 2; o = t.p(min(m, t.largo), sg * (t.ancho(min(m, t.largo)) + 2.1 + d), .1)
                    M = Marco(o, t.rumbo(m) - sg * np.pi / 2); M.o = M.o - M.ex * an / 2; p0, p1 = Q.PLANTAS[z]
                    if libre(M, an, fo): E = Q.EST[z]; bloque(e, M, an, fo, r.randint(p0, p1) + fila * 2, E[r.randint(len(E))], r.randint(6), fila > 0 and tapada(M, an, sg)); puestos.append(rect(M, 0, an, 0, fo)); n += 1; s += an + (0 if r.rand() > .12 or fila else 7)
                    else: s += 5
    print('ciudad: %d edificios' % n); return puestos


def telones(e, t, g, Q, tx, saltar=(), fin=(1, 1, 1), lejos=(.86, .88, .94)):
    """(Rev 2.15.93) detras de cada plaza que se ve al entrar en una curva, la ciudad que sigue, en dos filas, donde no estorba a la carretera ni al
    mar: sin ella, el suelo de la plaza llegaba pelado hasta el horizonte"""
    n = 0; mar = getattr(g, 'a', lambda p: -999); cerca = lambda q: g.S[g.arb.query(q[[0, 2]])[1]]
    for s, d, w in Q.VISTAS:
        if s in saltar or not Q.C0 - 40 < s < Q.C1: continue
        for R, h, j in ((d + 105, 34, 0), (d + 150, 48, 1)):
            A = np.radians(np.arange(-56, 57, 8.0)) + j * .06; P = [sitio(t, s, R * np.cos(a), R * np.sin(a)) for a in A]; P = [np.array([p[0], g.y(p[[0, 2]]), p[2]]) for p in P]
            for i, (a, b) in enumerate(zip(P[:-1], P[1:])):
                if min(g.libre(q[[0, 2]]) for q in (a, (a + b) / 2, b)) < 74 or any(en_puente(cerca(q), 70, Q) for q in (a, b)) or max(mar(a[[0, 2]]), mar(b[[0, 2]])) > -20 or np.ptp([a[1], b[1]]) > 9 or max(a[1], b[1]) > t.p(s)[1] + 14: continue
                y = min(a[1], b[1]) - 1; e.nodo(12); u = (i * 5 + j * 3 + s // 10) % 7 * .25; e.cuadro(tx, (a[0], y, a[2]), (b[0], y, b[2]), h, (u, u + .5, 0, 1), fin if j == 0 else lejos); n += 1
        for i, a in enumerate(np.radians(np.arange(-54, 55, 6.0))):      # y delante, una hilera de arboles que tapa su pie
            p = sitio(t, s, (d + 92) * np.cos(a), (d + 92) * np.sin(a)); q = p[[0, 2]]; p[1] = g.y(q) - .1
            if g.libre(q) < 40 or mar(q) > -14 or en_puente(cerca(p), 60, Q) or p[1] > t.p(s)[1] + 12: continue
            e.grupo(('ht', s, i // 5), 11); e.cruz('naranjo', p, 11 + i % 3, 12 + i * 5 % 4, 1, i)
    print('telones: %d' % n)


def grande(e, k, f, M, *a, **q):
    """la pieza f, k veces mas grande (las que hay que leer desde lejos)"""
    d = len(e.mallas), len(e.fuentes); f(e, M, *a, **q); e.agranda(d, M, k)


def frontal(e, M, tx, an, fo, h, mu, k=1.0, techo='teja'):
    """un edificio notable: la misma fachada por los cuatro lados y su tejado"""
    e.nodo(11); a = an / 2; e.caja('oro', M, -a, a, 0, fo, -6, 0, 8, 8); e.caja(tx, M, -a, a, 0, fo, 0, h, mu, h); e.nodo(11); e.caja('cornisa', M, -a - .7, a + .7, -.7, fo + .7, h - .1, h + 1.8, 6, 1.8)
    e.prisma(techo, rect(M, -a - .7, a + .7, -.7, fo + .7), M.y + h + 1.8, M.y + h + 5.5, 5, 4, pol2=rect(M, -a + 6, a - 6, fo * .45, fo * .55))


def fronton(e, M, an, y, h, z=-1.2):
    e.tira('oro', [M.p(-an / 2, y, z), M.p(0, y + h, z), M.p(an / 2, y, z)], [(0, 0), (an / 16, h / 8), (an / 8, 0)], (1.06, 1.05, 1.02))
    for sg in (-1, 1): e.tira('cornisa', [M.p(sg * an / 2, y, z), M.p(sg * an / 2, y, 1), M.p(0, y + h, z), M.p(0, y + h, 1)], [(0, 0), (0, .4), (3, 0), (3, .4)], (.95, .94, .9))


def ayuntamiento(e, M):
    frontal(e, M, 'ayto', 44, 20, 17, 16); e.nodo(11); e.caja('oro', M, -9, 9, -3.4, .2, -6, .6, 8, 8, techo='oro'); e.caja('cornisa', M, -9, 9, -3.4, .2, 12.6, 14.6, 6, 2, techo='oro'); fronton(e, M, 19, 14.6, 4.2, -3.4); e.nodo(11)
    for x in (-7.6, -2.6, 2.6, 7.6): e.prisma('cal', circulo(M, x, -2.4, .8, 8), M.y + .6, M.y + 12.6, 3, 12, tono=1.02)
    e.nodo(11); e.caja('cal', M, -3, 3, 5, 10, 18, 23, 6, 5); cupula(e, 'cupula', M, 0, 7.5, 3, 23, 3, 8, 3)


def palacio(e, M):
    frontal(e, M, 'episcopal', 52, 26, 18, 17); e.nodo(11); cupula(e, 'cupula', M, 14, 13, 5.4, 20, 6, 12, 4); e.prisma('episcopal', circulo(M, 14, 13, 5.6, 8), M.y + 17, M.y + 20.2, 9, 9, v0=.5); fronton(e, M, 15, 19.6, 4.4, -.75)


def catedral(e, M, k=1.0):
    """la fachada barroca, delante de la nave; la torre, a la izquierda, en cinco cuerpos que menguan; el cimborrio y la cabecera"""
    an = 40 * k; e.nodo(12); e.cuadro('imafronte', M.p(-an / 2, 0, 0), M.p(an / 2, 0, 0), an, (0, 1, 0, 1), (1, 1, 1)); e.caja('oro', M, -an / 2 + 1, an / 2 - 1, .1, 5 * k, -6, 18.4 * k, 8, 8, caras=(0, 1, 3)); e.caja('oro', M, -10.4 * k, 10.4 * k, .3, 4 * k, 18 * k, 33 * k, 8, 8, techo='oro')
    e.nodo(12); e.caja('oro', M, -13 * k, 13 * k, 4 * k, 62 * k, -6, 23 * k, 8, 8, techo='teja'); e.caja('oro', M, -19 * k, 19 * k, 5 * k, 58 * k, -6, 14 * k, 8, 8, techo='teja'); e.caja('almenas', M, -19.2 * k, 19.2 * k, 5 * k, 58 * k, 14 * k, 16 * k, 3.6, 2, tono=1.1); e.nodo(12)
    for z in (13, 24, 35, 46): [e.prisma('oro', rect(M, sg * 19 * k - 1, sg * 19 * k + 1, z * k, (z + 2) * k), M.y - 6, M.y + 19 * k, 4, 8, pol2=rect(M, sg * 17 * k - .4, sg * 17 * k + .4, z * k, (z + 2) * k)) for sg in (-1, 1)]
    e.prisma('torreB', circulo(M, 0, 40 * k, 8 * k, 8), M.y + 22 * k, M.y + 30 * k, 7, 8 * k); cupula(e, 'cupula', M, 0, 40 * k, 8 * k, 30 * k, 8 * k, 12, 4); e.prisma('oro', circulo(M, 0, 40 * k, 1.5 * k, 6), M.y + 37.5 * k, M.y + 42 * k, 3, 4)
    x, z = -31 * k, 14 * k; y = 0.0; T = Marco(M.p(x, 0, z), M.ang)
    for a, h, tx, n in ((9.6, 21, 'torreA', 1), (8.8, 17, 'torreA', 1), (7.6, 9, 'oro', 1), (6.8, 14, 'torreB', 1)):
        a, h = a * k, h * k; e.nodo(12); e.caja(tx, T, -a, a, -a, a, y - (6 if y == 0 else 0), y + h, 2 * a / n, h + (6 if y == 0 else 0)); e.caja('cornisa', T, -a - .7, a + .7, -a - .7, a + .7, y + h - 1.0, y + h + 1.0, 6, 2, techo='oro')
        if tx == 'oro':
            for u in (-1, 1): [cupula(e, 'oro', T, u * (a + 0) * .96, w * a * .96, 1.5 * k, y + h + 3 * k, 2.6 * k, 6, 2) or e.prisma('oro', circulo(T, u * a * .96, w * a * .96, 1.5 * k, 6), T.y + y + h, T.y + y + h + 3 * k, 3, 4) for w in (-1, 1)]
        y += h + .9
    e.nodo(12); e.prisma('torreB', circulo(T, 0, 0, 5.4 * k, 8, np.pi / 8), T.y + y, T.y + y + 8 * k, 4.2, 8 * k); y += 8 * k; e.prisma('cornisa', circulo(T, 0, 0, 5.9 * k, 8, np.pi / 8), T.y + y, T.y + y + 1.2, 6, 1.2); cupula(e, 'cupula', T, 0, 0, 5.5 * k, y + 1, 6.5 * k, 8, 4)
    e.prisma('oro', circulo(T, 0, 0, 1.5 * k, 6), T.y + y + 7 * k, T.y + y + 11 * k, 3, 4); cupula(e, 'cupula', T, 0, 0, 1.6 * k, y + 11 * k, 2.4 * k, 6, 2); e.cuadro('cono', T.p(-.15, y + 13 * k, 0), T.p(.15, y + 13 * k, 0), 4 * k, (0, 1, 0, 1), (.35, .33, .3)); e.cuadro('cono', T.p(-1, y + 15.4 * k, 0), T.p(1, y + 15.4 * k, 0), .3, (0, 1, 0, .2), (.35, .33, .3))


def teatro(e, M):
    frontal(e, M, 'romea', 44, 30, 18, 15); e.nodo(11); e.caja('romea', M, -11, 11, -1.2, 2, -4, 21, 11, 25); e.caja('cornisa', M, -11.6, 11.6, -1.8, 2.4, 21, 22.8, 6, 1.8, techo='cal'); fronton(e, M, 23, 22.8, 4.6, -1.8); e.cuadro('cartelR', M.p(-7, 7.0, -1.9), M.p(7, 7.0, -1.9), 2.3, (0, 1, 0, 1), (1, 1, 1))


def iglesia(e, M):
    """una iglesia de barrio, de ladrillo y revoco, con dos torres y su cupula"""
    e.nodo(11); e.caja('muD', M, -9, 9, 0, 34, -5, 15, 11, 10, techo='teja'); e.caja('fuensanta', M, -8, 8, -.4, 1, 0, 18, 16, 18); fronton(e, M, 17, 18, 5, -.4)
    for sg in (-1, 1): N = Marco(M.p(sg * 11, 0, 3), M.ang); e.nodo(11); e.caja('muD', N, -3.4, 3.4, -3.4, 3.4, -5, 18, 6.8, 11.5); e.caja('cornisa', N, -3.9, 3.9, -3.9, 3.9, 18, 19.4, 6, 1.4); e.caja('torreB', N, -3, 3, -3, 3, 19.4, 26, 6, 6.6); e.prisma('cupula', rect(N, -3.6, 3.6, -3.6, 3.6), N.y + 26, N.y + 32, 4, 6, pol2=rect(N, -.2, .2, -.2, .2))
    e.nodo(11); e.prisma('muC', circulo(M, 0, 22, 6, 8), M.y + 15, M.y + 21, 5, 6); cupula(e, 'cupula', M, 0, 22, 6.4, 21, 6.4, 10, 4)


def plaza_redonda(e, M):
    """la fuente grande con sus chorros, el anillo de palmeras y, detras, el edificio en curva"""
    c = lambda r, n=20: circulo(M, 0, 0, r, n); e.nodo(11); e.tapa('baldosa', c(36), M.y + .3, 9); e.prisma('oro', c(17), M.y - 2, M.y + 1.5, 6, 3.5); e.prisma('oro', c(16.2), M.y + 1.4, M.y + 1.5, 6, 3); e.tapa('rio', c(16.8), M.y + 1.2, 10, 1.15); e.prisma('oro', c(5, 12), M.y, M.y + 3.4, 5, 5); e.tapa('rio', c(5, 12), M.y + 3.3, 6, 1.2); e.nodo(11); e.cruz('chorro', np.array(M.p(0, 3, 0)), 7, 16, 1.02, .3)
    for a in np.arange(12) * np.pi / 6: e.cruz('chorro', np.array(M.p(11.5 * np.cos(a), 1.2, 11.5 * np.sin(a))), 3, 7.4, 1.02, a)
    e.nodo(11); [e.cruz('palmera', np.array(M.p(27 * np.cos(a), .2, 27 * np.sin(a))), 7, 14, 1, a) for a in np.arange(11) * 2 * np.pi / 11 + .2]
    A = np.linspace(np.radians(28), np.radians(152), 9); f = [M.q(50 * np.cos(a), 50 * np.sin(a)) for a in A]; b = [M.q(66 * np.cos(a), 66 * np.sin(a)) for a in A[::-1]]; e.nodo(12); pol = f + b
    for tx, y0, y1, mu, mv in (('tiendas', -.5, 6, 14, 6), ('muC', 6, 34.8, 11, 7.2), ('cornisa', 34.8, 36.6, 6, 1.8)): e.prisma(tx, pol, M.y + y0, M.y + y1, mu, mv, caras=range(9) if tx != 'cornisa' else None)
    e.tapa('cal', pol, M.y + 36.5) if False else None


def toros(e, M, r=31.0):
    n = 24; e.nodo(12); a, b = circulo(M, 0, 0, r, n), circulo(M, 0, 0, r - 9, n); e.prisma('oro', a, M.y - 6, M.y, 8, 6); e.prisma('coso', a, M.y, M.y + 13, 8.1 * 2, 13); e.nodo(12); e.prisma('teja', circulo(M, 0, 0, r + .8, n), M.y + 12.8, M.y + 16, 5, 5, pol2=b); e.prisma('oro', b, M.y + 4, M.y + 16, 8, 8, tono=.7)
    e.nodo(11); N = Marco(M.p(0, 0, -r - 2.6), M.ang); e.caja('coso', N, -10, 10, 0, 6, -5, 15, 16, 14, v0=0); e.caja('cornisa', N, -10.6, 10.6, -.6, 6, 15, 16.8, 6, 1.8, techo='teja'); fronton(e, N, 21, 16.8, 5, -.6); e.cuadro('cartelT', N.p(-8, 12.2, -.3), N.p(8, 12.2, -.3), 2.6, (0, 1, 0, 1), (1, 1, 1))
    for i, x in enumerate(np.linspace(-28, 28, 7)): e.cuadro('cono', M.p(x, 14, -np.sqrt(r * r - x * x)), M.p(x + .2, 14, -np.sqrt(r * r - x * x)), 6, (0, 1, 0, 1), (.7, .7, .7)); e.cuadro('franjas', M.p(x + .2, 18, -np.sqrt(r * r - x * x)), M.p(x + 3.2, 18, -np.sqrt(r * r - x * x)), 1.8, (0, .5, 0, 1), (1, .9, .4))


def santuario(e, M, k=1.0):
    """la Fuensanta: la portada entre dos torres, la nave y la cupula, sobre su terraza de arcos"""
    e.nodo(12); e.caja('sillarejo', M, -26 * k, 26 * k, -11 * k, 34 * k, -20, 0, 7, 7, techo='baldosa'); e.caja('almenas', M, -26 * k, 26 * k, -11 * k, 34 * k, 0, 1.6, 4, 1.6); e.caja('rosa', M, -9 * k, 9 * k, 1, 32 * k, 0, 15 * k, 8, 8, techo='teja'); e.caja('fuensanta', M, -8 * k, 8 * k, 0, 2, 0, 17 * k, 16 * k, 17 * k); fronton(e, M, 17 * k, 17 * k, 5 * k, 0)
    for sg in (-1, 1):
        N = Marco(M.p(sg * 11.5 * k, 0, 3.4 * k), M.ang); e.nodo(12); e.caja('fuensanta', N, -3.6 * k, 3.6 * k, -3.6 * k, 3.6 * k, 0, 17 * k, 7.2 * k, 17 * k); e.caja('cornisa', N, -4 * k, 4 * k, -4 * k, 4 * k, 17 * k, 18.4 * k, 6, 1.4 * k); e.caja('torreB', N, -3 * k, 3 * k, -3 * k, 3 * k, 18.4 * k, 25 * k, 6 * k, 6.6 * k)
        e.caja('cornisa', N, -3.4 * k, 3.4 * k, -3.4 * k, 3.4 * k, 25 * k, 26 * k, 6, 1 * k); e.prisma('cupula', rect(N, -3.2 * k, 3.2 * k, -3.2 * k, 3.2 * k), N.y + 26 * k, N.y + 33 * k, 4, 7, pol2=rect(N, -.15, .15, -.15, .15))
    e.nodo(12); e.prisma('rosa', circulo(M, 0, 20 * k, 6.4 * k, 8), M.y + 15 * k, M.y + 21 * k, 5, 6); cupula(e, 'cupula', M, 0, 20 * k, 6.8 * k, 21 * k, 6.8 * k, 10, 4)


# ---------------------------------------------------------------- lo que hay junto a la carretera
def orilla(e, t, g, puestos):
    """palmeras y naranjos de las aceras, farolas y terrazas; en la huerta, las filas de frutales, los canares y las palmeras"""
    r = np.random.RandomState(19); n = 0
    for s in range(20, t.largo - 40, 4):
        for sg in (-1, 1):
            if en_puente(s, 14): continue
            d0 = t.ancho(s) + 2.1; k = (s // 4 + (sg > 0) * 2)
            if en_ciudad(s):
                gran = 3170 < s < 3650
                if k % (3 if gran else 5) == 0:
                    p = t.p(s, sg * (d0 + 3.0), .1); e.grupo(('a', s // 48, sg), 6)
                    if gran or (s // 200) % 3 == 0: h = r.uniform(11, 13.5); e.cruz('palmera', p, h * .5, h, r.uniform(.94, 1.05), r.uniform(0, 1.5))
                    else: h = r.uniform(4.6, 5.6); e.cruz('naranjo', p, h * .96, h, r.uniform(.94, 1.05), r.uniform(0, 1.5))
                    n += 1
                elif k % 8 == 2: e.grupo(('f', s // 64, sg), 5); e.cruz('farola', t.p(s, sg * (d0 + 1.0), .1), 2.1, 8.4, 1, t.rumbo(s))
                continue
            c = cultivo(s, sg)
            def pon(tx, d, h, an, o=.25):
                l = sg * (d0 + d)
                if abs(t.hueco(s, l)) < abs(l) - 3 or g.libre(t.p(s, l)[[0, 2]]) < d - 3: return
                p = g.p(s, l, -o); q = t.p(s, l); p[1] = max(p[1], q[1] - .3 - max(0, d - 6) * 4.1 / 24 - o); e.grupo(('v', s // 48, sg, d > 24), 5); e.cruz(tx, p, an, h, r.uniform(.9, 1.06), r.uniform(0, 1.5))
            if c in ('huertoN', 'huertoL') and k % 2 == 0:
                h = r.uniform(4.2, 5.2); pon('naranjo' if c == 'huertoN' else 'limonero', 7.5 + (k % 4) * .8, h, h * .98); n += 1
                if s % 24 < 8:                                  # las filas de detras, en hileras seguidas de cinco (un cuadro)
                    for i, d in enumerate((14, 21, 29)):
                        L = [sg * (t.ancho(v) + 2.1 + d) for v in (s, s + 24)]; P = [t.p(v, l) for v, l in zip((s, s + 24), L)]
                        if s + 24 > t.largo - 10 or any(abs(t.hueco(v, l)) < abs(l) - 3 for v, l in zip((s, s + 24), L)) or min(g.libre(q[[0, 2]]) for q in P) < d - 3: continue
                        for q in P: q[1] = max(g.y(q[[0, 2]]), q[1] - .3 - (d - 6) * 4.1 / 24) - .3
                        e.grupo(('v', s // 48, sg, d > 24), 5); f = i * .37 + k * .13; e.cuadro('naranjo' if c == 'huertoN' else 'limonero', P[0], P[1], 5.2 + .3 * i, (f, f + 5, 0, 1), np.array([1, .99, .96]) * (.98 - .05 * i)); n += 5
            elif c in ('lechugas', 'pimientos') and k % 3 == 0:
                a, b = (t.p(q, sg * (d0 + 6.4), -.7) for q in (s, s + 12)); e.grupo(('v', s // 48, sg, 0), 5); e.cuadro('canas', a, b, 3.0, (0, 1.4, 0, 1), (1, 1, .97)); n += 1
                if k % 6 == 0: pon('limonero', r.uniform(12, 26), 4.8, 4.8)
            elif c == 'monteB' and k % 2 == 0:
                for d in (r.uniform(4.5, 9), r.uniform(12, 22), r.uniform(22, 38)):
                    if r.rand() < .7: h = r.uniform(7, 11); pon('pino', d, h, h * .95); n += 1
            if c != 'monteB' and k % 7 == 0: h = r.uniform(11, 14); pon('palmera', 3.4, h, h * .5, .1); n += 1
    print('orilla: %d plantas' % n)


def terrazas(e, t, g):
    """las sombrillas de las plazas"""
    n = 0
    for s, sg in ((1640, 1), (1880, -1), (2140, 1), (2440, -1), (2480, -1), (2700, 1), (2905, -1), (3120, 1), (3720, -1), (3980, 1), (4190, -1), (4420, 1)):
        for i in range(5):
            x = s + i * 4.4; M = Marco(t.p(x, sg * (t.ancho(x) + 2.1 + 5.4 + (i % 2) * 2.2), .14), t.rumbo(x))
            if g.libre(M.o) < 3: continue
            e.grupo(('t', s, sg), 5); e.prisma('teja' if i % 3 else 'cal', circulo(M, 0, 0, 1.8, 8), M.y + 2.2, M.y + 3.0, 1.4, 1.2, pol2=circulo(M, 0, 0, .1, 8)); e.cuadro('cono', M.p(-.05, 0, 0), M.p(.05, 0, 0), 2.6, (0, .2, 0, 1), (.8, .8, .8)); e.prisma('cal', circulo(M, 0, 0, .7, 6), M.y + .7, M.y + .8, 2, 1); e.tapa('cal', circulo(M, 0, 0, .7, 6), M.y + .8); n += 1
    print('sombrillas: %d' % n)


# el segundo dato de nodo y grupo: se dibuja hasta radio x 2^(umbral - 1) x 1,8 m (5: las plantas, unos 850; 6: las casas, unos 1.400)
def pinar(e, t, g):
    """los pinos de las laderas de la sierra"""
    r = np.random.RandomState(41); n = 0
    for _ in range(620):
        s = r.uniform(4700, 5560); l = r.choice((-1, 1)) * r.uniform(48, 250); p = t.p(s, l)
        if g.libre(p[[0, 2]]) < 40: continue
        p[1] = g.y(p[[0, 2]]) - .6; h = r.uniform(8, 13); e.grupo(('pn', int(p[0]) // 90, int(p[2]) // 90), 6); e.cruz('pino', p, h, h, r.uniform(.85, 1.02), r.uniform(0, 1.5), uno=n % 2 == 0); n += 1
    print('pinar: %d' % n)


def todo(e, t):
    g = suelo(e, t); rm.horizonte(e, g, lambda s: 'telon_ciudad' if C0 - 100 < s < C1 + 100 else 'telon_huerta'); calles(e, t); rio(e, t, g); r = np.random.RandomState(9); cara = g.cara; oc = []
    monteagudo(e, cara(290, 205, 0, h=-3))
    for d, l, a in ((150, -14, .5), (156, 13, -.35), (140, 38, -.6), (166, -42, .3)): e.nodo(10); barraca(e, cara(500, d, l, giro=a, h=.6), 2.1)
    e.grupo(('pb', 0), 10); [e.cruz('palmera', np.array(cara(500, d, l).p(0, -.4, 0)), h * .5, h, 1, l) for d, l, h in ((140, -29, 17), (146, 0, 19), (170, 27, 18), (134, 52, 16), (180, -14, 21))]
    grande(e, 1.45, noria, cara(710, 146, -8, h=.4)); casa_huerta(e, cara(710, 160, 24, h=.2), r); rm.pueblo(e, g, 930, 170, 0, 12, r)
    grande(e, 1.45, ayuntamiento, cara(1560, 162, 0, h=3)); grande(e, 1.35, palacio, cara(1800, 160, 0, h=3)); grande(e, 1.4, iglesia, cara(2030, 158, 0, h=3)); catedral(e, cara(2360, 168, 10, h=3), 1.2); grande(e, 1.4, teatro, cara(2830, 156, 0, h=3)); grande(e, 1.12, plaza_redonda, cara(3640, 150, 0, h=3.4)); grande(e, 1.3, toros, cara(4330, 178, 0, h=3)); santuario(e, cara(5030, 192, 0, h=2), 1.3)
    for s, d, w in VISTAS:                                      # el pasillo por donde se ve y su plaza: sin casas
        oc.append([sitio(t, s, a, l)[[0, 2]] for a, l in ((-30, -13), (-30, 13), (d - 20, w), (d + 75, w + 6), (d + 75, -w - 6), (d - 20, -w))])
    puestos = ciudad(e, t, g, oc); k = 0
    for s, sg in ((110, -1), (200, 1), (400, -1), (450, 1), (620, -1), (660, 1), (820, 1), (880, -1), (1020, 1), (1090, -1), (1180, 1), (4700, 1), (4760, -1), (5560, 1), (5620, -1), (5700, 1)):
        l = sg * (t.ancho(s) + 17); M = g.marco(s, l, -sg * np.pi / 2 + r.uniform(-.2, .2), 1.6)
        if g.libre(M.o) > 11 and not any(cruzan(rect(M, -11, 15, 0, 10), o) for o in oc):
            if k % 3 == 1: e.nodo(9); barraca(e, M, 1.2)
            else: casa_huerta(e, M, r)
            k += 1
    for s, x in ((1560, 33), (1560, -33), (1800, 36), (1800, -36), (2360, 42), (2830, 34), (2830, -34), (4330, 46), (4330, -46)):          # las palmeras de las plazas
        for d in (112, 126, 140): M = cara(s, d, x); e.grupo(('pp', s, x > 0), 10); e.cruz('palmera', np.array(M.p(0, 1.9, 0)), 7, 14.5, 1, d + x)
    orilla(e, t, g, puestos); terrazas(e, t, g); pinar(e, t, g); telones(e, t, g, YO, 'manzanas')
    portico(e, t, 190, 'murA', (0,)); portico(e, t, 860, 'murA', (1, 2)); portico(e, t, 1270, 'murB', (1,)); portico(e, t, 2290, 'murA', (2,)); portico(e, t, 3120, 'murA', (3,)); portico(e, t, 4240, 'murC', (3,)); portico(e, t, 4960, 'murB', (2,)); portico(e, t, 5640, 'murC', (1, 2))
    cartel(e, t, 240, 'murB', 0); cartel(e, t, 4740, 'murB', 2); return g
