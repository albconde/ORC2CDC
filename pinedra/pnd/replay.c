/* replay DUMP... (tests): frames saved by PND_DUMP drawn again alone, whole and with parts left out, and the core's time */
#include <kos.h>
#include "vr2.h"
#include "host.h"
#include "dev.h"
#include "ta.h"
pnd_dev *pnd_vr2_dev(void);

#define REGS ((volatile uint32_t *)0xA05F8000u)
enum { FULL, NO_OP, NO_OM, NO_TR, NO_TM, NO_PT, TEX8, OUT, NOMIP, OPAQUE_TR, POINT, DADJ, SORTED, SORT_REV, PT_LAST, CULL4, CULL2, CULL1, TRIM, TRIM_CULL, NM8, M8, PT8, CULL_NEG, CULL_POS, N_MODES };
static const char *name[N_MODES] = { "whole", "no opaque", "no opaque volumes", "no translucent", "no translucent volumes",
    "no punch-through", "textures 8x8", "all off screen", "mipmaps off", "translucent without blending", "nearest texel", "mipmaps one level sooner", "opaque near to far",
    "opaque far to near", "opaque sorted, nearest texel",
    "core drops under 1/8 pixel", "core drops under 1/4 pixel", "core drops under 1/2 pixel", "strips trimmed of what covers no pixel",
    "trimmed, core drops under 1/4", "8x8 where there are no mipmaps", "8x8 where there are mipmaps", "8x8 in the punch-through",
    "opaque and punch-through cull 2", "opaque and punch-through cull 3" };

static int size_of(uint32_t pcw)        /* a vertex's bytes after this header */
{
    const int list = pcw >> 24 & 7, col = pcw >> 4 & 3, tex = pcw >> 3 & 1, vol = pcw >> 6 & 1;
    if (list == 1 || list == 3 || pcw >> 29 == 5)
        return 64;
    return tex && (col == 1 || vol) ? 64 : 32;
}

static uint32_t *copy(uint32_t *o, const uint32_t *s, const uint32_t *e, int mode, unsigned *cnt)
{
    int list = -1, vs = 32, skip = 0, cull_this = 0;
    while (s < e) {
        uint32_t t = s[0] >> 29, n = 8;
        if (t == 0) {                   /* a list's end: kept, so the core meets every list it was told of */
            memcpy(o, s, 32), o += 8, s += 8, list = -1;
            continue;
        }
        if (t == 4 || t == 5) {
            if (list < 0)
                list = s[0] >> 24 & 7;
            uint32_t h = (s[0] & ~0x07000000u) | list << 24;
            vs = size_of(h);
            n = (h >> 4 & 3) == 2 && (h >> 3 & 1) && (h >> 2 & 1) && t == 4 && list != 1 && list != 3 ? 16 : 8;
            cull_this = 0;
            skip = (mode == NO_OP && list == 0) || (mode == NO_OM && list == 1) || (mode == NO_TR && list == 2)
                || (mode == NO_TM && list == 3) || (mode == NO_PT && list == 4);
            if (list != 1 && list != 3) {       /* REPLAY_DROP / REPLAY_SOLO: textures (hex, comma separated, ffffff untextured) */
                char tx[16];
                snprintf(tx, sizeof tx, "%06x", h >> 3 & 1 ? s[3] & 0x1FFFFF : 0xFFFFFF);
                const char *d = getenv("REPLAY_DROP"), *o1 = getenv("REPLAY_SOLO");
                if (d && strstr(d, tx)) skip = 1;
                if (o1 && !strstr(o1, tx)) skip = 1;
                unsigned lo, hi, t = h >> 3 & 1 ? s[3] & 0x1FFFFF : 0xFFFFFF;
                if (getenv("REPLAY_RANGE") && sscanf(getenv("REPLAY_RANGE"), "%x,%x", &lo, &hi) == 2 && (t < lo || t >= hi)) skip = 1;
                if (getenv("REPLAY_CULLTEX") && strstr(getenv("REPLAY_CULLTEX"), tx)) cull_this = 1;
            }
        } else if (t == 7)
            n = vs / 4;
        cnt[list < 0 ? 5 : list] += t == 7;
        if (!skip) {
            memcpy(o, s, n * 4);
            if (t == 4 || t == 5) {
                if (mode == TEX8 && list != 1 && list != 3) o[2] &= ~0x3Fu;
                if ((mode >= CULL4 && mode <= CULL1) || mode == TRIM_CULL) o[1] = (o[1] & ~0x18000000u) | 0x08000000u;
                if (list != 1 && list != 3 && ((mode == NM8 && !(o[3] >> 31)) || (mode == M8 && o[3] >> 31) || (mode == PT8 && list == 4))) o[2] &= ~0x3Fu;
                if (mode == NOMIP) o[3] &= ~0x80000000u;
                if (mode == POINT || mode == PT_LAST) o[2] &= ~0x6000u;
                if (mode == DADJ && list != 1 && list != 3) o[2] = (o[2] & ~0xF00u) | 0x800u;
                if ((mode == CULL_NEG || mode == CULL_POS) && (list == 0 || list == 4)) o[1] = (o[1] & ~0x18000000u) | (mode == CULL_NEG ? 2u : 3u) << 27;
                if (cull_this) o[1] = (o[1] & ~0x18000000u) | 2u << 27;
                if (mode == OPAQUE_TR && list == 2) o[2] = (o[2] & 0x00FFFFFFu) | 0x20000000u;
            } else if (t == 7 && mode == OUT && list != 1 && list != 3) {
                ((float *)o)[1] += 5000;
                if (vs == 64) ((float *)o)[4] += 5000, ((float *)o)[7] += 5000, ((float *)o)[10] += 5000;
            }
            o += n;
        }
        s += n;
    }
    return o;
}

