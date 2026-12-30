/* The PS2 disc's two films (MV.PS2: ts60.pss and attr60.pss, those of 60 Hz), played from the disc's image as they are:
   a thread takes the pictures and the sound out of the file (an MPEG program stream), decodes the pictures ahead
   (mpeg2.h) and leaves them in the core's YUV422, in rows. comun/video.c shows them. */
#define _FILE_OFFSET_BITS 64
#include <malloc.h>
#include <pthread.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>
#include "mpeg2.h"
#include "film.h"

#define SLOTS 8
#define ES (1u << 20)
#define PCM (1u << 19)                  /* 2.7 s */
static const uint8_t *map, *film; static size_t map_n, film_n, at_v, at_a;
static uint8_t *es, *pcm; static uint32_t es_a, es_b; static volatile uint32_t pcm_wr, pcm_rd; static uint32_t pcm_skip;
static m2_t dec; static m2_frame_t *pic[3]; static int have_ref;
static struct { int no; uint16_t *px; } slot[SLOTS]; static volatile unsigned wr, rd; static volatile int stop, over, wanted;
static pthread_t th; static double ms_dec, ms_worst; static int n_dec, n_skip, n_bad;

static double now_ms(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1e3 + t.tv_nsec / 1e6; }

/* the next packet of a stream (0xE0 the pictures, 0xBD the sound) from *at on; 0: no more */
static uint32_t packet(size_t *at, int id, const uint8_t **p)
{
    while (*at + 16 < film_n) {
        const uint8_t *const d = film + *at; uint32_t n, h;
        if (d[0] || d[1] || d[2] != 1) { ++*at; continue; }
        if (d[3] == 0xb9) break;
        if (d[3] == 0xba) { *at += 14 + (d[13] & 7); continue; }
        n = (uint32_t)(d[4] << 8 | d[5]); if (*at + 6 + n > film_n) break;
        *at += 6 + n; if (d[3] != id) continue;
        h = 9u + d[8]; *p = d + h; return 6 + n - h;
    }
    *at = film_n; return 0;
}
static void sound(void)                                         /* as much as fits: 512 bytes of the left side, 512 of the right */
{
    const uint8_t *p; uint32_t n, k;
    while (at_a < film_n && PCM - (pcm_wr - pcm_rd) >= 8192) {
        if ((n = packet(&at_a, 0xbd, &p)) <= 4) continue;
        p += 4; n -= 4;                                         /* ff a0 00 00; before the first sample, SShd and SSbd */
        k = n < pcm_skip ? n : pcm_skip; p += k; n -= k; pcm_skip -= k;
        for (; n; p += k, n -= k, pcm_wr += k) { const uint32_t o = pcm_wr % PCM; k = n < PCM - o ? n : PCM - o; memcpy(pcm + o, p, k); }
    }
}
const void *film_pcm(int h, int bytes, int *got)                /* for the port's stream: left and right by turns */
{
    static int16_t out[8192]; uint32_t n = pcm_wr - pcm_rd, k, i; (void)h;
    if (n > (uint32_t)bytes) n = (uint32_t)bytes;
    if (n > sizeof out) n = sizeof out;
    n &= ~1023u; __sync_synchronize();
    for (k = 0; k < n; k += 1024) {
        const uint8_t *const s = pcm + (pcm_rd + k) % PCM; int16_t *const d = out + k / 2;
        for (i = 0; i < 256; i++) memcpy(d + 2 * i, s + 2 * i, 2), memcpy(d + 2 * i + 1, s + 512 + 2 * i, 2);
    }
    pcm_rd += n; *got = (int)n; return out;
}

