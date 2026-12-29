"""La radio de la carrera (Rev 3.9.29). comun/musica_niv.h: cada tono sube la barra de su banda, y el silencio ninguna
(compilado aqui). tools/radio.py: RADIO.DAT con sus medidas, y todos los nombres de canciones y repertorios de demo/main.c en su letra"""
import math, os, re, shutil, struct, subprocess, sys, tempfile, unittest

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
CC = shutil.which('gcc') or shutil.which('cc')
C = """#include <stdio.h>
#include "musica_niv.h"
int main(void) { static uint8_t b[MNIV_N + MNIV_PREV]; float v[MNIV_BANDAS]; int k;
  while (fread(b, 1, sizeof b, stdin) == sizeof b) { mniv_calcula(b, v); for (k = 0; k < MNIV_BANDAS; k++) printf("%.3f ", v[k]); puts(""); } return 0; }"""


class Niveles(unittest.TestCase):
    @unittest.skipUnless(CC, 'sin compilador de C')
    def test_bandas(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); f = lambda n: os.path.join(t.name, n)
        with open(f('p.c'), 'w') as h: h.write(C)
        subprocess.run([CC, '-O2', '-I' + os.path.join(R, 'comun'), f('p.c'), '-o', f('p'), '-lm'], check=True)
        subprocess.run([CC, '-O2', '-w', os.path.join(R, 'tools', 'c', 'musica.c'), '-o', f('m')], check=True)
        B = [1, 2, 3, 5, 8, 13, 21, 35, 57, 95, 163]

        def niveles(hz, amp=8000):
            with open(f('a'), 'wb') as h: h.write(b''.join(struct.pack('<2h', *[int(amp * math.sin(2 * math.pi * hz * i / 44100))] * 2) for i in range(4096)))
            subprocess.run([f('m'), f('a'), f('o'), '-', 'pcm'], check=True, stderr=subprocess.DEVNULL)
            with open(f('o'), 'rb') as h: d = h.read()[2048:2048 + 640]
            return [float(x) for x in subprocess.run([f('p')], input=d, capture_output=True, check=True).stdout.split()]
        for k in range(3, 10):                          # (las tres primeras, de uno o dos puntos, se pisan con la ventana)
            v = niveles((B[k] + B[k + 1] - 1) / 2 * 44100 / 512)
            self.assertTrue(v[k] == max(v) and v[k] > 0.7 and v[(k + 5) % 10] < 0.6, (k, v))
        self.assertEqual(max(niveles(440, 0)), 0)


class Radio(unittest.TestCase):
    def test_dat_y_letra(self):
        sys.path.insert(0, os.path.join(R, 'tools'))
        import radio
        if not os.path.isfile(radio.PNG): self.skipTest('sin tools/radio/radio.png (no va en el repositorio)')
        with tempfile.TemporaryDirectory() as t:
            s = os.path.join(t, 'RADIO.DAT'); radio.hace(s)
            with open(s, 'rb') as h: d = h.read()
        m, a, b, _ = struct.unpack_from('<4s3I', d)
        self.assertEqual((m, a, b, len(d)), (b'RAD1', 2048 + 512 * 128 // 4, 2048 + 128 * 256 // 4, 32 + a + b))

    def test_nombres(self):
        sys.path.insert(0, os.path.join(R, 'tools'))
        import radio
        with open(os.path.join(R, 'demo', 'main.c'), encoding='utf-8') as h: c = h.read()
        for tabla, n in (('RADIO_REP', 3), ('RADIO_TEMA', 29)):
            ns = re.findall(r'"([^"]*)"', re.search(tabla + r'\[[^=]*= \{(.*?)\};', c, re.S).group(1))
            self.assertEqual(len(ns), n)
            for x in ns: self.assertTrue(x and len(x) < 48 and all(q in radio.F for q in x), x)


if __name__ == '__main__': unittest.main()
