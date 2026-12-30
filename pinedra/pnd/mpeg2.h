/* A decoder of the MPEG-2 video that the PS2 disc's films are in (ISO/IEC 13818-2, main profile): whole pictures, no
   interlacing (picture structure 3, frame_pred_frame_dct 1), 4:2:0. Anything else it says it cannot. */
#include <stdint.h>
#include <string.h>
#ifdef __ARM_NEON
#include <arm_neon.h>
#endif
#define M2_W 640
#define M2_H 480
typedef struct { uint8_t y[M2_H][M2_W], c[2][M2_H / 2][M2_W / 2]; } m2_frame_t;
typedef struct {
    const uint8_t *d; uint32_t bit, end;                        /* the slice being read: a bit's place, and where it ends */
    m2_frame_t *ref[2], *out;                                   /* the reference before, the one after, the picture being made */
    uint8_t qm[2][64]; int kind, dcp, nonlin, altern, b15, fcode[2][2], qs, dc[3], pmv[2][2], ok;
} m2_t;
typedef struct { uint8_t run, level, len; } m2_dct_t;           /* run 64: the end of the block, 65: an escape */
typedef struct { int8_t v; uint8_t len; } m2_vlc_t;
static m2_dct_t m2_hi[2][256], m2_lo[2][1024]; static m2_vlc_t m2_inc[2048], m2_cbp[512], m2_mot[1024], m2_dcs[2][1024], m2_type[3][64];
static float m2_aan[64];
enum { M2_INTRA = 1, M2_CODED = 2, M2_BACK = 4, M2_FWD = 8, M2_QUANT = 16 };

