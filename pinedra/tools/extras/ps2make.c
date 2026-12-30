/* ps2make.c   ps2make PS2.iso FOLDER [en|fr|de|it|es [TRACK]]: what the player's own PS2 disc (SLES-53998) has and the converted one
   lacks, in the engine's format: EXTRAS.DAT, UVPLACES.DAT and CAMPCARS.DAT. The installer runs it on the MiSTer. It does what
   ps2_extras.py does on a PC and its files are the same, byte for byte: there is why each thing is as it is. A line for each
   thing done, 359; if it cannot, the last line says why and the status is 1, or 2 where there was no room or memory */
#include <fcntl.h>
#include <math.h>
#include <signal.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sched.h>
#include <sys/mman.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <sys/wait.h>
#include <unistd.h>
#pragma GCC optimize("fp-contract=off")
typedef uint8_t u8; typedef int16_t i16; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64; typedef int32_t i32;
#define NONE 0xffffffffu
#define PI 3.141592653589793
#define N_OF(a) (int)(sizeof(a) / sizeof *(a))

#ifndef PS2MAKE_DATA
#define PS2MAKE_DATA "tools/extras/"
#endif
__asm__(".section .rodata\n.balign 4\nmk_places: .incbin \"" PS2MAKE_DATA "places.bin\"\nmk_places_end:\n.balign 4\nmk_tuned: .incbin \"" PS2MAKE_DATA "TUNED.DAT\"\nmk_tuned_end:\n.balign 4\nmk_texts: .incbin \"" PS2MAKE_DATA "texts.bin\"\nmk_texts_end:\n.previous");
extern const u8 mk_places[], mk_places_end[], mk_tuned[], mk_tuned_end[], mk_texts[], mk_texts_end[];

static char making[512];                                        /* the file that is not whole yet */
static void stop(const char *f, ...)
{
    va_list a; va_start(a, f); if (making[0]) unlink(making);
    printf("ps2make: "); vprintf(f, a); printf("\n"); fflush(stdout); _exit(!strncmp(f, "no ", 3) || !strncmp(f, "cannot write", 12) ? 2 : 1);
}

/* ---- memory: all of a thing's goes at once */
typedef struct chunk { struct chunk *next; size_t n, used; } chunk;
static chunk *arena;
static void *get(size_t n)                                      /* (zeros) */
{
    n = (n + 15) & ~(size_t)15;
    if (!arena || arena->n - arena->used < n) {
        const size_t m = n > 1 << 20 ? n : 1 << 20; chunk *c = malloc(sizeof *c + 16 + m);
        if (!c) stop("no memory");
        c->next = arena; c->n = m; c->used = 0; arena = c;
    }
    void *p = (char *)(((uintptr_t)(arena + 1) + 15) & ~(uintptr_t)15) + arena->used; arena->used += n; return memset(p, 0, n);
}
static void *big(size_t n) { void *p = malloc(n ? n : 1); if (!p) stop("no memory"); return p; }
#define NEW(T, n) ((T *)get(sizeof(T) * (size_t)(n)))
#define LIST(T) struct { T *d; int n, cap; }
#define PUSH(l) (*({ if ((l).n == (l).cap) { void *q_ = get(sizeof *(l).d * (size_t)((l).cap = (l).cap ? 2 * (l).cap : 16)); if ((l).n) memcpy(q_, (l).d, sizeof *(l).d * (size_t)(l).n); (l).d = q_; } &(l).d[(l).n++]; }))
typedef struct { u8 *d; size_t n, cap; } buf;                   /* (malloc's: one of these is what a thing ends as) */
static void add(buf *b, const void *p, size_t n)
{
    if (!n) return;
    if (b->n + n > b->cap) { b->cap = b->n + n > 2 * b->cap ? b->n + n + 256 : 2 * b->cap; if (!(b->d = realloc(b->d, b->cap))) stop("no memory"); }
    if (p) memcpy(b->d + b->n, p, n); else memset(b->d + b->n, 0, n);
    b->n += n;
}
static void a32(buf *b, u32 v) { add(b, &v, 4); }
static void a16(buf *b, u32 v) { const u16 q = v; add(b, &q, 2); }
static void a8(buf *b, u32 v) { const u8 q = v; add(b, &q, 1); }
static void af(buf *b, double v) { const float q = v; add(b, &q, 4); }
static void pad(buf *b, size_t to) { add(b, NULL, -b->n & (to - 1)); }
static void join(buf *b, buf *c) { add(b, c->d, c->n); free(c->d); memset(c, 0, sizeof *c); }
static u32 r32(const void *p) { u32 v; memcpy(&v, p, 4); return v; }
static i32 s32(const void *p) { return (i32)r32(p); }
static u32 r16(const void *p) { u16 v; memcpy(&v, p, 2); return v; }
static int s16(const void *p) { int16_t v; memcpy(&v, p, 2); return v; }
static double rf(const void *p) { float v; memcpy(&v, p, 4); return v; }
static u64 mix(const void *p, size_t n)
{
    u64 h = 0x9e3779b97f4a7c15ull ^ n; const u8 *q = p; u64 w;
    for (; n >= 8; q += 8, n -= 8) memcpy(&w, q, 8), h = (h ^ w) * 0xff51afd7ed558ccdull, h ^= h >> 32;
    for (; n; n--) h = (h ^ *q++) * 0x100000001b3ull;
    return h ^ h >> 29;
}
static double fsum(const double *v, int n)                      /* Python's: the exact sum, rounded once */
{
    double p[40], x, y, t, hi = 0, lo = 0, yr; int i, j, k, m = 0;
    for (k = 0; k < n; k++) {
        for (x = v[k], i = j = 0; j < m; j++) {
            y = p[j]; if (fabs(x) < fabs(y)) t = x, x = y, y = t;
            hi = x + y; yr = hi - x; lo = y - yr; if (lo != 0) p[i++] = lo;
            x = hi;
        }
        m = i; if (x != 0) p[m++] = x;
        if (m > 38) stop("fsum");
    }
    if (!m) return 0;
    for (hi = p[--m], lo = 0; m > 0;) { x = hi; y = p[--m]; hi = x + y; yr = hi - x; lo = y - yr; if (lo != 0) break; }
    if (m > 0 && ((lo < 0 && p[m - 1] < 0) || (lo > 0 && p[m - 1] > 0))) { y = lo * 2; x = hi + y; yr = x - hi; if (y == yr) hi = x; }
    return hi;
}
#define SUM(...) ({ const double v_[] = { __VA_ARGS__ }; fsum(v_, N_OF(v_)); })
static double least(double a, double b) { return b < a ? b : a; }
static double most(double a, double b) { return b > a ? b : a; }

/* ---- zlib's format */
typedef struct { const u8 *p, *end; u64 bits; int n; } in_t;
static u32 bits(in_t *s, int n) { u32 v; while (s->n < n) s->bits |= (u64)(s->p < s->end ? *s->p : 0) << s->n, s->p++, s->n += 8; v = s->bits & ((1u << n) - 1); s->bits >>= n; s->n -= n; return v; }
typedef struct { u16 fast[1024], count[16], sym[320]; } huff;
static void huffman(huff *h, const u8 *len, int n)
{
    int at[16], i, k; u32 code = 0, next[16];
    memset(h, 0, sizeof *h); for (i = 0; i < n; i++) h->count[len[i]]++;
    h->count[0] = 0; for (at[1] = 0, next[1] = 0, i = 1; i < 15; i++) at[i + 1] = at[i] + h->count[i], code = (code + h->count[i]) << 1, next[i + 1] = code;
    for (i = 0; i < n; i++) if (len[i]) {
        const int l = len[i]; u32 c = next[l]++, r = 0; h->sym[at[l]++] = i;
        for (k = 0; k < l; k++) r |= (c >> k & 1) << (l - 1 - k);
        if (l <= 10) for (; r < 1024; r += 1u << l) h->fast[r] = l << 12 | i;
    }
}
static inline __attribute__((always_inline)) int symbol(in_t *s, const huff *h)
{
    int code = 0, first = 0, at = 0, l;
    if (s->n < 16 && s->end - s->p >= 4) { u32 w; memcpy(&w, s->p, 4); s->bits |= (u64)w << s->n; s->p += 4; s->n += 32; }
    while (s->n < 16) s->bits |= (u64)(s->p < s->end ? *s->p : 0) << s->n, s->p++, s->n += 8;
    if ((l = h->fast[s->bits & 1023])) { s->bits >>= l >> 12; s->n -= l >> 12; return l & 0xfff; }
    for (l = 1; l < 16; l++) {
        code |= s->bits & 1; s->bits >>= 1; s->n--;
        if (code - first < h->count[l]) return h->sym[at + code - first];
        at += h->count[l]; first = (first + h->count[l]) << 1; code <<= 1;
    }
    stop("bad data on the disc"); return 0;
}
static u8 *inflated(const u8 *d, size_t n, size_t *size)
{
    static const u16 LB[] = { 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258 }, DB[] = { 1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577 };
    static const u8 LE[] = { 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0 }, O[] = { 16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15 };
    in_t s = { d + 2, d + n, 0, 0 }; size_t at = 0, cap = n * 4 + 65536; u8 *out = big(cap); huff L, D; u8 len[320]; int last, kind, i, k;
    do {
        last = bits(&s, 1); kind = bits(&s, 2);
        if (kind == 3 || s.p > s.end + 16) stop("bad data on the disc");
        if (kind == 0) {
            u32 m; bits(&s, s.n & 7); m = bits(&s, 16); bits(&s, 16);
            if (at + m > cap) out = realloc(out, cap = 2 * cap + m);
            while (m--) out[at++] = bits(&s, 8);
            continue;
        }
        if (kind == 1) { memset(len, 8, 144); memset(len + 144, 9, 112); memset(len + 256, 7, 24); memset(len + 280, 8, 8); huffman(&L, len, 288); memset(len, 5, 30); huffman(&D, len, 30); }
        else {
            const int nl = bits(&s, 5) + 257, nd = bits(&s, 5) + 1, nc = bits(&s, 4) + 4;
            memset(len, 0, sizeof len); for (i = 0; i < nc; i++) len[O[i]] = bits(&s, 3);
            huffman(&L, len, 19); memset(len, 0, sizeof len);
            for (i = 0; i < nl + nd;) {
                const int c = symbol(&s, &L); int v = 0;
                if (c < 16) { len[i++] = c; continue; }
                if (c == 16) { v = i ? len[i - 1] : 0; k = 3 + bits(&s, 2); } else k = c == 17 ? 3 + bits(&s, 3) : 11 + bits(&s, 7);
                while (k-- && i < 320) len[i++] = v;
            }
            huffman(&D, len + nl, nd); { u8 l2[288]; memcpy(l2, len, nl); huffman(&L, l2, nl); }
        }
        for (;;) {
            int c = symbol(&s, &L); u32 m, far;
            if (at + 300 > cap && !(out = realloc(out, cap *= 2))) stop("no memory");
            if (c < 256) { out[at++] = c; continue; }
            if (c == 256) break;
            if ((c -= 257) > 28) stop("bad data on the disc");
            m = LB[c] + bits(&s, LE[c]); c = symbol(&s, &D); if (c > 29) stop("bad data on the disc");
            far = DB[c] + bits(&s, c < 2 ? 0 : c / 2 - 1); if (far > at) stop("bad data on the disc");
            for (; m; m--, at++) out[at] = out[at - far];
            if (s.p > s.end + 64) stop("bad data on the disc");
        }
    } while (!last);
    { const u8 *const q = s.p - s.n / 8; u32 x = 1, y = 0; size_t j = 0, m;      /* (its sum: a bad copy of the disc stops here) */
        if (q + 4 > s.end) stop("bad data on the disc");
        while (j < at) { for (m = at - j < 5552 ? at - j : 5552; m; m--) x += out[j++], y += x; x %= 65521; y %= 65521; }
        if (((u32)q[0] << 24 | q[1] << 16 | q[2] << 8 | q[3]) != (y << 16 | x)) stop("bad data on the disc"); }
    *size = at; return out;
}

/* ---- the disc: its packs, and the program */
typedef struct { u8 *d; size_t n; } data;                       /* (a few zeros after it) */
static int disc = -1; static struct { char name[32]; u64 at; u32 size; u8 *dir; u32 n; } files[64]; static int nfiles; static data elf;
static data at_disc(u64 o, size_t n) { data r = { get(n + 64), n }; if (n && pread(disc, r.d, n, (off_t)o) != (ssize_t)n) stop("the image is cut short"); return r; }
static int file(const char *name) { for (int i = 0; i < nfiles; i++) if (!strcmp(files[i].name, name)) return i; stop("not the European disc of OutRun 2006 Coast 2 Coast (SLES-53998)"); return 0; }
static u32 hash_of(const char *s) { u32 h = 0; for (int i = (int)strlen(s); i--;) h = h * 131 + (u8)(s[i] >= 'a' && s[i] <= 'z' ? s[i] - 32 : s[i]); return h; }
static data entry_h(const char *pack, u32 h)
{
    const int f = file(pack); u32 i; data r = { NULL, 0 }; u8 b[4];
    if (!files[f].dir) { if (pread(disc, b, 4, (off_t)files[f].at) != 4 || (files[f].n = r32(b)) > 1 << 20) stop("the image is cut short"); files[f].dir = big(16 * files[f].n); if (pread(disc, files[f].dir, 16 * files[f].n, (off_t)files[f].at + 16) != 16 * (ssize_t)files[f].n) stop("the image is cut short"); }
    for (i = files[f].n; i--;) if (r32(files[f].dir + 16 * i) == h) break;
    if (i == ~0u) return r;
    r = at_disc(files[f].at + r32(files[f].dir + 16 * i + 4), r32(files[f].dir + 16 * i + 12));
    while (r.n > 2 && r.d[0] == 0x78 && (r.d[1] == 1 || r.d[1] == 0x5e || r.d[1] == 0x9c || r.d[1] == 0xda)) { size_t n; u8 *p = inflated(r.d, r.n, &n); r.d = get(n + 64); r.n = n; memcpy(r.d, p, n); free(p); }
    return r;
}
static data entry(const char *pack, const char *f, ...) { char s[256]; va_list a; va_start(a, f); vsnprintf(s, sizeof s, f, a); va_end(a); return entry_h(pack, hash_of(s)); }
static data needed(data d, const char *what) { if (!d.d) stop("%s is not on the disc", what); return d; }
static data rest(data d, size_t n) { if (d.n < n) stop("bad data on the disc"); d.d += n; d.n -= n; return d; }
static const u8 *prog(u32 a) { a += 0x80 - 0x100000; if (a >= elf.n) stop("another version of the program"); return elf.d + a; }
static u32 u(u32 a) { return r32(prog(a)); }
static const char *text(u32 a) { return (const char *)prog(a); }
static void open_disc(const char *name)
{
    data d; size_t i, n;
    if ((disc = open(name, O_RDONLY | O_CLOEXEC)) < 0) stop("cannot open %s", name);
    if (lseek(disc, 0, SEEK_END) < 17 * 2048) stop("not a disc image");
    d = at_disc(16 * 2048, 2048); if (memcmp(d.d + 1, "CD001", 5)) stop("not a disc image");
    n = r32(d.d + 166); d = at_disc(r32(d.d + 158) * 2048ull, n);
    for (i = 0; i < n && nfiles < 64;) {
        const u8 *const e = d.d + i; int k;
        if (!e[0]) { i = (i / 2048 + 1) * 2048; continue; }
        for (k = 0; k < e[32] && k < 31 && e[33 + k] != ';'; k++) files[nfiles].name[k] = e[33 + k] >= 'a' && e[33 + k] <= 'z' ? e[33 + k] - 32 : e[33 + k];
        files[nfiles].at = r32(e + 2) * 2048ull; files[nfiles++].size = r32(e + 10); i += e[0];
    }
    i = file("SLES_539.98"); elf.n = files[i].size; elf.d = big(elf.n + 64); memset(elf.d + elf.n, 0, 64); if (pread(disc, elf.d, elf.n, (off_t)files[i].at) != (ssize_t)elf.n) stop("the image is cut short");
}

/* ---- what has been made */
typedef struct { char name[13]; u8 *d; size_t n; } item;
static item items[512]; static int nitems;
static void put(buf *b, const char *f, ...)
{
    va_list a; item *const t = items + nitems++; va_start(a, f); vsnprintf(t->name, sizeof t->name, f, a); va_end(a);
    t->d = realloc(b->d, b->n + 1); t->n = b->n; memset(b, 0, sizeof *b); printf("%s\n", t->name); fflush(stdout);
}

/* ---- textures: the GS's order of the pixels, and the PowerVR's */
static const u8 BT32[4][8] = { { 0, 1, 4, 5, 16, 17, 20, 21 }, { 2, 3, 6, 7, 18, 19, 22, 23 }, { 8, 9, 12, 13, 24, 25, 28, 29 }, { 10, 11, 14, 15, 26, 27, 30, 31 } };
static const u8 BT16[8][4] = { { 0, 2, 8, 10 }, { 1, 3, 9, 11 }, { 4, 6, 12, 14 }, { 5, 7, 13, 15 }, { 16, 18, 24, 26 }, { 17, 19, 25, 27 }, { 20, 22, 28, 30 }, { 21, 23, 29, 31 } };
static u32 at32(int x, int y, int bw) { return ((y >> 5) * bw + (x >> 6)) * 2048 + BT32[y >> 3 & 3][x >> 3 & 7] * 64 + (y >> 1 & 3) * 16 + (y & 1) * 2 + (x & 1) + (x >> 1 & 3) * 4; }
static u32 at16(int x, int y, int bw) { return ((y >> 6) * bw + (x >> 6)) * 4096 + BT16[y >> 3 & 7][x >> 4 & 3] * 128 + (y >> 1 & 3) * 32 + (y & 1) * 4 + (x & 1) * 2 + (x >> 1 & 3) * 8 + (x >> 3 & 1); }
static u32 at8(int x, int y, int bw) { const int c = (y >> 1 ^ y >> 2) & 1 ? x ^ 4 : x; return ((y >> 6) * (bw >> 1) + (x >> 7)) * 8192 + BT32[y >> 4 & 3][x >> 4 & 7] * 256 + (y >> 2 & 3) * 64 + (y >> 1 & 1) + (y & 1) * 8 + (c & 1) * 4 + (c >> 1 & 3) * 16 + (c >> 3 & 1) * 2; }
static u32 at4(int x, int y, int bw) { const int c = (y >> 1 ^ y >> 2) & 1 ? x ^ 4 : x; return ((y >> 7) * (bw >> 1) + (x >> 7)) * 16384 + BT16[y >> 4 & 7][x >> 5 & 3] * 512 + (y >> 2 & 3) * 128 + (y >> 1 & 1) + (y & 1) * 16 + (c & 1) * 8 + (c >> 1 & 3) * 32 + (c >> 3 & 3) * 2; }
static u32 spread_bits(u32 v) { u32 r = 0; for (int b = 0; b < 10; b++) r |= (v >> b & 1) << 2 * b; return r; }
static u32 twiddle(int x, int y, int s) { return (u32)(x / s + y / s) * s * s + (spread_bits(x % s) << 1) + spread_bits(y % s); }
static const u32 *order(int psm, int w, int h)                  /* [the PowerVR's place] = the place in the data */
{
    static struct { int psm, w, h; u32 *p; } O[128]; static int n; const int s = w < h ? w : h, wu = w / 2; int i, x, y, bw = (w + 63) / 64; u32 *p, *back = NULL;
    for (i = 0; i < n; i++) if (O[i].psm == psm && O[i].w == w && O[i].h == h) return O[i].p;
    if (w < 1 || h < 1 || w * h > 1 << 20 || n == 128) stop("bad data on the disc");
    if (bw < 2) bw = 2;
    bw += bw & 1; p = big(4 * w * h);
    if (psm) {
        const size_t top = ((h / 64 + 1) * (size_t)bw + 16) * 8192; back = calloc(top, 4);
        for (y = 0; y < h / 2; y++) for (x = 0; x < wu; x++) back[psm == 0x13 ? at32(x, y, bw >> 1) : at16(x, y, bw >> 1)] = y * wu + x;
    }
    u32 *const col = big(4 * w); for (x = 0; x < w; x++) col[x] = twiddle(x, 0, s);
    for (y = 0; y < h; y++) for (i = twiddle(0, y, s), x = 0; x < w; x++) { const u32 a = psm == 0 ? 0 : psm == 0x13 ? at8(x, y, bw) : at4(x, y, bw); p[col[x] + i] = psm ? back[a >> 2] * 4 + (a & 3) : (u32)(y * w + x); }
    free(back); free(col); O[n].psm = psm; O[n].w = w; O[n].h = h; O[n].p = p; return O[n++].p;
}
typedef struct { u8 r, g, b, a; } rgba;
typedef struct { rgba *pal; int npal; u8 *b; u32 *w; int n; } pix;   /* the indices, bytes or words, in the PowerVR's order or line by line */
#define IDX(p, i) ((p)->b ? (p)->b[i] : (p)->w[i])
static u32 texel(rgba c, int fmt, int edge)
{
    if (fmt == 1) return (c.r >> 3) << 11 | (c.g >> 2) << 5 | c.b >> 3;
    if (fmt == 0) return (c.a >= edge ? 0x8000 : 0) | (c.r >> 3) << 10 | (c.g >> 3) << 5 | c.b >> 3;
    return (c.a >> 4) << 12 | (c.r >> 4) << 8 | (c.g >> 4) << 4 | c.b >> 4;
}
static int by_u32(const void *a, const void *b) { const u32 x = *(const u32 *)a, y = *(const u32 *)b; return x < y ? -1 : x > y; }

/* ---- a block of models: registers of eight pairs (count, offset): 0 nodes, 1 what each node draws, 2 groups of rows of 3,
   4 material, texture and GS state of each group, 5 materials, 6 matrices, 7 GS states */
typedef struct { u32 many[256], n; int lo, hi; } alpha_t;
typedef struct { u8 *d; size_t len; u32 n, nt, a, b; int nheads; u32 (*head)[14]; pix *px, *lin; alpha_t **al; } block;
static u32 cnt(const block *b, int r, int k) { return r32(b->d + 16 + 72 * r + 8 * k); }
static u32 off(const block *b, int r, int k) { return 16 + r32(b->d + 20 + 72 * r + 8 * k); }
static const u8 *in(const block *b, size_t o, size_t n) { if (o + n > b->len || o + n < o) stop("bad data on the disc"); return b->d + o; }
static block *block_of(data d)
{
    block *const b = NEW(block, 1); u32 i;
    if (d.n < 16) stop("bad data on the disc");
    b->d = d.d; b->len = d.n; b->n = r32(d.d); b->nt = r32(d.d + 4); b->a = r32(d.d + 8); b->b = r32(d.d + 12);
    in(b, 16, 72 * (size_t)b->n + 4 * (size_t)b->nt); b->head = get(56 * (size_t)(b->nt + 1));
    for (i = 0; i < b->nt; i++) { const u32 o = r32(d.d + 16 + 72 * b->n + 4 * i); if (o >= b->a || o < 72 * b->n) break; memcpy(b->head[b->nheads++], in(b, 16 + o, 56), 56); }
    b->px = NEW(pix, b->nt + 1); b->lin = NEW(pix, b->nt + 1); b->al = NEW(alpha_t *, b->nt + 1); return b;
}
static int wide(const block *b, int t) { return 1 << (b->head[t][11] >> 24 & 15); }
static int high(const block *b, int t) { return 1 << (b->head[t][12] & 15); }
static const pix *pixels(block *b, int t)
{
    pix *const p = b->px + t; const u32 *const h = b->head[t]; const int w = wide(b, t), hh = high(b, t), n = w * hh, psm = h[11] >> 16 & 255; int i; const u32 *O;
    if (p->n) return p;
    O = order(psm == 0 || psm == 0x13 ? psm : 0x14, w, hh); p->n = n;
    if (psm == 0) {
        const u8 *const s = in(b, 16 + h[0], 4 * n); u32 *const q = NEW(u32, n), *const v = NEW(u32, n); int m = 0;
        for (i = 0; i < n; i++) q[i] = v[i] = r32(s + 4 * O[i]);
        qsort(v, n, 4, by_u32); for (i = 0; i < n; i++) if (!i || v[i] != v[i - 1]) v[m++] = v[i];
        p->npal = m; p->pal = NEW(rgba, m); p->w = NEW(u32, n);
        for (i = 0; i < m; i++) memcpy(p->pal + i, v + i, 4);
        for (i = 0; i < n; i++) p->w[i] = (u32 *)bsearch(q + i, v, m, 4, by_u32) - v;
    } else {
        const u8 *const s = in(b, 16 + h[0], psm == 0x13 ? n : n / 2); rgba P[256] = { { 0 } }; size_t o = 16 + (size_t)h[1];
        if (o < b->len) memcpy(P, b->d + o, b->len - o < 1024 ? b->len - o : 1024);
        p->npal = psm == 0x13 ? 256 : 16; p->pal = NEW(rgba, p->npal); p->b = NEW(u8, n);
        for (i = 0; i < p->npal; i++) p->pal[i] = P[psm == 0x13 ? (i & 0xe7) | (i & 8) << 1 | (i & 16) >> 1 : i < 8 ? i : i + 8];
        if (psm == 0x13) for (i = 0; i < n; i++) p->b[i] = s[O[i]]; else for (i = 0; i < n; i++) p->b[i] = s[O[i] >> 1] >> (O[i] & 1 ? 4 : 0) & 15;
    }
    for (i = 0; i < p->npal; i++) p->pal[i].a = p->pal[i].a > 127 ? 255 : 2 * p->pal[i].a;
    return p;
}
static const alpha_t *alphas(block *b, int t)                   /* how many texels have each alpha */
{
    alpha_t *a = b->al[t]; const pix *p; int i; u32 *many;
    if (a) return a;
    p = pixels(b, t); a = b->al[t] = NEW(alpha_t, 1); many = calloc(p->npal + 65536, 4);
    if (p->b) for (i = 0; i < p->n; i++) many[p->b[i]]++; else for (i = 0; i < p->n; i++) many[p->w[i]]++;
    for (i = 0; i < p->npal; i++) a->many[p->pal[i].a] += many[i], a->n += many[i];
    free(many); for (a->lo = 0; a->lo < 255 && !a->many[a->lo]; a->lo++) ;
    for (a->hi = 255; a->hi > 0 && !a->many[a->hi]; a->hi--) ;
    return a;
}
static int cut_out(const alpha_t *a) { u32 i, n = 0; for (i = 0; i < 256; i++) if (i < 16 || i >= 240) n += a->many[i]; return n > .97 * a->n; }
static u8 *as_texels(const pix *p, int fmt, int edge)
{
    u16 *const o = NEW(u16, p->n), *const c = NEW(u16, p->npal > 256 ? p->npal : 256); int i;
    for (i = 0; i < p->npal; i++) c[i] = texel(p->pal[i], fmt, edge);
    for (i = 0; i < p->n; i++) o[i] = c[IDX(p, i)];
    return (u8 *)o;
}

