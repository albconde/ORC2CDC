/* Bandas de un trozo de ADPCM de Yamaha estereo (musica.c, musica_niveles). Sin KallistiOS: tools/pruebas lo compila aqui.
   Decodifica MNIV_PREV + MNIV_N muestras desde cero (el paso del ADPCM se ajusta en unas decenas de muestras: las PREV no
   cuentan), ventana de Hann y una FFT compleja con el canal izquierdo de parte real y el derecho de imaginaria:
   |X[k]|^2 + |X[N-k]|^2 es la energia de los dos */
#ifndef MUSICA_NIV_H
#define MUSICA_NIV_H
#include <math.h>
#include <stdint.h>
#define MNIV_LOG 9
#define MNIV_N (1 << MNIV_LOG)
#define MNIV_PREV 128
#define MNIV_BANDAS 10
/* primer punto de la FFT de cada banda (86,1 Hz cada uno a 44,1 kHz): de 86 Hz a 14 kHz */
static const uint8_t MNIV_B[MNIV_BANDAS + 1] = { 1, 2, 3, 5, 8, 13, 21, 35, 57, 95, 163 };
/* dB de cada banda con el que la barra se queda abajo; arriba, MNIV_RANGO mas (medidos en los temas del disco) */
static const float MNIV_SUELO[MNIV_BANDAS] = { 54, 48, 46, 45, 45, 44, 44, 43, 38, 33 };
#define MNIV_RANGO 26.0f
static void mniv_db(const uint8_t *b, float *db)
{
    static const int8_t D[16] = { 1, 3, 5, 7, 9, 11, 13, 15, -1, -3, -5, -7, -9, -11, -13, -15 };
    static const uint16_t E[8] = { 0x0e6, 0x0e6, 0x0e6, 0x0e6, 0x133, 0x199, 0x200, 0x266 };
    static float vent[MNIV_N], co[MNIV_N / 2], se[MNIV_N / 2], re[MNIV_N], im[MNIV_N]; static uint16_t inv[MNIV_N]; static int hecho;
    int i, j, k, m, pl = 0x400, pr = 0x400, sl = 0, sr = 0;
    if (!hecho) {
        for (i = 0; i < MNIV_N; i++) {
            vent[i] = (0.5f - 0.5f * cosf(6.2831853f * (float)i / MNIV_N)) / MNIV_N;
            for (j = k = 0; k < MNIV_LOG; k++) if (i >> k & 1) j |= 1 << (MNIV_LOG - 1 - k);
            inv[i] = (uint16_t)j;
        }
        for (i = 0; i < MNIV_N / 2; i++) { co[i] = cosf(6.2831853f * (float)i / MNIV_N); se[i] = -sinf(6.2831853f * (float)i / MNIV_N); }
        hecho = 1;
    }
    for (i = -MNIV_PREV; i < MNIV_N; i++) {                      /* nibble alto: izquierdo; bajo: derecho */
        int a = *b >> 4, c = *b++ & 15;
        sl += pl * D[a] / 8; pl = pl * E[a & 7] >> 8; pl = pl < 0x7f ? 0x7f : pl > 0x6000 ? 0x6000 : pl;
        sr += pr * D[c] / 8; pr = pr * E[c & 7] >> 8; pr = pr < 0x7f ? 0x7f : pr > 0x6000 ? 0x6000 : pr;
        if (i >= 0) { j = inv[i]; re[j] = (float)sl * vent[i]; im[j] = (float)sr * vent[i]; }
    }
    for (m = 1; m < MNIV_N; m <<= 1) {
        int paso = MNIV_N / 2 / m;
        for (k = 0; k < m; k++) {
            float c = co[k * paso], s = se[k * paso];
            for (i = k; i < MNIV_N; i += 2 * m) {
                float x = re[i + m] * c - im[i + m] * s, y = re[i + m] * s + im[i + m] * c, p = re[i], q = im[i];
                re[i + m] = p - x; im[i + m] = q - y; re[i] = p + x; im[i] = q + y;
            }
        }
    }
    for (k = 0; k < MNIV_BANDAS; k++) {
        float e = 1e-3f;
        for (i = MNIV_B[k]; i < MNIV_B[k + 1]; i++) { j = MNIV_N - i; e += re[i] * re[i] + im[i] * im[i] + re[j] * re[j] + im[j] * im[j]; }
        db[k] = 10.0f * log10f(e);
    }
}
static void __attribute__((unused)) mniv_calcula(const uint8_t *b, float *v)
{
    int k; mniv_db(b, v);
    for (k = 0; k < MNIV_BANDAS; k++) { v[k] = (v[k] - MNIV_SUELO[k]) / MNIV_RANGO; v[k] = v[k] < 0 ? 0 : v[k] > 1 ? 1 : v[k]; }
}
#endif