static void m2_fill(m2_vlc_t *t, int bits, int v, unsigned code, int len) { unsigned i; for (i = code << (bits - len); i < (code + 1) << (bits - len); i++) t[i].v = (int8_t)v, t[i].len = (uint8_t)len; }
static void m2_tables(void)
{
    static const uint8_t INC[33] = { 0x11, 0x33, 0x32, 0x43, 0x42, 0x53, 0x52, 0x77, 0x76, 0x8b, 0x8a, 0x89, 0x88, 0x87, 0x86, 0xa7, 0xa6, 0xa5, 0xa4, 0xa3, 0xa2, 0xb3, 0xb2, 0xb1, 0xb0, 0xbf, 0xbe, 0xbd, 0xbc, 0xbb, 0xba, 0xb9, 0xb8 };  /* length, code's last 4 bits */
    static const uint8_t CBP[64][2] = { { 1, 9 }, { 11, 5 }, { 9, 5 }, { 13, 6 }, { 13, 4 }, { 23, 7 }, { 19, 7 }, { 31, 8 }, { 12, 4 }, { 22, 7 }, { 18, 7 }, { 30, 8 }, { 19, 5 }, { 27, 8 }, { 23, 8 }, { 19, 8 },
        { 11, 4 }, { 21, 7 }, { 17, 7 }, { 29, 8 }, { 17, 5 }, { 25, 8 }, { 21, 8 }, { 17, 8 }, { 15, 6 }, { 15, 8 }, { 13, 8 }, { 3, 9 }, { 15, 5 }, { 11, 8 }, { 7, 8 }, { 7, 9 },
        { 10, 4 }, { 20, 7 }, { 16, 7 }, { 28, 8 }, { 14, 6 }, { 14, 8 }, { 12, 8 }, { 2, 9 }, { 16, 5 }, { 24, 8 }, { 20, 8 }, { 16, 8 }, { 14, 5 }, { 10, 8 }, { 6, 8 }, { 6, 9 },
        { 18, 5 }, { 26, 8 }, { 22, 8 }, { 18, 8 }, { 13, 5 }, { 9, 8 }, { 5, 8 }, { 5, 9 }, { 12, 5 }, { 8, 8 }, { 4, 8 }, { 4, 9 }, { 7, 3 }, { 10, 5 }, { 8, 5 }, { 12, 6 } };
    static const uint8_t MOT[17][2] = { { 1, 1 }, { 1, 2 }, { 1, 3 }, { 1, 4 }, { 3, 6 }, { 5, 7 }, { 4, 7 }, { 3, 7 }, { 11, 9 }, { 10, 9 }, { 9, 9 }, { 17, 10 }, { 16, 10 }, { 15, 10 }, { 14, 10 }, { 13, 10 }, { 12, 10 } };
    static const uint16_t DCS[2][12][2] = { { { 4, 3 }, { 0, 2 }, { 1, 2 }, { 5, 3 }, { 6, 3 }, { 14, 4 }, { 30, 5 }, { 62, 6 }, { 126, 7 }, { 254, 8 }, { 510, 9 }, { 511, 9 } },
        { { 0, 2 }, { 1, 2 }, { 2, 2 }, { 6, 3 }, { 14, 4 }, { 30, 5 }, { 62, 6 }, { 126, 7 }, { 254, 8 }, { 510, 9 }, { 1022, 10 }, { 1023, 10 } } };
    static const struct { uint8_t pic, code, len, v; } TYPE[] = { { 0, 1, 1, M2_INTRA }, { 0, 1, 2, M2_INTRA | M2_QUANT },
        { 1, 1, 1, M2_FWD | M2_CODED }, { 1, 1, 2, M2_CODED }, { 1, 1, 3, M2_FWD }, { 1, 3, 5, M2_INTRA }, { 1, 2, 5, M2_FWD | M2_CODED | M2_QUANT }, { 1, 1, 5, M2_CODED | M2_QUANT }, { 1, 1, 6, M2_INTRA | M2_QUANT },
        { 2, 2, 2, M2_FWD | M2_BACK }, { 2, 3, 2, M2_FWD | M2_BACK | M2_CODED }, { 2, 2, 3, M2_BACK }, { 2, 3, 3, M2_BACK | M2_CODED }, { 2, 2, 4, M2_FWD }, { 2, 3, 4, M2_FWD | M2_CODED }, { 2, 3, 5, M2_INTRA },
        { 2, 2, 5, M2_FWD | M2_BACK | M2_CODED | M2_QUANT }, { 2, 3, 6, M2_FWD | M2_CODED | M2_QUANT }, { 2, 2, 6, M2_BACK | M2_CODED | M2_QUANT }, { 2, 1, 6, M2_INTRA | M2_QUANT } };
    static const uint8_t RUNS[32] = { 40, 18, 5, 4, 3, 3, 3, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1 };   /* how many levels each run has */
#define C(c, n) ((c) << 5 | (n))
#define TAIL C(31, 12), C(26, 12), C(25, 12), C(23, 12), C(22, 12), C(31, 13), C(30, 13), C(29, 13), C(28, 13), C(27, 13), C(31, 16), C(30, 16), C(29, 16), C(28, 16), C(27, 16), C(1, 6)
#define LONG0 C(31, 14), C(30, 14), C(29, 14), C(28, 14), C(27, 14), C(26, 14), C(25, 14), C(24, 14), C(23, 14), C(22, 14), C(21, 14), C(20, 14), C(19, 14), C(18, 14), C(17, 14), C(16, 14), \
        C(24, 15), C(23, 15), C(22, 15), C(21, 15), C(20, 15), C(19, 15), C(18, 15), C(17, 15), C(16, 15)
#define LONG1 C(22, 13), C(21, 13), C(31, 15), C(30, 15), C(29, 15), C(28, 15), C(27, 15), C(26, 15), C(25, 15), C(19, 16), C(18, 16), C(17, 16), C(16, 16)
    static const uint16_t DCT[2][113] = { { C(3, 2), C(4, 4), C(5, 5), C(6, 7), C(38, 8), C(33, 8), C(10, 10), C(29, 12), C(24, 12), C(19, 12), C(16, 12), C(26, 13), C(25, 13), C(24, 13), C(23, 13), LONG0,     /* B.14 */
            C(3, 3), C(6, 6), C(37, 8), C(12, 10), C(27, 12), LONG1, C(5, 4), C(4, 7), C(11, 10), C(20, 12), C(20, 13), C(7, 5), C(36, 8), C(28, 12), C(19, 13), C(6, 5), C(15, 10), C(18, 12), C(7, 6), C(9, 10), C(18, 13),
            C(5, 6), C(30, 12), C(20, 16), C(4, 6), C(21, 12), C(7, 7), C(17, 12), C(5, 7), C(17, 13), C(39, 8), C(16, 13), C(35, 8), C(26, 16), C(34, 8), C(25, 16), C(32, 8), C(24, 16), C(14, 10), C(23, 16),
            C(13, 10), C(22, 16), C(8, 10), C(21, 16), TAIL, C(2, 2) },
        { C(2, 2), C(6, 3), C(7, 4), C(28, 5), C(29, 5), C(5, 6), C(4, 6), C(123, 7), C(124, 7), C(35, 8), C(34, 8), C(250, 8), C(251, 8), C(254, 8), C(255, 8), LONG0,                                              /* B.15 */
            C(2, 3), C(6, 5), C(121, 7), C(39, 8), C(32, 8), LONG1, C(5, 5), C(7, 7), C(252, 8), C(12, 10), C(20, 13), C(7, 5), C(38, 8), C(28, 12), C(19, 13), C(6, 6), C(253, 8), C(18, 12), C(7, 6), C(4, 9), C(18, 13),
            C(6, 7), C(30, 12), C(20, 16), C(4, 7), C(21, 12), C(5, 7), C(17, 12), C(120, 7), C(17, 13), C(122, 7), C(16, 13), C(33, 8), C(26, 16), C(37, 8), C(25, 16), C(36, 8), C(24, 16), C(5, 9), C(23, 16),
            C(7, 9), C(22, 16), C(13, 10), C(21, 16), TAIL, C(6, 4) } };
#undef C
#undef TAIL
#undef LONG0
#undef LONG1
    static const double A[8] = { 1, 1.387039845322148, 1.306562964876377, 1.175875602419359, 1, 0.785694958387102, 0.541196100146197, 0.275899379282943 };
    unsigned i, j, k, t;
    if (m2_aan[0] != 0) return;
    for (i = 0; i < 33; i++) m2_fill(m2_inc, 11, (int)i + 1, (INC[i] >> 4) == 11 ? (i < 25 ? 0x20u : 0x10u) | (INC[i] & 15) : (INC[i] >> 4) == 10 ? 0x10u | (INC[i] & 15) : INC[i] & 15u, INC[i] >> 4);
    m2_fill(m2_inc, 11, 33 + 1, 8, 11);                         /* (34: an escape, 33 more) */
    for (i = 0; i < 64; i++) m2_fill(m2_cbp, 9, (int)i, CBP[i][0], CBP[i][1]);
    for (i = 0; i < 17; i++) m2_fill(m2_mot, 10, (int)i, MOT[i][0], MOT[i][1]);
    for (j = 0; j < 2; j++) for (i = 0; i < 12; i++) m2_fill(m2_dcs[j], 10, (int)i, DCS[j][i][0], DCS[j][i][1]);
    for (i = 0; i < sizeof TYPE / sizeof *TYPE; i++) m2_fill(m2_type[TYPE[i].pic], 6, TYPE[i].v, TYPE[i].code, TYPE[i].len);
    for (t = 0; t < 2; t++) for (i = k = 0; i < 34; i++) for (j = 0; j < (i < 32 ? RUNS[i] : 1u); j++, k++) {
        const unsigned len = DCT[t][k] & 31, a = (unsigned)(DCT[t][k] >> 5) << (16 - len), b = a + (1u << (16 - len)); unsigned q;
        const m2_dct_t e = { (uint8_t)(i < 32 ? i : i == 32 ? 65 : 64), (uint8_t)(j + 1), (uint8_t)len };
        for (q = a; q < b; q++) if (q >= 1024) m2_hi[t][q >> 8] = e, q |= 255; else m2_lo[t][q] = e;
    }
    for (i = 0; i < 64; i++) m2_aan[i] = (float)(A[i >> 3] * A[i & 7] / 8);
}
static inline uint32_t m2_peek(const m2_t *m)                   /* the next 32 bits */
{
    uint32_t w; const uint8_t *const p = m->d + (m->bit >> 3); const int s = m->bit & 7;
    memcpy(&w, p, 4); w = __builtin_bswap32(w); return s ? w << s | p[4] >> (8 - s) : w;
}
static inline uint32_t m2_bits(m2_t *m, int n) { const uint32_t v = m2_peek(m) >> (32 - n); m->bit += (uint32_t)n; return v; }
static inline int m2_code(m2_t *m, const m2_vlc_t *t, int bits) { const m2_vlc_t e = t[m2_peek(m) >> (32 - bits)]; if (!e.len) m->ok = 0; m->bit += e.len; return e.v; }