/* ---- what a register draws */
typedef double mat4[16];
typedef struct { int k; u32 fl; int has; mat4 M; int ngroups; int *groups; } node;
typedef LIST(node) nodes;
static void times(double *R, const double *M, const double *W)
{
    mat4 r; int i, j;
    for (i = 0; i < 4; i++) for (j = 0; j < 4; j++) r[4 * i + j] = SUM(M[4 * i] * W[j], M[4 * i + 1] * W[4 + j], M[4 * i + 2] * W[8 + j], M[4 * i + 3] * W[12 + j]);
    memcpy(R, r, sizeof r);
}
static void walk(const block *b, int r, nodes *out, u8 *seen, i32 k, const double *up)
{
    const i32 n = cnt(b, r, 0); int i, j;
    while (k >= 0 && k < n && !seen[k]) {
        const u8 *const x = in(b, off(b, r, 0) + 56 * (size_t)k, 56); const i32 m = s32(x + 28), what = s32(x + 40); node *N = &PUSH(*out); mat4 M;
        seen[k] = 1; N->k = k; N->fl = r32(x); N->has = up != NULL; if (up) memcpy(N->M, up, sizeof M);
        if (m >= 0 && m < (i32)cnt(b, r, 6)) { const u8 *const q = in(b, off(b, r, 6) + 64 * (size_t)m, 64); for (i = 0; i < 16; i++) N->M[i] = rf(q + 4 * i); if (up) times(N->M, N->M, up); N->has = 1; }
        if (what >= 0 && what < (i32)cnt(b, r, 1)) {
            const u8 *const q = in(b, off(b, r, 1) + 16 * (size_t)what, 16); const i32 have = cnt(b, r, 2);
            for (j = 0; j < 2; j++) { const i32 c = s32(q + 4 * j), f = s32(q + 8 + 4 * j); if (c > 0 && f >= 0 && f < have) N->ngroups += c < have - f ? c : have - f; }
            N->groups = NEW(int, N->ngroups + 1); N->ngroups = 0;
            for (j = 0; j < 2; j++) { const i32 c = s32(q + 4 * j), f = s32(q + 8 + 4 * j); if (c > 0 && f >= 0) for (i = f; i < have && i - f < c; i++) N->groups[N->ngroups++] = i; }
        }
        if (s32(x + 32) >= 0) { const int has = N->has; memcpy(M, N->M, sizeof M); walk(b, r, out, seen, s32(x + 32), has ? M : NULL); }
        k = s32(x + 36);
    }
}
static nodes nodes_of(const block *b, int r) { nodes n = { NULL, 0, 0 }; if (r < 0 || r >= (int)b->n) stop("bad data on the disc"); if (cnt(b, r, 0) > 1 << 20) stop("bad data on the disc"); walk(b, r, &n, NEW(u8, cnt(b, r, 0) + 1), 0, NULL); return n; }
static i32 group(const block *b, int r, int i, i32 *first, i32 *n) { const u8 *const q = in(b, off(b, r, 2) + 16 * (size_t)i, 16); *n = s32(q + 8); *first = s32(q + 12); return s32(q); }
typedef struct { int has, t, st, abe, add, ate, atst, aref; double m[16]; } look_t;     /* (st: whether there is a GS state) */
static look_t look_at(const block *b, int r, i32 k)
{
    look_t L; const u8 *q; i32 m, s, i; memset(&L, 0, sizeof L); L.t = -1;
    if (k < 0 || k >= (i32)cnt(b, r, 4)) return L;
    q = in(b, off(b, r, 4) + 36 * (size_t)k, 20); m = s32(q); L.t = s32(q + 12); s = s32(q + 16);
    if (L.t < 0 || L.t >= b->nheads) L.t = -1;
    if (m >= 0 && m < (i32)cnt(b, r, 5)) { q = in(b, off(b, r, 5) + 64 * (size_t)m, 64); L.has = 1; for (i = 0; i < 16; i++) L.m[i] = rf(q + 4 * i) / 128; }
    if (s >= 0 && s < (i32)cnt(b, r, 7)) {
        u64 v[3]; memcpy(v, in(b, off(b, r, 7) + 48 * (size_t)s, 32), 24);
        L.st = 1; L.abe = (v[0] >> 47 & 0x40) != 0; L.add = (v[1] & 255) == 0x48; L.ate = v[2] & 1; L.atst = v[2] >> 1 & 7; L.aref = v[2] >> 4 & 255;
    }
    return L;
}
/* the VU1's packets: a strip is what is between two that carry its header */
typedef struct { int k, vn, n; double *v; } attr;
typedef struct { attr seq[24]; int nseq; attr at[16]; u8 *hid; } strip;
typedef LIST(strip) strips;
static strips unpacked(const block *b, size_t q, size_t end)
{
    strips out = { NULL, 0, 0 }; double row[4] = { 0 }; int mode = 0, i, j, m = 0;
    if (end > b->len) end = b->len;
    while (q < end) {
        const u32 tag = r32(in(b, q, 16)); size_t x = q + 8; q += 16 + (size_t)(tag & 0xffff) * 16;
        while (x < q) {
            const u32 v = r32(in(b, x, 4)); const int c = v >> 24 & 0x7f, n = (v >> 16 & 255) ? v >> 16 & 255 : 256; x += 4;
            if (c >= 0x60) {
                const int k = c & 0x6f, vn = (c >> 2 & 3) + 1, vl = c & 3, usn = v >> 14 & 1, all = n * vn; const u8 *p; double *L; strip *s; attr *a;
                if (vl == 3) { x += (2 * n + 3) & ~3; continue; }
                p = in(b, x, (size_t)all * (4 >> vl)); x += (all * (4 >> vl) + 3) & ~3;
                if (k == 0x6c) { memset(&PUSH(out), 0, sizeof(strip)); continue; }     /* (nobody reads the header) */
                L = NEW(double, all);
                for (i = 0; i < all; i++) L[i] = vl == 0 ? k == 0x68 ? rf(p + 4 * i) : s32(p + 4 * i) : vl == 1 ? usn ? (double)r16(p + 2 * i) : s16(p + 2 * i) : usn ? (double)p[i] : (int8_t)p[i];
                if (mode && (vl || k != 0x68)) for (i = 0; i < n; i++) for (j = 0; j < vn; j++) { L[vn * i + j] += row[j]; if (mode == 2) row[j] = L[vn * i + j]; }
                if (!out.n) memset(&PUSH(out), 0, sizeof(strip));
                s = out.d + out.n - 1; a = s->at + k - 0x60; if (s->nseq < 24) s->seq[s->nseq++] = (attr){ k, vn, n, L };
                if (a->v) {
                    if (k != 0x68 && s->at[8].v && a->n + n <= s->at[8].n && a->vn == vn) { double *const J = NEW(double, (a->n + n) * vn); memcpy(J, a->v, sizeof(double) * a->n * vn); memcpy(J + a->n * vn, L, sizeof(double) * all); a->v = J; a->n += n; }
                } else {
                    *a = (attr){ k, vn, n, L };
                    if (k == 0x68) { s->hid = NEW(u8, all / 3 + 2); for (i = 1; i < all; i += 3) s->hid[i / 3] = r32(p + 4 * i) >> 1 & 1; }
                }
            } else if (c == 5) mode = v & 3;
            else if (c == 0x20) x += 4;
            else if (c == 0x30) { const u8 *const p = in(b, x, 16); for (i = 0; i < 4; i++) row[i] = s32(p + 4 * i); x += 16; }
            else if (c == 0x31) x += 16;
            else if (c == 0x4a) x += 8 * n;
            else if (c == 0x50 || c == 0x51) x += 16 * (size_t)((v & 0xffff) ? v & 0xffff : 65536);
        }
        if ((tag >> 28 & 7) >= 6) break;
    }
    for (i = 0; i < out.n; i++) if (out.d[i].at[8].v && out.d[i].at[8].vn == 3) out.d[m++] = out.d[i];
    out.n = m; return out;
}
static const u8 *row_at(const block *b, int r, i32 row) { if (row < 0) stop("bad data on the disc"); return in(b, off(b, r, 3) + 24 * (size_t)row, 24); }
static strips strips_of(const block *b, int r, i32 row, int frame) { const u8 *const e = row_at(b, r, row); const u32 o = r32(e + 8 + 4 * frame); return unpacked(b, 16 + (size_t)(o ? o : r32(e + 8)), 16 + (size_t)b->a); }
static const attr *has(const strip *s, int k, int n) { const attr *const a = s->at + k - 0x60; return a->v && a->n == n ? a : NULL; }
static const attr *uv_of(const strip *s, int n) { const attr *a = has(s, 0x6d, n); if (!a) a = has(s, 0x65, n); return a ? a : has(s, 0x64, n); }
static int finite_all(const attr *a) { for (int i = 0; i < a->n * a->vn; i++) if (!isfinite(a->v[i])) return 0; return 1; }

/* ---- the engine's file */
static void moved(const double *M, const double *p, double *o) { const double x = p[0], y = p[1], z = p[2]; for (int j = 0; j < 3; j++) o[j] = x * M[j] + y * M[4 + j] + z * M[8 + j] + M[12 + j]; }
static void cross3(const double *p, const double *q, double *o) { o[0] = p[1] * q[2] - p[2] * q[1]; o[1] = p[2] * q[0] - p[0] * q[2]; o[2] = p[0] * q[1] - p[1] * q[0]; }
static void turned(const double *M, const double *n, double *o)
{
    const double *const a = M, *const b = M + 4, *const c = M + 8; double C[3][3], v[3], l, l0, s; int j;
    cross3(b, c, C[0]); cross3(c, a, C[1]); cross3(a, b, C[2]); s = SUM(a[0] * C[0][0], a[1] * C[0][1], a[2] * C[0][2]) < 0 ? -1 : 1;
    for (j = 0; j < 3; j++) v[j] = s * SUM(n[0] * C[0][j], n[1] * C[1][j], n[2] * C[2][j]);
    l0 = sqrt(SUM(n[0] * n[0], n[1] * n[1], n[2] * n[2])); l = sqrt(SUM(v[0] * v[0], v[1] * v[1], v[2] * v[2]));
    for (j = 0; j < 3; j++) o[j] = l > 1e-12 ? v[j] * l0 / l : n[j];
}
static void ball(const double *P, int n, double *c)             /* the middle of some points, and how far the last one is */
{
    double *const t = big(sizeof(double) * n), m = -1; int i, k;
    for (k = 0; k < 3; k++) { for (i = 0; i < n; i++) t[i] = P[3 * i + k]; c[k] = fsum(t, n) / n; }
    for (i = 0; i < n; i++) { const double x = P[3 * i] - c[0], y = P[3 * i + 1] - c[1], z = P[3 * i + 2] - c[2]; m = most(m, SUM(x * x, y * y, z * z)); }
    c[3] = sqrt(m); free(t);
}
typedef struct { float f[5]; u32 c; } vert;
typedef struct { int w, h; u32 fmt; int li; u8 *d; u32 n; } tex_t;
typedef struct { int li, t, n, seq; const double *P; const vert *V; i32 m; } run_t;
typedef struct { const void *b; int t, li, add, edge, to; } texkey;
typedef struct { LIST(tex_t) tex; LIST(texkey) key; LIST(run_t) run; LIST(double *) mats; } model;
typedef struct { int n; struct { int t, at; } h[8]; } holes_t;
static int model_texture(model *M, block *b, int t, int li, int st_add, int aref)
{
    const int edge = li == 1 ? aref > 127 ? 255 : 2 * aref : 128, plus = st_add && li == 2; int i, fmt; const alpha_t *a; tex_t *T;
    for (i = 0; i < M->key.n; i++) { const texkey *const k = M->key.d + i; if (k->b == b && k->t == t && k->li == li && k->add == plus && k->edge == edge) return k->to; }
    a = alphas(b, t); fmt = li == 0 ? 1 : li == 1 ? 0 : a->lo >= 240 ? 1 : cut_out(a) ? 0 : 2;
    PUSH(M->key) = (texkey){ b, t, li, plus, edge, M->tex.n }; T = &PUSH(M->tex); T->w = wide(b, t); T->h = high(b, t); T->fmt = fmt | 0x800 | (plus ? 0x400 : 0); T->li = li; T->n = (2 * T->w * T->h + 31) & ~31; T->d = get(T->n);
    memcpy(T->d, as_texels(pixels(b, t), fmt, edge), 2 * T->w * T->h); return M->tex.n - 1;
}
static int model_material(model *M, const look_t *L, int lit)
{
    double q[12]; int i, k;
    for (i = 0; i < 3; i++) q[i] = L->has ? L->m[i] : 1, q[3 + i] = L->has ? L->m[4 + i] : 1, q[6 + i] = L->has ? L->m[12 + i] : 0;
    q[9] = L->has ? L->m[3] : 1; q[10] = lit; q[11] = 0;
    for (i = 0; i < M->mats.n; i++) { for (k = 0; k < 12 && M->mats.d[i][k] == q[k]; k++) ; if (k == 12) return i; }
    { double *const p = NEW(double, 12); memcpy(p, q, sizeof q); PUSH(M->mats) = p; } return M->mats.n - 1;
}
static int byte_of(double v) { return (int)least(255, most(0, trunc(v))); }
static void model_put(model *Q, block *b, const strip *s, const double *M, const look_t *L, int tag, const holes_t *H)
{
    const attr *const A = s->at + 8, *uv, *N, *C; const int n = A->n; double *P; vert *V; int i, j, li = 0, T, m, hole = -1;
    if (n < 3 || !finite_all(A)) return;
    uv = uv_of(s, n); N = has(s, 0x69, n); C = has(s, 0x6e, n);
    for (i = 0; H && i < H->n; i++) if (H->h[i].t == L->t) hole = H->h[i].at;
    if (hole >= 0) li = 1;
    else if (L->st && L->t >= 0) {
        if (L->abe) li = 2; else if (L->ate && (L->atst == 5 || L->atst == 6) && alphas(b, L->t)->lo < (L->aref > 127 ? 255 : 2 * L->aref)) li = 1;
    } else if (L->t < 0) { if (!L->has) return; li = L->st && L->abe && L->m[3] < 127. / 128 ? 2 : 0; }
    P = NEW(double, 3 * n); V = NEW(vert, n); for (i = 0; i < n; i++) if (M) moved(M, A->v + 3 * i, P + 3 * i); else memcpy(P + 3 * i, A->v + 3 * i, 24);
    T = hole >= 0 ? -2 - hole : L->t >= 0 ? model_texture(Q, b, L->t, li, L->st && L->add, L->aref) : -1; m = model_material(Q, L, !C);
    for (i = 0; i < n; i++) {
        u32 c;
        if (C) {
            const double *const k = C->v + C->vn * i; int q[3]; for (j = 0; j < 3; j++) q[j] = byte_of(2 * k[j] + (L->has && L->t >= 0 ? 255 * L->m[12 + j] : 0));
            c = (u32)(li == 2 ? least(255, 2 * k[3]) : 255) << 24 | q[0] << 16 | q[1] << 8 | q[2];
        } else {
            double v[3] = { 0 }; int q[3]; if (N) { if (M) turned(M, N->v + N->vn * i, v); else memcpy(v, N->v + N->vn * i, 24); }
            for (j = 0; j < 3; j++) q[j] = 0x80 + (int)floor(v[j] * 127 / 32768 + 0.5);
            c = 0xff000000u | q[0] << 16 | q[1] << 8 | q[2];
        }
        V[i] = (vert){ { P[3 * i], P[3 * i + 1], P[3 * i + 2], uv ? uv->v[uv->vn * i] / 4096 : 0, uv ? uv->v[uv->vn * i + 1] / 4096 : 0 }, c };
    }
    for (i = 2; i < n;) {                                       /* a corner that closes no triangle splits the strip */
        const int a = i - 2;
        if (s->hid[i]) { i++; continue; }
        while (i < n && !s->hid[i]) i++;
        PUSH(Q->run) = (run_t){ li, T, i - a, 0, P + 3 * a, V + a, m | tag << 16 };
    }
}
static void model_add(model *Q, block *b, int r, int tag, const holes_t *H, int only, int frame)
{
    const nodes N = nodes_of(b, r); int i, g, k; i32 row, first, n;
    for (i = 0; i < N.n; i++) if (only < 0 || N.d[i].k == only) for (g = 0; g < N.d[i].ngroups; g++) {
        const look_t L = look_at(b, r, group(b, r, N.d[i].groups[g], &first, &n));
        for (row = first; row < first + n; row++) { const strips S = strips_of(b, r, row, frame); for (k = 0; k < S.n; k++) model_put(Q, b, S.d + k, N.d[i].has ? N.d[i].M : NULL, &L, tag, H); }
    }
}
static int by_look(const void *a, const void *b) { const run_t *const x = a, *const y = b; return x->li != y->li ? x->li - y->li : x->t != y->t ? x->t - y->t : x->seq - y->seq; }
static buf model_out(model *Q, int holes)
{
    buf o = { 0 }; int i, l; u32 nv = 0, at = 0, first[5] = { 0 };
    for (i = 0; i < Q->run.n; i++) { run_t *const r = Q->run.d + i; r->seq = i; r->t = r->t <= -2 ? -2 - r->t : r->t >= 0 ? r->t + holes : -1; nv += r->n; for (l = 0; l < 5; l++) first[l] += r->li < l; }
    qsort(Q->run.d, Q->run.n, sizeof(run_t), by_look);
    add(&o, "ORD7", 4); a32(&o, Q->run.n); a32(&o, nv); a32(&o, Q->mats.n); a32(&o, 12); a32(&o, holes + Q->tex.n); add(&o, first, 20); add(&o, NULL, 12);
    for (i = 0; i < holes; i++) { a32(&o, 8); a32(&o, 8); a32(&o, 1u << 31 | i); a32(&o, 1); a32(&o, 0); a32(&o, 0); }
    for (i = 0; i < Q->tex.n; i++) { const tex_t *const t = Q->tex.d + i; a32(&o, t->w); a32(&o, t->h); a32(&o, t->fmt); a32(&o, t->li); a32(&o, at); a32(&o, t->n); at += t->n; }
    for (at = 0, i = 0; i < Q->run.n; i++) { const run_t *const r = Q->run.d + i; double c[4]; ball(r->P, r->n, c); for (l = 0; l < 4; l++) af(&o, c[l]); a32(&o, at); a32(&o, r->n); a32(&o, r->t); a32(&o, r->m); at += r->n; }
    for (i = 0; i < Q->run.n; i++) add(&o, Q->run.d[i].V, 24 * Q->run.d[i].n);
    for (i = 0; i < Q->mats.n; i++) for (l = 0; l < 12; l++) af(&o, Q->mats.d[i][l]);
    pad(&o, 32); for (i = 0; i < Q->tex.n; i++) add(&o, Q->tex.d[i].d, Q->tex.d[i].n);
    return o;
}

/* ---- the resources of the game's table */
static struct { u32 res; block *b; } blocks[64]; static int nblocks;
static void again(void)                                         /* all the memory for something else */
{
    while (arena && arena->next) { chunk *const c = arena->next; free(arena); arena = c; }
    if (arena) arena->used = 0;
    nblocks = 0;
}
static const char *path_of(u32 res) { return text(u(0x369c38 + 4 * res)); }
static const char *last_of(const char *p) { const char *const q = strrchr(p, '\\'); return q ? q + 1 : p; }
static block *block_res(u32 res)
{
    int i; const char *p; data d;
    for (i = 0; i < nblocks; i++) if (blocks[i].res == res) return blocks[i].b;
    p = path_of(res); d = !strncasecmp(p, "\\STAGE\\", 7) ? entry("STAGE.PS2", "%s", p + 6) : entry(!strncasecmp(p, "\\DRIVER\\", 8) ? "DRIVER.PS2" : !strncasecmp(p, "\\CARS\\", 6) ? "CARS.PS2" : "COMMON.PS2", "\\%s", last_of(p));
    needed(d, p); if (nblocks == 64) stop("too many blocks");
    blocks[nblocks].res = res; return blocks[nblocks++].b = block_of(d);
}
static struct { int seg; u32 desc; } stage[66];
static int by_place(const void *a, const void *b) { return by_u32((const u8 *)a + 4, (const u8 *)b + 4); }
static u8 *stage_dir(u32 *n) { u8 b[4]; u8 *d; const int f = file("STAGE.PS2"); if (pread(disc, b, 4, (off_t)files[f].at) != 4 || (*n = r32(b)) > 1 << 16) stop("the image is cut short"); d = at_disc(files[f].at + 16, 16 * *n).d; qsort(d, *n, 16, by_place); return d; }
static void stages(void)
{
    u32 n, i, k, m; const u8 *const d = stage_dir(&n); const u64 at = files[file("STAGE.PS2")].at; u32 *const h = NEW(u32, n); char b[4];
    for (i = m = 0; i < n; i++) if (pread(disc, b, 4, (off_t)(at + r32(d + 16 * i + 4))) == 4 && !memcmp(b, "COLI", 4)) h[m++] = r32(d + 16 * i);
    for (k = 0; k < 66; k++) { stage[k].desc = u(0x3692a8 + 4 * k); const u32 w = hash_of(text(u(stage[k].desc + 0xc)) + 6); for (i = 0; i < m && h[i] != w; i++) ; if (i == m) stop("a stage is missing"); stage[k].seg = i; }
}

/* ---- the signs before each junction, the START gate, and what is placed on a stage */
static void signs(void)
{
    static const u8 ASTRAY[] = { 36, 37, 38, 39, 41, 42, 43, 47, 48 }; u32 res[67]; int at[67], n = 0, i, k, t; u8 kinds[66] = { 0 }; buf o = { 0 };
    for (k = 0; k < 66; k++) {
        const u32 p = 0x3fa1d0 + 20 * k, key = u(p), r = u(0x3f9da0 + 16 * k); const int seg = stage[k].seg; holes_t H = { 0 }; model M = { 0 };
        for (i = 0; i < n && res[i] != r; i++) ;
        if (i == n) res[n] = r, at[n++] = k;
        kinds[seg] = r - 502; if (memchr(ASTRAY, seg, sizeof ASTRAY)) continue;
        for (t = 0; t < 4; t++) { const int v = u(p + 4 + 4 * t) & 0xffff; for (i = 0; i < H.n && H.h[i].t != v; i++) ; if (i == H.n) H.n++; H.h[i].t = v; H.h[i].at = t; }
        model_add(&M, block_res(key >> 16), key & 0xffff, 0, &H, -1, 0); o = model_out(&M, H.n); put(&o, "S%02d", seg); again();
    }
    res[n] = u(0x3f9da0 + 16 * 66); at[n++] = 66;               /* a way that leads nowhere: N30, nothing to see */
    for (i = 0; i < n; i++) { model M = { 0 }; block *const b = block_res(res[i]); for (t = 0; t < 3; t++) model_texture(&M, b, u(0x3f9da0 + 16 * at[i] + 4 + 4 * t) & 0xffff, 1, 0, 64); o = model_out(&M, 0); put(&o, "N%02d", (int)res[i] - 502); again(); }
    add(&o, kinds, 66); put(&o, "NAMES");
}
static void gate(void)
{
    static const struct { const char *name; int n; u32 k[4][2]; } G[] = { { "GATE", 4, { { 0x1ef0004, 0 }, { 0x1ef0001, 1 }, { 0x1ef0002, 2 }, { 0x1ef0003, 3 } } }, { "L00", 3, { { 0x580002, 1 }, { 0x580003, 2 }, { 0x580004, 3 } } }, { "L17", 3, { { 0xfe0001, 1 }, { 0xfe0002, 2 }, { 0xfe0003, 3 } } } };
    for (int i = 0; i < 3; i++) { model M = { 0 }; buf o; for (int k = 0; k < G[i].n; k++) model_add(&M, block_res(G[i].k[k][0] >> 16), G[i].k[k][0] & 0xffff, G[i].k[k][1], NULL, -1, 0); o = model_out(&M, 0); put(&o, "%s", G[i].name); again(); }
}
static void walls(void)                                         /* the junctions' two, whole: width, height, 565 */
{
    block *const b = block_of(needed(entry("BK.PS2", "\\cs_BK_PALM_pmt"), "\\BK\\cs_BK_PALM_pmt"));
    for (int i = 0; i < 2; i++) { const int t = i ? 12 : 1; buf o = { 0 }; if (t >= b->nheads) stop("bad data on the disc"); a32(&o, wide(b, t)); a32(&o, high(b, t)); add(&o, as_texels(pixels(b, t), 1, 128), 2 * wide(b, t) * high(b, t)); put(&o, "WALL%d", i + 1); }
}
/* a junction with one of its ways closed, 0x172ba0 and 0x1cfa40: the fence of arrows across it, and the ground and walls with the other
   way alone, which stop the car. 0: the left one is open; the file is the converted disc's COL1 for a junction, no corner shared */
static void shut(void)
{
    for (int side = 0; side < 2; side++) { model M = { 0 }; buf o; model_add(&M, block_res(0x57), side ? 0x42 : 0x18, 0, NULL, -1, 0); o = model_out(&M, 0); put(&o, "SHUT%d", side); again(); }
    for (int side = 0; side < 2; side++) {
        const data d = needed(entry("BK.PS2", side ? "\\coli_RBK_PALM_bin" : "\\coli_LBK_PALM_bin"), "a junction's ground"); u32 n, s[8], i, k, x0 = 256, z0 = 256, x1 = 0, z1 = 0, nl; buf o = { 0 };
        if (d.n < 64 + 131072 || memcmp(d.d, "COLI0200", 8)) stop("bad data on the disc");
        n = r32(d.d + 8); for (i = 0; i < 8; i++) s[i] = r32(d.d + 20 + 4 * i);
        if (n > 16000 || s[0] != 64 + 131072 || s[1] < s[0] || s[1] > d.n || s[1] + (u64)n > d.n || s[2] + 64 * (u64)n > d.n || s[3] + 48 * (u64)n > d.n || s[4] + (u64)n > d.n) stop("bad data on the disc");
        for (i = 0; i < 65536; i++) if (r16(d.d + 64 + 2 * i)) { const u32 x = i & 255, z = i >> 8; if (x < x0) x0 = x; if (x > x1) x1 = x; if (z < z0) z0 = z; if (z > z1) z1 = z; }
        if (x0 > x1) stop("bad data on the disc");
        nl = (s[1] - s[0]) / 2; add(&o, "COL1", 4); { const u32 h[12] = { n, 4 * n, 4 * n, n, x0, z0, x1 - x0 + 1, z1 - z0 + 1, nl, 1, 0, 1 }; for (i = 0; i < 12; i++) a32(&o, h[i]); }
        for (i = 0; i < n; i++) add(&o, d.d + s[2] + 64 * i, 48);
        add(&o, d.d + s[3], 48 * (size_t)n);
        for (i = 0; i < n; i++) { for (k = 0; k < 4; k++) a16(&o, 4 * i + k); a8(&o, d.d[s[1] + i] & 31); a8(&o, (d.d[s[2] + 64 * i + 60] & 15) | (d.d[s[4] + i] & 15) << 4); a16(&o, 0); a16(&o, i); }
        while (o.n & 3) a8(&o, 0);                              /* (COL1's parts begin at 4, the corners' at 52) */
        for (i = 0; i < 4 * n; i++) a16(&o, i);
        for (k = z0; k <= z1; k++) add(&o, d.d + 64 + 2 * (256 * k + x0), 2 * (x1 - x0 + 1));
        while (o.n & 3) a8(&o, 0);
        add(&o, d.d + s[0], 2 * nl); while (o.n & 3) a8(&o, 0);
        put(&o, "ROAD%d", side); again();
    }
}
static void axes(double *o, int n, const double (*turns)[2])    /* the three axes after some turns (axis, angle) */
{
    int a, t;
    for (a = 0; a < 3; a++) {
        double v[3] = { a == 0, a == 1, a == 2 };
        for (t = 0; t < n; t++) { const int k = (int)turns[t][0], i = (k + 1) % 3, j = (k + 2) % 3; const double c = cos(turns[t][1]), s = sin(turns[t][1]), x = v[i], y = v[j]; v[i] = x * c - y * s; v[j] = x * s + y * c; }
        memcpy(o + 3 * a, v, 24);
    }
}
static void stars(const char *name, u32 key)
{
    model M = { 0 }; block *const b = block_res(key >> 16); const int r = key & 0xffff; const nodes N = nodes_of(b, r); buf o; int f, i;
    for (f = 0; f < 4; f++) for (i = 0; i < N.n; i++) { const i32 kind = s32(in(b, off(b, r, 0) + 56 * (size_t)N.d[i].k + 0x18, 4)); if (N.d[i].fl & 0x20 && N.d[i].fl & 3 && kind >= 0) model_add(&M, b, r, kind, NULL, N.d[i].k, f); }
    o = model_out(&M, 0); put(&o, "%s", name);
}
static void placed(void)
{
    typedef struct { u32 key, kind; double start, speed, ax[9], p[3]; } thing; int k, i, j;
    for (k = 0; k < 66; k++) {
        char zone[64]; const char *z = text(u(stage[k].desc + 0xc)) + 1; data d; LIST(thing) L = { 0 }; thing t; buf o = { 0 }; size_t e;
        z = strchr(z, '\\'); if (!z) continue;
        snprintf(zone, sizeof zone, "%.*s", (int)strcspn(z + 1, "\\"), z + 1); d = entry("STAGE.PS2", "\\%s\\oso_cs_%s", zone, zone);
        for (e = 0; e + 40 <= d.n; e += 40) {
            double p[6]; u32 cl = r32(d.d + e + 24), kind = r32(d.d + e + 28); for (i = 0; i < 6; i++) p[i] = rf(d.d + e + 4 * i);
            if (p[1] < -9999) break;
            memset(&t, 0, sizeof t); t.key = u(0x40a958 + 8 * cl); memcpy(t.p, p, 24);
            if (kind == 5) {                                    /* a windmill's sails */
                const long long q = (long long)(p[0] * p[2]); const double T[3][2] = { { 0, p[3] }, { 1, p[4] }, { 2, p[5] } };
                t.kind = 1; t.start = p[5]; t.speed = 2 * PI / (60 * (7 + copysign((double)((q < 0 ? -q : q) % 100), (double)q) / 100)); axes(t.ax, 3, T); PUSH(L) = t;
            } else if (kind == 2) { const double T[3][2] = { { 2, p[5] }, { 0, p[3] }, { 1, p[4] } }; t.kind = 4; axes(t.ax, 3, T); PUSH(L) = t; }     /* a cone */
            else if (kind == 12 && k == 28) {                   /* the moon */
                double v[3], T[2][2]; for (i = 0; i < 3; i++) v[i] = rf(prog(0x409bb0 + 4 * i));
                T[0][0] = 0; T[0][1] = atan2(v[1], hypot(v[0], v[2])); T[1][0] = 1; T[1][1] = atan2(-v[0], -v[2]); t.kind = 2; axes(t.ax, 2, (const double (*)[2])T); memcpy(t.p, v, 24); PUSH(L) = t;
            }
        }
        memset(&t, 0, sizeof t); axes(t.ax, 0, NULL);
        if (k == 28) { t.key = 0x1010002; t.kind = 3; PUSH(L) = t; }    /* the shuttle */
        if (k == 28 || k == 58) { t.key = 0x11a0002; t.kind = 5; PUSH(L) = t; }     /* the shooting stars */
        if (!L.n) { again(); continue; }
        a32(&o, L.n);
        for (i = 0; i < L.n; i++) {
            const thing *const q = L.d + i; char name[8] = { 0 }; snprintf(name, sizeof name, "%x", q->key);
            for (j = 0; j < nitems && strcmp(items[j].name, name); j++) ;
            if (j == nitems) { if (q->kind == 5) stars(name, q->key); else { model M = { 0 }; buf m; model_add(&M, block_res(q->key >> 16), q->key & 0xffff, 0, NULL, -1, 0); m = model_out(&M, 0); put(&m, "%s", name); } }
            add(&o, name, 8); a32(&o, q->kind); af(&o, q->start); af(&o, q->speed); for (j = 0; j < 9; j++) af(&o, q->ax[j]); for (j = 0; j < 3; j++) af(&o, q->p[j]);
        }
        put(&o, "P%02d", stage[k].seg); again();
    }
}