/* the opaque list's strips by their nearest vertex, each with its header */
struct strip { const uint32_t *h, *v; uint32_t n; float w; };
static int by_w(const void *a, const void *b)
{
    float x = ((const struct strip *)a)->w, y = ((const struct strip *)b)->w;
    return x < y ? 1 : x > y ? -1 : 0;
}
static uint32_t sort_op(uint32_t *ta, uint32_t words, int rev)
{
    static struct strip st[65536];
    static uint32_t tmp[1 << 20];
    uint32_t *s = ta, *e = ta + words, *o = tmp;
    unsigned k = 0;
    if (s[0] >> 29 != 4 || (s[0] >> 24 & 7) != 0)
        return words;
    const uint32_t *h = s, *v = 0;
    float w = 0;
    for (; s < e && s[0] >> 29; s += 8) {
        if (s[0] >> 29 == 4) { h = s; continue; }
        if (!v) v = s, w = 0;
        if (((float *)s)[3] > w) w = ((float *)s)[3];
        if (s[0] & 0x10000000u)
            st[k++] = (struct strip){ h, v, s + 8 - v, rev ? -w : w }, v = 0;
    }
    qsort(st, k, sizeof *st, by_w);
    h = 0;
    for (unsigned i = 0; i < k; i++) {
        if (st[i].h != h) memcpy(o, h = st[i].h, 32), o += 8;
        memcpy(o, st[i].v, st[i].n * 4), o += st[i].n;
    }
    const uint32_t rest = e - s;
    printf("  (%u opaque strips)\n", k);
    memcpy(o, s, rest * 4), o += rest;
    memcpy(ta, tmp, (o - tmp) * 4);
    return o - tmp;
}

