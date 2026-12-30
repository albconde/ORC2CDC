/* The converted disc has the junctions' skies at 64 x 32 (tools/cielos_bk.py: 512 x 512 most of them on the PS2), to save
   a Dreamcast's texture memory. The same pictures are whole in the stages' files: a thread keeps the 35 of them (1.1 MB)
   when the game starts, and a junction takes them as it goes up. Its stage's own is then one texture for the two */
#include <pthread.h>
#include <unistd.h>
static struct { uint8_t seg, tex; uint32_t small, whole; const uint8_t *d; tex_t t; } sky[] = {    /* (the sums of both) */
    { 0, 0, 0xd8771d0b, 0x7eefb3c6 }, { 3, 0, 0x218d22bd, 0x1aae98d6 }, { 4, 0, 0x5802549c, 0x09839978 },
    { 5, 0, 0xd61ed67b, 0x55a083d9 }, { 6, 0, 0x8a58a661, 0x5908bb7f }, { 7, 0, 0xa00323c3, 0xcedde827 },
    { 8, 0, 0x219378e1, 0x8f113598 }, { 9, 0, 0xa9bc5b7f, 0x7cc4e2db }, { 10, 0, 0x9ba3a349, 0xb14850fd },
    { 11, 0, 0x7fad9d20, 0x411047af }, { 12, 0, 0x1609a01f, 0x561cee8f }, { 13, 0, 0xa1f6b922, 0xa7e451dc },
    { 14, 0, 0x6fb78f23, 0xf5aefb4e }, { 15, 0, 0xe8c9ab3d, 0xf099f278 }, { 16, 0, 0x5be58924, 0x7074dd2a },
    { 17, 0, 0x51022cb1, 0x3b3a4054 }, { 17, 1, 0xf19aae7b, 0x1806b94d }, { 20, 0, 0x43994757, 0xd477cd19 },
    { 21, 0, 0xbd5497fb, 0xca94bba1 }, { 22, 0, 0xaddfdf60, 0xf0c05a82 }, { 23, 0, 0x8516b9ac, 0xa019ceb4 },
    { 24, 0, 0x88c3c584, 0x9b1acbfd }, { 25, 0, 0x047bc0d2, 0x3e388138 }, { 26, 0, 0x508333eb, 0xc94fcab4 },
    { 27, 0, 0xa9dd2de7, 0xe5aede7c }, { 28, 0, 0xc3c4b18f, 0x16ec0ecf }, { 29, 0, 0xd3b2473f, 0x5437d2d6 },
    { 30, 0, 0x3447918b, 0xa00852a3 }, { 31, 0, 0x0e24bb28, 0xe5185d10 }, { 32, 0, 0xe71ebafe, 0xa3f6b652 },
    { 32, 2, 0xc8fb5be4, 0x0e870ae5 }, { 32, 3, 0xde91fce1, 0xd4fee981 }, { 32, 5, 0x3af1a7dd, 0xd3e4ac23 },
    { 33, 0, 0xe3649236, 0x5103bca6 }, { 33, 1, 0xb0fec2ca, 0x54204daf } };
