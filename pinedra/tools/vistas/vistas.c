/* vistas_look IN OUT THREADS (vistas.py): from many places along a stage, which strips show and in how many pixels: four faces around each
   place, K pixels a unit, the centres of the pixels as the GPU takes them. Out: a section and a strip, the pixels of all
   its places (32 bits), then in how many places (16 bits) */
#include <immintrin.h>
#include <math.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define NEAR .1f
#define UP 1.732f
#define DOWN (-1.f)
#define MAXV 4096
#define SKY_FROM 1000.f                 /* the sky counts as seen behind what is farther than this: the game may bring its limit nearer */
static struct { int32_t nm, nt, npos, nsec, ntex, nmas; float K; int32_t nn, ign; } h;
static float *tri, *uv, *esf, *occ, *pos;
static uint8_t *opa, *fl, *mas;
static int32_t *tex, *mo, *mw, *mh, *t0, *sec, (*lo)[14];
static uint32_t *px;
static uint16_t *pl;
static int W, H, next;
/* what the game draws now from a section: al, a bit a strip; the small nodes near that have one of theirs there, whole; and where the table is
   left aside (ign), what is near or large. 2: surely; 1: from some places or directions; 0: not */
static uint8_t *al, *nw;
static int32_t *nodo;
static float *ne;
static inline float away(const float *a, const float *o) { const float x = a[0] - o[0], y = a[1] - o[1], z = a[2] - o[2]; return sqrtf(x * x + y * y + z * z); }
static inline int may(int s, int i, const float *o)
{
    if (al[(size_t)s * ((h.nm + 7) / 8) + (i >> 3)] >> (i & 7) & 1) return 2;
    const int n = nodo[i], on = nw[(size_t)s * h.nn + n]; const float r = ne[4 * n + 3];
    if (!on && (!h.ign || r >= 80)) return 0;
    const float d = away(ne + 4 * n, o); const int near = r < 80 ? d < 256 ? 2 : d < 372 ? 1 : 0 : 0; int q = on ? near : 0;
    if (h.ign) {
        const int no = on ? 2 : near; const float e = away(esf + 4 * i, o), t = esf[4 * i + 3], v = t * 427; const int m = e - t <= 150 || v >= 20 * e ? 2 : e - t <= 218 || v >= 13.8f * e ? 1 : 0;
        const int k = no < m ? no : m; if (k > q) q = k;
    }
    return q;
}
struct buf { float *z, *t, *p, *w; uint8_t *used; int32_t *who[4]; int n[4]; float (*v)[6]; uint8_t *how; };
static void *get(FILE *f, size_t n) { void *p = aligned_alloc(64, (n + 127) & ~63ul); if (n && fread(p, n, 1, f) != 1) exit(fprintf(stderr, "short\n")); return p; }

/* the rows and spans of a triangle (x, y): pixels whose centre is inside, the same for the two that share an edge */
struct tr { int y0, y1, ym; double xl, xs, x2, dl, ds, d2, ty, tx; int left; };
static inline int up(double v) { return v <= -8 ? -8 : v >= 1e6 ? 1000000 : (int)(v + 100.5) - 100; }
static inline int setup(struct tr *t, const float *a, const float *b, const float *c)
{
    const float *q;
    #define ABOVE(p, r) (p[1] < r[1] || (p[1] == r[1] && p[0] < r[0]))
    if (ABOVE(b, a)) q = a, a = b, b = q;
    if (ABOVE(c, b)) q = b, b = c, c = q;
    if (ABOVE(b, a)) q = a, a = b, b = q;
    t->y0 = up(a[1]), t->ym = up(b[1]), t->y1 = up(c[1]);
    if (t->y0 < 0) t->y0 = 0;
    if (t->y1 > H) t->y1 = H;
    if (t->y0 >= t->y1) return 0;
    const double area = ((double)b[0] - a[0]) * ((double)c[1] - a[1]) - ((double)c[0] - a[0]) * ((double)b[1] - a[1]);
    if (area == 0) return 0;
    t->left = area > 0;                 /* the long side is on the left */
    t->dl = ((double)c[0] - a[0]) / ((double)c[1] - a[1]), t->xl = a[0] + (.5 - a[1]) * t->dl;
    t->ds = b[1] > a[1] ? ((double)b[0] - a[0]) / ((double)b[1] - a[1]) : 0, t->xs = a[0] + (.5 - a[1]) * t->ds;
    t->d2 = c[1] > b[1] ? ((double)c[0] - b[0]) / ((double)c[1] - b[1]) : 0, t->x2 = b[0] + (.5 - b[1]) * t->d2;
    return 1;
}
static inline int span(const struct tr *t, int y, int *l, int *r)
{
    const int a = up(t->xl + y * t->dl), b = up(y < t->ym ? t->xs + y * t->ds : t->x2 + y * t->d2);
    *l = t->left ? a : b, *r = t->left ? b : a;
    if (*l < 0) *l = 0;
    if (*r > W) *r = W;
    return *l < *r;
}
struct pla { double x, y, c; };
static inline struct pla plane(const float *a, const float *b, const float *c, int k)
{
    const double bx = (double)b[0] - a[0], by = (double)b[1] - a[1], cx = (double)c[0] - a[0], cy = (double)c[1] - a[1], i = 1 / (bx * cy - cx * by);
    const double u = (double)b[k] - a[k], v = (double)c[k] - a[k]; struct pla p;
    p.x = (u * cy - v * by) * i, p.y = (v * bx - u * cx) * i, p.c = a[k] - p.x * (a[0] - .5) - p.y * (a[1] - .5);
    return p;
}
static const float eight[8] = { 0, 1, 2, 3, 4, 5, 6, 7 };
static const int32_t tail[16] = { -1, -1, -1, -1, -1, -1, -1, -1, 0, 0, 0, 0, 0, 0, 0, 0 };

