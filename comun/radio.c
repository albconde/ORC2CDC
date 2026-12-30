/* La radio del HUD (comun/radio.h). Medidas en unidades del dibujo a 512 de ancho (la textura del panel). */
#include <kos.h>
#include <stdlib.h>
#include <string.h>
#include <malloc.h>
#include <math.h>
#include "gd.h"
#include "radio.h"

#define N_BARRAS 10                                             /* cinco a cada lado del repertorio */
#define Z_RADIO 60.0f
#define FILA1_Y 28.4f                                           /* arriba de las letras (7 puntos = FILA_H) */
#define FILA2_Y 59.6f
#define FILA_H 22.0f
#define PASO_L 17.4f                                            /* de una letra a la siguiente */
#define MIN_PASO 0.80f                                          /* se estrechan hasta aqui; si no caben, se desplazan */
#define ESPERA 1.4f                                             /* s quieto antes de desplazarse */
#define VEL 62.0f                                               /* unidades por segundo */

static pvr_ptr_t t_panel, t_letra;
static pvr_poly_hdr_t h_panel, h_letra, h_color;
static float ox, oy, esc, zz;                                   /* origen y escala del cuadro actual */
static float barra[N_BARRAS], giro, flecha[4], alfa = 1;
static uint32_t alfa_v = 256;                                    /* la del cuadro, 0..256 */
static struct { char t[48]; float s; } fila[2];

#ifdef PND
#include "font.h"
static int propia;                                              /* the disc has no RADIO.DAT: a strip with letters of ours */
static void cabeceras(uint32_t fl)
{
    pvr_poly_cxt_t cx;
    pvr_poly_cxt_txr(&cx, PVR_LIST_TR_POLY, PVR_TXRFMT_ARGB4444 | fl, 128, 256, t_letra, PVR_FILTER_BILINEAR);
    cx.gen.fog_type = PVR_FOG_DISABLE; cx.gen.culling = PVR_CULLING_NONE; cx.txr.env = PVR_TXRENV_MODULATEALPHA; pvr_poly_compile(&h_letra, &cx);
    pvr_poly_cxt_col(&cx, PVR_LIST_TR_POLY); cx.gen.fog_type = PVR_FOG_DISABLE; cx.gen.culling = PVR_CULLING_NONE; pvr_poly_compile(&h_color, &cx);
    memset(flecha, 0, sizeof flecha); memset(fila, 0, sizeof fila);
}
static int carga_propia(void)
{
    uint16_t *const t = memalign(32, 128 * 256 * 2); int c, x, y, k, a;
    if (!t || !(t_letra = pvr_mem_malloc(128 * 256 * 2))) { free(t); return -1; }
    memset(t, 0, 128 * 256 * 2);
    for (c = 0; c < 64; c++) for (y = 0; y < 23; y++) for (x = 0; x < 16; x++) {
        const int X = (c & 7) * 16 + x, Y = (c >> 3) * 24 + y, on = x >= 2 && x < 14 && font[c][y + 1] >> (17 - x) & 1;
        for (k = a = 0; k < 7; k++) a |= (Y >> k & 1) << 2 * k | (X >> k & 1) << (2 * k + 1);
        t[a | (Y >> 7) << 14] = on ? 0xffff : 0x0fff;
    }
    pvr_txr_load(t, t_letra, 128 * 256 * 2); free(t);
    cabeceras(PVR_TXRFMT_TWIDDLED); propia = 1;
    return 0;
}
#endif
int radio_carga(void)
{
    uint32_t lba, tam, a, b; uint8_t *m; pvr_poly_cxt_t cx; int mal;
#ifdef PND
    if (t_letra) return 0;
    propia = 0; if (gd_busca("RADIO.DAT", &lba, &tam)) return carga_propia();
#endif
    if (t_panel) return 0;
    if (gd_busca("RADIO.DAT", &lba, &tam) || tam < 32 || tam > 65536 || !(m = memalign(32, (tam + 2047) & ~2047u))) return -1;
    mal = gd_lee(lba, (int)((tam + 2047) >> 11), m) || memcmp(m, "RAD1", 4);
    memcpy(&a, m + 4, 4); memcpy(&b, m + 8, 4);
    if (!mal && a <= tam && b <= tam && 32 + a + b <= tam && (t_panel = pvr_mem_malloc(a)) && (t_letra = pvr_mem_malloc(b))) {
        pvr_txr_load(m + 32, t_panel, a); pvr_txr_load(m + 32 + a, t_letra, b);
    } else mal = 1;
    free(m);
    if (mal) { radio_suelta(); return -2; }
    pvr_poly_cxt_txr(&cx, PVR_LIST_TR_POLY, PVR_TXRFMT_ARGB1555 | PVR_TXRFMT_VQ_ENABLE | PVR_TXRFMT_TWIDDLED, 512, 128, t_panel, PVR_FILTER_BILINEAR);
    cx.gen.fog_type = PVR_FOG_DISABLE; cx.gen.culling = PVR_CULLING_NONE; cx.txr.env = PVR_TXRENV_MODULATEALPHA; pvr_poly_compile(&h_panel, &cx);
    pvr_poly_cxt_txr(&cx, PVR_LIST_TR_POLY, PVR_TXRFMT_ARGB4444 | PVR_TXRFMT_VQ_ENABLE | PVR_TXRFMT_TWIDDLED, 128, 256, t_letra, PVR_FILTER_BILINEAR);
    cx.gen.fog_type = PVR_FOG_DISABLE; cx.gen.culling = PVR_CULLING_NONE; cx.txr.env = PVR_TXRENV_MODULATEALPHA; pvr_poly_compile(&h_letra, &cx);
    pvr_poly_cxt_col(&cx, PVR_LIST_TR_POLY); cx.gen.fog_type = PVR_FOG_DISABLE; cx.gen.culling = PVR_CULLING_NONE; pvr_poly_compile(&h_color, &cx);
    memset(barra, 0, sizeof barra); memset(flecha, 0, sizeof flecha); memset(fila, 0, sizeof fila);
    return 0;
}
void radio_suelta(void)
{
    if (t_panel) pvr_mem_free(t_panel);
    if (t_letra) pvr_mem_free(t_letra);
    t_panel = t_letra = NULL;
}
void radio_alfa(float a) { alfa = a < 0 ? 0 : a > 1 ? 1 : a; }
void radio_flecha(int cual) { flecha[cual & 3] = 0.25f; }

