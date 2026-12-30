/* Musica por streaming desde el GD: ficheros MUSn.ADP (ADPCM de Yamaha estereo intercalado por nibbles, 44,1 kHz) o
   MUSn.PCM (16 bits estereo intercalado a 44,1 kHz; tools/c/musica.c con PCM=1). Un hilo lee del GD por DMA en trozos de 32 KB a un anillo de 992 KB (unos 23 s de ADPCM a 44 KB/s; 6 s de PCM);
   snd_stream de KallistiOS lo vacia desde musica_poll (una vez por cuadro). La pista vuelve a empezar al acabar. */
#include <kos.h>
#include <dc/sound/stream.h>
#include "registro.h"
#include "gd.h"
#include "musica.h"
#include "musica_niv.h"

#ifndef MUS_FREC
#define MUS_FREC 44100
#endif
/* (Rev 3.9.29) 992 KB en vez de 1 MB: compensa la RAM de la radio (sin esto, a la mision 21 de COAST 2 COAST le faltaba un modelo de
   rival). Unos 23 s de ADPCM en vez de 24. No es potencia de dos: escrito / leido dan la vuelta a los 4 GB (unas 27 h seguidas) */
#define ANILLO (992 * 1024)
#define TROZO (32 * 1024)
#define COLA (96 * 1024)                                      /* lo ya entregado que el lector no pisa: el flujo guarda hasta 64 KB
                                                                sin sonar, y de ahi salen los niveles (musica_niveles) */
static uint8_t anillo[ANILLO] __attribute__((aligned(32)));
static uint8_t salida[2 * TROZO] __attribute__((aligned(32)));
static uint8_t lectura[TROZO] __attribute__((aligned(32)));
static volatile uint32_t escrito, leido;                     /* bytes totales escritos y leidos del anillo */
static volatile int activa, pausa_lectura, fin_hilo, arranca, una, leida;   /* una: sin bucle (leida: ya esta entera en el anillo) */   /* arranca: sonara cuando haya colchon */
static int t_arranca;
static volatile int cambio, orden, puesta = -1;                           /* musica_cambia: pista + 1; orden: cuenta los musica_para */
static volatile uint64_t t_son;                              /* cuando empezo a sonar el byte 0 del anillo (us) */
static uint32_t lba0, tam, pos;
static snd_stream_hnd_t hs = SND_STREAM_INVALID;
static kthread_t *hilo;
static int volumen = 255, adpcm;                            /* (adpcm: 1 Yamaha, 3 el de la PS2) musica_nivel: el de la opcion de musica */
static mutex_t m_poll = MUTEX_INITIALIZER;                   /* snd_stream_poll desde el bucle o desde el lector */
#ifdef PND
void snd_stream_start_ps2(snd_stream_hnd_t h, uint32_t frec);
static uint8_t trenza[TROZO];                                /* la PS2 alterna 8 KB de cada lado: aqui, un bloque de 16 bytes de cada uno */
static void trenzar(uint32_t n)
{
    uint32_t i;
    memcpy(trenza, lectura, n);
    for (i = 0; i < n; i += 16) memcpy(lectura + (i & ~0x3fffu) + 2 * (i & 0x1ff0) + (i >> 13 & 1) * 16, trenza + i, 16);
}
#endif
#ifdef DIAG_SND
/* prueba (-DDIAG_SND): las ordenes de la musica, el anillo sin datos y los huecos entre llamadas a musica_poll */
#define DGM(...) dbglog(DBG_INFO, "DIAGMUS %u ms " __VA_ARGS__)
#define DGT ((unsigned)(timer_us_gettime64() / 1000))
static volatile int dg_vacio, dg_lector; static uint64_t dg_poll;
#else
#define DGM(...) ((void)0)
#endif

#define POLL_TARDE_US 150000u
static volatile uint64_t t_poll;                             /* la ultima llamada a musica_poll del bucle */
/* el cambio pedido por musica_cambia, en el hilo lector (el unico que escribe en el anillo) */
static void cambia(void)
{
    char nom[24]; int n = cambio - 1, o = orden, ad = 1; uint32_t l, t;
    sprintf(nom, "MUS%d.ADP", n);
#ifdef PND
    if (pnd_musica(n, &l, &t)) ad = 3; else
#endif
    if (gd_busca(nom, &l, &t)) {
        sprintf(nom, "MUS%d.PCM", n); ad = 0;
        if (gd_busca(nom, &l, &t)) { if (cambio == n + 1) cambio = 0; dbglog(DBG_ERROR, "musica: sin MUS%d\n", n); return; }
    }
    mutex_lock(&m_poll);
    if (o == orden && cambio == n + 1) {                        /* (si no, otro la ha parado o ha pedido otra) */
        if (activa && !arranca) snd_stream_stop(hs);
        cambio = 0; una = 0; leida = 0; lba0 = l; tam = t; adpcm = ad;
        pos = 0; escrito = leido = 0; t_arranca = 0; arranca = 1; activa = 1; puesta = n;
        dbglog(DBG_INFO, "musica: cambia a %s (%u KB)\n", nom, (unsigned)(t >> 10));
    }
    mutex_unlock(&m_poll);
}
void musica_cambia(int n) { if (n >= 0) cambio = n + 1; }
int musica_puesta(void) { int c = cambio; return c ? c - 1 : activa && !una ? puesta : -1; }