/* no pixel's centre in the triangle's box: nothing to draw */
static int empty(const float *a, const float *b, const float *c)
{
    for (int k = 1; k < 3; k++) {
        float lo = fminf(a[k], fminf(b[k], c[k])), hi = fmaxf(a[k], fmaxf(b[k], c[k]));
        if (ceilf(lo - .5f) > hi - .5f || hi < 0 || lo > (k == 1 ? 640 : 480))
            return 1;
    }
    return 0;
}
static uint32_t trim(uint32_t *ta, uint32_t words)
{
    uint32_t *s = ta, *e = ta + words, *o = ta;
    int list = -1, vs = 8;
    unsigned all = 0, kept = 0;
    const int gap = getenv("REPLAY_GAP") ? atoi(getenv("REPLAY_GAP")) : 1;     /* empty triangles kept inside a strip */
    while (s < e) {
        uint32_t t = s[0] >> 29;
        if (t == 0) list = -1;
        if (t == 4 || t == 5) {
            if (list < 0) list = s[0] >> 24 & 7;
            vs = size_of((s[0] & ~0x07000000u) | list << 24) / 4;
        }
        if (t != 7) { memmove(o, s, 32), o += 8, s += 8; continue; }
        uint32_t n = 1;
        while (!(s[(n - 1) * vs] & 0x10000000u)) n++;
        uint32_t *next = s + n * vs;
        if (vs == 16) { memmove(o, s, n * 64), o += n * 16, s = next; continue; }
        all += n - 2;
        for (uint32_t i = 0; i + 2 < n; ) {
            #define V(j) ((float *)(s + (j) * 8))
            if (empty(V(i), V(i + 1), V(i + 2))) { i++; continue; }
            uint32_t j = i + 1, last = i;
            for (; j + 2 < n && (int)(j - last) <= gap + 1; j++)
                if (!empty(V(j), V(j + 1), V(j + 2))) last = j;
            uint32_t m = last + 3 - i;
            kept += m - 2;
            memmove(o, s + i * 8, m * 32);
            for (uint32_t q = 0; q < m; q++) o[q * 8] &= ~0x10000000u;
            o[(m - 1) * 8] |= 0x10000000u;
            o += m * 8;
            i = last + 1;
        }
        s = next;
    }
    printf("  (triangles %u, kept %u)\n", all, kept);
    return o - ta;
}

/* REPLAY_FILTER=1: the frame through ta_filter as it goes to the core, with less left out and with more: the processor's
   time, the core's, and the pixels that differ */
