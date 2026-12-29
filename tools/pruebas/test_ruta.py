"""la RUTA ESPANOLA (tools/ruta.py; docs/RUTA_ESPANOLA.md): trazado, colision, arbol y trafico, sin datos de ningun disco"""
import os, struct, sys
import numpy as np
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'), os.path.dirname(os.path.abspath(__file__))]
import pytest
import madrid, ruta, ruta_barcelona, ruta_dorada, ruta_levante, ruta_mancha, ruta_murcia, ruta_tex, ruta_tex_ba, ruta_tex_do, ruta_tex_lv, ruta_tex_mu, ruta_tex_va, ruta_traza as rt, ruta_valencia, ruta_luz, ruta_union as ru
from test_madrid import dentro, lee


@pytest.mark.parametrize('traza, largo', [(rt.a3, 6000), (rt.mu, 5800), (rt.lv, 6000), (rt.va, 6200), (rt.do, 6200), (rt.ba, 6200)])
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


@pytest.mark.parametrize('k', [2, 3, 4, 5])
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
    """(Rev 2.15.90) la hora de las etapas crece sin saltos: cada una empieza despues de donde acaba la anterior; Valencia, en pleno atardecer, y la Costa Dorada, hasta entrada la noche"""
    H = ruta_luz.HORAS; assert len(H) == len(ruta.ETAPAS) and all(a <= b for a, b in H) and all(H[i][1] <= H[i + 1][0] for i in range(len(H) - 1)) and H[0][0] == 0 and H[3][1] == 1 and H[4][1] > 1.5


def test_faros():
    """(Rev 2.15.92) faros encendidos en las etapas sin sol (la Costa Dorada y lo que venga detras), y solo en ellas"""
    a = bytes(64) + struct.pack('<I', 1) + bytes(632)
    for k, (h0, _h1) in enumerate(ruta_luz.HORAS):
        for meta in (False, True): q = bytearray(a); ruta_luz.registro(q, k, a, a, meta); assert struct.unpack_from('<I', q, 268)[0] == (0x18 if h0 > 1 else 0)
    assert [h[0] > 1 for h in ruta_luz.HORAS] == [False] * 4 + [True] * (len(ruta_luz.HORAS) - 4) and 'c & 8 ? 0x500u' in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'demo', 'main.c'), encoding='utf-8').read()


def test_arbol():
    """siete etapas seguidas, sin bifurcacion: Madrid (union BK904), la A-3 (BK905), Murcia (BK906), Levante (BK907), Valencia (BK908), la Costa Dorada (BK909) y Barcelona (meta BK910)"""
    r = 700; con = bytes(r); base = bytes(range(64)) + struct.pack('<I', 1) + bytes(range(68, 140)) + bytes(range(140)) * 4; con = con[:24] + bytes(range(32)) + con[56:64] + struct.pack('<I', 1) + con[68:]; regs = {madrid.ARBOL: base, madrid.ARBOL + 2: base * 15 + con, 0: base + b'CAST' + bytes(r - 4)}; b = ruta.arbol(regs, r, None, None); assert len(b) == 7 * r
    assert struct.unpack_from('<Bbb', b, 5) == (0, 1, 1) and struct.unpack_from('<h', b, madrid.Q_BK)[0] == 904
    assert struct.unpack_from('<4sBBbb', b, r) == (b'MNCH', 68, 1, 2, 2) and struct.unpack_from('<h', b, r + madrid.Q_BK)[0] == 905 and [b[k * r + madrid.Q_BK + 2] for k in (1, 2, 3, 4, 5)] == [91, 92, 93, 94, 95]      # (cada union, su colision)
    for k in (1, 2, 3, 4, 5): w = ru.traza(k + 1); assert np.allclose(struct.unpack_from('<4f', b, k * r + 24), [*w.p(w.largo), w.rumbo(w.largo)], atol=1e-3)
    assert struct.unpack_from('<4sBBbb', b, 2 * r) == (b'MURC', 69, 2, 3, 3) and struct.unpack_from('<h', b, 2 * r + madrid.Q_BK)[0] == 906
    assert struct.unpack_from('<4sBBbb', b, 3 * r) == (b'LEVA', 70, 3, 4, 4) and struct.unpack_from('<h', b, 3 * r + madrid.Q_BK)[0] == 907
    assert struct.unpack_from('<4sBBbb', b, 4 * r) == (b'VALE', 71, 4, 5, 5) and struct.unpack_from('<h', b, 4 * r + madrid.Q_BK)[0] == 908
    assert struct.unpack_from('<4sBBbb', b, 5 * r) == (b'DORA', 72, 5, 6, 6) and struct.unpack_from('<h', b, 5 * r + madrid.Q_BK)[0] == 909
    assert struct.unpack_from('<4sBBbb', b, 6 * r) == (b'BARC', 73, 6, -1, -1) and struct.unpack_from('<h', b, 6 * r + madrid.Q_BK)[0] == 910 == ruta.BK_META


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


