/* Some strips of the disc have no place on their texture (every u, v at 0) and show one flat colour: the PS2 disc has
   theirs in 32 bits and the converter takes them for another strip (src/tools/ps2/vif.py, tiras). They get it from
   UVPLACES.DAT; without that file, the lone triangles get what the strips around them give. */
#include <pthread.h>
#define UV_NEAR 64
struct uv_near { const vert_t *q; int8_t of[3]; int8_t shared; };       /* a triangle, and which of its corners is each of ours (-1: none) */
static inline int uv_same(const vert_t *a, const vert_t *b)
{
    return fabsf(a->x - b->x) < 0.003f && fabsf(a->y - b->y) < 0.003f && fabsf(a->z - b->z) < 0.003f;
}
static inline int uv_blank(const vert_t *v, uint32_t n)
{
    for (; n; n--, v++)
        if (v->u != 0 || v->v != 0)
            return 0;
    return 1;
}
/* UVPLACES.DAT, in the game's folder: those strips as the player's PS2 disc has them (tools/uv_places.py). */
struct uv_place { float x, y, z, u, v; };
struct uv_strip { const struct uv_place *p; int stage; uint32_t n; float lo[3], hi[3]; };
static struct uv_strip *uv_strips;
static uint32_t uv_nstrips;
static pthread_once_t uv_once = PTHREAD_ONCE_INIT;
static void uv_read(void)
{
    struct { char id[4]; uint32_t strips, places; } h;
    struct { int32_t stage; uint32_t n; } g;
    uint32_t i, j, n = 0;
    struct uv_place *p = 0;
    struct uv_strip *s = 0;
    FILE *f = fopen("UVPLACES.DAT", "rb");
    if (!f)
        return;
    if (fread(&h, sizeof h, 1, f) == 1 && !memcmp(h.id, "UVP1", 4) && h.strips < 1u << 16 && h.places < 1u << 20 &&
        (s = malloc(h.strips * sizeof *s + 1)) && (p = malloc(h.places * sizeof *p + 1))) {
        for (i = 0; i < h.strips && fread(&g, sizeof g, 1, f) == 1 && g.n > 2 && g.n <= h.places - n; n += g.n, i++)
            s[i].p = p + n, s[i].n = g.n, s[i].stage = g.stage;
        if (i == h.strips && n == h.places && fread(p, sizeof *p, n, f) == n)
            uv_strips = s, uv_nstrips = i;
    }
    fclose(f);
    if (!uv_nstrips) {
        free(p), free(s);
        return;
    }
    for (i = 0; i < uv_nstrips; i++)
        for (j = 0; j < s[i].n; j++) {
            const float c[3] = { s[i].p[j].x, s[i].p[j].y, s[i].p[j].z };
            int d;
            for (d = 0; d < 3; d++) {
                s[i].lo[d] = j ? fminf(s[i].lo[d], c[d] - 0.003f) : c[d] - 0.003f;
                s[i].hi[d] = j ? fmaxf(s[i].hi[d], c[d] + 0.003f) : c[d] + 0.003f;
            }
        }
}
/* The triangle t takes its place from the disc's; its first corners may have theirs from the triangles before, and the
   texture repeats: whole textures away is the same. */
