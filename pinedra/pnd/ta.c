/* The parameters between the engine and the core. The PowerVR draws hidden and empty triangles for free and the engine
   counts on it; this core pays for each, so strips lose the triangles that cover no pixel. And most textures have no
   mipmaps (the chip has them only for square ones): seen small, each pixel misses the core's texture cache. Those get a
   square copy of half the size with mipmaps in the second 8 MB of texture memory, for the strips seen small.
   A compressed (VQ) texture costs the core nine reads for each line of its cache, a plain one a single burst: the others
   are drawn from a plain copy, the same texels (PLAIN).
   And half the triangles lie behind others: those that are surely hidden go too (the grid, below). */
#include <arm_neon.h>
#include <math.h>
#include <pthread.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/syscall.h>
#include <unistd.h>
#include "ta.h"
#include "vr2.h"
#include "vtx4.h"

#define VRAM 0x800000u
#define N_TEX 2048
#define RATIO 2.0f                      /* texels a pixel from which the copy is used: the nearest mipmap's */

enum { NONE, ASKED, READY, NEVER };
struct tex {
    uint32_t tcw, size;                 /* the key: the header's texture word and size bits, and PLAIN */
    volatile uint32_t state, version;
    uint32_t alt, alt_size;             /* the copy's texture word and size code */
    uint32_t at, bytes, used;           /* its place in the second half, the last frame that used it */
    uint32_t times, since;              /* how often it was asked for since that frame */
    volatile uint32_t wait;             /* not asked again before this frame */
};
#define PLAIN 0x40u
static struct tex tex[N_TEX];
static uint32_t n_tex, frame;
static uint8_t shadow[VRAM];            /* what the engine loaded: texture memory is slow to read */
static uint8_t *alt_mem;
void *ta_alt_mem(void) { return alt_mem; }
static struct tex *volatile todo[256];
static volatile uint32_t todo_in, todo_out;
static volatile int working;
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t more = PTHREAD_COND_INITIALIZER;
int use_trim = 1;
static int use_alt = 1;
int use_plain = 1;
/* What came of a strip in the last frames, by its vertices' address: bits 3-0 how many frames in a row nothing of it was
   sent, 8 at most (all of it off the screen or behind others); bits 5-4 how it was sent if whole and hiding nothing
   (send_head's which): with ta_rest = n those are examined only every n frames. */
static int ta_rest;                     /* (4 near the starting grid, 2 with the filter busy) */
#define N_SEEN (1u << 20)
static uint8_t seen[N_SEEN], seen_xm[N_SEEN / 2];
static uint32_t stirred, no_rest;       /* those seen again in this frame; frames without a rest after a cut to another camera */
static uint32_t n_hide;                 /* triangles put on the grid */
static int sent_as;                     /* the last strip's which, 0 nothing of it */
static struct { uint32_t tris, kept, strips, alt, plain, heads, made, hidden, bare, whole, late, boxed; } st;

/* --- what is hidden: blocks of 8 x 4 pixels, each with a depth (1/w, 4.28) that all of it is nearer than, from the opaque
   triangles that came before. Everything errs to the side of drawing. Whole numbers where a branch waits for the answer:
   on the A9 one of the vector unit costs tens of clocks */
#define GW 160                          /* (1280 x 720 at most) */
#define GH 180                          /* (and one more row: they are written four blocks at a time) */
static int32_t deep[GH + 1][GW] __attribute__((aligned(64)));       /* the whole block is at least this near */
static struct { uint32_t some; int32_t z; } part[GH + 1][GW] __attribute__((aligned(64)));   /* and those pixels of it, this */
int use_occ = 1;                        /* 0: none; else the least area of a triangle that hides, in pixels (1: the default) */
static float least;
float ta_least = 400;                   /* (pvr.c's: smaller ones hide more and cost more) */
static uint32_t box_least = 400;        /* (its box's, twice that) */
static int hides, hidable;              /* the header's strips: may hide others, may be hidden */

static void grid_clear(void)
{
    for (unsigned y = 0; y < (pnd_h + 3) / 4; y++)
        memset(deep[y], 0, (pnd_w + 7) / 8 * sizeof **deep), memset(part[y], 0, (pnd_w + 7) / 8 * sizeof **part);
}

/* pixels x0..x1, y0..y1 no nearer than z: all behind? */
static inline int hidden(int32_t x0, int32_t y0, int32_t x1, int32_t y1, int32_t z)
{
    const uint32_t near = (uint32_t)z + (z >> 11) + 1;      /* (1/2000 nearer: the core's own rounding is far less) */
    x0 >>= 3, x1 >>= 3, y0 >>= 2, y1 >>= 2;
    const int32_t *d = deep[y0];
    do {
        for (int32_t x = x0; x <= x1; x++)
            if ((uint32_t)d[x] <= near)
                return 0;
        d += GW;
    } while (++y0 <= y1);
    return 1;
}

/* four blocks of a row: some, their pixels inside (a byte a line); t, their depths */
static inline void blocks(int32_t *d, uint32_t *pt, int32x4_t t, uint32x4_t some, uint32x4_t all)
{
    const int32x4_t was = vld1q_s32(d);
    uint32x4x2_t p = vld2q_u32(pt);
    const int32x4_t zw = vreinterpretq_s32_u32(p.val[1]);
    const uint32x4_t near = vandq_u32(some, vcgtq_s32(t, was)), full = vceqq_u32(near, all);
    const uint32x4_t put = vbicq_u32(near, full), any = vtstq_u32(put, put);
    /* what was there is nothing (its depth is 0), no use or far behind this: it starts again */
    const uint32x4_t again = vandq_u32(any, vcgtq_s32(vsubq_s32(t, zw), vsubq_s32(zw, was)));
    const uint32x4_t w = vorrq_u32(put, vbicq_u32(p.val[0], again));
    const int32x4_t z = vbslq_s32(any, vbslq_s32(again, t, vminq_s32(t, zw)), zw);
    const uint32x4_t done = vceqq_u32(w, all);
    vst1q_s32(d, vbslq_s32(full, t, vbslq_s32(done, z, was)));
    p.val[0] = vbicq_u32(w, done), p.val[1] = vbicq_u32(vreinterpretq_u32_s32(z), done);
    vst2q_u32(pt, p);
}

/* a triangle on the grid: only the pixels surely inside, at the depth of each block's farthest corner. at: its corners in
   1/256 of a pixel */