/* ---- the inverse transform (Arai, Agui and Nakajima's, its scales already in the coefficients): four columns at a time */
typedef float m2_v __attribute__((vector_size(16), aligned(16)));
static inline __attribute__((always_inline)) void m2_pass(m2_v *v, int o)        /* v[o], v[o + 2]...: the eight terms */
{
    const m2_v a = v[o] + v[8 + o], b = v[o] - v[8 + o], c = v[4 + o] + v[12 + o], d = (v[4 + o] - v[12 + o]) * 1.414213562f - c;
    const m2_v e0 = a + c, e3 = a - c, e1 = b + d, e2 = b - d;
    const m2_v z3 = v[10 + o] + v[6 + o], z0 = v[10 + o] - v[6 + o], z1 = v[2 + o] + v[14 + o], z2 = v[2 + o] - v[14 + o];
    const m2_v o7 = z1 + z3, z5 = (z0 + z2) * 1.847759065f, o6 = z5 - z0 * 2.613125930f - o7, o5 = (z1 - z3) * 1.414213562f - o6, o4 = z5 - z2 * 1.082392200f - o5;
    v[o] = e0 + o7; v[14 + o] = e0 - o7; v[2 + o] = e1 + o6; v[12 + o] = e1 - o6; v[4 + o] = e2 + o5; v[10 + o] = e2 - o5; v[6 + o] = e3 + o4; v[8 + o] = e3 - o4;
}
static inline void m2_turn(m2_v *a, m2_v *b, m2_v *c, m2_v *d)
{
#ifdef __ARM_NEON
    const float32x4x2_t p = vtrnq_f32((float32x4_t)*a, (float32x4_t)*b), q = vtrnq_f32((float32x4_t)*c, (float32x4_t)*d);
    *a = (m2_v)vcombine_f32(vget_low_f32(p.val[0]), vget_low_f32(q.val[0])); *c = (m2_v)vcombine_f32(vget_high_f32(p.val[0]), vget_high_f32(q.val[0]));
    *b = (m2_v)vcombine_f32(vget_low_f32(p.val[1]), vget_low_f32(q.val[1])); *d = (m2_v)vcombine_f32(vget_high_f32(p.val[1]), vget_high_f32(q.val[1]));
#else
    const m2_v p = *a, q = *b, r = *c, s = *d;
    *a = (m2_v){ p[0], q[0], r[0], s[0] }; *b = (m2_v){ p[1], q[1], r[1], s[1] }; *c = (m2_v){ p[2], q[2], r[2], s[2] }; *d = (m2_v){ p[3], q[3], r[3], s[3] };
#endif
}
/* k: the 64 terms, left at zero; intra: the pixels themselves, else added to what is there. left: no term from column 4 on */
static void m2_idct(float *k, uint8_t *to, int step, int intra, int left)
{
    m2_v *const v = (m2_v *)k, t; int i;
    m2_pass(v, 0); if (!left) m2_pass(v, 1);
    m2_turn(v, v + 2, v + 4, v + 6); m2_turn(v + 1, v + 3, v + 5, v + 7); m2_turn(v + 8, v + 10, v + 12, v + 14); m2_turn(v + 9, v + 11, v + 13, v + 15);
    for (i = 0; i < 4; i++) t = v[2 * i + 1], v[2 * i + 1] = v[8 + 2 * i], v[8 + 2 * i] = t;
    m2_pass(v, 0); m2_pass(v, 1);
    m2_turn(v, v + 2, v + 4, v + 6); m2_turn(v + 1, v + 3, v + 5, v + 7); m2_turn(v + 8, v + 10, v + 12, v + 14); m2_turn(v + 9, v + 11, v + 13, v + 15);
    for (i = 0; i < 4; i++) t = v[2 * i + 1], v[2 * i + 1] = v[8 + 2 * i], v[8 + 2 * i] = t;
#ifdef __ARM_NEON
    {
        const float32x4_t half = vdupq_n_f32(4096.5f); const int16x8_t less = vdupq_n_s16(4096);     /* (so that all are above 0: the conversion cuts) */
        for (i = 0; i < 8; i++, to += step) {
            int16x8_t w = vsubq_s16(vcombine_s16(vmovn_s32(vcvtq_s32_f32(vaddq_f32((float32x4_t)v[2 * i], half))), vmovn_s32(vcvtq_s32_f32(vaddq_f32((float32x4_t)v[2 * i + 1], half)))), less);
            if (!intra) w = vaddq_s16(w, vreinterpretq_s16_u16(vmovl_u8(vld1_u8(to))));
            vst1_u8(to, vqmovun_s16(w));
        }
    }
#else
    for (i = 0; i < 64; i++) { int w = (int)(k[i] + 4096.5f) - 4096 + (intra ? 0 : to[(i >> 3) * step + (i & 7)]); to[(i >> 3) * step + (i & 7)] = (uint8_t)(w < 0 ? 0 : w > 255 ? 255 : w); }
#endif
    memset(k, 0, 64 * sizeof *k);
}
static void m2_flat(int dc, uint8_t *to, int step, int intra)   /* a block of one level alone */
{
    int i; dc = (dc + 4100) / 8 - 512;
#ifdef __ARM_NEON
    const int16x8_t a = vdupq_n_s16((int16_t)dc); const uint8x8_t f = vqmovun_s16(a);
    for (i = 0; i < 8; i++, to += step) vst1_u8(to, intra ? f : vqmovun_s16(vaddq_s16(a, vreinterpretq_s16_u16(vmovl_u8(vld1_u8(to))))));
#else
    for (i = 0; i < 64; i++) { const int w = dc + (intra ? 0 : to[(i >> 3) * step + (i & 7)]); to[(i >> 3) * step + (i & 7)] = (uint8_t)(w < 0 ? 0 : w > 255 ? 255 : w); }
#endif
}
static void m2_block(m2_t *m, int n, uint8_t *to, int step, int intra)           /* n: 0..3 the light, 4 and 5 the colours */
{
    static const uint8_t SCAN[2][64] = { { 0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5, 12, 19, 26, 33, 40, 48, 41, 34, 27, 20, 13, 6, 7, 14, 21, 28, 35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51, 58, 59, 52, 45, 38, 31, 39, 46, 53, 60, 61, 54, 47, 55, 62, 63 },
        { 0, 8, 16, 24, 1, 9, 2, 10, 17, 25, 32, 40, 48, 56, 57, 49, 41, 33, 26, 18, 3, 11, 4, 12, 19, 27, 34, 42, 50, 58, 35, 43, 51, 59, 20, 28, 5, 13, 6, 14, 21, 29, 36, 44, 52, 60, 37, 45, 53, 61, 22, 30, 7, 15, 23, 31, 38, 46, 54, 62, 39, 47, 55, 63 } };
    static __thread float k[64] __attribute__((aligned(16)));
    const uint8_t *const scan = SCAN[m->altern], *const q = m->qm[!intra]; const int qs = m->qs, tab = intra && m->b15;
    const m2_dct_t *const hi = m2_hi[tab], *const lo = m2_lo[tab]; int i = 0, sum = 0, last = 0, dc = 0, cols = 0; uint32_t w;
    if (intra) {
        const int c = n < 4 ? 0 : n - 3, size = m2_code(m, m2_dcs[c > 0], 10);
        if (size) { const int v = (int)m2_bits(m, size); m->dc[c] += v >> (size - 1) ? v : v - (1 << size) + 1; }
        dc = m->dc[c] * (8 >> m->dcp); sum = dc; i = 1;
    } else if ((int32_t)(w = m2_peek(m)) < 0) {                 /* (the first one of level 1 is a bit shorter) */
        dc = 3 * q[0] * qs / 32; if (w << 1 >> 31) dc = -dc;
        sum = dc; m->bit += 2; i = 1;
    }
    for (;;) {
        int run, level, at, neg; m2_dct_t e;
        w = m2_peek(m); e = w >> 16 >= 1024 ? hi[w >> 24] : lo[w >> 16];
        if (e.run == 64) { m->bit += e.len; break; }
        if (e.run == 65) { run = w << 6 >> 26; level = (int32_t)(w << 12) >> 20; m->bit += 24; neg = level < 0; if (neg) level = -level; }
        else { if (!e.len) { m->ok = 0; break; } run = e.run; level = e.level; neg = w << e.len >> 31; m->bit += e.len + 1u; }
        i += run; if (i > 63) { m->ok = 0; break; }
        at = scan[i++]; level = (2 * level + !intra) * q[at] * qs >> 5; if (level > 2047 + neg) level = 2047 + neg;
        if (neg) level = -level;
        sum += level; if (at) k[at] = (float)level * m2_aan[at], cols |= at; else dc = level; last = at == 63 ? level : last;
    }
    if (!(sum & 1)) { last ^= 1; k[63] = (float)last * m2_aan[63]; if (last) cols |= 64 | 4; }
    if (!cols) { m2_flat(dc, to, step, intra); k[63] = 0; return; }
    k[0] = (float)dc * m2_aan[0]; m2_idct(k, to, step, intra, !(cols & 4));
}

