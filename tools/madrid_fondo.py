"""madrid_fondo.py: lo que cierra el horizonte de MADRID DREAM (Rev 2.15.84). Una silueta continua de casas, torres o arboles
rodea el recorrido y los monumentos (la curva de nivel de la distancia a la calle), y debajo va el terreno hasta ella: asi no
asoma el blanco de abajo del cielo. Todo dibujado aqui."""
import numpy as np
import madrid_tex as mt

LEJOS, LEJOS_MON, PASO = 150.0, 45.0, 20.0                      # de la calle, de los monumentos y de la rejilla (m)
ANCHO, ALTO = 160.0, 40.0                                       # lo que mide una textura de la silueta


def telon(que, w=512, h=64, semilla=1):
    """la silueta: dos filas de edificios (la de atras, mas clara) y una de arboles; que: 'casas', 'torres' o 'arboles'"""
    im, d = mt.lienzo(w, h); r = np.random.RandomState(semilla); K = mt.K; R = mt.R; bruma = np.array([176, 190, 206.])
    def c(q, f): return tuple(int(v) for v in np.array(q) * (1 - f) + bruma * f) + (255,)
    P = {'casas': ((206, 184, 146), (222, 212, 192), (196, 148, 118), (188, 170, 146), (214, 196, 160)), 'torres': ((132, 154, 172), (168, 160, 150), (112, 132, 152), (176, 112, 88), (190, 194, 196)), 'arboles': ((206, 190, 160), (214, 204, 184))}[que]
    for fila, (y0, dy, f, a0, a1) in enumerate(((14, 14, .45, 14, 30), (26, 12, .16, 18, 36)) if que != 'arboles' else ((30, 8, .45, 18, 36),)):
        x = 0.0
        while x < w:
            an = min(r.uniform(a0, a1), w - x); an = w - x if w - x - an < 10 else an; y = y0 + r.uniform(-dy, dy) * (.8 if que == 'casas' else 1.15); q = P[r.randint(len(P))]; R(d, x, y, x + an, h, c(q, f)); R(d, x + an - 1.4, y, x + an, h, c(np.array(q) * .72, f))
            if que == 'torres': R(d, x + 2, y - 2, x + an - 4, y, c(np.array(q) * .8, f))
            else: d.polygon([(a * K, b * K) for a, b in ((x, y), (x + 2.5, y - 3.6), (x + an - 2.5, y - 3.6), (x + an, y))], fill=mt.T(c((104, 92, 88) if r.rand() < .5 else (164, 98, 72), f)))
            if que == 'casas' and fila and r.rand() < .22 and an > 20: m = x + an / 2; d.pieslice([(m - 5) * K, (y - 11) * K, (m + 5) * K, (y + 2) * K], 180, 360, fill=mt.T(c((78, 88, 104), f))); R(d, m - .5, y - 14, m + .5, y - 8, c((78, 88, 104), f))
            for yy in np.arange(y + 2.2, h - 8, 3.7):
                for xx in np.arange(x + 2, x + an - 3, 3.4 if que != 'torres' else 2.9): mt.ventana(d, xx, yy, xx + 1.5, yy + 2.1, c((84, 94, 108), f), .34)
            x += an
    for _ in range(170 if que != 'arboles' else 420):
        x = r.rand() * w; a = r.uniform(2.6, 5.6); y = h - 2 - r.rand() ** 1.6 * (9 if que != 'arboles' else 21); g = r.uniform(.72, 1.18)
        for dx in (-w, 0, w): d.ellipse([(x + dx - a) * K, (y - a * .8) * K, (x + dx + a) * K, (y + a * .8) * K], fill=mt.T(tuple(int(v * g) for v in (74, 96, 62)) + (255,)))
    a = mt.baja(im); a[..., 3] = np.where(a[..., 3] > 127, 255, 0); a[-3:, :, 3] = 255; return a


def propias(e):
    for q, s in (('casas', 5), ('torres', 8), ('arboles', 11)):
        f = lambda q=q, s=s: telon(q, semilla=s); e.prop['telon_' + q] = f(), 1
        if e.noche: e.prop['telon_' + q + '_n'] = mt.de_noche(f, 40 + s), 1


def campo(t, polis, LADO=PASO):
    """rejilla con la distancia a la calle y a los monumentos (menos lo que se deja libre): 0 es donde va la silueta"""
    from scipy.spatial import cKDTree
    S = np.arange(-t.atras, t.largo + 1, 6.0); C = np.array([t.p(s) for s in S]); B = []
    for p in polis:
        p = np.asarray(p, float)
        for a, b in zip(p, np.roll(p, -1, 0)): n = max(2, int(np.hypot(*(b - a)) / 10)); B += [a + (b - a) * k / n for k in range(n)]
    B = np.array(B); lo = np.floor((C[:, [0, 2]].min(0) - 460) / LADO) * LADO; hi = C[:, [0, 2]].max(0) + 460
    X, Z = np.arange(lo[0], hi[0], LADO), np.arange(lo[1], hi[1], LADO); G = np.stack(np.meshgrid(X, Z, indexing='ij'), -1); T = cKDTree(C[:, [0, 2]])
    dc, ic = T.query(G); dm = cKDTree(B).query(G)[0]; return X, Z, G, np.minimum(dc - LEJOS, dm - LEJOS_MON), dc, ic, S, C, T


