"""ruta_luz.py: la hora del dia en la RUTA ESPANOLA (Rev 2.15.90, pedido del autor del port): se sale de Madrid de dia, la tarde va cayendo por
La Mancha, Murcia y la costa, y a Valencia se llega con el atardecer. La hora h va de 0 (de dia) a 1 (el sol en el horizonte); mas alla,
hasta 2, la noche de Barcelona. La luz va en los colores de los vertices: no cambia ni la geometria ni la visibilidad."""
import struct
import numpy as np

# la hora al empezar y al acabar cada etapa de ETAPAS (entre una y otra, la union)
HORAS = [(0.0, .20), (.30, .48), (.58, .80), (.92, 1.0), (1.08, 1.55), (1.68, 2.0)]
# h: tinte de lo que da al sol, tinte de lo que queda en sombra
TINTE = [(0.0, (1, 1, 1), (1, 1, 1)), (.35, (1.0, .95, .83), (.92, .90, .90)), (.70, (1.0, .87, .68), (.80, .76, .82)), (1.0, (1.0, .74, .53), (.66, .58, .72)), (1.3, (.80, .62, .62), (.52, .49, .70)), (1.6, (.56, .53, .72), (.38, .40, .60)), (2.0, (.42, .45, .68), (.28, .31, .48))]
FAROLAS = np.array([.57, .47, .41])                             # la acera de noche, a la luz de las farolas
FOCO = .55                                                      # la hora de los focos de la falla
CALZADA = [(0.0, (1, 1, 1)), (.35, (.97, .94, .88)), (.70, (.92, .85, .78)), (1.0, (.80, .70, .70)), (1.3, (.64, .58, .66)), (1.6, (.48, .48, .62)), (2.0, (.38, .40, .54))]      # el asfalto: que no se ponga marron
NIEBLA = [(0.0, (190, 213, 226)), (.25, (214, 214, 200)), (.45, (236, 212, 168)), (.70, (246, 208, 150)), (1.0, (244, 156, 92)), (1.3, (164, 104, 122)), (1.6, (80, 66, 112)), (2.0, (34, 36, 74))]


def entre(T, h, j=1): return np.array([np.interp(h, [q[0] for q in T], [q[j][i] for q in T]) for i in range(len(T[0][j]))])


def separa(c): return np.stack([c >> 16 & 255, c >> 8 & 255, c & 255], 1).astype(float)
def junta(c, g): g = np.clip(np.rint(g), 0, 255).astype(np.uint32); return (c & 0xff000000) | g[:, 0] << 16 | g[:, 1] << 8 | g[:, 2]


def tine(c, h):
    """los colores c (0xAARRGGBB) a la hora h (una por vertice): lo claro se dora y lo oscuro se va al malva"""
    g = separa(c); l = np.clip((g @ [.3, .59, .11] / 255 - .50) / .40, 0, 1)[:, None]; l = l * l * (3 - 2 * l); u, i = np.unique(np.round(h, 3), return_inverse=True); A = np.array([entre(TINTE, x) for x in u])[i]; B = np.array([entre(TINTE, x, 2) for x in u])[i]; return junta(c, g * (A * l + B * (1 - l)))


def pinta(e, t, h0, h1):
    """toda la escena menos el cielo, segun donde cae cada vertice a lo largo de la carretera: de h0 al principio a h1 al final"""
    from scipy.spatial import cKDTree
    S = np.arange(0, t.largo + 1, 8.0); T = cKDTree(np.array([t.p(s)[[0, 2]] for s in S])); q = [(x, v) for x, v in zip(e.mallas, e.verts) if x[7] not in (-256, -257)]
    if not q: return
    P = np.concatenate([np.stack([v['x'], v['z']], 1) for _x, v in q]); h = h0 + (h1 - h0) * S[T.query(P)[1]] / t.largo; c = tine(np.concatenate([v['c'] for _x, v in q]), h); o = 0
    suelo = {e.tx[t_] for t_ in ('asfalto', 'arcen', (30, 4), (30, 5)) if t_ in e.tx}; foco, luz_ = con_luz(e)      # (la falla, con sus focos: no se apaga)
    calle = {e.tx[t_] for t_ in ('baldosa', 'cuneta') if t_ in e.tx} if 'barA' in e.prop else set()
    for x, v in q:
        m = len(v); v['c'] = tine(v['c'], np.full(m, FOCO)) if x[1] in foco else v['c'] if x[1] in luz_ else junta(v['c'], separa(v['c']) * FAROLAS) if x[1] in calle else c[o:o + m] if x[1] not in suelo else junta(v['c'], separa(v['c']) * np.array([entre(CALZADA, z) for z in h[o:o + m]])); o += m