@pytest.mark.parametrize('M, traza', [(ruta_levante, rt.lv), (ruta_valencia, rt.va), (ruta_dorada, rt.do), (ruta_barcelona, rt.ba)])
def test_terreno_de_la_costa(M, traza):
    """ni el terreno ni el mar asoman por la calzada, y el mar queda por debajo de la costa"""
    t = traza(); g = ruta_levante.Costa(t, M.CERROS, M.RIO, M.RIO_Y, 34, 34, 0.0, (M.C0 - 60, M.C1 + 40), M.COSTA)
    for s in range(0, t.largo, 10):
        for f in (-1, 0, 1): p = t.p(s, f * (t.ancho(s) + 8)); assert g.y(p[[0, 2]]) < p[1] - .2 and M.MAR < p[1] - 1 and not g.mar(p[[0, 2]]), (s, f)


def test_sin_outrunners(tmp_path):
    """(Rev 2.15.89) el port de OutRunners ya no esta: ni en el motor ni en el disco, y su sitio es de la ruta"""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'windows')); import outrun_taxi as o
    R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); m = open(os.path.join(R, 'demo', 'main.c'), encoding='utf-8').read(); assert 'arch_exec' not in m and 'OUTRUNNERS.BIN' not in m
    [(tmp_path / f).write_bytes(b'x') for f in o.OUTRUNNERS + ['MENU.DAT', 'SEG73.DAT', 'CTAXI.DAT']]; o.ruta_al_menu(str(tmp_path), lambda l: None); assert sorted(os.listdir(tmp_path)) == ['CTAXI.DAT', 'MENU.DAT', 'SEG73.DAT']


def test_colisiones_comprimidas(tmp_path):
    """(Rev 2.15.92) se comprimen sin perdida las colisiones que el motor sabe leer, se sueltan igual que estaban, y el motor pide siempre su tamano de verdad"""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'windows')); import outrun_taxi as o
    R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); r = np.random.RandomState(1); A = {f: b'COL1' + bytes(r.randint(0, 9, 9000 + 7 * i).astype('u1')) for i, f in enumerate(('COL08.DAT', 'COL66.DAT', 'COLBK.DAT', 'COLBK10.DAT', 'COLLR.DAT', 'COLORES.DAT'))}
    for f, b in A.items(): (tmp_path / f).write_bytes(b)
    o.colisiones_z(str(tmp_path), lambda l: None); assert {f for f in A if (tmp_path / f).read_bytes()[:4] == b'ZDEF'} == {'COL08.DAT', 'COL66.DAT', 'COLBK.DAT', 'COLBK10.DAT'}
    o.suelta(str(tmp_path), o.colisiones(str(tmp_path))); assert all((tmp_path / f).read_bytes() == b for f, b in A.items())
    m = open(os.path.join(R, 'demo', 'main.c'), encoding='utf-8').read().split('\n'); assert not [l for i, l in enumerate(m) if 'gd_busca(' in l and ('col_nombre' in l or any('"COL%' in x or 'col_nombre_union(' in x for x in m[i - 1:i + 1]))]


def test_nombre_de_la_ruta():
    """(Rev 2.15.91) GUIA BLOSTEMPSA en el menu, el tablero y la tarjeta: el nombre de antes no se ve en ningun sitio"""
    import ruta_menu
    R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); m = open(os.path.join(R, 'comun', 'menu.c'), encoding='utf-8').read()
    assert '"GUIA BLOSTEMPSA"' in m and '"RUTA ESPANOLA"' not in m and ruta_menu.ROTULO == 'GUÍA BLOSTEMPSA'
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