/* the light's 16..235 to the whole range, the colours to the core's own sums (its red is y + 1.375 v, its blue y + 1.71875 u) */
static void rows(const m2_frame_t *f, uint16_t *to)
{
    int y, x;
    for (y = 0; y < M2_H; y++, to += M2_W) {
        const int c = y >> 1, o = y & 1 ? (c < M2_H / 2 - 1 ? c + 1 : c) : (c ? c - 1 : 0);
        const uint8_t *const l = f->y[y], *const u = f->c[0][c], *const u2 = f->c[0][o], *const v = f->c[1][c], *const v2 = f->c[1][o];
#ifdef __ARM_NEON
        const uint8x16_t low = vdupq_n_u8(16); const uint8x8_t three = vdup_n_u8(3), gain = vdup_n_u8(42); const int16x8_t mid = vdupq_n_s16(512);
        for (x = 0; x < M2_W / 2; x += 8) {
            const uint8x16_t a = vqsubq_u8(vld1q_u8(l + 2 * x), low);
            const uint8x16_t b = vqaddq_u8(a, vcombine_u8(vrshrn_n_u16(vmull_u8(vget_low_u8(a), gain), 8), vrshrn_n_u16(vmull_u8(vget_high_u8(a), gain), 8)));
            const int16x8_t p = vsubq_s16(vreinterpretq_s16_u16(vaddw_u8(vmull_u8(vld1_u8(u + x), three), vld1_u8(u2 + x))), mid);     /* four times the colour */
            const int16x8_t q = vsubq_s16(vreinterpretq_s16_u16(vaddw_u8(vmull_u8(vld1_u8(v + x), three), vld1_u8(v2 + x))), mid);
            const uint8x8_t pu = vadd_u8(vreinterpret_u8_s8(vqmovn_s16(vqrdmulhq_n_s16(p, 9617))), vdup_n_u8(128)), pv = vadd_u8(vreinterpret_u8_s8(vqmovn_s16(vqrdmulhq_n_s16(q, 9509))), vdup_n_u8(128));
            const uint8x8x2_t uv = vzip_u8(pu, pv); uint8x16x2_t r; r.val[0] = vcombine_u8(uv.val[0], uv.val[1]); r.val[1] = b;
            vst2q_u8((uint8_t *)(to + 2 * x), r);
        }
#else
        for (x = 0; x < M2_W; x++) {
            const int a = l[x] < 16 ? 0 : l[x] - 16, b = a + ((a * 42 + 128) >> 8), s = x & 1 ? 3 * v[x >> 1] + v2[x >> 1] - 512 : 3 * u[x >> 1] + u2[x >> 1] - 512; int k = (s * (x & 1 ? 9509 : 9617) + 16384) >> 15;
            k = k < -128 ? 0 : k > 127 ? 255 : k + 128; to[x] = (uint16_t)((b > 255 ? 255 : b) << 8 | k);
        }
#endif
    }
}
static int show(const m2_frame_t *f, int no)
{
    while (!stop && wr - rd >= SLOTS) { sound(); usleep(4000); }
    if (stop) return 0;
    if (no < wanted) { n_skip++; return 1; }                    /* its time has gone */
    rows(f, slot[wr % SLOTS].px); slot[wr % SLOTS].no = no; __sync_synchronize(); wr++; return 1;
}
static void *run(void *arg)
{
    uint32_t s = 0; int seen = 0, no = 0; const uint8_t *p; cpu_set_t c;
    (void)arg; CPU_ZERO(&c); CPU_SET(0, &c); CPU_SET(1, &c); pthread_setaffinity_np(pthread_self(), sizeof c, &c);
    while (!stop) {
        uint32_t n, k; int kind, last = 0; double t;
        for (;;) {                                              /* es_a..s: a picture whole, with the headers before it */
            for (; s + 4 <= es_b; s++) if (!es[s] && !es[s + 1] && es[s + 2] == 1) { k = es[s + 3]; if (seen && (!k || k >= 0xb3)) break; if (k >= 1 && k < 0xb0) seen = 1; }
            if (s + 4 <= es_b) break;
            if (!(n = packet(&at_v, 0xe0, &p))) { s = es_b; last = 1; break; }
            if (es_b + n > ES) { memmove(es, es + es_a, es_b - es_a); es_b -= es_a; s -= es_a; es_a = 0; if (es_b + n > ES) { last = 1; break; } }
            memcpy(es + es_b, p, n); es_b += n;
        }
        sound(); seen = 0; kind = s > es_a ? m2_kind(es + es_a, s - es_a) : -1;
        if (kind == 2 && (no < wanted || have_ref < 2)) n_skip++, no++;
        else if (kind >= 0) {
            if (kind < 2) {                                     /* the reference before this one is due now */
                m2_frame_t *const x = dec.ref[0];
                if (have_ref && !show(dec.ref[1], no++)) break;
                dec.ref[0] = dec.ref[1]; dec.ref[1] = x; dec.out = x; if (have_ref < 2) have_ref++;
            } else dec.out = pic[2];
            t = now_ms(); if (!m2_picture(&dec, es + es_a, s - es_a)) n_bad++;
            t = now_ms() - t; ms_dec += t; n_dec++; if (t > ms_worst) ms_worst = t;
            if (kind == 2 && !show(pic[2], no++)) break;
        }
        es_a = s;
        if (last) { if (have_ref) show(dec.ref[1], no); break; }
    }
    over = 1;
    while (!stop && at_a < film_n) { sound(); usleep(20000); }
    return NULL;
}