/* ---- the vertices that move: a place for each of 4 frames */
typedef struct { int nr, secs; u8 *m; } drawn_t;                /* [register][section] -> 256 bytes, a bit for each node */
static int drawn(data d, drawn_t *out)
{
    u32 r, k, i, n = 0; const u32 w8 = d.n >= 12 ? r32(d.d + 8) : 0; int pass;
    if (d.n < 16 || w8 < 12 || w8 >= d.n - 4 || w8 % 4) return 0;
    out->nr = (w8 - 8) / 4;
    for (pass = 0; pass < 2; pass++) {
        if (pass) { out->secs = n; out->m = get((size_t)out->nr * n * 256); }
        for (r = 0; r < (u32)out->nr; r++) {
            const u32 p = r32(d.d + 8 + 4 * r); u32 w; u8 m[256] = { 0 };
            if ((size_t)p + 4 > d.n) return 0;
            w = r32(d.d + p); if (w / 4 < 1 || w / 4 >= 5000 || (size_t)p + w > d.n) return 0;
            if (!pass) { if (r && w / 4 != n) n = NONE; else if (!r) n = w / 4; }
            for (k = 0; k < w / 4; k++) {
                const size_t o = (size_t)p + r32(d.d + p + 4 * k); size_t e;
                if (o + 2 > d.n) return 0;
                e = 2 * (size_t)r16(d.d + o); if (o + 2 + e > d.n) e = d.n - o - 2;
                for (i = 0; i + 1 < e; i += 2) m[d.d[o + 2 + i]] = d.d[o + 3 + i];
                if (pass) memcpy(out->m + (r * n + k) * 256, m, 256);
            }
        }
        if (n == NONE) return 0;
    }
    return 1;
}
static u32 colour(const double *c, const double *em) { return (u32)least(255, 2 * c[3]) << 24 | byte_of(2 * c[0] + em[0]) << 16 | byte_of(2 * c[1] + em[1]) << 8 | byte_of(2 * c[2] + em[2]); }
typedef struct { block **b; int nb; drawn_t *t; int nt; } course;
static void moving(const course *C, int seg)
{
    typedef struct { double at[3]; u32 v, m; u8 b[4]; u16 node; } piece; typedef struct { u64 h; float *q; u32 *c; int m, at; } shape;
    LIST(piece) S = { 0 }; LIST(shape) V = { 0 }; int *slot = NEW(int, 65536); buf N = { 0 }, o = { 0 }; int nN = 0, n = 0, secs = 1, words, i, j, k, f, *ord = NEW(int, C->nb + 1), top = 0, x; size_t e;
    for (i = 0; i < C->nt; i++) if (C->t[i].secs > secs) secs = C->t[i].secs;
    words = (secs + 31) / 32; for (i = 0; i < C->nb; i++) { if (C->b[i]->len > C->b[top]->len) top = i; for (j = i; j && C->b[ord[j - 1]]->len < C->b[i]->len; j--) ord[j] = ord[j - 1]; ord[j] = i; }
    for (x = 0; x < C->nb; x++) {
        block *const b = C->b[ord[x]]; const drawn_t *on = NULL; int best = -1, r;
        if (ord[x] == top) for (i = 0; i < C->nt; i++) if (C->t[i].nr == (int)b->n) { int many = 0; for (j = 0; j < C->t[i].nr * C->t[i].secs; j++) { const u8 *const m = C->t[i].m + 256 * j; for (k = 0; k < 256 && !m[k]; k++) ; many += k < 256; } if (many > best) best = many, on = C->t + i; }
        for (r = 0; r < (int)b->n; r++) {
            const nodes D = nodes_of(b, r);
            for (i = 0; i < D.n; i++) {
                const node *const d = D.d + i; const i32 kind = s32(in(b, off(b, r, 0) + 56 * (size_t)d->k + 0x18, 4)); int node = 0xffff, g; const int faces = d->fl & 0x800 && d->has;
                if (!(d->fl & 0x20) || kind < 0 || kind >> 3 == 6) continue;    /* (48 to 55: running water, CASCADAS.DAT) */
                if (on) {
                    u8 *const w = NEW(u8, 4 * words); int any = 0; if (d->k >= 2048) stop("bad data on the disc");
                    for (j = 0; j < on->secs; j++) if (on->m[(r * on->secs + j) * 256 + (d->k >> 3)] >> (d->k & 7) & 1) w[j >> 3] |= 1 << (j & 7), any = 1;
                    node = any ? nN++ : 0xfffe; if (any) add(&N, w, 4 * words);
                }
                for (g = 0; g < d->ngroups; g++) {
                    i32 first, cnt_, row; const look_t L = look_at(b, r, group(b, r, d->groups[g], &first, &cnt_)); double em[3] = { 0 }; if (L.has && L.t >= 0) for (j = 0; j < 3; j++) em[j] = 255 * L.m[12 + j];
                    for (row = first; row < first + cnt_; row++) {
                        const u8 *const w = row_at(b, r, row) + 8; strips F[4]; int many = 0, s, ns = 1 << 30;
                        for (f = 0; f < 4; f++) many += r32(w + 4 * f) != 0;
                        for (f = 0; f < 4; f++) { F[f] = f && (!r32(w + 4 * f) || r32(w + 4 * f) == r32(w)) ? F[0] : strips_of(b, r, row, f); if (F[f].n < ns) ns = F[f].n; }
                        for (s = 0; s < ns; s++) {
                            const int m = F[0].d[s].at[8].n; int lit = 0, bad = m < 3; float *q; u32 *c, hh; shape *v = NULL; piece p; u64 h;
                            for (f = 0; f < 4; f++) { bad |= F[f].d[s].at[8].n != m; lit |= !has(F[f].d + s, 0x6e, m); }
                            if (bad) continue;
                            q = NEW(float, 12 * m); c = NEW(u32, 4 * m);
                            for (j = 0; j < m; j++) for (f = 0; f < 4; f++) {
                                double t[3]; const double *z = F[f].d[s].at[8].v + 3 * j; if (d->has && !faces) moved(d->M, z, t), z = t;
                                for (k = 0; k < 3; k++) q[12 * j + 3 * f + k] = z[k];
                                if (!lit) c[4 * j + f] = colour(F[f].d[s].at[14].v + F[f].d[s].at[14].vn * j, em);
                            }
                            h = mix(q, 48 * m) ^ mix(c, 16 * m) * 3 ^ lit;
                            for (hh = h & 65535; slot[hh]; hh = (hh + 1) & 65535) { shape *const y = V.d + slot[hh] - 1; if (y->h == h && y->m == m && !memcmp(y->q, q, 48 * m) && !memcmp(y->c, c, 16 * m)) { v = y; break; } }
                            if (!v) { v = &PUSH(V); *v = (shape){ h, q, c, m, n }; slot[hh] = V.n; n += m; if (V.n > 60000) stop("bad data on the disc"); }
                            memset(&p, 0, sizeof p); if (faces) memcpy(p.at, d->M + 12, 24);
                            p.v = v->at; p.m = m; p.b[0] = kind; p.b[1] = many; p.b[2] = !lit; p.b[3] = faces; p.node = node;
                            if (node == 0xfffe) { for (j = 0; j < S.n; j++) { const piece *const y = S.d + j; if (y->v == p.v && y->m == p.m && !memcmp(y->b, p.b, 4) && y->at[0] == p.at[0] && y->at[1] == p.at[1] && y->at[2] == p.at[2]) break; } if (j < S.n) continue; }
                            PUSH(S) = p;
                        }
                    }
                }
            }
        }
    }
    if (!S.n) { free(N.d); return; }
    a32(&o, S.n); a32(&o, n); a32(&o, nN); a32(&o, secs);
    for (i = 0; i < S.n; i++) { const piece *const p = S.d + i; for (j = 0; j < 3; j++) af(&o, p->at[j]); a32(&o, p->v); a16(&o, p->m); a16(&o, p->node); add(&o, p->b, 4); }
    e = N.n; if (e) join(&o, &N);
    for (i = 0; i < V.n; i++) add(&o, V.d[i].q, 48 * V.d[i].m);
    for (i = 0; i < V.n; i++) add(&o, V.d[i].c, 16 * V.d[i].m);
    put(&o, "V%02d", seg);
}
static void alive(void)
{
    u32 n, i; u8 *const dir = stage_dir(&n), *const D = memcpy(big(16 * n), dir, 16 * n); const u64 at = files[file("STAGE.PS2")].at; const u32 apart[2] = { hash_of(path_of(0x100) + 6), hash_of(path_of(0x11a) + 6) };
    static block *B[4096]; static drawn_t T[4096]; course C = { B, 0, T, 0 }; int seg = -1; buf o = { 0 }; u32 a = 0x328aa8, p = a + 4;
    again();
    for (i = 0; i <= n; i++) {
        const u32 h = i < n ? r32(D + 16 * i) : 0, size = i < n ? r32(D + 16 * i + 8) : 0; const u64 o = i < n ? at + r32(D + 16 * i + 4) : 0; u8 w[16] = { 0 };
        if (size) if (pread(disc, w, size < 16 ? size : 16, (off_t)o) < 1) stop("the image is cut short");
        if (!size || !memcmp(w, "COLI", 4)) { if (seg >= 0) moving(&C, seg); seg++; C.nb = C.nt = 0; again(); continue; }
        if (size < 16) memset(w, 0, 16);
        if (h == apart[0] || h == apart[1]) continue;           /* (PRIN's doves, which nothing places, and FLOR's sky) */
        if (r32(w) >= 1 && r32(w) <= 32 && r32(w + 8) + r32(w + 12) + 16 == size) { if (C.nb < 4096) B[C.nb++] = block_of(at_disc(o, size)); }
        else if (!r32(w) && !r32(w + 4)) { if (C.nt < 4096 && drawn(at_disc(o, size), T + C.nt)) C.nt++; }
    }
    for (n = u(a); n--;) p += 12 + 4 * u(p + 8);
    add(&o, prog(a), p - a); put(&o, "MOVES"); free(D);         /* what frame each animation is at */
}

/* ---- sounds, as the disc has them: 16 bytes for 28 samples */
static const u8 HEART[] = { 0, 1, 3, 5, 9, 0xb, 0xd, 0x16, 0x17, 0x18, 0x19, 0x1a, 0x1b, 0x1c, 0x1e, 0x21, 0x23, 0x24, 0x25 }, TIME[] = { 0xe, 0xf };
static u8 wanted[4096], done[65536];
static void bank_of(const char *name, int from, int to, int own, const u8 *cues)
{
    const data d = needed(entry("SOUND.PS2", "\\%s", name), name); const u32 a = r32(d.d), b = r32(d.d + 8); size_t at = 16 + (size_t)a + b; typedef struct { u32 k; size_t at, n; } sound; LIST(sound) L = { 0 }; int part, i, j;
    if ((-at & 0x3fff) < 0x400) at += -at & 0x3fff;             /* the lists never begin in the last KB of 16 */
    for (part = 0; part < 2; part++) {
        const u32 n = at + 4 <= d.n ? r32(d.d + at) : 0; u32 q;
        for (q = 0; q < n && at + 12 + 8 * q <= d.n; q++) {
            const u32 k = r32(d.d + at + 4 + 8 * q); size_t s = 16 + (part ? a : 0) + (size_t)r32(d.d + at + 8 + 8 * q), e = s;
            while (e + 16 <= d.n && !(d.d[e + 1] & 1)) e += 16;
            if (e + 16 > d.n) stop("bad data on the disc");
            for (i = 0; i < L.n && L.d[i].k != k; i++) ;
            if (i == L.n) (void)PUSH(L); L.d[i] = (sound){ k, s, e + 16 - s };
        }
        at += 4 + 8 * (size_t)n;
    }
    for (i = 1; i < L.n; i++) { const sound s = L.d[i]; for (j = i; j && L.d[j - 1].k > s.k; j--) L.d[j] = L.d[j - 1]; L.d[j] = s; }
    for (i = 0; i < L.n; i++) {
        const sound *const s = L.d + i; const u8 *c = cues + 12 * s->k; buf o = { 0 }; const int k = (int)s->k;
        if (k == 0x240 || (from == -1 ? 0 : from == -2 ? k > 4095 || !wanted[k] : k < from || k >= to) || k + own > 65535 || done[k + own]) continue;     /* (every bank has 240) */
        done[k + own] = 1; a32(&o, s->n / 16); a32(&o, (r16(c) * 48000 + 2048) / 4096); a32(&o, r16(c + 2)); a32(&o, d.d[s->at + s->n - 15] >> 1 & 1); add(&o, d.d + s->at, s->n); put(&o, "A%x", k + own);
    }
}
static const u8 *section(data d, const char *name, u32 addr)
{
    const u32 at = r32(d.d + 0x20), n = r16(d.d + 0x30), names = r16(d.d + 0x32), s0 = r32(d.d + at + 40 * names + 16); u32 i;
    for (i = 0; i < n; i++) { const u8 *const s = d.d + at + 40 * i; if (!strcmp((const char *)d.d + s0 + r32(s), name)) return d.d + r32(s + 16) + addr - r32(s + 12); }
    stop("bad data on the disc"); return NULL;
}
static void sounds(const char *lang)
{
    static const char *const FLY[] = { "RBGR", "RBMI", "RFIG", "RJET", "RPAN", "RPEG", "RPRO", "RUFO", "RWAI", "RFRA", "RHAW" }; const u8 *const cues = section(needed(entry("SYSTEM.PS2", "\\IRX\\SOUNDCD.IRX"), "SOUNDCD.IRX"), ".data", 0x4b98);
    const int en = !strncmp(lang, "ENGLISH", 7); static const char *const GIRL[] = { "ENGLISHJ", "ENGLISHC", "ENGLISHH", "SPHAM" }; char s[64]; int i, k; u32 e;
    for (i = 0; i < 10 + N_OF(HEART) + N_OF(TIME); i++) {
        const u32 end = i < 10 ? u(0x3e9048 + 4 * i) : i < 10 + N_OF(HEART) ? HEART[i - 10] : TIME[i - 10 - N_OF(HEART)], scene = u(0x3e7910 + 0x4c * end); const char *const p = text(u(0x3b5680 + 12 * scene + 4)), *q = p, *l = p;
        while ((q = strstr(q, "\\AS"))) l = q += 3;
        const data d = rest(needed(entry("AS.PS2", "%s", l), p), 4);
        for (e = 0; e < r32(d.d + 8); e++) {
            const u8 *const r = d.d + r32(d.d + 12) + 12 * e; u32 o = r32(r + 8);
            if (r32(r) == 3) while (o + 16 <= d.n && r32(d.d + o) != NONE) { const u8 *const w = d.d + o; if (r32(w + 4) == 2 && r16(w + 12) == 0x4a9) wanted[u(0x3780d0 + 4 * r16(w + 14)) & 0xfff] = 1; if (!r32(w + 8)) break; o += 4 * r32(w + 8); }
        }
    }
    bank_of("ENDS.PAK", -2, 0, 0, cues); for (i = 0; i < N_OF(FLY); i++) { snprintf(s, sizeof s, "%s.PAK", FLY[i]); bank_of(s, -1, 0, 0, cues); }
    memset(wanted, 0, sizeof wanted); wanted[0xa8] = wanted[0xb0] = 1; bank_of("RES.PAK", -2, 0, 0, cues); bank_of("SPANISH\\PERO.PAK", 0xad, 0xae, 0, cues);
    for (k = 0; k < (en ? 4 : 1); k++) { snprintf(s, sizeof s, "%s\\HEC.PAK", en ? GIRL[k] : lang); bank_of(s, 0x1cf, 0x1d6, 0x1000 * k, cues); }    /* (in English each girl has her own voice, and OUTRUN2 SP's) */
    bank_of("PAS3.PAK", 0xa0, 0xa1, 0, cues); for (k = 0; k < 2; k++) { snprintf(s, sizeof s, "%s\\%s.PAK", en ? GIRL[0] : lang, k ? "TRC" : "PERR"); bank_of(s, -1, 0, 0, cues); }
    snprintf(s, sizeof s, "%s\\REWARD.PAK", en ? "ENGLISHC" : lang); bank_of(s, 0x16b, 0x16c, 0, cues);
    bank_of("Fe.PAK", 4, 0x165, 0, cues); bank_of("ENGLISHC\\SPRANK.PAK", 0x158, 0x159, 0, cues); bank_of("IGC.PAK", 0x52, 0x53, 0, cues); bank_of("ENGLISHC\\HAM_MIS\\PASS.PAK", 0xd8, 0xd9, 0, cues); bank_of("ENGLISHC\\HAM_MIS\\UFO.PAK", 0x1d8, 0x1d9, 0, cues); again();    /* (OUTRUN2 SP's menu, in English only: 0x210cd0; Heart Attack's hearts, the cars passed, and the UFOs) */
}

/* ---- the 2D animations: a list of scenes; a scene, its components; a component, its layers; a layer, its pictures or another
   component; pictures, a texture and its corners */
