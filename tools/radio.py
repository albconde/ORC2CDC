#!/usr/bin/env python3
"""RADIO.DAT: la radio del HUD de la carrera (comun/radio.c; pedido de Arkretro, 2026-12-29). Sirve igual para RetroCars y
para la Clasica: no lleva nada del juego, solo el dibujo de Arkretro (tools/radio/radio.png, el suyo sin texto, reducido)
y una letra de puntos de 5x7 hecha aqui.

  radio.py SALIDA/RADIO.DAT
  radio.py --reduce ORIGINAL.png     rehace tools/radio/radio.png desde el dibujo a tamano completo

Formato: 'RAD1', u32 bytes del panel, u32 bytes de la letra, u32 0 y 16 bytes a cero; panel 512x128 VQ ARGB1555 (el dibujo ocupa
512 x PANEL_ALTO, sin las ruedas del casete, que giran aparte) y letra 128x256 VQ ARGB4444: 64 caracteres (ASCII 32..95)
en celdas de 16x24, 8 por fila, y debajo (0, 192) la rueda del casete, 32x32."""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import vq

PNG = os.path.join(AQUI, 'radio', 'radio.png')
PW, PH = 1024, 228                                   # tools/radio/radio.png: el panel justo (la textura es la mitad)
RUEDAS, RUEDA_R = ((225, 117), (303, 117)), 21       # centros y radio en radio.png
AMBAR = (255, 168, 0)
# 5x7 puntos, una fila por numero (bit 4 = izquierda)
F = {
' ': '0000000', '!': '4444404', '"': 'AA00000', '#': 'AAVAVAA', '$': '4FKE5U4', '%': 'OP248J3', '&': 'CIK8LID', "'": '4480000',
'(': '2488842', ')': '8422248', '*': '04LEL40', '+': '044V440', ',': '0000C48', '-': '000V000', '.': '00000CC', '/': '01248G0',
'0': 'EHJLPHE', '1': '4C4444E', '2': 'EH1248V', '3': 'V2421HE', '4': '26AIV22', '5': 'VGU11HE', '6': '68GUHHE', '7': 'V124888',
'8': 'EHHEHHE', '9': 'EHHF12C', ':': '0CC0CC0', ';': '0CC0C48', '<': '248G842', '=': '00V0V00', '>': '8421248', '?': 'EH12404',
'@': 'EH1DLLE', 'A': 'EHHVHHH', 'B': 'UHHUHHU', 'C': 'EHGGGHE', 'D': 'SIHHHIS', 'E': 'VGGUGGV', 'F': 'VGGUGGG', 'G': 'EHGNHHF',
'H': 'HHHVHHH', 'I': 'E44444E', 'J': '72222IC', 'K': 'HIKOKIH', 'L': 'GGGGGGV', 'M': 'HRLLHHH', 'N': 'HHPLJHH', 'O': 'EHHHHHE',
'P': 'UHHUGGG', 'Q': 'EHHHLID', 'R': 'UHHUKIH', 'S': 'FGGE11U', 'T': 'V444444', 'U': 'HHHHHHE', 'V': 'HHHHHA4', 'W': 'HHHLLLA',
'X': 'HHA4AHH', 'Y': 'HHHA444', 'Z': 'V1248GV', '[': 'E88888E', '\\': '0G84210', ']': 'E22222E', '^': '4AH0000', '_': '000000V' }


def reduce(ruta):
    im = Image.open(ruta).convert('RGBA'); a = np.asarray(im)
    f = np.where((a[..., 3] > 128).mean(1) > 0.5)[0]; c = np.where((a[..., 3] > 128).mean(0) > 0.3)[0]
    im = im.crop((c[0], f[0], c[-1] + 1, f[-1] + 1)); print('panel', im.size, im.size[0] / im.size[1])
    im.resize((PW, PH), Image.LANCZOS).save(PNG, optimize=True)


def hace(sal):
    p = Image.open(PNG).convert('RGBA'); assert p.size == (PW, PH)
    # la rueda (a 32x32) y el panel sin ellas
    (x, y), r = RUEDAS[0], RUEDA_R
    rueda = np.asarray(p.crop((x - r, y - r, x + r, y + r)).resize((30, 30), Image.LANCZOS).convert('L'), float)
    d = ImageDraw.Draw(p)
    for x, y in RUEDAS: d.ellipse((x - r, y - r, x + r, y + r), fill=(4, 3, 2, 255))
    m = np.zeros((128, 512, 4), np.uint8)
    q = np.asarray(p.resize((PW // 2, PH // 2), Image.LANCZOS)).astype(float)
    q[..., :3] = np.clip(q[..., :3] * 1.1, 0, 255); q[..., 3] = np.where(q[..., 3] >= 128, 255, 0); m[:PH // 2] = q.round()
    m[m[..., 3] == 0] = 0
    panel, e1 = vq.codifica(m, 0, 256, 1e9)
    t = np.zeros((256, 128, 4), np.uint8); t[..., :3] = AMBAR
    for k in range(64):
        g = F.get(chr(32 + k), F['?']); cx, cy = k % 8 * 16, k // 8 * 24
        for f in range(7):
            b = int(g[f], 32)
            for c in range(5):
                if b >> (4 - c) & 1:
                    t[cy + 1 + 3 * f:cy + 4 + 3 * f, cx + 3 * c:cx + 3 + 3 * c, 3] = 255
                    t[cy + 3 + 3 * f, cx + 3 * c:cx + 3 + 3 * c, 3] = 210; t[cy + 1 + 3 * f:cy + 4 + 3 * f, cx + 2 + 3 * c, 3] = 210   # la rejilla
    yy, xx = np.mgrid[:30, :30] - 14.5
    t[193:223, 1:31, 3] = (np.clip(rueda * 1.55, 0, 255) * (np.hypot(xx, yy) < 15)).astype(np.uint8)
    letra, e2 = vq.codifica(t, 2, 256, 1e9)
    with open(sal, 'wb') as f: f.write(struct.pack('<4sIII16x', b'RAD1', len(panel), len(letra), 0) + panel + letra)
    print('RADIO.DAT: panel %d bytes (error VQ %.1f), letra %d (%.1f)' % (len(panel), e1, len(letra), e2))


if __name__ == '__main__':
    if sys.argv[1] == '--reduce': reduce(sys.argv[2])
    else: hace(sys.argv[1])