static void hide(const float *a, const float *b, const float *c, const int32_t *at)
{
    if (at[1] > at[3]) { const float *t = a; a = b, b = t; }
    if ((at[1] > at[3] ? at[1] : at[3]) > at[5]) { const float *t = b; b = c, c = t; }
    if (a[1] > b[1]) { const float *t = a; a = b, b = t; }
    for (int i = 0; i < 6; i++)
        if ((uint32_t)(at[i] + (4096 << 8)) > 8192u << 8)
            return;
    /* a the top, b, c the bottom */
    const float tall = c[1] - a[1], up = b[1] - a[1], down = c[1] - b[1], bx = b[0] - a[0], cx = c[0] - a[0];
    const float area = bx * tall - up * cx, k = 1 / area;
    if (!(area >= 2 * least || area <= -2 * least))
        return;
    const float zx = ((b[2] - a[2]) * tall - (c[2] - a[2]) * up) * k, zy = ((c[2] - a[2]) * bx - (b[2] - a[2]) * cx) * k;
    const float ab = a[2] < b[2] ? a[2] : b[2], AB = a[2] > b[2] ? a[2] : b[2];
    const float zl = ab < c[2] ? ab : c[2], zm = AB > c[2] ? AB : c[2];
    if (!(zl > 0) || zm + 8 * __builtin_fabsf(zx) + 4 * __builtin_fabsf(zy) > 7.5f)
        return;
    int32_t j = a[1] < 0 ? 0 : (int32_t)(a[1] + .51f), last = c[1] < 1 ? -1 : (int32_t)(c[1] + .49f) - 1;
    int32_t knee = b[1] < 0 ? 0 : (int32_t)(b[1] + .5f);
    const float m = cx / tall;
    float m1 = 0, m2 = 0;
    if (up < 1) j = j > knee ? j : knee;                /* (a side that is nearly level: its rows are left out) */
    else m1 = bx / up;
    if (down < 1) last = last < knee - 1 ? last : knee - 1;
    else m2 = (c[0] - b[0]) / down;
    if (last >= (int32_t)pnd_h) last = pnd_h - 1;
    if (j > last)
        return;
    /* x of the long side and of the two others at the row j or the knee's, 16.16, half a pixel on and with the slack inwards */
    const int right = area > 0;         /* b lies to the right of the long side */
    #define SLACK(m) (.02f + .01f * __builtin_fabsf(m))
    const float y = j + .5f, yk = (knee > j ? knee : j) + .5f, s = right ? 1 : -1;
    const int32_t x = (int32_t)((a[0] + (y - a[1]) * m + s * SLACK(m) + .5f) * 65536), dx = (int32_t)(m * 65536);
    const int32_t x1 = (int32_t)((a[0] + (y - a[1]) * m1 - s * SLACK(m1) + .5f) * 65536), dx1 = (int32_t)(m1 * 65536);
    const int32_t x2 = (int32_t)((b[0] + (yk - b[1]) * m2 - s * SLACK(m2) + .5f) * 65536), dx2 = (int32_t)(m2 * 65536);
    /* the depth, 4.28: the plane from a's pixel, a little under for the rounding of 1280 steps */
    const int32_t ox = (int32_t)a[0], oy = (int32_t)a[1], zxi = (int32_t)(zx * 268435456.0f), zyi = (int32_t)(zy * 268435456.0f);
    const int32_t low = (int32_t)(zl * 268435456.0f);
    const uint32_t z00 = (uint32_t)(int32_t)((a[2] - zx * (a[0] - ox) - zy * (a[1] - oy)) * 268435456.0f) - 2100
        + (uint32_t)zxi * (uint32_t)((zxi < 0 ? 7 + 1 : 0) - ox) + (uint32_t)zyi * (uint32_t)((zyi < 0 ? 4 : 0) - oy);
    /* each line's first pixel and the one after its last; those outside, nothing */
    static int16_t ends[2][4 * GH + 8] __attribute__((aligned(8)));
    static const int32_t four[4] = { 0, 1, 2, 3 };
    static const int8_t eight[16] = { 0, 0, 0, 0, 8, 8, 8, 8, 16, 16, 16, 16, 24, 24, 24, 24 };
    const int32x4_t i4 = vld1q_s32(four);
    const int16x4_t none = vdup_n_s16(0), never = vdup_n_s16(0x7FFF);
    #define SIDE(which, x, dx, from, to) do { \
        int32x4_t v = vmlaq_n_s32(vdupq_n_s32(x), i4, dx); \
        const int32x4_t dv = vdupq_n_s32((int32_t)(4 * (uint32_t)(dx))); \
        for (int32_t l = from; l < (to); l += 4, v = vaddq_s32(v, dv)) \
            vst1_s16(ends[which] + l, vshrn_n_s32(v, 16)); \
    } while (0)
    vst1_s16(ends[0] + (j & ~3), never), vst1_s16(ends[1] + (j & ~3), none);
    SIDE(!right, x, dx, j, last + 1);
    if (j < knee) SIDE(right, x1, dx1, j, knee <= last ? knee : last + 1);
    if (knee <= last) SIDE(right, x2, dx2, knee > j ? knee : j, last + 1);
    vst1_s16(ends[0] + last + 1, never), vst1_s16(ends[1] + last + 1, none);
    /* the rows of blocks, four at a time */
    const int8x16_t k8 = vld1q_s8(eight), ones = vdupq_n_s8(-1);
    const uint32_t z8 = 8 * (uint32_t)zxi;
    const int32x4_t zi = vmulq_n_s32(i4, (int32_t)z8), far = vdupq_n_s32(low);
    const int16x4_t wide = vdup_n_s16(pnd_w);
    int32_t r = j >> 2;
    uint32_t zr = z00 + (uint32_t)zyi * (uint32_t)(4 * r);
    int32_t *d = deep[r];
    uint32_t *pt = &part[r][0].some;
    for (; r <= last >> 2; r++, zr += 4 * (uint32_t)zyi, d += GW, pt += 2 * GW) {
        const int16x4_t p = vmax_s16(vld1_s16(ends[0] + 4 * r), none), q = vmin_s16(vld1_s16(ends[1] + 4 * r), wide);
        int16x4_t m = vpmin_s16(p, vmvn_s16(q));
        m = vpmin_s16(m, m);
        const uint32_t both = vget_lane_u32(vreinterpret_u32_s16(m), 0);
        const int32_t from = both & 0xFFFF, to = (int16_t)~(both >> 16);
        if (from >= to)
            continue;
        int32_t n = from >> 3, f = 0, e = 0;
        __builtin_prefetch(d + GW + n, 1), __builtin_prefetch(pt + 2 * (GW + n), 1), __builtin_prefetch(pt + 2 * (GW + n) + 8, 1);
        int16x8_t pq = vsubq_s16(vcombine_s16(p, q), vdupq_n_s16(8 * n));
        if (to - 8 * n > 64) {          /* a wide one: the blocks between f and e are whole */
            const int16x4_t a4 = vpmax_s16(p, p), b4 = vpmin_s16(q, q);
            f = (vget_lane_s16(vpmax_s16(a4, a4), 0) + 7) >> 3, e = vget_lane_s16(vpmin_s16(b4, b4), 0) >> 3;
        }
        for (;;) {
            const int32x2_t by = vreinterpret_s32_s8(vqmovn_s16(pq));
            const int8x16_t a4 = vshlq_s8(ones, vqsubq_s8(vreinterpretq_s8_s32(vdupq_lane_s32(by, 0)), k8));
            const int8x16_t b4 = vshlq_s8(ones, vqsubq_s8(vreinterpretq_s8_s32(vdupq_lane_s32(by, 1)), k8));
            const int32x4_t t = vmaxq_s32(vaddq_s32(vdupq_n_s32((int32_t)(zr + z8 * (uint32_t)n)), zi), far);
            blocks(d + n, pt + 2 * n, t, vreinterpretq_u32_s8(vbicq_s8(a4, b4)), vreinterpretq_u32_s8(ones));
            const int32_t was = n;
            n += 4;
            if (8 * n >= to)
                break;
            if (n >= f && n + 4 <= e) {
                int32x4_t z = vaddq_s32(vdupq_n_s32((int32_t)(zr + z8 * (uint32_t)n)), zi);
                const int32x4_t z32 = vdupq_n_s32((int32_t)(4 * z8));
                do {
                    vst1q_s32(d + n, vmaxq_s32(vld1q_s32(d + n), vmaxq_s32(z, far)));
                    z = vaddq_s32(z, z32), n += 4;
                } while (n + 4 <= e);
                if (8 * n >= to)
                    break;
            }
            pq = vsubq_s16(pq, vdupq_n_s16(8 * (n - was)));
        }
    }
}

