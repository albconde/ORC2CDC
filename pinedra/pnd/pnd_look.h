/* CARLOOK.DAT, inside the program: which triangles of the player's car show from each part of the directions around its rear, to the pixel
   (tools/carlook works it out). The core pays for every triangle, and from behind some 3,000 of a car's 7,300 lie behind the rest of it.
   A car whose vertices are not the ones it was made from goes whole */
struct look_tab { uint32_t sum, n, at, bytes; };
struct look_head { char id[4]; uint32_t n, na, ne; float side, step, near, far, rise[][2]; };   /* then the cars; each: where a part starts, then its changes from the one before */
__asm__(".pushsection .rodata\n.balign 4\nlook_own: .incbin \"w/pnd/CARLOOK.DAT\"\n.popsection");
extern const struct look_head look_own;
#define LOOK_BITS (40u << 10)
static struct { const struct look_tab *t; uint32_t v0; } look_car[2];       /* the whole one, its light one: where their vertices start */
static uint32_t look_row[LOOK_BITS / 32 + 2]; static int look_part = -1, look_on, look_use = 1;
static void look_forget(void) { memset(look_car, 0, sizeof look_car); look_part = -1; look_on = 0; }
static void look_take(int which, const void *verts, uint32_t n, uint32_t v0)
{
    const uint32_t *w = verts, *const e = w + 6 * n; uint32_t sum = 0, i;
    const struct look_tab *const t = (const struct look_tab *)(look_own.rise + look_own.ne);
#ifdef PRUEBA_AUTO
    if (getenv("PND_LOOK")) look_use = atoi(getenv("PND_LOOK"));
#endif
    if (memcmp(look_own.id, "LOOK", 4) || v0 + n > LOOK_BITS) return;
    while (w < e) sum = sum * 31 + *w++;
    for (i = 0; i < look_own.n; i++) if (t[i].sum == sum && t[i].n == n) { look_car[which].t = t + i; look_car[which].v0 = v0; }
    dbglog(DBG_INFO, "LOOK: %s car %s\n", which ? "light" : "whole", look_car[which].t ? "found" : "not known: it goes whole");
}
/* the part where the eye is, in the body's axes (x right, y up, z behind); what is not there is drawn whole */
static void look_from(const float *e)
{
    const float d = sqrtf(e[0] * e[0] + e[1] * e[1] + e[2] * e[2]), a = atan2f(e[0], e[2]) * 57.29578f, r = d > 0 ? asinf(e[1] / d) * 57.29578f : 0;
    const int x = (int)floorf((a + look_own.side) / look_own.step); uint32_t i, k; int p = -1;
    if (d >= look_own.near && d <= look_own.far && x >= 0 && x < (int)look_own.na) for (i = 0; i < look_own.ne; i++) if (r >= look_own.rise[i][0] && r < look_own.rise[i][1]) p = i * look_own.na + x;
    look_on = p >= 0;
#ifdef PRUEBA_AUTO
    {   static uint32_t n, in; static float lo[3] = { 1e9f, 1e9f, 1e9f }, hi[3] = { -1e9f, -1e9f, -1e9f }; const float v[3] = { a, r, d };
        for (i = 0; i < 3; i++) { if (v[i] < lo[i]) lo[i] = v[i]; if (v[i] > hi[i]) hi[i] = v[i]; }
        in += look_on; if (++n == 1800) { fprintf(stderr, "LOOK: %.0f %% of the time from a listed part; azimuth %.0f..%.0f, elevation %.0f..%.0f, %.1f..%.1f m\n", in / 18.f, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]);
            n = in = 0; for (i = 0; i < 3; i++) lo[i] = 1e9f, hi[i] = -1e9f; } }
#endif
    if (p == look_part || p < 0) return;
    look_part = p; memset(look_row, 0xFF, sizeof look_row);
    for (k = 0; k < 2; k++) if (look_car[k].t) {
        const uint32_t *const at = (const uint32_t *)((const char *)&look_own + look_car[k].t->at); const uint8_t *const b = (const uint8_t *)(at + look_own.na * look_own.ne + 1); const uint32_t v0 = look_car[k].v0;
        for (i = v0; i < v0 + look_car[k].t->n; i++) look_row[i >> 5] &= ~(1u << (i & 31));
        for (i = 0; i <= (uint32_t)p; i++) {
            const uint8_t *q = b + at[i], *const f = b + at[i + 1]; uint32_t j = v0 - 1;
            while (q < f) { uint32_t s = *q++; if (s == 255) { s = q[0] | (uint32_t)q[1] << 8; q += 2; } j += s; look_row[j >> 5] ^= 1u << (j & 31); }
        }
    }
}
/* the next piece of a strip's n vertices from v0 that has something to show, from i on: 0, none. One triangle between two is less than another strip */
static inline int look_next(uint32_t v0, uint32_t n, uint32_t *i, uint32_t *from, uint32_t *to)
{
    uint32_t k = *i, last;
    #define SHOWS(t_) (look_row[(v0 + (t_)) >> 5] >> ((v0 + (t_)) & 31) & 1)
    while (k + 2 < n && !SHOWS(k)) k++;
    if (k + 2 >= n) return 0;
    for (*from = last = k++; k + 2 < n && k - last <= 2; k++) if (SHOWS(k)) last = k;
    #undef SHOWS
    *to = last + 3; *i = last + 1; return 1;
}