extern uint32_t ta_ring;
extern int use_occ, use_trim, use_plain;
void pnd_vr2_picture(uint32_t *px);
static void warm(const uint32_t *ta, uint32_t len, uint32_t *to)        /* until the texture copies are made */
{
    uint32_t *in = malloc(len + 64);
    void *end;
    for (int r = 0; r < 12; r++)
        memcpy(in, ta, len), ta_frame(to), ta_filter(in, in + len / 4, &end), usleep(r < 8 ? 60000 : 1000);
    free(in);
}
static void filtered(const uint32_t *ta, uint32_t len)
{
    static const struct { const char *name; int trim, occ, plain; } way[] = { { "all of it", 0, 0 }, { "none without pixels", 1, 0 },
        { "none bare", 1, 1000000 }, { "none hidden, 200 px", 1, 200 }, { "none hidden, 12 px", 1, 12 },
        { "plain copies too", 1, 200, 1 } };
    static uint32_t first[1280 * 720], px[1280 * 720];
    static int slot;
    uint32_t *in = malloc(len + 64), *to = malloc(2 * len + 65536), room;
    for (unsigned w = 0; w < sizeof way / sizeof *way; w++) {
        void *end = to;
        double best = 1e9, beat = 0, hot = 0;
        static volatile uint32_t sink;
        use_trim = way[w].trim, use_occ = way[w].occ, use_plain = way[w].plain;
        if (getenv("REPLAY_WAYS") && !strchr(getenv("REPLAY_WAYS"), '0' + w))
            continue;
        if (getenv("REPLAY_LOOP")) {    /* (that way's filter alone, for PND_PROF) */
            if (atoi(getenv("REPLAY_LOOP")) != (int)w)
                continue;
            pnd_vr2_list_init(2);
            for (int r = 0; r < 400; r++)
                memcpy(in, ta, len), ta_frame(to), ta_filter(in, in + len / 4, &end);
            pnd_vr2_render(2, 0);
            continue;
        }
        warm(ta, len, to);
        for (int r = 0; r < 44; r++) {
            if (r == 4) beat = timer_us_gettime64() / 1000.0;
            slot = slot == 6 ? 2 : slot + 2;
            while (pnd_vr2_pending() > 1)
                pnd_vr2_tick();
            pnd_vr2_list_init(slot);
            if (r < 4) {
                memcpy(in, ta, len);            /* (it is changed on the way) */
                const uint64_t t = timer_us_gettime64();
                ta_frame(to);
                const uint32_t *rest = in;
                double ms = 0;
                if (r < 3)
                    rest = ta_filter(in, in + len / 4, &end), ms = (timer_us_gettime64() - t) / 1000.0;
                else {                          /* a piece at a time, in the cache already */
                    for (uint32_t at = 8192; rest < in + len / 4; at += 8192) {
                        const uint32_t *e = at < len / 4 ? in + at : in + len / 4;
                        for (const uint32_t *q = rest; q < e; q += 8) sink += *q;
                        for (uint32_t q = 0; q < 32768; q += 32) sink += *((volatile char *)end + q);
                        const uint64_t t1 = timer_us_gettime64();
                        const uint32_t *was = rest;
                        rest = ta_filter(rest, e, &end);
                        ms += (timer_us_gettime64() - t1) / 1000.0;
                        if (rest == was && at >= len / 4) break;
                    }
                    hot = ms, ms = 1e9;
                }
                best = ms < best ? ms : best;
                if (rest != in + len / 4) printf("  %d words left\n", (int)(in + len / 4 - rest));
            }
            const uint32_t n = (char *)end - (char *)to;
            char *at = (char *)pnd_vr2_ta_next(&room);
            for (uint32_t k = 0; k < n; k += 16384) {
                const uint32_t c = n - k < 16384 ? n - k : 16384;
                memcpy(at + k, (char *)to + k, c);
                pnd_vr2_ta_commit(c);
            }
            pnd_vr2_render(slot, 0);
        }
        while (pnd_vr2_pending() > 0)
            pnd_vr2_tick();
        beat = (timer_us_gettime64() / 1000.0 - beat) / 40;
        pnd_vr2_picture(w ? px : first);
        unsigned bad = 0, x = 0, y = 0;
        for (unsigned i = 0; w && i < pnd_w * pnd_h; i++)
            if (px[i] != first[i] && !bad++) x = i % pnd_w, y = i / pnd_w;
        int most = 0;
        for (unsigned i = 0; w && i < pnd_w * pnd_h; i++)
            for (int c = 0; c < 24; c += 8) {
                const int d = abs((int)(px[i] >> c & 255) - (int)(first[i] >> c & 255));
                most = d > most ? d : most;
            }
        if (bad || !w) {                /* (to look at) */
            char name[64];
            snprintf(name, sizeof name, "/tmp/way%u.raw", w);
            FILE *f = fopen(name, "wb");
            fwrite(w ? px : first, 4, pnd_w * pnd_h, f), fclose(f);
        }
        printf("  %-24s %4u KB, filter %5.2f ms (%5.2f in the cache), core %6.2f ms a frame, pixels changed %u by %d", way[w].name, (unsigned)((char *)end - (char *)to) >> 10, best, hot, beat, bad, most);
        printf(bad ? " (%u,%u)\n" : "\n", x, y);
        ta_stats(4);
    }
    free(in), free(to);
}

