#!/usr/bin/env python3
"""reacciones.py <carpeta de datos> [ISO de PS2]: lo que piden las reacciones de la copiloto y el Ferrari rival del modo OutRun
(Rev 3.9.28), hecho con lo que ya lleva cualquier disco de la clasica:
  REACC.DAT   los corazones (HAHUD.DAT) y el letrero "Rival" (C2CHUD.DAT) en un HUD1 pequeno: las tablas de esos dos ficheros
              (~150 KB cada uno en la RAM) no caben en la carrera del modo OutRun
  VOCES.DAT   + las cinco frases de los adelantamientos y su efecto (VOCESH.DAT: tabla 0x3efd90 y 0x50 de SLES-53998)
  CHRO.DAT    'RBH1' como CHRH.DAT con los gestos del modo OutRun que no van en las CHRppaa.DAT: 0x6003F y 0x220011 (de CHRH.DAT) y,
              si se da la ISO, 0x22000E y 0x260005 (ANIMS.PS2: lo que senala en la union, tabla 0x40ee30). Sin la ISO, los que ya
              llevara el CHRO.DAT de la carpeta; si no estan, la copiloto no hace esos dos gestos
Se puede pasar las veces que haga falta: deja lo mismo."""
import os, struct, sys

FRASES = (0xc6, 0xc7, 0xc8, 0xc9, 0xca, 0x50)
GESTOS_H = (0x6003f, 0x220011)
GESTOS_ISO = (0x22000e, 0x260005)
USOS = (('HAHUD.DAT', ('HA_CORAZON',)), ('C2CHUD.DAT', ('C2C_ETQR',)))


def lee(D, f):
    r = os.path.join(D, f)
    if not os.path.isfile(r): return None
    with open(r, 'rb') as h: return h.read()


def pone(D, f, b):
    if lee(D, f) == bytes(b): return False
    with open(os.path.join(D, f + '.tmp'), 'wb') as h: h.write(b)
    os.replace(os.path.join(D, f + '.tmp'), os.path.join(D, f)); return True


def hud(fuentes):
    """un HUD1 (conv_hud.py) con solo los usos pedidos de cada fichero"""
    texs, sprs, grps, pies, usos = [], [], [], [], []
    for d, nombres in fuentes:
        c = struct.unpack_from('<12I', d); assert d[:4] == b'HUD1'
        ot, os_, og, op, ou = c[6:11]; mt, ms = {}, {}
        for i in range(c[5]):
            u = list(struct.unpack_from('<16s2H4h2H', d, ou + 32 * i)); n = u[0].rstrip(b'\0').decode()
            if n not in nombres: continue
            g = struct.unpack_from('<16s4HfI', d, og + 32 * u[1]); ng = len(grps); pri = len(pies)
            for j in range(g[2], g[2] + g[3]):
                p = list(struct.unpack_from('<4H8f', d, op + 40 * j))
                if p[2] not in ms:
                    s = list(struct.unpack_from('<4H4f', d, os_ + 24 * p[2]))
                    if s[0] not in mt:
                        t = struct.unpack_from('<4H2I', d, ot + 16 * s[0]); mt[s[0]] = len(texs); texs.append((t[:4], d[t[4]:t[4] + t[5]]))
                    s[0] = mt[s[0]]; ms[p[2]] = len(sprs); sprs.append(s)
                p[0] = ng; p[2] = ms[p[2]]; pies.append(p)
            grps.append((g[0], g[1], pri, g[3], 0, g[5], 0)); u[1] = ng; u[2] = 0xffff; usos.append(u)
    assert len(usos) == sum(len(n) for _, n in fuentes), 'faltan usos'
    offs = []; o = 48
    for tam in (16 * len(texs), 24 * len(sprs), 32 * len(grps), 40 * len(pies), 32 * len(usos), 16): offs.append(o); o += tam
    o = (o + 31) & ~31; dat = bytearray(); tt = b''
    for t, b in texs: tt += struct.pack('<4H2I', *t, o + len(dat), len(b)); dat += b; dat += bytes(-len(dat) % 32)
    out = b'HUD1' + struct.pack('<11I', len(texs), len(sprs), len(grps), len(pies), len(usos), *offs) + tt
    out += b''.join(struct.pack('<4H4f', *s) for s in sprs) + b''.join(struct.pack('<16s4HfI', *g) for g in grps)
    out += b''.join(struct.pack('<4H8f', *p) for p in pies) + b''.join(struct.pack('<16s2H4h2H', *u) for u in usos) + b'\xff' * 16
    return out + bytes(o - len(out)) + bytes(dat)