def con_luz(e):
    """las texturas con focos y las que alumbran ellas (las ventanas encendidas, los halos): no las apaga la hora"""
    n = lambda L: {e.tx[q] for q in L if q in e.tx}
    if 'dorA' in e.prop: import ruta_tex_do as T; q = ('dorA', 'dorB', 'dorC')
    elif 'barA' in e.prop: import ruta_tex_ba as T; q = ('barA', 'barB', 'barC')
    else: return n(('vl_ninot', 'vl_base')), set()
    import ruta_tex_pz as pz
    return n((*T.FOCOS, *pz.LUZ)), n((*T.NOCHE, *pz.PROPIA, 'halo', 'farola', 'flechaI', 'flechaD', *q))


def etapa(e, t, k): pinta(e, t, *HORAS[k])
def union(e, t, k): pinta(e, t, HORAS[k - 2][1], HORAS[k - 1][0])


# el cielo de la costa y el de Valencia, hechos aqui: (grados sobre el horizonte, color del lado del sol, color del lado contrario)
CIELOS = {2: [(-6, (250, 206, 138), (226, 196, 172)), (0, (255, 220, 150), (232, 204, 182)), (4, (255, 214, 146), (228, 206, 194)), (9, (250, 208, 158), (212, 206, 208)), (17, (226, 206, 184), (186, 198, 218)), (30, (180, 192, 208), (150, 178, 214)), (52, (128, 164, 210), (116, 152, 206)), (90, (100, 140, 200), (100, 140, 200))],
          3: [(-6, (250, 140, 62), (190, 120, 128)), (0, (255, 190, 84), (222, 142, 136)), (4, (255, 164, 74), (222, 134, 142)), (9, (255, 136, 78), (204, 118, 146)), (17, (240, 112, 98), (170, 102, 150)), (30, (196, 96, 126), (128, 88, 150)), (52, (122, 80, 142), (92, 76, 142)), (90, (70, 64, 128), (70, 64, 128))],
          4: [(-6, (208, 104, 84), (96, 76, 116)), (0, (240, 132, 86), (112, 84, 124)), (4, (214, 108, 96), (100, 78, 124)), (9, (170, 86, 110), (82, 68, 120)), (17, (112, 66, 116), (60, 56, 108)), (30, (64, 52, 104), (40, 44, 92)), (52, (34, 38, 82), (26, 32, 74)), (90, (18, 24, 60), (18, 24, 60))],
          5: [(-6, (96, 66, 84), (70, 56, 92)), (0, (112, 78, 92), (78, 62, 98)), (4, (84, 64, 96), (62, 54, 96)), (9, (58, 50, 92), (46, 44, 88)), (17, (36, 38, 80), (30, 34, 76)), (30, (20, 25, 62), (18, 23, 60)), (52, (11, 15, 46), (10, 14, 44)), (90, (7, 10, 36), (7, 10, 36))]}
ESTRELLAS = (4, 5)                                                # los cielos con estrellas
SOL = {2: (-38, -140.0), 3: (-6.5, -140.0), 4: (-38, -140.0), 5: (-38, -140.0)}                     # de donde viene: inclinacion y rumbo (grados), como en CURSO.DAT: al oeste, delante a la izquierda. (En Levante, por encima
# de la pantalla: con el sol a la vista el motor busca en cada cuadro que lo tapa, y son 3 ms y medio)


