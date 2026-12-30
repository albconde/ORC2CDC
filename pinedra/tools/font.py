"""font.py FONT.psf.gz : pnd/font.h, the 12x24 characters of ISO 8859-1 from a console font (Terminus, SIL OFL 1.1)."""
import gzip, struct, sys
d = gzip.open(sys.argv[1]).read()
glyphs = {}
if d[:2] == b'\x36\x04': raise SystemExit('PSF1 is 8 wide')
_, hs, flags, n, size, h, w = struct.unpack_from('<7I', d, 4)
assert (w, h) == (12, 24)
t = d[hs + n * size:]
for g, e in enumerate(t.split(b'\xff')[:n]):
    for c in e.split(b'\xfe')[0].decode('utf8', 'ignore'): glyphs.setdefault(ord(c), g)
o = ['/* ISO 8859-1 from 32 on, 12x24, a row a word, bit 15 the leftmost: Terminus Font bold, (c) Dimitar Zhekov,', '   SIL Open Font License 1.1; made by tools/font.py */', 'static const unsigned short font[224][24] = {']
miss = 0
for c in range(32, 256):
    g = glyphs.get(c)
    miss += g is None
    r = struct.unpack_from('>24H', d, hs + (g if g is not None else glyphs[32]) * size)
    o.append('    { ' + ', '.join('0x%04X' % v for v in r) + ' },')
open('pnd/font.h', 'w', newline='\n').write('\n'.join(o + ['};', '']))
print('missing', miss)
