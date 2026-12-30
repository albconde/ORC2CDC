/* What the player's car reflects, as on the PS2 (SLES-53998, 0x103dc8 to 0x104a78): what surrounds it, drawn from above it in
   faces of 64 x 64 with the simplified stage of the player's own disc (XENVnn), made a round picture of 128 x 128. The core
   does not draw into a texture, so the processor does: a face each frame, in the world's axes, with the sky drawn once. */
#include <arm_neon.h>
#define ENV_BODY 0.15f
#define ENV_L 64
#define ENV_M 128
#define ENV_MIPS (0x2AB0 / 2)
#define ENV_BUFS 4                                              /* the core may still be drawing with the last ones */
struct env_node { float c[3], r; uint32_t at; int32_t n; };     /* n < 0: the sky's strips */
struct env_strip { float c[3], r; uint32_t v0; uint16_t n; int16_t t; };
struct env_vert { float p[3]; int16_t u, v; uint32_t c; };
struct env_file { char id[4]; uint32_t ntex, nodes, strips, verts, zero[3]; };
static struct env_stage { uint8_t *d; uint32_t ntex, nn, ns, nv; const uint16_t *tx; const struct env_node *node; const struct env_strip *s; const struct env_vert *v; } env_st[2];
static uint16_t env_face[5][ENV_L * ENV_L], env_sky[5][ENV_L * ENV_L], env_z[ENV_L * ENV_L];
static uint16_t env_mem[ENV_MIPS + ENV_M * ENV_M] __attribute__((aligned(32)));      /* the smaller ones go first: seen small without them, the core is slow */
static uint16_t env_from[ENV_M * ENV_M];                        /* each texel's place in the faces */
static pvr_ptr_t env_tv[ENV_BUFS]; static pvr_poly_hdr_t env_cab[ENV_BUFS][2][REFL_MAX] __attribute__((aligned(32)));
static const uint8_t *env_data; static int env_fd = -1, env_turn, env_buf, env_whole, env_skies, env_ready, env_cabs;   /* env_skies: a bit for each face's */
static float (*env_uv0)[2]; static uint32_t env_uvn, *env_esp; 
static uint32_t env_us, env_us_v, env_us_n, env_few;
static int env_rest;                                             /* what waits while the game has no time to spare: 1 the surroundings, 2 the car, 4 the picture. (All of the car at once, or its pieces do not match) */
/* right, up and ahead of each face in the world: +x, -x, +z, -z, up */
static const float ENV_B[5][3][3] = { { { 0, 0, -1 }, { 0, 1, 0 }, { 1, 0, 0 } }, { { 0, 0, 1 }, { 0, 1, 0 }, { -1, 0, 0 } }, { { 1, 0, 0 }, { 0, 1, 0 }, { 0, 0, 1 } },
                                      { { -1, 0, 0 }, { 0, 1, 0 }, { 0, 0, -1 } }, { { 1, 0, 0 }, { 0, 0, -1 }, { 0, 1, 0 } } };
