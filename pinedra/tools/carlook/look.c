/* carlook IN OUT THREADS (views.py): which triangles of a car show from around it, a bit each for every part of the directions.
   In: i32 triangles, parts, samples, seed, check; f32 K, least and most distance; pieces' places f32[14][4] (x y z angle); parts f32[4] each (azimuth from
   behind, elevation: from, to, degrees); triangles f32[9], their piece i32, what they are u8 (1 hides others, 2 looked at, 4 one of the lamps that stand in for each other).
   Out: for each part a byte a triangle. check: the lists follow the triangles, and what comes out is, for each part, i32 the most
   pixels of one picture that would change without what the list leaves out, and how many pictures do */
#include <math.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define W 1920
#define H 1200
#define NP 14
static struct { int32_t nt, parts, samples, seed, check; float K, near, far; } h;
static float pz[NP][4], *part, *tri;
static int32_t *piece, next;
static uint8_t *how, *out, *list;
static int32_t *bad;
static void get(void *p, size_t n, FILE *f) { if (n && fread(p, n, 1, f) != 1) exit(fprintf(stderr, "short\n")); }
static float rnd(uint64_t *s) { *s = *s * 6364136223846793005ull + 1442695040888963407ull; return (float)((*s >> 33) * (1. / 2147483648.)); }
typedef float V[3];
static void turn(V v, int a, int b, float t) { const float c = cosf(t), s = sinf(t), x = v[a], y = v[b]; v[a] = c * x - s * y; v[b] = s * x + c * y; }
static void *work(void *unused)
{
    float *const z = malloc(4 * W * H), (*const p)[3][3] = malloc(36 * (size_t)h.nt);
    int32_t *const who = malloc(4 * W * H);
    uint8_t *const seen = calloc(h.nt, 1);
    for (int j; (j = __sync_fetch_and_add(&next, 1)) < h.parts * h.samples;) {
        const int k = j / h.samples; const float *const a = part + 4 * k; uint64_t s = (uint64_t)h.seed << 40 ^ (uint64_t)j * 2654435761u;
        for (int i = 0; i < 4; i++) rnd(&s);
        const float az = (a[0] + (a[1] - a[0]) * rnd(&s)) * .017453293f, el = (a[2] + (a[3] - a[2]) * rnd(&s)) * .017453293f, d = h.near * powf(h.far / h.near, rnd(&s));
        const float eye[3] = { d * cosf(el) * sinf(az), d * sinf(el), d * cosf(el) * cosf(az) }, jx = rnd(&s), jy = rnd(&s);
        /* the axes of a picture that looks at the car's middle */
        float f[3] = { -eye[0], .5f - eye[1], -eye[2] }, l = sqrtf(f[0] * f[0] + f[1] * f[1] + f[2] * f[2]); for (int i = 0; i < 3; i++) f[i] /= l;
        float r[3] = { -f[2], 0, f[0] }; l = sqrtf(r[0] * r[0] + r[2] * r[2]); r[0] /= l, r[2] /= l;
        const float u[3] = { r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0] };
        float up[4], spin[4]; const float steer = (rnd(&s) - .5f) * 1.4f, wing = -.31f * rnd(&s), lamps = pz[3][3] * (rnd(&s) < .3f ? 0 : rnd(&s) < .5f ? 1 : rnd(&s));
        const float rise = (rnd(&s) - .3f) * .06f, nod = (rnd(&s) - .5f) * .06f;
        for (int i = 0; i < 4; i++) up[i] = (rnd(&s) - .5f) * .16f, spin[i] = rnd(&s) * 6.2831853f;
        memset(z, 0, 4 * W * H); memset(who, -1, 4 * W * H);
        for (int pass = 0; pass < 2; pass++) for (int i = 0; i < h.nt; i++) {
            if (((how[i] & 1) || (h.check && (how[i] & 4))) == pass) continue;                 /* first what hides, then the others against it, each on its own */
            if (h.check && list[(size_t)k * h.nt + i] == 0 && (how[i] & 2)) { if (pass) continue; }
            const int g = piece[i]; float q[3][3]; int behind = 0;
            for (int c = 0; c < 3; c++) {
                V v; memcpy(v, tri + 9 * (size_t)i + 3 * c, sizeof v);
                if (g >= 4 && g < 12) { const int n = g & 3; if (g >= 8) turn(v, 1, 2, spin[n]); if (n < 2) turn(v, 2, 0, steer); turn(v, 0, 1, pz[g][3]); v[1] += up[n]; }
                else if (g == 2 || g == 3) turn(v, 1, 2, g == 2 ? wing : lamps);
                if (g) for (int e = 0; e < 3; e++) v[e] += pz[g][e];
                if (g < 4) { turn(v, 1, 2, nod); v[1] += rise; }
                for (int e = 0; e < 3; e++) v[e] -= eye[e];
                const float w = v[0] * f[0] + v[1] * f[1] + v[2] * f[2]; if (w < .15f) { behind = 1; break; }
                q[c][0] = W / 2 + jx + h.K * (v[0] * r[0] + v[1] * r[1] + v[2] * r[2]) / w; q[c][1] = H / 2 + jy - h.K * (v[0] * u[0] + v[1] * u[1] + v[2] * u[2]) / w; q[c][2] = 1 / w;
            }
            if (behind) { if (how[i] & 2) seen[i] = 1; continue; }
            float ar = (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[2][0] - q[0][0]) * (q[1][1] - q[0][1]); if (ar == 0) continue;
            const float g1 = ar < 0 ? -1 : 1, zx = ((q[1][2] - q[0][2]) * (q[2][1] - q[0][1]) - (q[2][2] - q[0][2]) * (q[1][1] - q[0][1])) / ar, zy = ((q[2][2] - q[0][2]) * (q[1][0] - q[0][0]) - (q[1][2] - q[0][2]) * (q[2][0] - q[0][0])) / ar;
            const float lo = fminf(q[0][1], fminf(q[1][1], q[2][1])), hi = fmaxf(q[0][1], fmaxf(q[1][1], q[2][1]));
            const float left = fminf(q[0][0], fminf(q[1][0], q[2][0])), right = fmaxf(q[0][0], fmaxf(q[1][0], q[2][0]));
            if (lo < 0 || hi >= H || left < 0 || right >= W) { if ((how[i] & 2) && !h.check) seen[i] = 1; }
            if (hi < 0 || lo >= H) continue;
            const int y1 = hi >= H ? H - 1 : (int)hi;
            for (int y = lo < 0 ? 0 : (int)lo; y <= y1; y++) {
                float from = 0, to = W; const float Y = y + .5f;
                for (int c = 0; c < 3; c++) { const float *const A = q[c], *const B = q[(c + 1) % 3], ex = (B[0] - A[0]) * g1, ey = (B[1] - A[1]) * g1; if (ey == 0) { if (ex * (Y - A[1]) < 0) to = -1; continue; } const float x = A[0] + (Y - A[1]) * ex / ey; if (ey < 0) { if (x > from) from = x; } else if (x < to) to = x; }
                int x0 = (int)ceilf(from - .5f), x1 = (int)ceilf(to - .5f); if (x1 > W) x1 = W;
                float *const zz = z + y * W; int32_t *const ww = who + y * W; float v = q[0][2] + zx * (x0 + .5f - q[0][0]) + zy * (Y - q[0][1]);
                if (!pass) { for (int x = x0; x < x1; x++, v += zx) if (v > zz[x]) zz[x] = v, ww[x] = i; }
                else for (int x = x0; x < x1; x++, v += zx) if (v * 1.0005f >= zz[x]) { seen[i] = 1; y = H; break; }
            }
        }
        if (h.check) {
            int n = 0; for (int i = 0; i < W * H; i++) if (who[i] >= 0 && (how[who[i]] & 2) && !list[(size_t)k * h.nt + who[i]]) n++;
            pthread_mutex_t static m = PTHREAD_MUTEX_INITIALIZER; pthread_mutex_lock(&m); if (n > bad[2 * k]) bad[2 * k] = n; bad[2 * k + 1] += n > 0; pthread_mutex_unlock(&m);
        } else for (int i = 0; i < W * H; i++) if (who[i] >= 0) seen[who[i]] = 1;
        if (!h.check) for (int i = 0; i < h.nt; i++) if (seen[i]) out[(size_t)k * h.nt + i] = 1, seen[i] = 0;
    }
    return p ? unused : unused;
}
int main(int n, char **a)
{
    FILE *f = fopen(a[1], "rb"); get(&h, sizeof h, f); get(pz, sizeof pz, f);
    part = malloc(16 * h.parts); get(part, 16 * h.parts, f); tri = malloc(36 * (size_t)h.nt); get(tri, 36 * (size_t)h.nt, f);
    piece = malloc(4 * h.nt); get(piece, 4 * h.nt, f); how = malloc(h.nt); get(how, h.nt, f);
    const size_t all = (size_t)h.parts * h.nt; out = calloc(all, 1); bad = calloc(h.parts, 8);
    if (h.check) list = malloc(all), get(list, all, f);
    pthread_t t[64]; const int m = atoi(a[3]);
    for (int i = 0; i < m; i++) pthread_create(t + i, 0, work, 0);
    for (int i = 0; i < m; i++) pthread_join(t[i], 0);
    f = fopen(a[2], "wb"); if (h.check) fwrite(bad, 8, h.parts, f); else fwrite(out, all, 1, f);
    return n != 4 || fclose(f);
}