static void *lector(void *arg)
{
    (void)arg;
    gd_hilo_fondo();
    while (!fin_hilo) {
        /* el anillo tiene ~24 s de ADPCM (44 KB/s): durante una carga (pausa_lectura o lecturas de otro hilo hace
           menos de 300 ms) no se lee; con el anillo casi vacio se lee igualmente */
        int vacio = escrito - leido < 128 * 1024;
        if (cambio) { cambia(); continue; }
        registro_guarda();                                      /* la consola serie, si el bucle se ha parado */
        /* carga larga (el bucle no llama a musica_poll) o (sonido2) el bucle parado mas de POLL_TARDE_US sin pausa de
           lectura: el cambio de etapa del INFARTO tras la hoja del recuento (libera la etapa, recentra, lee SEG) estuvo
           3,4 s sin llamar (-DDIAG_SND), mas que el bufer ADPCM del AICA (32 KB por canal = 1,48 s): el AICA repetia
           lo que tenia y la musica se cortaba y volvia en otro sitio */
        if (activa && !arranca && (pausa_lectura || timer_us_gettime64() - t_poll > POLL_TARDE_US)) {
            mutex_lock(&m_poll); if (activa && !arranca) snd_stream_poll(hs); mutex_unlock(&m_poll);
#ifdef DIAG_SND
            if (!pausa_lectura) dg_lector++;
#endif
        }
        if (!activa || leida || ANILLO - COLA - (escrito - leido) < TROZO || (!vacio && (pausa_lectura || gd_ocupado(300)))) { thd_sleep(10); continue; }
        {
            uint32_t n = TROZO, i, w;
            if (pos + n > tam) n = (tam - pos + 2047) & ~2047u;
            if (gd_lee(lba0 + pos / 2048, n / 2048, lectura)) { thd_sleep(50); continue; }
            if (pos + n > tam) n = tam - pos;
#ifdef PND
            if (adpcm == 3) trenzar(n);
#endif
            for (i = 0; i < n; ) {                              /* al anillo (puede dar la vuelta) */
                uint32_t o = (escrito + i) % ANILLO, k = n - i;
                if (k > ANILLO - o) k = ANILLO - o;
                memcpy(anillo + o, lectura + i, k); i += k;
            }
            w = escrito + n; escrito = w;
            pos += n; if (pos >= tam) { pos = 0; if (una) leida = 1; }
        }
    }
    return NULL;
}

static void *datos(snd_stream_hnd_t h, int pide, int *dados)
{
    uint32_t hay = escrito - leido, n = pide, i;
    (void)h;
    if (n > 2 * TROZO) n = 2 * TROZO;
    if (n > hay) n = hay & ~31u;
    if (!n) { *dados = 0;
#ifdef DIAG_SND
        dg_vacio++;
#endif
        return NULL; }
    for (i = 0; i < n; ) {
        uint32_t o = (leido + i) % ANILLO, k = n - i;
        if (k > ANILLO - o) k = ANILLO - o;
        memcpy(salida + i, anillo + o, k); i += k;
    }
    leido += n; *dados = n;
    return salida;
}

void musica_inicia(void)
{
    snd_stream_init();
    hs = snd_stream_alloc(datos, SND_STREAM_BUFFER_MAX);
    hilo = thd_create(0, lector, NULL);
}

/* una vez, sin volver a empezar (401000(0, pista, 0): la musica de la meta) */
int musica_pon_una(int n)
{
    int r = musica_pon(n);
    una = 1;
    return r;
}
int musica_pon(int n)
{
    char nom[16];
    musica_para();
    una = 0; leida = 0;
    thd_sleep(30);
#ifdef PND
    if (pnd_musica(n, &lba0, &tam)) { sprintf(nom, "%02d.ps2", n); adpcm = 3; } else
#endif
    {
    sprintf(nom, "MUS%d.ADP", n); adpcm = 1;                     /* ADPCM de Yamaha a 44,1 kHz o, si no, PCM */
    if (gd_busca(nom, &lba0, &tam)) {
        sprintf(nom, "MUS%d.PCM", n); adpcm = 0;
        if (gd_busca(nom, &lba0, &tam)) return -1;
    }
    }
    dbglog(DBG_INFO, "musica: %s (%u KB)\n", nom, (unsigned)(tam >> 10));
    DGM("pon %s\n", DGT, nom);
    pos = 0; escrito = leido = 0; arranca = 1; t_arranca = 0; puesta = n; activa = 1;
    /* empieza a sonar en musica_poll cuando el lector tiene colchon: antes se esperaba aqui hasta 3 s y el menu se
       quedaba sin dibujar (pantalla de musica en blanco al cambiar de tema) */
    return 0;
}

