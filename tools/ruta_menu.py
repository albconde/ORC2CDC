"""ruta_menu.py MENU.DAT [muestra.png]: (Rev 2.15.89) RUTA ESPANOLA en el sitio 2 del menu principal, el que tuvo OUTRUNNERS. Rehace la
etiqueta, el titulo y la descripcion (los sprites 100, 110 y 107, que eran los de MULTIJUGADOR) con las letras de los demas rotulos del mismo
MENU.DAT, y la portada (uso OR_PORTADA) con el dibujo de la ruta (ruta_tex.py tarjeta). Se puede repetir: siempre sale lo mismo."""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import retrocars_graf as rg

ETIQUETA, TITULO, DESCRIPCION = 100, 110, 107
MAY_P = {99: 'UN JUGADOR', 103: 'OPCIONES', 102: 'RANKINGS'}; MAY_G = {106: 'UN JUGADOR', 114: 'OPCIONES', 112: 'RANKINGS'}
MIN = {105: 'OutRun para un jugador', 108: 'Disfruta con el juego original OutRun2SP', 111: 'Ver los rankings de un jugador o multijugador', 113: 'Cambiar la configuracion de la partida'}
FRASE = 'De la capital a la costa en cinco etapas'


def corta(D, si): ti, (x0, y0, x1, y1) = rg.rect_sprite(D, si); return np.asarray(D.rgba(ti))[y0:y1, x0:x1].astype(float)


def letras(D, rotulos):
    """{letra: RGBA}: cada una de un rotulo donde este; None si algun rotulo no se separa en sus letras"""
    L = {}
    for si, txt in rotulos.items():
        a = corta(D, si); c = np.r_[False, (a[..., 3] > 130).any(0), False]; i = np.flatnonzero(c[1:] & ~c[:-1]); j = np.flatnonzero(~c[1:] & c[:-1]); s = txt.replace(' ', '')
        if len(i) != len(s): return None
        for k, q in enumerate(s):
            u = max(i[k] - 1, 0); v = min(j[k] + 1, a.shape[1]); f = np.flatnonzero((a[:, i[k]:j[k], 3] > 130).any(1)); L.setdefault(q, (a[:, u:v], f[0], f[-1] + 1))
    return L