static void vert(float x, float y, float u, float w, uint32_t c, int fin)
{
    pvr_vertex_t v;
    v.flags = fin ? PVR_CMD_VERTEX_EOL : PVR_CMD_VERTEX; v.x = ox + x * esc; v.y = oy + y * esc; v.z = zz; v.u = u; v.v = w; v.argb = (c & 0xFFFFFFu) | ((c >> 24) * alfa_v >> 8) << 24; v.oargb = 0;
    pvr_prim(&v, sizeof v);
}
static void cuad(float x0, float y0, float x1, float y1, float u0, float v0, float u1, float v1, uint32_t ca, uint32_t cb)
{
    vert(x0, y0, u0, v0, ca, 0); vert(x1, y0, u1, v0, ca, 0); vert(x0, y1, u0, v1, cb, 0); vert(x1, y1, u1, v1, cb, 1);
}
/* un texto entre x0 y x1: centrado si cabe (estrechandolo hasta MIN_PASO); si no, quieto ESPERA segundos y en marcha */
static void texto(int f, const char *t, float x0, float x1, float y, float dt)
{
    int n, i, da; float p = PASO_L, an = x1 - x0, x, tot, vuelta = 0;
    if (strncmp(fila[f].t, t, sizeof fila[f].t - 1)) { strncpy(fila[f].t, t, sizeof fila[f].t - 1); fila[f].s = 0; }
    t = fila[f].t; n = (int)strlen(t); if (!n) return;
    tot = n * p - p * 0.2f;
    if (tot > an) { p *= fmaxf(an / tot, MIN_PASO); tot = n * p - p * 0.2f; }
    if (tot <= an + 0.5f) x = x0 + (an - tot) * 0.5f;
    else {
        vuelta = n * p + 3 * p; fila[f].s += dt;                /* la copia de detras, a tres letras */
        if (fila[f].s > ESPERA + vuelta / VEL) fila[f].s -= ESPERA + vuelta / VEL;
        x = x0 - (fila[f].s > ESPERA ? (fila[f].s - ESPERA) * VEL : 0.0f);
    }
    for (da = 0; da < (vuelta > 0 ? 2 : 1); da++, x += vuelta)
        for (i = 0; i < n; i++) {
            float a = x + i * p, b = a + p, r = 16.0f / p, u0, u1, v0; int c = (unsigned char)t[i];   /* (la celda, 16 texeles: 15 de letra) */
            float ca = a, cb = b;
            if (c >= 'a' && c <= 'z') c -= 32;
            if (c <= 32 || c > 95 || b <= x0 || a >= x1) continue;
            c -= 32; if (ca < x0) ca = x0; if (cb > x1) cb = x1;
            r *= 1.2f;                                          /* la letra llena 5/6 del paso */
            u0 = (ca - a) * r; u1 = (cb - a) * r; if (u0 >= 15.5f) continue; if (u1 > 15.5f) { cb = a + 15.5f / r; u1 = 15.5f; }
            v0 = (float)(c >> 3) * 24.0f + 0.5f;
            u0 += (float)(c & 7) * 16.0f; u1 += (float)(c & 7) * 16.0f;
            cuad(ca, y, cb, y + FILA_H, u0 / 128.0f, v0 / 256.0f, u1 / 128.0f, (v0 + 22.0f) / 256.0f, 0xFFFFFFFF, 0xFFFFFFFF);
        }
}