static int uv_seek(vert_t *t, const struct uv_strip *s, const struct uv_strip *end, int first, int second)
{
    uint32_t q;
    int c, d;
    for (; s < end; s++) {
        const struct uv_place *w = s->p;
        if (t->x < s->lo[0] || t->x > s->hi[0] || t->y < s->lo[1] || t->y > s->hi[1] || t->z < s->lo[2] || t->z > s->hi[2])
            continue;
        for (q = 0; q + 2 < s->n; q++) {
            const struct uv_place *o[3];
            float su = 0, sv = 0;
            int used = 0, ok = 1;
            for (c = 0; c < 3 && ok; c++) {
                for (ok = d = 0; d < 3 && !ok; d++)
                    if (!(used >> d & 1) && fabsf(t[c].x - w[q + d].x) < 0.003f && fabsf(t[c].y - w[q + d].y) < 0.003f && fabsf(t[c].z - w[q + d].z) < 0.003f)
                        o[c] = w + q + d, used |= 1 << d, ok = 1;
            }
            if (!ok)
                continue;
            for (c = 0; c < 2; c++) {
                if (!(c ? second : first))
                    continue;
                const float u = t[c].u - o[c]->u, x = t[c].v - o[c]->v;
                if (c && first)
                    ok = ok && fabsf(u - su) < 0.02f && fabsf(x - sv) < 0.02f;
                else
                    su = roundf(u), sv = roundf(x), ok = fabsf(u - su) < 0.02f && fabsf(x - sv) < 0.02f;
            }
            if (!ok)
                continue;
            if (!first)
                t[0].u = o[0]->u + su, t[0].v = o[0]->v + sv;
            if (!second)
                t[1].u = o[1]->u + su, t[1].v = o[1]->v + sv;
            t[2].u = o[2]->u + su, t[2].v = o[2]->v + sv;
            return 1;
        }
    }
    return 0;
}
/* (the strips of one stage go together in the file) */
static int uv_give(const malla_t *m, vert_t *v, uint32_t nm, uint32_t nv, int stage)
{
    const struct uv_strip *s, *end;
    uint32_t k, i;
    int done = 0;
    for (s = uv_strips, end = s + uv_nstrips; s < end && s->stage != stage; s++)
        ;
    while (end > s && end[-1].stage != stage)
        end--;
    for (k = 0; k < nm && s < end; k++) {
        vert_t *a = v + m[k].v0;
        int before = 0, last = 0;
        if (m[k].n < 3 || m[k].tex < 0 || m[k].v0 + m[k].n > nv || !uv_blank(a, m[k].n))
            continue;
        for (i = 0; i + 2 < m[k].n; i++) {
            const int got = uv_seek(a + i, s, end, before || last, last);
            before = last, last = got, done += got;
        }
    }
    return done;
}
/* where c falls on the texture if the triangle a, b, r went on */
static void uv_beyond(const vert_t *a, const vert_t *b, const vert_t *r, const vert_t *c, float o[2])
{
    const float e[3] = { b->x - a->x, b->y - a->y, b->z - a->z }, f[3] = { r->x - a->x, r->y - a->y, r->z - a->z };
    const float d[3] = { c->x - a->x, c->y - a->y, c->z - a->z };
    const float ee = e[0] * e[0] + e[1] * e[1] + e[2] * e[2], ff = f[0] * f[0] + f[1] * f[1] + f[2] * f[2];
    const float ef = e[0] * f[0] + e[1] * f[1] + e[2] * f[2], q = ee * ff - ef * ef;
    const float de = d[0] * e[0] + d[1] * e[1] + d[2] * e[2], df = d[0] * f[0] + d[1] * f[1] + d[2] * f[2];
    const float s = q > 1e-9f ? (de * ff - df * ef) / q : 0, t = q > 1e-9f ? (df * ee - de * ef) / q : 0;
    o[0] = a->u + s * (b->u - a->u) + t * (r->u - a->u), o[1] = a->v + s * (b->v - a->v) + t * (r->v - a->v);
}
/* 0: no strip of its texture shares an edge with it; 1: two do and agree; 2, 3: one does, and the third corner is another strip's or guessed */
static int uv_find(const malla_t *m, const vert_t *v, uint32_t from, uint32_t to, uint32_t k, float uv[3][2])
{
    const vert_t *a = v + m[k].v0;
    struct uv_near nb[UV_NEAR];
    int n = 0, b = -1, i, c, d;
    float longest = 0, e[2], best = 0.25f;
    uint32_t j, t;
    for (j = from; j < to; j++) {
        const float dx = m[j].cx - m[k].cx, dy = m[j].cy - m[k].cy, dz = m[j].cz - m[k].cz, r = m[j].r + m[k].r + 0.1f;
        const vert_t *q = v + m[j].v0;
        if (dx * dx + dy * dy + dz * dz > r * r || m[j].tex != m[k].tex || m[j].n < 3 || j == k || uv_blank(q, m[j].n))
            continue;
        for (t = 0; t + 2 < m[j].n && n < UV_NEAR; t++, q++) {
            struct uv_near x = { q, { -1, -1, -1 }, 0 };
            for (c = 0; c < 3; c++)
                for (d = 0; d < 3 && x.of[c] < 0; d++)
                    if (uv_same(a + c, q + d))
                        x.of[c] = (int8_t)d, x.shared++;
            if (x.shared)
                nb[n++] = x;
        }
    }
    for (i = 0; i < n; i++)
        if (nb[i].shared == 2) {
            const vert_t *p = a + (nb[i].of[0] < 0), *s = a + (nb[i].of[2] < 0 ? 1 : 2);
            const float x = p->x - s->x, y = p->y - s->y, z = p->z - s->z, l = x * x + y * y + z * z;
            if (l > longest)
                longest = l, b = i;
        }
    if (b < 0)
        return 0;
    c = nb[b].of[0] < 0 ? 0 : nb[b].of[1] < 0 ? 1 : 2;
    const int p = (c + 1) % 3, s = (c + 2) % 3;
    const vert_t *q = nb[b].q, *qp = q + nb[b].of[p], *qs = q + nb[b].of[s];
    uv[p][0] = qp->u, uv[p][1] = qp->v, uv[s][0] = qs->u, uv[s][1] = qs->v;
    for (i = 0; i < n; i++)
        if (i != b && nb[i].shared == 2 && nb[i].of[c] >= 0) {
            const int o = nb[i].of[p] >= 0 ? p : s;
            const vert_t *w = nb[i].q + nb[i].of[o], *z = nb[i].q + nb[i].of[c];
            const float su = uv[o][0] - w->u, sv = uv[o][1] - w->v;     /* (whole textures away) */
            if (fabsf(su - roundf(su)) < 0.02f && fabsf(sv - roundf(sv)) < 0.02f) {
                uv[c][0] = z->u + su, uv[c][1] = z->v + sv;
                return 1;
            }
        }
    uv_beyond(qp, qs, q + (3 - nb[b].of[p] - nb[b].of[s]), a + c, e);
    uv[c][0] = e[0], uv[c][1] = e[1];
    for (i = 0; i < n; i++)
        if (nb[i].of[c] >= 0) {
            const vert_t *z = nb[i].q + nb[i].of[c];
            const float x = z->u + roundf(e[0] - z->u), y = z->v + roundf(e[1] - z->v), off = fabsf(x - e[0]) + fabsf(y - e[1]);
            if (off < best)
                best = off, uv[c][0] = x, uv[c][1] = y;
        }
    return best < 0.25f ? 2 : 3;
}
/* the strips of one texture go together in the file */
static int uv_fix(malla_t *m, vert_t *v, uint32_t nm, uint32_t nv)
{
    uint32_t k, from = 0, to = 0;
    int done = 0, i;
    for (k = 0; k < nm; k++) {
        float uv[3][2];
        vert_t *a = v + m[k].v0;
        if (m[k].n != 3 || m[k].tex < 0 || m[k].v0 + 3 > nv || !uv_blank(a, 3))
            continue;
        if (k >= to) {
            for (from = k; from && m[from - 1].tex == m[k].tex; from--)
                ;
            for (to = k + 1; to < nm && m[to].tex == m[k].tex; to++)
                ;
        }
        if (!uv_find(m, v, from, to, k, uv))
            continue;
        for (i = 0; i < 3; i++)
            a[i].u = uv[i][0], a[i].v = uv[i][1];
        done++;
    }
    return done;
}
static int uv_mend(const char *file, malla_t *m, vert_t *v, uint32_t nm, uint32_t nv)
{
    pthread_once(&uv_once, uv_read);
    return uv_nstrips ? uv_give(m, v, nm, nv, strncmp(file, "SEG", 3) ? -1 : atoi(file + 3)) : uv_fix(m, v, nm, nv);
}
