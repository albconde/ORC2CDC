/* The car of a race with the PS2's disc: the whole one, COCHExx.DAT, and in the same model the light one, COCHExxL.DAT, made for the
   Dreamcast's memory: it lost pieces and came out uneven, so it is only drawn while the core has more than it can do. */
extern double pnd_vr2_core_ms(void); extern volatile uint32_t pnd_vblanks;
static int pair_off;                                            /* the one of the two that is not drawn now: its mark, 0 without a pair */
#define PAIR_MOST 13.0f                                         /* ms of the core */
#define PAIR_LEAST 12.0f
#define PAIR_STAY 240                                           /* frames with the light one, at least: a car that keeps changing shows */
static uint32_t pair_swaps;
struct pair_part { const uint8_t *b, *w; uint32_t h[13], c[6], end; const tex_t *t; const malla_t *m; const cex_t *e; };
static int pair_part(struct pair_part *p, const uint8_t *b, uint32_t sz)
{
    uint32_t k;
    if (!b || sz < 1000 || memcmp(b, "ORD7", 4)) return 0;
    p->b = b; memcpy(p->h, b + 4, sizeof p->h); p->t = (const tex_t *)(b + 56); p->m = (const malla_t *)(p->t + p->h[4]); p->w = (const uint8_t *)(p->m + p->h[0]) + p->h[1] * sizeof(vert_t);
    if (p->h[3] != 1 || p->h[10] || p->h[11] || p->h[12] || p->h[9] != p->h[0] || (p->end = (uint32_t)(p->w - b) + 4 * p->h[2]) > sz || memcmp(p->w, "CEX2", 4)) return 0;
    memcpy(p->c, p->w, sizeof p->c); p->e = (const cex_t *)(p->w + 24 + 32 * p->c[2]); p->end = (p->end + 31) & ~31u;
    for (k = 0; k < p->h[4]; k++) if (p->end + p->t[k].off + p->t[k].tam > sz) return 0;
    return p->c[1] == 8 && 6 + 8 * p->c[2] + 5 * p->c[3] + p->c[4] + 2 * p->c[5] <= p->h[2];
}
/* the file name (the whole car) and the light one of the same car, as one file; the whole one alone if they do not fit each other */
static uint8_t *pair_read(const char *name, uint8_t *buf, uint32_t cap, uint32_t *sz)
{
    static const uint8_t zero[32]; struct pair_part A, B; char other[16]; uint32_t sb = 0, i, k, l, n, *map = NULL, off, h[13], c[6], same[256]; uint8_t *a, *b = NULL, *o = NULL, *q;
    if (!(a = gd_carga(name, sz))) return NULL;
    if (!pair_part(&A, a, *sz)) goto alone;
    snprintf(other, sizeof other, "%.7sL.DAT", name); b = gd_carga(other, &sb);
    if (!pair_part(&B, b, sb) || A.c[2] != B.c[2] || memcmp(A.w + 24, B.w + 24, 32 * A.c[2]) || B.h[4] > 256) goto alone;
    look_take(0, A.m + A.h[0], A.h[1], 0); look_take(1, B.m + B.h[0], B.h[1], A.h[1]);
    if (B.h[0] == 1493 && B.h[1] == 8766) for (i = 0; i < B.h[0]; i++) if (B.m[i].tex == 11 && B.m[i].nodo == 0) {      /* the light F430: its roof's lining came out through the paint */
        vert_t *const v = (vert_t *)(B.m + B.h[0]) + B.m[i].v0; for (k = 0; k < (uint32_t)B.m[i].n; k++) if (v[k].y > 1.14f) v[k].y -= 0.02f;
    }
    memcpy(h, A.h, sizeof h); memcpy(c, A.c, sizeof c);
    for (i = 0; i < 6; i++) c[i] += i > 2 ? B.c[i] : 0;
    for (i = 0; i < 2; i++) h[i] += B.h[i];
    for (i = 0; i < 5; i++) h[5 + i] += B.h[5 + i];
    h[2] += 5 * B.c[3] + B.c[4] + 2 * B.c[5];
    for (i = 0; i < B.h[4]; i++) {                              /* a texture both have, once */
        for (k = 0; k < A.h[4] && (memcmp(A.t + k, B.t + i, 16) || A.t[k].tam != B.t[i].tam || memcmp(a + A.end + A.t[k].off, b + B.end + B.t[i].off, B.t[i].tam)); k++) ;
        same[i] = k < A.h[4] ? k : h[4]++;
    }
    for (off = 0, i = 0; i < A.h[4]; i++) off = A.t[i].off + A.t[i].tam > off ? A.t[i].off + A.t[i].tam : off;
    off = (off + 31) & ~31u; n = 56 + h[4] * sizeof(tex_t) + h[0] * sizeof(malla_t) + h[1] * sizeof(vert_t) + 4 * h[2]; n = ((n + 31) & ~31u) + off;
    for (i = 0; i < B.h[4]; i++) if (same[i] >= A.h[4]) n += (B.t[i].tam + 31) & ~31u;
    if ((buf && n > cap) || !(o = buf ? buf : memalign(32, n)) || !(map = malloc((A.h[0] + B.h[0]) * sizeof *map))) { if (o != buf) free(o); goto alone; }
#define PUT(p_, n_) do { const uint32_t z_ = (uint32_t)(n_); memcpy(q, p_, z_); q += z_; } while (0)
    q = o; PUT("ORD7", 4); PUT(h, sizeof h); PUT(A.t, A.h[4] * sizeof(tex_t));
    for (i = 0; i < B.h[4]; i++) if (same[i] >= A.h[4]) { tex_t t = B.t[i]; t.off = off; off += (t.tam + 31) & ~31u; PUT(&t, sizeof t); }
    for (l = 0, n = 0; l < 4; l++) for (k = 0; k < 2; k++) {
        const struct pair_part *const p = k ? &B : &A;
        for (i = p->h[5 + l]; i < p->h[6 + l]; i++) {
            malla_t t = p->m[i]; map[(k ? A.h[0] : 0) + i] = n++;
            t.nodo = (t.nodo < 0 ? 0 : t.nodo) | (k ? NODO_LIGERO : NODO_ENTERO); if (k) { t.v0 += A.h[1]; if (t.tex >= 0) t.tex = (int32_t)same[t.tex]; }
            PUT(&t, sizeof t);
        }
    }
    PUT(A.m + A.h[0], A.h[1] * sizeof(vert_t)); PUT(B.m + B.h[0], B.h[1] * sizeof(vert_t));
    PUT(c, sizeof c); PUT(A.w + 24, 32 * A.c[2]);
    for (k = 0; k < 2; k++) for (i = 0; i < (k ? B : A).c[3]; i++) { cex_t e = (k ? B : A).e[i]; e.malla = map[(k ? A.h[0] : 0) + e.malla]; e.v0 += k ? A.c[4] : 0; PUT(&e, sizeof e); }
    PUT(A.e + A.c[3], 4 * A.c[4]); PUT(B.e + B.c[3], 4 * B.c[4]);
    for (k = 0; k < 2; k++) for (i = 0; i < (k ? B : A).c[5]; i++) {
        uint32_t g[2]; memcpy(g, (const uint32_t *)((k ? B : A).e + (k ? B : A).c[3]) + (k ? B : A).c[4] + 2 * i, sizeof g); g[0] = map[(k ? A.h[0] : 0) + g[0]]; PUT(g, sizeof g);
    }
    i = 6 + 8 * A.c[2] + 5 * A.c[3] + A.c[4] + 2 * A.c[5]; PUT(A.w + 4 * i, 4 * (A.h[2] - i));
    PUT(zero, -(q - o) & 31); { uint8_t *const at = q; const tex_t *const t = (const tex_t *)(o + 56);
        for (i = 0; i < A.h[4]; i++) memcpy(at + t[i].off, a + A.end + A.t[i].off, t[i].tam);
        for (i = 0; i < B.h[4]; i++) if (same[i] >= A.h[4]) memcpy(at + t[same[i]].off, b + B.end + B.t[i].off, B.t[i].tam);
        *sz = (uint32_t)(at - o) + off; }
#undef PUT
    dbglog(DBG_INFO, "PAIR: %s and its light one: %u + %u strips, %u textures more, %uK\n", name, (unsigned)A.h[0], (unsigned)B.h[0], (unsigned)(h[4] - A.h[4]), (unsigned)(*sz >> 10));
    pair_off = NODO_LIGERO; free(map); free(a); free(b); return o;
alone:
    look_forget(); dbglog(DBG_INFO, "PAIR: %s alone\n", name); free(map); free(b);
    if (buf) { if (*sz > cap) { free(a); return NULL; } memcpy(buf, a, *sz); free(a); return buf; }
    return a;
}
/* each frame of a race, from its GO to its goal: the light one when the core's time runs short or frames come late, the whole one again when it would
   fit too; before and after, where the car is looked at, the whole one */
static void pair_step(int race)
{
    static float mean, late; static int held; static uint32_t shown; const int light = pair_off == NODO_ENTERO;
    if (!pair_off) return;
    mean = race ? mean + ((float)pnd_vr2_core_ms() - mean) * 0.02f : 0; late = race ? late + ((float)(pnd_vblanks - shown > 1) - late) * 0.05f : 0; shown = pnd_vblanks; held++;
    if (race ? light ? held > PAIR_STAY && mean < PAIR_LEAST && late < 0.02f : mean > PAIR_MOST || late > 0.09f : light) { pair_off ^= NODO_ENTERO | NODO_LIGERO; env_whole = 1; held = 0; pair_swaps++; }
}