static int env_good(const uint8_t *d, uint32_t bytes, struct env_stage *e)
{
    const struct env_file *h = (const void *)d; uint32_t i;
    if (bytes < sizeof *h || memcmp(h->id, "ENV1", 4) || h->ntex > 256 || h->nodes > 1 << 14 || h->strips > 1 << 16 || h->verts > 1 << 17 ||
        bytes != sizeof *h + 512 * h->ntex + h->nodes * sizeof(struct env_node) + h->strips * sizeof(struct env_strip) + h->verts * sizeof(struct env_vert)) return 0;
    e->ntex = h->ntex; e->nn = h->nodes; e->ns = h->strips; e->nv = h->verts;
    e->tx = (const void *)(h + 1); e->node = (const void *)(e->tx + 256 * h->ntex); e->s = (const void *)(e->node + h->nodes); e->v = (const void *)(e->s + h->strips);
    for (i = 0; i < e->nn; i++) { const uint32_t n = (uint32_t)abs(e->node[i].n); if (e->node[i].at > e->ns || n > e->ns - e->node[i].at) return 0; }
    for (i = 0; i < e->ns; i++) if (e->s[i].v0 > e->nv || e->s[i].n > e->nv - e->s[i].v0 || e->s[i].n > 1024 || e->s[i].t >= (int)e->ntex) return 0;
    return 1;
}
static int env_item(int seg, uint32_t *bytes, off_t *at);
/* the stage of that file (-1: none) for now (0) or for after this one (1) */
static void env_read(int seg, int which)
{
    struct env_stage *const e = env_st + which; uint32_t bytes; off_t at; int fd; uint8_t *d = e->d;
    e->d = NULL; __sync_synchronize(); free(d); e->nn = 0;
    if (!which) env_ready = 0, env_skies = 0;
    if (seg < 0 || (fd = env_item(seg, &bytes, &at)) < 0 || bytes > 1 << 21 || !(d = memalign(32, bytes))) return;
    if (pread(fd, d, bytes, at) != (ssize_t)bytes || !env_good(d, bytes, e)) { free(d); dbglog(DBG_INFO, "REFLECTION: %d not good\n", seg); return; }
    __sync_synchronize(); e->d = d;
}
static void env_next(void)
{
    uint8_t *const d = env_st[0].d;
    env_st[0] = env_st[1]; memset(env_st + 1, 0, sizeof env_st[1]); free(d); env_skies = 0;      /* (its sky, a face each frame) */
}
typedef struct { float x, y, iz, u, v; uint32_t c; } env_p;
static inline float env_min(float a, float b) { return a < b ? a : b; }
static inline float env_max(float a, float b) { return a > b ? a : b; }
static void env_tri(uint16_t *f, const env_p *a, const env_p *b, const env_p *c, const uint16_t *tex, int sky)
{
    const float x0 = env_min(a->x, env_min(b->x, c->x)), x1 = env_max(a->x, env_max(b->x, c->x)), y0 = env_min(a->y, env_min(b->y, c->y)), y1 = env_max(a->y, env_max(b->y, c->y));
    float ar, ia, wbx, wby, wcx, wcy, zb, zc, ub, uc, vb, vc; int ix0, ix1, iy0, iy1, x, y, r, g, bl;
    if (x1 < 0.5f || y1 < 0.5f || x0 > ENV_L - 0.5f || y0 > ENV_L - 0.5f) return;
    ix0 = (int)env_max(x0 + 0.49999f, 0); ix1 = (int)env_min(x1 - 0.5f, ENV_L - 1); iy0 = (int)env_max(y0 + 0.49999f, 0); iy1 = (int)env_min(y1 - 0.5f, ENV_L - 1);
    ar = (b->x - a->x) * (c->y - a->y) - (c->x - a->x) * (b->y - a->y);
    if (ix0 > ix1 || iy0 > iy1 || fabsf(ar) < 0.05f) return;
    ia = 1 / ar; wbx = (c->y - a->y) * ia; wby = -(c->x - a->x) * ia; wcx = -(b->y - a->y) * ia; wcy = (b->x - a->x) * ia;
    zb = b->iz - a->iz; zc = c->iz - a->iz; ub = b->u - a->u; uc = c->u - a->u; vb = b->v - a->v; vc = c->v - a->v;
    r = (int)((a->c >> 16 & 255) + (b->c >> 16 & 255) + (c->c >> 16 & 255)); g = (int)((a->c >> 8 & 255) + (b->c >> 8 & 255) + (c->c >> 8 & 255)); bl = (int)((a->c & 255) + (b->c & 255) + (c->c & 255));
    for (y = iy0; y <= iy1; y++) {
        const float dy = y + 0.5f - a->y, dx = ix0 + 0.5f - a->x; float wb = dx * wbx + dy * wby, wc = dx * wcx + dy * wcy;
        uint16_t *o = f + y * ENV_L, *z = env_z + y * ENV_L;
        for (x = ix0; x <= ix1 && (wb < 0 || wc < 0 || wb + wc > 1); x++) { wb += wbx; wc += wcx; }
        for (; x <= ix1; x++, wb += wbx, wc += wcx) {
            uint32_t q, t;
            if (wb < 0 || wc < 0 || wb + wc > 1) break;
            q = (uint32_t)((a->iz + wb * zb + wc * zc) * 32767.0f) + 2; if (q > 65535) q = 65535;
            if (!sky && q <= z[x]) continue;
            t = 0xFFFF;
            if (tex) { t = tex[((int)(a->v + wb * vb + wc * vc) >> 4 & 15) * 16 + ((int)(a->u + wb * ub + wc * uc) >> 4 & 15)]; if (!(t >> 15)) continue; }
            o[x] = (uint16_t)(0x8000 | (t >> 10 & 31) * r / 765 << 10 | (t >> 5 & 31) * g / 765 << 5 | (t & 31) * bl / 765);
            if (!sky) z[x] = (uint16_t)q;
        }
    }
}
/* o, M: the eye and the face's axes in the stage's own place */
static void env_draw(uint16_t *f, const struct env_stage *e, const struct env_strip *s, const float *o, float (*M)[3], int sky)
{
    static env_p P[1024]; static float C[1024][3]; static uint8_t oc[1024]; const float near = 0.4f, h = ENV_L / 2;
    const struct env_vert *v = e->v + s->v0; const uint16_t *tex = s->t < 0 ? NULL : e->tx + 256 * s->t; uint32_t i, k, n = s->n, all = 31;
    for (i = 0; i < n; i++) {
        const float x = v[i].p[0] - o[0], y = v[i].p[1] - o[1], z = v[i].p[2] - o[2];
        const float a = x * M[0][0] + y * M[0][1] + z * M[0][2], b = x * M[1][0] + y * M[1][1] + z * M[1][2], c = x * M[2][0] + y * M[2][1] + z * M[2][2];
        const uint8_t t = (uint8_t)((c < near) | (a > c) << 1 | (a < -c) << 2 | (b > c) << 3 | (b < -c) << 4);
        oc[i] = t; all &= t; C[i][0] = a; C[i][1] = b; C[i][2] = c;
    }
    if (all || n < 3) return;
    for (i = 0; i < n; i++) {
        P[i].u = v[i].u; P[i].v = v[i].v; P[i].c = v[i].c;
        if (!(oc[i] & 1)) { const float w = 1 / C[i][2]; P[i].x = h + C[i][0] * w * h; P[i].y = h - C[i][1] * w * h; P[i].iz = w; }
    }
    for (i = 0; i + 2 < n; i++) {
        env_p q[4]; uint32_t m = 0;
        if (oc[i] & oc[i + 1] & oc[i + 2]) continue;
        if (!((oc[i] | oc[i + 1] | oc[i + 2]) & 1)) { env_tri(f, P + i, P + i + 1, P + i + 2, tex, sky); continue; }
        for (k = 0; k < 3; k++) {
            const uint32_t a = i + k, b = i + (k + 1) % 3; const float za = C[a][2], zb = C[b][2];
            if (za >= near) q[m++] = P[a];
            if ((za >= near) != (zb >= near)) {
                const float t = (near - za) / (zb - za), w = 1 / near; env_p r = P[a];
                r.x = h + (C[a][0] + t * (C[b][0] - C[a][0])) * w * h; r.y = h - (C[a][1] + t * (C[b][1] - C[a][1])) * w * h; r.iz = w;
                r.u += t * (P[b].u - P[a].u); r.v += t * (P[b].v - P[a].v); q[m++] = r;
            }
        }
        for (k = 1; k + 1 < m; k++) env_tri(f, q, q + k, q + k + 1, tex, sky);
    }
}
static void env_axes(int k, const float *frame, float (*M)[3])
{
    const float c = cosf(frame[3]), s = sinf(frame[3]); int j;
    for (j = 0; j < 3; j++) { const float *d = ENV_B[k][j]; M[j][0] = c * d[0] - s * d[2]; M[j][1] = d[1]; M[j][2] = s * d[0] + c * d[2]; }
}
static void env_things(uint16_t *f, int k, const struct env_stage *e, const float *frame, const float *eye)
{
    const float c = cosf(frame[3]), s = sinf(frame[3]), x = eye[0] - frame[0], z = eye[2] - frame[2]; const float p[3] = { c * x - s * z, eye[1] - frame[1], s * x + c * z };
    float M[3][3]; uint32_t i, j;
    env_axes(k, frame, M);
#define ENV_OUT(q, least) ({ const float x_ = (q)->c[0] - p[0], y_ = (q)->c[1] - p[1], z_ = (q)->c[2] - p[2], r_ = (q)->r * 1.4143f, c_ = x_ * M[2][0] + y_ * M[2][1] + z_ * M[2][2]; \
        c_ + (q)->r < 0.4f || (q)->r * 32 < c_ * (least) || fabsf(x_ * M[0][0] + y_ * M[0][1] + z_ * M[0][2]) - c_ > r_ || fabsf(x_ * M[1][0] + y_ * M[1][1] + z_ * M[1][2]) - c_ > r_; })
    for (i = 0; i < e->nn; i++) {
        const struct env_node *const n = e->node + i;
        if (n->n < 0 || ENV_OUT(n, 1.0f)) continue;
        for (j = 0; j < (uint32_t)n->n; j++) if (!ENV_OUT(e->s + n->at + j, 1.0f)) env_draw(f, e, e->s + n->at + j, p, M, 0);
    }
}
static void env_sky_of(const struct env_stage *e, const float *frame, int k)
{
    static const float at[3]; float M[3][3]; uint32_t i, j; int x;
    env_axes(k, frame, M); for (x = 0; x < ENV_L * ENV_L; x++) env_sky[k][x] = 0xC210;
    for (i = 0; i < e->nn; i++) if (e->node[i].n < 0) for (j = 0; j < (uint32_t)-e->node[i].n; j++) env_draw(env_sky[k], e, e->s + e->node[i].at + j, at, M, 1);
}
static void env_table(void)
{
    int x, y, j, k, b;
    for (y = 0; y < ENV_M; y++) for (x = 0; x < ENV_M; x++) {
        const float a = 1 - (x + 0.5f) / (ENV_M / 2), c = 1 - (y + 0.5f) / (ENV_M / 2), q = a * a + c * c, d[3] = { 2 * a / (1 + q), (1 - q) / (1 + q), 2 * c / (1 + q) };
        float w = 0, u = 0, v = 0; uint32_t t = 0; int iu, iv;
        k = d[1] >= fabsf(d[0]) && d[1] >= fabsf(d[2]) ? 4 : fabsf(d[0]) >= fabsf(d[2]) ? (d[0] > 0 ? 0 : 1) : d[2] > 0 ? 2 : 3;
        for (j = 0; j < 3; j++) { w += d[j] * ENV_B[k][2][j]; u += d[j] * ENV_B[k][0][j]; v += d[j] * ENV_B[k][1][j]; }
        iu = (int)((u / w + 1) * (ENV_L / 2)); iv = (int)((1 - v / w) * (ENV_L / 2));
        iu = iu < 0 ? 0 : iu > ENV_L - 1 ? ENV_L - 1 : iu; iv = iv < 0 ? 0 : iv > ENV_L - 1 ? ENV_L - 1 : iv;
        for (b = 0; b < 7; b++) t |= (uint32_t)(x >> b & 1) << (2 * b + 1) | (uint32_t)(y >> b & 1) << 2 * b;
        env_from[t] = (uint16_t)(k * ENV_L * ENV_L + iv * ENV_L + iu);
    }
}
/* a car has just been read: the places its paint has in the round picture are its file's */
static void env_car(void)
{
    uint32_t k, i, n = 0;
    env_cabs = 0; env_on = 0; free(env_esp); env_esp = env_fd >= 0 && cex_n ? malloc(cex_n * sizeof *env_esp) : NULL;
    if (env_esp) for (k = 0; k < cex_n; k++) { const malla_t *m = coche.mallas + cex_m[k].malla; env_esp[k] = m->n ? coche.verts[m->v0].c : 0xFFFFFFFFu; }   /* (refl_esp is read again before the race, from vertices already painted) */
    free(env_uv0); env_uv0 = NULL; env_uvn = 0;
    for (k = 0; k < cex_n; k++) if (cex_m[k].tipo == 2 && cex_m[k].ranura >= 0) n += cex_n0[cex_m[k].malla];
    if (!n || !(env_uv0 = malloc(n * sizeof *env_uv0))) return;
    for (k = 0; k < cex_n; k++) if (cex_m[k].tipo == 2 && cex_m[k].ranura >= 0) {
        const vert_t *v = coche.verts + coche.mallas[cex_m[k].malla].v0;
        for (i = 0; i < cex_n0[cex_m[k].malla]; i++, env_uvn++) { env_uv0[env_uvn][0] = v[i].u - 0.5f; env_uv0[env_uvn][1] = v[i].v - 0.5f; }
    }
}
static int env_vram(void)
{
    int b, f, i;
    if (!env_tv[0]) {
        for (b = 0; b < ENV_BUFS; b++) if (!(env_tv[b] = pvr_mem_malloc(sizeof env_mem))) { while (b--) { pvr_mem_free(env_tv[b]); env_tv[b] = NULL; } return 0; }
        env_table(); env_cabs = 0;
    }
    if (env_cabs) return 1;
    for (b = 0; b < ENV_BUFS; b++) for (i = 0; i < refl_ntex; i++) for (f = 0; f < 2; f++) {
        pvr_poly_cxt_t cx;
        pvr_poly_cxt_txr(&cx, LISTA[coche.texs[refl_tex[i]].lista], PVR_TXRFMT_ARGB1555 | PVR_TXRFMT_TWIDDLED, ENV_M, ENV_M, env_tv[b], PVR_FILTER_BILINEAR);
        cx.gen.fog_type = f ? PVR_FOG_DISABLE : PVR_FOG_TABLE; cx.gen.culling = PVR_CULLING_NONE;
        cx.txr.env = PVR_TXRENV_MODULATE; cx.gen.specular = PVR_SPECULAR_ENABLE;
        if (coche.texs[refl_tex[i]].lista == 2) { cx.gen.alpha = PVR_ALPHA_ENABLE; cx.txr.env = PVR_TXRENV_MODULATEALPHA; }   /* (as compila_cab: the vertex's opacity) */
        cx.txr.uv_clamp = PVR_UVCLAMP_U | PVR_UVCLAMP_V; cx.txr.mipmap = PVR_MIPMAP_ENABLE; cx.txr.mipmap_bias = PVR_MIPBIAS_NORMAL;
        pvr_poly_compile(&env_cab[b][f][i], &cx);
    }
    env_cabs = 1; return 1;
}
static void env_off(void)
{
    uint32_t k, j; int i;
    if (!env_on) return;
    env_on = 0; ent_listo = 0; if (cex_color) coche_color(cex_color);
    for (i = 0; i < refl_ntex; i++) compila_cab(&coche, refl_tex[i], refl_tipo[i] == 3 ? 3 : 1);
    for (k = 0; k < cex_n; k++) if (cex_m[k].tipo >= 2) { vert_t *v = coche.verts + coche.mallas[cex_m[k].malla].v0; for (j = 0; j < cex_n0[cex_m[k].malla]; j++) v[j].c = env_esp[k]; }
    luz_lut_ok = 0;
}
/* the picture of this frame, before the car's vertices */
static int env_frame(matrix_t mc, int race)
{
    const struct env_stage *const e = env_st; const uint64_t t0 = timer_us_gettime64(); int i, f, k; float eye[3];
    if (!race || !e->d || !refl_ntex || !env_esp || !env_uv0 || !env_vram()) { env_off(); return 0; }
    {   /* (salto_q, pres_trab: how the engine itself knows, to bring its distance nearer) */
        static uint32_t n; const int tight = salto_q >= 0.5f || pres_trab > 14500;
        n++; env_rest = !env_on || !env_ready ? 0 : tight ? (n & 3 ? 1 : 0) | ((n & 3) == 2 ? 0 : 2) : n & 1 ? 4 : 2; env_few += env_rest & 1;
    }
    if (env_rest & 1) { if (++env_us_n >= 600) goto told; return 1; }
    for (i = 0; i < 3; i++) eye[i] = mc[3][i] + 2.0f * mc[1][i] + 1.5f * mc[2][i];     /* (0x4488d0) */
    for (i = env_ready ? 1 : 5; i--;) {
        k = env_turn++ % 5; if (!(env_skies >> k & 1)) { env_skies |= 1 << k; env_sky_of(e, marco_et, k); }
        memcpy(env_face[k], env_sky[k], sizeof env_sky[k]); memset(env_z, 0, sizeof env_z);
        env_things(env_face[k], k, e, marco_et, eye);
        if (cur_en_union && s_sig >= 0 && env_st[1].d) env_things(env_face[k], k, env_st + 1, marco_sig, eye);
    }
    env_ready = 1;
    if (!(env_rest & 4)) {
        uint16_t *const full = env_mem + ENV_MIPS, *from = full; int n;
        for (i = 0; i < ENV_M * ENV_M; i++) full[i] = env_face[0][env_from[i]];
        for (n = ENV_M * ENV_M / 4; n; n /= 4) {                /* (four texels in a row are a square; the 1 x 1 is three from the start) */
            uint16_t *const to = env_mem + 3 + (n - 1) / 3;
            for (i = 0; i < n; i++) {
                const uint32_t a = from[4 * i], c = from[4 * i + 1], d = from[4 * i + 2], g = from[4 * i + 3];
                to[i] = (uint16_t)(0x8000 | (((a & 0x7C1F) + (c & 0x7C1F) + (d & 0x7C1F) + (g & 0x7C1F)) >> 2 & 0x7C1F) | (((a & 0x3E0) + (c & 0x3E0) + (d & 0x3E0) + (g & 0x3E0)) >> 2 & 0x3E0));
            }
            from = to;
        }
        env_buf = (env_buf + 1) % ENV_BUFS; pvr_txr_load(env_mem, env_tv[env_buf], sizeof env_mem);
    }
    for (i = 0; i < refl_ntex; i++) for (f = 0; f < 2; f++) coche.cabs[f][refl_tex[i]] = env_cab[env_buf][f][i];
    if (!env_on) { env_on = getenv("PND_SHINE") ? atoi(getenv("PND_SHINE")) : 2; env_whole = 1; if (cex_color) coche_color(cex_color); }         /* (the paint in full) */
    env_us += (uint32_t)(timer_us_gettime64() - t0); env_us_n++;
told:
    if (env_us_n >= 600) { dbglog(DBG_INFO, "REFLECTION: %u us a frame, and %u the car; %u of 600 without\n", (unsigned)(env_us / 600), (unsigned)(env_us_v / 600), (unsigned)env_few); env_us = env_us_v = env_us_n = env_few = 0; }
    return 1;
}
/* how each car's paint shines (the PS2 disc's materials): outside and in the cabin (the piece 13), by the car menu's cards */
static const uint8_t ENV_OUT_POW[30] = { 9, 9, 9, 9, 9, 9, 9, 9, 80, 9, 80, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 80, 9, 80, 9, 9, 9, 9 };
static const uint8_t ENV_IN_POW[30] = { 20, 9, 20, 9, 9, 9, 20, 30, 80, 30, 80, 9, 9, 30, 30, 20, 30, 9, 9, 9, 9, 20, 30, 80, 30, 80, 30, 9, 9, 9 };
/* The paint has its places fixed, turned here with the car, and shines by the sun as its material does; what has no places of its
   own (glass, chrome) reflects what the eye sees in each vertex. Four vertices at a time; the last ones, again alone */