def nubes():
    """cirros: bandas finas y rotas a lo largo, en gris (el color lo ponen los vertices)"""
    h, w = 64, 128; r = np.random.RandomState(77); y, x = np.mgrid[0:h, 0:w] / np.array([h, w]).reshape(2, 1, 1); a = np.zeros((h, w))
    for f, g, p in ((1, 3, 1.0), (2, 6, .7), (3, 11, .5), (5, 17, .32), (9, 26, .2)): a += p * np.sin(2 * np.pi * (f * x + g * y + .35 * np.sin(2 * np.pi * (x * (1 + f % 2) + r.rand()))) + 6.3 * r.rand()) * (.6 + .4 * np.sin(2 * np.pi * (2 * y + x + r.rand())))
    a = np.clip((a + .3) / 1.9, 0, 1); a = a * a * (3 - 2 * a); c = np.array([212, 208, 220]) * (1 - a[..., None]) + np.array([255, 253, 248]) * a[..., None]; return np.dstack([c, np.full((h, w), 255)]).astype(np.uint8)


def cupula(e, k):
    """el cielo propio: ocho anillos con el degradado de CIELOS, mas encendido hacia el sol"""
    from madrid import VERT
    L = CIELOS[k]; e.prop['nubes'] = nubes(), 0; i = e.tex('nubes'); n = 24; b = np.radians(SOL[k][1]); s = np.array([np.sin(b), np.cos(b)]); R = 1800.0
    def anillo(q):
        o = []
        for j in range(n + 1): a = 2 * np.pi * j / n; f = np.radians(q[0]); d = np.array([np.sin(a), -np.cos(a)]); w = (.5 + .5 * d @ s) ** 1.5; o.append((R * np.cos(f) * d[0], R * np.sin(f), R * np.cos(f) * d[1], j / n * 6, (max(q[0], 0) / 90) ** .6 * 2.2, *(np.array(q[1]) * w + np.array(q[2]) * (1 - w))))
        return o
    A = [anillo(q) for q in L]
    for u, v in zip(A[:-1], A[1:]):
        P = np.array([p for z in zip(u, v) for p in z]); t = np.zeros(len(P), VERT); t['x'], t['y'], t['z'], t['u'], t['v'] = P[:, :5].T; t['c'] = junta(np.full(len(P), 0xff000000, np.uint32), P[:, 5:]); c = (P[:, :3].min(0) + P[:, :3].max(0)) / 2
        e.mallas.append([3, i, np.float32(c), float(np.linalg.norm(P[:, :3] - c, axis=1).max()), e.nv, len(t), None, -256]); e.verts.append(t); e.nv += len(t)


def estrellas(e, n=110):
    """puntos claros en lo alto, todos en una tira"""
    r = np.random.RandomState(79); P, C = [], []
    for _ in range(n):
        a, f = r.uniform(0, 2 * np.pi), np.arcsin(r.uniform(.30, .97)); d = np.array([np.cos(f) * np.cos(a), np.sin(f), np.cos(f) * np.sin(a)]); u = np.cross(d, [0, 1, 0]); u /= np.linalg.norm(u); v = np.cross(u, d); h = r.uniform(1.3, 2.9); c = np.array([(1, .96, .88), (.86, .92, 1), (1, 1, 1)][r.randint(3)]) * r.uniform(.6, 1)
        q = [d * 1740 + (u * x + v * y) * h for x, y in ((-1, 0), (0, 1), (0, -1), (1, 0))]; q = ([P[-1], q[0]] if P else []) + q; C += [c] * len(q); P += q
    n0 = len(e.mallas); e.nodo(12); e.tira('cal', P, [(.5, .5)] * len(P), C); e.nodos.pop(); e.act = len(e.nodos) - 1; e.mallas[n0][7] = -256