/* REPLAY_TEX=1: what each texture of the frame costs: the time without it, its vertices, and the pixels its triangles cover on the screen */
static double in_a_row(const uint32_t *out, uint32_t n)
{
    static int slot;
    uint32_t room;
    for (int r = 0; r < 4; r++) {
        slot = slot == 6 ? 2 : slot + 2;
        while (pnd_vr2_pending() > 1)
            pnd_vr2_tick();
        pnd_vr2_list_init(slot);
        char *to = (char *)pnd_vr2_ta_next(&room);
        for (uint32_t k = 0; k < n; k += 16384) {
            const uint32_t c = n - k < 16384 ? n - k : 16384;
            memcpy(to + k, (const char *)out + k, c), pnd_vr2_ta_commit(c);
        }
        pnd_vr2_render(slot, 0);
    }
    while (pnd_vr2_pending() > 0)
        pnd_vr2_tick();
    uint32_t done, clk;
    dev_status(pnd_vr2_dev(), &done, &clk);
    return clk / 133333.0;              /* (the core's own clock: the time between frames is never under the screen's 16.7 ms) */
}
static float inside(const float *a, const float *b, const float *c)
{
    float p[2][10][2]; int n = 3, q = 0; const float *v[3] = { a, b, c };
    for (int i = 0; i < 3; i++) p[0][i][0] = v[i][1], p[0][i][1] = v[i][2];
    for (int e = 0; e < 4; e++, q ^= 1) {
        const float lim = e == 1 ? pnd_w : e == 3 ? pnd_h : 0, sg = e & 1 ? -1 : 1; int m = 0; const int x = e >> 1;
        for (int i = 0; i < n; i++) {
            const float *s = p[q][i], *t = p[q][(i + 1) % n], ds = sg * (s[x] - lim), dt = sg * (t[x] - lim);
            if (ds >= 0) p[!q][m][0] = s[0], p[!q][m++][1] = s[1];
            if ((ds >= 0) != (dt >= 0)) { const float k = ds / (ds - dt); p[!q][m][0] = s[0] + k * (t[0] - s[0]), p[!q][m++][1] = s[1] + k * (t[1] - s[1]); }
        }
        n = m;
    }
    float A = 0;
    for (int i = 0; i < n; i++) A += p[q][i][0] * p[q][(i + 1) % n][1] - p[q][(i + 1) % n][0] * p[q][i][1];
    return fabsf(A) / 2;
}
/* the punch-through list nearest first: runs 0 strip by strip, 1 the strips of a header together */
static uint32_t sort_pt(uint32_t *ta, uint32_t words, int runs)
{
    static struct strip st[65536];
    static uint32_t tmp[1 << 20];
    uint32_t *s = ta, *e = ta + words, *o = tmp;
    unsigned k = 0;
    while (s < e && !(s[0] >> 29 == 4 && (s[0] >> 24 & 7) == 4)) {     /* (the lists before it, to their ends) */
        const uint32_t h = s[0];
        s += h >> 29 == 4 && (h >> 4 & 3) == 2 && (h & 12) == 12 ? 16 : 8;
        if (h >> 29 == 4) {
            const int vs = size_of(h) / 4;
            while (s < e && s[0] >> 29) {
                if (s[0] >> 29 == 4) { s += 8; continue; }
                s += s[0] >> 29 == 7 ? vs : 8;
            }
        }
    }
    if (s >= e) return 0;
    memcpy(o, ta, (s - ta) * 4), o += s - ta;
    const uint32_t *h = s, *v = 0;
    float w = 0;
    for (; s < e && s[0] >> 29; s += 8) {
        if (s[0] >> 29 == 4) {
            if (runs && v) st[k++] = (struct strip){ h, v, s - v, w }, v = 0;
            h = s; continue;
        }
        if (!v) v = s, w = 0;
        if (((float *)s)[3] > w) w = ((float *)s)[3];
        if (!runs && s[0] & 0x10000000u)
            st[k++] = (struct strip){ h, v, s + 8 - v, w }, v = 0;
    }
    if (runs && v) st[k++] = (struct strip){ h, v, s - v, w };
    qsort(st, k, sizeof *st, by_w);
    h = 0;
    unsigned heads = 0;
    for (unsigned i = 0; i < k; i++) {
        if (st[i].h != h) memcpy(o, h = st[i].h, 32), o += 8, heads++;
        memcpy(o, st[i].v, st[i].n * 4), o += st[i].n;
    }
    memcpy(o, s, (e - s) * 4), o += e - s;
    printf("  (%u pieces, %u headers)\n", k, heads);
    memcpy(ta, tmp, (o - tmp) * 4);
    return o - tmp;
}
static void pt_orders(uint32_t *ta, uint32_t len, uint32_t *out)
{
    unsigned cnt[6] = { 0 };
    for (int r = 0; r < 4; r++) for (int m = 0; m < 3; m++) {
        uint32_t n = copy(out, ta, ta + len / 4, FULL, cnt) - out;
        if (m) n = sort_pt(out, n, m - 1);
        printf("ORDER %s %.2f ms\n", m ? m > 1 ? "headers near first" : "strips near first" : "as it is", in_a_row(out, n * 4));
    }
}