/* no pixel's centre inside, of the few in the triangle's box b? Its corners a in 1/256 of a pixel, two
   units of slack. Whole numbers: the A9's vector unit would spend the time waiting for itself */
static inline int bare(const int32_t *a, const int32_t *b)
{
    const int32_t px = b[0] * 256 + 128, py = b[1] * 256 + 128, x0 = a[0], y0 = a[1], x1 = a[2], y1 = a[3], x2 = a[4], y2 = a[5];
    int32_t ax = x1 - x0, ay = y1 - y0, bx = x2 - x1, by = y2 - y1, cx = x0 - x2, cy = y0 - y2;
    int32_t e0 = ax * (py - y0) - ay * (px - x0), e1 = bx * (py - y1) - by * (px - x1), e2 = cx * (py - y2) - cy * (px - x2);
    if (ax * by - ay * bx < 0)          /* (the other way round: all signs turned) */
        e0 = -e0, e1 = -e1, e2 = -e2, ax = -ax, ay = -ay, bx = -bx, by = -by, cx = -cx, cy = -cy;
    e0 += 2 * (abs(ax) + abs(ay)), e1 += 2 * (abs(bx) + abs(by)), e2 += 2 * (abs(cx) + abs(cy));
    if ((e0 | e1 | e2) >= 0)
        return 0;
    const int32_t w = b[4] - b[0], h = b[5] - b[1];
    if (!(w | h))
        return 1;
    ax *= 256, ay *= 256, bx *= 256, by *= 256, cx *= 256, cy *= 256;
    for (int32_t y = 0; ; y++) {
        int32_t f0 = e0, f1 = e1, f2 = e2;
        for (int32_t x = w; ; x--) {
            if ((f0 | f1 | f2) >= 0)
                return 0;
            if (!x)
                break;
            f0 -= ay, f1 -= by, f2 -= cy;
        }
        if (y == h)
            return 1;
        e0 += ax, e1 += bx, e2 += cx;
    }
}

/* --- The stage's strips of which the last frame had nothing to send, or that lay behind the whole of it, wait until the
   rest of the opaque list is on the grid: most still lie behind. A box around a strip's vertices, in the model's axes and
   kept from the first time, tells so without them */
int use_wait = 1;
#define N_BOX (1u << 16)                /* (a few thousand are asked for a frame) */
#define N_LATE 8192u
#define N_GROUP 512u
#define N_XM 32u
static struct box { const float *v; uint32_t n; float c[3], h[3]; } boxes[N_BOX] __attribute__((aligned(32)));    /* n: and the moves then */
static volatile uint32_t moves;
void ta_moved(void) { moves++; }        /* models moved or gone: the boxes made before are not theirs */
static struct { const float *v; const uint32_t *ofs; uint32_t at; uint16_t n, group; } late[N_LATE];
static uint32_t n_late, n_group, n_xm;
static struct { uint32_t h[16]; struct tex *cur, *plain; const float *xm_at; uint16_t words, xm; uint8_t hides, hidable; } group[N_GROUP];
static struct mat { const float *from; float m[16], aw[4]; } mats[N_XM];     /* aw: how much the depth can change along each axis */
static struct { int32_t b[8]; } sent[2048];                                 /* strips sent, their span as in strip() and their place in seen */
static uint32_t n_sent;
static int32_t whole[8] __attribute__((aligned(16)));                       /* strip()'s last one's span */

static inline struct box *box_at(const float *v) { return &boxes[((uintptr_t)v >> 3) * 2654435761u >> 16]; }

static void box_of(const float *v, uint32_t n, int anew)
{
    struct box *const b = box_at(v);
    const uint32_t key = n | moves << 9;
    if (b->v == v && b->n == key && !anew)
        return;
    float32x4_t lo = vld1q_f32(v), hi = lo;
    for (uint32_t i = 1; i < n; i++) {
        const float32x4_t p = vld1q_f32(v + 6 * i);
        lo = vminq_f32(lo, p), hi = vmaxq_f32(hi, p);
    }
    float c[4], h[4];
    vst1q_f32(c, vmulq_n_f32(vaddq_f32(lo, hi), .5f)), vst1q_f32(h, vmulq_n_f32(vsubq_f32(hi, lo), .5f));
    b->v = v, b->n = key;
    for (int i = 0; i < 3; i++)
        b->c[i] = c[i], b->h[i] = h[i] + .002f;         /* (the world is some kilometres wide: a float's step) */
}

/* all of the box beyond one edge of the screen, or behind the grid? */
static int boxed(const struct mat *x, const struct box *b)
{
    const float32x2_t c = vld1_f32(b->c), ch = vld1_f32(b->c + 2), h = vld1_f32(b->h + 1);
    const float32x4_t m0 = vld1q_f32(x->m), m1 = vld1q_f32(x->m + 4), m2 = vld1q_f32(x->m + 8);
    const float32x4_t p = vmlaq_lane_f32(vmlaq_lane_f32(vmlaq_lane_f32(vld1q_f32(x->m + 12), m0, c, 0), m1, c, 1), m2, ch, 0);
    const float32x2_t w = vdup_lane_f32(vget_high_f32(p), 1), aw = vmul_f32(vld1_f32(x->aw + 1), h);
    const float32x2_t wn = vsub_f32(w, vmla_lane_f32(vpadd_f32(aw, aw), vld1_dup_f32(x->aw), ch, 1));      /* its nearest */
    float32x2_t iw = vrecpe_f32(w), in = vrecpe_f32(wn);
    iw = vmul_f32(iw, vrecps_f32(w, iw)), in = vmul_f32(in, vrecps_f32(wn, in));
    iw = vmul_f32(iw, vrecps_f32(w, iw)), in = vmul_f32(in, vrecps_f32(wn, in));
    /* the edges: with no division, so of the nearest boxes too */
    const float32x2_t all = { 640, 480 }, none = vdup_n_f32(0), slack = vdup_n_f32(.25f);       /* (the rounding of a world some kilometres wide) */
    float32x2_t r0 = vmla_lane_f32(slack, vabs_f32(vget_low_f32(m0)), ch, 1);
    r0 = vmla_lane_f32(vmla_lane_f32(r0, vabs_f32(vget_low_f32(m1)), h, 0), vabs_f32(vget_low_f32(m2)), h, 1);
    float32x2_t r1 = vmla_lane_f32(slack, vabs_f32(vmls_lane_f32(vget_low_f32(m0), all, vget_high_f32(m0), 1)), ch, 1);
    r1 = vmla_lane_f32(r1, vabs_f32(vmls_lane_f32(vget_low_f32(m1), all, vget_high_f32(m1), 1)), h, 0);
    r1 = vmla_lane_f32(r1, vabs_f32(vmls_lane_f32(vget_low_f32(m2), all, vget_high_f32(m2), 1)), h, 1);
    const uint32x2_t off = vorr_u32(vclt_f32(vadd_f32(vget_low_f32(p), r0), none), vcgt_f32(vsub_f32(vmls_f32(vget_low_f32(p), all, w), r1), none));
    const float32x2_t s = vmul_f32(vget_low_f32(p), iw);
    /* a point c + d of it is seen at (P + d M) / (W + d Mw): from s no farther than |d (M - s Mw)| / wn */
    float32x2_t e = vmul_lane_f32(vabs_f32(vmls_lane_f32(vget_low_f32(m0), s, vget_high_f32(m0), 1)), ch, 1);
    e = vmla_lane_f32(e, vabs_f32(vmls_lane_f32(vget_low_f32(m1), s, vget_high_f32(m1), 1)), h, 0);
    e = vmla_lane_f32(e, vabs_f32(vmls_lane_f32(vget_low_f32(m2), s, vget_high_f32(m2), 1)), h, 1);
    e = vmla_f32(vdup_n_f32(.1f), vadd_f32(e, vdup_n_f32(.25f)), in);       /* (and the rounding of a world some kilometres wide) */
    const int32x2_t edge = vcreate_s32((pnd_w - 1) | (uint64_t)(pnd_h - 1) << 32);
    const int32x2_t lo = vmax_s32(vshr_n_s32(vqadd_s32(vcvt_n_s32_f32(vsub_f32(s, e), 8), vdup_n_s32(127)), 8), vdup_n_s32(0));
    const int32x2_t hi = vmin_s32(vshr_n_s32(vqadd_s32(vcvt_n_s32_f32(vadd_f32(s, e), 8), vdup_n_s32(-128)), 8), edge);
    int32_t r[8];
    uint32_t beyond[2];
    vst1q_s32(r, vcombine_s32(lo, hi)), vst1_s32(r + 4, vcvt_n_s32_f32(in, 28)), vst1_s32(r + 6, vreinterpret_s32_f32(wn)), vst1_u32(beyond, off);
    if (beyond[0] | beyond[1])
        return 1;
    if (r[6] < 0x3E800000)              /* (nearer than 1/4: not told) */
        return 0;
    return r[0] > r[2] || r[1] > r[3] || hidden(r[0], r[1], r[2], r[3], r[4]);
}

