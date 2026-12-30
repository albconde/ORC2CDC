/* The Firebird's converter left some triangles of its glass twice in the file: two layers there and one beside them,
   darker triangles on every window. Each once, with one reflection, in strips made again in the room of the old. */
#define GLASS_DONE 0xFFFF
struct glass { uint16_t c[3], used, near; };    /* near: those beside it, not in a strip yet */
static inline int glass_has(const struct glass *t, const uint16_t *id, uint32_t p)
{
    return id[t->c[0]] == p || id[t->c[1]] == p || id[t->c[2]] == p;
}
static inline int glass_next(const struct glass *t, const uint16_t *id, uint32_t i, uint32_t k)
{
    return i != k && glass_has(t + k, id, id[t[i].c[0]]) + glass_has(t + k, id, id[t[i].c[1]]) + glass_has(t + k, id, id[t[i].c[2]]) == 2;
}
/* The strip through the triangle i turned w corners, grown from both its ends: its vertices in s, its triangles marked. */
static uint32_t glass_strip(struct glass *t, uint32_t nt, const uint16_t *id, uint32_t i, uint32_t w, uint16_t mark, uint16_t *s)
{
    uint32_t n = 3, k, end;
    for (k = 0; k < 3; k++)
        s[k] = t[i].c[(w + k) % 3];
    t[i].used = mark;
    for (end = 0; end < 2; end++) {
        for (;; n++) {
            const uint32_t p = id[s[n - 2]], q = id[s[n - 1]];
            for (k = 0; k < nt && (t[k].used == 1 || t[k].used == mark || !glass_has(t + k, id, p) || !glass_has(t + k, id, q)); k++) ;
            if (k == nt)
                break;
            for (i = 0; id[t[k].c[i]] == p || id[t[k].c[i]] == q; i++) ;
            s[n] = t[k].c[i], t[k].used = mark;
        }
        for (k = 0; k < n / 2; k++) {
            const uint16_t x = s[k];
            s[k] = s[n - 1 - k], s[n - 1 - k] = x;
        }
    }
    return n;
}
/* e: the materials of one pane's strips, ne of them; their triangles afterwards, 0 or less if they are left as they were. */
static int glass_once(modelo_t *m, cex_t *e, uint32_t ne, uint32_t *normal)
{
    malla_t *a = m->mallas + e->malla;
    const uint32_t v0 = a->v0;
    uint32_t i, j, k, nv = 0, nt = 0, ns = 0, at = 0, c = 0, mark = 1;
    struct { vert_t v; uint32_t n; } *o;
    struct glass *t;
    uint16_t *id, *s, *from;
    for (i = 0; i < ne; i++, nv += a->n) {
        a = m->mallas + e[i].malla;
        if (a->v0 != v0 + nv || e[i].v0 != e->v0 + nv)
            return 0;
        if (a->n && m->verts[a->v0].c > c)
            c = m->verts[a->v0].c;
    }
    if (nv > 4096 || !(o = malloc(nv * (sizeof *o + sizeof *t + 12) + 8)))
        return 0;
    t = (struct glass *)(o + nv), id = (uint16_t *)(t + nv), s = id + nv, from = s + 4 * nv;
    for (i = 0; i < nv; i++) {
        o[i].v = m->verts[v0 + i], o[i].n = normal[e->v0 + i];
        for (k = 0; k < i && !uv_same(&o[k].v, &o[i].v); k++) ;
        id[i] = k;                                                              /* the first at that place */
    }
    for (i = 0; i < ne; i++)
        for (a = m->mallas + e[i].malla, j = a->v0 - v0, k = 0; k + 2 < a->n; k++, j++) {
            const uint32_t p = id[j], q = id[j + 1], r = id[j + 2];
            uint32_t d = 0;
            while (d < nt && !(glass_has(t + d, id, p) && glass_has(t + d, id, q) && glass_has(t + d, id, r)))
                d++;
            if (d == nt && p != q && q != r && p != r)
                t[nt++] = (struct glass){ { j, j + 1, j + 2 }, 0, 0 };
        }
    for (i = 0; i < nt; i++)
        for (k = 0; k < nt; k++)
            t[i].near += glass_next(t, id, i, k);
    for (;;) {                                                                  /* first those with the fewest beside them */
        uint32_t best = 0, most = 0, few = GLASS_DONE;
        for (i = nt, j = 0; j < nt && few > 1; j++)
            if (t[j].used != 1 && t[j].near < few)
                few = t[j].near, i = j;
        if (i == nt)
            break;
        for (j = 0; j < 3; j++)
            if ((k = glass_strip(t, nt, id, i, j, ++mark, s + at)) > most)
                most = k, best = j;
        from[ns++] = at;
        at += glass_strip(t, nt, id, i, best, 1, s + at);
        for (j = 0; j < nt; j++)
            if (t[j].used == 1 && t[j].near < GLASS_DONE)
                for (t[j].near = GLASS_DONE, k = 0; k < nt; k++)
                    t[k].near -= t[k].used != 1 && glass_next(t, id, j, k);
    }
    from[ns] = at;
    if (at + 2 * (ns > ne ? ns - ne : 0) > nv) {
        free(o);
        return -(int)(at + 2 * (ns > ne ? ns - ne : 0));
    }
    for (i = j = at = 0; i < ne; i++, at += a->n) {                             /* more strips than there were: some joined */
        float lo[3] = { 1e9f, 1e9f, 1e9f }, hi[3] = { -1e9f, -1e9f, -1e9f };
        a = m->mallas + e[i].malla;
        a->v0 = v0 + at, e[i].v0 = e->v0 + at, a->n = 0;
        for (; j < ns && (!a->n || ns - j >= ne - i); j++)
            for (k = a->n ? 0 : 2; k < from[j + 1] - from[j] + 2u; k++) {
                const uint32_t q = s[k > 1 ? from[j] + k - 2 : from[j] - 1 + k];
                vert_t *v = m->verts + a->v0 + a->n;
                *v = o[q].v, v->c = c, normal[e[i].v0 + a->n++] = o[q].n;
                lo[0] = fminf(lo[0], v->x), lo[1] = fminf(lo[1], v->y), lo[2] = fminf(lo[2], v->z);
                hi[0] = fmaxf(hi[0], v->x), hi[1] = fmaxf(hi[1], v->y), hi[2] = fmaxf(hi[2], v->z);
            }
        if (a->n) {
            const float x = hi[0] - lo[0], y = hi[1] - lo[1], z = hi[2] - lo[2];
            a->cx = lo[0] + x / 2, a->cy = lo[1] + y / 2, a->cz = lo[2] + z / 2, a->r = sqrtf(x * x + y * y + z * z) / 2;
        }
    }
    free(o);
    return (int)nt;
}
/* Every run of strips of one glass (texture, piece, tint and alpha) of the car's materials. */
static int glass_car(modelo_t *m, cex_t *e, uint32_t ne, uint32_t *normal)
{
    uint32_t i, j;
    int n = 0;
#define GLASS(k) (e[k].tipo == 2 && e[k].malla >= m->inicio[2] && e[k].malla < m->inicio[3] && m->mallas[e[k].malla].n)
#define PANE(k) (m->mallas + e[k].malla)
    for (i = 0; i < ne; i = j) {
        for (j = i + 1; GLASS(i) && j < ne && GLASS(j) && PANE(j)->tex == PANE(i)->tex && PANE(j)->nodo == PANE(i)->nodo && e[j].ranura == e[i].ranura &&
             e[j].fijo == e[i].fijo && !((m->verts[PANE(j)->v0].c ^ m->verts[PANE(i)->v0].c) >> 24); j++) ;
        if (GLASS(i))
            n += glass_once(m, e + i, j - i, normal);
    }
    return n;
}