static block *sheet(data in_)
{
    const data H = rest(in_, 4); const u32 at = r32(H.d + 4), n = r32(H.d + 8); block *const b = NEW(block, 1); u32 k; size_t total = 16, to = 0; u8 *out;
    if (n > 4096 || at + 4 * (size_t)n > H.n) stop("bad data on the disc");
    b->head = get(56 * (size_t)(n + 128)); b->px = NEW(pix, n + 128); b->lin = NEW(pix, n + 128); b->al = NEW(alpha_t *, n + 128); b->nheads = n;
    for (k = 0; k < n; k++) { const size_t o = at + (size_t)r32(H.d + at + 4 * k); u32 *const h = b->head[k]; int psm; if (o + 56 > H.n) stop("bad data on the disc"); memcpy(h, H.d + o, 56); psm = h[11] >> 16 & 255; total += ((size_t)wide(b, k) * high(b, k) * (psm == 0 ? 32 : psm == 0x13 ? 8 : 4) / 8) + 1024; }
    b->d = out = get(total + 64); b->len = total;
    for (k = 0; k < n; k++) {
        u32 *const h = b->head[k]; const int psm = h[11] >> 16 & 255; const size_t size = (size_t)wide(b, k) * high(b, k) * (psm == 0 ? 32 : psm == 0x13 ? 8 : 4) / 8, want = (size_t)h[3] * 16, base = at; u8 *const o = out + 16 + to; size_t i = base + h[0], m = 0, p = base + h[1];
        if (h[11] & 0x8000) {                                   /* 0x165788: bytes as they are, copies of the last 4 KB, or one byte many times */
            int left = 0; u32 f = 0;
            while (m < want && i < H.n) {
                u32 a, c, back;
                if (!left) f = H.d[i++], left = 8;
                left--; f <<= 1;
                if (!(f & 256)) { if (m < size) o[m] = H.d[i]; m++; i++; continue; }
                a = H.d[i]; c = H.d[i + 1]; i += 2; back = a << 4 | c >> 4;
                if (back) { if (back > m) stop("bad data on the disc"); for (a = (c & 15) + 3; a; a--, m++) if (m < size) o[m] = o[m - back]; }
                else { if (i + 1 >= H.n) stop("bad data on the disc"); for (a = (c << 8 | H.d[i]) + 16; a; a--, m++) if (m < size) o[m] = H.d[i + 1]; i += 2; }
            }
        } else if (i < H.n) { m = want < size ? want : size; if (m > H.n - i) m = H.n - i; memcpy(o, H.d + i, m); }
        if (p < H.n) memcpy(o + size, H.d + p, H.n - p < 1024 ? H.n - p : 1024);
        h[0] = to; h[1] = to + size; to += size + 1024;
    }
    return b;
}
static const pix *flat(block *b, int t)                         /* the indices line by line */
{
    pix *const l = b->lin + t; const pix *const p = pixels(b, t); const u32 *const O = order(0, wide(b, t), high(b, t)); int i;
    if (l->n) return l;
    *l = *p; if (p->b) l->b = NEW(u8, p->n); else l->w = NEW(u32, p->n);
    if (p->b) for (i = 0; i < p->n; i++) l->b[O[i]] = p->b[i]; else for (i = 0; i < p->n; i++) l->w[O[i]] = p->w[i];
    return l;
}
static int sheet_add(block *b, int w, int h, rgba *pal, int npal, const u8 *rows, const u32 *words, int t)     /* a texture of our own; t: in place of that one, or -1 */
{
    const int k = t < 0 ? b->nheads++ : t, n = w * h; const u32 *const O = order(0, w, h); pix *const p = b->px + k; int i;
    memset(b->head[k], 0, 56); b->head[k][11] = (u32)__builtin_ctz(w) << 24; b->head[k][12] = __builtin_ctz(h); memset(b->lin + k, 0, sizeof(pix)); b->al[k] = NULL; memset(p, 0, sizeof *p); p->n = n; p->pal = pal; p->npal = npal;
    if (rows) { p->b = NEW(u8, n); for (i = 0; i < n; i++) p->b[i] = rows[O[i]]; } else { p->w = NEW(u32, n); for (i = 0; i < n; i++) p->w[i] = words[O[i]]; }
    return k;
}
typedef struct { int t, l, o; } spot;
static data frames(data d, int k, const spot *pieces, int n, int w, int h, int corner)     /* its scene k made anew: a picture for each piece */
{
    buf a = { 0 }; u32 at; int i; data r; add(&a, d.d, d.n); add(&a, NULL, -(a.n - 4) & 3); at = a.n - 4;
    a32(&a, 1); a32(&a, at + 8); a16(&a, 640); a16(&a, 480); af(&a, 0); af(&a, n); add(&a, NULL, 16); a32(&a, 1); a32(&a, at + 44);
    a16(&a, 0); a16(&a, n); a16(&a, 0); a16(&a, 4096); a32(&a, at + 120); a32(&a, 0); af(&a, corner ? 0 : w / 2.); af(&a, 0); af(&a, corner ? 0 : 320); af(&a, 0); af(&a, 100); af(&a, 100); af(&a, 0); af(&a, 100); add(&a, NULL, 24); a32(&a, 3);
    a32(&a, w); a32(&a, h); a32(&a, 1); a32(&a, n); a32(&a, at + 140); for (i = 0; i < n; i++) { a32(&a, pieces[i].t); af(&a, pieces[i].l); af(&a, pieces[i].o); af(&a, pieces[i].l + w); af(&a, pieces[i].o + h); }
    memcpy(a.d + 4 + 4 * k, &at, 4); r.d = get(a.n + 64); r.n = a.n; memcpy(r.d, a.d, a.n); free(a.d); return r;
}
typedef struct { u32 o, e, to; } span;
typedef struct { data a; LIST(span) runs; LIST(u32) links; LIST(u32) *used; } scan;
static u32 sw(const scan *s, u32 o) { if (o + 4 > s->a.n) stop("bad data on the disc"); return r32(s->a.d + o); }
static void run_(scan *s, u32 o, u32 n) { PUSH(s->runs) = (span){ o, o + n, 0 }; }
static void component(scan *s, u32 p, void *used)
{
    LIST(u32) *const U = used; u32 L, c, i, o, n; run_(s, p, 0x24); if (!sw(s, p + 0x20)) return;
    PUSH(s->links) = p + 0x20; o = sw(s, p + 0x20); n = sw(s, p + 0x1c); run_(s, o, 0x4c * n);
    for (L = o; L < o + 0x4c * n; L += 0x4c) {
        const u32 q = sw(s, L + 8), f = sw(s, L + 0x48);
        if (q) {
            PUSH(s->links) = L + 8;
            if (f & 1) { const u32 m = sw(s, q + 12), at = sw(s, q + 16); if (f & 8) stop("a mask"); run_(s, q, 20); PUSH(s->links) = q + 16; run_(s, at, 20 * m); for (i = 0; i < m; i++) PUSH(*U) = at + 20 * i; }
            else component(s, q, used);
        }
        if (sw(s, L + 12)) { PUSH(s->links) = L + 12; run_(s, sw(s, L + 12), 0x4c); }
        for (c = L + 0x30; c < L + 0x48; c += 4) if (sw(s, c)) { PUSH(s->links) = c; run_(s, sw(s, c), 6 + 8 * (int16_t)sw(s, sw(s, c))); }
    }
}
static int by_span(const void *a, const void *b) { return by_u32(a, b); }
static u32 shifted(const scan *s, u32 o) { int i = s->runs.n - 1; while (i > 0 && s->runs.d[i].o > o) i--; return s->runs.d[i].to + o - s->runs.d[i].o; }
static const int SIDES[] = { 8, 16, 32, 64, 128, 256 };
static int lengths(int n, int *out)                             /* a side in powers of two that carry a texel more at each end: the useful ones */
{
    int *const best = NEW(int, n + 1), *const pick = NEW(int, n + 1); int i, k, m = 0;
    for (i = 1; i <= n; i++) for (best[i] = 1 << 30, k = 0; k < 6; k++) {
        const int p = SIDES[k], r = i - p + 2 > 0 ? i - p + 2 : 0, c = p + 6 + best[r]; int a = i, b = i, less = c < best[i];
        if (c == best[i]) for (a = i, b = i;;) {                /* (alike: the one that begins with less) */
            const int pa = a == i ? p : pick[a], pb = pick[b], ua = a ? a < pa - 2 ? a : pa - 2 : -1, ub = b ? b < pb - 2 ? b : pb - 2 : -1;
            if (ua != ub) { less = ua < ub; break; }
            if (ua < 0) break;
            a = a - pa + 2 > 0 ? a - pa + 2 : 0; b = b - pb + 2 > 0 ? b - pb + 2 : 0;
        }
        if (less) best[i] = c, pick[i] = p;
    }
    for (i = n; i > 0; i = i - pick[i] + 2 > 0 ? i - pick[i] + 2 : 0) { if (m == 256) stop("bad data on the disc"); out[m++] = i < pick[i] - 2 ? i : pick[i] - 2; }
    return m;
}
static int side_for(int c) { int k = 0; while (k < 5 && SIDES[k] < c + 2) k++; return SIDES[k]; }
typedef struct { int t, box[4], fmt, w, h; u8 *d; u32 n; } piece2d;
typedef struct { int tex; double uv[4], part[4]; int more; } sprite;
typedef struct { LIST(piece2d) tex; LIST(sprite) spr; } sheet2d;
static int cut2d(sheet2d *Q, block *S, int t, const int *box)
{
    static const int ALL[4] = { 0, 0, 0, 0 }; piece2d *p; const alpha_t *a; int i, x, y;
    if (!box) box = ALL;
    for (i = 0; i < Q->tex.n; i++) if (Q->tex.d[i].t == t && !memcmp(Q->tex.d[i].box, box, 16)) return i;
    if (t >= S->nheads) stop("bad data on the disc");
    a = alphas(S, t); p = &PUSH(Q->tex); p->t = t; memcpy(p->box, box, 16); p->fmt = a->lo >= 240 ? 1 : cut_out(a) ? 0 : 2; p->w = box[2] ? box[2] : wide(S, t); p->h = box[2] ? box[3] : high(S, t); p->n = 2 * p->w * p->h;
    if (!box[2]) p->d = as_texels(pixels(S, t), p->fmt, 128);
    else {
        const pix *const l = flat(S, t); const int w = wide(S, t), h = high(S, t); u16 *const o = NEW(u16, p->w * p->h);
        for (y = 0; y < p->h; y++) for (x = 0; x < p->w; x++) { const int X = box[0] + x < 0 ? 0 : box[0] + x >= w ? w - 1 : box[0] + x, Y = box[1] + y < 0 ? 0 : box[1] + y >= h ? h - 1 : box[1] + y; o[twiddle(x, y, p->w < p->h ? p->w : p->h)] = texel(l->pal[IDX(l, Y * w + X)], p->fmt, 128); }
        p->d = (u8 *)o;
    }
    return Q->tex.n - 1;
}
static buf bank2d(int number, data ani, block *S, const int *want, int nwant)     /* those scenes of a bank with their textures; a big texture goes in tiles, only where its pictures are */
{
    scan s; LIST(u32) *const used = get(sizeof *used * nwant); sheet2d Q = { 0 }; typedef struct { double q[5]; int first; } key; LIST(key) K = { 0 }; LIST(u32) *lists;
    buf o = { 0 }, a = { 0 }, B = { 0 }, ls = { 0 }, tab = { 0 }; int nf = 0, i, j, k, m; u32 empty, at, head;
    memset(&s, 0, sizeof s); s.a = rest(ani, 4); while (sw(&s, 4 * nf)) nf++;
    lists = get(sizeof *lists * nf);
    for (i = 0; i < nwant; i++) { u32 f, n, p; if (want[i] >= nf) stop("bad data on the disc"); f = sw(&s, 4 * want[i]); n = sw(&s, f); p = sw(&s, f + 4); run_(&s, f, 8); PUSH(s.links) = f + 4; run_(&s, p, 0x24 * n); component(&s, p + 0x24 * (n - 1), used + i); }
    qsort(s.runs.d, s.runs.n, sizeof(span), by_span);
    for (i = m = 0; i < s.runs.n; i++) { if (m && s.runs.d[i].o <= s.runs.d[m - 1].e) { if (s.runs.d[i].e > s.runs.d[m - 1].e) s.runs.d[m - 1].e = s.runs.d[i].e; } else s.runs.d[m++] = s.runs.d[i]; }
    s.runs.n = m; empty = 4 * nf + 4; add(&a, NULL, empty + 8 + 0x24); at = 1; memcpy(a.d + empty, &at, 4); at = empty + 8; memcpy(a.d + empty + 4, &at, 4);
    for (i = 0; i < m; i++) { span *const r = s.runs.d + i; pad(&a, 4); r->to = a.n; if (r->e > s.a.n) stop("bad data on the disc"); add(&a, s.a.d + r->o, r->e - r->o); }
    for (i = 0; i < s.links.n; i++) { const u32 l = s.links.d[i], v = shifted(&s, sw(&s, l)); memcpy(a.d + shifted(&s, l), &v, 4); }
    for (i = 0; i < nf; i++) { u32 v = empty; for (k = 0; k < nwant; k++) if (want[k] == i) v = shifted(&s, sw(&s, 4 * i)); memcpy(a.d + 4 * i, &v, 4); }
    for (k = 0; k < nwant; k++) {
        for (i = 0; i < used[k].n; i++) used[k].d[i] = shifted(&s, used[k].d[i]);
        qsort(used[k].d, used[k].n, 4, by_u32);
        for (i = 0; i < used[k].n; i++) {
            const u32 p = used[k].d[i]; u32 t; double q[5]; int f;
            if (i && p == used[k].d[i - 1]) continue;
            t = r32(a.d + p); if (t == NONE) continue;
            t &= 0xffff; q[0] = t; for (j = 0; j < 4; j++) q[1 + j] = rf(a.d + p + 4 + 4 * j);
            for (j = 0; j < K.n; j++) if (K.d[j].q[0] == q[0] && K.d[j].q[1] == q[1] && K.d[j].q[2] == q[2] && K.d[j].q[3] == q[3] && K.d[j].q[4] == q[4]) break;
            if (j == K.n) {
                const double l = q[1], top = q[2], r = q[3], b = q[4]; int w, h; key *const n = &PUSH(K); memcpy(n->q, q, sizeof q); n->first = Q.spr.n;
                if ((int)t >= S->nheads) stop("bad data on the disc");
                w = wide(S, t); h = high(S, t);
                if (w * h <= 32768) { const int e = cut2d(&Q, S, t, NULL); PUSH(Q.spr) = (sprite){ e, { l / w, top / h, r / w, b / h }, { 0, 0, 1, 1 }, 0 }; }
                else {
                    int W[256], H[256], nw, nh, iu, iv, x, y; if (!(r - l > 0 && r - l < 4096 && b - top > 0 && b - top < 4096)) stop("bad data on the disc");
                    nw = lengths((int)ceil(r - l), W); nh = lengths((int)ceil(b - top), H);
                    for (y = iv = 0; iv < nh; y += H[iv++]) for (x = iu = 0; iu < nw; x += W[iu++]) {
                        const int box[4] = { (int)floor(l + x) - 1, (int)floor(top + y) - 1, side_for(W[iu]), side_for(H[iv]) }; const double x1 = least(r - l, x + W[iu]), y1 = least(b - top, y + H[iv]); const int e = cut2d(&Q, S, t, box);
                        PUSH(Q.spr) = (sprite){ e, { (l + x - box[0]) / box[2], (top + y - box[1]) / box[3], (l + x1 - box[0]) / box[2], (top + y1 - box[1]) / box[3] }, { x / (r - l), y / (b - top), x1 / (r - l), y1 / (b - top) }, 1 };
                    }
                    Q.spr.d[Q.spr.n - 1].more = 0;
                }
            }
            f = K.d[j].first; memcpy(a.d + p, &f, 4);
            do PUSH(lists[want[k]]) = Q.spr.d[f].tex; while (Q.spr.d[f++].more);
        }
    }
    pad(&a, 4); at = 48 + a.n;
    for (k = 0; k < nf; k++) {
        int n = 0; qsort(lists[k].d, lists[k].n, 4, by_u32); a32(&tab, at + 16 * Q.spr.n + 8 * nf + ls.n);
        for (i = 0; i < lists[k].n; i++) if (!i || lists[k].d[i] != lists[k].d[i - 1]) a16(&ls, lists[k].d[i]), n++;
        a32(&tab, n);
    }
    pad(&ls, 4); { const u32 end = at + 16 * Q.spr.n + tab.n + ls.n, more = (4 + Q.spr.n + 3) & ~3, h[11] = { number, nf, Q.spr.n, 48, a.n, at, at + 16 * Q.spr.n, end, 0, end, more }; add(&B, "SPR1", 4); add(&B, h, 44); }
    join(&B, &a); for (i = 0; i < Q.spr.n; i++) for (j = 0; j < 4; j++) af(&B, Q.spr.d[i].part[j]);
    join(&B, &tab); if (ls.n) join(&B, &ls);
    at = B.n; add(&B, "MAS1", 4); for (i = 0; i < Q.spr.n; i++) a8(&B, Q.spr.d[i].more);
    add(&B, NULL, -(B.n - at) & 3);
    { const u32 o0 = 48 + 16 * Q.tex.n, o1 = o0 + 24 * Q.spr.n, h[11] = { Q.tex.n, Q.spr.n, 0, 0, 0, 48, o0, o1, o1, o1, o1 }; head = (o1 + 16 + B.n + 31) & ~31; add(&o, "HUD1", 4); add(&o, h, 44); }
    for (at = i = 0; i < Q.tex.n; i++) { const piece2d *const p = Q.tex.d + i; a16(&o, p->w); a16(&o, p->h); a16(&o, p->fmt); a16(&o, 2); a32(&o, at + head); a32(&o, p->n); at += (p->n + 31) & ~31; }
    for (i = 0; i < Q.spr.n; i++) { a16(&o, Q.spr.d[i].tex); add(&o, NULL, 6); for (j = 0; j < 4; j++) af(&o, Q.spr.d[i].uv[j]); }
    a32(&o, NONE); a32(&o, NONE); a32(&o, NONE); a32(&o, NONE); join(&o, &B); add(&o, NULL, head - o.n);
    for (i = 0; i < Q.tex.n; i++) { add(&o, Q.tex.d[i].d, Q.tex.d[i].n); pad(&o, 32); }
    return o;
}
static data pictures(int number, const char *lang, block **S)   /* a bank's animations and its textures, in the language or in English */
{
    static const char KEY[] = "\\SPRANI\\ani_"; const u8 *p = elf.d, *const end = elf.d + elf.n; char name[64], c[2] = { lang[0], 0 }; int k = number - 0x20; data d; const char *const tail[] = { c, "E", "" }; int i;
    for (;;) {
        const u8 *q; size_t n; p = memmem(p, end - p, KEY, 12); if (!p) stop("another version of the program");
        for (q = p += 8, n = 0; q[n] == '_' || (q[n] >= '0' && q[n] <= '9') || ((q[n] | 32) >= 'a' && (q[n] | 32) <= 'z'); n++) ;
        if (n > 4 && n < 60 && !memcmp(q + n, ".sz", 3) && !k--) { memcpy(name, q, n); name[n] = 0; break; }
    }
    for (d.d = NULL, i = 0; i < 3 && !d.d; i++) d = entry("SPRITE.PS2", "\\spr_%s_%sxst.sz", name + 4, tail[i]);
    *S = sheet(needed(d, name)); return needed(entry("SPRANI.PS2", "\\%s.sz", name), name);
}
static void grades(const char *lang)
{
    static const struct { int number, n, want[12]; } G[] = { { 0x2b, 10, { 0x17, 0x18, 0x19, 0x1a, 0x1b, 0x1c, 0x1d, 0x50, 0x56, 0x62 } }, { 0x2c, 9, { 0x66, 0x89, 0x8a, 0x8b, 0x8c, 0x8d, 0x8e, 0x8f, 0xb9 } }, { 0x3e, 7, { 0, 1, 2, 3, 4, 5, 6 } }, { 0x40, 7, { 0, 1, 2, 3, 4, 5, 6 } }, { 0x41, 7, { 0, 1, 2, 3, 4, 5, 6 } }, { 0x3f, 7, { 0, 1, 2, 3, 4, 5, 6 } } };
    for (int i = 0; i < N_OF(G); i++) { block *S; const data a = pictures(G[i].number, lang, &S); buf o = bank2d(G[i].number, a, S, G[i].want, G[i].n); put(&o, "XG%02X", G[i].number); again(); }
}
typedef struct { int cw, ch, n, gap; const int8_t *met, *ker; } font_t;
static font_t font(int number)
{
    font_t f; int i; u32 q = 0;
    for (i = 0; i < 15; i++) if ((q = u(0x344d18 + 4 * i)) && (int)u(q) == number) break;
    if (i == 15) stop("another version of the program");
    f.met = (const int8_t *)prog(u(q + 4)); f.ker = u(q + 8) ? (const int8_t *)prog(u(q + 8)) : NULL; f.cw = u(q + 12) & 0xffff; f.ch = u(q + 12) >> 16; f.gap = (int)u(q + 20); f.n = u(q + 28) & 0xffff; return f;
}
static int step(const font_t *f, int k, int then) { return f->met[2 * k + 1] - (f->ker && then > 0 ? f->ker[f->n * k + then] : -f->gap) + f->gap; }
static int clearest(const pix *p) { int i, k = 0; for (i = 1; i < p->npal; i++) if (p->pal[i].a < p->pal[k].a) k = i; return k; }
static int words(int id, const char *lang, u8 *out, int size)
{
    char low[32]; int i, n = 0; data d; size_t o; for (i = 0; lang[i]; i++) low[i] = lang[i] | 32;
    low[i] = 0; d = needed(entry("TEXT.PS2", "\\%s.bin", !strncmp(lang, "ENGLISH", 7) ? "english_us" : low), "the texts"); if (d.n < 12 + 4 * (size_t)id) stop("bad data on the disc");
    for (o = r32(d.d + 8 + 4 * id); o + 1 < d.n && (d.d[o] || d.d[o + 1]) && n < size; o += 2) out[n++] = d.d[o];
    return n;
}
static void results(const char *lang)
{
    static const int GLYPH[2][5] = { { 0, 14, 95, 256, 128 }, { 1, 4, 12, 128, 128 } }, W1[] = { 0, 1, 0xf2 }, W2[] = { 0x5c }; block *S, *F; data ani = pictures(0x2c, lang, &S); buf o = { 0 }, left = { 0 }, more = { 0 }; int g, i, r; u8 t16[16] = { 0 };
    F = sheet(needed(entry("SPRITE.PS2", "\\spr_font_xst.sz"), "the letters"));
    for (g = 0; g < 2; g++) {
        const int number = GLYPH[g][1], n = GLYPH[g][2], w = GLYPH[g][3], h = GLYPH[g][4]; const font_t f = font(number); const pix *const p = flat(F, number); const int W = wide(F, number); u8 *const out = NEW(u8, w * h); spot at[96]; int t;
        memset(out, clearest(p), w * h);
        for (i = 0; i < n; i++) {
            const int k = g ? "0123456789'\""[i] - 32 : i + 1, x = i % (w / f.cw) * f.cw, y = i / (w / f.cw) * f.ch; at[i] = (spot){ 0, x, y }; a8(&left, f.met[2 * k]);
            for (r = 0; r < f.ch; r++) memcpy(out + w * (y + r) + x, p->b + W * (f.ch * (k >> 4) + r) + f.cw * (k & 15), f.cw);
            if (!g) for (t = 0; t < 96; t++) a8(&more, step(&f, k, t));
        }
        t = sheet_add(S, w, h, p->pal, p->npal, out, NULL, -1); for (i = 0; i < n; i++) at[i].t = t;
        ani = frames(ani, GLYPH[g][0], at, n, f.cw, f.ch, 1);
    }
    o = bank2d(0x2c, ani, S, W1, 3); put(&o, "XGRES"); join(&left, &more); words(982, lang, t16, 16); add(&left, t16, 16); put(&left, "RES");
    again(); ani = pictures(0x2b, lang, &S); o = bank2d(0x2b, ani, S, W2, 1); put(&o, "XG2BS"); again();
}
static double near_(double x, double y, double ax, double ay, double bx, double by) { const double k = least(1, most(0, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) * (bx - ax) + (by - ay) * (by - ay)))); return hypot(x - ax - k * (bx - ax), y - ay - k * (by - ay)); }
static rgba button(int x, int y)                                /* a point of a red button with an A, from its middle */
{
    const double r = hypot(x, y), ink = least(1, most(0, 1.9 - least(least(near_(x, y, -5, 6, 0, -7), near_(x, y, 5, 6, 0, -7)), near_(x, y, -3, 2, 3, 2)))), edge = least(1, most(0, 13.5 - r)), lit = r > 11.5 ? .6 : 1.1 - .018 * (y + 13);
    return (rgba){ (u8)(least(255, 226 * lit) * (1 - ink) + 255 * ink), (u8)(least(255, 46 * lit) * (1 - ink) + 255 * ink), (u8)(least(255, 40 * lit) * (1 - ink) + 255 * ink), (u8)(255 * edge) };
}
static int by_rgba(const void *a, const void *b) { return memcmp(a, b, 4); }
static void prize(const char *lang)
{
    static const int W[] = { 0, 1, 2, 3, 4 }; block *S, *F; data ani = pictures(0x42, lang, &S); const font_t f = font(4); const pix *p; int row, a, i, r, x, y, w, h, n = 0, m, sw_; spot lines[128]; buf o = { 0 }, table = { 0 }; u8 *out;
    F = sheet(needed(entry("SPRITE.PS2", "\\spr_font_xst.sz"), "the letters")); p = flat(F, 4); sw_ = wide(F, 4);
    for (row = 0; row < 9; row++) {
        int put_ = 0;
        for (a = 0; a < 2; a++) {
            const u32 q = 0x3ef508 + 72 * row + 12 * a, id = u(q), top = u(q + 4); u8 t[512]; int len, from = 0, to;
            if (id >> 31) continue;
            len = words(id, lang, t, sizeof t);
            for (i = 0; from <= len; i++, from = to + 1) {
                int s, e, space = (int)(f.cw * .3), k, c, left; for (to = from; to < len && t[to] != '\n'; to++) ;
                for (s = from; s < to && (t[s] == 32 || (t[s] >= 9 && t[s] <= 13)); s++) ;
                for (e = to; e > s && (t[e - 1] == 32 || (t[e - 1] >= 9 && t[e - 1] <= 13)); e--) ;
                for (;; space--) { for (x = 0, k = s; k < e; k++) x += t[k] == 32 ? space : step(&f, t[k] - 32, k + 1 < e ? t[k + 1] - 32 : -32); if (x <= 510 || space <= 6) break; }     /* (a line in German) */
                out = NEW(u8, 512 * 32); memset(out, clearest(p), 512 * 32); left = 256 - x / 2;
                for (x = 0, k = s; k < e; k++) {
                    if (t[k] == 32) { x += space; continue; }
                    c = t[k] - 32;
                    for (r = 0; r < f.ch && r < 32; r++) for (y = 0; y < f.cw; y++) { const int X = left + x - f.met[2 * c] + y; const u8 v = p->b[sw_ * (f.ch * (c >> 4) + r) + f.cw * (c & 15) + y]; if (X >= 0 && X < 512 && p->pal[v].a > p->pal[out[512 * r + X]].a) out[512 * r + X] = v; }
                    x += step(&f, c, k + 1 < e ? t[k + 1] - 32 : -32);
                }
                if (n == 128) stop("bad data on the disc");
                if (put_ < 8) a16(&table, n), a16(&table, top + 30 * i), put_ += 2;
                lines[n++] = (spot){ sheet_add(S, 512, 32, p->pal, p->npal, out, NULL, -1), 0, 0 };
            }
        }
        for (; put_ < 8; put_++) a16(&table, 0xffff);
    }
    { const pix *const q = flat(S, 2); rgba *px, *pal; u32 *idx; w = wide(S, 2); h = high(S, 2); px = NEW(rgba, w * h); pal = NEW(rgba, w * h); idx = NEW(u32, w * h);
        for (i = 0; i < w * h; i++) px[i] = q->pal[IDX(q, i)];
        for (y = 0; y < 29; y++) for (x = 0; x < 29; x++) px[y * w + x] = button(x - 14, y - 14);     /* the pad here has an A for the cross */
        memcpy(pal, px, 4 * w * h); qsort(pal, w * h, 4, by_rgba); for (i = m = 0; i < w * h; i++) if (!i || memcmp(pal + i, pal + m - 1, 4)) pal[m++] = pal[i];
        for (i = 0; i < w * h; i++) idx[i] = (rgba *)bsearch(px + i, pal, m, 4, by_rgba) - pal;
        sheet_add(S, w, h, pal, m, NULL, idx, 2); }
    o = bank2d(0x42, frames(ani, 2, lines, n, 512, 32, 0), S, W, 5); put(&o, "XG42"); put(&table, "WON"); again();
}

/* ---- the drivers of the rivals' cars, and what each car's glass adds of the reflection */
static void drivers(void)
{
    buf o = { 0 }; int t, i, g, k, n, most_ = 0; u8 glass[30];
    for (t = 0; t < 30; t++) {
        const u32 B = u(u(u(0x35ae08 + 68 * t))), key = u(B); block *b; nodes N; add(&o, prog(B + 0x20), 24);
        b = block_of(needed(entry("CARS.PS2", "\\%s", last_of(path_of(key >> 16))), "a car")); N = nodes_of(b, key & 0xffff); glass[t] = 0;
        for (i = 0; i < N.n; i++) for (g = 0; g < N.d[i].ngroups; g++) { i32 f, c; const look_t L = look_at(b, key & 0xffff, group(b, key & 0xffff, N.d[i].groups[g], &f, &c)); if (L.has && L.st && L.abe && L.add && L.m[3] < 1 && (int)(L.m[0] * 255) > glass[t]) glass[t] = (int)(L.m[0] * 255); }
        again();
    }
    for (i = 0; i < 9; i++) { k = u(0x40b388 + 4 * i) & 0xffff; a8(&o, k); if (k > most_) most_ = k; }
    add(&o, glass, 30); put(&o, "SEATS");
    for (n = 0; n < 7; n++) if (n != 1) {                       /* (1: the ones of the races between consoles) */
        const u32 key = u(0x40b2f8 + 20 * n); model M = { 0 }; block *const b = block_res(key >> 16);
        if (!n) for (t = 0; t <= most_; t++) model_texture(&M, b, t, 0, 0, 0);
        model_add(&M, b, key & 0xffff, 0, NULL, -1, 0); o = model_out(&M, 0); put(&o, "D%d", n); again();
    }
}

/* ---- the PowerVR's compressed textures: up to 256 squares of 2x2 texels, found by halving again and again the group whose
   squares differ most, at the mean of what varies most in it */
typedef struct { double err, mean; int first, k, n; int *ids; } grp_t;
/* how far two squares are */
#ifdef __ARM_NEON
#include <arm_neon.h>
static inline int apart(const int16_t *a, const int16_t *b)
{
    const int16x8_t e = vsubq_s16(vld1q_s16(a), vld1q_s16(b)), f = vsubq_s16(vld1q_s16(a + 8), vld1q_s16(b + 8));
    int32x4_t s = vmull_s16(vget_low_s16(e), vget_low_s16(e)); int32x2_t t;
    s = vmlal_s16(s, vget_high_s16(e), vget_high_s16(e)); s = vmlal_s16(s, vget_low_s16(f), vget_low_s16(f)); s = vmlal_s16(s, vget_high_s16(f), vget_high_s16(f));
    t = vadd_s32(vget_low_s32(s), vget_high_s32(s)); return vget_lane_s32(vpadd_s32(t, t), 0);
}
#else
static inline int apart(const int16_t *a, const int16_t *b) { int s = 0, j; for (j = 0; j < 16; j++) { const int e = a[j] - b[j]; s += e * e; } return s; }
#endif
/* The squares again, for a picture that has to be VQ: each one goes to the nearest of the 256 as it is seen (its colour times its
   alpha), and the 256 are made anew from those that chose them, some times over */
__attribute__((optimize("O3,fast-math"))) static void closer(const pix *p, int m, const u32 *quad, const double *W, int fmt, u16 *book, u8 *at)
{
    enum { N = 256, ROUNDS = 3 }; const int rt = fmt == 2 ? 15 : 31, gt = fmt == 2 ? 15 : fmt ? 63 : 31, a4 = fmt == 2 ? 15 : 1; typedef struct { int16_t v[16]; int sum, alpha; } spot_t; spot_t *const X = big(sizeof *X * m), Y[N]; float (*const S)[N][20] = big(sizeof *S); float *const off = big(4 * m); int order_[N], nearest[N], i, j, k, r, (*const between)[N] = big(sizeof *between * N); double before = 1e300; u16 *const best_book = big(8 * N); u8 *const best_at = big(m);
    for (i = 0; i < m; i++) for (X[i].sum = X[i].alpha = j = 0; j < 4; j++) { const rgba c = p->pal[quad[4 * i + j]]; const int a = fmt == 1 ? 255 : fmt ? c.a : c.a >= 128 ? 255 : 0; int16_t *const v = X[i].v + 4 * j; v[0] = c.r * a * 8 / 255; v[1] = c.g * a * 8 / 255; v[2] = c.b * a * 8 / 255; v[3] = fmt == 1 ? 0 : a * 8; X[i].sum += v[0] + v[1] + v[2] + v[3]; X[i].alpha += v[3]; }
    for (r = 0; r < ROUNDS; r++) {
        double all = 0; int none = 0; memset(S, 0, sizeof *S);
        if (r) for (i = 0; i < m; i++) {                        /* the 256 */
            float *const s = (*S)[at[i]]; const float w = W[i];
            for (j = 0; j < 4; j++) { const int16_t *const v = X[i].v + 4 * j; s[5 * j] += w * v[0]; s[5 * j + 1] += w * v[1]; s[5 * j + 2] += w * v[2]; s[5 * j + 3] += w * v[3]; s[5 * j + 4] += w; }
        }
        for (k = 0; k < N; k++) {
            const float *const s = (*S)[k];
            if (r && !s[4]) {                                   /* one that nobody chose goes to the square that is the farthest from its own */
                int far = 0; for (i = 1; i < m; i++) if (off[i] > off[far]) far = i;
                if (off[far] > 0) { off[far] = 0; none++; for (j = 0; j < 4; j++) { const rgba c = p->pal[quad[4 * far + j]]; book[4 * k + j] = texel((rgba){ (c.r * rt + 127) / 255 * 255 / rt, (c.g * gt + 127) / 255 * 255 / gt, (c.b * rt + 127) / 255 * 255 / rt, c.a }, fmt, 128); } }
            } else if (r) for (j = 0; j < 4; j++) {
                const float *const t = s + 5 * j; const float a = fmt == 1 ? t[4] * 2040 : t[3]; int q[4];
                for (i = 0; i < 3; i++) { const int top = i == 1 ? gt : rt; q[i] = a > 0 ? (int)(t[i] * top / a + .5f) : 0; if (q[i] > top) q[i] = top; }
                q[3] = (int)(t[3] / t[4] / 2040 * a4 + .5f);
                book[4 * k + j] = fmt == 1 ? q[0] << 11 | q[1] << 5 | q[2] : fmt == 0 ? q[3] << 15 | q[0] << 10 | q[1] << 5 | q[2] : q[3] << 12 | q[0] << 8 | q[1] << 4 | q[2];
            }
            for (Y[k].sum = Y[k].alpha = j = 0; j < 4; j++) {
                const u32 v = book[4 * k + j]; int16_t *const y = Y[k].v + 4 * j; const int a = fmt == 1 ? 255 : fmt ? (v >> 12) * 17 : v >> 15 ? 255 : 0, R_ = fmt == 2 ? (v >> 8 & 15) * 17 : fmt ? (v >> 11) * 255 / 31 : (v >> 10 & 31) * 255 / 31, G_ = fmt == 2 ? (v >> 4 & 15) * 17 : fmt ? (v >> 5 & 63) * 255 / 63 : (v >> 5 & 31) * 255 / 31, B_ = fmt == 2 ? (v & 15) * 17 : (v & 31) * 255 / 31;
                y[0] = R_ * a * 8 / 255; y[1] = G_ * a * 8 / 255; y[2] = B_ * a * 8 / 255; y[3] = fmt == 1 ? 0 : a * 8; Y[k].sum += y[0] + y[1] + y[2] + y[3]; Y[k].alpha += y[3];
            }
        }
        for (k = 0; k < N; k++) { for (i = k; i && Y[order_[i - 1]].sum > Y[k].sum; i--) order_[i] = order_[i - 1]; order_[i] = k; }
        { spot_t Z[N]; int up, down, lo, hi, mid; for (k = 0; k < N; k++) Z[k] = Y[order_[k]];
        for (k = 0; k < N; k++) for (nearest[k] = 0x7fffffff, j = 0; j < N; j++) { const int d = apart(Y[k].v, Z[j].v); between[k][j] = d; if (order_[j] != k && d < nearest[k]) nearest[k] = d; }
        for (i = 0; i < m; i++) {                               /* by the sum of all, out from its own: no nearer than that difference says (its square, a sixteenth) */
            const int16_t *const x = X[i].v; const int sum = X[i].sum, alpha = X[i].alpha; int best = 1, who = at[i];
            best += apart(x, Y[who].v);
            if (nearest[who] < 4 * (best - 1)) {              /* else the others are farther from its own than twice what it is */
            const int *const from = between[who], first = 4 * (best - 1);
            for (lo = 0, hi = N; lo < hi;) { mid = (lo + hi) >> 1; if (Z[mid].sum < sum) lo = mid + 1; else hi = mid; }
            for (up = lo, down = lo - 1; up < N || down >= 0;) {
                const int du = up < N ? Z[up].sum - sum : 1 << 20, dd = down >= 0 ? sum - Z[down].sum : 1 << 20, near = du < dd ? du : dd; int d = 0, da, dc;
                if ((near >> 4) * (long long)near >= best) break;
                k = du < dd ? up++ : down--; if (from[k] >= first) continue; da = Z[k].alpha - alpha; dc = Z[k].sum - sum - da; if (dc * dc + 3 * da * da >= 12 * best) continue;
                d = apart(x, Z[k].v);
                if (d < best) best = d, who = order_[k];
            } }
            at[i] = who; off[i] = (best - 1) * (float)W[i]; all += off[i];
        } }
        if (all < before) memcpy(best_book, book, 8 * N), memcpy(best_at, at, m);
        if (all > before * .99 && !none) break;
        if (all < before) before = all;
    }
    memcpy(book, best_book, 8 * N); memcpy(at, best_at, m); free(X); free(S); free(off); free(best_book); free(best_at); free(between);
}
static int squares(const pix *p, int n, int fmt, u8 **out, u32 *size_, u32 *more, int must)     /* must: with 256 squares and however far they are */
{
    static const int TOP[3][4] = { { 31, 31, 31, 1 }, { 31, 63, 31, 1 }, { 15, 15, 15, 15 } }; const int *const top = TOP[fmt]; const int size = n >= 1024 || must ? 256 : (((n / 4 + 3) & ~3)) > 16 ? ((n / 4 + 3) & ~3) : 16, nc = fmt != 1 ? 10 : 6; int i, j, k, m = 0, ng = 0, sz; u32 mask = 1, *quad, *slot, *of; double *W, (*F)[10], off = 0; grp_t G[256]; u8 *at; u16 *book; int *tmp;
    while (mask < 4u * n) mask *= 2;
    quad = big(16 * n); of = big(4 * n); slot = calloc(mask--, 4); W = calloc(n, 8);
    for (i = 0; i < n; i++) {
        u32 q[4], h; for (j = 0; j < 4; j++) q[j] = IDX(p, 4 * i + j);
        for (h = (q[0] * 0x9e3779b1u ^ q[1] * 0x85ebca77u ^ q[2] * 0xc2b2ae3du ^ q[3] * 0x27d4eb2fu), h = (h ^ h >> 15) & mask; slot[h]; h = (h + 1) & mask) if (!memcmp(quad + 4 * (slot[h] - 1), q, 16)) break;
        if (!slot[h]) { memcpy(quad + 4 * m, q, 16); slot[h] = ++m; }
        of[i] = slot[h] - 1; W[of[i]]++;
    }
    F = big(sizeof *F * m);
    for (i = 0; i < m; i++) { double U = 0, V = 0; for (j = 0; j < 4; j++) { const rgba c = p->pal[quad[4 * i + j]]; F[i][j] = (c.r + c.g + c.b) * 115.; U += (c.r - c.b) * 71.; V += (c.r - 2 * c.g + c.b) * 41.; F[i][6 + j] = c.a * 200.; } F[i][4] = U; F[i][5] = V; }
    tmp = big(4 * m);
#define GROUP(g) do { grp_t *const g_ = (g); double t_ = 0, s_[10] = { 0 }, e_[10] = { 0 }, b_ = 0; int a_, c_; g_->err = g_->mean = 0; g_->k = 0; \
        for (a_ = 0; a_ < g_->n; a_++) { const int d_ = g_->ids[a_]; const double w_ = W[d_]; t_ += w_; for (c_ = 0; c_ < nc; c_++) { const double x_ = w_ * F[d_][c_]; s_[c_] += x_; e_[c_] += x_ * F[d_][c_]; } } \
        for (c_ = 0; c_ < nc; c_++) { const double v_ = e_[c_] - s_[c_] * s_[c_] / t_; g_->err += v_; if (v_ > b_) b_ = v_, g_->k = c_, g_->mean = s_[c_] / t_; } g_->err = -g_->err; g_->first = g_->ids[0]; } while (0)