static void draw(struct buf *b, const float *A, const float *B, const float *C)
{
    struct tr t; if (!setup(&t, A, B, C)) return;
    const struct pla p = plane(A, B, C, 2); const __m256 st = _mm256_mul_ps(_mm256_loadu_ps(eight), _mm256_set1_ps(p.x)), s8 = _mm256_set1_ps(8 * p.x);
    for (int y = t.y0, l, r; y < t.y1; y++) {
        if (!span(&t, y, &l, &r)) continue;
        float *z = b->z + (size_t)y * W; __m256 v = _mm256_add_ps(_mm256_set1_ps(p.c + y * p.y + l * p.x), st);
        for (; l + 8 <= r; l += 8, v = _mm256_add_ps(v, s8)) _mm256_storeu_ps(z + l, _mm256_max_ps(_mm256_loadu_ps(z + l), v));
        if (l < r) { const __m256i m = _mm256_loadu_si256((const __m256i *)(tail + 8 - (r - l))); _mm256_maskstore_ps(z + l, m, _mm256_max_ps(_mm256_maskload_ps(z + l, m), v)); }
    }
}
/* pixels that may be drawn half transparent: what shows through is what was in front when the strip came, though a later one hides it */
#define BW 64                           /* p and w are cleared a block of 64 x 8 at a time, when first used */
static void clean(struct buf *b, int x, int y)
{
    b->used[y * ((W + BW - 1) / BW) + x] = 1;
    for (int k = 0; k < 8 && 8 * y + k < H; k++) { const size_t at = (size_t)(8 * y + k) * W + BW * x; const int n = BW * x + BW < W ? BW : W - BW * x; for (int i = 0; i < n; i++) b->p[at + i] = 1e30f, b->w[at + i] = 0; }
}
static inline void through(struct buf *b, size_t at, __m256 in, __m256 iz, __m256 was)
{
    const int y = at / W, x = at % W, a = x / BW, c = x + 7 < W ? (x + 7) / BW : a; const uint8_t *const u = b->used + (y >> 3) * ((W + BW - 1) / BW);
    if (!u[a]) clean(b, a, y >> 3);
    if (c != a && !u[c]) clean(b, c, y >> 3);
    const __m256i m = _mm256_castps_si256(in); const __m256 p = _mm256_maskload_ps(b->p + at, m), w = _mm256_maskload_ps(b->w + at, m);
    _mm256_maskstore_ps(b->p + at, m, _mm256_min_ps(p, was)), _mm256_maskstore_ps(b->w + at, m, _mm256_max_ps(w, iz));
}
static void rect_through(struct buf *b, int x0, int y0, int x1, int y1, float iz)
{
    if (x0 < 0) x0 = 0;
    if (y0 < 0) y0 = 0;
    if (x1 >= W) x1 = W - 1;
    if (y1 >= H) y1 = H - 1;
    const __m256 w = _mm256_set1_ps(iz), k = _mm256_set1_ps(iz * 1.002f);
    for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x += 8) {
        const int n = x1 + 1 - x; const __m256i m = n >= 8 ? _mm256_set1_epi32(-1) : _mm256_loadu_si256((const __m256i *)(tail + 8 - n));
        const size_t at = (size_t)y * W + x; const __m256 was = _mm256_maskload_ps(b->z + at, m); const __m256 in = _mm256_and_ps(_mm256_cmp_ps(k, was, _CMP_GE_OQ), _mm256_castsi256_ps(m));
        if (_mm256_movemask_ps(in)) through(b, at, in, w, was);
    }
}
static void tri_through(struct buf *b, const float *A, const float *B, const float *C)
{
    struct tr t; if (!setup(&t, A, B, C)) return;
    const struct pla p = plane(A, B, C, 2); const __m256 st = _mm256_mul_ps(_mm256_loadu_ps(eight), _mm256_set1_ps(p.x));
    for (int y = t.y0, l, r; y < t.y1; y++) {
        if (!span(&t, y, &l, &r)) continue;
        for (; l < r; l += 8) {
            const __m256i m = r - l >= 8 ? _mm256_set1_epi32(-1) : _mm256_loadu_si256((const __m256i *)(tail + 8 - (r - l)));
            const size_t at = (size_t)y * W + l; const __m256 was = _mm256_maskload_ps(b->z + at, m), v = _mm256_add_ps(_mm256_set1_ps(p.c + y * p.y + l * p.x), st);
            const __m256 in = _mm256_and_ps(_mm256_cmp_ps(_mm256_mul_ps(v, _mm256_set1_ps(1.002f)), was, _CMP_GE_OQ), _mm256_castsi256_ps(m));
            if (_mm256_movemask_ps(in)) through(b, at, in, v, was);
        }
    }
}
/* one with holes, as the core draws it: from the texture's own texels or, with more than two of them a pixel, from the filter's small copy at the nearest level
   (pnd/ta.c), bilinear. Under a half a pixel is not drawn; under 19/20 what was there shows through; the rest hides (if it is one that hides) */