def sin_cielo(e, fuera=(-256, -257), n0=0):
    """quita de la escena los cielos de esos grupos (de la malla n0 en adelante)"""
    q = [(x, v) for x, v in zip(e.mallas[n0:], e.verts[n0:]) if x[7] not in fuera]; e.nv -= sum(len(v) for v in e.verts[n0:]); del e.mallas[n0:], e.verts[n0:]
    for x, v in q: x[4] = e.nv; e.mallas.append(x); e.verts.append(v); e.nv += len(v)


def cielo(e, k):
    """el cielo de la etapa k de ETAPAS: el azul del port dorandose hacia el horizonte (la A-3 y Murcia) y, desde la costa, el nuestro.
    Va dos veces: en las uniones el motor funde el grupo -256 viejo sobre el -257 viejo, este sobre el -257 nuevo y este sobre el -256
    nuevo. Con los dos iguales, el cielo de una etapa se funde con el de la otra sin quedarse liso entre medias"""
    import madrid as md
    n0 = len(e.mallas)
    if k > 1:
        cupula(e, k)
        if k in ESTRELLAS: estrellas(e)
    else:
        md.cielo(e); sin_cielo(e, (-257,), n0)
        for v in e.verts[n0:]: c = v['c']; g = separa(c); f = ((.62, .80)[k] * np.exp(-np.maximum(v['y'], 0) / (260.0, 420.0)[k]))[:, None]; v['c'] = junta(c, g * (np.array([(1, 1, 1), (1.0, .95, .86)][k])) * (1 - f) + np.array([(255, 224, 168), (255, 214, 140)][k]) * f)
    for x, v in list(zip(e.mallas[n0:], e.verts[n0:])): e.mallas.append([*x[:4], e.nv, *x[5:7], -257]); e.verts.append(v.copy()); e.nv += len(v)


FAROS = 0x18                                                    # las banderas de noche de METR (demo/main.c noche_ban)


def registro(a, k, dia, tarde, meta):
    """la niebla y las luces del registro a de la etapa k: dia y tarde, los de una etapa de dia del port y los de la del castillo. La
    niebla va cambiando a lo largo de la etapa; la luz de los coches, a la hora media (el motor la mezcla en la union)"""
    h0, h1 = HORAS[k]; n, = struct.unpack_from('<I', a, 64); d0, d1 = struct.unpack_from('<2f', a, 76); C = [int(c[0]) << 16 | int(c[1]) << 8 | int(c[2]) for c in (entre(NIEBLA, h) for h in (h0, h1))]; assert n == 1
    struct.pack_into('<2I', a, 84, *(0xff000000 | c for c in C)); m = (h0 + h1) / 2
    f = min(1.0, m * 1.15)
    for e in range(3): u, v = (np.array(struct.unpack_from('<12f', q, 280 + 64 * e)) for q in (dia, tarde)); struct.pack_into('<12f', a, 280 + 64 * e, *(u * (1 - f) + v * f))
    if k in SOL:                                                # el sol, bajo y donde lo tiene pintado ese cielo
        struct.pack_into('<2f', a, 256, *SOL[k])
        for e in (1, 2): struct.pack_into('<2f', a, 280 + 64 * e + 48, *(SOL[k] if e == 1 else (-30.0, SOL[k][1])))
    if h0 > 1: struct.pack_into('<I', a, 268, struct.unpack_from('<I', a, 268)[0] | FAROS)            # sin sol: los faros y los pilotos, los del jugador y los del trafico
    if not meta: struct.pack_into('<Hb', a, 272, 40, 12); struct.pack_into('<f', a, 276, 330.0)       # la luz cambia en la union desde los 330 m, en 12 s


def meta(e, h=None):
    """la meta, toda a la misma hora: la del final de la ultima etapa"""
    h = HORAS[-1][1] if h is None else h; foco, luz_ = con_luz(e)
    for x, v in zip(e.mallas, e.verts):
        if x[1] == e.tx.get('baldosa'): v['c'] = junta(v['c'], separa(v['c']) * FAROLAS)
        elif x[7] not in (-256, -257) and x[1] not in luz_: v['c'] = tine(v['c'], np.full(len(v), FOCO if x[1] in foco else h))
