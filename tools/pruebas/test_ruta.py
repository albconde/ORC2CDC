"""la RUTA ESPANOLA (tools/ruta.py; docs/RUTA_ESPANOLA.md): trazado, colision, arbol y trafico, sin datos de ningun disco"""
import os, struct, sys
import numpy as np
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'), os.path.dirname(os.path.abspath(__file__))]
import pytest
import madrid, ruta, ruta_levante, ruta_mancha, ruta_murcia, ruta_tex, ruta_tex_lv, ruta_tex_mu, ruta_tex_va, ruta_traza as rt, ruta_valencia, ruta_luz, ruta_union as ru
from test_madrid import dentro, lee


@pytest.mark.parametrize('traza, largo', [(rt.a3, 6000), (rt.mu, 5800), (rt.lv, 6000), (rt.va, 6200)])
def test_trazado(traza, largo):
    """unos 6 km, rampas del 10 % como mucho, empieza donde acaba la union y ningun tramo se acerca a otro"""
    t = traza(); P = np.array([t.p(s) for s in range(0, t.largo + 1)]); assert t.largo == largo and t.atras == 0 and np.abs(P[0]).max() < .05 and abs(t.rumbo(0)) < .01
    assert np.abs(np.diff(P[:, 1])).max() < .101; Q = P[::10][:, [0, 2]]
    assert min(np.hypot(*(Q[i + 40:] - Q[i]).T).min() for i in range(0, len(Q) - 41)) > 200


