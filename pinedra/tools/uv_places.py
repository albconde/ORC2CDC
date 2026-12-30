#!/usr/bin/env python3
"""uv_places.py PS2.iso out: UVPLACES.DAT, the places on their texture that the converted stages lack.

The game (pnd/pnd_uv.h) reads it from its own folder; it comes from the player's disc and is not distributed. Some strips
of the PS2 disc have their texture coordinates in 32 bits, and the converter (src/tools/ps2/vif.py, tiras) takes them for
the start of another strip: they end up at 0, 0 and show one flat colour (METROPOLIS: the top of the tower).
'UVP1', u32 strips, u32 vertices, strips x {s32 stage (-1: a junction or an ending), u32 vertices}, vertices x {f32 x, y,
z, u, v}. Every triangle of these strips is one that the PS2 draws."""
import os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools'))
import numpy as np
from ps2 import vif
from ps2.assets import Assets


def strips(m, p, end):
    """(positions, coordinates) of the strips with coordinates in 32 bits (V4-32 that is not a strip's tag), from the packet at p"""
    pos = uv = None
    while p < end:
        tag, = struct.unpack_from('<I', m, p); x = p + 8; p += 16 + (tag & 0xffff) * 16
        while x < p:
            v, = struct.unpack_from('<I', m, x); cmd = v >> 24 & 0x7f; n = (v >> 16 & 0xff) or 256; x += 4
            if cmd >= 0x60:
                kind = cmd & 0x6f
                if kind == 0x6c and n == 1 and struct.unpack_from('<I', m, x)[0] >> 15 == 1:      # (a GIFtag: 0x8000 | vertices)
                    if pos is not None and uv is not None: yield pos, uv
                    pos = uv = None
                elif kind == 0x68: pos = np.frombuffer(m, '<f4', n * 3, x).reshape(n, 3)
                elif kind == 0x6c:
                    a = np.frombuffer(m, '<i4', n * 4, x).reshape(n, 4)[:, :2]; uv = a if uv is None else np.concatenate([uv, a])
                x += 4 * vif.unpack_words(cmd, n)
            elif cmd == 0x20: x += 4
            elif cmd in (0x30, 0x31): x += 16
            elif cmd == 0x4a: x += 8 * n
            elif cmd in (0x50, 0x51): x += 16 * ((v & 0xffff) or 65536)
        if tag >> 28 & 7 in (6, 7): break
    if pos is not None and uv is not None: yield pos, uv


def drawn(pos, uv):
    """a strip cut where the PS2 does not draw the triangle that a vertex ends"""
    off = vif.no_dibuja(pos); a = None
    for i in range(2, len(pos) + 1):
        on = i < len(pos) and not off[i]
        if on and a is None: a = i - 2
        elif not on and a is not None: yield pos[a:i], uv[a:i]; a = None


def main(iso, out):
    A = Assets(iso); S = []; seen = set(); odd = 0
    models = [(n, b) for n, b in enumerate(A.segmentos())]
    for pack in ('BK.PS2', 'OBJ.PS2'):
        for e in A.paquete(pack):
            try: b = A.bloque(e); b.registros()
            except Exception: continue
            models.append((-1, b))
    for stage, b in models:
        try: regs = list(b.registros())
        except Exception: continue
        for reg in regs:
            c, o = reg[3]
            for i in range(c):
                mesh = struct.unpack_from('<6I', b.m, b.A + o + 24 * i)
                for pos, uv in strips(b.m, b.A + mesh[2], b.A + b.w[2]):
                    if len(pos) != len(uv): odd += 1; continue
                    for p, t in drawn(pos, uv):
                        r = np.concatenate([p, t.astype('<f4') / 4096], 1).astype('<f4'); k = (stage, r.tobytes())
                        if k not in seen: seen.add(k); S.append((stage, r))
    with open(out, 'wb') as f:
        f.write(struct.pack('<4s2I', b'UVP1', len(S), sum(len(r) for _, r in S)))
        f.write(b''.join(struct.pack('<iI', n, len(r)) for n, r in S) + b''.join(r.tobytes() for _, r in S))
    print('%d strips, %d triangles, %d stages; %d strips of junctions and endings; left out %d' %
          (len(S), sum(len(r) - 2 for _, r in S), len({n for n, _ in S if n >= 0}), sum(n < 0 for n, _ in S), odd))


if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(*sys.argv[1:])