static void draw_holes(struct buf *b, const float *A, const float *B, const float *C, int k, int hides, int copy)
{
    struct tr t; if (!setup(&t, A, B, C)) return;
    const struct pla p = plane(A, B, C, 2), u = plane(A, B, C, 3), v = plane(A, B, C, 4);
    const int lw = __builtin_ctz(mw[k]), lh = __builtin_ctz(mh[k]), ln = (lw > lh ? lw : lh) - 1, odd = abs(lw - lh);
    const __m256 e = _mm256_loadu_ps(eight), sign = _mm256_set1_ps(-0.f), half = _mm256_set1_ps(.5f), one = _mm256_set1_ps(1);
    const __m256 su = _mm256_set1_ps(ldexpf(1, ln - lw)), sv = _mm256_set1_ps(ldexpf(1, ln - lh)), bias = _mm256_set1_ps(odd > 1 ? 2 / 16.f : odd ? 2 / 4.f : 2);
    #define R8(q) _mm256_add_ps(_mm256_set1_ps(q.c + y * q.y + l * q.x), _mm256_mul_ps(e, _mm256_set1_ps(q.x)))
    #define ABS(x) _mm256_andnot_ps(sign, x)
    #define SET(x) _mm256_set1_epi32(x)
    for (int y = t.y0, l, r; y < t.y1; y++) {
        if (!span(&t, y, &l, &r)) continue;
        for (; l < r; l += 8) {
            const __m256i m = r - l >= 8 ? _mm256_set1_epi32(-1) : _mm256_loadu_si256((const __m256i *)(tail + 8 - (r - l)));
            float *z = b->z + (size_t)y * W + l;
            const __m256 iz = R8(p), was = _mm256_maskload_ps(z, m); __m256 in = _mm256_and_ps(_mm256_cmp_ps(_mm256_mul_ps(iz, _mm256_set1_ps(1.002f)), was, _CMP_GE_OQ), _mm256_castsi256_ps(m));
            if (!_mm256_movemask_ps(in)) continue;
            const __m256 w = _mm256_div_ps(one, iz), U = _mm256_mul_ps(R8(u), w), V = _mm256_mul_ps(R8(v), w); __m256 X, Y; __m256i mu, mv, row, base;
            in = _mm256_and_ps(in, _mm256_cmp_ps(_mm256_max_ps(ABS(U), ABS(V)), _mm256_set1_ps(1e6f), _CMP_LT_OQ));
            if (copy) {
                #define STEP(T, q, a, s) _mm256_mul_ps(_mm256_mul_ps(w, s), _mm256_sub_ps(_mm256_set1_ps(q.a), _mm256_mul_ps(T, _mm256_set1_ps(p.a))))
                const __m256 ux = STEP(U, u, x, su), uy = STEP(U, u, y, su), vx = STEP(V, v, x, sv), vy = STEP(V, v, y, sv);
                const __m256 q = _mm256_mul_ps(_mm256_max_ps(_mm256_add_ps(_mm256_mul_ps(ux, ux), _mm256_mul_ps(vx, vx)), _mm256_add_ps(_mm256_mul_ps(uy, uy), _mm256_mul_ps(vy, vy))), bias);
                const __m256i L = _mm256_max_epi32(_mm256_min_epi32(_mm256_srai_epi32(_mm256_sub_epi32(_mm256_srli_epi32(_mm256_castps_si256(q), 23), SET(127)), 1), SET(ln)), SET(0));
                const __m256 f = _mm256_castsi256_ps(_mm256_slli_epi32(_mm256_sub_epi32(SET(127), L), 23));
                X = _mm256_mul_ps(_mm256_mul_ps(U, su), f), Y = _mm256_mul_ps(_mm256_mul_ps(V, sv), f), row = _mm256_sub_epi32(SET(ln), L), mu = mv = _mm256_sub_epi32(_mm256_sllv_epi32(SET(1), row), SET(1)), base = _mm256_i32gather_epi32(lo[k] + 1, L, 4);
            } else X = U, Y = V, row = SET(lw), mu = SET((1 << lw) - 1), mv = SET((1 << lh) - 1), base = SET(lo[k][0]);
            X = _mm256_sub_ps(X, half), Y = _mm256_sub_ps(Y, half);
            const __m256 x0 = _mm256_floor_ps(X), y0 = _mm256_floor_ps(Y), fx = _mm256_sub_ps(X, x0), fy = _mm256_sub_ps(Y, y0); const __m256i xi = _mm256_cvttps_epi32(x0), yi = _mm256_cvttps_epi32(y0), im = _mm256_castps_si256(in);
            const __m256i a0 = _mm256_and_si256(xi, mu), a1 = _mm256_and_si256(_mm256_add_epi32(xi, SET(1)), mu), b0 = _mm256_add_epi32(base, _mm256_sllv_epi32(_mm256_and_si256(yi, mv), row)), b1 = _mm256_add_epi32(base, _mm256_sllv_epi32(_mm256_and_si256(_mm256_add_epi32(yi, SET(1)), mv), row));
            #define G(i, j) _mm256_cvtepi32_ps(_mm256_and_si256(_mm256_mask_i32gather_epi32(_mm256_setzero_si256(), (const int *)mas, _mm256_add_epi32(i, j), im, 1), SET(255)))
            #define MIX(a, c, f) _mm256_add_ps(a, _mm256_mul_ps(f, _mm256_sub_ps(c, a)))
            const __m256 g0 = G(a0, b0), g1 = G(a1, b0), g2 = G(a0, b1), g3 = G(a1, b1), h0 = MIX(g0, g1, fx), h1 = MIX(g2, g3, fx), al_ = MIX(h0, h1, fy);
            const __m256 solid = _mm256_and_ps(in, _mm256_cmp_ps(al_, _mm256_set1_ps(242), _CMP_GE_OQ)), half_ = _mm256_andnot_ps(solid, _mm256_and_ps(in, _mm256_cmp_ps(al_, _mm256_set1_ps(127), _CMP_GE_OQ)));
            if (_mm256_movemask_ps(half_)) through(b, (size_t)y * W + l, half_, iz, was);
            if (hides) _mm256_maskstore_ps(z, _mm256_castps_si256(_mm256_and_ps(solid, _mm256_cmp_ps(iz, was, _CMP_GT_OQ))), iz);
        }
    }
}
static int copied(struct buf *b, int i, float (*s)[5]);
static int count_sky(const struct buf *b, const float *A, const float *B, const float *C)
{
    struct tr t; if (!setup(&t, A, B, C)) return 0;
    const int TW = (W + 7) / 8; const float v = 1.002f / SKY_FROM;
    for (int y = t.y0, l, r; y < t.y1; y++) {
        if (!span(&t, y, &l, &r)) continue;
        for (; l < r; l = (l | 7) + 1) if (b->t[(y >> 3) * TW + (l >> 3)] <= v) for (int x = l; x < r && x <= (l | 7); x++) if (b->z[(size_t)y * W + x] <= v) return 1;
    }
    return 0;
}
static int count(const struct buf *b, const float *A, const float *B, const float *C, float least)
{
    float x0 = fminf(A[0], fminf(B[0], C[0])), x1 = fmaxf(A[0], fmaxf(B[0], C[0])), y0 = fminf(A[1], fminf(B[1], C[1])), y1 = fmaxf(A[1], fmaxf(B[1], C[1]));
    if (x1 < 0 || y1 < 0 || x0 > W || y0 > H) return 0;
    const float zm = fmaxf(least, fmaxf(A[2], fmaxf(B[2], C[2]))) * 1.002f; const int TW = (W + 7) / 8;
    const int a = x0 < 0 ? 0 : (int)x0 >> 3, c = x1 >= W ? (W - 1) >> 3 : (int)x1 >> 3, d = y0 < 0 ? 0 : (int)y0 >> 3, e = y1 >= H ? (H - 1) >> 3 : (int)y1 >> 3;
    for (int y = d; y <= e; y++) for (int x = a; x <= c; x++) if (b->t[y * TW + x] <= zm) goto some;
    return 0;
some:;
    struct tr t; if (!setup(&t, A, B, C)) return 0;
    const struct pla p = plane(A, B, C, 2); const __m256 st = _mm256_mul_ps(_mm256_loadu_ps(eight), _mm256_set1_ps(p.x)), k = _mm256_set1_ps(1.002f); int n = 0;
    for (int y = t.y0, l, r; y < t.y1; y++) {
        if (!span(&t, y, &l, &r)) continue;
        const float *z = b->z + (size_t)y * W;
        for (; l < r; l += 8) {
            const __m256 v = _mm256_mul_ps(_mm256_max_ps(_mm256_set1_ps(least), _mm256_add_ps(_mm256_set1_ps(p.c + y * p.y + l * p.x), st)), k); const int m = r - l >= 8 ? 255 : (1 << (r - l)) - 1;
            n += __builtin_popcount(_mm256_movemask_ps(_mm256_cmp_ps(v, _mm256_loadu_ps(z + l), _CMP_GE_OQ)) & m);
        }
    }
    return n;
}
/* a triangle against the near plane: 0, 3 or 4 corners; x y 1/z u/z v/z */
static int cut(const float (*q)[6], int j, float (*s)[5], int tx)
{
    float r[4][5]; int n = 0; const float M = tx < 0 ? 1 : mw[tx], N = tx < 0 ? 1 : mh[tx];
    for (int i = 0; i < 3; i++) {
        const float *a = q[j + i], *b = q[j + (i + 1) % 3]; const int ia = a[2] >= NEAR, ib = b[2] >= NEAR;
        if (ia) memcpy(r[n++], a, 20);
        if (ia != ib) { const float t = (NEAR - a[2]) / (b[2] - a[2]); for (int c = 0; c < 5; c++) r[n][c] = a[c] + t * (b[c] - a[c]); r[n++][2] = NEAR; }
    }
    for (int i = 0; i < n; i++) { const float w = 1 / r[i][2]; s[i][0] = (r[i][0] * w + 1) * h.K, s[i][1] = (UP - r[i][1] * w) * h.K, s[i][2] = w, s[i][3] = r[i][3] * w * M, s[i][4] = r[i][4] * w * N; }
    return n;
}
/* a strip's corners seen from the face: x y z u v */
static int corners(struct buf *b, int i, const float *o, int f, int with_uv)
{
    static const float at_eye[3]; if (fl[i] & 32) o = at_eye;       /* (the sky goes with the camera) */
    const int n = t0[i + 1] - t0[i] + 2, s0 = f == 0 || f == 1 ? 1 : -1, s1 = f == 1 || f == 2 ? 1 : -1;     /* faces: -z, +x, +z, -x */
    if (n > MAXV) exit(fprintf(stderr, "long strip\n"));
    for (int k = 0; k < n; k++) {
        const int j = k < n - 2 ? k : n - 3, c = k - j; const float *p = tri + 9 * (t0[i] + j) + 3 * c, x = p[0] - o[0], z = p[2] - o[2]; float *v = b->v[k];
        v[0] = s0 * (f & 1 ? z : x), v[1] = p[1] - o[1], v[2] = s1 * (f & 1 ? x : z);
        if (with_uv) { const float *q = uv + 6 * (t0[i] + j) + 2 * c; v[3] = q[0], v[4] = q[1]; } else v[3] = v[4] = 0;
    }
    return n;
}
/* the pixels of a strip's ball, and 1/z of its nearest point */
static int ball(const float *o, int i, int f, int *R, float *w)
{
    const float *e = esf + 4 * i, x = e[0] - o[0], z = e[2] - o[2], r = e[3], vx = (f == 0 || f == 1 ? 1 : -1) * (f & 1 ? z : x), vy = e[1] - o[1], vz = (f == 1 || f == 2 ? 1 : -1) * (f & 1 ? x : z), zn = vz - r;
    if (vz + r <= NEAR) return 0;
    *w = zn > NEAR ? 1 / zn : 1 / NEAR;
    if (zn <= NEAR) { R[0] = R[1] = 0, R[2] = W - 1, R[3] = H - 1; return 1; }
    R[0] = (int)fmaxf(0, (fminf((vx - r) * *w, (vx - r) / (vz + r)) + 1) * h.K), R[2] = (int)fminf(W - 1, (fmaxf((vx + r) * *w, (vx + r) / (vz + r)) + 1) * h.K);
    R[1] = (int)fmaxf(0, (UP - fmaxf((vy + r) * *w, (vy + r) / (vz + r))) * h.K), R[3] = (int)fminf(H - 1, (UP - fminf((vy - r) * *w, (vy - r) / (vz + r))) * h.K);
    return R[0] <= R[2] && R[1] <= R[3];
}
/* does the filter take the small copy for a strip? By its areas on the texture and on the screen, as ta.c's strip() */
static int copied(struct buf *b, int i, float (*s)[5])
{
    double at = 0, as = 0;
    for (int j = t0[i]; j < t0[i + 1]; j++) {
        const int n = cut((const float (*)[6])b->v, j - t0[i], s, tex[j]);
        for (int k = 0; k < n; k++) s[k][3] /= s[k][2], s[k][4] /= s[k][2];
        for (int k = 2; k < n; k++) {
            #define CROSS(x, y) fabs(((double)s[k - 1][x] - s[0][x]) * ((double)s[k][y] - s[0][y]) - ((double)s[k][x] - s[0][x]) * ((double)s[k - 1][y] - s[0][y]))
            at += CROSS(3, 4), as += CROSS(0, 1);
        }
    }
    const int q = tex[t0[i]]; return at > 2 * as && (mw[q] > mh[q] ? mw[q] : mh[q]) <= 512;
}
/* the farthest depth of every 8 x 8 pixels */
static void tiles(struct buf *b)
{
    const int TW = (W + 7) / 8, TH = (H + 7) / 8;
    for (int y = 0; y < TH; y++) for (int x = 0; x < TW; x++) {
        __m256 m = _mm256_set1_ps(1e30f); const int e = 8 * y + 8 < H ? 8 * y + 8 : H;
        for (int k = 8 * y; k < e; k++) m = _mm256_min_ps(m, 8 * x + 8 <= W ? _mm256_loadu_ps(b->z + (size_t)k * W + 8 * x) : _mm256_loadu_ps(b->z + (size_t)k * W + W - 8));
        float g[8]; _mm256_storeu_ps(g, m); float v = g[0]; for (int k = 1; k < 8; k++) if (g[k] < v) v = g[k];
        b->t[y * TW + x] = v;
    }
}
/* a triangle behind all that is in its box */
static int behind(const struct buf *b, const float *A, const float *B, const float *C)
{
    const float x0 = fminf(A[0], fminf(B[0], C[0])), x1 = fmaxf(A[0], fmaxf(B[0], C[0])), y0 = fminf(A[1], fminf(B[1], C[1])), y1 = fmaxf(A[1], fmaxf(B[1], C[1]));
    if (x1 < 0 || y1 < 0 || x0 > W || y0 > H) return 1;
    const float zm = fmaxf(A[2], fmaxf(B[2], C[2])) * 1.002f; const int TW = (W + 7) / 8;
    const int a = x0 < 0 ? 0 : (int)x0 >> 3, c = x1 >= W ? (W - 1) >> 3 : (int)x1 >> 3, d = y0 < 0 ? 0 : (int)y0 >> 3, e = y1 >= H ? (H - 1) >> 3 : (int)y1 >> 3;
    for (int y = d; y <= e; y++) for (int x = a; x <= c; x++) if (b->t[y * TW + x] <= zm) return 0;
    return 1;
}
static void place(struct buf *b, int ip)
{
    const float *o = pos + 3 * ip; const int TW = (W + 7) / 8, TH = (H + 7) / 8; float s[4][5];
    b->n[0] = b->n[1] = b->n[2] = b->n[3] = 0;
    for (int i = 0; i < h.nm; i++) {
        if (fl[i] & 32) { b->how[i] = 1; for (int f = 0; f < 4; f++) b->who[f][b->n[f]++] = i; continue; }
        if (fl[i] & 4 && !(fl[i] & 8)) continue;
        const float *e = esf + 4 * i, x = e[0] - o[0], y = e[1] - o[1], z = e[2] - o[2], r = e[3];
        if (!(b->how[i] = fl[i] & 64 ? 1 : may(sec[ip], i, o))) continue;
        for (int f = 0; f < 4; f++) {
            const float a = f & 1 ? z : x, c = f == 0 ? -z : f == 1 ? x : f == 2 ? z : -x;
            if (c + r < NEAR || fabsf(a) - c > r * 1.41422f || y - c * UP > r * 2 || c * DOWN - y > r * 1.41422f) continue;
            b->who[f][b->n[f]++] = i;
        }
    }
    for (int f = 0; f < 4; f++) {
        memset(b->z, 0, sizeof(float) * W * H); memset(b->used, 0, ((W + BW - 1) / BW) * TH);
        for (int holes = 0; holes < 2; holes++) { if (holes) tiles(b); for (int q = 0; q < b->n[f]; q++) {
            const int i = b->who[f][q]; const float *e = esf + 4 * i, x = e[0] - o[0], y = e[1] - o[1], z = e[2] - o[2];
            if (fl[i] & 32) continue;
            if (holes && fl[i] & 16 && fl[i] & 9) { int R[4]; float w; if (ball(o, i, f, R, &w)) rect_through(b, R[0], R[1], R[2], R[3], w); continue; }
            const int hides = b->how[i] == 2 && fl[i] & 2 && !(fl[i] & 1) && x * x + y * y + z * z <= occ[i] * occ[i];
            if (t0[i] == t0[i + 1] || !(hides || (holes && fl[i] & 16)) || fl[i] & 4) continue;
            int any = 0; for (int j = t0[i]; j < t0[i + 1] && !any; j++) any = !(opa[j] & 2) && opa[j] & (holes ? 12 : 1);
            if (!any) continue;
            corners(b, i, o, f, holes); int copy = -1;
            for (int j = t0[i]; j < t0[i + 1]; j++) {
                if (opa[j] & 2 || !(opa[j] & (holes ? 12 : 1))) continue;
                const int n = cut((const float (*)[6])b->v, j - t0[i], s, holes ? tex[j] : -1);
                for (int k = 2; k < n; k++) if (holes && behind(b, s[0], s[k - 1], s[k])) continue; else if (holes && opa[j] & 8) tri_through(b, s[0], s[k - 1], s[k]); else if (holes) { if (copy < 0) { float g[4][5]; copy = copied(b, i, g); } draw_holes(b, s[0], s[k - 1], s[k], tex[j], hides, copy); } else draw(b, s[0], s[k - 1], s[k]);
            }
        }
        }
        for (int y = 0; y < TH; y++) for (int x = 0; x < (W + BW - 1) / BW; x++) if (b->used[y * ((W + BW - 1) / BW) + x])
            for (int k = 0; k < 8 && 8 * y + k < H; k++) {
                const size_t at = (size_t)(8 * y + k) * W + BW * x; const int n = BW * x + BW < W ? BW : W - BW * x; float *z = b->z + at; const float *p = b->p + at, *w = b->w + at;
                for (int i = 0; i < n; i++) z[i] = w[i] * 1.002f >= z[i] && p[i] < z[i] ? p[i] : z[i];
            }
        tiles(b);
        for (int q = 0; q < b->n[f]; q++) {
            const int i = b->who[f][q]; int n = 0;
            if (fl[i] & 4) continue;
            const size_t at = (size_t)sec[ip] * h.nm + i;
            if (px[at] >= 256 && pl[at] >= 8) continue;     /* (known well enough) */
            if (fl[i] & 32) {
                corners(b, i, o, f, 0);
                for (int j = t0[i]; j < t0[i + 1] && !n; j++) {
                    const int m = cut((const float (*)[6])b->v, j - t0[i], s, -1);
                    for (int k = 2; k < m && !n; k++) n = count_sky(b, s[0], s[k - 1], s[k]);
                }
            } else if (fl[i] & 1) {            /* one that turns to the camera: its ball */
                const float *e = esf + 4 * i, x = e[0] - o[0], z = e[2] - o[2], r = e[3];
                const float vx = (f == 0 || f == 1 ? 1 : -1) * (f & 1 ? z : x), vy = e[1] - o[1], vz = (f == 1 || f == 2 ? 1 : -1) * (f & 1 ? x : z), zn = vz - r, w = zn > NEAR ? 1 / zn : 1 / NEAR;
                if (zn <= NEAR) n = 64;
                else {
                    int x0 = (int)fmaxf(0, (fminf((vx - r) * w, (vx - r) / (vz + r)) + 1) * h.K), x1 = (int)fminf(W - 1, (fmaxf((vx + r) * w, (vx + r) / (vz + r)) + 1) * h.K);
                    int y0 = (int)fmaxf(0, (UP - fmaxf((vy + r) * w, (vy + r) / (vz + r))) * h.K), y1 = (int)fminf(H - 1, (UP - fminf((vy - r) * w, (vy - r) / (vz + r))) * h.K);
                    for (int y = y0 >> 3; y <= y1 >> 3 && y1 >= 0 && !n; y++) for (int xx = x0 >> 3; xx <= x1 >> 3 && x1 >= 0; xx++) if (b->t[y * TW + xx] <= w * 1.002f) { n = 64; break; }
                }
            } else if (t0[i] < t0[i + 1]) {
                corners(b, i, o, f, 0);
                for (int j = t0[i]; j < t0[i + 1]; j++) {
                    if (opa[j] & 2) continue;
                    const int m = cut((const float (*)[6])b->v, j - t0[i], s, -1);
                    for (int k = 2; k < m; k++) n += count(b, s[0], s[k - 1], s[k], fl[i] & 64 ? 1 / SKY_FROM : 0);
                }
            }
            if (n) { __atomic_fetch_add(px + at, n, __ATOMIC_RELAXED); if (pl[at] < 65000) __atomic_fetch_add(pl + at, 1, __ATOMIC_RELAXED); }
        }
    }
}
static void *work(void *u)
{
    struct buf b; b.z = aligned_alloc(64, ((size_t)W * H * 4 + 127) & ~63ul), b.p = aligned_alloc(64, ((size_t)W * H * 4 + 127) & ~63ul), b.w = aligned_alloc(64, ((size_t)W * H * 4 + 127) & ~63ul), b.t = malloc(((W + 7) / 8) * ((H + 7) / 8) * 4), b.used = malloc(((W + BW - 1) / BW) * ((H + 7) / 8)), b.v = malloc(MAXV * sizeof *b.v), b.how = malloc(h.nm);
    for (int f = 0; f < 4; f++) b.who[f] = malloc(h.nm * 4);
    for (int i; (i = __atomic_fetch_add(&next, 1, __ATOMIC_RELAXED)) < h.npos; ) place(&b, i);
    return 0;
}
int main(int c, char **a)
{
    FILE *f = fopen(a[1], "rb"); if (!f || fread(&h, sizeof h, 1, f) != 1) return 1;
    tri = get(f, h.nt * 36ul), opa = get(f, h.nt), uv = get(f, h.nt * 24ul), tex = get(f, h.nt * 4ul), mas = get(f, h.nmas), mo = get(f, h.ntex * 4ul), mw = get(f, h.ntex * 4ul), mh = get(f, h.ntex * 4ul);
    t0 = get(f, h.nm * 4ul + 4), esf = get(f, h.nm * 16ul), fl = get(f, h.nm), occ = get(f, h.nm * 4ul), pos = get(f, h.npos * 12ul), sec = get(f, h.npos * 4ul);
    nodo = get(f, h.nm * 4ul), ne = get(f, h.nn * 16ul), al = get(f, (size_t)h.nsec * ((h.nm + 7) / 8)), nw = get(f, (size_t)h.nsec * h.nn); fclose(f);
    W = (int)(2 * h.K), H = (int)((UP - DOWN) * h.K);
    lo = calloc(h.ntex + 1, sizeof *lo);
    for (int t = 0; t < h.ntex; t++) {  /* the texture's alpha, then its small copy's, level by level */
        const int m = mw[t] > mh[t] ? mw[t] : mh[t]; int32_t at = mo[t] + mw[t] * mh[t]; lo[t][0] = mo[t];
        for (int l = 0, n = m / 2; n && l < 13; l++, n >>= 1) lo[t][1 + l] = at, at += n * n;
    }
    px = calloc((size_t)h.nsec * h.nm, 4), pl = calloc((size_t)h.nsec * h.nm, 2);
    pthread_t th[64]; const int k = atoi(a[3]);
    for (int i = 0; i < k; i++) pthread_create(th + i, 0, work, 0);
    for (int i = 0; i < k; i++) pthread_join(th[i], 0);
    f = fopen(a[2], "wb"); fwrite(px, 4, (size_t)h.nsec * h.nm, f), fwrite(pl, 2, (size_t)h.nsec * h.nm, f);
    return fclose(f);
}