#define SKIES (sizeof sky / sizeof *sky)
static struct { uint32_t lba, size; } sky_seg[34]; static char sky_pak[17]; static uint32_t sky_lba; static volatile int sky_on;
static uint32_t sky_sum(const uint8_t *p, uint32_t n) { uint32_t h = 0x811c9dc5; while (n--) h = (h ^ *p++) * 0x1000193; return h; }
static int sky_part(uint32_t lba, uint32_t at, uint32_t n, uint8_t *to)
{
    static uint8_t b[2048];
    for (; n; ) {
        const uint32_t o = at % 2048, k = 2048 - o < n ? 2048 - o : n;
        if (cdrom_read_sectors_ex(b, lba + 150 + at / 2048, 1, CDROM_READ_PIO)) return 0;
        memcpy(to, b + o, k); to += k; at += k; n -= k;
    }
    return 1;
}
/* bytes of a stage: from its own file, or (comun/gd.c, pak_lee) the pieces of the package they are in */
static int sky_bytes(uint32_t seg, const uint32_t *desc, uint32_t at, uint32_t n, uint8_t *to)
{
    const uint32_t *op = desc + 9; uint32_t k, got = 0;
    if (!memcmp(desc, "ORD7", 4)) return at + n <= sky_seg[seg].size && sky_part(sky_seg[seg].lba, at, n, to);
    for (k = desc[2]; k--; op += 3) {
        const uint32_t q = op[2] & 0x3FFFFFFFu, a = q > at ? q : at, b = q + op[1] < at + n ? q + op[1] : at + n;
        if (op[2] >> 30 || a >= b) continue;
        if (!sky_part(sky_lba, op[0] + (a - q), b - a, to + (a - at))) return 0;
        got += b - a;
    }
    return got == n;
}
static void *sky_read(void *arg)
{
    uint32_t i, k, n = 0, h[14], end = 0, size = 0, *desc = NULL; int was = -1; tex_t *x = NULL; (void)arg;
    for (i = 0; i < SKIES; i++) {
        const uint32_t s = sky[i].seg; uint8_t *d;
        if ((int)s != was) {
            was = (int)s; free(desc); free(x); x = NULL; end = 0; size = sky_seg[s].size; k = size < 1 << 16 ? size : 1 << 16;
            if (!(desc = malloc(1 << 16)) || !sky_seg[s].lba || k < sizeof h || !sky_part(sky_seg[s].lba, 0, k, (uint8_t *)desc)) continue;
            if (!memcmp(desc, "PAKD", 4)) {
                if (36 + 12 * (uint64_t)desc[2] > k || strncmp((const char *)(desc + 5), sky_pak, 16)) continue;
                size = desc[1];
            } else if (memcmp(desc, "ORD7", 4)) continue;
            if (!sky_bytes(s, desc, 0, sizeof h, (uint8_t *)h) || memcmp(h, "ORD7", 4) || h[5] > 1024 || !(x = malloc(h[5] * sizeof *x + 4))) continue;
            if (!sky_bytes(s, desc, sizeof h, h[5] * sizeof *x, (uint8_t *)x)) { free(x); x = NULL; continue; }
            for (k = 0; k < h[5]; k++) if (x[k].off + x[k].tam > end) end = x[k].off + x[k].tam;      /* the texels end the file */
        }
        if (!x || sky[i].tex >= h[5] || end > size) continue;
        sky[i].t = x[sky[i].tex]; if (sky[i].t.tam > 1 << 17 || (sky[i].t.tam & 31) || !(d = memalign(32, sky[i].t.tam))) continue;
        if (sky_bytes(s, desc, size - end + sky[i].t.off, sky[i].t.tam, d) && sky_sum(d, sky[i].t.tam) == sky[i].whole) { sky[i].d = d; n++; } else free(d);
    }
    free(desc); free(x); __sync_synchronize(); sky_on = 1; dbglog(DBG_INFO, "SKIES: %u of %u\n", (unsigned)n, (unsigned)SKIES); return NULL;
}
static void sky_start(void)
{
    uint32_t i, size; char name[16], b[2048]; pthread_t t;
    if (getenv("PND_SKIES") ? getenv("PND_SKIES")[0] == '0' : access("EXTRAS.DAT", R_OK)) return;    /* (the Dreamcast version: as its disc is) */
    for (i = 0; i < SKIES; i++) {
        snprintf(name, sizeof name, "SEG%02u.DAT", (unsigned)sky[i].seg);
        if (!sky_seg[sky[i].seg].lba && gd_busca(name, &sky_seg[sky[i].seg].lba, &sky_seg[sky[i].seg].size)) sky_seg[sky[i].seg].lba = 0;
    }
    if (!sky_seg[0].lba || gd_lee(sky_seg[0].lba, 1, b) || memcmp(b, "PAKD", 4)) return;
    memcpy(sky_pak, b + 20, 16); if (gd_busca(sky_pak, &sky_lba, &size)) return;
    if (!pthread_create(&t, NULL, sky_read, NULL)) pthread_detach(t);
}
/* Its two walls, 32 x 32 there too (tools/aligera.py: 128 x 128 and 128 x 32 on the PS2), are in EXTRAS.DAT: width, height,
   565 in the PowerVR's order. Made square here, which is what its smaller levels need */