static int pair_off;                                            /* pnd_pair.h */
static void env_verts(matrix_t mc)
{
    const uint64_t t0 = timer_us_gettime64(); const uint8_t *const bin = luz_bin && refl_pos && luz_sucio && luz_lut_ok ? luz_bin : NULL;
    const float px = mc[3][0] - ojo[0], py = mc[3][1] - ojo[1], pz = mc[3][2] - ojo[2]; float W[NPZ][3][3], lv[16], ld[3], L[3], l; uint32_t k, i, at = 0; int j, q, p;
    if ((env_rest & 2) && !env_whole) return;
    const int car = coche_ficha >= 0 && coche_ficha < 30 ? coche_ficha : 1;
    const int whole = env_whole;
    env_whole = 0;
    luz_actual(2, lv, ld); const float open_ = (lv[6] + lv[7] + lv[8]) * (1 / 0.96f), dim = open_ < 1 ? open_ : 1;      /* (GHOS, under its clouds: 0.5) */ l = 1.0f / sqrtf(ld[0] * ld[0] + ld[1] * ld[1] + ld[2] * ld[2] + 1e-9f); for (j = 0; j < 3; j++) L[j] = -ld[j] * l;
    for (p = 0; p < NPZ; p++) for (j = 0; j < 3; j++) {
        const float *r = ani.ok ? ani_m[p][j] : (const float[3]){ j == 0, j == 1, j == 2 };
        for (q = 0; q < 3; q++) W[p][j][q] = (r[0] * mc[0][q] + r[1] * mc[1][q] + r[2] * mc[2][q]) * (1.0f / 127.0f);
    }
    for (k = 0; k < cex_n; k++) {
        const cex_t *e = cex_m + k; const malla_t *m = coche.mallas + e->malla; vert_t *v = coche.verts + m->v0; const uint32_t *vd = cex_vd + e->v0;
        const uint32_t nv = cex_n0[e->malla], c0 = env_esp[k], p0 = refl_pos ? refl_pos[k] : 0; const int body = e->tipo == 2 && e->ranura >= 0, paint = body && env_on == 1, glass = !body && e->tipo == 2 && c0 >> 24 < 250;
        const float *uv = env_uv0[at]; uint32_t left; const uint8x8_t col = vreinterpret_u8_u32(vdup_n_u32(c0));
        if (e->tipo < 2) continue;
        if (body) at += nv;
        if (!m->n || (m->nodo >= 0 && (m->nodo & pair_off))) continue;
        if (glass || (!body && !(e->fijo & 0xFFFFFF))) {        /* (glass and its black rims: their own dark colour alone, by choice; the PS2 adds the picture here too, 0x31c5e0, and it looked bad) */
            if (whole) for (i = 0; i < nv; i++) v[i].c = c0 & 0xFF000000u;
            continue;
        }
        p = m->nodo < 0 ? 0 : (m->nodo >> 8) & 0xFF; if (p >= NPZ) p = 0;
        q = p == 13 ? ENV_IN_POW[car] : car == 26 && e->ranura == 2 ? 30 : ENV_OUT_POW[car];
        const float (*const w)[3] = (const float (*)[3])W[p];
        for (i = 0; i < nv; i += 4) {
            float32x4x3_t A, B; float32x4x2_t X, Y, Z; float32x4_t nx, ny, nz, ix, iy, iz, il, d, rx, ry, rz, u, t; int32x4_t n32; uint16x4_t lt = vdup_n_u16(256); uint32x4_t c;
            vert_t end[4]; uint32_t vw[4]; vert_t *o = v + i; const uint32_t *nn = vd + i; const float *fix = uv + 2 * i; float fx4[8]; uint16_t lx[4];
            left = nv - i;
            if (left < 4) {
                for (j = 0; j < 4; j++) { const uint32_t s = i + ((uint32_t)j < left ? (uint32_t)j : left - 1); end[j] = v[s]; vw[j] = vd[s]; if (paint) { fx4[2 * j] = uv[2 * s]; fx4[2 * j + 1] = uv[2 * s + 1]; } }
                o = end; nn = vw; fix = fx4;
            }
            __builtin_prefetch(o + 8); __builtin_prefetch((char *)(o + 8) + 64); __builtin_prefetch(nn + 16);
            A = vld3q_f32(&o[0].x); B = vld3q_f32(&o[2].x); X = vuzpq_f32(A.val[0], B.val[0]); Y = vuzpq_f32(A.val[1], B.val[1]); Z = vuzpq_f32(A.val[2], B.val[2]);
            n32 = vreinterpretq_s32_u32(vld1q_u32(nn));
            ix = vcvtq_f32_s32(vshrq_n_s32(vshlq_n_s32(n32, 24), 24)); iy = vcvtq_f32_s32(vshrq_n_s32(vshlq_n_s32(n32, 16), 24)); iz = vcvtq_f32_s32(vshrq_n_s32(vshlq_n_s32(n32, 8), 24));
            nx = vmlaq_n_f32(vmlaq_n_f32(vmulq_n_f32(ix, w[0][0]), iy, w[1][0]), iz, w[2][0]);
            ny = vmlaq_n_f32(vmlaq_n_f32(vmulq_n_f32(ix, w[0][1]), iy, w[1][1]), iz, w[2][1]);
            nz = vmlaq_n_f32(vmlaq_n_f32(vmulq_n_f32(ix, w[0][2]), iy, w[1][2]), iz, w[2][2]);
            ix = vmlaq_n_f32(vmlaq_n_f32(vmlaq_n_f32(vdupq_n_f32(px), X.val[0], mc[0][0]), Y.val[0], mc[1][0]), Z.val[0], mc[2][0]);
            iy = vmlaq_n_f32(vmlaq_n_f32(vmlaq_n_f32(vdupq_n_f32(py), X.val[0], mc[0][1]), Y.val[0], mc[1][1]), Z.val[0], mc[2][1]);
            iz = vmlaq_n_f32(vmlaq_n_f32(vmlaq_n_f32(vdupq_n_f32(pz), X.val[0], mc[0][2]), Y.val[0], mc[1][2]), Z.val[0], mc[2][2]);
            il = vaddq_f32(vmlaq_f32(vmlaq_f32(vmulq_f32(ix, ix), iy, iy), iz, iz), vdupq_n_f32(1e-6f)); t = vrsqrteq_f32(il); t = vmulq_f32(t, vrsqrtsq_f32(vmulq_f32(il, t), t));
            ix = vmulq_f32(ix, t); iy = vmulq_f32(iy, t); iz = vmulq_f32(iz, t);
            d = vmlaq_f32(vmlaq_f32(vmulq_f32(nx, ix), ny, iy), nz, iz); d = vaddq_f32(d, d);
            rx = vmlsq_f32(ix, d, nx); ry = vmlsq_f32(iy, d, ny); rz = vmlsq_f32(iz, d, nz);
            if (bin) {
                for (j = 0; j < 4; j++) { const uint32_t s = p0 + i + ((uint32_t)j < left ? (uint32_t)j : 0), f = luz_lut_ant[bin[s] * LUZ_NCL + bin[2 * luz_tot + s]] & 0x7FFF; lx[j] = f > 256 ? 256 : (uint16_t)f; }
                lt = vld1_u16(lx);
            }
            if (paint) {                                        /* (R . V)^q: what the sun sends to the eye */
                const float32x4x2_t F = vld2q_f32(fix); float32x4_t s, r = vdupq_n_f32(1); int b;
                s = vmaxq_f32(vminq_f32(vmlaq_n_f32(vmlaq_n_f32(vmulq_n_f32(rx, L[0]), ry, L[1]), rz, L[2]), r), vdupq_n_f32(0));
                for (b = q; b; b >>= 1) { if (b & 1) r = vmulq_f32(r, s); s = vmulq_f32(s, s); }
                lt = vmovn_u32(vcvtq_u32_f32(vmulq_f32(r, vcvtq_f32_u32(vmovl_u16(lt)))));
                u = vmlaq_n_f32(vmlaq_n_f32(vdupq_n_f32(0.5f), F.val[0], mc[0][0]), F.val[1], mc[2][0]); t = vmlaq_n_f32(vmlaq_n_f32(vdupq_n_f32(0.5f), F.val[0], mc[0][2]), F.val[1], mc[2][2]);
            } else {
                const float32x4_t g = vmaxq_f32(vaddq_f32(ry, vdupq_n_f32(1)), vdupq_n_f32(0.25f)); float32x4_t h = vrecpeq_f32(g);
                h = vmulq_f32(h, vrecpsq_f32(g, h)); h = vmulq_n_f32(h, 0.5f);
                if (e->tipo == 3) lt = vdup_n_u16(77);          /* (the folded glass roof of the Superamerica: 0.3, as 0x31c5e0) */
                if (body) {                                     /* more at a slant; towards the road, which the picture has not, none */
                    float32x4_t f = vmaxq_f32(vmlsq_n_f32(vdupq_n_f32(1), vabsq_f32(d), 0.5f), vdupq_n_f32(0));
                    f = vmlaq_n_f32(vdupq_n_f32(ENV_BODY * dim), vmulq_f32(f, f), 0.32f * dim);
                    f = vmulq_f32(f, vmaxq_f32(vminq_f32(vmlaq_n_f32(vdupq_n_f32(1), ry, 4.0f), vdupq_n_f32(1)), vdupq_n_f32(0)));
                    lt = vmovn_u32(vcvtq_u32_f32(vmulq_f32(f, vcvtq_f32_u32(vmovl_u16(lt)))));
                }
                u = vmlsq_f32(vdupq_n_f32(0.5f), rx, h); t = vmlsq_f32(vdupq_n_f32(0.5f), rz, h);
            }
            {   /* the colour by lt / 256; the opacity as it is */
                uint16x8_t l8 = vcombine_u16(vzip_u16(lt, lt).val[0], vzip_u16(lt, lt).val[1]); const uint16x8_t c8 = vmovl_u8(col); uint16x8x2_t z = vzipq_u16(l8, l8);
                z.val[0] = vshrq_n_u16(vmulq_u16(c8, vminq_u16(z.val[0], vdupq_n_u16(256))), 8); z.val[1] = vshrq_n_u16(vmulq_u16(c8, vminq_u16(z.val[1], vdupq_n_u16(256))), 8);
                c = vreinterpretq_u32_u8(vcombine_u8(vmovn_u16(z.val[0]), vmovn_u16(z.val[1]))); c = vbslq_u32(vdupq_n_u32(0xFF000000u), vdupq_n_u32(c0), c);
            }
            X = vzipq_f32(X.val[0], u); Y = vzipq_f32(Y.val[0], t); Z = vzipq_f32(Z.val[0], vreinterpretq_f32_u32(c));
            A.val[0] = X.val[0]; A.val[1] = Y.val[0]; A.val[2] = Z.val[0]; B.val[0] = X.val[1]; B.val[1] = Y.val[1]; B.val[2] = Z.val[1];
            vst3q_f32(&o[0].x, A); vst3q_f32(&o[2].x, B);
            if (left < 4) memcpy(v + i, end, left * sizeof *end);
        }
    }
    env_us_v += (uint32_t)(timer_us_gettime64() - t0);
}
