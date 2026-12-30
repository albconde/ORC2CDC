"""tools/reacciones.py: los gestos de CHRO.DAT (con ficheros inventados)"""
import struct
import comun  # noqa: F401 (la ruta de tools)
import reacciones as r


def rbh(M):
    ids = sorted(M); o = 80 + 24 * len(ids); e = b''; d = b''
    for i in ids:
        c, k = M[i]; e += struct.pack('<IHHIIII', i, 10, 1, o + len(d), len(c), o + len(d) + len(c), len(k)); d += c + k
    return b'RBH1' + struct.pack('<I', len(ids)) + bytes(range(72)) + e + d


def test_sin_iso_avisa_y_conserva():
    H = rbh({0x6003f: (b'abcd', b'12'), 0x220011: (b'efgh', b'3456'), 0x99: (b'zz', b'zz')})
    g, falta = r.gestos(H, None, None); m = r.movs(g)
    assert falta == list(r.GESTOS_ISO) and sorted(m) == [0x6003f, 0x220011] and m[0x220011] == (10, 1, b'efgh', b'3456') and g[8:80] == H[8:80]
    g2, falta = r.gestos(H, rbh({i: (b'iso!', b'xy') for i in r.GESTOS_ISO}), None)   # los de un disco 3.9.28 se conservan
    assert not falta and r.movs(g2)[0x260005] == (10, 1, b'iso!', b'xy') and r.gestos(H, g2, None)[0] == g2