@pytest.mark.parametrize('k', range(len(ruta.ETAPAS)))
def test_colision(tmp_path, k):
    t = ruta.ETAPAS[k][3](); ruta.colision(str(tmp_path)); h, V, P, G, L = lee(str(tmp_path / ('COL%d.DAT' % ruta.ETAPAS[k][0]))); dx, dz = h[10] >> 16, h[10] & 0xFFFF
    for s in range(1, t.largo - 1, 7):
        for f in (-.8, 0, .8):
            x, _, z = t.p(s, f * t.ancho(s)); cx = int((x + 3072 + 24 * dx) // 24) - h[4]; cz = int((z + 3072 + 24 * dz) // 24) - h[5]; o = G[cz, cx]; assert o, (s, f)
            assert any(P[i]['t'] == 1 and dentro(V[P[i]['v']], x, z) for i in L[o + 1:o + 1 + L[o]]), (s, f)


@pytest.mark.parametrize('k', [2, 3, 4])
def test_union_al_aire_libre(tmp_path, k):
    """(Rev 2.15.90) de la etapa k - 1 a la k: calzada seguida y con colision, y el terreno nunca por encima"""
    t = ru.traza(k); assert t.largo == ru.LARGO and np.abs(t.p(0)).max() < .05 and abs(t.rumbo(0)) < .01
    y = np.array([t.p(s)[1] for s in range(0, t.largo + 1)]); assert np.abs(np.diff(y)).max() < .101
    fn = str(tmp_path / 'u.dat'); P = t.p(np.arange(0, t.largo, 8.0)); madrid.colision(t, fn, *(max(0, int(np.ceil((-3072 + 120 - P[i].min()) / 24))) for i in (2, 0)), 1); h, V, P, G, L = lee(fn); dx, dz = h[10] >> 16, h[10] & 0xFFFF
    for s in range(1, t.largo - 1, 7):
        for f in (-.8, 0, .8):
            x, _, z = t.p(s, f * t.ancho(s)); o = G[int((z + 3072 + 24 * dz) // 24) - h[5], int((x + 3072 + 24 * dx) // 24) - h[4]]; assert o, (s, f)
            assert any(P[i]['t'] == 1 and dentro(V[P[i]['v']], x, z) for i in L[o + 1:o + 1 + L[o]]), (s, f)
    g = ru.Lomas(t, k)
    for s in range(0, t.largo, 10):
        for f in (-1, 0, 1): p = t.p(s, f * (t.ancho(s) + 1)); assert g.y(p[[0, 2]]) < p[1] - .2, (s, f)


def test_la_tarde_avanza():
    """(Rev 2.15.90) la hora de las etapas crece sin saltos: cada una empieza despues de donde acaba la anterior; Valencia, en pleno atardecer"""
    H = ruta_luz.HORAS; assert len(H) == len(ruta.ETAPAS) and all(a <= b for a, b in H) and all(H[i][1] <= H[i + 1][0] for i in range(len(H) - 1)) and H[0][0] == 0 and H[-1][1] == 1


def test_arbol():
    """cinco etapas seguidas, sin bifurcacion: Madrid (union BK904), la A-3 (BK905), Murcia (BK906), Levante (BK907) y Valencia (meta BK908)"""
    r = 700; con = bytes(r); base = bytes(range(64)) + struct.pack('<I', 1) + bytes(range(68, 140)) + bytes(range(140)) * 4; con = con[:24] + bytes(range(32)) + con[56:64] + struct.pack('<I', 1) + con[68:]; regs = {madrid.ARBOL: base, madrid.ARBOL + 2: base * 15 + con, 0: base + b'CAST' + bytes(r - 4)}; b = ruta.arbol(regs, r, None, None); assert len(b) == 5 * r
    assert struct.unpack_from('<Bbb', b, 5) == (0, 1, 1) and struct.unpack_from('<h', b, madrid.Q_BK)[0] == 904
    assert struct.unpack_from('<4sBBbb', b, r) == (b'MNCH', 68, 1, 2, 2) and struct.unpack_from('<h', b, r + madrid.Q_BK)[0] == 905 and [b[k * r + madrid.Q_BK + 2] for k in (1, 2, 3)] == [91, 92, 93]      # (cada union, su colision)
    for k in (1, 2, 3): w = ru.traza(k + 1); assert np.allclose(struct.unpack_from('<4f', b, k * r + 24), [*w.p(w.largo), w.rumbo(w.largo)], atol=1e-3)
    assert struct.unpack_from('<4sBBbb', b, 2 * r) == (b'MURC', 69, 2, 3, 3) and struct.unpack_from('<h', b, 2 * r + madrid.Q_BK)[0] == 906
    assert struct.unpack_from('<4sBBbb', b, 3 * r) == (b'LEVA', 70, 3, 4, 4) and struct.unpack_from('<h', b, 3 * r + madrid.Q_BK)[0] == 907
    assert struct.unpack_from('<4sBBbb', b, 4 * r) == (b'VALE', 71, 4, -1, -1) and struct.unpack_from('<h', b, 4 * r + madrid.Q_BK)[0] == 908 == ruta.BK_META


def test_trafico():
    """una tabla de 644 bytes por etapa, en orden y sin pasarse de su largo"""
    b = ruta.trafico(bytes(644)); assert len(b) == 644 * len(ruta.ETAPAS)
    for k, x in enumerate(ruta.ETAPAS): r = [struct.unpack_from('<H10B', b, 644 * k + 12 * i)[0] for i in range(8)]; n = r.index(0xFFFF); assert r[:n] == sorted(r[:n]) and 500 < r[n - 1] < x[3]().largo / 7.9


def test_motor_y_programa():
    """lo que hay que tocar con cada etapa nueva: tiempos, nombres, tablero, ficheros del disco y lista del programa"""
    R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); lee_ = lambda f: open(os.path.join(R, f), encoding='utf-8', errors='replace').read(); m = lee_('demo/main.c'); w = lee_('windows/outrun_taxi.py'); n = len(ruta.ETAPAS) + 1
    assert m.split('RUTA_T[] = {')[1].split('}')[0].count(',') == n - 1 and ('E[%d] = {' % n) in lee_('comun/menu.c') and ('SEG%d.DAT' % ruta.ETAPAS[-1][0]) in lee_('comun/madrid.c')
    for k, x in enumerate(ruta.ETAPAS): assert '"%s"' % x[4].decode() in m and all("'%s.DAT'" % f in w for f in ('SEG%d' % x[0], 'COL%d' % x[0], 'BK%d' % (ruta.BK_UNION + k))) and x[1] + '.py' in lee_('tools/preflight.py') and x[2] + '.py' in lee_('tools/preflight.py')
    assert len(ruta.TRAFICO) == len(ruta.ETAPAS) == len(ruta_tex.TUNELES)


def test_terreno_de_murcia():
    """el terreno no asoma por la calzada ni por las aceras"""
    t = rt.mu(); g = ruta_mancha.Terreno(t, ruta_murcia.CERROS, rt.MU_RIO, ruta_murcia.RIO_Y, 34, 34, 0.0, (rt.MU_CIUDAD[0] - 60, rt.MU_CIUDAD[1] + 40))
    for s in range(0, t.largo, 10):
        for f in (-1, 0, 1): p = t.p(s, f * (t.ancho(s) + 8)); assert g.y(p[[0, 2]]) < p[1] - .2, (s, f)


@pytest.mark.parametrize('M, traza', [(ruta_levante, rt.lv), (ruta_valencia, rt.va)])
def test_terreno_de_la_costa(M, traza):
    """ni el terreno ni el mar asoman por la calzada, y el mar queda por debajo de la costa"""
    t = traza(); g = ruta_levante.Costa(t, M.CERROS, M.RIO, M.RIO_Y, 34, 34, 0.0, (M.C0 - 60, M.C1 + 40), M.COSTA)
    for s in range(0, t.largo, 10):
        for f in (-1, 0, 1): p = t.p(s, f * (t.ancho(s) + 8)); assert g.y(p[[0, 2]]) < p[1] - .2 and M.MAR < p[1] - 1 and not g.mar(p[[0, 2]]), (s, f)


def test_sin_outrunners(tmp_path):
    """(Rev 2.15.89) el port de OutRunners ya no esta: ni en el motor ni en el disco, y su sitio es de la ruta"""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'windows')); import outrun_taxi as o
    R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); m = open(os.path.join(R, 'demo', 'main.c'), encoding='utf-8').read(); assert 'arch_exec' not in m and 'OUTRUNNERS.BIN' not in m
    [(tmp_path / f).write_bytes(b'x') for f in o.OUTRUNNERS + ['MENU.DAT', 'SEG71.DAT', 'CTAXI.DAT']]; o.ruta_al_menu(str(tmp_path), lambda l: None); assert sorted(os.listdir(tmp_path)) == ['CTAXI.DAT', 'MENU.DAT', 'SEG71.DAT']