static const struct mat *mat_of(const float *xm)
{
    for (uint32_t i = n_xm; i-- > 0; )
        if (mats[i].from == xm)
            return mats + i;
    if (n_xm == N_XM)
        return 0;
    struct mat *const x = mats + n_xm++;
    x->from = xm, memcpy(x->m, xm, sizeof x->m);
    for (int i = 0; i < 3; i++)
        x->aw[i] = __builtin_fabsf(xm[4 * i + 3]);
    return x;
}

/* --- the copies */
static uint32_t spread(uint32_t v)
{
    v = (v | v << 8) & 0x00FF00FF, v = (v | v << 4) & 0x0F0F0F0F, v = (v | v << 2) & 0x33333333;
    return (v | v << 1) & 0x55555555;
}
static uint32_t twiddle(uint32_t u, uint32_t v, uint32_t w, uint32_t h)
{
    const uint32_t m = w < h ? w : h;
    return (spread(u & (m - 1)) << 1 | spread(v & (m - 1))) + (u / m + v / m) * m * m;
}

typedef struct { uint16_t r, g, b, a; } px;     /* 8 bits each, colour times alpha */
static px texel(uint32_t c, int fmt)
{
    px p;
    if (fmt == 1)
        return (px){ (c >> 8 & 0xF8) | (c >> 13 & 7), (c >> 3 & 0xFC) | (c >> 9 & 3), (c << 3 & 0xF8) | (c >> 2 & 7), 255 };
    if (fmt == 0) {
        if (!(c & 0x8000))
            return (px){ 0 };
        return (px){ (c >> 7 & 0xF8) | (c >> 12 & 7), (c >> 2 & 0xF8) | (c >> 7 & 7), (c << 3 & 0xF8) | (c >> 2 & 7), 255 };
    }
    p.a = (c >> 12 & 15) * 17;
    p.r = (c >> 8 & 15) * p.a / 15, p.g = (c >> 4 & 15) * p.a / 15, p.b = (c & 15) * p.a / 15;
    return p;
}
static uint16_t pack(px p, int fmt, uint32_t cut)
{
    if (fmt == 1)
        return (p.r >> 3) << 11 | (p.g >> 2) << 5 | p.b >> 3;
    if (!p.a || fmt == 0 && p.a < cut)
        return 0;
    uint32_t r = p.r * 255 / p.a, g = p.g * 255 / p.a, b = p.b * 255 / p.a;
    return fmt == 0 ? 0x8000 | (r >> 3) << 10 | (g >> 3) << 5 | b >> 3 : (p.a >> 4) << 12 | (r >> 4) << 8 | (g >> 4) << 4 | b >> 4;
}

/* In a level of a texture with holes, the alpha from which a texel is solid: as many as there are in the texture, or a wall
   seen from afar loses its windows. The pattern shares out those that are alike. */
static inline uint32_t share(uint32_t x, uint32_t y)
{
    static const uint8_t b[16] = { 0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5 };
    return b[(y & 3) << 2 | (x & 3)];
}
static uint32_t cut_of(const px *a, uint32_t m)
{
    uint32_t n[272] = { 0 }, sum = 0, c = 271;
    for (uint32_t i = 0; i < m * m; i++)
        sum += a[i].a, n[a[i].a + share(i % m, i / m)]++;
    for (uint32_t want = (sum + 127) / 255, got = n[c]; got < want && c; )
        got += n[--c];
    return c;
}

/* a place for so many bytes; what lay there goes out of use, and the frames that drew with it over */
uint32_t ta_ring;                       /* where the next one goes */
#define ring ta_ring
static uint32_t place(uint32_t room)
{
    if (ring + room > TA_HUD_AT)
        ring = 0;
    for (uint32_t i = 0; i < N_TEX; i++)
        if (tex[i].bytes && tex[i].at < ring + room && tex[i].at + tex[i].bytes > ring) {
            tex[i].state = NONE;
            __sync_synchronize();
            while (frame - tex[i].used < 5)
                usleep(5000);
            tex[i].bytes = 0;
        }
    ring += room;
    return ring - room;
}
/* the ring's place moved on past the copies in use (the car's always are) to where so many bytes fit; 0: nowhere */
static int skip_used(uint32_t room)
{
    static uint32_t full_room, full_till;
    if ((int32_t)(full_till - frame) > 0 && room >= full_room)
        return 0;
    uint32_t at = ring, turned = 0;
    for (;;) {
        if (at + room > TA_HUD_AT) {
            if (turned++)
                break;
            at = 0;
        }
        uint32_t end = 0;
        for (uint32_t i = 0; i < N_TEX; i++)
            if (tex[i].bytes && tex[i].at < at + room && tex[i].at + tex[i].bytes > at && frame - tex[i].used < 120
                && tex[i].at + tex[i].bytes > end)
                end = tex[i].at + tex[i].bytes;
        if (!end) {
            ring = at;
            return 1;
        }
        at = end;
    }
    full_room = room, full_till = frame + 60;
    return 0;
}
static void done(struct tex *t, uint32_t version)
{
    __sync_synchronize();
    pthread_mutex_lock(&lock);
    t->state = t->version == version ? READY : NONE;
    pthread_mutex_unlock(&lock);
    st.made++;
}

/* the bytes of a VQ texture's indices, every level */
static uint32_t indices(uint32_t tcw, uint32_t size)
{
    const uint32_t n = (8 << (size >> 3 & 7)) * (8 << (size & 7)) / 4;
    return tcw >> 31 ? (4 * n - 1) / 3 + 1 : n;
}

/* The codebook's order is the twiddled texels': index k gives texels 4k to 4k + 3, in every level; a mipmapped one's index
   0 is its 1 x 1 level, texel 3. */