/* the opaque volumes: 1 a third shorter downwards (each side is two triangles: a b A, b B A), 2 as one volume (what the pieces cost), 3 both, 4 none */
static void om_costs(uint32_t *ta, uint32_t len, uint32_t *out)
{
    unsigned cnt[6] = { 0 };
    static const char *const say[] = { "as it is", "two thirds as long", "one volume", "one volume, two thirds", "none", "half as long" };
    for (int r = 0; r < 3; r++) for (int m = 0; m < 6; m++) {
        const uint32_t n = copy(out, ta, ta + len / 4, m == 4 ? NO_OM : FULL, cnt) - out;
        const float f = m == 5 ? .5f : .667f;
        int list = -1, vs = 8, tri = 0;
        uint32_t *last = 0;
        for (uint32_t *s = out; s < out + n && m != 4; ) {
            const uint32_t k = s[0] >> 29;
            if (k == 0) list = -1;
            if (k == 4 || k == 5) {
                if (list < 0) list = s[0] >> 24 & 7;
                vs = size_of((s[0] & ~0x07000000u) | list << 24) / 4;
                if (list == 1) {
                    if ((m == 2 || m == 3) && s[1] >> 29) { if (last) last[0] &= ~0x40u, last[1] &= 0x1FFFFFFFu; last = s; }
                }
            }
            if (k != 7) { s += (k == 4 && (s[0] >> 4 & 3) == 2 && (s[0] >> 3 & 1) && (s[0] >> 2 & 1)) ? 16 : 8; continue; }
            if (list == 1 && (m == 1 || m == 3 || m == 5)) {
                float *const v = (float *)s + 1;        /* the far corners towards the near ones: linear in x / z, y / z, 1 / z */
                static float A[3], B[3];
                #define NEAR(o, a, b) do { const float wa = 1 / (a)[2], wb = 1 / (b)[2], ww = wa + (wb - wa) * f; \
                    (o)[0] = ((a)[0] * wa + ((b)[0] * wb - (a)[0] * wa) * f) / ww, (o)[1] = ((a)[1] * wa + ((b)[1] * wb - (a)[1] * wa) * f) / ww, (o)[2] = 1 / ww; } while (0)
                if (!(tri++ & 1)) {
                    float *const nx = v + 16, *const w = ((uint32_t *)nx)[-1] >> 29 == 4 ? nx + 8 : nx;     /* (its other half, perhaps after a header) */
                    if (v[3] == w[0] && v[4] == w[1]) { NEAR(A, v, v + 6); NEAR(B, v + 3, w + 3); memcpy(v + 6, A, 12), memcpy(w + 3, B, 12), memcpy(w + 6, A, 12); }
                    else { NEAR(B, v, v + 6); NEAR(A, v + 3, w + 6); memcpy(v + 6, B, 12), memcpy(w, B, 12), memcpy(w + 6, A, 12); }      /* (b a B, B a A) */
                }
            }
            s += vs;
        }
        printf("SHADOW %s %.2f ms\n", say[m], in_a_row(out, n * 4));
    }
}

