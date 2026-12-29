"""comun/musica_niv.h: cada tono sube la barra de su banda, y el silencio ninguna (compilado aqui)"""
import math, os, shutil, struct, subprocess
import pytest

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
CC = shutil.which('gcc') or shutil.which('cc')
C = """#include <stdio.h>
#include "musica_niv.h"
int main(void) { static uint8_t b[MNIV_N + MNIV_PREV]; float v[MNIV_BANDAS]; int k;
  while (fread(b, 1, sizeof b, stdin) == sizeof b) { mniv_calcula(b, v); for (k = 0; k < MNIV_BANDAS; k++) printf("%.3f ", v[k]); puts(""); } return 0; }"""


@pytest.mark.skipif(not CC, reason='sin compilador de C')
def test_bandas(tmp_path):
    (tmp_path / 'p.c').write_text(C); p, m = str(tmp_path / 'p'), str(tmp_path / 'musica'); T = os.path.join(R, 'tools', 'c', 'musica.c')
    subprocess.run([CC, '-O2', '-I' + os.path.join(R, 'comun'), str(tmp_path / 'p.c'), '-o', p, '-lm'], check=True)
    subprocess.run([CC, '-O2', '-w', T, '-o', m], check=True)
    B = [1, 2, 3, 5, 8, 13, 21, 35, 57, 95, 163]

    def niveles(f, amp=8000):
        (tmp_path / 'a').write_bytes(b''.join(struct.pack('<2h', *[int(amp * math.sin(2 * math.pi * f * i / 44100))] * 2) for i in range(4096)))
        subprocess.run([m, str(tmp_path / 'a'), str(tmp_path / 'o'), '-', 'pcm'], check=True, stderr=subprocess.DEVNULL)
        o = subprocess.run([p], input=(tmp_path / 'o').read_bytes()[2048:2048 + 640], capture_output=True, check=True).stdout
        return [float(x) for x in o.split()]
    for k in range(3, 10):                              # (las tres primeras, de uno o dos puntos, se pisan con la ventana)
        v = niveles((B[k] + B[k + 1] - 1) / 2 * 44100 / 512); assert v[k] == max(v) and v[k] > 0.7 and v[(k + 5) % 10] < 0.6, (k, v)
    assert max(niveles(440, 0)) == 0