int film_open(int fd, long long at, unsigned n)
{
    const long long page = sysconf(_SC_PAGESIZE), from = at & ~(page - 1); int i;
    map_n = (size_t)(at - from) + n; map = mmap(NULL, map_n, PROT_READ, MAP_SHARED, fd, (off_t)from);
    if (map == MAP_FAILED) { map = NULL; return 0; }
    film = map + (at - from); film_n = n; madvise((void *)map, map_n, MADV_SEQUENTIAL); madvise((void *)map, map_n < 4 << 20 ? map_n : 4 << 20, MADV_WILLNEED);
    at_v = at_a = 0; es_a = es_b = 0; pcm_wr = pcm_rd = 0; pcm_skip = 40; wr = rd = 0; stop = over = wanted = have_ref = 0; ms_dec = ms_worst = 0; n_dec = n_skip = n_bad = 0;
    memset(&dec, 0, sizeof dec); es = malloc(ES + 16); pcm = malloc(PCM);
    for (i = 0; i < 3; i++) pic[i] = calloc(1, sizeof *pic[i]);
    for (i = 0; i < SLOTS; i++) slot[i].px = memalign(32, FILM_BYTES);
    for (i = 0; i < SLOTS; i++) if (!slot[i].px) stop = 1;
    if (stop || film[0] || film[1] || film[2] != 1 || film[3] != 0xba || !es || !pcm || !pic[0] || !pic[1] || !pic[2]) { stop = 2; film_close(); return 0; }
    dec.ref[0] = pic[0]; dec.ref[1] = pic[1];
    if (pthread_create(&th, NULL, run, NULL)) { stop = 2; film_close(); return 0; }
    return 1;
}
int film_ready(void) { return over ? SLOTS : (int)(wr - rd); }
int film_end(void) { return over && wr == rd; }
/* the picture of the time f, or the last one before it, if it is another than the one before; the place is its own until film_done */
const void *film_picture(int f, int *no)
{
    wanted = f;
    while (wr - rd > 1 && slot[(rd + 1) % SLOTS].no <= f) rd++;
    if (wr == rd || slot[rd % SLOTS].no > f) return NULL;
    __sync_synchronize(); *no = slot[rd % SLOTS].no; return slot[rd % SLOTS].px;
}
void film_done(void) { __sync_synchronize(); rd++; }
void film_close(void)
{
    int i;
    if (stop != 2 && map) { stop = 1; pthread_join(th, NULL); printf("FILM: %d pictures decoded, %.1f ms each, the worst %.1f; %d left out, %d bad\n", n_dec, n_dec ? ms_dec / n_dec : 0, ms_worst, n_skip, n_bad); fflush(stdout); }
    if (map) munmap((void *)map, map_n);
    map = NULL; free(es); free(pcm); es = pcm = NULL;
    for (i = 0; i < 3; i++) free(pic[i]), pic[i] = NULL;
    for (i = 0; i < SLOTS; i++) free(slot[i].px), slot[i].px = NULL;
}