#define LESS(a, b) ((a).err < (b).err || ((a).err == (b).err && (a).first < (b).first))
    { int *const ids = big(4 * m); for (i = 0; i < m; i++) ids[i] = i; G[0].ids = ids; G[0].n = m; GROUP(G); ng = 1;
        while (ng < size && G[0].err < -40000) {                /* (Python's heapq, step by step: the order it leaves them in is the file's) */
            const grp_t g = G[0]; grp_t half[2], x; int a = 0, b = 0, c, q, pos;
            x = G[--ng];
            if (ng) {
                for (pos = 0, c = 1; c < ng; c = 2 * pos + 1) { if (c + 1 < ng && !LESS(G[c], G[c + 1])) c++; G[pos] = G[c]; pos = c; }
                for (; pos > 0 && LESS(x, G[(pos - 1) >> 1]); pos = (pos - 1) >> 1) G[pos] = G[(pos - 1) >> 1];
                G[pos] = x;
            }
            for (i = 0; i < g.n; i++) if (F[g.ids[i]][g.k] > g.mean) tmp[a++] = g.ids[i]; else g.ids[b++] = g.ids[i];
            if (!a || !b) stop("a texture");
            memcpy(g.ids + b, tmp, 4 * a); half[0].ids = g.ids + b; half[0].n = a; half[1].ids = g.ids; half[1].n = b;
            for (q = 0; q < 2; q++) { GROUP(half + q); for (pos = ng++; pos > 0 && LESS(half[q], G[(pos - 1) >> 1]); pos = (pos - 1) >> 1) G[pos] = G[(pos - 1) >> 1]; G[pos] = half[q]; }
        }
        sz = n < 1024 && !must ? (((ng + 3) & ~3)) > 16 ? ((ng + 3) & ~3) : 16 : 256; *size_ = 8 * sz + n; *out = calloc(1, *size_ + 1); book = (u16 *)*out; at = big(m);
        double *const term = big(8 * (m + 1));
        for (k = 0; k < ng; k++) {
            double t = 0; for (i = 0; i < G[k].n; i++) t += W[G[k].ids[i]], at[G[k].ids[i]] = k + 256 - sz;
            for (j = 0; j < 4; j++) {
                double s = 0, v[4] = { 0 }; int q[4], nt = 0;
                for (i = 0; i < G[k].n; i++) { const int d = G[k].ids[i]; const rgba c = p->pal[quad[4 * d + j]]; const double w = fmt != 1 ? W[d] * c.a : W[d]; s += w; v[0] += w * c.r; v[1] += w * c.g; v[2] += w * c.b; }
                for (i = 0; i < 3; i++) v[i] = s ? v[i] / s : 0;
                v[3] = fmt != 1 ? s / t : 255;
                for (i = 0; i < 4; i++) q[i] = (int)(v[i] * top[i] / 255 + .5);
                *book++ = fmt == 1 ? q[0] << 11 | q[1] << 5 | q[2] : fmt == 0 ? q[3] << 15 | q[0] << 10 | q[1] << 5 | q[2] : q[3] << 12 | q[0] << 8 | q[1] << 4 | q[2];
                for (i = 0; i < G[k].n; i++) { const int d = G[k].ids[i]; const rgba c = p->pal[quad[4 * d + j]]; if (fmt == 1 || c.a >= 128) { const double x = c.r - v[0], y = c.g - v[1], z = c.b - v[2]; term[nt++] = W[d] * (x * x + y * y + z * z); } }
                off += fsum(term, nt);
            }
        }
        free(term); free(ids); }
    if (must) closer(p, m, quad, W, fmt, (u16 *)*out, at);
    for (i = 0; i < n; i++) (*out)[8 * sz + i] = at[of[i]];
    free(quad); free(of); free(slot); free(W); free(F); free(tmp); free(at); *more = 0x100 | (u32)(sz - 1) << 16;
    if (off > 81. * 12 * n && !must) { free(*out); *out = NULL; return 0; }
    return 1;
}
static u8 *packed(const pix *p, int w, int h, int fmt, u32 *size, u32 *more)     /* the texels, padded; as they are if they are few or would be off by more than 9 of 255 */
{
    static struct { u64 h; int w, fmt; u8 *d; u32 n, more; } seen[1024]; static int n; u8 *o; u32 m = 0, z = 2 * p->n; const u8 *d = NULL; int i;
    if (w * h >= 1024 && w >= 8 && h >= 8) {
        const u64 k = mix(p->pal, 4 * p->npal) * 3 ^ (p->b ? mix(p->b, p->n) : mix(p->w, 4 * p->n));
        for (i = 0; i < n && !(seen[i].h == k && seen[i].w == w && seen[i].fmt == fmt); i++) ;
        if (i == n) { if (n == 1024) stop("too many textures"); seen[i].h = k; seen[i].w = w; seen[i].fmt = fmt; squares(p, w * h / 4, fmt, &seen[i].d, &seen[i].n, &seen[i].more, 0); n++; }
        if (seen[i].d) d = seen[i].d, z = seen[i].n, m = seen[i].more;
    }
    if (!d) d = as_texels(p, fmt, 128);
    *size = (z + 31) & ~31; *more = m; o = get(*size); memcpy(o, d, z); return o;
}
static const pix *all_round(block *b, int t)                    /* the reflection's picture with the colour of its edge all around, and no alpha */
{
    const pix *const p = pixels(b, t), *const l = flat(b, t); const int w = wide(b, t), h = high(b, t), s = w < h ? w : h; pix *const o = NEW(pix, 1); int i, x, y, n = 0; double sx = 0, sy = 0, r = 0;
    o->n = p->n; o->npal = p->npal; o->pal = NEW(rgba, p->npal); o->w = NEW(u32, p->n); for (i = 0; i < p->npal; i++) o->pal[i] = p->pal[i], o->pal[i].a = 255;
    for (y = 0; y < h; y++) for (x = 0; x < w; x++) if (l->pal[IDX(l, y * w + x)].a >= 128) n++, sx += x, sy += y;
    if (n) { sx /= n; sy /= n; }
    for (y = 0; y < h; y++) for (x = 0; x < w; x++) if (l->pal[IDX(l, y * w + x)].a >= 128) r = most(r, (x - sx) * (x - sx) + (y - sy) * (y - sy));
    r = .97 * sqrt(r);
    for (y = 0; y < h; y++) for (x = 0; x < w; x++) {
        int X = x, Y = y; if (n && n < w * h && l->pal[IDX(l, y * w + x)].a < 128) { const double d = most(hypot(x - sx, y - sy), 1e-6); X = (int)least(w - 1, most(0, rint(sx + (x - sx) * r / d))); Y = (int)least(h - 1, most(0, rint(sy + (y - sy) * r / d))); }
        o->w[twiddle(x, y, s)] = IDX(l, Y * w + X);
    }
    return o;
}
static void kind_of(const alpha_t *a, int *fmt, int *li) { if (a->lo >= 240 || a->hi - a->lo < 64) *fmt = 1, *li = 0; else if (cut_out(a)) *fmt = 0, *li = 1; else *fmt = 2, *li = 2; }
static double SUN[3];
static double lit(const double *n) { return .7 + .3 * least(1, fabs(n[0] * SUN[0] + n[1] * SUN[1] + n[2] * SUN[2])); }
static u32 argb(double r, double g, double b, int a, double k) { return (u32)a << 24 | byte_of(r * k) << 16 | byte_of(g * k) << 8 | byte_of(b * k); }

/* ---- the 15 tuned cars: 0x128 bytes of the table at LAYOUT (its pieces and where they go), a list of paints and a block of
   CARS.PS2. The race's light one takes the vertices that TUNED.DAT lists */