void radio_dibuja(float x, float y, float ancho, const char *repertorio, const char *cancion, const float *niveles, int n, float dt)
{
    /* las flechas del dibujo: tres puntos cada una */
    static const float FL[4][6] = { { 235, 44, 244.5f, 30, 254, 44 }, { 414, 30, 423.5f, 44, 433, 30 }, { 217.5f, 61, 202, 71.5f, 217.5f, 82 }, { 451.5f, 61, 467, 71.5f, 451.5f, 82 } };
    static const float RU[2] = { 112.5f, 151.5f };
    int i, k; float s = 0;
#ifdef PND
    if (propia && t_letra) {
        /* as wide as the song's name, so that it stays beside the car (what the list says already is left out of it) */
        char s_[48]; const char *const fin_ = cancion ? strstr(cancion, " REMIX") : NULL; const float B = 44.0f, E = 0.66f, P_ = 9.25f; float A;
        snprintf(s_, sizeof s_, "%.*s", fin_ && repertorio && !strcmp(repertorio, "REMIX") ? (int)(fin_ - cancion) : 47, cancion ? cancion : "");
        A = strlen(s_) * P_ + 44; if (A < 150) A = 150;
        alfa_v = (uint32_t)(alfa * 256.0f); alfa = 1; ox = x > 320 ? x + ancho - A : x; oy = y + RADIO_ALTO(ancho) - B; esc = 1; zz = Z_RADIO;
        pvr_prim(&h_color, sizeof h_color); cuad(0, 0, A, B, 0, 0, 0, 0, 0xC0000000, 0xC0000000);
        alfa_v = alfa_v * 5 / 3; if (alfa_v > 256) alfa_v = 256;
        zz += 0.1f; esc = E; pvr_prim(&h_letra, sizeof h_letra);
        texto(0, repertorio ? repertorio : "", (A - 8 * P_) * 0.5f / E, (A + 8 * P_) * 0.5f / E, 6, dt); texto(1, s_, 22 / E, (A - 22) / E, 35, dt);
        esc = 1; pvr_prim(&h_color, sizeof h_color);
        for (i = 0; i < 4; i++) {                               /* what the stick does: up and down the list, left and right the song */
            const float m = A * 0.5f, P[4][6] = { { m - 55, 15, m - 50, 7, m - 45, 15 }, { m + 45, 7, m + 50, 15, m + 55, 7 }, { 15, 25, 7, 31, 15, 37 }, { A - 15, 25, A - 7, 31, A - 15, 37 } };
            const uint32_t c = flecha[i] > 0 ? 0xFFFFC040 : 0xA0FFFFFF; if (flecha[i] > 0) flecha[i] -= dt;
            vert(P[i][0], P[i][1], 0, 0, c, 0); vert(P[i][2], P[i][3], 0, 0, c, 0); vert(P[i][4], P[i][5], 0, 0, c, 1);
        }
        return;
    }
#endif
    if (!t_panel || ancho < 8.0f) return;
    alfa_v = (uint32_t)(alfa * 256.0f); alfa = 1;
    ox = x; oy = y; esc = ancho / 512.0f; zz = Z_RADIO;
    if (dt > 0.1f) dt = 0.1f;
    pvr_prim(&h_panel, sizeof h_panel);
    cuad(0, 0, 512, 114, 0, 0, 1, 114.0f / 128.0f, 0xFFFFFFFF, 0xFFFFFFFF);
    alfa_v = alfa_v * 5 / 3; if (alfa_v > 256) alfa_v = 256;     /* las letras y las barras, menos transparentes: que se lean */
    zz += 0.1f; pvr_prim(&h_letra, sizeof h_letra);
    texto(0, repertorio ? repertorio : "", 259, 409, FILA1_Y, dt);
    texto(1, cancion ? cancion : "", 223, 445, FILA2_Y, dt);
    for (i = 0; i < N_BARRAS; i++) {                            /* las bandas que lleguen, repartidas entre las barras */
        float v = 0;
        if (niveles && n > 0) {
            int a = i * n / N_BARRAS, b = (i + 1) * n / N_BARRAS; if (b <= a) b = a + 1;
            for (k = a; k < b; k++) if (niveles[k] > v) v = niveles[k];
        }
        if (v > 1) v = 1;
        s += v;
        if (v > barra[i]) barra[i] += (v - barra[i]) * fminf(1.0f, dt * 30.0f); else { barra[i] -= dt * 2.2f; if (barra[i] < v) barra[i] = v; }
    }
    if (s > 0.02f) { giro += dt * 3.2f; if (giro > 6.2831853f) giro -= 6.2831853f; }
    for (i = 0; i < 2; i++) {                                   /* las ruedas del casete */
        float c = cosf(giro) * 10.7f, q = sinf(giro) * 10.7f, X = RU[i], Y = 58.5f; const float U = 128.0f, V = 256.0f;
        vert(X - c + q, Y - q - c, 0 / U, 192 / V, 0xFFFFFFFF, 0); vert(X + c + q, Y + q - c, 32 / U, 192 / V, 0xFFFFFFFF, 0);
        vert(X - c - q, Y - q + c, 0 / U, 224 / V, 0xFFFFFFFF, 0); vert(X + c - q, Y + q + c, 32 / U, 224 / V, 0xFFFFFFFF, 1);
    }
    pvr_prim(&h_color, sizeof h_color);
    for (i = 0; i < N_BARRAS; i++) {                            /* graves a la izquierda, agudos a la derecha */
        float X = (i < N_BARRAS / 2 ? 190.0f : 438.0f - 8.4f * (N_BARRAS / 2)) + 8.4f * i, h = 2.0f + barra[i] * 24.0f;
        cuad(X, 53.0f - h, X + 6.6f, 53.0f, 0, 0, 0, 0, barra[i] > 0.75f ? 0xFFFF7818 : 0xFFFFC040, 0xFFFF9C00);
    }
    for (i = 0; i < 4; i++) if (flecha[i] > 0) {
        uint32_t c = 0x00FFFFFFu | (uint32_t)(fminf(1.0f, flecha[i] * 6.0f) * 230.0f) << 24; flecha[i] -= dt;
        vert(FL[i][0], FL[i][1], 0, 0, c, 0); vert(FL[i][2], FL[i][3], 0, 0, c, 0); vert(FL[i][4], FL[i][5], 0, 0, c, 1);
    }
}