def curvas(X, Z, F):
    """las curvas de nivel 0 de F (cuadrados con interpolacion lineal), encadenadas: lista de (puntos, cerrada)"""
    seg = {}; pto = {}
    def cruce(i, j, k, l):
        q = (i, j, k, l) if (i, j) < (k, l) else (k, l, i, j)
        if q not in pto: a, b = F[q[0], q[1]], F[q[2], q[3]]; f = a / (a - b); pto[q] = np.array([X[q[0]] * (1 - f) + X[q[2]] * f, Z[q[1]] * (1 - f) + Z[q[3]] * f])
        return q
    s = F > 0; I, J = np.where(~((s[:-1, :-1] == s[1:, :-1]) & (s[:-1, :-1] == s[1:, 1:]) & (s[:-1, :-1] == s[:-1, 1:])))
    for i, j in zip(I.tolist(), J.tolist()):
        v = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; c = [cruce(*v[k], *v[(k + 1) % 4]) for k in range(4) if s[v[k]] != s[v[(k + 1) % 4]]]
        for a, b in zip(c[::2], c[1::2]): seg.setdefault(a, []).append(b); seg.setdefault(b, []).append(a)
    out = []; vistos = set()
    for a in sorted(seg, key=lambda q: (len(seg[q]), q)):
        if a in vistos: continue
        L = [a]; vistos.add(a)
        while True:
            q = [b for b in seg[L[-1]] if b not in vistos]
            if not q: break
            L.append(q[0]); vistos.add(q[0])
        out.append((np.array([pto[q] for q in L]), L[0] in seg[L[-1]] and len(L) > 2))
    return out


def estilo(s): return 'torres' if s > 8100 else 'arboles' if s < 330 or 6150 < s < 7400 else 'casas'


def pon(e, t, polis):
    from madrid import verde
    X, Z, G, F, dc, ic, S, C, T = campo(t, polis); y = C[:, 1]; a = t.rumbo(t.largo); fin = C[-1][[0, 2]]; ade = np.array([-np.sin(a), -np.cos(a)]); lad = np.array([ade[1], -ade[0]])
    H = np.empty(dc.shape); cerca = T.query_ball_point(G.reshape(-1, 2), 95.0); d6, i6 = T.query(G.reshape(-1, 2), k=24); w = 1 / np.maximum(d6, 20.0); H = (y[i6] * w).sum(1) / w.sum(1)
    for k, q in enumerate(cerca):
        if q: H[k] = min(H[k], y[q].min())
    H = H.reshape(dc.shape); Q = np.pad(H, 1, 'edge'); H = np.minimum(H, sum(Q[1 + i:Q.shape[0] - 1 + i, 1 + j:Q.shape[1] - 1 + j] for i in (-1, 0, 1) for j in (-1, 0, 1)) / 9) - 1.9
    rel = G - fin; u, v = rel @ ade, rel @ lad; fuera = (u > -30) & (u < 700) & (abs(v) < 80)     # (ahi va la meta o el paso inferior de la campana)
    # el terreno, en losas de 40 m
    ver = np.array([verde(s, 0) or any(q0 <= s < q1 for q0, q1 in ((-160, 1040), (6000, 7300))) for s in S]); n = 0; P2 = 2
    for i in range(0, len(X) - P2, P2):
        j = 0
        while j < len(Z) - P2:
            def vale(j): c = np.s_[i:i + P2 + 1, j:j + P2 + 1]; return F[c].min() < 45 and dc[c].max() > 30 and not fuera[c].any()
            if not vale(j): j += P2; continue
            j0 = j; g = bool(ver[ic[i, j]])
            while j < len(Z) - P2 and vale(j) and j - j0 < 8 * P2 and bool(ver[ic[i, j]]) == g: j += P2
            L = [(i + a, b) for b in range(j0, j + 1, P2) for a in (0, P2)]; e.grupo(('terreno', i // 12, j0 // 12), 12)
            e.tira((0, 4) if g else (30, 65), [(X[a], H[a, b], Z[b]) for a, b in L], [(X[a] / 24, Z[b] / 24) for a, b in L], np.array([.98, .98, .95]) * (.88 if g else .84)); n += 1
    # la silueta
    m = 0; largo = 0.0
    for p, cerrada in curvas(X, Z, F):
        if cerrada: p = np.concatenate([p, p[:1]])
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        if d[-1] < 140: continue
        k = max(1, int(round(d[-1] / ANCHO))); N = k * 4; q = np.linspace(0, d[-1], N + 1); p = np.stack([np.interp(q, d, p[:, i]) for i in (0, 1)], 1); largo += d[-1]; ii = np.clip(((p - [X[0], Z[0]]) / PASO).round().astype(int), 0, np.array(F.shape) - 1)
        for b in range(k):
            r = p[b * 4:b * 4 + 5]; c = ii[b * 4:b * 4 + 5]
            if fuera[c[:, 0], c[:, 1]].any(): continue
            hh = H[c[:, 0], c[:, 1]]; est = estilo(S[ic[c[2, 0], c[2, 1]]]); e.nodo(12); f = (.97, 1.0)[b % 2]
            e.tira('telon_' + est, [(x, h + o, z) for (x, z), h in zip(r, hh) for o in (-1.5, ALTO - 1.5)], [(o / 4, v) for o in range(5) for v in (0, 1)], (f, f, f)); m += 1
    print('fondo: %d tiras de terreno, %d panos de silueta (%.1f km)' % (n, m, largo / 1000))
