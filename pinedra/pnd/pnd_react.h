/* What 3.9.28 reads for the girl's reactions as cars are passed and for the "Rival" sign, REACC.DAT and CHRO.DAT, put together
   as the game asks for them (as tools/reacciones.py does for the disc): so the discs from before have them too, and the sign
   is in the language chosen. Her two gestures at a junction are only on the PS2 disc: XCHRO of MORE.DAT (ps2make.c) */
#define RE_ITEM 0xff0u                                          /* their numbers among EXTRAS.DAT's things: more than it can have */
static struct { uint8_t *d; uint32_t n; int ready; } re_f[2]; static int re_disc;   /* re_disc: the disc's own is wanted */
static const char RE_NAME[2][12] = { "REACC.DAT", "CHRO.DAT" };
static void re_add(uint8_t **to, uint32_t *n, const void *p, uint32_t bytes) { memcpy(*to + *n, p, bytes); *n += bytes; }
/* a HUD1 (tools/conv_hud.py) with one use of each of two files */
static uint8_t *re_hud(uint32_t *size)
{
    static const char *const F[2] = { "HAHUD.DAT", "C2CHUD.DAT" }, *const USE[2] = { "HA_CORAZON", "C2C_ETQR" };
    static const uint8_t EACH[5] = { 16, 24, 32, 40, 32 }; enum { TEX, SPR, GRP, PIECE, USED };
    uint8_t *f[2] = { NULL, NULL }, *part[5] = { NULL }, *dots = NULL, *o = NULL; uint32_t len[2], c[2][12], n[5] = { 0 }, at[7], nd = 0, k, i, j, u[2], room = 0, most = 0, ok = 0;
    for (k = 0; k < 2; k++) {
        if (!(f[k] = gd_carga(F[k], &len[k])) || len[k] < 48 || memcmp(f[k], "HUD1", 4)) goto out;
        memcpy(c[k], f[k], 48);
        for (i = 0; i < 5; i++) if (c[k][6 + i] > len[k] || c[k][1 + i] > (len[k] - c[k][6 + i]) / EACH[i]) goto out;
        for (u[k] = 0; u[k] < c[k][5] && strncmp((char *)f[k] + c[k][10] + 32 * u[k], USE[k], 16); u[k]++) ;
        if (u[k] == c[k][5]) goto out;
        most += c[k][4]; room += len[k];
    }
    for (i = 0; i < 5; i++) if (!(part[i] = calloc(most + 2, EACH[i]))) goto out;
    if (!(dots = malloc(room + 32 * most))) goto out;
    for (k = 0; k < 2; k++) {
        const uint8_t *const d = f[k]; uint16_t us[8], g[4], p[4], s[4]; uint32_t t[2]; int16_t *ms = NULL, *mt = NULL; uint8_t *q;
        memcpy(us, d + c[k][10] + 32 * u[k] + 16, 16); if (us[0] >= c[k][3]) goto out;
        memcpy(g, d + c[k][8] + 32 * us[0] + 16, 8); if ((uint32_t)g[1] + g[2] > c[k][4]) goto out;
        ms = malloc(2 * (c[k][2] + c[k][1] + 1)); if (!ms) goto out;
        mt = ms + c[k][2]; memset(ms, -1, 2 * (c[k][2] + c[k][1]));
        i = n[PIECE];
        for (j = g[1]; j < (uint32_t)g[1] + g[2]; j++) {
            q = part[PIECE] + 40 * n[PIECE]++; memcpy(q, d + c[k][9] + 40 * j, 40); memcpy(p, q, 8); if (p[2] >= c[k][2]) { free(ms); goto out; }
            if (ms[p[2]] < 0) {
                uint8_t *const r = part[SPR] + 24 * n[SPR]; memcpy(r, d + c[k][7] + 24 * p[2], 24); memcpy(s, r, 8); if (s[0] >= c[k][1]) { free(ms); goto out; }
                if (mt[s[0]] < 0) {
                    uint8_t *const x = part[TEX] + 16 * n[TEX]; memcpy(x, d + c[k][6] + 16 * s[0], 16); memcpy(t, x + 8, 8);
                    if (t[0] > len[k] || t[1] > len[k] - t[0]) { free(ms); goto out; }
                    memcpy(dots + nd, d + t[0], t[1]); t[0] = nd; memcpy(x + 8, t, 4); nd += t[1]; while (nd & 31) dots[nd++] = 0;
                    mt[s[0]] = (int16_t)n[TEX]++;
                }
                s[0] = (uint16_t)mt[s[0]]; memcpy(r, s, 2); ms[p[2]] = (int16_t)n[SPR]++;
            }
            p[0] = (uint16_t)n[GRP]; p[2] = (uint16_t)ms[p[2]]; memcpy(q, p, 8);
        }
        free(ms);
        q = part[GRP] + 32 * n[GRP]; memcpy(q, d + c[k][8] + 32 * us[0], 32); g[1] = (uint16_t)i; g[3] = 0; memcpy(q + 16, g, 8); memset(q + 28, 0, 4);
        q = part[USED] + 32 * n[USED]++; memcpy(q, d + c[k][10] + 32 * u[k], 32); us[0] = (uint16_t)n[GRP]++; us[1] = 0xffff; memcpy(q + 16, us, 4);
    }
    for (at[0] = 48, i = 0; i < 5; i++) at[i + 1] = at[i] + EACH[i] * n[i];
    at[6] = (at[5] + 16 + 31) & ~31u;
    if (!(o = calloc(1, at[6] + nd + 32))) goto out;
    memcpy(o, "HUD1", 4); memcpy(o + 4, n, 20); memcpy(o + 24, at, 24);
    for (i = 0; i < n[TEX]; i++) { uint32_t t; memcpy(&t, part[TEX] + 16 * i + 8, 4); t += at[6]; memcpy(part[TEX] + 16 * i + 8, &t, 4); }
    for (i = 0; i < 5; i++) memcpy(o + at[i], part[i], EACH[i] * n[i]);
    memset(o + at[5], 0xff, 16); memcpy(o + at[6], dots, nd); *size = at[6] + nd; ok = 1;
out:
    for (i = 0; i < 5; i++) free(part[i]);
    free(dots); free(f[0]); free(f[1]);
    return ok ? o : NULL;
}
/* an RBH1 as CHRH.DAT with those four movements, from the disc's CHRO.DAT, CHRH.DAT and the PS2 disc's */
static uint8_t *re_moves(uint32_t *size)
{
    static const uint32_t KEY[4] = { 0x6003f, 0x22000e, 0x220011, 0x260005 }; uint8_t *f[3] = { NULL, NULL, NULL }, *o = NULL; uint32_t len[3] = { 0 }, n = 0, m, i, k, s, h[6], room = 80; uint8_t e[4][24]; const uint8_t *from[4];
    static uint8_t more[65536]; const char *const own = getenv("PND_MORE"); const struct ex_item *t = NULL; uint32_t h0[2];
    const int fd = open(own ? own : "MORE.DAT", O_RDONLY | O_CLOEXEC); const ssize_t have = fd < 0 ? 0 : read(fd, more, sizeof more);
    if (fd >= 0) close(fd);
    memcpy(h0, more, 8); if (have > 32 && !memcmp(more, "EXT1", 4) && h0[1] && h0[1] < 64 && 8 + h0[1] * sizeof *t <= (size_t)have) t = ex_in(more, "XCHRO");
    re_disc = 1; f[0] = gd_carga("CHRO.DAT", &len[0]); re_disc = 0; f[1] = gd_carga("CHRH.DAT", &len[1]);
    if (t && t->at <= (size_t)have && t->bytes <= (size_t)have - t->at && (f[2] = malloc(t->bytes))) { memcpy(f[2], more + t->at, t->bytes); len[2] = t->bytes; }
    if (!f[1] || len[1] < 80) goto out;
    for (k = 0; k < 4; k++) for (s = 0; s < 3; s++) {
        if (len[s] < 80 || memcmp(f[s], "RBH1", 4)) continue;
        for (memcpy(&m, f[s] + 4, 4), i = 0; i < m && 80 + 24 * (i + 1) <= len[s]; i++) {
            memcpy(h, f[s] + 80 + 24 * i, 24);
            if (h[0] == KEY[k] && h[2] <= len[s] && h[3] <= len[s] - h[2] && h[4] <= len[s] && h[5] <= len[s] - h[4]) break;
        }
        if (i == m || 80 + 24 * (i + 1) > len[s]) continue;
        memcpy(e[n], h, 24); from[n++] = f[s]; room += 24 + h[3] + h[5] + 8; break;
    }
    if (!(o = calloc(1, room))) goto out;
    memcpy(o, "RBH1", 4); memcpy(o + 4, &n, 4); memcpy(o + 8, f[1] + 8, 72); *size = 80 + 24 * n;
    for (i = 0; i < n; i++) {
        memcpy(h, e[i], 24); *size = (*size + 3) & ~3u; m = *size; re_add(&o, size, from[i] + h[2], h[3]); h[2] = m;
        *size = (*size + 1) & ~1u; m = *size; re_add(&o, size, from[i] + h[4], h[5]); h[4] = m; memcpy(o + 80 + 24 * i, h, 24);
    }
out:
    for (i = 0; i < 3; i++) free(f[i]);
    return o;
}
static int re_find(const char *name, uint32_t *lba, uint32_t *size)     /* 0: as the disc has it, if it does */
{
    int k; for (k = 0; k < 2 && strcmp(name, RE_NAME[k]); k++) ;
    if (k == 2 || re_disc) return 0;
    if (!re_f[k].ready) {
        re_f[k].ready = 1; re_f[k].d = k ? re_moves(&re_f[k].n) : re_hud(&re_f[k].n);
        dbglog(DBG_INFO, "REACT: %s, %u bytes%s\n", name, (unsigned)re_f[k].n, re_f[k].d ? "" : " (the disc's)");
    }
    if (!re_f[k].d) return 0;
    *lba = PND_EXTRA | (RE_ITEM + (uint32_t)k) << 16; *size = re_f[k].n; return 1;
}
static int re_read(int k, uint32_t from, void *to, uint32_t n)
{
    const uint32_t have = from >= re_f[k].n ? 0 : re_f[k].n - from < n ? re_f[k].n - from : n;
    memcpy(to, re_f[k].d + from, have); memset((char *)to + have, 0, n - have); return ERR_OK;
}