def test_nombre_de_la_ruta():
    """(Rev 2.15.91) GUIA BLOTEMPSA en el menu, el tablero y la tarjeta: el nombre de antes no se ve en ningun sitio"""
    import ruta_menu
    R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); m = open(os.path.join(R, 'comun', 'menu.c'), encoding='utf-8').read()
    assert '"GUIA BLOTEMPSA"' in m and '"RUTA ESPANOLA"' not in m and ruta_menu.ROTULO == 'GUÍA BLOTEMPSA'
    q = ruta_menu.portada(200, 116, np.ones((116, 200), bool)); assert q.shape == (116, 200, 4) and (q[..., 3] == 255).all()


def test_mascleta(monkeypatch, tmp_path):
    """(Rev 2.15.91) el ninot del autor: la misma forma con sus imagenes que sin ellas (la visibilidad calculada vale), y todas en el paquete"""
    import madrid as md, mascleta, paquete_rc
    from PIL import Image
    assert set(mascleta.FICHEROS) <= set(paquete_rc.RECURSOS)
    def hace():
        e = md.Escena(None, False); mascleta.colocar(e, (0, 0, 0), (0, 1), 2.0); e.cierra(); return e
    monkeypatch.delenv('MASCLETA', raising=False); a = hace(); Image.new('RGBA', (256, 512), (200, 10, 10, 255)).save(tmp_path / 'ninot.png'); Image.new('RGB', (128, 64), (9, 9, 200)).save(tmp_path / 'ninot_base.png'); monkeypatch.setenv('MASCLETA', str(tmp_path)); b = hace()
    assert a.nv == b.nv == 264 and [t[:2] for t in a.texs] == [t[:2] for t in b.texs] and len(a.blob) == len(b.blob) and a.blob != b.blob
    y = np.concatenate([v['y'] for v in a.verts]); assert abs(y.max() - 2 * mascleta.ALTO) < .1


def test_terreno_bajo_la_carretera():
    """el terreno nunca asoma por la calzada ni por la otra"""
    t = rt.a3(); g = ruta_mancha.Terreno(t)
    for s in range(0, t.largo, 10):
        for l in (-t.ancho(s) - 22, -t.ancho(s), 0, t.ancho(s) + 2): p = t.p(s, l); assert g.y(p[[0, 2]]) < p[1] - .3, (s, l)


@pytest.mark.parametrize('M', [ruta_tex, ruta_tex_mu, ruta_tex_lv, ruta_tex_va])
def test_texturas(M):
    for q, (f, li) in M.todas().items():
        a = f(); h, w = a.shape[:2]; assert a.shape[2] == 4 and h & (h - 1) == 0 and w & (w - 1) == 0 and (li or (a[..., 3] == 255).all()), q
    assert ruta_tex.tarjeta().shape[:2] == (256, 256)