/* ---- a piece of a reference, to half a pixel; both: the mean with what is there already */
static void m2_move(uint8_t *to, const uint8_t *s, int step, int w, int h, int half, int both)
{
    const uint8_t *const r = s + (half & 1), *const d = half & 2 ? s + step : s; int x, y;     /* half: 1 across, 2 down */
#ifdef __ARM_NEON
    if (w == 16) {
        for (y = 0; y < h; y++, to += step) {
            const int o = y * step; uint8x16_t a = vld1q_u8(s + o);
            if (half == 3) {
                const uint8x16_t b = vld1q_u8(r + o), c = vld1q_u8(d + o), e = vld1q_u8(d + 1 + o);
                a = vcombine_u8(vrshrn_n_u16(vaddq_u16(vaddl_u8(vget_low_u8(a), vget_low_u8(b)), vaddl_u8(vget_low_u8(c), vget_low_u8(e))), 2),
                                vrshrn_n_u16(vaddq_u16(vaddl_u8(vget_high_u8(a), vget_high_u8(b)), vaddl_u8(vget_high_u8(c), vget_high_u8(e))), 2));
            } else if (half) a = vrhaddq_u8(a, vld1q_u8((half & 1 ? r : d) + o));
            vst1q_u8(to, both ? vrhaddq_u8(a, vld1q_u8(to)) : a);
        }
        return;
    }
    for (y = 0; y < h; y++, to += step) {
        const int o = y * step; uint8x8_t a = vld1_u8(s + o);
        if (half == 3) a = vrshrn_n_u16(vaddq_u16(vaddl_u8(a, vld1_u8(r + o)), vaddl_u8(vld1_u8(d + o), vld1_u8(d + 1 + o))), 2);
        else if (half) a = vrhadd_u8(a, vld1_u8((half & 1 ? r : d) + o));
        vst1_u8(to, both ? vrhadd_u8(a, vld1_u8(to)) : a);
    }
    (void)x;
#else
    for (y = 0; y < h; y++, to += step) for (x = 0; x < w; x++) {
        const int o = y * step + x, a = half == 3 ? (s[o] + r[o] + d[o] + d[o + 1] + 2) >> 2 : half ? (s[o] + (half & 1 ? r : d)[o] + 1) >> 1 : s[o];
        to[x] = (uint8_t)(both ? (a + to[x] + 1) >> 1 : a);
    }
#endif
}
static void m2_predict(m2_t *m, int mx, int my, int dirs)
{
    int s, c, both = 0;
    for (s = 0; s < 2; s++) if (dirs & (s ? M2_BACK : M2_FWD)) {
        const m2_frame_t *const f = m->ref[s]; int vx = m->pmv[s][0], vy = m->pmv[s][1], x = 32 * mx + vx, y = 32 * my + vy;
        if (x < 0 || y < 0 || x > 2 * (M2_W - 16) || y > 2 * (M2_H - 16)) { m->ok = 0; vx = vy = 0; x = 32 * mx; y = 32 * my; }
        m2_move(&m->out->y[16 * my][16 * mx], &f->y[y >> 1][x >> 1], M2_W, 16, 16, (x & 1) | (y & 1) << 1, both);
        x = 16 * mx + vx / 2; y = 16 * my + vy / 2;
        for (c = 0; c < 2; c++) m2_move(&m->out->c[c][8 * my][8 * mx], &f->c[c][y >> 1][x >> 1], M2_W / 2, 8, 8, (x & 1) | (y & 1) << 1, both);
        both = 1;
    }
}
static void m2_vector(m2_t *m, int s)
{
    int t;
    for (t = 0; t < 2; t++) {
        const int f = m->fcode[s][t] - 1, code = m2_code(m, m2_mot, 10); int d = 0, v;
        if (code) { const int neg = (int)m2_bits(m, 1); d = ((code - 1) << f) + (f ? (int)m2_bits(m, f) : 0) + 1; if (neg) d = -d; }
        v = m->pmv[s][t] + d; m->pmv[s][t] = (int32_t)((uint32_t)v << (27 - f)) >> (27 - f);     /* (it goes round at 16 << f) */
    }
}
static void m2_slice(m2_t *m, int row)
{
    static const uint8_t QS[32] = { 0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 14, 16, 18, 20, 22, 24, 28, 32, 36, 40, 44, 48, 52, 56, 64, 72, 80, 88, 96, 104, 112 };
    const int zero = 1 << (7 + m->dcp); int x = -1, type = 0, i, first = 1;
#define M2_QS() (i = (int)m2_bits(m, 5), m->qs = m->nonlin ? QS[i] : 2 * i)
#define M2_DC0() (m->dc[0] = m->dc[1] = m->dc[2] = zero)
    M2_QS(); while (m2_bits(m, 1)) m->bit += 8;
    M2_DC0(); memset(m->pmv, 0, sizeof m->pmv);
    while (m->ok && m->bit < m->end) {
        int inc = 0, k, cbp;
        while ((k = m2_code(m, m2_inc, 11)) == 34 && m->ok) inc += 33;
        inc += k; if (x + inc >= M2_W / 16) { m->ok = 0; return; }
        if (!first && inc > 1) {                                /* those between: as the reference, or as the one before */
            M2_DC0(); if (m->kind == 1) memset(m->pmv, 0, sizeof m->pmv);
            while (--inc) m2_predict(m, ++x, row, m->kind == 1 ? M2_FWD : type & (M2_FWD | M2_BACK));
            x++;
        } else x += inc;
        first = 0; type = m2_code(m, m2_type[m->kind], 6);
        if (type & M2_QUANT) M2_QS();
        if (type & M2_FWD) m2_vector(m, 0);
        if (type & M2_BACK) m2_vector(m, 1);
        cbp = type & M2_CODED ? m2_code(m, m2_cbp, 9) : type & M2_INTRA ? 63 : 0;
        if (type & M2_INTRA) memset(m->pmv, 0, sizeof m->pmv);
        else {
            M2_DC0(); if (m->kind == 1 && !(type & M2_FWD)) memset(m->pmv, 0, sizeof m->pmv);
            m2_predict(m, x, row, m->kind == 1 ? M2_FWD : type);
        }
        for (i = 0; i < 6; i++) if (cbp >> (5 - i) & 1)
            m2_block(m, i, i < 4 ? &m->out->y[16 * row + 8 * (i >> 1)][16 * x + 8 * (i & 1)] : &m->out->c[i - 4][8 * row][8 * x], i < 4 ? M2_W : M2_W / 2, type & M2_INTRA);
    }
}
/* One picture, from its headers to the next one's, d with 8 bytes to spare. kind: 0 whole, 1 from the one before, 2 from both sides;
   -1: none there. m->out is where to put it, the references are the caller's to turn */