@pytest.mark.parametrize('M', [ruta_tex, ruta_tex_mu, ruta_tex_lv, ruta_tex_va, ruta_tex_do, ruta_tex_ba])
def test_texturas(M):
    for q, (f, li) in M.todas().items():
        a = f(); h, w = a.shape[:2]; assert a.shape[2] == 4 and h & (h - 1) == 0 and w & (w - 1) == 0 and (li or (a[..., 3] == 255).all()), q
    assert ruta_tex.tarjeta().shape[:2] == (256, 256)


def test_trafico_de_madrid(monkeypatch, tmp_path):
    """(Rev 2.15.92) los cuatro modelos del autor: en el paquete, solo en la ruta, con vuelta al trafico del juego, y la EMT solo en Madrid"""
    import re, sys, paquete_rc
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'windows')); import outrun_taxi as o
    assert set(o.TRAFICO) <= set(paquete_rc.RECURSOS) and not set(o.TRAFICO) & set(o.MADRID)
    m = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'demo', 'main.c'), encoding='utf-8').read()
    f = m[m.index('FRIO static void traf_ruta(int on)\n{'):]; f = f[:f.index('\n}')]
    assert '{ 0, 1, 4, 8 }' in f and 'pvr_wait_ready()' in f and '"TRAF%d.DAT"' in f and 'el del juego' in f
    assert m.count('traf_ruta(ES_RUTA(curso_id))') == 1 and re.search(r'traf_ruta_es && m == 8 && \(nodo != 0 \|\| en_union\)', m) and 'traf_ruta_es && nodo == 0 && f->modelo == 37' in m
    q = tmp_path / 'p'; q.write_bytes(b'x'); monkeypatch.setattr(o, 'PAQUETE', str(q)); ped = []; monkeypatch.setattr(paquete_rc, 'saca', lambda r, D, n: ped.extend(n)); assert o.trafico_al_disco(str(tmp_path), lambda l: None) and ped == o.TRAFICO
    def falla(*a): raise KeyError('MADTR0.DAT')
    monkeypatch.setattr(paquete_rc, 'saca', falla); L = []; assert not o.trafico_al_disco(str(tmp_path), L.append) and 'AVISO' in L[0]


def test_trafico_de_noche():
    """(Rev 2.15.94) el trafico, oscuro y con luces solo en la ruta y sin sol; el tinte se quita tras cada coche. El rotulo, el pedido"""
    import ruta_menu
    r = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); m = open(os.path.join(r, 'demo', 'main.c'), encoding='utf-8').read()
    f = m[m.index('static void noche_traf(int titulo, int cuenta)'):]; f = f[:f.index('\n}')]
    assert 'float q = 256.0f;' in f and 'traf_ruta_es && !titulo && (coche_ban & 0x100)' in f
    assert 'if (noche_t < 255.0f) traf_luces_dibuja();' in m and 'tin_s = tin_o = 0; tin_luz = 0;' in m
    assert ruta_menu.ROTULO == 'GUÍA BLOSTEMPSA' and 'BLOTEMPSA' not in open(os.path.join(r, 'comun', 'menu.c'), encoding='utf-8').read()