static void empieza(void)
{
    /* 44,1 kHz como el original: SOUNDCD.IRX (0x1640..0x1650) pone el pitch 0xEB3 (44100 / 48000 x 0x1000) a las
       dos voces del flujo de musica; a 48 kHz sonaba un 8,8 % acelerada */
#ifdef PND
    if (adpcm == 3) snd_stream_start_ps2(hs, MUS_FREC); else
#endif
    if (adpcm) snd_stream_start_adpcm(hs, MUS_FREC, 1);   /* (MUS_FREC: 18000 en el disco de CD-R, con la musica remuestreada) */
    else snd_stream_start(hs, 44100, 1);
    snd_stream_volume(hs, volumen);
    arranca = 0; t_son = timer_us_gettime64();
}
void musica_para(void)
{
    DGM("para (activa %d)\n", DGT, activa);
    mutex_lock(&m_poll);
    orden++; cambio = 0;
    if (activa) { if (!arranca) snd_stream_stop(hs); activa = 0; arranca = 0; }
    mutex_unlock(&m_poll);
}
void musica_poll(void)
{
#ifdef DIAG_SND
    { uint64_t t = timer_us_gettime64(); if (activa && dg_poll && t - dg_poll > 100000) DGM("poll tras %u ms sin llamar (anillo %u KB)\n", DGT, (unsigned)((t - dg_poll) / 1000), (unsigned)((escrito - leido) >> 10));
      if (dg_lector) { DGM("el lector llamo %d veces por el bucle parado\n", DGT, dg_lector); dg_lector = 0; }
      dg_poll = t; if (dg_vacio) { DGM("anillo sin datos %d veces (anillo %u KB, leida %d)\n", DGT, dg_vacio, (unsigned)((escrito - leido) >> 10), leida); dg_vacio = 0; } }
#endif
    t_poll = timer_us_gettime64();
    if (!activa) return;
    mutex_lock(&m_poll);
    if (arranca) {                                              /* colchon antes de sonar (con tope si el GD falla) */
        if (escrito >= (adpcm ? 64u : 256u) * 1024 || ++t_arranca > 180) empieza();
    } else snd_stream_poll(hs);
    mutex_unlock(&m_poll);
}
void musica_pausa_lectura(int p) { pausa_lectura = p; }
/* 0x100210 del original: volumen del flujo de musica = nivel * 0x3fff (nivel = opcion de musica / 10; 1 = el maximo de
   la SPU2); en el AICA, nivel * 255 (volumen lineal) */
#ifndef PRUEBA_MEZCLA
#define PRUEBA_MEZCLA 0         /* prueba de la mezcla (sfx.c): bit 0 calla la musica */
#endif
void musica_nivel(float n)
{
    int v = (int)(n * 255.0f + 0.5f);
    if (PRUEBA_MEZCLA & 1) v = 0;
    v = v < 0 ? 0 : v > 255 ? 255 : v;
    if (v == volumen) return;
    DGM("nivel %d -> %d\n", DGT, volumen, v);
    volumen = v;
    mutex_lock(&m_poll); if (activa && !arranca) snd_stream_volume(hs, volumen); mutex_unlock(&m_poll);
}

/* Los niveles: MNIV_N + MNIV_PREV bytes del anillo (uno por muestra, los dos canales) en el punto que suena ahora, por el
   reloj desde que empezo; el flujo lleva entregados como mucho 64 KB de mas. El calculo, cada MNIV_CADA llamadas (un
   cuarto de ms del SH4: musica_niv.h) */
#define MNIV_CADA 2
int musica_niveles(float *v, int n)
{
    static float g[MNIV_BANDAS]; static int c; static uint8_t t[MNIV_N + MNIV_PREV]; int k, ok = 0;
    if (activa && !arranca && adpcm == 1 && volumen) {
        uint32_t l = leido, p = (uint32_t)((timer_us_gettime64() - t_son) * MUS_FREC / 1000000), i;
        if (l > sizeof t) {
            if ((int32_t)(l - p) > 65536) p = l - 65536;        /* fuera de lo entregado (paradas, cargas): lo mas cercano */
            if ((int32_t)(l - p) < (int32_t)sizeof t) p = l - sizeof t;
            if (!(c++ % MNIV_CADA)) {
                for (i = 0; i < sizeof t; i++) t[i] = anillo[(p + i) % ANILLO];
                mniv_calcula(t, g);
            }
            ok = 1;
        }
    }
    for (k = 0; k < n; k++) v[k] = ok ? g[k * MNIV_BANDAS / n] : 0;
    return ok;
}

/* el tema de mas del selector (musica.h) */
int musica_pista_tema(int k) { return k == MUSICA_TEMA_EXTRA ? MUSICA_PISTA_EXTRA : k; }
int musica_avance_tema(int k) { return k == MUSICA_TEMA_EXTRA ? MUSICA_AVANCE_EXTRA : 0x21 + k; }
int musica_tema_pista(int n) { return n == MUSICA_PISTA_EXTRA ? MUSICA_TEMA_EXTRA : n; }