#define WALL_BYTES ((6 + 2 * 21845 + 31) & ~31)
static uint16_t *wall[2];
static const struct { uint32_t small; int wall; } wall_of[] = { { 0x06a084e9, 0 }, { 0xb31110e7, 0 }, { 0x0d645802, 0 }, { 0x5cf68c1a, 1 }, { 0xa787fb62, 1 } };
static uint32_t wall_at(uint32_t x, uint32_t y) { uint32_t k, a = 0; for (k = 0; k < 7; k++) a |= (x >> k & 1) << (2 * k + 1) | (y >> k & 1) << 2 * k; return a; }
static void wall_make(int n, const uint32_t *d)
{
    static uint8_t P[2][128 * 128][3]; uint32_t x, y, s, c, cur = 0; const uint32_t h = d[1]; const uint16_t *const p = (const uint16_t *)(d + 2); uint16_t *w;
    if (d[0] != 128 || (h != 128 && h != 32) || !(w = memalign(32, WALL_BYTES))) return;
    memset(w, 0, WALL_BYTES);
    for (y = 0; y < 128; y++) for (x = 0; x < 128; x++) {
        const float v = (y + 0.5f) * h / 128 - 0.5f; const int a = v < 0 ? 0 : (int)v, b = a + 1 < (int)h ? a + 1 : a; const float f = v < 0 ? 0 : v - a;
        const uint32_t t = p[(x / h) * h * h + wall_at(x % h, (uint32_t)a)], u = p[(x / h) * h * h + wall_at(x % h, (uint32_t)b)];
        for (c = 0; c < 3; c++) {
            const uint32_t sh = c == 0 ? 11 : c == 1 ? 5 : 0, m = c == 1 ? 63 : 31;
            P[0][y * 128 + x][c] = (uint8_t)(((t >> sh & m) * (1 - f) + (u >> sh & m) * f) * 255 / m + 0.5f);
        }
    }
    for (s = 128; s; s >>= 1, cur ^= 1) {
        uint16_t *const o = w + 3 + (s * s - 1) / 3;
        for (y = 0; y < s; y++) for (x = 0; x < s; x++) {
            const uint8_t *const q = P[cur][y * s + x];
            o[wall_at(x, y)] = (uint16_t)((q[0] * 31 + 127) / 255 << 11 | (q[1] * 63 + 127) / 255 << 5 | (q[2] * 31 + 127) / 255);
            if (!(x & 1) && !(y & 1) && s > 1) for (c = 0; c < 3; c++) P[!cur][y / 2 * (s / 2) + x / 2][c] = (uint8_t)((q[c] + q[c + 3] + q[s * 3 + c] + q[s * 3 + c + 3] + 2) / 4);
        }
    }
    __sync_synchronize(); wall[n] = w;
}
/* a junction about to go up: its small skies and walls are the whole ones from here on (tex_suelta gives back what it had) */
static void sky_whole(modelo_t *m)
{
    uint32_t i, k, s, n = 0, walls = 0;
    for (i = 0; wall[0] && i < m->ntex; i++) {
        tex_t *const t = m->texs + i;
        if (t->w != 32 || t->h != 32 || t->tam != 1056 || (t->fmt >> 8 & 3) != 3) continue;
        for (s = sky_sum(m->blob + t->off, 1056), k = 0; k < 5 && wall_of[k].small != s; k++) ;
        if (k == 5 || !wall[wall_of[k].wall] || pvr_mem_available() + ar_libre() < (2u << 20) || tex_guarda(m)) continue;
        t->w = t->h = 128; t->tam = WALL_BYTES; t->fmt = 0x201 | (t->fmt & 0xFC00); t->off = (uint32_t)((const uint8_t *)wall[wall_of[k].wall] - m->blob); walls++;
    }
    for (i = 0; sky_on && i < m->ntex; i++) {
        tex_t *const t = m->texs + i;
        if (t->w != 64 || t->h != 32 || t->tam != 1536 || (t->fmt >> 8 & 3) != 1) continue;
        for (s = sky_sum(m->blob + t->off, 1536), k = 0; k < SKIES && !(sky[k].d && sky[k].small == s); k++) ;
        if (k == SKIES || pvr_mem_available() + ar_libre() < (2u << 20) || tex_guarda(m)) continue;
        t->w = sky[k].t.w; t->h = sky[k].t.h; t->tam = sky[k].t.tam; t->fmt = (sky[k].t.fmt & 0xFF03FF) | (t->fmt & 0xFC00);
        t->off = (uint32_t)(sky[k].d - m->blob); n++;
    }
    if (n || walls) dbglog(DBG_INFO, "SKIES: %u whole, %u walls\n", (unsigned)n, (unsigned)walls);
}