static void make_plain(struct tex *t)
{
    const uint32_t from = (t->tcw & 0x1FFFFF) << 3, version = t->version, n = indices(t->tcw, t->size), room = (n * 8 + 63) & ~63u;
    if (from + 2048 + n > VRAM) {
        t->state = NEVER;
        return;
    }
    if (!skip_used(room)) {
        t->wait = frame + 600, t->state = NONE;         /* it would push out one in use, and that one another */
        return;
    }
    t->at = place(room), t->bytes = room;
    const uint64_t *book = (const uint64_t *)(shadow + from);
    const uint8_t *idx = shadow + from + 2048;
    uint64_t *o = (uint64_t *)(alt_mem + t->at), buf[512];
    for (uint32_t k = 0; k < n; k += 512) {
        const uint32_t c = n - k < 512 ? n - k : 512;
        for (uint32_t i = 0; i < c; i++)
            buf[i] = book[idx[k + i]];
        if (!k && t->tcw >> 31)
            buf[0] <<= 48;
        memcpy(o + k, buf, c * 8);
    }
    t->alt = (t->tcw & 0xB8000000u) | (VRAM + t->at) >> 3;
    done(t, version);
}

static void make(struct tex *t)
{
    if (t->size & PLAIN) {
        make_plain(t);
        return;
    }
    static px a[512 * 512];
    static uint16_t out[174764 / 2 + 8];
    const uint32_t w = 8 << (t->size >> 3 & 7), h = 8 << (t->size & 7), n = (w > h ? w : h) / 2;
    const uint32_t from = (t->tcw & 0x1FFFFF) << 3, version = t->version;
    const int fmt = t->tcw >> 27 & 7, vq = t->tcw >> 30 & 1;
    const uint32_t need = from + (vq ? 2048 + w * h / 4 : w * h * 2), bytes = 2 * ((4 * n * n - 1) / 3) + 6;
    if (need > VRAM || bytes > sizeof out) {
        t->state = NEVER;
        return;
    }
    const uint16_t *s = (const uint16_t *)(shadow + from);
    const uint8_t *idx = shadow + from + 2048;
    const uint32_t fu = w / n, fv = h >= n ? h / n : 1, rv = h >= n ? 1 : n / h;
    for (uint32_t y = 0; y < n; y++)
        for (uint32_t x = 0; x < n; x++) {
            uint32_t r = 0, g = 0, b = 0, al = 0, k = (fu ? fu : 1) * fv;
            const uint32_t ru = w >= n ? 1 : n / w;
            for (uint32_t j = 0; j < fv; j++)
                for (uint32_t i = 0; i < (fu ? fu : 1); i++) {
                    uint32_t u = fu ? x * fu + i : x / ru, v = h >= n ? y * fv + j : y / rv;
                    px p = texel(vq ? s[idx[twiddle(u >> 1, v >> 1, w >> 1, h >> 1)] * 4 + ((u & 1) << 1 | (v & 1))]
                                    : s[twiddle(u, v, w, h)], fmt);
                    r += p.r, g += p.g, b += p.b, al += p.a;
                }
            a[y * n + x] = (px){ r / k, g / k, b / k, al / k };
        }
    for (uint32_t m = n; m; m >>= 1) {
        uint16_t *o = out + (m == 1 ? 3 : (m * m - 1) / 3 + 3);
        const uint32_t cut = fmt ? 0 : cut_of(a, m);
        for (uint32_t y = 0; y < m; y++)
            for (uint32_t x = 0; x < m; x++)
                o[spread(x) << 1 | spread(y)] = pack(a[y * m + x], fmt, cut > share(x, y) ? cut - share(x, y) : 0);
        for (uint32_t y = 0; y < m / 2; y++)
            for (uint32_t x = 0; x < m / 2; x++) {
                const px *p = a + 2 * y * m + 2 * x, *q = p + m;
                a[y * (m / 2) + x] = (px){ (p[0].r + p[1].r + q[0].r + q[1].r) / 4, (p[0].g + p[1].g + q[0].g + q[1].g) / 4,
                                           (p[0].b + p[1].b + q[0].b + q[1].b) / 4, (p[0].a + p[1].a + q[0].a + q[1].a) / 4 };
            }
    }
    const uint32_t room = (bytes + 63) & ~63u;
    skip_used(room);
    t->at = place(room), t->bytes = room;
    memcpy(alt_mem + t->at, out, bytes);
    t->alt = 0x80000000u | (uint32_t)fmt << 27 | (VRAM + t->at) >> 3;
    t->alt_size = (uint32_t)__builtin_ctz(n) - 3;
    done(t, version);
}

static volatile uint32_t hurry;         /* until this frame the copies asked for ahead go before the loading */
static void *worker(void *unused)
{
    int nice = 10;
    cpu_set_t c;
    CPU_ZERO(&c);
    CPU_SET(0, &c);
    pthread_setaffinity_np(pthread_self(), sizeof c, &c);
    setpriority(PRIO_PROCESS, syscall(SYS_gettid), nice);
    for (;;) {
        pthread_mutex_lock(&lock);
        while (todo_in == todo_out)
            pthread_cond_wait(&more, &lock);
        struct tex *t = todo[todo_out++ & 255];
        working = 1;
        pthread_mutex_unlock(&lock);
        const int now = (int32_t)(hurry - frame) > 0 ? -10 : 10;
        if (now != nice)
            setpriority(PRIO_PROCESS, syscall(SYS_gettid), nice = now);
        make(t);
        working = 0;
    }
    return 0;
}

void ta_start(void *second_half)
{
    pthread_t id;
    if (getenv("PND_TRIM")) use_trim = atoi(getenv("PND_TRIM"));
    if (getenv("PND_MIPS")) use_alt = atoi(getenv("PND_MIPS"));
    if (getenv("PND_PLAIN")) use_plain = atoi(getenv("PND_PLAIN"));
    if (getenv("PND_OCC")) use_occ = atoi(getenv("PND_OCC"));
    if (getenv("PND_WAIT")) use_wait = atoi(getenv("PND_WAIT"));
    alt_mem = second_half;
    pthread_create(&id, 0, worker, 0);
}

void ta_loaded(const void *src, uint32_t to, uint32_t n)
{
    to &= VRAM - 1;
    if (to + n > VRAM)
        n = VRAM - to;
    memcpy(shadow + to, src, n);
    pthread_mutex_lock(&lock);
    for (uint32_t i = 0; i < N_TEX; i++)
        if (tex[i].tcw) {
            const uint32_t w = 8 << (tex[i].size >> 3 & 7), h = 8 << (tex[i].size & 7), a = (tex[i].tcw & 0x1FFFFF) << 3;
            const uint32_t len = tex[i].tcw >> 30 & 1 ? 2048 + indices(tex[i].tcw, tex[i].size) : w * h * 2;
            if (a < to + n && a + len > to) {
                tex[i].version++;
                if (tex[i].state == READY)
                    tex[i].state = NONE, tex[i].wait = tex[i].times > 8 ? frame + 1800 : 0;     /* (one the engine keeps redrawing) */
            }
        }
    pthread_mutex_unlock(&lock);
}

