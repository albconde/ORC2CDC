"""la RUTA ESPANOLA (tools/ruta.py; docs/RUTA_ESPANOLA.md): trazado, colision, arbol y trafico, sin datos de ningun disco"""
import os, struct, sys
import numpy as np
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'), os.path.dirname(os.path.abspath(__file__))]
import madrid, ruta, ruta_mancha, ruta_tex, ruta_traza as rt
from test_madrid import dentro, lee


def test_trazado():
    """6 km, rampas del 10 % como mucho, empieza donde acaba la union y ningun tramo se acerca a otro"""
    t = rt.a3(); P = np.array([t.p(s) for s in range(0, t.largo + 1)]); assert t.largo == 6000 and t.atras == 0 and np.abs(P[0]).max() < .05 and abs(t.rumbo(0)) < .01
    assert np.abs(np.diff(P[:, 1])).max() < .101; Q = P[::10][:, [0, 2]]
    assert min(np.hypot(*(Q[i + 40:] - Q[i]).T).min() for i in range(0, len(Q) - 41)) > 200


def test_colision(tmp_path):
    t = rt.a3(); ruta.colision(str(tmp_path)); h, V, P, G, L = lee(str(tmp_path / 'COL68.DAT')); dx, dz = h[10] >> 16, h[10] & 0xFFFF
    for s in range(1, t.largo - 1, 7):
        for f in (-.8, 0, .8):
            x, _, z = t.p(s, f * t.ancho(s)); cx = int((x + 3072 + 24 * dx) // 24) - h[4]; cz = int((z + 3072 + 24 * dz) // 24) - h[5]; o = G[cz, cx]; assert o, (s, f)
            assert any(P[i]['t'] == 1 and dentro(V[P[i]['v']], x, z) for i in L[o + 1:o + 1 + L[o]]), (s, f)


def test_arbol():
    """dos etapas seguidas, sin bifurcacion: Madrid (union BK904) y la A-3 (meta BK906)"""
    r = 700; base = bytes(range(140)) * 5; regs = {madrid.ARBOL: base, madrid.ARBOL + 2: base * 16}; b = ruta.arbol(regs, r, None, None); assert len(b) == 2 * r
    assert struct.unpack_from('<Bbb', b, 5) == (0, 1, 1) and struct.unpack_from('<h', b, madrid.Q_BK)[0] == 904
    assert struct.unpack_from('<4sBBbb', b, r) == (b'MNCH', 68, 1, -1, -1) and struct.unpack_from('<h', b, r + madrid.Q_BK)[0] == 906


def test_trafico():
    q = ruta.trafico(bytes(644)); r = [struct.unpack_from('<H10B', q, 12 * k)[0] for k in range(8)]; n = r.index(0xFFFF); assert len(q) == 644 and r[:n] == sorted(r[:n]) and 500 < r[n - 1] < 6000 / 7.9


def test_terreno_bajo_la_carretera():
    """el terreno nunca asoma por la calzada ni por la otra"""
    t = rt.a3(); g = ruta_mancha.Terreno(t)
    for s in range(0, t.largo, 10):
        for l in (-t.ancho(s) - 22, -t.ancho(s), 0, t.ancho(s) + 2): p = t.p(s, l); assert g.y(p[[0, 2]]) < p[1] - .3, (s, l)


def test_texturas():
    for q, (f, li) in ruta_tex.todas().items():
        a = f(); h, w = a.shape[:2]; assert a.shape[2] == 4 and h & (h - 1) == 0 and w & (w - 1) == 0 and (li or (a[..., 3] == 255).all()), q
    assert ruta_tex.tarjeta().shape[:2] == (256, 256)
