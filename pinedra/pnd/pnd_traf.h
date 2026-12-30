/* What the others' cars reflect: on the PS2 the same picture as the player's (0x1d9e30 gives it to all 44 cars), here added over
   the paint of the near ones. The files bring no normals: they are made from the shape (4 to 6 degrees from the disc's) */
#define TRE_FAR 45.0f
#define TRE_SPEC (0.7f * 255)                                   /* (the disc's materials: 89.6 of 128) */
static struct { int ok; modelo_t mo; uint16_t *idx; float *s; } tre[NMODT];     /* s: x, y, z, nx, ny, nz of four vertices at a time */
static float tre_far = -1; static uint32_t tre_us, tre_n, tre_cars;
static void tre_forget(int m)
{
    free(tre[m].mo.mallas); free(tre[m].mo.verts); free(tre[m].idx); free(tre[m].s); memset(&tre[m], 0, sizeof tre[m]);
}
static void tre_make(int m)
{
    const modelo_t *const mo = &mtraf[m]; const uint32_t *const w = (const uint32_t *)mo->ruta; malla_t *M; vert_t *V; float (*F)[3], (*N)[3], *s, lo[3] = { 1e9f, 1e9f, 1e9f }, hi[3] = { -1e9f, -1e9f, -1e9f };
    uint32_t k, i, j, r, n = 0, nv = 0, paint = 0; const uint32_t row = w && !memcmp(w, "TCX9", 4) ? 9 : 3;
    tre_forget(m);
    if (!w || mo->paso_ruta != 1 || mo->nruta < 3 || (memcmp(w, "TCX1", 4) && row == 3) || 3 + row * w[2] > mo->nruta) return;
    for (r = 0; r < w[2] && r < 32; r++) {                      /* the textures that change with the car's colour, but not a small piece's */
        for (k = i = 0; k < mo->nmallas; k++) if (mo->mallas[k].tex == (int32_t)w[3 + row * r] && (mo->mallas[k].nodo & 1)) i += mo->mallas[k].n;
        if (i >= 100) paint |= 1u << r;
    }
#define TRE_IS(q) ({ uint32_t r_, y_ = 0; for (r_ = 0; r_ < w[2] && r_ < 32; r_++) y_ |= (paint >> r_ & 1) && (q)->tex == (int32_t)w[3 + row * r_]; \
        y_ && (q)->nodo >= 0 && ((q)->nodo & 3) && !((q)->nodo >> 8 & 0xFF) && (q)->n >= 3 && (q)->n <= 256; })
    for (k = 0; k < mo->nmallas; k++) if (TRE_IS(mo->mallas + k)) { n++; nv += (mo->mallas[k].n + 3) & ~3u; }
    if (!n) return;
    M = malloc(n * sizeof *M); V = malloc(nv * sizeof *V); s = memalign(16, nv * 6 * sizeof *s); tre[m].idx = malloc(n * sizeof *tre[m].idx); F = calloc(nv, sizeof *F); N = calloc(nv, sizeof *N);
    tre[m].mo.mallas = M; tre[m].mo.verts = V; tre[m].s = s;
    if (!M || !V || !s || !tre[m].idx || !F || !N) goto out;
    for (k = n = nv = 0; k < mo->nmallas; k++) if (TRE_IS(mo->mallas + k)) {
        const malla_t *const q = mo->mallas + k;
        M[n] = *q; M[n].v0 = nv; M[n].tex = 0; tre[m].idx[n] = (uint16_t)n; n++;
        for (i = 0; i < ((q->n + 3) & ~3u); i++, nv++) {
            V[nv] = mo->verts[q->v0 + (i < q->n ? i : q->n - 1)];
            for (j = 0; j < 3; j++) { const float p = (&V[nv].x)[j]; if (p < lo[j]) lo[j] = p; if (p > hi[j]) hi[j] = p; }
        }
    }
    for (k = 0; k < n; k++) for (i = 0; i + 2 < M[k].n; i++) {  /* each face's, outwards; F: by its first vertex, N: a vertex's own faces */
        const uint32_t at = M[k].v0 + i; const float *const a = &V[at].x, *const b = &V[at + 1].x, *const c = &V[at + 2].x; float *const f = F[at], g[3], d;
        const float mid = (lo[2] + hi[2]) / 2, half = (hi[2] - lo[2]) * 0.4f;
        f[0] = (b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1]); f[1] = (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]); f[2] = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
        for (j = 0; j < 3; j++) g[j] = (a[j] + b[j] + c[j]) / 3;
        g[1] -= lo[1] + (hi[1] - lo[1]) * 0.25f; d = g[2] - mid; g[2] = d > half ? d - half : d < -half ? d + half : 0;
        if (f[0] * g[0] + f[1] * g[1] + f[2] * g[2] < 0) for (j = 0; j < 3; j++) f[j] = -f[j];
        for (r = 0; r < 3; r++) for (j = 0; j < 3; j++) N[at + r][j] += f[j];
    }
    for (k = 0; k < nv; k++) {                                  /* and with those of the vertices in its place, but over an edge */
        float o[3] = { 0, 0, 0 }, l; const uint32_t g = k & ~3u;
        for (i = 0; i < n; i++) for (j = 0; j + 2 < M[i].n; j++) {
            const uint32_t at = M[i].v0 + j; const float *const f = F[at], ff = f[0] * f[0] + f[1] * f[1] + f[2] * f[2], nn = N[k][0] * N[k][0] + N[k][1] * N[k][1] + N[k][2] * N[k][2], d = f[0] * N[k][0] + f[1] * N[k][1] + f[2] * N[k][2];
            if (d <= 0 || d * d < 0.09f * ff * nn) continue;
            for (r = 0; r < 3; r++) if (fabsf(V[at + r].x - V[k].x) + fabsf(V[at + r].y - V[k].y) + fabsf(V[at + r].z - V[k].z) < 0.003f) { o[0] += f[0]; o[1] += f[1]; o[2] += f[2]; break; }
        }
        l = o[0] * o[0] + o[1] * o[1] + o[2] * o[2];
        if (l <= 0) { o[1] = 1; l = 1; }
        l = 1 / sqrtf(l);
        for (j = 0; j < 3; j++) { s[6 * g + 4 * j + (k & 3)] = (&V[k].x)[j]; s[6 * g + 12 + 4 * j + (k & 3)] = o[j] * l; }
    }
    for (k = 0; k < n; k++) for (i = M[k].n; i & 3; i++) for (j = 0; j < 3; j++) {      /* (the ones that fill the last four) */
        const uint32_t a = M[k].v0 + M[k].n - 1, b = M[k].v0 + i; s[6 * (b & ~3u) + 12 + 4 * j + (b & 3)] = s[6 * (a & ~3u) + 12 + 4 * j + (a & 3)];
    }
    tre[m].mo.nmallas = n; tre[m].mo.nvert = nv; tre[m].ok = 1;
