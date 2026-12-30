"""windows/compila_revision.py: la imagen, los nombres libres y el zip en partes (con ficheros inventados)"""
import importlib.util, os, zipfile
import pytest

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
_s = importlib.util.spec_from_file_location('compila_revision', os.path.join(R, 'windows', 'compila_revision.py'))
c = importlib.util.module_from_spec(_s); _s.loader.exec_module(c)
MOTOR = os.urandom(9000); IP = os.urandom(32768)


def disco(d, motor=MOTOR, ip=IP, cola=0):
    (d / 'track01.iso').write_bytes(bytes(2048 * 4)); (d / 'track02.raw').write_bytes(bytes(2352 * 3))
    x = ip + bytes(2048 * 5) + motor; x += bytes(-len(x) % 2048) + bytes(cola)
    (d / 'track03.iso').write_bytes(x)
    (d / 'disc.gdi').write_text('3\n1 0 4 2048 track01.iso 0\n2 4 0 2352 track02.raw 0\n3 45000 4 2048 track03.iso 0\n')
    return str(d / 'disc.gdi')


def test_imagen_buena(tmp_path): c.comprueba_imagen(disco(tmp_path), MOTOR, IP)


@pytest.mark.parametrize('k', [dict(motor=MOTOR[:-1] + b'\0' if MOTOR[-1:] != b'\0' else MOTOR[:-1] + b'\1'), dict(ip=bytes(32768)), dict(cola=100)])
def test_imagen_mala(tmp_path, k):
    with pytest.raises(SystemExit): c.comprueba_imagen(disco(tmp_path, **k), MOTOR, IP)


def test_gdi_sin_pista(tmp_path):
    g = disco(tmp_path); os.remove(tmp_path / 'track02.raw')
    with pytest.raises(SystemExit): c.lee_gdi(g)


def test_no_sobrescribe(tmp_path):
    assert c.libre(str(tmp_path), 'A') == 'A'; (tmp_path / 'A').mkdir(); assert c.libre(str(tmp_path), 'A') == 'A_R2'
    (tmp_path / 'A_R2.zip.001').write_bytes(b''); assert c.libre(str(tmp_path), 'A') == 'A_R3'


@pytest.mark.parametrize('parte,n', [(10 ** 6, 1), (30000, 4)])
def test_zip(tmp_path, parte, n):
    d = tmp_path / 'X'; d.mkdir(); x = os.urandom(100000); (d / 'a.bin').write_bytes(x)
    L = c.empaqueta(str(d), str(d) + '.zip', parte); assert len(L) == n
    (tmp_path / 'u.zip').write_bytes(b''.join(open(f, 'rb').read() for f in L))
    with zipfile.ZipFile(tmp_path / 'u.zip') as z: assert z.read('X/a.bin') == x


def test_revision(): assert c.revision().count('.') == 2


def test_no_mezcla():
    bien = {k: (0, 0) for k in c.PIDE}; c.admite(bien)
    for F in ({**bien, 'MUS67.ADP': (0, 0)}, {'CURSO.DAT': (0, 0)}):
        with pytest.raises(SystemExit): c.admite(F)


@pytest.mark.parametrize('bruta', [False, True])
def test_datos_de_ida_y_vuelta(tmp_path, bruta):
    """un disco hecho con tools/gdi.py, con la pista 3 de 2048 o de 2352 bytes por sector: salen los mismos ficheros"""
    import gdi
    D, S, V = tmp_path / 'd', tmp_path / 's', tmp_path / 'v'
    for x in (D, V): x.mkdir()
    for k in sorted(c.PIDE): (D / k).write_bytes((b'LMP2' if k == 'LAMPARAS.DAT' else b'') + os.urandom(5000))
    (tmp_path / 'm').write_bytes(MOTOR); (tmp_path / 'i').write_bytes(IP); fin = gdi.FIN_GD; gdi.FIN_GD = gdi.LBA_ALTA + 200
    try: gdi.escribe(str(S), str(tmp_path / 'm'), str(tmp_path / 'i'), str(D), informe=lambda *a: None)
    finally: gdi.FIN_GD = fin
    if bruta:
        t = (S / 'track03.iso').read_bytes(); (S / 'track03.iso').write_bytes(b''.join(bytes(16) + t[i:i + 2048] + bytes(288) for i in range(0, len(t), 2048)))
        g = (S / 'disc.gdi').read_text(); (S / 'disc.gdi').write_text(g.replace('4 2048 track03', '4 2352 track03'))
    c.comprueba_datos(str(S / 'disc.gdi'), str(D)); c.saca(str(S / 'disc.gdi'), str(V))
    assert {f: (D / f).read_bytes() for f in os.listdir(D)} == {f: (V / f).read_bytes() for f in os.listdir(V)}
    (D / 'MENU.DAT').write_bytes(b'x')
    with pytest.raises(SystemExit): c.comprueba_datos(str(S / 'disc.gdi'), str(D))