/* the header's texture, if it is of those a copy is for: the small one, or the plain one */
static struct tex *find(const uint32_t *h, uint32_t plain)
{
    const uint32_t tcw = h[3], size = (h[2] & 0x3F) | plain, fmt = tcw >> 27 & 7;
    if (!(h[0] & 8) || fmt > 2 || (plain ? !use_plain || !(tcw >> 30 & 1) : !use_alt || tcw >> 31 || tcw & 1u << 26))
        return 0;
    const uint32_t lw = size >> 3 & 7, lh = size & 7, big = lw > lh ? lw : lh;
    if (big > 6 || (big < 2 && !plain))         /* 32 to 512 */
        return 0;
    uint32_t i = (tcw * 2654435761u ^ size * 40503u) >> 11;
    for (uint32_t k = 0; k < N_TEX; k++) {
        struct tex *t = &tex[(i + k) & (N_TEX - 1)];
        if (t->tcw == tcw && t->size == size)
            return t;
        if (!t->tcw) {
            if (n_tex > N_TEX - 64)
                return 0;
            pthread_mutex_lock(&lock);
            t->size = size, t->state = NONE, t->tcw = tcw, n_tex++;
            pthread_mutex_unlock(&lock);
            return t;
        }
    }
    return 0;
}

static int ready(struct tex *t)
{
    if (t->state == NONE && (int32_t)(frame - t->wait) >= 0 && todo_in - todo_out < 256) {
        if (frame - t->since > 1800)
            t->since = frame, t->times = 0;
        t->state = ASKED, t->times++;
        pthread_mutex_lock(&lock);
        todo[todo_in++ & 255] = t;
        pthread_cond_signal(&more);
        pthread_mutex_unlock(&lock);
    }
    if (t->state != READY)
        return 0;
    t->used = frame;
    return 1;
}

/* --- the parameters */
static uint32_t *out;
static uint32_t head[16];
static int head_words, head_sent, list, vwords, plain;  /* head_sent: 0 no, 1 as it came, 2 with the small copy, 3 with the plain one */
static struct tex *cur, *cur_plain;
static int group_open;                  /* the last group of strips that wait is this header's */
/* A header's strips with the small copy wait here for its others: each change between the two is a state for the core, which
   keeps 2,048 a frame (the rest are drawn with the last one) */
#define N_APART (24u * 256)
#define SOME 256u                       /* headers in the frame before that is worth it */
#define MANY 1700u                      /* the same in the list with holes, whose edges blend with what is there: in their order while they fit */
static uint32_t apart[N_APART] __attribute__((aligned(64))), n_apart, n_heads;


/* a header's small copy or its plain one, ahead of its first strip (from the game's thread; the frames' own takes them) */
static struct { uint32_t h[4], plain; } early[1024];
static volatile uint32_t early_in, early_out;
void ta_want(const uint32_t *h, int small)
{
    if (early_in - early_out >= sizeof early / sizeof *early)
        return;
    memcpy(early[early_in & 1023].h, h, 16);
    early[early_in & 1023].plain = small ? 0 : PLAIN;
    __sync_synchronize();
    early_in++;
}
static void take_early(void)
{
    if (early_out != early_in)
        hurry = frame + 60;
    for (; early_out != early_in && todo_in - todo_out < 200; early_out++) {
        __sync_synchronize();
        struct tex *const t = find(early[early_out & 1023].h, early[early_out & 1023].plain);
        if (t)
            ready(t);
    }
}

void ta_frame(void *to)
{
    out = to, list = -1, head_words = 0, plain = 1, frame++;
    if (n_tex > N_TEX * 3 / 4) {        /* many stages' textures: known anew (the ring goes on, so what is being drawn stays) */
        pthread_mutex_lock(&lock);
        if (todo_in == todo_out && !working)
            memset(tex, 0, sizeof tex), n_tex = 0;
        pthread_mutex_unlock(&lock);
    }
    take_early();
    no_rest = stirred > 150 ? 12 : no_rest ? no_rest - 1 : 0;
    stirred = 0;
    extern int pnd_start;
    extern volatile int pnd_busy;
    ta_rest = pnd_start ? 4 : pnd_busy ? 2 : 0;
    n_late = n_group = n_xm = n_sent = n_apart = n_heads = 0;
    if (use_occ)
        grid_clear();
    least = use_occ > 1 ? use_occ : ta_least;
    box_least = 2 * least;
}

static inline void put32(const void *s)
{
    const uint32_t *p = s;
    vst1q_u32(out, vld1q_u32(p)), vst1q_u32(out + 4, vld1q_u32(p + 4));
    out += 8;
}

/* a vertex of a strip, its last one or not */
static inline void put_end(const uint32_t *s, int end)
{
    const uint32_t w = end ? s[0] | 0x10000000u : s[0];
    uint32x4_t v = vld1q_u32(s);
    if (w != s[0])
        v = vld1q_lane_u32(&w, v, 0);
    vst1q_u32(out, v), vst1q_u32(out + 4, vld1q_u32(s + 4));
    out += 8;
}

static void send_head(int which)
{
    if (head_sent == which)
        return;
    uint32_t h[16];
    memcpy(h, head, sizeof h);
    if (which == 2) {
        const int lw = cur->size >> 3 & 7, lh = cur->size & 7;
        int odd = lw > lh ? lw - lh : lh - lw;
        odd += (h[2] >> 8 & 15) < 4;    /* (the game asks for a sharper level) */
        h[2] = (h[2] & ~0xF3Fu) | (odd > 1 ? 0x100 : odd ? 0x200 : 0x400) | cur->alt_size << 3 | cur->alt_size;   /* (a long one's
                                           copy is stretched: the level its long side needs) */
        h[3] = cur->alt;
    } else if (which == 3)
        h[3] = cur_plain->alt;
    put32(h);
    if (head_words == 16)
        put32(h + 8);
    head_sent = which;
    st.heads++, n_heads++;
}

static void bring(void)
{
    if (!n_apart)
        return;
    send_head(2);
    for (uint32_t i = 0; i < n_apart; i += 8)
        put32(apart + i);
    n_apart = 0;
}
/* a strip of n with the small copy: does it wait? Only once another of its header has gone without */
static inline int aside(int which, uint32_t n)
{
    const uint32_t room = (n + n / 2 + 4) * 8;
    if (which != 2 || !head_sent || head_sent == 2 || list == 2 || room > N_APART)
        return 0;
    if (n_heads < (list == 4 ? MANY : SOME))
        return 0;
    if (n_apart + room > N_APART)
        bring();
    return 1;
}