static void by_texture(uint32_t *ta, uint32_t len, uint32_t *out)
{
    static struct { uint32_t tex, list, n, h2, h3; float px; } t[1024];
    int nt = 0, list = -1, vs = 8, at = -1;
    unsigned cnt[6] = { 0 };
    for (uint32_t *s = ta, *e = ta + len / 4; s < e; ) {
        const uint32_t k = s[0] >> 29;
        if (k == 0) list = -1;
        if (k == 4 || k == 5) {
            if (list < 0) list = s[0] >> 24 & 7;
            const uint32_t h = (s[0] & ~0x07000000u) | list << 24, x = h >> 3 & 1 ? s[3] & 0x1FFFFF : 0xFFFFFF;
            vs = size_of(h) / 4;
            for (at = 0; at < nt && (t[at].tex != x || t[at].list != (uint32_t)list); at++) ;
            if (at == nt && nt < 1023) t[nt].tex = x, t[nt].list = list, t[nt].h2 = s[2], t[nt].h3 = s[3], nt++;
        }
        if (k != 7) { s += (k == 4 && (s[0] >> 4 & 3) == 2 && (s[0] >> 3 & 1) && (s[0] >> 2 & 1)) ? 16 : 8; continue; }
        uint32_t n = 1;
        while (!(s[(n - 1) * vs] & 0x10000000u)) n++;
        t[at].n += n - 2;
        if (list != 1 && list != 3) for (uint32_t i = 0; i + 2 < n; i++) t[at].px += inside((float *)(s + i * vs), (float *)(s + (i + 1) * vs), (float *)(s + (i + 2) * vs));
        s += n * vs;
    }
    unsetenv("REPLAY_DROP");
    const double all = in_a_row(out, (copy(out, ta, ta + len / 4, FULL, cnt) - out) * 4);
    printf("TEX all %.2f ms, %d textures\n", all, nt);
    for (int i = 0; i < nt; i++) {
        char x[16];
        if (t[i].list == 1 || t[i].list == 3 || (t[i].px < 6000 && t[i].n < 100)) continue;
        snprintf(x, sizeof x, "%06x", t[i].tex), setenv("REPLAY_DROP", x, 1);
        const double ms = in_a_row(out, (copy(out, ta, ta + len / 4, FULL, cnt) - out) * 4);
        printf("TEX %s list %u triangles %5u px %7.0f saves %5.2f ms (%08x %08x)\n", x, t[i].list, t[i].n, t[i].px, all - ms, t[i].h2, t[i].h3);
    }
    unsetenv("REPLAY_DROP");
}