def escribe(L, txt, w, h, sep, hueco, tilde=False):
    """txt con las letras L, encajado en w x h, a la izquierda; las mayusculas de L se apoyan en la misma linea"""
    P = []; x = 0
    if tilde:                                                       # la T: la I con el brazo de arriba de la E
        i, f0, f1 = L['I']; e, g0, _g1 = L['E']; n = int(round(e.shape[1] * 1.02)); a = np.zeros((i.shape[0], n, 4)); a[..., :3] = np.median(i[i[..., 3] > 250][:, :3], 0); u = (n - i.shape[1]) // 2; a[:, u:u + i.shape[1]] = i; c = e[g0:, int(e.shape[1] * .62), 3] > 130; gr = int(np.argmin(c)); a[f0:f0 + gr, 1:n - 1, 3] = 255; L = {**L, 'T': (a, f0, f1)}
    for q in txt:
        if q == ' ': x += hueco; continue
        c = 'E' if q == 'L' and 'L' not in L else 'N' if q == 'Ñ' else q; a, f0, f1 = L[c]; a = a.copy()
        if tilde: a = a[f0:f1]
        if c != q and q == 'L': m = a[..., 3] > 130; n = a.shape[1]; pie = int(a.shape[0] * .80); tr = int(np.argmin(m[int(a.shape[0] * .30)] | (np.arange(n) < 3))); a[:pie, tr + (tr < n - 1):, 3] = 0      # la L: la E sin sus dos brazos de arriba
        P.append((q, x, a)); x += a.shape[1] - 2 + sep
    H = max(a.shape[0] for _q, _x, a in P); al = H + (int(round(H * .24)) if tilde else 0); im = np.zeros((al, int(x) + 4, 4)); col = np.median(np.concatenate([a[a[..., 3] > 250][:, :3] for _q, _x, a in P]), 0); im[..., :3] = col
    for q, u, a in P:
        z = im[al - a.shape[0]:, int(round(u)):int(round(u)) + a.shape[1]]; k = a[..., 3] > z[..., 3]; z[k] = a[k]
        if q == 'Ñ': g = max(2, int(round(H * .12))); n = a.shape[1]; im[:g, int(round(u)) + n // 6:int(round(u)) + n - n // 6, 3] = 255
    r = Image.fromarray(im.astype(np.uint8)); k = min(1, w / r.width, h / r.height); r = r.resize((max(1, int(r.width * min(1, w / r.width))), max(1, int(r.height * min(1, h / r.height)))), Image.LANCZOS)
    o = np.zeros((h, w, 4), np.uint8); o[..., :3] = col; o[h - r.height:, :r.width] = np.asarray(r); return o


def portada(w, h, marco):
    """el dibujo de la ruta (la carretera, el molino y el toro) con la Ciudad de las Artes al fondo, en el marco de la ficha que habia"""
    import ruta_tex, ruta_tex_va as va
    im = Image.fromarray(ruta_tex.tarjeta(256, 256)).convert('RGBA'); o = Image.fromarray(va.ojo()).resize((58, 29), Image.LANCZOS); im.alpha_composite(o, (104, 137)); q = np.asarray(im.crop((0, 39, 256, 39 + int(256 * h / w))).resize((w, h), Image.LANCZOS)).copy(); q[..., 3] = 255
    return np.where(marco[..., None], q, 0).astype(np.uint8)


def pon_portada(D, si, img):
    """la portada, con el libro VQ de su atlas hecho de nuevo (era el de la de OutRunners); el credito de aquel port, fuera"""
    import vq
    ti, (x0, y0, x1, y1) = rg.rect_sprite(D, si); an, al, fmt, li, b = D.tex[ti]
    if not fmt & 0x100 or fmt >> 16 or any(s[0] == ti and i not in (si, si + 1) for i, s in enumerate(D.spr)): return rg.pon_sprite(D, si, img)
    a = np.zeros((al, an, 4), np.uint8); a[y0:y1, x0:x1] = img; d = vq.codifica(a, fmt & 0xff, 256)[0]; assert len(d) == len(b); D.tex[ti] = (an, al, fmt, li, bytes(d))


def pon(D, log=print):
    """en D (menu_musica.Dat); True si queda puesto"""
    g = D.lay[D.u('MODO_PRINCIPAL')][1]; mios = {p[2] for p in D.pie if p[0] == g}; T = [corta(D, i).shape[:2] for i in (ETIQUETA, TITULO, DESCRIPCION)] if {ETIQUETA, TITULO, DESCRIPCION} <= mios else None
    if not T or not (14 < T[0][0] < 26 and 30 < T[1][0] < 48 and 14 < T[2][0] < 26): log('MENU.DAT: el menu principal no es el esperado: la ruta se queda sin su rotulo'); return False
    P, G, M = letras(D, MAY_P), letras(D, MAY_G), letras(D, MIN)
    if not (P and G and M): log('MENU.DAT: los rotulos no son los esperados: la ruta se queda sin el suyo'); return False
    for si, L, s, sep, hu, ti in ((ETIQUETA, P, 'RUTA ESPAÑOLA', 1, 5, True), (TITULO, G, 'RUTA ESPAÑOLA', 2, 11, True), (DESCRIPCION, M, FRASE, 1, 4, False)): h, w = corta(D, si).shape[:2]; rg.pon_sprite(D, si, escribe(L, s, w, h, sep, hu, ti))
    try: u = D.u('OR_PORTADA')
    except StopIteration: log('MENU.DAT: RUTA ESPANOLA en el menu principal (sin portada)'); return True
    si = next(p[2] for p in D.pie if p[0] == D.lay[u][1]); a = corta(D, si); h, w = a.shape[:2]; b = a.copy(); y0, y1, x0, x1 = 3, h - 5, 3, w - 5      # dentro del filete blanco
    q = portada(x1 - x0, y1 - y0, np.ones((y1 - y0, x1 - x0), bool)); m = a[y0:y1, x0:x1, 3] > 200; b[y0:y1, x0:x1][m] = q[m]; pon_portada(D, si, b.astype(np.uint8)); log('MENU.DAT: RUTA ESPANOLA en el menu principal, con su portada'); return True


def main(a):
    import menu_musica
    D = menu_musica.Dat(a[0]); bien = pon(D)
    if bien: D.escribe(a[0] + '.nuevo'); os.replace(a[0] + '.nuevo', a[0])
    if len(a) > 1:
        im = Image.new('RGBA', (420, 260), (232, 236, 238, 255)); y = 6
        for si in (ETIQUETA, TITULO, DESCRIPCION, next((p[2] for p in D.pie if p[0] == D.lay[D.u('OR_PORTADA')][1]), None)): q = Image.fromarray(corta(D, si).astype(np.uint8)); im.alpha_composite(q, (8, y)); y += q.height + 8
        im.resize((840, 520), Image.NEAREST).save(a[1])
    return 0 if bien else 1


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