#define LONG 256
static void strip(const uint32_t *s, uint32_t n)
{
    static int32_t box[LONG][8] __attribute__((aligned(16)));   /* a triangle's first pixel and least depth, its last and greatest */
    static int32_t at[LONG][2] __attribute__((aligned(8)));     /* a vertex in 1/256 of a pixel */
    int which = 1;
    st.strips++, st.tris += n - 2;
    if (n > LONG || n < 3) {
        send_head(1), sent_as = 1;
        for (uint32_t i = 0; i < n; i++)
            put32(s + i * 8);
        st.kept += n - 2;
        return;
    }
    /* each vertex's first and last pixel centre, 1/64 of slack; a triangle whose first is past its last has none.
       The answers go through memory: from the vector unit straight to the processor's registers is slow on the A9 */
    const int32x2_t lo = vdup_n_s32(255 - 128 - 4), hi = vdup_n_s32(-128 + 4), zero = vdup_n_s32(0);
    const int32x2_t edge = vcreate_s32((pnd_w - 1) | (uint64_t)(pnd_h - 1) << 32);
    const float32x2_t round = vdup_n_f32(1 / 512.0f);
    int32x4_t c0 = vdupq_n_s32(0), c1 = c0, f0 = c0, f1 = c0, all0 = vdupq_n_s32(0x7FFFFFFF), all1 = vdupq_n_s32(0x80000000);
    #define CORNER(v) \
        const float32x4_t p = vld1q_f32((const float *)(v) + 1); \
        const int32x2_t q = vcvt_n_s32_f32(vadd_f32(vget_low_f32(p), round), 8), z = vcvt_n_s32_f32(vget_high_f32(p), 28); \
        const int32x4_t c2 = vcombine_s32(vmax_s32(vshr_n_s32(vqadd_s32(q, lo), 8), zero), z); \
        const int32x4_t f2 = vcombine_s32(vmin_s32(vshr_n_s32(vqadd_s32(q, hi), 8), edge), z); \
        vst1_s32(at[i], q)
    #define THREE(i) do { \
        const int32x4_t l = vminq_s32(c0, vminq_s32(c1, c2)), h = vmaxq_s32(f0, vmaxq_s32(f1, f2)); \
        all0 = vminq_s32(all0, l), all1 = vmaxq_s32(all1, h); \
        vst1q_s32(box[i], l), vst1q_s32(box[i] + 4, h); \
    } while (0)
    if (cur) {                          /* and the strip's area on the screen and on the texture */
        const int half = head[0] & 1;
        float32x4_t p0 = vdupq_n_f32(0), e0 = p0;
        float32x2_t sum = vdup_n_f32(0);
        for (uint32_t i = 0; i < n; i++) {
            const float *v = (const float *)(s + i * 8);
            CORNER(v);
            const float32x2_t uv = half ? vrev64_f32(vreinterpret_f32_u32(vget_low_u32(vshll_n_u16(vreinterpret_u16_u32(
                vld1_dup_u32(s + i * 8 + 4)), 16)))) : vld1_f32(v + 4);
            const float32x4_t p1 = vcombine_f32(vget_low_f32(p), uv), e1 = vsubq_f32(p1, p0);
            if (i >= 2) {
                const float32x4_t m = vmulq_f32(e0, vrev64q_f32(e1));
                const float32x2x2_t t = vtrn_f32(vget_low_f32(m), vget_high_f32(m));
                sum = vadd_f32(sum, vabd_f32(t.val[0], t.val[1]));
                THREE(i - 2);
            }
            p0 = p1, e0 = e1, c0 = c1, c1 = c2, f0 = f1, f1 = f2;
        }
        float area[2];
        vst1_f32(area, sum);
        if (area[1] * (64 << (cur->size >> 3 & 7) << (cur->size & 7)) > RATIO * area[0] && ready(cur))
            which = 2, st.alt++;
    } else
        for (uint32_t i = 0; i < n; i++) {
            CORNER(s + i * 8);
            if (i >= 2)
                THREE(i - 2);
            c0 = c1, c1 = c2, f0 = f1, f1 = f2;
        }
    if (which == 1 && cur_plain && ready(cur_plain))
        which = 3, st.plain++;
    vst1q_s32(whole, all0), vst1q_s32(whole + 4, all1);
    if (use_trim && n > 5) {            /* (a short one's triangles are soon looked at) */
        if (whole[0] > whole[4] || whole[1] > whole[5])
            return;
        if (hidable && hidden(whole[0], whole[1], whole[4], whole[5], whole[6])) {
            st.hidden += n - 2;
            return;
        }
    }
    const int waits = aside(which, n);
    uint32_t *const to = out;
    if (waits)
        out = apart + n_apart;
    const int turns = head[1] >> 28 & 1;        /* the header has one side left out: a strip starts at an even one */
    int32_t from = -1, last = -8;
    for (uint32_t i = 0; i + 2 < n; i++) {
        const int32_t *b = box[i];
        if (use_trim) {
            if (b[0] > b[4] || b[1] > b[5])
                continue;
            if (hidable && hidden(b[0], b[1], b[4], b[5], b[6])) {
                st.hidden++;
                continue;
            }
            const uint32_t bw = b[4] - b[0], bh = b[5] - b[1];
            if (bw + bh <= 2) {         /* (six centres at most: of the larger ones few have none) */
                if (use_occ && bare(at[i], b)) {
                    st.bare++;
                    continue;
                }
            } else if (hides && bw > 7 && bh > 3 && (bw + 1) * (bh + 1) >= box_least) {
                const float *v = (const float *)(s + i * 8) + 1;
                hide(v, v + 8, v + 16, at[i]), n_hide++;
            }
        }
        if (from >= 0 && (int32_t)i - last > 2) {       /* a gap of two or more: less to send as two strips */
            if (!waits)
                send_head(which);
            for (int32_t j = from; j < last + 3; j++)
                put_end(s + j * 8, j == last + 2);
            st.kept += last - from + 1;
            from = -1;
        }
        if (from < 0)
            from = turns ? i & ~1u : i;
        last = i;
    }
    if (from >= 0) {
        if (!waits)
            send_head(which);
        sent_as = which;
        for (int32_t j = from; j < last + 3; j++)
            put_end(s + j * 8, j == last + 2);
        st.kept += last - from + 1;
    }
    if (waits)
        n_apart = out - apart, out = to;
}

/* one of the stage's strips, its vertices not transformed yet */
static void stage_strip(const float *xm, const float *p, const uint32_t *ofs, uint32_t n, uint32_t at)
{
    static uint32_t v[(LONG + 4) * 8] __attribute__((aligned(64)));
    const uint32_t kept = st.kept, hid = n_hide;
    vtx_strip(xm, p, ofs, n, (uintptr_t)v, 0, 0);
    sent_as = 0;
    strip(v, n);
    if (!sent_as) {
        seen[at] = (seen[at] & 15) < 8 ? (seen[at] & 15) + 1 : 8;
        if (use_wait)
            box_of(p, n, !((frame + at) & 63));
        return;
    }
    stirred += seen[at] == 8;
    seen[at] = st.kept - kept == n - 2 && n_hide == hid ? sent_as << 4 : 0, seen_xm[at / 2] = (uintptr_t)xm >> 6 & 127;
    if (use_wait && list == 0 && hidable && !(frame & 3) && n_sent < sizeof sent / sizeof *sent) {      /* (behind all that comes after it? All in one frame: */
        int32_t *const b = sent[n_sent++].b;                                                            /*  one that lies on another never comes before it) */
        vst1q_s32(b, vld1q_s32(whole)), vst1q_s32(b + 4, vld1q_s32(whole + 4));
        b[3] = at;
    }
}

/* a strip that waits: 0 where it cannot */
static int put_off(const struct para_strip *p, uint32_t n, uint32_t at)
{
    if (n_late == N_LATE)
        return 0;
    if (!group_open || group[n_group - 1].xm_at != p->xm) {
        const struct mat *const x = mat_of(p->xm);
        if (!x || n_group == N_GROUP)
            return 0;
        memcpy(group[n_group].h, head, sizeof head);
        group[n_group].cur = cur, group[n_group].plain = cur_plain, group[n_group].words = head_words, group[n_group].hides = hides, group[n_group].hidable = hidable;
        group[n_group].xm_at = p->xm, group[n_group++].xm = x - mats;
        group_open = 1;
    }
    late[n_late].v = p->v, late[n_late].ofs = p->ofs, late[n_late].at = at, late[n_late].n = n, late[n_late++].group = n_group - 1;
    return 1;
}