static int m2_kind(const uint8_t *d, uint32_t n) { uint32_t i; for (i = 0; i + 6 < n; i++) if (!d[i] && !d[i + 1] && d[i + 2] == 1 && !d[i + 3]) return (d[i + 5] >> 3 & 7) - 1; return -1; }
static int m2_picture(m2_t *m, const uint8_t *d, uint32_t n)
{
    static const uint8_t INTRA[64] = { 8, 16, 19, 22, 26, 27, 29, 34, 16, 16, 22, 24, 27, 29, 34, 37, 19, 22, 26, 27, 29, 34, 34, 38, 22, 22, 26, 27, 29, 34, 37, 40, 22, 26, 27, 29, 32, 35, 40, 48, 26, 27, 29, 32, 35, 40, 48, 58, 26, 27, 29, 34, 38, 46, 56, 69, 27, 29, 35, 38, 46, 56, 69, 83 };
    uint32_t i, next; int code;
    m2_tables(); m->d = d; m->ok = 1; m->kind = -1;
    for (i = 0; i + 4 <= n; i = next) {
        if (d[i] || d[i + 1] || d[i + 2] != 1) { next = i + 1; continue; }
        for (next = i + 4; next + 3 <= n; next++) { if (d[next + 2] > 1) { next += 2; continue; } if (!d[next] && !d[next + 1] && d[next + 2] == 1) break; }
        if (next + 3 > n) next = n;
        code = d[i + 3]; m->bit = 8 * (i + 4); m->end = 8 * next;
        if (code == 0xb3) {                                     /* the sequence's: its size, and the tables are the usual ones */
            if (d[i + 4] << 4 | d[i + 5] >> 4) { if ((d[i + 4] << 4 | d[i + 5] >> 4) != M2_W || ((d[i + 5] & 15) << 8 | d[i + 6]) != M2_H || (d[i + 11] & 3)) return 0; }
            memcpy(m->qm[0], INTRA, 64); memset(m->qm[1], 16, 64);
        } else if (!code) { m->kind = (d[i + 5] >> 3 & 7) - 1; if (m->kind < 0 || m->kind > 2 || !m->qm[1][0]) return 0; }
        else if (code == 0xb5 && d[i + 4] >> 4 == 8) {
            m->fcode[0][0] = d[i + 4] & 15; m->fcode[0][1] = d[i + 5] >> 4; m->fcode[1][0] = d[i + 5] & 15; m->fcode[1][1] = d[i + 6] >> 4; m->dcp = d[i + 6] >> 2 & 3;
            m->nonlin = d[i + 7] >> 4 & 1; m->b15 = d[i + 7] >> 3 & 1; m->altern = d[i + 7] >> 2 & 1;
            if ((d[i + 6] & 3) != 3 || (d[i + 7] & 0x60) != 0x40) return 0;     /* a field, or a macroblock could be one */
        } else if (code >= 1 && code <= M2_H / 16) {
            if (m->kind < 0) return 0;
            m->end -= 8; while (m->end > m->bit + 8 && !d[(m->end >> 3)]) m->end -= 8;   /* (the zeros after its last byte) */
            m->end = 8 * (m->end >> 3) + 8; { uint32_t z = m->end; while (z > m->bit && !(d[(z - 1) >> 3] >> (7 - ((z - 1) & 7)) & 1)) z--; m->end = z; }
            m2_slice(m, code - 1);
        }
    }
    return m->kind >= 0 && m->ok;
}