def test_arcen(tmp_path):
    """2,4 m mas de arcen a cada lado desde la A-3 a Barcelona: por el se rueda como por el carril y solo vibra el ultimo metro; el trafico, por
    sus carriles de antes. En Madrid, nada cambia"""
    import conv_tramo as ct, madrid_traza, ruta_traza as rt, ruta_union as ru
    m = madrid_traza.Traza(); assert not m.arc.any() and all(m.ancho(s) == m.carriles(s) for s in range(0, m.largo, 50))
    T = [q[3]() for q in ruta.ETAPAS] + [ru.traza(k) for k in range(2, 7)]; ruta.colision(str(tmp_path))
    for t in T:
        s = t.largo // 2; assert abs(t.ancho(s) - t.carriles(s) - rt.ARCEN) < 1e-6 and max(abs(np.diff([t.ancho(q) for q in range(0, t.largo, 4)]))) < .25
        R = madrid.ruta(t); assert R.shape[1] == madrid.ruta(m).shape[1] and np.isfinite(R).all(); q = R[len(R) // 2]; c = q[5 + ct.NPERF:5 + ct.NPERF + ct.NCARRIL]; b = q[-2 * ct.NBANDA:].reshape(-1, 2); assert np.abs(c).max() < t.carriles(s) - .5
        assert [v for _x, v in b[:3]] == [11, 1, 11] and abs(-b[1][0] - t.ancho(s) - 1) < 1e-3 and abs(b[2][0] - t.ancho(s) - 1) < 1e-3
    for k, t in enumerate(T[:6]):
        h, V, P, G, L = lee(str(tmp_path / ('COL%d.DAT' % ruta.ETAPAS[k][0]))); dx, dz = h[10] >> 16, h[10] & 0xFFFF
        for s in range(200, t.largo - 200, 97):
            for l, tipo in ((t.carriles(s) + 1.6, 1), (t.ancho(s) + 1.5, 11)):
                for sg in (-1, 1):
                    x, _, z = t.p(s, sg * l); cx = int((x + 3072 + 24 * dx) // 24) - h[4]; cz = int((z + 3072 + 24 * dz) // 24) - h[5]; o = G[cz, cx]; assert any(P[i]['t'] == tipo and dentro(V[P[i]['v']], x, z) for i in L[o + 1:o + 1 + L[o]]), (k, s, l, sg)


def test_salou():
    """el parque: a la derecha de la recta del Ebro, antes de Tarragona, lejos de la calzada y sin rotulos en las atracciones"""
    import ruta_piezas as pz, ruta_traza as rt
    class E:
        def __init__(s): s.P = []; s.tx = set(); s.prop = {}
        def nodo(s, u=7): pass
        def grupo(s, c, u=7): pass
        def tira(s, tx, P, UV, C): s.P.append(np.asarray(P, float)); s.tx.add(tx); assert len(P) == len(UV) and np.isfinite(np.asarray(P, float)).all()
        def cuadro(s, tx, a, b, h, uv, c, inc=0): a, b = np.asarray(a, float), np.asarray(b, float); s.tira(tx, [a, a + [0, h, 0], b, b + [0, h, 0]], [0] * 4, c)
    t = rt.do(); s0 = 2480; w = t.rumbo(s0); d, l = ruta_dorada.SALOU; p = t.p(s0) + np.array([-np.sin(w), 0, -np.cos(w)]) * d + np.array([np.cos(w), 0, -np.sin(w)]) * l; p[1] = 1; c = t.p(2500); e = E(); pz.salou(e, None, madrid.Marco(p, float(np.arctan2(c[0] - p[0], c[2] - p[2])) + .12), .86)
    Q = np.concatenate(e.P); C = np.array([t.p(s)[[0, 2]] for s in range(0, t.largo, 8)]); m = min(np.hypot(*(C - q).T).min() for q in Q[::7, [0, 2]]); assert m > 120 and 90 < Q[:, 1].max() < 110
    v = Q[:, [0, 2]] - t.p(2560)[[0, 2]]; w = t.rumbo(2560); a = np.degrees(np.arctan2(v @ [np.cos(w), -np.sin(w)], v @ [-np.sin(w), -np.cos(w)])); assert a.min() > 0 and np.median(a) < 40
    assert e.tx <= {'viaA', 'viaB', 'viaC', 'pvA', 'pvB', 'pvC', 'parque'} and len(Q) < 4000


@pytest.mark.parametrize('M', [ruta_tex, ruta_tex_mu, ruta_tex_lv, ruta_tex_do])
def test_piezas(M):
    """lo que usan las piezas comunes esta en las texturas de cada etapa, y las suyas no chocan con ninguna"""
    import ruta_tex_pz as pz
    T = M.todas(); assert not set(pz.todas()) & set(T) and {'sillarejo', 'almenas', 'teja', 'cal', 'cono', 'hormigon'} <= set(T)
    if M is not ruta_tex and M is not ruta_tex_mu: assert {'azul', 'faro', 'intempo', 'cornisa'} <= set(T)