/* the strips that waited, and which of those sent wait in the next frame */
static void catch_up(void)
{
    if (n_late) {
        bring();
        uint32_t h[16], g = ~0u;
        struct tex *const c = cur, *const cp = cur_plain;
        const int words = head_words, hs = hides, hd = hidable;
        memcpy(h, head, sizeof h);
        for (uint32_t i = 0; i < n_late; i++) {
            __builtin_prefetch(box_at(late[(i + 4) % N_LATE].v));
            const float *const v = late[i].v;
            const uint32_t n = late[i].n, at = late[i].at, k = late[i].group;
            const struct box *const b = box_at(v);
            if (b->v == v && b->n == (n | moves << 9) && ((frame + at) & 63) && boxed(mats + group[k].xm, b)) {     /* (looked at anew once a second) */
                seen[at] += (seen[at] & 15) < 8;
                st.strips++, st.tris += n - 2, st.hidden += n - 2, st.boxed++;
                continue;
            }
            if (k != g) {
                bring();
                g = k;
                memcpy(head, group[g].h, sizeof head);
                cur = group[g].cur, cur_plain = group[g].plain, head_words = group[g].words, hides = group[g].hides, hidable = group[g].hidable;
                head_sent = 0;
            }
            stage_strip(group[g].xm_at, v, late[i].ofs, n, at);
        }
        bring();
        st.late += n_late;
        memcpy(head, h, sizeof h);
        cur = c, cur_plain = cp, head_words = words, hides = hs, hidable = hd, head_sent = 0;
        n_late = n_group = group_open = 0;
    }
    for (uint32_t i = 0; i < n_sent; i++) {
        const int32_t *const b = sent[i].b;
        if (b[0] <= b[4] && b[1] <= b[5] && hidden(b[0], b[1], b[4], b[5], b[6]))
            seen[b[3]] = 1;
    }
    n_sent = 0;
}
void ta_catch_up(void **end) { catch_up(), *end = out; }

/* the whole parameters in [s, e) on to the core's memory: where it stopped, at a strip not ended yet */
const uint32_t *ta_filter(const uint32_t *s, const uint32_t *e, void **end)
{
    while (s < e) {
        const uint32_t t = s[0] >> 29;
        if (t == 7 && !plain) {
            const uint32_t *q = s;
            uint32_t w = *q;
            while (!(w & 0x10000000u)) {
                q += 8;
                if (q >= e || (w = *q) >> 29 != 7)
                    break;
            }
            if (q >= e)
                break;
            const uint32_t n = (uint32_t)(q - s) / 8 + (w >> 28 == 15);
            strip(s, n);
            s += n * 8;
        } else if (t == 7) {
            if (s + vwords > e)
                break;
            put32(s);
            if (vwords == 16)
                put32(s + 8);
            s += vwords;
        } else if (t == 6) {
            const struct para_strip *p = (const struct para_strip *)s;
            const uint32_t n = p->n & 0xFFFF;
            const uint32_t at = (uintptr_t)p->v >> 5 & (N_SEEN - 1), as = seen[at] >> 4;
            const uint8_t xm = (uintptr_t)p->xm >> 6 & 127;     /* (its place among the frame's matrices) */
            __builtin_prefetch(s + 8 * 6);
            if (s + 8 * 4 <= e && p[3].n >> 29 == 6) {          /* the vertices of one to come, if it is to be sent */
                const char *const q = (const char *)p[3].v;
                if (!(seen[(uintptr_t)q >> 5 & (N_SEEN - 1)] & 15))
                    __builtin_prefetch(q), __builtin_prefetch(q + 32), __builtin_prefetch(q + 64), __builtin_prefetch(q + 96);
            }
            const int rest = ta_rest && !no_rest && (frame + at) % (uint32_t)ta_rest;
            if (use_wait && (seen[at] & 15) && hidable) {   /* nothing of it in the last frame */
                if (list == 0) {
                    if (put_off(p, n, at)) {
                        s += 8;
                        continue;
                    }
                } else {                /* (the opaque list is whole already) */
                    const struct box *const b = box_at(p->v);
                    const struct mat *const x = mat_of(p->xm);
                    if (x && b->v == p->v && b->n == (n | moves << 9) && ((frame + at) & 63) && boxed(x, b)) {
                        seen[at] += (seen[at] & 15) < 8;
                        st.strips++, st.tris += n - 2, st.hidden += n - 2, st.boxed++;
                        s += 8;
                        continue;
                    }
                }
            }
            if (rest && as && seen_xm[at / 2] == xm && (as == 1 || (as == 2 ? cur && ready(cur) : cur_plain && ready(cur_plain)))) {
                const int waits = aside(as, n);
                uint32_t *const to = out;
                if (waits)
                    out = apart + n_apart;
                else
                    send_head(as);
                out = (uint32_t *)vtx_strip(p->xm, p->v, p->ofs, n, (uintptr_t)out, 0, 0);
                if (waits)
                    n_apart = out - apart, out = to;
                st.strips++, st.tris += n - 2, st.kept += n - 2, st.whole++;
                s += 8;
                continue;
            }
            stage_strip(p->xm, p->v, p->ofs, n, at);
            s += 8;
        } else if (t == 4 || t == 5) {
            bring();
            if (list < 0)
                list = s[0] >> 24 & 7;
            const int test = s[1] >> 29, writes = !(s[1] >> 26 & 1);
            if (list == 0 && (!writes || (test != 4 && test != 6)))
                catch_up();             /* (drawn over what is there: in its turn) */
            group_open = 0;
            const int col = s[0] >> 4 & 3, tx = s[0] >> 3 & 1, vol = s[0] >> 6 & 1, mod = list == 1 || list == 3;
            const int n = !mod && t == 4 && col == 2 && tx && (s[0] & 4) ? 16 : 8;
            if (s + n > e)
                break;
            memcpy(head, s, n * 4);
            head_words = n, head_sent = 0;
            vwords = mod || t == 5 || (tx && (col == 1 || vol)) ? 16 : 8;
            plain = vwords == 16;
            cur = plain ? 0 : find(head, 0), cur_plain = plain ? 0 : find(head, PLAIN);
            hidable = use_occ && (test == 4 || test == 6);
            hides = hidable && list == 0 && writes && !(head[1] >> 28 & 1) && head[2] >> 26 == 8 && !(head[0] >> 16 & 3);     /* (one over zero) */
            if (use_occ && writes && !hidable && (list == 0 || list == 4))
                grid_clear();           /* drawn whatever was there: what it hid may show */
            if (plain)
                send_head(1);
            s += n;
        } else {
            if (t == 0) {
                bring();
                if (list == 0)
                    catch_up();
                if (head_words && !head_sent)
                    send_head(1);       /* a list whose strips all went still opens */
                list = -1, head_words = 0;
            }
            put32(s);
            s += 8;
        }
    }
    *end = out;
    return s;
}

void ta_stats(unsigned n)
{
    uint32_t bytes = 0;
    for (uint32_t i = 0; i < N_TEX; i++)
        if (tex[i].bytes && frame - tex[i].used < 120)
            bytes += tex[i].bytes;
    fprintf(stderr, "ta: a frame: triangles %u, sent %u; strips %u, %u with a small copy, %u with a plain one, headers %u; copies made %u, %u KB in use, "
            "textures known %u; hidden %u, no pixel %u; strips straight on %u; waiting %u, of them known by their box %u\n", st.tris / n, st.kept / n, st.strips / n, st.alt / n, st.plain / n, st.heads / n, st.made, bytes >> 10, n_tex, st.hidden / n, st.bare / n, st.whole / n, st.late / n, st.boxed / n);
    const uint32_t made = st.made;
    memset(&st, 0, sizeof st);
    st.made = made;
}