int pnd_replay(int argc, char **argv)
{
    static int slot;
    for (int a = 2; a < argc; a++) {
        FILE *f = fopen(argv[a], "rb");
        uint32_t len = 0, regs[2048];
        if (!f || fread(&len, 4, 1, f) != 1 || fread(regs, 8192, 1, f) != 1)
            pnd_die(argv[a]);
        uint32_t *ta = malloc(len), *out = malloc(2 * len + 256);
        char *v = malloc(0x800000);
        fread(ta, len, 1, f), fread(v, 0x800000, 1, f);
        memcpy((void *)0xA4000000u, v, 0x800000);
        ta_loaded(v, 0, 0x800000);
        if (fread(v, 0x800000, 1, f) == 1 && ta_alt_mem()) {    /* (the texture copies, in dumps that have them: new ones go after) */
            memcpy(ta_alt_mem(), v, 0x800000);
            ta_ring = 0;
            for (uint32_t i = 0; i < len / 4; i += 8)
                if (ta[i] >> 29 == 4 && ta[i] & 8 && ta[i + 3] >> 20 & 1 && ((ta[i + 3] & 0xFFFFF) << 3) + 0x30000 > ta_ring)
                    ta_ring = ((ta[i + 3] & 0xFFFFF) << 3) + 0x30000;
            printf("  copies in the frame up to %06x\n", ta_ring);
        }
        fclose(f);
        for (int i = 0; i < 2048; i++)
            REGS[i] = regs[i];
        printf("%s: %u KB\n", argv[a], len >> 10);
        if (getenv("REPLAY_PRE")) {     /* the ways below on the frame as ta.c sends it */
            void *end;
            uint32_t *to = malloc(2 * len + 65536);
            warm(ta, len, to), ta_frame(to), ta_filter(ta, ta + len / 4, &end);
            free(ta), free(out);
            ta = to, len = (char *)end - (char *)to, out = malloc(2 * len + 256);
            char name[256];
            snprintf(name, sizeof name, "%s.pre", argv[a]);
            f = fopen(name, "wb"), fwrite(&len, 4, 1, f), fwrite(regs, 8192, 1, f), fwrite(ta, len, 1, f), fclose(f);
        }
        if (getenv("REPLAY_FILTER")) {
            filtered(ta, len);
            free(ta), free(out), free(v);
            continue;
        }
        if (getenv("REPLAY_TEX")) by_texture(ta, len, out);
        if (getenv("REPLAY_OM")) { om_costs(ta, len, out); continue; }
        if (getenv("REPLAY_PT")) { pt_orders(ta, len, out); continue; }
        for (int m = 0; m < N_MODES; m++) {
            if (getenv("REPLAY_ONLY") && atoi(getenv("REPLAY_ONLY")) != m)      /* (that one alone, its picture left on the screen) */
                continue;
            unsigned cnt[6] = { 0 };
            uint32_t n = (copy(out, ta, ta + len / 4, m, cnt) - out) * 4, room;
            if (m == SORTED || m == SORT_REV || m == PT_LAST) n = sort_op(out, n / 4, m == SORT_REV) * 4;
            if (m == TRIM || m == TRIM_CULL) n = trim(out, n / 4) * 4;
            *(volatile float *)&REGS[0x78 / 4] = m == CULL4 ? .25f : m == CULL2 || m == TRIM_CULL ? .5f : m == CULL1 ? 1 : *(float *)&regs[0x78 / 4];
            double ms = 0;
            uint32_t done, clk;
            double beat = 0;
            for (int r = 0; r < 16; r++) {      /* four alone, then one behind another */
                uint32_t k;
                if (r == 6) beat = timer_us_gettime64() / 1000.0;
                slot = slot == 6 ? 2 : slot + 2;
                while (pnd_vr2_pending() > (r < 4 ? 0 : 1))
                    pnd_vr2_tick();
                pnd_vr2_list_init(slot);
                char *to = (char *)pnd_vr2_ta_next(&room);
                uint64_t t0 = timer_us_gettime64();
                for (k = 0; k < n; k += 16384) {
                    const uint32_t c = n - k < 16384 ? n - k : 16384;
                    memcpy(to + k, (char *)out + k, c);
                    pnd_vr2_ta_commit(c);
                }
                pnd_vr2_render(slot, 0);
                while (r < 4 && pnd_vr2_pending() > 0)
                    pnd_vr2_tick();
                if (r < 4) ms = (timer_us_gettime64() - t0) / 1000.0;
            }
            beat = (timer_us_gettime64() / 1000.0 - beat) / 10;
            while (pnd_vr2_pending() > 0)
                pnd_vr2_tick();
            dev_status(pnd_vr2_dev(), &done, &clk);
            if (!m)
                printf("  vertices: opaque %u, its volumes %u, translucent %u, its volumes %u, punch-through %u\n", cnt[0], cnt[1], cnt[2], cnt[3], cnt[4]);
            printf("  %-30s %5u KB  drawing %6.2f, alone %6.2f, in a row %6.2f ms a frame\n", name[m], n >> 10, clk / 133333.0, ms, beat);
        }
        free(ta), free(out), free(v);
    }
    return 0;
}