out:
    free(F); free(N);
}
static void tre_draw(int m, matrix_t mt, float zv)
{
    static pvr_poly_hdr_t h[ENV_BUFS] __attribute__((aligned(32))); static pvr_ptr_t of; const uint64_t t0 = timer_us_gettime64(); const uint32_t ts = tin_s, to = tin_o;
    float e[3], lv[16], ld[3], p; uint32_t i; int j;
    if (tre_far < 0) tre_far = getenv("PND_TRAFFIC") ? (float)atof(getenv("PND_TRAFFIC")) : TRE_FAR;
    if (!env_on || !env_ready || zv > tre_far || solo_lod > 1) return;
    if (tre[m].ok < 1) return;
    if (of != env_tv[0]) for (of = env_tv[0], j = 0; j < ENV_BUFS; j++) {
        pvr_poly_cxt_t cx; pvr_poly_cxt_txr(&cx, PVR_LIST_TR_POLY, PVR_TXRFMT_ARGB1555 | PVR_TXRFMT_TWIDDLED, ENV_M, ENV_M, env_tv[j], PVR_FILTER_BILINEAR);
        cx.gen.fog_type = PVR_FOG_DISABLE; cx.gen.culling = PVR_CULLING_NONE; cx.txr.env = PVR_TXRENV_MODULATE; cx.blend.src = cx.blend.dst = PVR_BLEND_ONE; cx.depth.write = PVR_DEPTHWRITE_DISABLE;
        cx.txr.uv_clamp = PVR_UVCLAMP_U | PVR_UVCLAMP_V; cx.txr.mipmap = PVR_MIPMAP_ENABLE; cx.txr.mipmap_bias = PVR_MIPBIAS_NORMAL; pvr_poly_compile(&h[j], &cx);
    }
    luz_actual(2, lv, ld); p = (lv[6] + lv[7] + lv[8]) * (1 / 0.96f); p = TRE_SPEC * (p < 1 ? p : 1) * (zv > tre_far * 0.7f ? (tre_far - zv) / (tre_far * 0.3f) : 1);
    for (j = 0; j < 3; j++) e[j] = (ojo[0] - mt[3][0]) * mt[j][0] + (ojo[1] - mt[3][1]) * mt[j][1] + (ojo[2] - mt[3][2]) * mt[j][2];     /* the eye in the car's axes */
    {
        const float *s = tre[m].s; vert_t *v = tre[m].mo.verts; const float32x4_t one = vdupq_n_f32(1), nil = vdupq_n_f32(0);
        for (i = 0; i < tre[m].mo.nvert; i += 4, s += 24, v += 4) {
            const float32x4_t nx = vld1q_f32(s + 12), ny = vld1q_f32(s + 16), nz = vld1q_f32(s + 20); float32x4_t ix = vsubq_f32(vld1q_f32(s), vdupq_n_f32(e[0])), iy = vsubq_f32(vld1q_f32(s + 4), vdupq_n_f32(e[1])), iz = vsubq_f32(vld1q_f32(s + 8), vdupq_n_f32(e[2]));
            float32x4_t l = vaddq_f32(vmlaq_f32(vmlaq_f32(vmulq_f32(ix, ix), iy, iy), iz, iz), vdupq_n_f32(1e-6f)), t = vrsqrteq_f32(l), d, rx, ry, rz, f, g, k; uint32x4_t c; float U[4], W[4]; uint32_t C[4];
            t = vmulq_f32(t, vrsqrtsq_f32(vmulq_f32(l, t), t)); ix = vmulq_f32(ix, t); iy = vmulq_f32(iy, t); iz = vmulq_f32(iz, t);
            d = vmlaq_f32(vmlaq_f32(vmulq_f32(nx, ix), ny, iy), nz, iz); d = vaddq_f32(d, d); ix = vmlsq_f32(ix, d, nx); iy = vmlsq_f32(iy, d, ny); iz = vmlsq_f32(iz, d, nz);
            rx = vmlaq_n_f32(vmlaq_n_f32(vmulq_n_f32(ix, mt[0][0]), iy, mt[1][0]), iz, mt[2][0]); ry = vmlaq_n_f32(vmlaq_n_f32(vmulq_n_f32(ix, mt[0][1]), iy, mt[1][1]), iz, mt[2][1]); rz = vmlaq_n_f32(vmlaq_n_f32(vmulq_n_f32(ix, mt[0][2]), iy, mt[1][2]), iz, mt[2][2]);
            g = vmaxq_f32(vaddq_f32(ry, one), vdupq_n_f32(0.25f)); k = vrecpeq_f32(g); k = vmulq_f32(k, vrecpsq_f32(g, k)); k = vmulq_n_f32(k, 0.5f);
            f = vmaxq_f32(vmlsq_n_f32(one, vabsq_f32(d), 0.5f), nil); f = vmlaq_n_f32(vdupq_n_f32(ENV_BODY), vmulq_f32(f, f), 0.32f);      /* (as the player's) */
            f = vmulq_f32(f, vmaxq_f32(vminq_f32(vmlaq_n_f32(one, ry, 4.0f), one), nil)); c = vcvtq_u32_f32(vmulq_n_f32(f, p));
            c = vorrq_u32(vorrq_u32(vshlq_n_u32(c, 16), vshlq_n_u32(c, 8)), vorrq_u32(c, vdupq_n_u32(0xFF000000u)));
            vst1q_f32(U, vmlsq_f32(vdupq_n_f32(0.5f), rx, k)); vst1q_f32(W, vmlsq_f32(vdupq_n_f32(0.5f), rz, k)); vst1q_u32(C, c);
            for (j = 0; j < 4; j++) { v[j].u = U[j]; v[j].v = W[j]; v[j].c = C[j]; }
        }
    }
    tre[m].mo.cabs[0] = tre[m].mo.cabs[1] = &h[env_buf]; tin_s = tin_o = 0;
    indices_delante = modelo_delante(&mtraf[m], (const float (*)[4])mt); mat_load(&vista); mat_apply((const matrix_t *)mt);
    dibuja_indices(&tre[m].mo, 2, tre[m].idx, tre[m].mo.nmallas); indices_delante = 0; tin_s = ts; tin_o = to;
    tre_us += (uint32_t)(timer_us_gettime64() - t0); tre_cars++;
}
static void tre_tell(void)
{
    if (++tre_n < 600) return;
    dbglog(DBG_INFO, "TRAFFIC: %u.%02u cars reflect, %u us a frame\n", (unsigned)(tre_cars / 600), (unsigned)(tre_cars % 600 / 6), (unsigned)(tre_us / 600)); tre_n = tre_cars = tre_us = 0;
}