def filas_voz(d):
    c = struct.unpack_from('<4s5I', d); assert c[0] == b'VOZ1'
    F = []
    for i in range(c[1]):
        idv, off, tam, frec, n = struct.unpack_from('<5I', d, c[2] + 20 * i); F.append((idv & 0xffff, idv >> 16, frec, n, d[c[4] + off:c[4] + off + tam]))
    return c, F


def voces(v, h):
    """VOCES.DAT con las FRASES de VOCESH.DAT (sin tocar sus tablas ni las demas muestras)"""
    c, F = filas_voz(v); hay = set(f[0] for f in F); E = dict((f[0], f) for f in filas_voz(h)[1])
    F = sorted(F + [E[i] for i in FRASES if i not in hay], key=lambda f: f[0])
    tab = v[c[3]:c[4]]; blob = bytearray(); fil = b''
    # las tablas acaban antes del relleno hasta 32: su largo de verdad es fijo (conv_sonido.py)
    tab = tab[:8 * 20 + 12 * 20 + 4 * 20 + 48]
    for i, vol, frec, n, b in F:
        blob += bytes(-len(blob) % 32); fil += struct.pack('<HH4I', i, vol, len(blob), len(b), frec, n); blob += b
    ot = 32 + len(fil); od = (ot + len(tab) + 31) & ~31
    out = b'VOZ1' + struct.pack('<5I', len(F), 32, ot, od, od + len(blob)) + v[24:32] + fil + tab
    return out + bytes(od - len(out)) + bytes(blob)


def movs(b):
    n, = struct.unpack_from('<I', b, 4); M = {}; assert b[:4] == b'RBH1'
    for i in range(n):
        m, fr, fl, oc, nc, ok, nk = struct.unpack_from('<IHHIIII', b, 80 + 24 * i); M[m] = (fr, fl, b[oc:oc + nc], b[ok:ok + nk])
    return M


def gestos(chrh, antes, iso):
    H = movs(chrh); M = dict((i, H[i]) for i in GESTOS_H)
    if antes:
        A = movs(antes); M.update((i, A[i]) for i in GESTOS_ISO if i in A)
    if iso:
        a, sys.argv = sys.argv, sys.argv[:1]
        try: import conv_chr as c
        finally: sys.argv = a
        A = c.Assets(iso); P = A.paquete('ANIMS.PS2')
        for i in GESTOS_ISO: M[i] = c.datos_movimiento(c.Grupo(A.datos(P[i >> 16])), i & 0x7fff)
    ids = sorted(M); blob = bytearray(); ent = b''; cab = 80 + 24 * len(ids)
    for i in ids:
        fr, fl, can, cla = M[i]
        blob += bytes(-len(blob) % 4); oc = cab + len(blob); blob += can
        blob += bytes(-len(blob) % 2); ent += struct.pack('<IHHIIII', i, fr, fl, oc, len(can), cab + len(blob), len(cla)); blob += cla
    return b'RBH1' + struct.pack('<I', len(ids)) + chrh[8:80] + ent + bytes(blob), [i for i in GESTOS_ISO if i not in M]


def completo(D):
    """True si la carpeta ya lo lleva todo"""
    v, g = lee(D, 'VOCES.DAT'), lee(D, 'CHRO.DAT')
    return bool(v and g and lee(D, 'REACC.DAT') and set(FRASES) <= set(f[0] for f in filas_voz(v)[1]) and set(GESTOS_H + GESTOS_ISO) <= set(movs(g)))


def hace(D, iso=None):
    """escribe los tres ficheros en D; devuelve los gestos que han faltado (sin la ISO)"""
    pide = ('HAHUD.DAT', 'C2CHUD.DAT', 'VOCES.DAT', 'VOCESH.DAT', 'CHRH.DAT'); b = dict((f, lee(D, f)) for f in pide)
    if not all(b.values()): raise ValueError('faltan %s' % ', '.join(f for f in pide if not b[f]))
    r = hud([(b[f], n) for f, n in USOS]); v = voces(b['VOCES.DAT'], b['VOCESH.DAT']); g, falta = gestos(b['CHRH.DAT'], lee(D, 'CHRO.DAT'), iso)
    pone(D, 'REACC.DAT', r); pone(D, 'VOCES.DAT', v); pone(D, 'CHRO.DAT', g)
    print('  reacciones: REACC.DAT %d bytes, VOCES.DAT %d, CHRO.DAT %d%s' % (len(r), len(v), len(g),
          ', sin los gestos %s (salen de la ISO)' % ', '.join('0x%x' % i for i in falta) if falta else ''), flush=True)
    return falta


if __name__ == '__main__':
    if len(sys.argv) < 2: print(__doc__); sys.exit(1)
    hace(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