#define LAYOUT 0x3d4ba0
enum { BODY, STEER, WING, LAMPS, CALIPER, HUB = 8, SHADOW = 12, INSIDE };
enum { TAIL = 1, NIGHT, BRAKE, FRONT, DISC, HOT, CABIN };
enum { PAINT = 1, SHINE, ADDED };
typedef struct { int li, t, group, piece, what, sl; u32 dif; } klook;
typedef struct { double p[3], uv[2], n[3]; u32 c; } cvert;
typedef struct { klook k; int at, n; const u16 *ids; int far, seq, to; } crun;
typedef struct { int a, b, c; double n[3], e; int alive; int *mine; double *h; int nmine; } face_t;
typedef LIST(face_t) faces_t;
typedef struct { double (*v)[3]; int n; faces_t f; } hull_t;
typedef struct { u32 key; u32 c[8]; } paint_t;
typedef struct { const void *b; int t, how, two, to, li; } ckey;
typedef struct { u32 at; int m; u32 own; LIST(paint_t) paints; LIST(ckey) key; LIST(tex_t) tex; LIST(cvert) v; LIST(crun) runs; LIST(hull_t) hulls; buf solid; int nsolid; } car_t;
static double cf(const car_t *c, u32 o) { return rf(prog(c->at + o)); }
static int car_texture(car_t *C, block *b, int t, int how, int *li)     /* how: 0 as it is; for the reflection's round picture: 1 full, 2 to add (without its alpha), 3 to mix (with it) */
{
    const int h2 = how == 2 ? 1 : how, two = how >= 2; int i, fmt, l; u32 more; ckey *k; tex_t *T;
    for (i = 0; i < C->key.n; i++) { k = C->key.d + i; if (k->b == b && k->t == t && k->how == h2 && k->two == two) { *li = k->li; return k->to; } }
    kind_of(alphas(b, t), &fmt, &l); if (how == 1 || how == 2) fmt = 1, l = 0;
    if (two) l = 2;
    T = &PUSH(C->tex); T->w = wide(b, t); T->h = high(b, t); T->li = l; T->d = packed(how == 1 || how == 2 ? all_round(b, t) : pixels(b, t), T->w, T->h, fmt, &T->n, &more); T->fmt = fmt | more;
    PUSH(C->key) = (ckey){ b, t, h2, two, C->tex.n - 1, l }; *li = l; return C->tex.n - 1;
}
static void car_strip(car_t *C, block *b, const strip *s, const double *M, int group_, int piece, int sl, int t1, int t2, u32 flags, const double *dif, const double *esp, const double *emi, int alpha)
{
    const attr *const A = s->at + 8, *uv, *N0; const int n = A->n; int i, j, li = 0, tex = -1; cvert *V; double (*W)[3]; klook k; u32 one = 0; enum { ONE, PAINTED, PLAIN, WHITE } how; double p[3] = { 0 };
    if (n < 3 || !finite_all(A)) return;
    uv = uv_of(s, n); N0 = has(s, 0x69, n); V = NEW(cvert, n); W = get(24 * n);
    for (i = 0; i < n; i++) {
        double q[3] = { 0 }; if (N0) for (j = 0; j < 3; j++) q[j] = N0->v[N0->vn * i + j] / 32768;
        for (j = 0; j < 3; j++) W[i][j] = M ? q[0] * M[j] + q[1] * M[4 + j] + q[2] * M[8 + j] : q[j];
        if (M && piece == BODY) moved(M, A->v + 3 * i, V[i].p), memcpy(V[i].n, W[i], 24); else memcpy(V[i].p, A->v + 3 * i, 24), memcpy(V[i].n, q, 24);
        if (uv) V[i].uv[0] = uv->v[uv->vn * i] / 4096, V[i].uv[1] = uv->v[uv->vn * i + 1] / 4096;
    }
    memset(&k, 0, sizeof k); how = ONE;
    if (sl >= 0 && t2 >= 0 && t2 != t1) { tex = car_texture(C, b, t2, 1, &li); li = 0; one = argb(esp[0], esp[1], esp[2], 255, 1); k.what = SHINE; k.sl = sl; }
    else if (sl >= 0) { const u32 c = C->paints.d[sl].c[0]; p[0] = (c >> 16 & 255) * dif[0] / 255; p[1] = (c >> 8 & 255) * dif[1] / 255; p[2] = (c & 255) * dif[2] / 255; how = PAINTED; k.what = PAINT; k.sl = sl; }
    else if (t1 >= 0 && !uv) { const int plus = flags & 0x800 && alpha >= 250, mixed = alpha < 250; tex = car_texture(C, b, t1, plus ? 2 : mixed ? 3 : 1, &li); li = plus || mixed ? 2 : 0; one = argb(esp[0], esp[1], esp[2], mixed ? alpha : 255, 1); k.what = plus ? ADDED : SHINE; k.sl = -1; k.dif = argb(dif[0], dif[1], dif[2], 255, 1); }
    else if (t1 < 0) li = alpha >= 250 ? 0 : 2, how = PLAIN;
    else tex = car_texture(C, b, t1, 0, &li), how = WHITE;
    for (i = 0; i < n; i++) {
        const double l = how == ONE ? 0 : lit(how == WHITE ? V[i].n : W[i]);
        V[i].c = how == ONE ? one : how == PAINTED ? argb(p[0], p[1], p[2], 255, l) : how == PLAIN ? argb(dif[0] * l + emi[0], dif[1] * l + emi[1], dif[2] * l + emi[2], alpha, 1) : argb(255, 255, 255, 255, l);
    }
    k.li = li; k.t = tex; k.group = group_; k.piece = piece;
    for (i = 2; i < n;) { const int a = i - 2; if (s->hid[i]) { i++; continue; } while (i < n && !s->hid[i]) i++; PUSH(C->runs) = (crun){ k, C->v.n, i - a }; for (j = a; j < i; j++) PUSH(C->v) = V[j]; }
}
static void car_piece(car_t *C, u32 key, const double *M, int group_, int piece)
{
    block *b; nodes N; int r, i, g, k; if (key == NONE) return;
    b = block_res(key >> 16); r = key & 0xffff; N = nodes_of(b, r);
    for (i = 0; i < N.n; i++) for (g = 0; g < N.d[i].ngroups; g++) {
        i32 first, n, row; const i32 e = group(b, r, N.d[i].groups[g], &first, &n); look_t L = look_at(b, r, e); int t2 = e >= 0 && e < (i32)cnt(b, r, 4) ? s32(in(b, off(b, r, 4) + 36 * (size_t)e, 24) + 20) : -1, sl = -1; double dif[4], esp[3], emi[3];
        if (!L.has) for (k = 0; k < 16; k++) L.m[k] = 1;
        for (k = 0; k < 4; k++) dif[k] = 256 * L.m[k];
        for (k = 0; k < 3; k++) esp[k] = 256 * L.m[8 + k], emi[k] = 256 * L.m[12 + k];
        if (t2 >= b->nheads) t2 = -1;
        if (L.t >= 0 && key >> 16 == C->own) for (k = 0; k < C->paints.n; k++) if (C->paints.d[k].key == (C->own << 16 | (u32)L.t)) sl = k;
        for (row = first; row < first + n; row++) { const u32 flags = r32(row_at(b, r, row)); const strips S = strips_of(b, r, row, 0); for (k = 0; k < S.n; k++) car_strip(C, b, S.d + k, M, group_, piece, sl, L.t, t2, flags, dif, esp, emi, (int)least(255, dif[3])); }
    }
}
static void place(double *M, int axis, double a, double x, double y, double z)     /* a turn (axis 0 or 2; -1 none) and then a place */
{
    double T[16] = { 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1 }, S[16] = { 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, x, y, z, 1 }; const double c = cos(a), s = sin(a);
    if (axis < 0) { memcpy(M, S, sizeof S); return; }
    if (axis == 0) T[5] = c, T[6] = s, T[9] = -s, T[10] = c; else T[0] = c, T[1] = s, T[4] = -s, T[5] = c;
    times(M, T, S);
}
/* what casts its shadow: closed meshes, here cut into convex pieces (the engine's shadow needs them so) */
static double rounded(double v, double ten, int digits)         /* Python's round(v, digits) */
{
    const double x = v * ten, r = rint(x); char s[64];
    if (fabs(fabs(x - r) - .5) > 1e-4) return r / ten;
    snprintf(s, sizeof s, "%.*f", digits, v); return strtod(s, NULL);
}
static double dot3(const double *a, const double *b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
static double len2(const double *a) { return a[0] * a[0] + a[1] * a[1] + a[2] * a[2]; }
static void normal(double (*P)[3], int a, int b, int c, double *o) { double x[3], y[3]; int k; for (k = 0; k < 3; k++) x[k] = P[b][k] - P[a][k], y[k] = P[c][k] - P[a][k]; cross3(x, y, o); }
static int face(faces_t *F, double (*P)[3], int i, int j, int k, int *left, int n)     /* a face, and which of those points are over it; the rest stay */
{
    face_t *const f = &PUSH(*F); double m[3], s; int q, r = 0; normal(P, i, j, k, m); s = sqrt(len2(m)); if (!s) s = 1;
    f->a = i; f->b = j; f->c = k; f->alive = 1; for (q = 0; q < 3; q++) f->n[q] = m[q] / s;
    f->e = dot3(f->n, P[i]); f->mine = NEW(int, n + 1); f->h = NEW(double, n + 1); f->nmine = 0;
    for (q = 0; q < n; q++) { const double h = dot3(f->n, P[left[q]]) - f->e; if (h > 1e-6) f->mine[f->nmine] = left[q], f->h[f->nmine++] = h; else left[r++] = left[q]; }
    return r;
}
static int by_edge(const void *a, const void *b) { const int *const x = a, *const y = b; return x[0] != y[0] ? x[0] - y[0] : x[1] - y[1]; }
static int hull(double (*P)[3], int n, faces_t *out)
{
    int a = 0, b = 0, c = 0, d = 0, i, j, k, q, nl = 0, *left = NEW(int, n + 1), t; double best, v, m[3], N[3], l; faces_t F = { NULL, 0, 0 };
#define FAR(var, expr) for (best = -1, i = 0; i < n; i++) { v = (expr); if (v > best) best = v, var = i; }
#define GAP(p, r) ({ const double *const p_ = (p), *const r_ = (r); const double g_[3] = { p_[0] - r_[0], p_[1] - r_[1], p_[2] - r_[2] }; len2(g_); })
    FAR(a, GAP(P[i], P[0])) FAR(b, GAP(P[i], P[a])) FAR(c, ({ normal(P, a, b, i, m); len2(m); })) normal(P, a, b, c, N); l = sqrt(len2(N)); if (l < 1e-9) return 0;
    FAR(d, fabs(SUM(N[0] * (P[i][0] - P[a][0]), N[1] * (P[i][1] - P[a][1]), N[2] * (P[i][2] - P[a][2])) / l)) if (best < 1e-6) return 0;
    for (i = 0; i < n; i++) if (i != a && i != b && i != c && i != d) left[nl++] = i;
    { const int T[4][4] = { { a, b, c, d }, { a, b, d, c }, { a, c, d, b }, { b, c, d, a } };
        for (t = 0; t < 4; t++) { i = T[t][0]; j = T[t][1]; k = T[t][2]; q = T[t][3]; normal(P, i, j, k, m); if (SUM(m[0] * (P[q][0] - P[i][0]), m[1] * (P[q][1] - P[i][1]), m[2] * (P[q][2] - P[i][2])) < 0) nl = face(&F, P, i, j, k, left, nl); else nl = face(&F, P, i, k, j, left, nl); } }
    for (;;) {
        int (*E)[2], ne = 0, top, had = F.n; double h;
        for (t = 0; t < F.n && !(F.d[t].alive && F.d[t].nmine); t++) ;
        if (t == F.n) break;
        for (top = F.d[t].mine[0], h = F.d[t].h[0], i = 1; i < F.d[t].nmine; i++) if (F.d[t].h[i] > h || (F.d[t].h[i] == h && F.d[t].mine[i] > top)) h = F.d[t].h[i], top = F.d[t].mine[i];
        for (i = 0, k = 0, nl = 0; i < had; i++) if (F.d[i].alive && dot3(F.d[i].n, P[top]) - F.d[i].e > 1e-6) k++;
        E = get(24 * (k + 1));
        for (i = 0; i < had; i++) if (F.d[i].alive && dot3(F.d[i].n, P[top]) - F.d[i].e > 1e-6) {
            face_t *const f = F.d + i; f->alive = 0; E[ne][0] = f->a; E[ne++][1] = f->b; E[ne][0] = f->b; E[ne++][1] = f->c; E[ne][0] = f->c; E[ne++][1] = f->a;
            for (q = 0; q < f->nmine; q++) if (f->mine[q] != top) left[nl++] = f->mine[q];
        }
        qsort(E, ne, 8, by_edge);
        for (i = 0; i < ne; i++) { const int back[2] = { E[i][1], E[i][0] }; if ((i && !by_edge(E[i], E[i - 1])) || bsearch(back, E, ne, 8, by_edge)) continue; nl = face(&F, P, E[i][0], E[i][1], top, left, nl); }
    }
    for (i = k = 0; i < F.n; i++) if (F.d[i].alive) F.d[k++] = F.d[i];
    F.n = k; *out = F; return k;
}
static int signed7(double v) { v = rint(127 * v); return v > 127 ? 127 : v < -127 ? -127 : (int)v; }
static void edges(buf *o, const hull_t *H)
{
    typedef struct { int x, y, n; const double *a, *b; } edge; edge *const E = NEW(edge, 3 * H->f.n + 1); int *const at = NEW(int, H->n), ne = 0, used = 0, i, j, k;
    for (i = 0; i < H->f.n; i++) {
        const face_t *const f = H->f.d + i; const int t[4] = { f->a, f->b, f->c, f->a }; at[f->a] = at[f->b] = at[f->c] = 1;
        for (k = 0; k < 3; k++) {
            for (j = 0; j < ne && !(E[j].x == t[k + 1] && E[j].y == t[k]); j++) ;
            if (j < ne) { if (++E[j].n == 2) E[j].b = f->n; continue; }
            for (j = 0; j < ne && !(E[j].x == t[k] && E[j].y == t[k + 1]); j++) ;
            E[j] = (edge){ t[k], t[k + 1], 1, f->n, NULL }; if (j == ne) ne++;
        }
    }
    for (i = 0; i < H->n; i++) at[i] = at[i] ? used++ : -1;
    a32(o, used); a32(o, ne); for (i = 0; i < H->n; i++) if (at[i] >= 0) for (k = 0; k < 3; k++) af(o, H->v[i][k]);
    for (i = 0; i < ne; i++) { a16(o, at[E[i].x]); a16(o, at[E[i].y]); for (k = 0; k < 3; k++) a8(o, signed7(E[i].a[k])); a8(o, E[i].n); for (k = 0; k < 3; k++) a8(o, E[i].b ? signed7(E[i].b[k]) : 0); a8(o, 0); }
}
typedef struct { double p[3]; } pt;
typedef LIST(pt) pts;
static void crossing(pts *Q, const pt *P, int (*T)[3], int n, double z)
{
    for (int i = 0; i < n; i++) for (int e = 0; e < 3; e++) {
        const double *const a = P[T[i][e]].p, *const b = P[T[i][(e + 1) % 3]].p, za = a[2] - z, zb = b[2] - z;
        if (za * zb < 0) { const double k = za / (za - zb); pt q; for (int j = 0; j < 3; j++) q.p[j] = a[j] + (b[j] - a[j]) * k; PUSH(*Q) = q; }
    }
}
static int by_double(const void *a, const void *b) { const double x = *(const double *)a, y = *(const double *)b; return x < y ? -1 : x > y; }
static void solids(car_t *C, u8 **cuts, int ncuts)
{
    int turn = 0, w, i, j, k; static const int WHERE[2] = { 8, 16 };
    for (w = 0; w < 2; w++) {
        const u32 key = u(C->at + WHERE[w]); block *b; nodes N; int r, g, *up, *seq, *root_, nr = 0; LIST(pt) P = { 0 }; typedef int tri[3]; LIST(tri) T = { 0 };
        if (key == NONE) continue;
        b = block_res(key >> 16); r = key & 0xffff; N = nodes_of(b, r);
        for (i = 0; i < N.n; i++) for (g = 0; g < N.d[i].ngroups; g++) {
            i32 first, n, row; group(b, r, N.d[i].groups[g], &first, &n);
            for (row = first; row < first + n; row++) { const strips S = strips_of(b, r, row, 0); for (k = 0; k < S.n; k++) {
                const strip *const s = S.d + k; const int m = s->at[8].n; int *const ids = NEW(int, m);
                for (j = 0; j < m; j++) { pt q; int e; for (e = 0; e < 3; e++) q.p[e] = rounded(s->at[8].v[3 * j + e], 1e4, 4); for (e = 0; e < P.n && !(P.d[e].p[0] == q.p[0] && P.d[e].p[1] == q.p[1] && P.d[e].p[2] == q.p[2]); e++) ; if (e == P.n) PUSH(P) = q; ids[j] = e; if (j >= 2 && !s->hid[j]) { int (*const t)[3] = &PUSH(T); (*t)[0] = ids[j - 2]; (*t)[1] = ids[j - 1]; (*t)[2] = e; } }
            } }
        }
        up = NEW(int, P.n + 1); seq = NEW(int, T.n + 1); root_ = NEW(int, P.n + 1); for (i = 0; i < P.n; i++) up[i] = i;
#define ROOT(x) ({ int r_ = (x); while (up[r_] != r_) r_ = up[r_]; r_; })
        for (i = 0; i < T.n; i++) for (k = 1; k < 3; k++) { const int to = ROOT(T.d[i][0]), from = ROOT(T.d[i][k]); up[from] = to; }
        for (i = 0; i < T.n; i++) { const int x = ROOT(T.d[i][0]); for (j = 0; j < nr && root_[j] != x; j++) ; if (j == nr) root_[nr++] = x; seq[i] = j; }
        for (g = 0; g < nr; g++) {
            int (*const t)[3] = get(12 * (T.n + 1)), nt = 0, nids = 0, *const in_ = NEW(int, P.n + 1), nz = 0, slab = 0; const u8 *cut; double *z = NEW(double, P.n + 1);
            for (i = 0; i < T.n; i++) if (seq[i] == g) { memcpy(t[nt++], T.d[i], 12); for (k = 0; k < 3; k++) in_[T.d[i][k]] = 1; }
            for (i = 0; i < P.n; i++) if (in_[i]) in_[nids] = i, z[nids++] = P.d[i].p[2];
            if (nids < 4) continue;
            if (turn >= ncuts) stop("TUNED.DAT is for another disc");
            cut = cuts[turn++]; qsort(z, nids, 8, by_double); for (i = 0; i < nids; i++) if (!i || z[i] != z[nz - 1]) z[nz++] = z[i];
            for (k = 0; k < (nz > 1 ? cut[0] : 1); k++) {
                pts Q = { NULL, 0, 0 }; hull_t H; double (*V)[3]; pt *R; int nv = 0, many = nz > 1 ? cut[1 + k] : 0;
                if (nz < 2) for (i = 0; i < nids; i++) PUSH(Q) = P.d[in_[i]];
                for (; many-- && slab < nz - 1; slab++) { for (i = 0; i < nids; i++) { const pt *const q = P.d + in_[i]; if (z[slab] - 1e-5 <= q->p[2] && q->p[2] <= z[slab + 1] + 1e-5) PUSH(Q) = *q; } crossing(&Q, P.d, t, nt, z[slab]); crossing(&Q, P.d, t, nt, z[slab + 1]); }
                V = get(24 * (Q.n + 1)); R = NEW(pt, Q.n + 1);
                for (i = 0; i < Q.n; i++) { pt q; for (j = 0; j < 3; j++) q.p[j] = rounded(Q.d[i].p[j], 1e5, 5); for (j = 0; j < nv && !(R[j].p[0] == q.p[0] && R[j].p[1] == q.p[1] && R[j].p[2] == q.p[2]); j++) ; if (j == nv) R[nv++] = q; memcpy(V[j], Q.d[i].p, 24); }
                memset(&H, 0, sizeof H); H.v = V; H.n = nv; if (nv && hull(V, nv, &H.f)) { PUSH(C->hulls) = H; edges(&C->solid, &H); C->nsolid++; }
            }
        }
    }
}
static u32 clamp_of(const car_t *C)                             /* whether the flat shadow's texture does not repeat */
{
    const u32 key = u(C->at + 0xc); block *const b = block_res(key >> 16); const int r = key & 0xffff; u32 k, both = 3;
    for (k = 0; k < cnt(b, r, 4); k++) { const i32 s = s32(in(b, off(b, r, 4) + 36 * (size_t)k, 20) + 16); u32 c; if (s < 0 || s >= (i32)cnt(b, r, 7)) return 0; c = r32(in(b, off(b, r, 7) + 48 * (size_t)s, 32) + 24); both &= ((c & 3) == 1) | ((c >> 2 & 3) == 1) << 1; }
    return both << 12;
}
static int by_run(const void *a, const void *b) { const crun *const x = a, *const y = b; return x->k.li != y->k.li ? x->k.li - y->k.li : x->to != y->to ? x->to - y->to : x->far != y->far ? x->far - y->far : x->seq - y->seq; }
static buf car_out(const car_t *C, const crun *runs, int n)
{
    crun *const S = memcpy(NEW(crun, n + 1), runs, sizeof(crun) * n); int *const to = NEW(int, C->tex.n + 1), *const where = NEW(int, C->tex.n + 1), i, j, k, nt = 0, l; u8 *const flag = NEW(u8, C->tex.n + 1); u32 first[5] = { 0 }, at = 0; buf o = { 0 }, blob = { 0 }, body = { 0 }, mesh = { 0 }, rec = { 0 }, word = { 0 }, grp = { 0 }, road = { 0 }, G = { 0 }; tex_t *T = NEW(tex_t, C->tex.n + 1); int nrec = 0, ng = 0;
    for (i = 0; i < n; i++) if (S[i].k.t >= 0) flag[S[i].k.t] |= S[i].k.piece == SHADOW ? 1 : 2;
    for (i = 0; i < C->tex.n; i++) if (flag[i]) { T[nt] = C->tex.d[i]; if (flag[i] == 1) T[nt].fmt |= clamp_of(C); to[i] = nt++; }
    for (i = 0; i < n; i++) { S[i].seq = i; S[i].to = S[i].k.t >= 0 ? to[S[i].k.t] : -1; for (l = 0; l < 5; l++) first[l] += S[i].k.li < l; }
    qsort(S, n, sizeof(crun), by_run);
    for (i = 0; i < n; i++) {
        const crun *const r = S + i; const klook *const q = &r->k; double *const P = big(24 * r->n), c[4]; const cvert **const v = big(sizeof *v * r->n);
        for (j = 0; j < r->n; j++) { const int id = r->ids ? r->ids[j] : r->at + j; if (id >= C->v.n) stop("TUNED.DAT is for another disc"); v[j] = C->v.d + id; memcpy(P + 3 * j, v[j]->p, 24); }
        ball(P, r->n, c); for (l = 0; l < 4; l++) af(&mesh, c[l]);
        a32(&mesh, at); a32(&mesh, r->n); a32(&mesh, r->to); a32(&mesh, q->piece << 8 | (r->far ? 0x20000 : 0)); at += r->n;     /* (nothing of it shows from behind the car) */
        for (j = 0; j < r->n; j++) { for (l = 0; l < 3; l++) af(&body, v[j]->p[l]); af(&body, v[j]->uv[0]); af(&body, v[j]->uv[1]); a32(&body, v[j]->c); }
        if (q->group) a32(&grp, i), a32(&grp, q->group), ng++;
        if (q->what) {
            a32(&rec, i); a32(&rec, q->what); a32(&rec, q->sl); a32(&rec, q->dif); a32(&rec, word.n / 4); nrec++;
            for (j = 0; j < r->n; j++) { double N[3], m = sqrt(len2(v[j]->n)); u32 w = 0; if (!m) m = 1; for (l = 0; l < 3; l++) N[l] = v[j]->n[l] / m, w |= ((u32)(int)rint(N[l] * 127) & 255) << 8 * l; a32(&word, w | (u32)rint(255 * lit(N)) << 24); }
        }
        free(P); free(v);
    }
    add(&road, "CEX2", 4); a32(&road, 8); a32(&road, C->paints.n); a32(&road, nrec); a32(&road, word.n / 4); a32(&road, ng);
    for (i = 0; i < C->paints.n; i++) add(&road, C->paints.d[i].c, 32);
    join(&road, &rec); join(&road, &word); join(&road, &grp); add(&road, "SVL1", 4); a32(&road, C->nsolid); if (C->solid.n) add(&road, C->solid.d, C->solid.n);
    { const u8 *const g = prog(0x35ae08 + 0x44 * C->m); double P[12][5] = { { 0 } };     /* the pieces that move: where, and two numbers of each */
        add(&road, "ANI1", 4); a32(&road, 69); a32(&road, C->m); af(&road, rf(g + 8)); af(&road, rf(g + 28) / 2); add(&road, g + 32, 16);
        for (k = 0; k < 3; k++) { P[STEER][k] = cf(C, 0x4c + 4 * k); P[WING][k] = cf(C, 0x1c + 4 * k); if (u(C->at + 0x64) != NONE) P[LAMPS][k] = cf(C, 0x68 + 4 * k); for (j = 0; j < 4; j++) P[CALIPER + j][k] = P[HUB + j][k] = cf(C, 0x98 + 0x20 * j + 4 * k); }
        P[STEER][3] = cf(C, 0x58); if (u(C->at + 0x64) != NONE) P[LAMPS][3] = cf(C, 0x78), P[LAMPS][4] = cf(C, 0x74);
        for (j = 0; j < 4; j++) P[CALIPER + j][3] = P[HUB + j][3] = cf(C, 0xa4 + 0x20 * j);
        for (j = 0; j < 12; j++) for (k = 0; k < 5; k++) af(&road, P[j][k]); }
    for (i = 0; i < C->hulls.n; i++) for (j = 0; j < C->hulls.d[i].f.n; j++) {     /* the time attack's ghost: the faces of those solids but where two of them meet */
        const hull_t *const H = C->hulls.d + i; const face_t *const f = H->f.d + j; int x, y, hid = 0; const int t[3] = { f->a, f->b, f->c };
        for (x = 0; x < C->hulls.n && !hid; x++) if (x != i) for (y = 0; y < C->hulls.d[x].f.n && !hid; y++) { const face_t *const g = C->hulls.d[x].f.d + y; hid = fabs(f->e + g->e) < .01 && dot3(f->n, g->n) < -.999; }
        if (hid) continue;
        for (x = 0; x < 3; x++) for (y = 0; y < 3; y++) a16(&G, (u32)(int)most(-32767, least(32767, rint(H->v[t[x]][y] * 1000))));
        a16(&G, (u32)rint(255 * (.45 + .55 * most(0, SUM(f->n[0] * SUN[0], f->n[1] * SUN[1], f->n[2] * SUN[2])))));
    }
    add(&road, "GHO1", 4); a32(&road, 3 + G.n / 4); a32(&road, G.n / 20); if (G.n) join(&road, &G);
    add(&o, "ORD7", 4); a32(&o, n); a32(&o, at); a32(&o, road.n / 4); a32(&o, 1); a32(&o, nt); add(&o, first, 20); add(&o, NULL, 12);
    for (i = 0; i < nt; i++) {
        for (j = 0; j < i && !(T[j].n == T[i].n && !memcmp(T[j].d, T[i].d, T[i].n)); j++) ;
        where[i] = j < i ? where[j] : (int)blob.n; if (j == i) add(&blob, T[i].d, T[i].n);
        a32(&o, T[i].w); a32(&o, T[i].h); a32(&o, T[i].fmt); a32(&o, T[i].li); a32(&o, where[i]); a32(&o, T[i].n);
    }
    join(&o, &mesh); join(&o, &body); join(&o, &road); pad(&o, 32); join(&o, &blob); return o;
}
static void tuned(int from, int to)
{
    static const int CARDS[] = { 7, 14, 2, 9, 8, 12, 5, 0, 10, 6, 11, 3, 13, 1, 4 }; int card, i, k;       /* the car menu's order */
    for (card = from; card < to; card++) {
        const int m = CARDS[card]; car_t C; double M[16]; const u8 *p = mk_tuned + 4, *q, *end; size_t n; u8 *d; u32 a, nv, parts, runs, v = 0; u8 **cuts; crun *R; int *look, j;
        for (i = 0; i < m; i++) p += 4 + r32(p);
        d = inflated(p + 4, r32(p), &n); q = d; end = d + n; memset(&C, 0, sizeof C); C.m = m + 15; C.at = LAYOUT + 0x128 * C.m; C.own = u(C.at) >> 16;
        for (a = u(0x35ad48 + 4 * C.m); u(a); a += 4) {
            const u32 e = u(a); paint_t *const P = &PUSH(C.paints); P->key = u(e);
            for (i = 0; i < 8; i++) { const u32 t = u(e + 4 + 4 * i); const pix *const x = pixels(block_res(t >> 16), t & 0xffff); u32 s[3] = { 0 }, c = 0xff; for (k = 0; k < x->n; k++) { const rgba y = x->pal[IDX(x, k)]; s[0] += y.r; s[1] += y.g; s[2] += y.b; } for (k = 0; k < 3; k++) c = c << 8 | (u32)rint((double)s[k] / x->n); P->c[i] = c; }
        }
        for (i = 0x28; i <= 0x38; i += 0x10) { place(M, -1, 0, cf(&C, i + 4), cf(&C, i + 8), cf(&C, i + 12)); car_piece(&C, u(C.at + i), M, 0, BODY); }
        car_piece(&C, u(C.at + 0x14), NULL, 0, BODY); car_piece(&C, u(C.at), NULL, 0, BODY);
        place(M, 0, cf(&C, 0x58), cf(&C, 0x4c), cf(&C, 0x50), cf(&C, 0x54)); car_piece(&C, u(C.at + 0x48), M, 0, STEER);
        place(M, -1, 0, cf(&C, 0x1c), cf(&C, 0x20), cf(&C, 0x24)); car_piece(&C, u(C.at + 0x18), M, 0, BODY);
        place(M, -1, 0, cf(&C, 0x68), cf(&C, 0x6c), cf(&C, 0x70)); car_piece(&C, u(C.at + 0x64), M, 0, LAMPS);
        place(M, -1, 0, 0, .05, 0); car_piece(&C, u(C.at + 0xc), M, 0, SHADOW);
        car_piece(&C, u(C.at + 0x60), NULL, FRONT, BODY); car_piece(&C, u(C.at + 0x7c), NULL, TAIL, BODY); car_piece(&C, u(C.at + 0x80), NULL, NIGHT, BODY); car_piece(&C, u(C.at + 0x84), NULL, BRAKE, BODY);
        for (k = 0; k < 4; k++) {
            const int w = 0x88 + 0x20 * k; place(M, 2, cf(&C, w + 0x1c), cf(&C, w + 0x10), cf(&C, w + 0x14), cf(&C, w + 0x18));
            car_piece(&C, u(C.at + w + 4), M, 0, CALIPER + k); car_piece(&C, u(C.at + w), M, 0, HUB + k);
            if (u(C.at + w + 8) != NONE) { car_piece(&C, u(C.at + w + 8), M, DISC, HUB + k); car_piece(&C, u(C.at + w + 12), M, HOT, HUB + k); }
        }
        car_piece(&C, u(C.at + 4), NULL, CABIN, INSIDE);
        nv = r16(q); parts = r16(q + 2); q += 4; if (nv != (u32)C.v.n) stop("TUNED.DAT is for another disc");
        cuts = NEW(u8 *, parts + 1); for (i = 0; i < (int)parts; i++) cuts[i] = (u8 *)q, q += 1 + *q;
        solids(&C, cuts, parts); { buf o = car_out(&C, C.runs.d, C.runs.n); put(&o, "XCOCHE%d", card + 15); }
        look = NEW(int, C.v.n + 1); for (i = 0; i < C.runs.n; i++) for (k = 0; k < C.runs.d[i].n; k++) look[C.runs.d[i].at + k] = i;
        runs = r16(q); q += 2; R = NEW(crun, runs + 1); p = q; q += 2 * runs;
        for (i = 0; i < (int)runs; i++) { const int c = p[2 * i] ? p[2 * i] : 256; u16 *const ids = NEW(u16, c); if (q + 2 * c > end) stop("TUNED.DAT is for another disc"); for (j = 0; j < c; j++, q += 2) ids[j] = v = (v + r16(q)) & 0xffff; if (ids[0] >= C.v.n) stop("TUNED.DAT is for another disc"); R[i].k = C.runs.d[look[ids[0]]].k; R[i].n = c; R[i].ids = ids; R[i].far = p[2 * i + 1]; }
        { buf o = car_out(&C, R, runs); put(&o, "XCOCHE%dL", card + 15); } free(C.solid.d); free(d); again();
    }
}

/* ---- the endings that OUTRUN2 SP's own game has for Heart Attack and the time attack (0x19bae0): the script of each scene
   (AS.PS2), the things in it (OBJ.PS2) and its two people with their movements (CHR.PS2, ANIMS.PS2) */
#define ROWS 0x3e7910
#define OTHER 2
static const struct { u32 kind, face, left; const char *name, *tail; } WHO[] = { { 0x10, 0x40f478, 0x27, "MAL", "" }, { 0xd, 0x40f4f0, 0x28, "FAL", "" }, { 0xf, 0x40f5e0, 0x28, "GAL", "_USA" } };
typedef struct { u32 key, kind, v; } worn;
typedef struct { u32 group; int girl; LIST(u32) moves; LIST(worn) worn[2]; } couple;
typedef struct { int t, n; float mat[9]; double c[4]; const vert *V; const u8 *S; } bit;
typedef LIST(bit) bits_t;
typedef struct { int ready; u32 res, count, bones; block *b; data d; const u8 *h; buf skeleton; LIST(u32) osg; LIST(u32) osa; bits_t *parts; u8 *have; } person_t;
static LIST(struct { const char *name; u32 key; }) names;
static struct { char name[16]; u32 k; } carparts[28]; static int ncar; static data bones; static u32 *agroups, nagroups; static person_t people[3];
static void upper(char *o, const char *s, int size) { int i; for (i = 0; s[i] && i < size - 1; i++) o[i] = s[i] >= 'a' && s[i] <= 'z' ? s[i] - 32 : s[i]; o[i] = 0; }
static u32 number_of(const char *name, int must) { char s[128]; int i; upper(s, name, sizeof s); for (i = names.n; i--;) if (!strcmp(names.d[i].name, s)) return names.d[i].key; if (must) stop("%s is not on the disc", s); return NONE; }
static void endings_start(void)
{
    const data d = rest(needed(entry("COMMON.PS2", "\\object_db_bin.sz"), "object_db"), 4); u32 g, at, a = 0x422438, i, *dir, f = file("ANIMS.PS2"); int k; char s[128];
    for (g = 0; g < 0xac; g += 4) for (at = r32(d.d + g); at + 8 <= d.n && r32(d.d + at + 4) != NONE; at += 8) { char *n; if (r32(d.d + at) >= d.n) stop("bad data on the disc"); upper(s, (const char *)d.d + r32(d.d + at), sizeof s); n = strcpy(get(strlen(s) + 1), s); PUSH(names); names.d[names.n - 1].name = n; names.d[names.n - 1].key = r32(d.d + at + 4); }
    for (k = 0; k < 28; k++) { const char *const t = text(a); if (k) snprintf(carparts[ncar].name, 16, "%s", t), carparts[ncar].k = k <= 7 ? k - 1 : k == 8 ? 0x1a : k - 2, ncar++; a += (strlen(t) + 8) & ~7u; }
    bones = needed(entry("COMMON.PS2", "\\bone.bin"), "bone.bin"); entry_h("ANIMS.PS2", 0); nagroups = files[f].n; dir = memcpy(NEW(u32, 4 * nagroups), files[f].dir, 16 * nagroups); qsort(dir, nagroups, 16, by_place); agroups = NEW(u32, nagroups); for (i = 0; i < nagroups; i++) agroups[i] = dir[4 * i];
}
static u32 dw(data d, u32 o) { if ((size_t)o + 4 > d.n) stop("bad data on the disc"); return r32(d.d + o); }
static void dset(data d, u32 o, u32 v) { dw(d, o); memcpy(d.d + o, &v, 4); }
static void once(void *list, u32 v) { LIST(u32) *const L = list; for (int i = 0; i < L->n; i++) if (L->d[i] == v) return; PUSH(*L) = v; }
static void script_node(data d, u32 o, void *things)
{
    char s[128], t[16]; int i, w, r; i32 k;
    if (dw(d, o + 0xc)) {
        u32 key; dw(d, dw(d, o + 0xc)); upper(s, (char *)d.d + dw(d, o + 0xc), sizeof s); key = number_of(s, 0);
        if (strstr(s, "CAR")) { for (i = 0; i < ncar; i++) if (strstr(s, carparts[i].name)) { key = 0xbd0000 | carparts[i].k; break; } }
        if (strstr(s, "EYE")) for (w = i = 0; w < 3 && !i; w++) for (r = 0; r < 2 && !i; r++) { snprintf(t, sizeof t, "_%s_%c", WHO[w].name, "LR"[r]); if (strstr(s, t)) key = 0xbd001c + 2 * (w > 0) + r, i = 1; }
        if (strstr(s, "KEM")) key = 0xbd0020;
        dset(d, o + 8, key); if (key >> 16 == 0xd0) once(things, key & 0xffff);
    }
    for (k = 0; k < (i32)dw(d, o + 0x3c); k++) script_node(d, dw(d, o + 0x40) + 0x44 * k, things);
}
static u32 res_of(const char *f, const char *who, char side, const char *tail) { char s[64]; snprintf(s, sizeof s, f, who, side, tail); return number_of(s, 1); }
static u32 hand_of(int who, int right) { return res_of("HAND_%s_DEFORUT_%c%s", WHO[who].name, "LR"[right], WHO[who].tail); }
static const char *leaf(const char *p) { return last_of(p); }
static couple couples[64]; static int ncouples;
static void thing_file(const u32 *want, int n, int number);
static void ending(int i, int girl)                             /* FINAL.DAT with that ending alone, whatever the place */
{
    const u32 row = ROWS + 0x4c * i, scene = u(row), grp = u(row + 0x44) + (girl == OTHER ? 0x40 : 0), pl = scene < 0x37 ? scene : 0x37; const char *const p = text(u(0x3b5680 + 12 * scene + 4)); const int number = i + (girl == OTHER ? 0x40 : 0); const data d = rest(needed(entry("AS.PS2", "\\%s", leaf(p)), p), 4);
    LIST(u32) things = { 0 }; couple *c; u32 e, k, at; buf o = { 0 }; int q, w;
    for (c = couples; c < couples + ncouples && c->group != grp; c++) ;
    if (c == couples + ncouples) { if (ncouples == 64) stop("too many endings"); ncouples++; c->group = grp; c->girl = girl; }
    for (e = 0; e < dw(d, 8); e++) {
        const u32 r = dw(d, 0xc) + 12 * e, kind = dw(d, r), a = dw(d, r + 4); u32 z = dw(d, r + 8), who;
        if (kind == 1) script_node(d, a, &things);
        if (kind != 2) continue;
        who = dw(d, a + 4) ? 1 : 0; dset(d, a + 4, who);        /* (1 and 2: the girl, the engine knows only 1) */
        while (z && dw(d, z) != NONE) {
            const u32 ev = dw(d, z + 4), arg = dw(d, z + 0xc), t = arg >> 16;
            if (ev == 1) once(&c->moves, arg);
            if ((ev == 6 || ev == 7) && !((t >= 0xbe && t <= 0xcf) || (t >= 0x1eb && t <= 0x1ed))) {
                char s[128], n[160]; u32 key, v = dw(d, z + 0x10); int j; dw(d, arg); upper(s, (char *)d.d + arg, sizeof s);
                if (who) snprintf(n, sizeof n, "%.5s%s%s%s", s, WHO[girl].name, strlen(s) > 8 ? s + 8 : "", WHO[girl].tail); else snprintf(n, sizeof n, "%s", s);
                key = number_of(n, 1); dset(d, z + 0xc, key);
                for (j = 0; j < c->worn[who].n; j++) if (c->worn[who].d[j].key == key && c->worn[who].d[j].kind == ev && c->worn[who].d[j].v == v) break;
                if (j == c->worn[who].n) PUSH(c->worn[who]) = (worn){ key, ev, v };
            }
            if (!dw(d, z + 8)) stop("bad data on the disc");
            z += 4 * dw(d, z + 8);
        }
    }
    add(&o, "FNL1", 4); a32(&o, 0x26);
    for (k = 0; k < 0x26; k++) { const u32 r = ROWS + 0x4c * k; a32(&o, k == (u32)i ? pl : u(r)); a32(&o, k == (u32)i ? grp : u(r + 68)); a32(&o, u(r + 72)); a32(&o, u(0x35c5c8 + 4 * k)); }
    for (k = 0; k < 10; k++) a32(&o, i);
    for (k = 0; k < 10; k++) a32(&o, u(0x3e7780 + 16 * k)), a32(&o, 0);
    a32(&o, 0x38); at = o.n + 8 * 0x38; for (k = 0; k < 0x38; k++) a32(&o, k == pl ? at : 0), a32(&o, k == pl ? d.n : 0);
    add(&o, d.d, d.n); add(&o, NULL, -d.n & 3); at = o.n; add(&o, "FRB1", 4);
    for (q = 0; q < 2; q++) { w = q ? girl : 0; for (k = 1; k < 4; k++) a32(&o, number_of(text(u(WHO[w].face + 4 * k)), 1)); a32(&o, hand_of(w, 0)); a32(&o, hand_of(w, 1)); add(&o, prog(WHO[w].face + 16), 48); }      /* what each has at first: face, eyes, hands, and where its eyes go */
    for (k = 5; k < 10; k++) add(&o, prog(0x3e7820 + 24 * k + 8), 16);
    a32(&o, at); put(&o, "XFINAL%02X", number);
    if (things.n) qsort(things.d, things.n, 4, by_u32), thing_file(things.d, things.n, number);
}
static person_t *person(int who)                                /* what its CHR_*.bin says */
{
    person_t *const P = people + who; const u32 kind = WHO[who].kind, r = 0x36f7d8 + 16 * kind; const char *const name = last_of(text(u(r))); char low[64]; u32 i, k, e = 0, a, n, o; buf more = { 0 }; data d;
    if (P->ready) return P;
    P->ready = 1; P->res = u(r + 8); P->d = d = needed(entry("CHR.PS2", "\\%s", name), name); snprintf(low, sizeof low, "%.*s", (int)strlen(name) - 4, name); P->b = block_of(needed(entry("CHR.PS2", "\\obj_%s_pmt.sz", low), low)); P->count = r16(d.d + 6); P->parts = get(sizeof(bits_t) * (P->b->n + 1)); P->have = NEW(u8, P->b->n + 1);
    a = u(0x40e3f0 + 4 * (kind - 3)); for (i = 4; i--;) if (u(a + 4 * i) >> 16 == 0x2403) e = u(a + 4 * i) & 0xffff;      /* 0x205038: li v1, entry */
    n = r16(bones.d + 16 * e + 2); o = r32(bones.d + 16 * e + 8); P->bones = n;
    for (i = 0; i < n; i++) {
        const u8 *const q = bones.d + o + 0x38 * i; const u32 kids = r32(q + 48); const u8 *const K = bones.d + r32(q + 52); u32 at = 0;
        if (kids > 6) { at = 48 * n + more.n; for (k = 0; k < kids; k++) a8(&more, r16(K + 2 * k)); }
        a8(&P->skeleton, q[4]); a8(&P->skeleton, q[6]); a8(&P->skeleton, q[7]); a8(&P->skeleton, kids); for (k = 0; k < 6; k++) a8(&P->skeleton, k < kids ? r16(K + 2 * k) : 0xff);
        a16(&P->skeleton, at); add(&P->skeleton, q + 12, 36);
    }
    if (more.n) join(&P->skeleton, &more);
    if ((o = r32(d.d + 28))) {                                  /* the strands that swing (0x208b58): tables OSG and OSA */
        const u32 ns = r32(d.d + o), A = r32(d.d + o + 8), B = r32(d.d + o + 12), I = r32(d.d + o + 16), how = kind < 16 ? u(0x40f680 + 4 * (kind - 5)) : 0x208d74; u32 balls = 0, damp = 0, first = 0, knots = 0;
        if (how == 0x208d38) balls = 0x40f6b0; else if (how == 0x208d48) balls = 0x40f730, damp = 0x36fb30; else if (how == 0x208d5c) balls = 0x40f7b0, damp = 0x36fbb0; else if (how != 0x208d74) stop("another version of the program");
        for (i = 0; i < ns; i++) knots += r32(d.d + A + 0x24 * i + 8);
        PUSH(P->osg) = ns; PUSH(P->osg) = knots; PUSH(P->osg) = u(0x378368); PUSH(P->osg) = u(0x328708); PUSH(P->osg) = u(0x36fb08); for (k = 0; k < 3; k++) PUSH(P->osg) = u(0x422990 + 4 * k); for (k = 0; k < 3; k++) PUSH(P->osg) = u(0x36fb20 + 4 * k);
        for (i = 0; i < ns; i++) { const u8 *const s = d.d + A + 0x24 * i; PUSH(P->osg) = r32(s); PUSH(P->osg) = r32(s + 8); for (k = 3; k < 9; k++) PUSH(P->osg) = r32(s + 4 * k); PUSH(P->osg) = first; first += r32(s + 8); }
        for (i = 0; i < ns; i++) { const u8 *const s = d.d + A + 0x24 * i; const u32 s1 = r32(s + 4), s2 = r32(s + 8); for (k = 0; k < s2; k++) {
            u32 p = balls ? u(balls + 4 * r32(d.d + I + 4 * (s1 + k))) : 0, m = 0, j, z = P->osg.n + 1; PUSH(P->osg) = r32(d.d + B + 4 + 8 * k); PUSH(P->osg) = 0;
            for (; p && u(p + 4); p += 0x20, m++) for (j = 0; j < 6; j++) PUSH(P->osg) = u(p + 4 * j);
            P->osg.d[z] = m; for (j = 6 * m; j < 18; j++) PUSH(P->osg) = 0;
            if (damp) PUSH(P->osa) = u(damp + 4 * (r32(d.d + I + 4 * s1) + k));
        } }
    }
    return P;
}
static const bits_t *part(int who, u32 r)                       /* the strips of a register of its block */
{
    person_t *const p = person(who); block *const b = p->b; i32 i; int k, j, x; bits_t *const out = p->parts + (r < b->n ? r : 0);
    if (r >= b->n) stop("bad data on the disc");
    if (p->have[r]) return out;
    p->have[r] = 1;
    for (i = 0; i < (i32)cnt(b, r, 3); i++) {
        const u8 *const e = row_at(b, r, i); i32 f, c; const look_t L = look_at(b, r, group(b, r, i, &f, &c)); const u32 key = r32(e) & 0xff; const int tint = key == 8; strips S; float mat[9];
        for (k = 0; k < 9; k++) mat[k] = L.has ? L.m[k < 3 ? k : k < 6 ? k + 1 : k + 6] : k < 6;
        if (key != 0 && key != 2 && key != 3 && key != 4 && key != 8) stop("a strip of kind %x", key);
        S = unpacked(b, 16 + (size_t)r32(e + 8), 16 + (size_t)b->a);
        for (x = 0; x < S.n; x++) {
            const strip *const s = S.d + x; int q = 0; const attr *const A = s->seq + q++, *const C = tint ? s->seq + q++ : NULL, *const N = s->seq + q++, *const W = key && !tint ? s->seq + q++ : NULL, *const T = q < s->nseq ? s->seq + q : NULL; const int n = A->n; vert *V; u8 *K;
            if (s->nseq < q || A->vn != 3 || N->n < n || (W && (W->n < n || W->vn < (int)key - 1)) || (C && C->n < n) || (T && T->n < n)) stop("bad data on the disc");
            V = NEW(vert, n); K = NEW(u8, 8 * n); double *const P = NEW(double, 3 * n); memcpy(P, A->v, 24 * n);
            for (k = 0; k < n; k++) {
                for (j = 0; j < 3; j++) V[k].f[j] = P[3 * k + j], K[8 * k + j] = (u8)(int)most(-127, least(127, rint(N->v[N->vn * k + j] * 127 / 32768)));
                if (T) V[k].f[3] = T->v[T->vn * k] / 4096, V[k].f[4] = T->v[T->vn * k + 1] / 4096;
                V[k].c = NONE; if (C) { const double *const c4 = C->v + C->vn * k; V[k].c = (u32)least(255, 2 * c4[3]) << 24 | (u32)least(255, 2 * c4[0]) << 16 | (u32)least(255, 2 * c4[1]) << 8 | (u32)least(255, 2 * c4[2]); }
                if (!W) K[8 * k + 4] = 255; else { double w[4]; for (j = 0; j < (int)key - 1; j++) w[j] = W->v[W->vn * k + j] / 32767; w[j] = 1 - fsum(w, j); for (j = 0; j < (int)key; j++) K[8 * k + 4 + j] = (u8)rint(255 * least(1, most(0, w[j]))); }
            }
            for (k = 2; k < n;) { const int a = k - 2; bit *B; if (s->hid[k]) { k++; continue; } while (k < n && !s->hid[k]) k++; B = &PUSH(*out); B->t = L.t; B->n = k - a; memcpy(B->mat, mat, 36); B->V = V + a; B->S = K + 8 * a; ball(P + 3 * a, k - a, B->c); }
        }
    }
    return out;
}
/* a movement as the disc has it (0x28b..., 522EE0: the end of the keys is found walking them) */
static struct { u32 g; data d; } mgroup[64]; static int nmgroups;
static void movement(u32 key, buf *body, buf *H, u32 from)
{
    static const u16 MASK[] = { 0x20, 0x10, 8, 4, 2, 1, 0x100, 0x80, 0x40 }; int i; data d; const u8 *e; u32 c, p, o, a, n, w; int broad;
    for (i = 0; i < nmgroups && mgroup[i].g != key >> 16; i++) ;
    if (i == nmgroups) { if (nmgroups == 64 || key >> 16 >= nagroups) stop("bad data on the disc"); mgroup[i].g = key >> 16; mgroup[i].d = rest(needed(entry_h("ANIMS.PS2", agroups[key >> 16]), "a movement"), 4); nmgroups++; }
    d = mgroup[i].d; if (0x18 * (size_t)(key & 0x7fff) + 0x18 > d.n) stop("bad data on the disc");
    e = d.d + 0x18 * (key & 0x7fff); n = r32(e + 8); c = r32(e + 12); p = r32(e + 20); broad = r16(e + 2) & 2; if ((size_t)c + n > d.n) stop("bad data on the disc");
    for (o = c; o < c + n; o += broad ? 4 : 2) {
        const u32 mask = broad ? r16(d.d + o + 2) : d.d[o + 1];
        for (i = 0; i < 9; i++) if (mask & MASK[i]) for (int first = 1;; first = 0) { if (p + 2 > d.n) stop("bad data on the disc"); w = r16(d.d + p); if ((w & 0x3fff) == 0x2001 || (!first && !(w & 0x1fff))) break; p += 2; if ((w & 0x3fff) == 0x2000) { p += 2; break; } p += (w >> 14) * 2; }
    }
    pad(body, 4); a = body->n; add(body, d.d + c, n); pad(body, 2); o = r32(e + 20); w = (p + 2 < d.n ? p + 2 : d.n) - o;
    a32(H, key); a16(H, r16(e + 4)); a16(H, r16(e + 2)); a32(H, from + a); a32(H, n); a32(H, from + body->n); a32(H, w); add(body, d.d + o, w);
}
static void table(buf *b, const char *name, const u32 *v, int n) { add(b, name, 4); a32(b, n); add(b, v, 4 * n); }
static void table_at(buf *b, const char *name, u32 a, int n) { table(b, name, (const u32 *)prog(a), n); }
static void tables(buf *b)                                      /* the race's own: the engine wants them there */
{
    u32 v[256], k, j, m, n = 0; table_at(b, "MODC", 0x40e638, 30); table_at(b, "MIRA", 0x40e728, 120);
    memcpy(v, prog(0x36f658), 136); qsort(v, 34, 4, by_u32); table(b, "AGAR", v, 34); for (k = 0; k < 15; k++) v[k] = u(0x40e230 + 4 * k) == 0x2020d0 ? 6 : 7;
    table(b, "CHQE", v, 15); table_at(b, "CHQ7", 0x40e938, 4); table_at(b, "CHQ6", 0x40e918, 4); for (m = 0; m < 30; m++) v[m] = m >= 2 && m < 25 && u(0x3efd00 + 4 * (m - 2)) == 0x1aa3d8;
    table(b, "CERR", v, 30);
    for (m = 0; m < 2; m++) { for (n = k = 0; k < 8; k++) { const u32 a = (m ? 0x40eb68 : 0x40eb28) + 8 * k, p = u(a), c = u(a + 4); v[n++] = c; for (j = 0; j < 4; j++) v[n++] = p && j < c ? u(p + 4 * j) : NONE; } table(b, m ? "LISC" : "LISA", v, n); }
    for (n = m = 0; m < 30; m++) for (k = 0; k < 2; k++) for (j = 0; j < 3; j++) v[n++] = u(LAYOUT + 0x128 * m + (k ? 0x118 : 0x108) + 4 * j);
    table(b, "ASNT", v, n); table_at(b, "METR", 0x40e9b8, 30);
    for (n = m = 0; m < 3; m++) for (k = 0; k < 8; k++) { const u32 r = u((m == 0 ? 0x40e958 : m == 1 ? 0x40e978 : 0x40e998) + 4 * k); for (j = 0; j < 3; j++) v[n++] = r ? u(r + 4 * j) : 0xfffffffe; }
    table(b, "METE", v, n);
}
static int by_worn(const void *a, const void *b) { const worn *const x = a, *const y = b; return x->key != y->key ? (x->key < y->key ? -1 : 1) : x->kind != y->kind ? (x->kind < y->kind ? -1 : 1) : x->v < y->v ? -1 : x->v > y->v; }
typedef struct { int li, t, seq; double c[4]; u32 at, n; i32 last; } mesh_t;
static int by_mesh(const void *a, const void *b) { const mesh_t *const x = a, *const y = b; return x->li != y->li ? x->li - y->li : x->t != y->t ? x->t - y->t : x->seq - y->seq; }
typedef LIST(mesh_t) meshes;
static int people_texture(buf *head, buf *blob, block *b, int t, int *li)      /* (its header, its texels) */
{
    int fmt; u32 more, n; u8 *d; kind_of(alphas(b, t), &fmt, li); d = packed(pixels(b, t), wide(b, t), high(b, t), fmt, &n, &more);
    a32(head, wide(b, t)); a32(head, high(b, t)); a32(head, fmt | more); a32(head, *li); a32(head, blob->n); a32(head, n); add(blob, d, n); return head->n / 24 - 1;
}
static buf ordered(meshes *M, u32 nv, buf *T, buf *blob, buf *V, buf *route, int kind)
{
    buf o = { 0 }; u32 first[5] = { 0 }; int i, l; for (i = 0; i < M->n; i++) for (l = 0; l < 5; l++) first[l] += M->d[i].li < l;
    qsort(M->d, M->n, sizeof(mesh_t), by_mesh); add(&o, "ORD7", 4); a32(&o, M->n); a32(&o, nv); a32(&o, route->n / 4); a32(&o, kind); a32(&o, T->n / 24); add(&o, first, 20); add(&o, NULL, 12); if (T->n) join(&o, T);
    for (i = 0; i < M->n; i++) { const mesh_t *const m = M->d + i; for (l = 0; l < 4; l++) af(&o, m->c[l]); a32(&o, m->at); a32(&o, m->n); a32(&o, m->t); a32(&o, m->last); }
    if (V->n) join(&o, V);
    if (route->n) join(&o, route);
    pad(&o, 32); if (blob->n) join(&o, blob);
    return o;
}
static void pair(couple *C)                                     /* FINCHRnn.DAT: the two of them with what they wear and do in a scene */
{
    buf P = { 0 }, tab = { 0 }, T = { 0 }, blob = { 0 }, V = { 0 }, S = { 0 }, per = { 0 }, H = { 0 }, two = { 0 }, body = { 0 }, route = { 0 }, o; meshes M = { 0 }; typedef struct { int piece, who; const bit *b; } st; LIST(st) L = { 0 }; int n, i, k, *tex[3] = { 0 }, *lis[3] = { 0 }; u32 at = 0, off_, v[8]; float *mats; int nm = 0, *count; u32 *order_;
    tables(&tab);
    for (n = 0; n < 2; n++) {
        const int who = n ? C->girl : 0; person_t *const p = person(who); const u8 *const h = p->d.d; const u32 f = WHO[who].face, f0 = u(f); LIST(worn) W = { 0 }; char nm4[8]; const bits_t *B; const u32 nr = r16(h + 2), ns = r16(h + 4);
#define BONE(x) ({ const u32 x_ = (x); x_ & 0x8000 ? p->bones + (x_ & 0x7fff) : x_; })
#define PIECE(reg, kind, nb, bs, is) do { const int at_ = P.n / 20; int j_; a8(&P, n); a8(&P, kind); a8(&P, nb); a8(&P, 0); for (j_ = 0; j_ < 4; j_++) a16(&P, bs[j_]); for (j_ = 0; j_ < 4; j_++) a16(&P, is[j_]); B = part(who, reg); for (j_ = 0; j_ < B->n; j_++) PUSH(L) = (st){ at_, who, B->d + j_ }; } while (0)
        if (p->osg.n) { snprintf(nm4, 8, "OSG%d", n); table(&tab, nm4, p->osg.d, p->osg.n); if (p->osa.n) { nm4[2] = 'A'; table(&tab, nm4, p->osa.d, p->osa.n); } }
        for (i = 0; i < (int)nr; i++) { const u8 *const q = h + r32(h + 8) + 8 * i; const u32 b4[4] = { BONE(r32(q)), 0xffff, 0xffff, 0xffff }, no[4] = { 0xffff, 0xffff, 0xffff, 0xffff }; PIECE(r16(q + 4), 0, 1, b4, no); }
        for (i = 0; i < (int)ns; i++) {
            const u8 *const q = h + r32(h + 12) + 0x14 * i; const int nb = r16(q + 2); u32 b4[4] = { 0xffff, 0xffff, 0xffff, 0xffff }, i4[4] = { 0xffff, 0xffff, 0xffff, 0xffff }; if (nb > 4) stop("bad data on the disc");
            for (k = 0; k < nb; k++) { const u32 x = r16(q + 4 + 2 * k); u32 j; b4[k] = BONE(x); for (j = 0; j < p->count && r16(h + r32(h + 16) + 2 * j) != x; j++) ; i4[k] = j; }
            PIECE(r32(q + 16) & 0xffff, 1, nb, b4, i4);
        }
        for (k = 1; k < 4; k++) PUSH(W) = (worn){ number_of(text(u(f + 4 * k)), 1), 3 + k, f0 };
        for (k = 0; k < 2; k++) PUSH(W) = (worn){ hand_of(who, k), 7 + k, k ? 0x38 : WHO[who].left };
        for (i = 0; i < C->worn[n].n; i++) { const worn *const q = C->worn[n].d + i; PUSH(W) = q->kind == 6 ? (worn){ q->key, 4, f0 } : (worn){ q->key, q->v ? 8 : 7, q->v ? 0x38 : WHO[who].left }; }
        qsort(W.d, W.n, sizeof(worn), by_worn);
        for (i = 0; i < W.n; i++) { const worn *const q = W.d + i; const u32 b4[4] = { q->v, 0xffff, 0xffff, 0xffff }, i4[4] = { 0xffff, q->key & 0xffff, 0xffff, 0xffff }; if (q->key >> 16 != p->res || (i && !by_worn(q, q - 1))) continue; PIECE(q->key & 0xffff, q->kind, 1, b4, i4); }      /* (a scene puts the girl's face on the man: 0x2071b8 does nothing) */
        tex[who] = NEW(int, p->b->nt + 1); lis[who] = NEW(int, p->b->nt + 1);
    }
    for (i = 0; i < L.n; i++) if (L.d[i].b->t >= 0) tex[L.d[i].who][L.d[i].b->t] = 1;
    for (n = 0; n < 2; n++) { const int who = n ? C->girl : 0; for (k = 0; k < (int)people[who].b->nt; k++) if (tex[who][k]) tex[who][k] = people_texture(&T, &blob, people[who].b, k, lis[who] + k); }     /* (by their alpha the list) */
    mats = NEW(float, 9 * (L.n + 1)); count = NEW(int, P.n / 20 + 1); order_ = NEW(u32, L.n + 1);
    for (i = 0; i < L.n; i++) {
        const st *const s = L.d + i; const bit *const b = s->b; mesh_t *m; for (k = 0; k < nm && memcmp(mats + 9 * k, b->mat, 36); k++) ;
        if (k == nm) memcpy(mats + 9 * nm++, b->mat, 36);
        a16(&per, s->piece); a16(&per, k); m = &PUSH(M); m->li = b->t >= 0 ? lis[s->who][b->t] : 0; m->t = b->t >= 0 ? tex[s->who][b->t] : -1; m->seq = m->last = i; memcpy(m->c, b->c, 32); m->at = at; m->n = b->n; at += b->n; add(&V, b->V, 24 * b->n); add(&S, b->S, 8 * b->n); order_[i] = count[s->piece]++;
    }
    table(&tab, "MATE", (u32 *)mats, 9 * nm); table(&tab, "MORF", order_, L.n); qsort(C->moves.d, C->moves.n, 4, by_u32); off_ = 36 + 2 * 32 + 24 * C->moves.n;
    for (i = 0; i < C->moves.n; i++) movement(C->moves.d[i], &body, &H, off_);
    for (n = 0; n < 2; n++) { const int who = n ? C->girl : 0; person_t *const p = people + who; u32 a; pad(&body, 4); a = body.n; add(&body, p->skeleton.d, p->skeleton.n); pad(&body, 4); { const u32 q[8] = { WHO[who].kind, p->bones, off_ + a, p->count, off_ + body.n, WHO[who].left, 0x38, n }; add(&two, q, 32); } add(&body, p->d.d + r32(p->d.d + 24), 64 * p->count); }
    pad(&body, 4); v[0] = 2; v[1] = C->moves.n; v[2] = P.n / 20; v[3] = L.n; v[4] = off_ + body.n; join(&body, &P); v[5] = off_ + body.n; join(&body, &per); v[6] = off_ + body.n; join(&body, &S); v[7] = off_ + body.n; join(&body, &tab);
    add(&route, "RBT1", 4); add(&route, v, 32); join(&route, &two); if (H.n) join(&route, &H);
    join(&route, &body); add(&route, "FIN \0\0\0\0", 8); pad(&route, 4); o = ordered(&M, at, &T, &blob, &V, &route, 1); put(&o, "XFINCHR%02X", C->group);
}
static void thing_file(const u32 *want, int nw, int number)     /* FINPROP.DAT with those things: the strips of each go by its number */
{
    static block *b; buf T = { 0 }, blob = { 0 }, V = { 0 }, none = { 0 }, o; meshes M = { 0 }; int *tex, *lis, x, i, k, q, j; u32 at = 0;
    if (!b) b = block_of(needed(entry("OBJ.PS2", "\\obj_end_property_pmt.sz"), "obj_end_property"));
    tex = NEW(int, b->nt + 1); lis = NEW(int, b->nt + 1);
    for (x = 0; x < nw; x++) { const int r = want[x]; if (r >= (int)b->n) stop("bad data on the disc"); for (i = 0; i < (int)cnt(b, r, 2); i++) {
        i32 first, n_, row; const look_t L = look_at(b, r, group(b, r, i, &first, &n_)); int id = -1, li; double glow[3] = { 0 };
        if (L.t < 0 && !L.has) continue;
        if (L.t >= 0) { if (!tex[L.t]) tex[L.t] = 1 + people_texture(&T, &blob, b, L.t, lis + L.t); id = tex[L.t] - 1; li = lis[L.t]; if (L.has) for (q = 0; q < 3; q++) glow[q] = 255 * L.m[12 + q]; } else li = L.m[3] >= 127. / 128 ? 0 : 2;
        for (row = first; row < first + n_; row++) { const strips S = strips_of(b, r, row, 0); for (k = 0; k < S.n; k++) {
            const strip *const s = S.d + k; const attr *const A = s->at + 8; const int n = A->n; const attr *const uv = uv_of(s, n), *const N = has(s, 0x69, n), *const C = has(s, 0x6e, n); vert *const W = NEW(vert, n);
            for (j = 0; j < n; j++) {
                double nn[3] = { 0 }, c[3]; if (N) for (q = 0; q < 3; q++) nn[q] = N->v[N->vn * j + q] / 32768;
                for (q = 0; q < 3; q++) W[j].f[q] = A->v[3 * j + q], c[q] = least(255, C ? 2 * C->v[C->vn * j + q] + glow[q] : (L.t >= 0 ? 255 : 128 * L.m[q]) * lit(nn));
                if (uv) W[j].f[3] = uv->v[uv->vn * j] / 4096, W[j].f[4] = uv->v[uv->vn * j + 1] / 4096;
                W[j].c = (u32)(L.t < 0 && li == 2 ? least(255, trunc(256 * L.m[3])) : 255) << 24 | (u32)(int)c[0] << 16 | (u32)(int)c[1] << 8 | (u32)(int)c[2];
            }
            for (j = 2; j < n;) { const int a = j - 2; mesh_t *m; if (s->hid[j]) { j++; continue; } while (j < n && !s->hid[j]) j++; m = &PUSH(M); m->seq = M.n; m->li = li; m->t = id; m->last = r; m->at = at; m->n = j - a; at += j - a; ball(A->v + 3 * a, j - a, m->c); add(&V, W + a, 24 * (j - a)); }
        } }
    } }
    o = ordered(&M, at, &T, &blob, &V, &none, 5); put(&o, "XFINPR%02X", number);
}
static void pointing(void)                                      /* the girl points at what crosses the sky over a junction (0x40ee30): the converted disc lacks these two (pnd/pnd_react.h) */
{
    static const u32 KEY[] = { 0x22000e, 0x260005 }; static const u8 Z[72]; buf H = { 0 }, body = { 0 }, o = { 0 }; int i;
    for (i = 0; i < N_OF(KEY); i++) movement(KEY[i], &body, &H, 80 + 24 * N_OF(KEY));
    add(&o, "RBH1", 4); a32(&o, N_OF(KEY)); add(&o, Z, 72); join(&o, &H); join(&o, &body); put(&o, "XCHRO");
}
static int by_couple(const void *a, const void *b) { return by_u32(a, b); }
static void endings(void)
{
    int i; endings_start(); for (i = 0; i < N_OF(HEART); i++) ending(HEART[i], OTHER);
    for (i = 0; i < N_OF(TIME); i++) ending(TIME[i], 1), ending(TIME[i], OTHER);
    qsort(couples, ncouples, sizeof(couple), by_couple); for (i = 0; i < ncouples; i++) pair(couples + i);
    again();
}

/* ---- the other two files */
static buf uv_places(void)                                      /* PLACES says where on the disc each piece is */
{
    const u8 *p = mk_places + 4; const u32 n = r32(mk_places); const u64 stage0 = files[file("STAGE.PS2")].at; u32 q, i, last = 0; int have = -1, r; data d = { 0 }; buf head = { 0 }, body = { 0 }, o = { 0 };
    for (q = 0; q < n; q++) {
        const int8_t st = p[0], pack = p[1]; const int runs = p[2]; const u32 h = r32(p + 4), a = r16(p + 8), k = r16(p + 10), pos = r32(p + 12); data P, U; size_t at = 0, all = 0; const u8 *const uv = p + 16;
        if (pack >= 0 && (have != pack || last != h)) again(), d = needed(entry_h(pack ? "OBJ.PS2" : "BK.PS2", h), "a stage"), have = pack, last = h;
#define TAKE(to, o_, m_) do { const size_t f_ = (o_), g_ = (m_); if (pack < 0) memcpy(to, at_disc(stage0 + f_, g_).d, g_); else { if (f_ + g_ > d.n) stop("bad data on the disc"); memcpy(to, d.d + f_, g_); } } while (0)
        for (r = 0; r < runs; r++) all += 16 * (size_t)r32(uv + 8 * r + 4);
        P.d = big(12 * k); U.d = big(all); TAKE(P.d, pos + 12 * a, 12 * k); for (r = 0; r < runs; r++) { const size_t m = 16 * (size_t)r32(uv + 8 * r + 4); TAKE(U.d + at, r32(uv + 8 * r), m); at += m; }
        if (16 * (size_t)(a + k) > all) stop("bad data on the disc");
        for (i = 0; i < k; i++) { add(&body, P.d + 12 * i, 12); af(&body, s32(U.d + 16 * (a + i)) / 4096.); af(&body, s32(U.d + 16 * (a + i) + 4) / 4096.); }
        a32(&head, (u32)(i32)st); a32(&head, k); free(P.d); free(U.d); p += 16 + 8 * runs; if (pack < 0 && have < 0) again();
    }
    again(); add(&o, "UVP1", 4); a32(&o, n); a32(&o, body.n / 20); join(&o, &head); join(&o, &body); return o;
}
static buf camp_cars(void)
{
    static const char *const NAME[] = { "REQUEST_NORMAL", "REQUEST_SPECIAL1", "REQUEST_SPECIAL2", "REQUEST_SPECIAL3" }; buf o = { 0 }; u32 k, i, n = 0, made = 0; int m;
    add(&o, "CCR1", 4); a32(&o, 0);
    for (k = 0; k < 60; k++) {
        const data d = entry("SCRIPTS.PS2", "\\bin\\%s.bin", text(u(0x374010 + 4 * k))); u32 nt, nr, *rel; if (!d.d) continue;
        nt = dw(d, 0); nr = dw(d, 4); rel = NEW(u32, d.n + 1); if (8 + 8 * (size_t)nr + 12 * (size_t)nt > d.n) stop("bad data on the disc");
        for (i = 0; i < nr; i++) if (r32(d.d + 8 + 8 * i) < d.n) rel[r32(d.d + 8 + 8 * i)] = r32(d.d + 12 + 8 * i);
        for (m = 0; m < 4; m++) {
            u32 h = 0, c = 0, at = 0, q; const char *s; for (s = NAME[m]; *s; s++) h = h * 0x83 + (u8)*s;
            for (i = 0; i < nt; i++) { const u8 *const t = d.d + 8 + 8 * nr + 12 * i; if (r32(t) == h) c = r32(t + 4), at = r32(t + 8); }
            for (q = 0; q < c; q++, n++) {
                const u32 r = at + 0x74 * q; int ini, fin, nc = 0; u32 p, kind, relative, x; buf cars = { 0 }; if ((size_t)r + 0x74 > d.n) stop("bad data on the disc");
                ini = s16(d.d + r); fin = s16(d.d + r + 2); p = rel[r + 0x58]; if (!p || (size_t)p + 0x64 > d.n) stop("bad data on the disc");
                kind = r32(d.d + p); relative = r32(d.d + p + 0x60);
                for (x = rel[p + 0x5c]; x && nc < 100; x += 0x14, nc++) { int sec, lane; if ((size_t)x + 12 > d.n) stop("bad data on the disc"); sec = s16(d.d + x + 8); lane = (int8_t)d.d[x + 10]; if (sec < 0 || lane < 0) break; a16(&cars, sec - (relative == 1 ? 0 : ini)); a8(&cars, lane); a8(&cars, r32(d.d + x + 4)); }
                if (nc && (kind == 3 || kind == 4 || (kind >= 11 && kind <= 14) || kind == 20 || kind == 21)) { a16(&o, n); a8(&o, kind); a8(&o, nc); a16(&o, ini); a16(&o, fin); join(&o, &cars); made++; } else free(cars.d);
            }
        }
    }
    memcpy(o.d + 4, &made, 4); again(); return o;
}

/* ---- the files, each with another name until it is whole */
static void put_out(int f, const void *p, size_t n)
{
    static u8 b[1 << 18]; static size_t m; const u8 *q = p;
    if (!p) { if (m && write(f, b, m) != (ssize_t)m) stop("no room on the card"); m = 0; return; }
    while (n) { const size_t c = n < sizeof b - m ? n : sizeof b - m; memcpy(b + m, q, c); m += c; q += c; n -= c; if (m == sizeof b) put_out(f, NULL, 0); }
}
static int begin(const char *dir, const char *name) { int f; snprintf(making, sizeof making, "%s/%s.new", dir, name); if ((f = open(making, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644)) < 0) stop("cannot write %s", making); return f; }
static void finish(int f, const char *dir, const char *name)
{
    char to[512]; put_out(f, NULL, 0); snprintf(to, sizeof to, "%s/%s", dir, name);
    if (fsync(f) || close(f) || rename(making, to)) stop("no room on the card");
    making[0] = 0; printf("%s\n", name); fflush(stdout);
}
static void one_file(const char *dir, const char *name, buf b) { const int f = begin(dir, name); put_out(f, b.d, b.n); finish(f, dir, name); free(b.d); }
static void things_out(const char *dir, const char *file_)
{
    static const u8 Z[32]; int f, i, j, pass, n = 0; const item **const S = big(sizeof *S * (nitems + 1)); u32 *const at = big(4 * (nitems + 1)), to = (8 + 20 * nitems + 31) & ~31; u8 *const own = big(nitems + 1); u64 *const h = big(8 * (nitems + 1));
    for (pass = 0; pass < 2; pass++) for (i = 0; i < nitems; i++) if ((items[i].name[0] == 'X') == pass) S[n++] = items + i;      /* (these stay in the file: they go last) */
    for (i = 0; i < n; i++) { h[i] = mix(S[i]->d, S[i]->n); for (j = 0; j < i && !(h[j] == h[i] && S[j]->n == S[i]->n && !memcmp(S[j]->d, S[i]->d, S[i]->n)); j++) ; own[i] = j == i; at[i] = own[i] ? to : at[j]; if (own[i]) to += (S[i]->n + 31) & ~31; }
    f = begin(dir, file_); put_out(f, "EXT1", 4); put_out(f, &n, 4);
    for (i = 0; i < n; i++) { char name[12] = { 0 }; const u32 s = S[i]->n; memcpy(name, S[i]->name, strlen(S[i]->name)); put_out(f, name, 12); put_out(f, at + i, 4); put_out(f, &s, 4); }
    put_out(f, Z, -(8 + 20 * n) & 31); for (i = 0; i < n; i++) if (own[i]) put_out(f, S[i]->d, S[i]->n), put_out(f, Z, -S[i]->n & 31);
    finish(f, dir, file_); free(S); free(at); free(own); free(h);
}
/* ---- what the player's car reflects (pnd/pnd_env.h): REFLECT.DAT, the simplified model of each stage, cs_ENV_xxxx, lit as the
   original lights it for this (0x1040e0), its textures in 16 x 16, and the sky that goes with it */
typedef struct { float c[4]; u32 v0; u16 n; i16 t; } band_t;
typedef LIST(band_t) bands_t;
static double byte_sure(double v) { return least(255, most(0, v)); }
static void small(buf *o, block *b, int t)
{
    const pix *const p = flat(b, t); const int w = wide(b, t), h = high(b, t), sx = w < 16 ? 16 / w : 1, sy = h < 16 ? 16 / h : 1, nx = w * sx / 16, ny = h * sy / 16; int x, y, i, j;
    for (y = 0; y < 16; y++) for (x = 0; x < 16; x++) {
        u32 r = 0, g = 0, l = 0, a = 0;
        for (j = 0; j < ny; j++) for (i = 0; i < nx; i++) { const rgba q = p->pal[IDX(p, (y * ny + j) / sy * w + (x * nx + i) / sx)]; r += q.r * q.a; g += q.g * q.a; l += q.b * q.a; a += q.a; }
        if (a) r /= a, g /= a, l /= a;
        a16(o, (a >= 96u * nx * ny ? 0x8000 : 0) | (r >> 3) << 10 | (g >> 3) << 5 | l >> 3);
    }
}
static void around(const buf *v, u32 v0, u32 n, float *c)       /* a ball that holds those vertices */
{
    float lo[3], hi[3], m = 0; u32 i; int j;
    for (i = 0; i < n; i++) for (j = 0; j < 3; j++) { const float x = rf(v->d + 20 * (size_t)(v0 + i) + 4 * j); if (!i || x < lo[j]) lo[j] = x; if (!i || x > hi[j]) hi[j] = x; }
    for (j = 0; j < 3; j++) c[j] = (lo[j] + hi[j]) / 2;
    for (i = 0; i < n; i++) { float d = 0; for (j = 0; j < 3; j++) { const float x = (float)rf(v->d + 20 * (size_t)(v0 + i) + 4 * j) - c[j]; d += x * x; } if (d > m) m = d; }
    c[3] = sqrtf(m) * 1.0001f;
}
/* light: the colour of the sun, of its side and of the other one, and where it goes; NULL for the sky */
static void mirrored(block *b, int r, const double *light, buf *tex, short *to, int *nt, buf *V, bands_t *S, buf *nodes_, int *nn)
{
    const nodes N = nodes_of(b, r); int i, g, k, a, j, q; i32 row, first, n;
    for (i = 0; i < N.n; i++) {
        const int from = S->n; const u32 at = V->n / 20; float c[4];
        for (g = 0; g < N.d[i].ngroups; g++) {
            const look_t L = look_at(b, r, group(b, r, N.d[i].groups[g], &first, &n));
            for (row = first; row < first + n; row++) {
                const strips T = strips_of(b, r, row, 0);
                for (k = 0; k < T.n; k++) {
                    const strip *const s = T.d + k; const attr *const A = s->at + 8, *const uv = uv_of(s, A->n), *const M = has(s, 0x69, A->n), *const C = has(s, 0x6e, A->n);
                    if (A->n < 3 || !finite_all(A) || (L.t < 0 && !L.has)) continue;
                    if (L.t >= 0 && to[L.t] < 0) { to[L.t] = (*nt)++; small(tex, b, L.t); }
                    for (a = 2; a < A->n;) {
                        band_t *S_; int u0 = 0, v0 = 0, e, f;
                        if (s->hid[a]) { a++; continue; }
                        for (f = a - 2; a < A->n && !s->hid[a]; a++) ;
                        for (; f < a - 2; f = e - 2) {          /* (no longer than the engine takes) */
                            e = a - f > 1024 ? f + 1024 : a; S_ = &PUSH(*S); S_->v0 = V->n / 20; S_->n = e - f; S_->t = L.t >= 0 ? to[L.t] : -1;
                            for (q = f; uv && q < e; q++) { const int x = floor(uv->v[uv->vn * q] / 4096), y = floor(uv->v[uv->vn * q + 1] / 4096); if (q == f || x < u0) u0 = x; if (q == f || y < v0) v0 = y; }
                            for (q = f; q < e; q++) {
                                double w[3], l[3], m[3] = { 0, 0, 0 };
                                if (N.d[i].has) moved(N.d[i].M, A->v + 3 * q, w); else memcpy(w, A->v + 3 * q, sizeof w);
                                if (C) for (j = 0; j < 3; j++) l[j] = 2 * C->v[C->vn * q + j] + (L.has && L.t >= 0 ? 255 * L.m[12 + j] : 0);
                                else if (light) {
                                    double nl; if (M) { if (N.d[i].has) turned(N.d[i].M, M->v + M->vn * q, m); else memcpy(m, M->v + M->vn * q, sizeof m); }
                                    nl = (m[0] * light[9] + m[1] * light[10] + m[2] * light[11]) / 32768;
                                    for (j = 0; j < 3; j++) l[j] = (L.t < 0 ? 128 : 255) * ((L.has ? L.m[j] : 1) * light[j] * most(nl, 0) + (L.has ? L.m[4 + j] : 1) * (light[6 + j] + (light[3 + j] - light[6 + j]) * (1 + nl) / 2) + (L.has ? L.m[12 + j] : 0));
                                } else for (j = 0; j < 3; j++) l[j] = 255 * (L.t < 0 ? L.m[j] : 1);
                                for (j = 0; j < 3; j++) af(V, w[j]);
                                a16(V, uv ? (int)rint(least(127, uv->v[uv->vn * q] / 4096 - u0) * 256) : 0); a16(V, uv ? (int)rint(least(127, uv->v[uv->vn * q + 1] / 4096 - v0) * 256) : 0);
                                a32(V, (u32)byte_sure(l[0]) << 16 | (u32)byte_sure(l[1]) << 8 | (u32)byte_sure(l[2]));
                            }
                            around(V, S_->v0, S_->n, S_->c);
                        }
                    }
                }
            }
        }
        if (S->n == from) continue;
        around(V, at, V->n / 20 - at, c); add(nodes_, c, 16); a32(nodes_, from); a32(nodes_, light ? S->n - from : from - S->n); ++*nn;
    }
}
static void mirrors(const char *dir)
{
    int k, i, j;
    for (k = 0; k < 66; k++) {
        const u32 D = stage[k].desc, sky = u(D + 0x48); block *const e = block_res(u(D + 0x78)), *const h = block_res(sky >> 16);
        const data sun = needed(entry("STAGE.PS2", "%s", text(u(D + 0x28)) + 6), "the light of a stage"); buf tex = { 0 }, V = { 0 }, N = { 0 }, o = { 0 }; bands_t S = { 0 }; int nt = 0, nn = 0; u32 at = r32(rest(sun, 8).d - 4);
        short *const te = NEW(short, e->nheads + 1), *const th = NEW(short, h->nheads + 1); double l[12], p, y;
        for (i = 0; i <= e->nheads; i++) te[i] = -1;
        for (i = 0; i <= h->nheads; i++) th[i] = -1;
        while (r16(rest(sun, at + 0x70).d - 0x70) == 0xfffe) at += 0xb0;
        for (j = 0; j < 3; j++) { l[j] = .1 * rf(sun.d + at + 0x30 + 4 * j); l[3 + j] = rf(sun.d + at + 0x48 + 4 * j); l[6 + j] = rf(sun.d + at + 0x54 + 4 * j); }
        p = rf(sun.d + at + 0x60) * M_PI / 180; y = rf(sun.d + at + 0x64) * M_PI / 180; l[9] = -cos(p) * sin(y); l[10] = sin(p); l[11] = -cos(p) * cos(y);
        for (i = 0; i < (int)e->n; i++) mirrored(e, i, l, &tex, te, &nt, &V, &S, &N, &nn);
        mirrored(h, sky & 0xffff, NULL, &tex, th, &nt, &V, &S, &N, &nn);
        add(&o, "ENV1", 4); a32(&o, nt); a32(&o, nn); a32(&o, S.n); a32(&o, V.n / 20); add(&o, NULL, 12);
        join(&o, &tex); join(&o, &N); add(&o, S.d, sizeof *S.d * S.n); join(&o, &V); put(&o, "XENV%02d", stage[k].seg); again();
    }
    things_out(dir, "REFLECT.DAT"); while (nitems) free(items[--nitems].d);
}
/* ---- the texts: LANG_xx.DAT, the converted disc's files that carry them as each language has them. mk_texts (texts.py made it) says
   which bytes of each file are the converted disc's or TEXT.PS2's, and which pieces of the disc's pictures make its new pictures */
enum { LANGS = 5, TFILES = 32 };
static const struct { char id[3], up[3]; const char *folder, *text; } LANG[LANGS] = { { "es", "ES", "SPANISH", "\\spanish.bin" }, { "en", "EN", "ENGLISHC", "\\english_us.bin" }, { "fr", "FR", "FRENCH", "\\french.bin" }, { "de", "DE", "GERMAN", "\\german.bin" }, { "it", "IT", "ITALIAN", "\\italian.bin" } };
typedef struct { char name[13]; u8 *d; u32 n; } tfile;
static struct { const u8 *src, *bake, **pic, *step[8]; u32 nsrc, nbake, npic; int nsteps, nfiles; } tx;
static u32 number(const u8 **p) { u32 v = 0; int k = 0; do v |= (u32)(**p & 127) << k, k += 7; while (*(*p)++ & 128); return v; }
static void texts_open(void)
{
    size_t n; const u8 *d = inflated(mk_texts + 4, mk_texts_end - mk_texts - 4, &n), *p = d + 24; u32 i, k, m;
    if (n != r32(mk_texts) || memcmp(d, "TXT1", 4)) stop("the tool is damaged");
    tx.nsrc = r32(d + 4); tx.nbake = r32(d + 8); tx.npic = r32(d + 12); tx.nsteps = r32(d + 16); tx.nfiles = r32(d + 20);
    tx.src = p; p += 8 * tx.nsrc; tx.bake = p; p += 76 * tx.nbake; tx.pic = big(sizeof *tx.pic * tx.npic);
    for (i = 0; i < tx.npic; i++) tx.pic[i] = p, p += (12 + 14 * r32(p + 8) + 3) & ~3u;
    for (i = 0; i < tx.nsteps; i++) for (tx.step[i] = p, p += 8, k = tx.nfiles; k--;) { for (m = r32(p + 32), n = r32(p + 36), p += 40; m--;) { const u32 v = number(&p); if (v & 1) number(&p); else p += v >> 1; } p = d + ((p - d + 3) & ~3); p += 4 * n; }
}
static int converted(const char *track, tfile *F)               /* those files of the converted disc, from its data track; how many there are */
{
    const int f = open(track, O_RDONLY | O_CLOEXEC); u8 b[2048], *dir; u32 at, n, i, base; int k, got = 0; const u8 *p = tx.step[0] + 8;
    if (f < 0 || pread(f, b, 2048, 16 * 2048) != 2048 || memcmp(b + 1, "CD001", 5)) { if (f >= 0) close(f); return 0; }
    at = r32(b + 158); n = r32(b + 166); base = at >= 45000 ? 45000 : 0; if (n > 4 << 20) n = 0;
    dir = big(n); if (pread(f, dir, n, (off_t)(at - base) * 2048) != (ssize_t)n) n = 0;
    for (k = 0; k < tx.nfiles; k++) {                           /* (their names, in order) */
        u32 m = r32(p + 32), np = r32(p + 36); memcpy(F[k].name, p, 12); F[k].name[12] = 0; F[k].d = NULL; p += 40;
        while (m--) { const u32 v = number(&p); if (v & 1) number(&p); else p += v >> 1; }
        p += -(uintptr_t)(p - tx.step[0]) & 3; p += 4 * np;
    }
    for (i = 0; i < n;) {
        const u8 *const e = dir + i; char s[32] = "";
        if (!e[0]) { i = (i / 2048 + 1) * 2048; continue; }
        if (e[32] < 30) memcpy(s, e + 33, e[32]);
        for (k = 0; k < tx.nfiles; k++) { const size_t z = strlen(F[k].name); if (!F[k].d && !strncmp(s, F[k].name, z) && !strncmp(s + z, ".DAT", 4) && (!s[z + 4] || s[z + 4] == ';')) {
            F[k].n = r32(e + 10); if (F[k].n > 32 << 20) continue;
            F[k].d = big(F[k].n + 64); if (pread(f, F[k].d, F[k].n, (off_t)(r32(e + 2) - base) * 2048) == (ssize_t)F[k].n) got++;
        } }
        i += e[0];
    }
    free(dir); close(f); return got;
}
static struct { u32 h; block *b; } tsheet[64]; static int ntsheet;
static const u8 *old_menu; static u32 old_menu_n;
typedef struct { const pix *p; u32 *own; int w, h; } tpic;      /* line by line */
static tpic source(u32 k)
{
    const u32 h = r32(tx.src + 8 * k), t = r32(tx.src + 8 * k + 4); int i; tpic r = { 0 };
    if (h && h < 256) { block *const b = block_res(h); if (t >= (u32)b->nheads) stop("bad data on the disc"); r.p = flat(b, t); r.w = wide(b, t); r.h = high(b, t); return r; }     /* a texture of a block of models */
    if (!h) {                                                   /* a picture of 4 bits a channel in the old MENU: the pad's buttons */
        const u8 *const q = old_menu + r32(old_menu + 24) + 16 * t; const u32 at = r32(q + 8); int x, y, s;
        r.w = r16(q); r.h = r16(q + 2); s = r.w < r.h ? r.w : r.h; if (r16(q + 4) != 2 || at + 2 * (u32)(r.w * r.h) > old_menu_n) stop("the converted disc is another version");
        r.own = NEW(u32, r.w * r.h);
        for (y = 0; y < r.h; y++) for (x = 0; x < r.w; x++) { const u32 v = r16(old_menu + at + 2 * twiddle(x, y, s)); const rgba c = { (v >> 8 & 15) * 17, (v >> 4 & 15) * 17, (v & 15) * 17, (v >> 12) * 17 }; memcpy(r.own + y * r.w + x, &c, 4); }
        return r;
    }
    for (i = 0; i < ntsheet && tsheet[i].h != h; i++) ;
    if (i == ntsheet) { if (i == 64) stop("too many textures"); tsheet[i].h = h; tsheet[i].b = sheet(needed(entry_h("SPRITE.PS2", h), "a picture")); ntsheet++; }
    if (t >= (u32)tsheet[i].b->nheads) stop("bad data on the disc");
    r.p = flat(tsheet[i].b, t); r.w = wide(tsheet[i].b, t); r.h = high(tsheet[i].b, t); return r;
}
static rgba dot(const tpic *t, int x, int y) { const int i = y * t->w + x; rgba c; if (t->own) memcpy(&c, t->own + i, 4); else c = t->p->pal[IDX(t->p, i)]; return c; }
static struct { u32 k; tpic t; } baked[256]; static int nbaked;
static tpic bake(u32 k)                                         /* a piece whose alpha is also another's, laid over it with its own place, size and turn */
{
    const u8 *const d = tx.bake + 76 * k; const tpic C = source(r16(d)), M = source(r16(d + 2)); double v[18]; int i, x, y, L, T, R, B, l, t, r, b; tpic o = { 0 };
    for (i = 0; i < nbaked; i++) if (baked[i].k == k) return baked[i].t;
    for (i = 0; i < 18; i++) v[i] = rf(d + 4 + 4 * i);
    L = most(0, floor(v[0])); T = most(0, floor(v[1])); R = least(C.w, ceil(v[2])); B = least(C.h, ceil(v[3])); o.w = R - L; o.h = B - T; if (o.w < 1 || o.h < 1) stop("bad data on the disc");
    l = most(0, floor(v[6])); t = most(0, floor(v[7])); r = least(M.w, ceil(v[8])); b = least(M.h, ceil(v[9])); o.own = NEW(u32, o.w * o.h);
#define MASK(X, Y) ((X) >= l && (X) < r && (Y) >= t && (Y) < b ? dot(&M, X, Y).a / 255. : 0)
    for (y = T; y < B; y++) for (x = L; x < R; x++) {
        const double p = (x + .5 - v[0]) * v[4] / (v[2] - v[0]), q = (y + .5 - v[1]) * v[5] / (v[3] - v[1]), X = p * v[12] + q * v[14] + v[16], Y = p * v[13] + q * v[15] + v[17], U = v[6] + X * (v[8] - v[6]) / v[10] - .5, V = v[7] + Y * (v[9] - v[7]) / v[11] - .5;
        const double fu = U - floor(U), fv = V - floor(V); const int u0 = (int)least(1e6, most(-1e6, floor(U))), v0 = (int)least(1e6, most(-1e6, floor(V))); rgba c = dot(&C, x, y);
        c.a = (int)rint(c.a * (MASK(u0, v0) * (1 - fu) * (1 - fv) + MASK(u0 + 1, v0) * fu * (1 - fv) + MASK(u0, v0 + 1) * (1 - fu) * fv + MASK(u0 + 1, v0 + 1) * fu * fv)); memcpy(o.own + (y - T) * o.w + x - L, &c, 4);
    }
    if (nbaked < 256) baked[nbaked].k = k, baked[nbaked++].t = o;
    return o;
}
static u8 *painted(u32 k, u32 *size)                            /* a new picture, as the file has it */
{
    const u8 *const d = tx.pic[k]; const int w = r16(d), h = r16(d + 2), fmt = r16(d + 4), over = r16(d + 6), n = r32(d + 8); const u32 *const O = order(0, w, h); u32 *const o = NEW(u32, w * h), *slot, *at; int i, x, y; pix p = { 0 }; u8 *out; u32 more, mask = 1023; double *f = over ? NEW(double, 4 * w * h) : NULL;
    for (i = 0; i < n; i++) {
        const u8 *const q = d + 12 + 14 * i; const u32 from = r16(q); const int sx = s16(q + 2), sy = s16(q + 4), cw = s16(q + 6), hh = s16(q + 8), dx = s16(q + 10), dy = s16(q + 12); const tpic t = from & 0x8000 ? bake(from & 0x7fff) : source(from);
        if (sx < 0 || sy < 0 || dx < 0 || dy < 0 || sx + cw > t.w || sy + hh > t.h || dx + cw > w || dy + hh > h) stop("bad data on the disc");
        for (y = 0; y < hh; y++) for (x = 0; x < cw; x++) {
            const rgba c = dot(&t, sx + x, sy + y); const int a = (dy + y) * w + dx + x;
            if (!over) memcpy(o + a, &c, 4);
            else { const double al = c.a / 255.; f[4 * a] = c.r * al + f[4 * a] * (1 - al); f[4 * a + 1] = c.g * al + f[4 * a + 1] * (1 - al); f[4 * a + 2] = c.b * al + f[4 * a + 2] * (1 - al); f[4 * a + 3] = al * 255 + f[4 * a + 3] * (1 - al); }
        }
    }
    if (over) for (i = 0; i < w * h; i++) { const rgba c = { rint(f[4 * i]), rint(f[4 * i + 1]), rint(f[4 * i + 2]), rint(f[4 * i + 3]) }; memcpy(o + i, &c, 4); }
    /* its colours */
    p.n = w * h; p.w = NEW(u32, p.n); while (mask < 2u * p.n) mask = 2 * mask + 1;
    slot = calloc(mask + 1, 4); at = big(4 * p.n); if (!slot) stop("no memory");
    for (i = 0; i < w * h; i++) { const u32 c = o[O[i]]; u32 q = (c * 0x9e3779b1u ^ c >> 15) & mask; while (slot[q] && at[slot[q] - 1] != c) q = (q + 1) & mask; if (!slot[q]) at[p.npal] = c, slot[q] = ++p.npal; p.w[i] = slot[q] - 1; }
    p.pal = (rgba *)at; free(slot);
    if (fmt & 0x100) { squares(&p, p.n / 4, fmt & 255, &out, size, &more, 1); }
    else { *size = 2 * p.n; out = big(*size); memcpy(out, as_texels(&p, fmt, 128), *size); }
    free(at); return out;
}
static int fits(int step, const tfile *old)                     /* whether those are the files that a step starts from */
{
    const u8 *p = tx.step[step] + 8; int k;
    for (k = 0; k < tx.nfiles; k++) {
        u32 m = r32(p + 32), np = r32(p + 36); u64 h; memcpy(&h, p + 12, 8); if (!old[k].d || old[k].n < r32(p + 20) || mix(old[k].d, r32(p + 20)) != h) return 0;
        for (p += 40; m--;) { const u32 v = number(&p); if (v & 1) number(&p); else p += v >> 1; }
        p += -(uintptr_t)(p - tx.step[step]) & 3; p += 4 * np;
    }
    return 1;
}
static void texts_of(int step, const tfile *old, tfile *new)
{
    const u8 *p = tx.step[step] + 8; char id[5] = { 0 }; int k, l; u32 i; data t; u8 *words_; u32 nw;
    memcpy(id, tx.step[step], 4); for (l = 0; strcmp(LANG[l].id, id); l++) ;
    t = needed(entry_h("TEXT.PS2", hash_of(LANG[l].text)), "the texts"); nw = (t.n + 1) / 2; words_ = big(nw); for (i = 0; i < nw; i++) words_[i] = t.d[2 * i];
    old_menu = old[0].d; old_menu_n = old[0].n; again();
    for (k = 0; k < tx.nfiles; k++) {
        const u32 so = r32(p + 20), n = r32(p + 24), sn = r32(p + 28), np = r32(p + 36); u32 m = r32(p + 32), at = 0, last = 0, to, z; int ord; u8 *const o = calloc(1, n + 1); const u8 *tab;
        if (!o || sn > n) stop("no memory");
        for (p += 40; m--;) {
            u32 v = number(&p), c = v >> 1; if (c > sn - at) stop("the tool is damaged");
            if (v & 1) { const u32 z = number(&p); last += z & 1 ? -(z >> 1) - 1 : z >> 1; for (; c--; at++, last++) o[at] = last < so ? old[k].d[last] : last - so < nw ? words_[last - so] : 0; }
            else memcpy(o + at, p, c), p += c, at += c;
        }
        p += -(uintptr_t)(p - tx.step[step]) & 3; ord = !memcmp(o, "ORD7", 4); tab = ord ? o + 56 : o + r32(o + 24);     /* (a file of models has its textures after the rest) */
        for (i = 0; i < np; i++) {
            const u32 q = r32(p + 4 * i); z = r32(ord ? tab + 24 * i + 20 : tab + 16 * i + 12); to = ord ? sn + r32(tab + 24 * i + 16) : r32(tab + 16 * i + 8); if (to > n || z > n - to) stop("the tool is damaged");
            if (q >> 31) { u32 size; u8 *const d = painted(q & 0x7fffffff, &size); if (size != z) stop("a picture of %s", old[k].name); memcpy(o + to, d, z); free(d); }
            else { if (q > old[k].n || z > old[k].n - q) stop("the tool is damaged"); memcpy(o + to, old[k].d + q, z); }
        }
        p += 4 * np; memcpy(new[k].name, old[k].name, 13); new[k].d = o; new[k].n = n; ntsheet = nbaked = 0; again(); printf("%s %s\n", LANG[l].up, new[k].name); fflush(stdout);
    }
    free(words_);
}
static void language(const char *dir, int step, const tfile *old, tfile *new)
{
    char name[16]; int i, k, l; texts_of(step, old, new); for (l = 0; memcmp(LANG[l].id, tx.step[step], 3); l++) ;
    nitems = 0; grades(LANG[l].folder); results(LANG[l].folder); prize(LANG[l].folder);
    for (k = 0; k < tx.nfiles; k++) { snprintf(items[nitems].name, sizeof items->name, "X%s", new[k].name); items[nitems].d = new[k].d; items[nitems++].n = new[k].n; }
    snprintf(name, sizeof name, "LANG_%s.DAT", LANG[l].up); things_out(dir, name); for (i = 0; i < nitems - tx.nfiles; i++) free(items[i].d);
    nitems = 0;
}
static void languages(const char *dir, const char *track)
{
    tfile disc_[TFILES], es[TFILES], new[TFILES]; int from, i, k, state; pid_t pid;
    texts_open(); if (converted(track, disc_) != tx.nfiles || (!fits(from = 0, disc_) && !fits(from = 1, disc_))) { printf("(another version of the converted disc: its own language alone)\n"); return; }
    language(dir, from, disc_, es); for (k = 0; k < tx.nfiles; k++) free(disc_[k].d);
    /* the other four, two on each processor */
    if ((pid = fork()) < 0) stop("no memory");
    if (!pid) prctl(PR_SET_PDEATHSIG, SIGKILL);
    for (i = pid ? 2 : 3; i < 6; i += 2) { language(dir, i, es, new); for (k = 0; k < tx.nfiles; k++) free(new[k].d); }
    if (!pid) _exit(0);
    if (waitpid(pid, &state, 0) != pid || state) stop(WIFEXITED(state) && WEXITSTATUS(state) == 2 ? "no room on the card, or no memory" : "the languages");
}
/* lang: that of the voices, as the converted disc's. Some of the cars go on the other processor */
const int ps2make_lines = 554;
int ps2make_is(const char *image)                               /* whether that is an image of the disc: no more than a look at its folder */
{
    u8 b[2048]; const int f = open(image, O_RDONLY | O_CLOEXEC); int ok = 0;
    if (f < 0) return 0;
    if (pread(f, b, 2048, 16 * 2048) == 2048 && !memcmp(b + 1, "CD001", 5) && pread(f, b, 2048, (off_t)r32(b + 158) * 2048) == 2048) ok = memmem(b, 2048, "SLES_539.98", 11) != NULL;
    close(f); return ok;
}
/* what later versions of the game ask for besides: a small file of its own, made in a moment, so that a player who has the rest
   already does not wait for it all again (prepare.sh) */
int ps2make_more(const char *image, const char *dir) { open_disc(image); endings_start(); pointing(); things_out(dir, "MORE.DAT"); return 0; }
int ps2make(const char *image, const char *dir, const char *lang, const char *track)
{
    enum { ROOM = 64 << 20, CARS = 9 }; u8 *const shared = mmap(NULL, ROOM, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0); pid_t pid; int state, i, first; size_t at = 0; struct statvfs v;
    cpu_set_t all; CPU_ZERO(&all); CPU_SET(0, &all); CPU_SET(1, &all); sched_setaffinity(0, sizeof all, &all); prctl(PR_SET_PDEATHSIG, SIGKILL); setpriority(PRIO_PROCESS, 0, -5); alarm(1800);     /* (the game keeps to one of the two) */
    lang = !strcmp(lang, "en") ? "ENGLISHC" : !strcmp(lang, "fr") ? "FRENCH" : !strcmp(lang, "de") ? "GERMAN" : !strcmp(lang, "it") ? "ITALIAN" : "SPANISH";
    SUN[0] = .3 / sqrt(.98); SUN[1] = .8 / sqrt(.98); SUN[2] = .5 / sqrt(.98); if (shared == MAP_FAILED) stop("no memory");
    if (!statvfs(dir, &v) && (u64)v.f_bavail * v.f_frsize < (track ? 290u : 110u) << 20) stop("no room on the card");
#ifdef ONLY_TEXTS
    open_disc(image); languages(dir, track); return 0;
#endif
    open_disc(image); stages(); one_file(dir, "UVPLACES.DAT", uv_places()); one_file(dir, "CAMPCARS.DAT", camp_cars()); mirrors(dir);
    if (!(pid = fork())) {
        prctl(PR_SET_PDEATHSIG, SIGKILL);
        tuned(0, CARS); for (i = 0; i < nitems; i++) { if (at + items[i].n + 64 > ROOM) stop("no room for the cars"); memcpy(shared + at, items[i].name, 13); memcpy(shared + at + 16, &(u32){ items[i].n }, 4); memcpy(shared + at + 32, items[i].d, items[i].n); at += (32 + items[i].n + 31) & ~31; }
        _exit(0);
    }
    if (pid < 0) stop("no memory");
    signs(); gate(); walls(); shut(); placed(); alive(); sounds(lang); drivers(); grades(lang); results(lang); prize(lang); first = nitems; nitems += 2 * CARS; tuned(CARS, 15); endings();
    if (waitpid(pid, &state, 0) != pid || state) stop(WIFEXITED(state) && WEXITSTATUS(state) == 2 ? "no memory" : "the tuned cars");
    for (i = 0; i < 2 * CARS; i++) { memcpy(items[first + i].name, shared + at, 13); items[first + i].n = r32(shared + at + 16); items[first + i].d = shared + at + 32; at += (32 + items[first + i].n + 31) & ~31; }
    things_out(dir, "EXTRAS.DAT"); if (track) for (i = 0; i < first; i++) free(items[i].d);
    if (track) languages(dir, track);
    return 0;
}
#ifndef PS2MAKE_IN_GAME                                         /* (pnd/pnd_make.h) */
int main(int argc, char **argv)
{
    if (argc < 3 || argc > 5) { printf("ps2make PS2.iso FOLDER [en|fr|de|it|es [TRACK] | more]\n"); return 1; }
    if (!ps2make_is(argv[1])) stop("%s is not the European disc of OutRun 2006 Coast 2 Coast (SLES-53998)", argv[1]);
    if (argc == 4 && !strcmp(argv[3], "more")) return ps2make_more(argv[1], argv[2]);
    return ps2make(argv[1], argv[2], argc > 3 ? argv[3] : "es", argc > 4 ? argv[4] : NULL);
}
#endif
