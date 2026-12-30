/* EXTRAS.DAT: what the original has and the Dreamcast disc has not, taken from the player's own PS2 disc by
   tools/extras (ps2make.c on the MiSTer, ps2_extras.py on a PC). Read while the game starts; without the file, or with a broken one, nothing here happens */
#include <fcntl.h>
#include <pthread.h>
#include <sys/stat.h>
#include "sprani.h"
struct ex_item { char name[12]; uint32_t at, bytes; };
#define EX_TEX 32                                               /* textures of a model, at most */
#define EX_RAD (3.14159265f / 180.0f)
typedef struct { modelo_t m; const uint8_t *px[EX_TEX]; uint32_t key, up; float c[3], r; } ex_t;   /* up: textures already there: it shows once all are */
enum { EX_SIGN, EX_GATE, EX_SHUT, EX_THING, EX_CREW = EX_THING + 4, EX_N = EX_CREW + 7 };   /* (up to 4 different things placed on a stage) */
static ex_t ex_m[EX_N]; static const uint8_t *ex_data; static volatile int ex_on;
struct ex_place { char model[8]; uint32_t kind; float start, speed, m[4][3]; };   /* m: axes and place, in the stage */
enum { EX_TURNS = 1, EX_MOON, EX_LAST, EX_CONE, EX_STARS };     /* turns on itself; goes with the car; only at a last stage, near its goal; a cone; pieces of the sky that move */
#define EX_PLACES 64
static const struct ex_place *ex_pl; static uint32_t ex_pln; static uint8_t ex_pm[EX_PLACES];   /* the stage's, and the model of each */
static float ex_time, ex_fade; static uint64_t ex_us;           /* 60ths of a second, but for the pauses */
static const float ex_moon[16] = { 0, 0, 0, 0, 0, 0, 0.18f, 0.18f, 0.18f, 0.18f, 0.18f, 0.18f };
static const float ex_seat[16] = { 0.3f, 0.3f, 0.3f, 0, 0, 0, 0.7f, 0.7f, 0.7f, 0.7f, 0.7f, 0.7f, 54, 211 };   /* as the converter lights the rivals' cars */

static uint32_t ex_head(const uint32_t *h) { return (56 + h[4] * sizeof(tex_t) + h[0] * sizeof(malla_t) + h[1] * sizeof(vert_t) + h[2] * h[3] * 4 + 31) & ~31u; }
/* a strip whose vertices move, as the disc has it: where its node is, if that one faces the camera; its first vertex. A node:
   a bit for each section of the road where the original draws it. A vertex: a place for each of 4 frames, of which many
   count; after those, a colour for each */
struct ex_strip { float at[3]; uint32_t v0; uint16_t n, node; uint8_t kind, many, own, faces; };   /* own: with colours of its own */
struct ex_strips { uint32_t strips, verts, nodes, sections; struct ex_strip s[]; };
#define EX_KINDS 128
#define EX_WORDS(d) (((d)->sections + 31) / 32)
#define EX_GOAL 0xffff                                          /* instead of a node: drawn once the goal is reached */
#define EX_NEVER 0xfffe                                         /* never drawn */
static int ex_strips_good(const struct ex_strips *d, uint32_t bytes)
{
    const struct ex_strip *t = d->s; uint32_t i;
    if (bytes < sizeof *d || d->strips > 65535 || d->verts > 65535 || d->nodes > 65535 || !d->sections || d->sections > 5000 ||
        bytes != sizeof *d + d->strips * sizeof *t + d->nodes * EX_WORDS(d) * 4 + d->verts * 64) return 0;
    for (i = 0; i < d->strips; i++, t++)
        if (t->n < 3 || t->v0 > d->verts || t->n > d->verts - t->v0 || (t->node >= d->nodes && t->node < EX_NEVER) || t->kind >= EX_KINDS || t->many < 1 || t->many > 4) return 0;
    return 1;
}
static int ex_kinds_good(const uint32_t *d, uint32_t words)     /* groups of {first, how many share the values, values, the values} */
{
    uint32_t k = words ? d[0] : 0, p = 1;
    for (; k--; p += 3 + d[p + 2]) if (p + 3 > words || d[p + 2] > words - p - 3 || !d[p + 2] || !d[p + 1] || d[p] + d[p + 1] > EX_KINDS) return 0;
    return words > 0;
}
static int ex_good(const uint8_t *d, size_t n, size_t whole)    /* nothing in it leads out of the file; n: how much of it is in memory */
{
    const struct ex_item *t = (const void *)(d + 8); uint32_t k, i, h[13];
    if (n < 8 || memcmp(d, "EXT1", 4) || (k = ((const uint32_t *)d)[1]) > 4096 || 8 + k * sizeof *t > n) return 0;
    for (; k--; t++) {
        const uint8_t *const s = d + t->at; const tex_t *x; const malla_t *g; uint32_t rest;
        if (t->name[0] == 'X') { if ((t->at & 31) || t->at > whole || t->bytes > whole - t->at || !t->bytes) return 0; else continue; }
        if ((t->at & 31) || t->at > n || t->bytes > n - t->at) return 0;
        if (t->name[0] == 'P' && (t->bytes < 4 || *(const uint32_t *)s > EX_PLACES || t->bytes != 4 + *(const uint32_t *)s * sizeof(struct ex_place))) return 0;
        if (t->name[0] == 'V' && !ex_strips_good((const void *)s, t->bytes)) return 0;
        if (t->name[0] == 'A' && (t->bytes < 32 || *(const uint32_t *)s > 65535 || t->bytes != 16 + 16 * *(const uint32_t *)s || ((const uint32_t *)s)[1] - 1000 > 47000 || ((const uint32_t *)s)[2] > 0x3fff || ((const uint32_t *)s)[3] > 1)) return 0;
        if (!strcmp(t->name, "WON") && t->bytes != 9 * 16) return 0;
        if (!strcmp(t->name, "MOVES") && !ex_kinds_good((const void *)s, t->bytes / 4)) return 0;
        if (t->bytes < 56 || memcmp(s, "ORD7", 4)) continue;
        memcpy(h, s + 4, sizeof h);
        if (h[0] > 65536 || h[1] > 1 << 20 || h[2] > 65536 || h[3] != 12 || h[4] > EX_TEX || h[5] || h[9] != h[0] || ex_head(h) > t->bytes) return 0;
        for (i = 5; i < 9; i++) if (h[i] > h[i + 1]) return 0;
        rest = t->bytes - ex_head(h); x = (const void *)(s + 56); g = (const void *)(x + h[4]);
        for (i = 0; i < h[4]; i++, x++)
            if (!(x->fmt >> 31) && ((x->fmt & 0xff) > 2 || x->lista > 2 || x->w > 1024 || x->h > 1024 || x->tam != x->w * x->h * 2 || (x->tam & 31) || x->off > rest || x->tam > rest - x->off)) return 0;
        for (i = 0; i < h[0]; i++, g++)
            if (g->v0 > h[1] || g->n > h[1] - g->v0 || g->tex >= (int)h[4] || (g->nodo & 0xffff) >= h[2]) return 0;
    }
    return 1;
}
static int ex_fd = -1;
//static volatile int ex_done;                                  /* pnd_make.h */
static int ex_part(int fd, void *to, size_t n, off_t at)
{
    while (n) { const ssize_t r = pread(fd, to, n, at); if (r <= 0) return 0; to = (char *)to + r; n -= (size_t)r; at += r; }
    return 1;
}
/* a file like this one: its descriptor (-1: there is none, -2: it is not good). data: its table and its things, but those whose
   name begins with X, the last ones, stay in the file */
static int ex_open(const char *name, const uint8_t **data)
{
    struct stat st; struct ex_item t; uint32_t h[2], k; uint8_t *d = NULL; size_t n; const int fd = open(name, O_RDONLY | O_CLOEXEC);
    if (fd < 0) return -1;
    if (!fstat(fd, &st) && st.st_size < 1 << 28 && ex_part(fd, h, 8, 0) && h[1] <= 4096) {
        for (n = (size_t)st.st_size, k = 0; k < h[1] && ex_part(fd, &t, sizeof t, 8 + (off_t)k * (off_t)sizeof t); k++) if (t.name[0] == 'X' && t.at < n) n = t.at;
        if (k == h[1] && n < 64 << 20 && (d = memalign(32, n)) && ex_part(fd, d, n, 0) && ex_good(d, n, (size_t)st.st_size)) { *data = d; return fd; }
        free(d);
    }
    close(fd); return -2;
}
static const struct ex_item *ex_find(const char *name);
static void *ex_read(void *name)
{
    int i;
    ex_fd = ex_open(name, &ex_data);
    for (i = 0; ex_fd >= 0 && i < 2 && !(getenv("PND_WALLS") && getenv("PND_WALLS")[0] == '0'); i++) {
        const struct ex_item *const t = ex_find(i ? "WALL2" : "WALL1");
        if (t && t->bytes > 8 && t->bytes == 8 + 2 * ((const uint32_t *)(ex_data + t->at))[0] * ((const uint32_t *)(ex_data + t->at))[1]) wall_make(i, (const uint32_t *)(ex_data + t->at));
    }
    if (ex_fd >= 0 && !(getenv("PND_REFLECT") && getenv("PND_REFLECT")[0] == '0')) env_fd = ex_open(getenv("PND_REFLECT") ? getenv("PND_REFLECT") : "REFLECT.DAT", &env_data);
    if (ex_fd >= 0) { __sync_synchronize(); ex_on = 1; }
    dbglog(DBG_INFO, "EXTRAS: %s\n", ex_on ? "read" : ex_fd == -1 ? "none" : "not good: left aside");
//    ex_done = 1;              /* pnd_make.h */
    return NULL;
}
static void ex_sound(int id); static void ex_say(int id, int ch);
static void ex_start(void)
{
    pthread_t t; char *const name = getenv("PND_EXTRAS") ? getenv("PND_EXTRAS") : "EXTRAS.DAT";
    if (!pthread_create(&t, NULL, ex_read, name)) pthread_detach(t);
    sfx_ps2 = ex_sound; sfx_ps2_voz = ex_say;
}
static uint32_t ex_vram(void)                                   /* kept out of the course's zone: they, the endings (up to 850 KB) and, from the first race on, the car's reflection */
{
    return ex_on ? 1152 * 1024 + (env_data && !env_tv[0] ? ENV_BUFS * (sizeof env_mem + 64) : 0) : 0;
}
static const struct ex_item *ex_in(const uint8_t *d, const char *name)
{
    const struct ex_item *t = (const void *)(d + 8); uint32_t k = ((const uint32_t *)d)[1];
    for (; k--; t++) if (!strncmp(t->name, name, sizeof t->name)) return t;
    return NULL;
}
static const struct ex_item *ex_find(const char *name) { return ex_in(ex_data, name); }
static int env_item(int seg, uint32_t *bytes, off_t *at)         /* pnd_env.h: the simplified stage, in REFLECT.DAT */
{
    char name[12]; const struct ex_item *t; snprintf(name, sizeof name, "XENV%02u", (unsigned)seg % 100u);
    if (!ex_on || !env_data || !(t = ex_in(env_data, name))) return -1;
    *bytes = t->bytes; *at = (off_t)t->at; return env_fd;
}
#include "pnd_vox.h"
/* ---- the languages: LANG_EN.DAT and the others (tools/languages.py) have the disc's files that carry texts or voices as each
   language has them, and the grades and voices of EXTRAS.DAT. Chosen in Options, kept beside the game's saves;
   until then English, where it is there, else the disc's own */
static const char LA[5][3] = { "EN", "FR", "DE", "IT", "ES" };
static struct { const uint8_t *data; int fd; } la_f[2];         /* the texts' and the voices'; without data, as the disc has them */
static int la_all, la_said, la_now[2], la_done;                 /* a bit for each there is: texts, voices */
//static int la_own = 4;                                       /* pnd_make.h */
static const char *la_name(char *to, size_t n, int k) { const char *const d = getenv("PND_LANGS"); snprintf(to, n, "%s/LANG_%s.DAT", d ? d : ".", LA[k]); return to; }
static const char *la_choice(char *to, size_t n) { const char *const d = getenv("PND_SAVES"); snprintf(to, n, "%s/language", d ? d : "."); return to; }
static int la_speaks(const char *file)                          /* whether that one has voices too: the installer's have none */
{
    struct ex_item t; uint32_t h[2], k; int yes = 0; const int fd = open(file, O_RDONLY | O_CLOEXEC);
    if (fd >= 0 && ex_part(fd, h, 8, 0)) for (k = 0; k < h[1] && k <= 4096 && !yes && ex_part(fd, &t, sizeof t, 8 + (off_t)k * (off_t)sizeof t); k++) yes = !strncmp(t.name, "XVOCES", 12);
    if (fd >= 0) close(fd);
    return yes;
}
static void la_start(void)                                      /* when the first file of the disc is asked for */
{
    static const char *const OWN[5] = { "ENGLISHC", "FRENCH", "GERMAN", "ITALIAN", "SPANISH" }; static uint8_t b[2048] __attribute__((aligned(32)));
    char name[512], want[2][4] = { "", "" }; uint32_t lba, size; int i, k, own = 4; FILE *f;
    la_done = 1;
    if (!gd_busca("VOCES.DAT", &lba, &size) && !gd_lee(lba, 1, b)) for (i = 0; i < 5; i++) if (!strncmp((const char *)b + 24, OWN[i], 8)) own = i;
//    la_own = own;             /* pnd_make.h */
    for (i = 0; i < 5; i++) if (i == own || !access(la_name(name, sizeof name, i), R_OK)) la_all |= 1 << i;
    vox_open(); la_said = vox_fd >= 0 ? 31 : 1 << own;
    for (i = 0; i < 5 && vox_fd < 0; i++) if (la_all >> i & 1 && la_speaks(la_name(name, sizeof name, i))) la_said |= 1 << i;
    if ((f = fopen(la_choice(name, sizeof name), "r"))) { if (fscanf(f, "%3s %3s", want[0], want[1]) != 2) want[0][0] = 0; fclose(f); }
    for (k = 0; k < 2; k++) {
        for (la_now[k] = la_all & 1 && (!k || (la_said & 1 && !la_now[0])) ? 0 : own, i = 0; i < 5; i++) if (!strcmp(want[k], LA[i]) && (k ? la_said : la_all) >> i & 1) la_now[k] = i;
        if (k && vox_fd >= 0) { pthread_t t; if (!pthread_create(&t, NULL, vox_loose, (void *)(intptr_t)la_now[1])) pthread_detach(t); break; }
        if (k && la_now[1] == la_now[0]) la_f[1] = la_f[0];
        else if ((la_f[k].fd = ex_open(la_name(name, sizeof name, la_now[k]), &la_f[k].data)) == -2) { la_all &= ~(1 << la_now[k]) | 1 << own; la_said &= vox_fd >= 0 ? 31 : la_all | 1 << own; }
        if (!la_f[k].data) la_now[k] = own;
    }
    dbglog(DBG_INFO, "LANG: the disc's %s; texts %s%s, voices %s%s, of %x\n", LA[own], LA[la_now[0]], la_f[0].data ? "" : " (the disc's)", LA[la_now[1]], vox_fd >= 0 ? " (the image's)" : la_f[1].data ? "" : " (the disc's)", (unsigned)la_all);
}
void pnd_again(void);
int pnd_idiomas(void) { return (la_all & (la_all - 1)) | (la_said & (la_said - 1)); }
int pnd_idioma_hay(int voices) { return voices ? la_said : la_all; }
int pnd_idioma(int voices) { return la_now[voices]; }
int pnd_sufijo(int place) { return la_now[0] ? (place == 1 ? 0 : 3) : place / 10 % 10 == 1 || (place - 1) % 10 > 2 ? 3 : (place - 1) % 10; }   /* 0x1c0268 */
static const char *pnd_voces(const char *file)                  /* in English OUTRUN2 SP has voices of its own (0x11f048) */
{
    static const char *const SP[3][2] = { { "VOCES.DAT", "VOCESS.DAT" }, { "VOCESH.DAT", "VOCESHS.DAT" }, { "VOCESHC.DAT", "VOCESHCS.DAT" } }; uint32_t lba, size; int i;
    for (i = 0; juego_sp && i < 3; i++) if (!strcmp(file, SP[i][0]) && pnd_extra_busca(SP[i][1], &lba, &size)) return SP[i][1];
    return file;
}
void pnd_idioma_pon(int texts, int voices)                      /* kept, and the game starts again: it reads its files as it starts */
{
    char name[512]; FILE *f;
    if ((texts == la_now[0] && voices == la_now[1]) || !(f = fopen(la_choice(name, sizeof name), "w"))) return;
    fprintf(f, "%s %s\n", LA[texts], LA[voices]); fflush(f); fsync(fileno(f)); fclose(f);
    pvr_wait_ready(); pnd_again();
}
static const void *ex_own(const char *name, int voice)          /* a thing in memory, in the language chosen if it is there */
{
    const struct ex_item *t; const void *v;
    if (voice && (v = vox_voice(name, la_now[1]))) return v;
    if (la_f[voice].data && (t = ex_in(la_f[voice].data, name))) return la_f[voice].data + t->at;
    return ex_on && (t = ex_find(name)) ? ex_data + t->at : NULL;
}
/* OUTRUN2 SP's own game: the ending of Heart Attack and of the time attack (0x19bae0), which the Dreamcast skips. ex_end: its
   number, +0x40 with the American girl; -1: one of the disc's */
static int ex_end = -1;
int pnd_final(int mode, int preset, int place)
{
    static const uint8_t best[2][10] = { { 5, 3, 9, 0xd, 0xb, 0x17, 0x18, 0x19, 0x16, 0x23 }, { 0x1a, 0x1b, 0x1c, 0x1e, 0x23, 0x1a, 0x1b, 0x1c, 0x1e, 0x25 } };
    const int far = preset == 0 || preset == 2; uint8_t g[5]; char name[12]; int n = -1;
    ex_end = -1; if (!ex_on || place < 0 || place > 9) return 0;
    if (mode == 2) {                                            /* by the mean of the five stages' grades */
        const int mean = infarto_notas(g); n = 0x40 + (mean < 3 ? (far ? 0x21 : 0) : mean < 6 ? (far ? 0x24 : 1) : best[mean > 6 && far][place]);
    } else if (mode == 0) {                                     /* 0x200128: among the five best times or not */
        uint32_t best5 = preset >= 2 ? 880000 : 290000;
        if (rksp_hay()) memcpy(&best5, rksp_tablas() + rksp_tabla(0, preset, place % 5, fsp_manual() & 1, fsp_config() > 0) + 4 * 16 + 4, 4);
        n = ((uint32_t)cuadros_ms(crono) < best5 ? 0xf : 0xe) + (0x2b5 >> place & 1 ? 0 : 0x40);
    }
    snprintf(name, sizeof name, "XFINAL%02X", (unsigned)n & 0xff); if (n < 0 || !ex_find(name)) return 0;
    ex_end = n; return 1;
}
/* The engine reads its files from the disc by their name: those of the languages, the 2D scenes XGnn, COCHE15 to 29 and an
   ending's come from here, in sectors from PND_EXTRA on (then which file, 2 bits, 3 those of pnd_vox.h; which of its things, 12; the sector, 16) */
#include "pnd_react.h"
int pnd_extra_busca(const char *name, uint32_t *lba, uint32_t *size)
{
    char own[12]; const struct ex_item *t = NULL; const uint8_t *d = NULL; const int end = ex_end >= 0 && !strncmp(name, "FIN", 3); int f, k;
    if (!la_done) la_start();
    if (re_find(name, lba, size)) return 1;
    if (name[0] == 'X') snprintf(own, sizeof own, "%s", name);
    else if (end && (!strcmp(name, "FINAL.DAT") || !strcmp(name, "FINPROP.DAT"))) snprintf(own, sizeof own, "X%.5s%02X", name, (unsigned)ex_end);
    else snprintf(own, sizeof own, "X%.*s", (int)strcspn(name, "."), name);
    f = strncmp(name, "VOCES", 5) ? 1 : 2;
    if (f == 2 && (k = vox_find(own + 1, la_now[1])) >= 0) {
        if (strcmp(own, "XVOCESM")) vox_ahead(k);                /* (that one is read a bank at a time) */
        *lba = PND_EXTRA | 3u << 28 | (uint32_t)k << 16; *size = vox_own.f[k].size; return 1;
    }
    if ((d = la_f[f - 1].data)) t = ex_in(d, own);
    if (!t && ex_on && (end || !strncmp(name, "XG", 2) || !strncmp(name, "COCHE1", 6) || !strncmp(name, "COCHE2", 6))) f = 0, d = ex_data, t = ex_in(d, own);
    if (!t) return 0;
    *lba = PND_EXTRA | (uint32_t)f << 28 | (uint32_t)(t - (const struct ex_item *)(d + 8)) << 16; *size = t->bytes; return 1;
}
int pnd_musica(int n, uint32_t *lba, uint32_t *size)            /* a song in the image: 16 KB of its left side, 16 of the right, and so on */
{
    if (!la_done) la_start();
    if (vox_fd < 0 || n < 0 || n >= 67 || !vox_own.song[n][0]) return 0;
    *lba = VOX_IMAGE | vox_own.song[n][0]; *size = vox_own.song[n][1]; return 1;
}
int pnd_image(void) { if (!la_done) la_start(); return vox_fd; }
int pnd_extra_lee(uint32_t lba, size_t sectors, void *to)
{
    if (lba & VOX_IMAGE) return ex_part(vox_fd, to, sectors * 2048, (off_t)(lba & ~VOX_IMAGE) * 2048) ? ERR_OK : ERR_SYS;
    if ((lba >> 28 & 3) == 3) return vox_read(lba >> 16 & 0xfff, (lba & 0xffff) * 2048, to, sectors * 2048) ? ERR_OK : ERR_SYS;
    if ((lba >> 16 & 0x3fff) >= RE_ITEM && !(lba >> 28 & 3)) return re_read((int)((lba >> 16 & 0xfff) - RE_ITEM), (lba & 0xffff) * 2048, to, (uint32_t)sectors * 2048);
    const int f = lba >> 28 & 3; const struct ex_item *const t = (const struct ex_item *)((f ? la_f[f - 1].data : ex_data) + 8) + (lba >> 16 & 0xfff);
    const size_t from = (size_t)(lba & 0xffff) * 2048, want = sectors * 2048, have = from >= t->bytes ? 0 : t->bytes - from < want ? t->bytes - from : want;
    memset((char *)to + have, 0, want - have); return ex_part(f ? la_f[f - 1].fd : ex_fd, to, have, t->at + (off_t)from) ? ERR_OK : ERR_SYS;
}
/* ---- the PS2's effects, by its numbers (+0x8000: silence it): each goes to the sound memory the first time it is asked for */
#define EX_CHANS 10
static struct { int id, ch; uint64_t end; } ex_ch[EX_CHANS]; static struct { int id; uint32_t at; } ex_smp[192]; static int ex_smps, ex_loop, ex_quiet;
static const uint32_t *ex_sample(int id, uint32_t *at)          /* its header; at: where it is in the mixer's memory */
{
    const uint32_t *h; char name[12]; int i;
    sprintf(name, "A%x", id); if (!sfx_ok || !(h = ex_own(name, 1))) return NULL;
    for (i = 0; i < ex_smps && ex_smp[i].id != id; i++) ;
    if (i == ex_smps) { if (i == sizeof ex_smp / sizeof *ex_smp || !(ex_smp[i].at = sfx_muestra_sube(h + 4, h[0] * 16))) return NULL; ex_smp[i].id = id; ex_smps++; }
    *at = ex_smp[i].at; return h;
}
static void ex_sound(int id)
{
    const uint64_t now = timer_us_gettime64(); const uint32_t *h; uint32_t at; int i, j = 0, k;
    if (id & 0x8000) {
        id &= 0x7fff; if (ex_loop == id) ex_loop = 0;
        for (i = 0; i < EX_CHANS; i++) if (ex_ch[i].id == id && ex_ch[i].end > now) { sfx_canal_calla(ex_ch[i].ch - 1); ex_ch[i].end = 1; }
        return;
    }
    if (!(h = ex_sample(id, &at))) return;
    for (k = 1; k < EX_CHANS; k++) if (ex_ch[k].end < ex_ch[j].end) j = k;
    if (ex_ch[j].ch < 1 && (ex_ch[j].ch = sfx_canal_nuevo() + 1) < 1) return;
    sfx_muestra_ps2(ex_ch[j].ch - 1, at, h[0] * 28, h[1], (int)h[2], (int)h[3]);
    ex_ch[j].id = id; ex_ch[j].end = h[3] ? ~0ull : now + h[0] * 28ull * 1000000 / h[1]; if (h[3]) ex_loop = id;
}
/* what the girl says in C2C's missions and the port's disc lacks (PERR.PAK and TRC.PAK); ch: the voices' channel */
static void ex_say(int id, int ch)
{
    static const uint16_t PLACE[7] = { 0x20d, 0x1f8, 0x1f7, 0x1f6, 0x1f5, 0x1f4, 0x1f3 };   /* 0x35c760 */
    const rival_mision_t *const m = variante == 6 ? rival_mis() : NULL; const uint32_t *h; uint32_t at; int g;
    if (!m) return;
    if (id == 0x154) id = 0x1e4;                                /* game over, 0x1a0580 */
    else if (id == 0x155) id = m->tipo == 1 ? 0x1f0 : m->tipo == 6 ? 0x216 : 0x1e3;     /* the time is up, 0x19f338 */
    else if (id == 0x16c) id = 0x1e5;                           /* a checkpoint, 0x1be7b0 */
    else if (id == 0x16b) {                                     /* the goal, 0x19e76c and 0x19f15c */
        if (m->tipo == 2 || m->tipo == 3 || m->tipo == 6) return;
        g = mision_nota(); if (g < 1 && rival_total() < 7) g = 7 - rival_total();
        id = m->tipo == 1 && mision_nota() < 1 ? 0x1f0 : PLACE[g < 0 || g > 6 ? 0 : g];
    }
    if ((h = ex_sample(id, &at))) sfx_muestra_ps2(ch, at, h[0] * 28, h[1], (int)h[2], 0);
}
/* 0x175250...: what each set of objects over a junction sounds like, a step each call: from a frame, every so many, until another; -1: gone */
static void ex_fly(int set)
{
    static const struct { uint8_t set, id; uint16_t from, every, until; } S[] = { { 1, 0x84, 0, 0, 400 }, { 2, 0x83, 0, 25, 0 }, { 3, 0x86, 0, 0, 0 }, { 5, 0x89, 0, 0, 0 },
        { 6, 0x8b, 0, 80, 272 }, { 6, 0x8a, 0, 140, 272 }, { 7, 0x8d, 0, 0, 0 }, { 7, 0x8c, 0, 200, 600 }, { 7, 0x8c, 320, 0, 0 }, { 8, 0x8e, 0, 0, 0 }, { 10, 0x90, 0, 0, 0 },
        { 10, 0x8f, 200, 100, 301 }, { 11, 0x8b, 0, 100, 300 }, { 11, 0x91, 0, 160, 300 }, { 12, 0x85, 0, 0, 0 }, { 13, 0x88, 0, 100, 340 }, { 13, 0x87, 0, 160, 340 } };
    static int t; uint32_t i;
    if (set < 0) {                                              /* its bank goes, and that silences what of it still sounds (SOUNDCD.IRX 0x2dac) */
        for (i = 0x83; t && i <= 0x91; i++) ex_sound(0x8000 | (int)i);
        t = 0; return;
    }
    for (i = 0; i < sizeof S / sizeof *S; i++) {
        if (S[i].set != set) continue;
        if (S[i].until && t >= S[i].until) { if (t == S[i].until && !S[i].every) ex_sound(0x8000 | S[i].id); }
        else if (t == S[i].from || (S[i].every && t > S[i].from && (t - S[i].from) % S[i].every == 0)) ex_sound(S[i].id);
    }
    t++;
}
static void ex_free(ex_t *e)
{
    uint32_t i;
    if (e->m.datos) {
        pvr_strips_read();
        for (i = 0; i < e->up; i++) pvr_mem_free(e->m.tv[i]);
        free(e->m.tv); free(e->m.cabs[0]); free(e->m.cabs[1]); free(e->m.datos);
    }
    memset(e, 0, sizeof *e);
}
static void ex_out(void) { ex_t *e; for (e = ex_m; e < ex_m + EX_N; e++) ex_free(e); }
/* a model of the file: a copy of all but its pixels, lit with L (the file has normals for colours) */
static void ex_load(ex_t *e, const char *name, const float *L)
{
    const struct ex_item *const t = ex_find(name); modelo_t *const m = &e->m;
    const float cp = cosf(L[12] * EX_RAD), d[3] = { -cp * sinf(L[13] * EX_RAD), sinf(L[12] * EX_RAD), -cp * cosf(L[13] * EX_RAD) };
    float lo[3] = { 1e9f, 1e9f, 1e9f }, hi[3] = { -1e9f, -1e9f, -1e9f }; uint32_t h[13], i, j; int k;
    if (!t || t->bytes < 56) return;
    memcpy(h, ex_data + t->at + 4, sizeof h);
    m->datos = memalign(32, ex_head(h)); m->tv = calloc(h[4] + 1, sizeof(pvr_ptr_t));
    for (k = 0; k < 2; k++) m->cabs[k] = memalign(32, (h[4] + 1) * sizeof(pvr_poly_hdr_t));
    if (!m->datos || !m->tv || !m->cabs[0] || !m->cabs[1]) { ex_free(e); return; }
    memcpy(m->datos, ex_data + t->at, ex_head(h));
    m->nmallas = h[0]; m->nvert = h[1]; m->nruta = h[2]; m->paso_ruta = h[3]; m->ntex = h[4]; memcpy(m->inicio, h + 5, sizeof m->inicio);
    m->texs = (tex_t *)(m->datos + 56); m->mallas = (malla_t *)(m->texs + m->ntex); m->verts = (vert_t *)(m->mallas + m->nmallas);
    m->ruta = (float *)(m->verts + m->nvert);
    for (i = 0; i < m->ntex; i++) e->px[i] = ex_data + t->at + ex_head(h) + m->texs[i].off;
    for (i = 0; i < m->nmallas; i++) {
        const float *const w = m->ruta + 12 * (m->mallas[i].nodo & 0xffff); vert_t *v = m->verts + m->mallas[i].v0;   /* w: its material */
        for (j = 0; j < m->mallas[i].n; j++, v++) {
            const float n = ((int)(v->c >> 16 & 255) - 128) / 127.0f * d[0] + ((int)(v->c >> 8 & 255) - 128) / 127.0f * d[1] + ((int)(v->c & 255) - 128) / 127.0f * d[2];
            uint32_t c = v->c >> 24;
            for (k = 0; w[10] != 0 && k < 3; k++) {
                float q = w[k] * L[k] * (n > 0 ? n : 0) + w[3 + k] * (L[9 + k] + (L[6 + k] - L[9 + k]) * (1 + n) / 2) + w[6 + k];
                c = c << 8 | (uint32_t)(255 * (q < 0 ? 0 : q > 1 ? 1 : q));
            }
            if (w[10] != 0) v->c = c;
            for (k = 0; k < 3; k++) { const float q = (&v->x)[k]; if (q < lo[k]) lo[k] = q; if (q > hi[k]) hi[k] = q; }
        }
    }
    for (k = 0; k < 3; k++) { e->c[k] = (lo[k] + hi[k]) / 2; e->r += (hi[k] - lo[k]) * (hi[k] - lo[k]) / 4; }
    e->r = sqrtf(e->r);
}
/* 1cfa40: in the missions and the time attack a junction with a single stage behind it is closed from the start, 0 or 1 for the way that is
   open (-1: both, or this disc's file has not what closes it). 172ba0's fence of arrows, and 43eee0's ground with that way alone */
static int road_shut(const etapa_t *s)
{
    return (variante != 6 && variante != 7) || (s->izq < 0) == (s->der < 0) || !ex_on || !ex_find("SHUT0") || !ex_find("SHUT1") || !ex_find("ROAD0") || !ex_find("ROAD1") ? -1 : s->izq < 0;
}
static void road_close(int side)
{
    const struct ex_item *const t = ex_find(side ? "ROAD1" : "ROAD0"); coli_t c;
    if (coli_abre(&c, ex_data + t->at, t->bytes, col_un.marco)) { dbglog(DBG_ERROR, "ROAD: the closed junction's ground is not good\n"); return; }
    col_un = c; dbglog(DBG_INFO, "ROAD: the %s way is closed\n", side ? "left" : "right");
}
/* the names and pictures of the two ways a sign tells of, where its file leaves room for them */
static void ex_names(ex_t *e, int node)
{
    const struct ex_item *const z = ex_find("NAMES"), *t; uint32_t k, h[13];
    for (k = 0; k < 4 && k < e->m.ntex; k++) {
        const int c = k & 1 ? curso[node].der : curso[node].izq, of = k < 2 ? k : 2; char name[12] = "N30";   /* (N30: an empty one) */
        if (z && c >= 0 && c < ncurso && curso[c].seg < z->bytes) sprintf(name, "N%02u", ex_data[z->at + curso[c].seg] % 100u);
        if (!(t = ex_find(name)) || t->bytes < 56 || (memcpy(h, ex_data + t->at + 4, sizeof h), !h[4])) { ex_free(e); return; }
        e->m.texs[k] = ((const tex_t *)(ex_data + t->at + 56))[of < (int)h[4] ? of : 0]; e->px[k] = ex_data + t->at + ex_head(h) + e->m.texs[k].off;
    }
}
/* ---- the cones: rigid bodies once a car hits them. 0x1d2608 is the touch, 0x1d1f38 a step, 0x1d1c10: 15 seconds, the last
   one blinking */
static struct ex_cone { float m[4][3], v[3], w[3], f[3], q[3]; int16_t t; uint8_t moves; } ex_cn[EX_PLACES];   /* m: in the world; t: steps since the hit, -1 before */
static const float ex_tips[5][3] = { { 0, 2, 0 }, { -.7f, -.6f, -.7f }, { -.7f, -.6f, .7f }, { .7f, -.6f, .7f }, { .7f, -.6f, -.7f } };
#define EX_DOT(a, b) ((a)[0] * (b)[0] + (a)[1] * (b)[1] + (a)[2] * (b)[2])
static void ex_cross(const float *a, const float *b, float *o) { int k; for (k = 0; k < 3; k++) o[k] = a[(k + 1) % 3] * b[(k + 2) % 3] - a[(k + 2) % 3] * b[(k + 1) % 3]; }
static void ex_push(struct ex_cone *c, const float *f, const float *at)   /* 1f5478: a force on it at a point */
{
    float d[3], r[3], l[3]; int k;
    for (k = 0; k < 3; k++) d[k] = at[k] - c->m[3][k];
    for (k = 0; k < 3; k++) { r[k] = EX_DOT(d, c->m[k]); l[k] = EX_DOT(f, c->m[k]); }
    ex_cross(r, l, d); for (k = 0; k < 3; k++) { c->f[k] += f[k]; c->q[k] += d[k]; }
}
/* 1f5d58, 1f6078, 1f62a0: against the plane of normal n at o: out of it, and the blow, at the point given back; how many tips are behind it */
static int ex_against(struct ex_cone *c, const float *n, const float *o, float *at)
{
    float q[3], ln[3], deep = 0, sum = 0, r[3], mo[3], v[3] = { 0 }, u[3], d, tl, lr, lm; int i, k, behind = 0;
    for (k = 0; k < 3; k++) { ln[k] = EX_DOT(n, c->m[k]); at[k] = 0; }
    for (i = 0; i < 5; i++) {
        for (k = 0; k < 3; k++) q[k] = ex_tips[i][0] * c->m[0][k] + ex_tips[i][1] * c->m[1][k] + ex_tips[i][2] * c->m[2][k] + c->m[3][k];
        d = EX_DOT(n, q) - EX_DOT(n, o); if (d >= 0) continue;
        behind++; if (d + 0.01f < deep) deep = d + 0.01f;
        d = EX_DOT(ln, ex_tips[i]); if (d < -0.001f) { sum += d; for (k = 0; k < 3; k++) at[k] += d * q[k]; }
    }
    for (k = 0; k < 3; k++) c->m[3][k] -= deep * n[k];
    if (sum == 0) return behind;
    for (k = 0; k < 3; k++) { at[k] /= sum; q[k] = at[k] - c->m[3][k]; }
    for (k = 0; k < 3; k++) { r[k] = EX_DOT(q, c->m[k]); mo[k] = (k == 1 ? 6.0f : 4.0f) * c->w[k]; }
    lr = sqrtf(EX_DOT(r, r)); lm = sqrtf(EX_DOT(mo, mo));
    if (lr > 1e-4f && lm > 1e-4f) {
        ex_cross(mo, r, u); tl = sqrtf(EX_DOT(u, u));
        if (tl > 0) for (k = 0; k < 3; k++) v[k] = (u[0] * c->m[0][k] + u[1] * c->m[1][k] + u[2] * c->m[2][k]) * 0.6f * lm / (lr * tl);
    }
    for (k = 0; k < 3; k++) v[k] = (v[k] + 3 * c->v[k]) * 36;
    d = -EX_DOT(n, v); for (k = 0; k < 3; k++) u[k] = -(n[k] * d + v[k]);
    tl = sqrtf(EX_DOT(u, u)); lr = 0.8f * fabsf(d); lm = tl > lr ? lr / tl : 1;
    for (k = 0; k < 3; k++) u[k] = n[k] * 1.1f * d + u[k] * lm;
    ex_push(c, u, at);
    return behind;
}
/* a car of half length h: 1 if it hits it */
static int ex_hit(struct ex_cone *c, const float *pos, const float *fw, float speed, float h)
{
    float d[3], n[3], o[3], at[3], x, z, l; const float sd[3] = { fw[2], 0, -fw[0] }; int k;
    for (k = 0; k < 3; k++) d[k] = c->m[3][k] - pos[k];
    if (EX_DOT(d, d) > 9) return 0;
    z = EX_DOT(d, fw); x = EX_DOT(d, sd);
    if (fabsf(z) > h + 0.7f || fabsf(x) > 1.8f) return 0;
    if (fabsf(x) * h > fabsf(z) * 1.1f) for (k = 0; k < 3; k++) { n[k] = x > 0 ? sd[k] : -sd[k]; o[k] = pos[k] + n[k] * 1.8f; }
    else for (k = 0; k < 3; k++) { n[k] = z > 0 ? fw[k] : -fw[k]; o[k] = pos[k] + n[k] * (h + 0.7f); }
    ex_against(c, n, o, at);
    for (k = 0; k < 3; k++) d[k] = (c->m[3][k] - pos[k]) * (k == 1 ? 0.1f : 1);
    l = sqrtf(EX_DOT(d, d)); if (l < 1e-3f) return 0;
    for (k = 0; k < 3; k++) d[k] *= 13000 * speed / (60.2f * l);
    ex_push(c, d, at); c->moves = 1;
    return 1;
}
static void ex_cone_step(struct ex_cone *c)
{
    const float *const q = ex_tips[c->t % 5]; float o[3], n[3], at[3], y[2], l, a, r[3][3]; int k, i, on;
    c->f[1] -= 3 * 9.80665f;
    for (k = 0; k < 3; k++) o[k] = q[0] * c->m[0][k] + q[1] * c->m[1][k] + q[2] * c->m[2][k] + c->m[3][k];
    y[0] = y[1] = o[1];
    if (ha_suelo(o[0], o[2], o + 1) < 0 || ha_suelo(o[0] + 0.5f, o[2], y) < 0 || ha_suelo(o[0], o[2] + 0.5f, y + 1) < 0) { c->t = 900; return; }
    n[0] = 2 * (o[1] - y[0]); n[1] = 1; n[2] = 2 * (o[1] - y[1]); l = sqrtf(EX_DOT(n, n)); for (k = 0; k < 3; k++) n[k] /= l;
    on = ex_against(c, n, o, at);
    for (k = 0; k < 3; k++) { c->v[k] += c->f[k] / (3 * 60); c->m[3][k] += c->v[k] / 60; c->w[k] += c->q[k] / ((k == 1 ? 6 : 4) * 60); c->f[k] = c->q[k] = 0; }
    l = sqrtf(EX_DOT(c->w, c->w));
    if (l > 1e-5f) {                                            /* turned about its own axis w */
        const float s = sinf(l / 60), co = 1 - cosf(l / 60), x = c->w[0] / l, z = c->w[2] / l, yy = c->w[1] / l;
        const float t[3][3] = { { 1 - co * (yy * yy + z * z), co * x * yy + s * z, co * x * z - s * yy }, { co * x * yy - s * z, 1 - co * (x * x + z * z), co * yy * z + s * x },
                                { co * x * z + s * yy, co * yy * z - s * x, 1 - co * (x * x + yy * yy) } };
        for (i = 0; i < 3; i++) for (k = 0; k < 3; k++) r[i][k] = t[i][0] * c->m[0][k] + t[i][1] * c->m[1][k] + t[i][2] * c->m[2][k];
        for (i = 0; i < 3; i++) { a = 1 / sqrtf(EX_DOT(r[i], r[i])); for (k = 0; k < 3; k++) c->m[i][k] = r[i][k] * a; }
    }
    for (k = 0; k < 3; k++) { c->w[k] *= 0.99f; c->v[k] *= 0.998f; }
    if (on > 2 && EX_DOT(c->w, c->w) < 0.1f) { memset(c->v, 0, sizeof c->v); memset(c->w, 0, sizeof c->w); c->moves = 0; }
}
static void ex_place_at(const float (*w)[3], const float *at, float (*o)[3])   /* axes and place in the stage -> in the world */
{
    const float c = cosf(marco_et[3]), s = sinf(marco_et[3]); int k;
    for (k = 0; k < 4; k++) { o[k][0] = w[k][0] * c + w[k][2] * s; o[k][1] = w[k][1]; o[k][2] = w[k][2] * c - w[k][0] * s; }
    for (k = 0; k < 3; k++) o[3][k] += at[k];
}
static void ex_cones(int steps)
{
    uint32_t i; int k;
    for (; steps-- > 0;) for (i = 0; i < ex_pln; i++) {
        struct ex_cone *const c = ex_cn + i; int hit;
        if (ex_pl[i].kind != EX_CONE || c->t >= 900) continue;
        if (c->t < 0) { ex_place_at(ex_pl[i].m, marco_et, c->m); c->m[3][1] += 0.3f; }
        if (fabsf(c->m[3][0] - yo.pos[0]) + fabsf(c->m[3][2] - yo.pos[2]) > 200) { if (c->t >= 0) c->t++; continue; }
        if ((hit = ex_hit(c, yo.pos, yo.fw, yo.v, 2.3f)) && c->t < 0 && sfx_ok && sfx_hay(0x4e)) sfx_menu(0x4e);
        for (k = 0; k < NTRAF; k++) if (traf[k].carril >= 0) hit |= ex_hit(c, traf[k].c.pos, traf[k].c.fw, traf[k].c.v, largo_traf[traf[k].modelo]);
        if (c->t < 0 && !hit) continue;
        c->t++; if (c->moves) ex_cone_step(c);
    }
}
/* ---- the stage's strips that move: the disc has them still. ex_bind, where a stage is read (another thread), finds them by
   their vertices and takes them out of the stage; ex_alive draws them */
static struct ex_alive { uint32_t k; const float *p; const uint32_t *c, *on; uint16_t n; uint8_t kind, many, own, faces, dark; float at[3], r; } *ex_al;   /* k: its mesh; on: its node's sections, or NULL: from the goal on; dark: the frames where nothing of it shows */
static uint32_t ex_al_n, ex_al_secs; static const void *ex_al_in; static const malla_t *volatile ex_al_of;
static float *ex_al_v; static uint16_t *ex_see; static int ex_see_at;   /* each strip's u and v, its colours frame by frame, its places; the strips that show from a section */
static uint32_t ex_hash(const float *p) { const uint32_t *w = (const uint32_t *)p; uint32_t h = w[0] * 0x9E3779B1u ^ w[1] * 0x85EBCA77u ^ w[2] * 0xC2B2AE3Du; return (h ^ h >> 15) & 16383; }
static void ex_bind(modelo_t *m, const char *file)
{
    const struct ex_item *it; const struct ex_strips *d; const struct ex_strip *s; const uint32_t *on; const float *p; const uint32_t *c; uint32_t ns, nv, i, j, k, f, all = 0, gone = 0, most, *first; uint16_t *head, *link, *shape, *same; uint8_t *used; char name[12];
    if (strncmp(file, "SEG", 3) && m->datos != ex_al_in) return;    /* (a junction or what flies over it: the stage stays) */
    ex_al_of = NULL; free(ex_al); free(ex_al_v); free(ex_see); ex_al = NULL; ex_al_v = NULL; ex_see = NULL; ex_al_n = 0; ex_see_at = -1; ex_al_in = m->datos;
    if (!ex_on || strncmp(file, "SEG", 3)) return;
    snprintf(name, sizeof name, "V%02u", (unsigned)atoi(file + 3) % 100u); if (!(it = ex_find(name)) || !ex_find("MOVES")) return;
    d = (const void *)(ex_data + it->at); ns = d->strips; nv = d->verts; ex_al_secs = d->sections; s = d->s; on = (const uint32_t *)(s + ns); p = (const float *)(on + d->nodes * EX_WORDS(d)); c = (const uint32_t *)(p + 12 * nv);
    first = malloc((ns + 1) * 4); most = m->nmallas + 4096 < 65535 ? m->nmallas + 4096 : 65534;
    for (j = i = 0; first && i < ns; i++) { first[i] = j; j += s[i].n; }
    head = calloc(16384 + 2 * nv + ns, 2); used = calloc(j + 1, 1); ex_al = malloc((most + 1) * sizeof *ex_al);
    if (first && head && used && ex_al) {
        link = head + 16384; shape = link + nv; same = shape + nv;      /* shape: the strips whose first vertex it is */
        for (i = 0; i < nv; i++) { const uint32_t h = ex_hash(p + 12 * i); link[i] = head[h]; head[h] = (uint16_t)(i + 1); }
        for (i = ns; i--; ) { same[i] = shape[s[i].v0]; shape[s[i].v0] = (uint16_t)(i + 1); }
        for (k = 0; k < m->nmallas; k++) {
            malla_t *const g = m->mallas + k; const vert_t *const v = m->verts + g->v0; const float (*W)[4] = NULL; uint32_t q, took = 0; int found = 0;
            if (g->n < 3 || g->n > 256) continue;
            if (g->nodo >= 0 && m->nodos[g->nodo].cartel >= 0) W = (const float (*)[4])m->carteles[m->nodos[g->nodo].cartel];
            for (i = head[ex_hash(&v->x)]; i && took != 3; i = link[i - 1]) {
                for (j = 0; j < g->n && i - 1 + j < nv && !memcmp(p + 12 * (i - 1 + j), &v[j].x, 12); j++) ;
                if (j < g->n) continue;
                for (q = i; q-- && !shape[q]; ) ;               /* (its strip's first vertex) */
                for (j = q == ~0u ? 0 : shape[q]; j; j = same[j - 1]) {
                    const struct ex_strip *const t = s + j - 1; const uint32_t at = i - 1 - q, o = first[j - 1] + at, one = t->node == EX_GOAL ? 2 : 1; struct ex_alive *const a = ex_al + ex_al_n; uint32_t b;
                    float lo[3] = { 1e9f, 1e9f, 1e9f }, hi[3] = { -1e9f, -1e9f, -1e9f }, x; int z;
                    if (at + g->n > t->n || t->faces != (W != NULL) || (W && fabsf(W[3][0] - t->at[0]) + fabsf(W[3][1] - t->at[1]) + fabsf(W[3][2] - t->at[2]) > 0.01f)) continue;
                    for (b = 0; t->own && one == 1 && b < g->n && !((c[4 * (i - 1 + b)] ^ v[b].c) & 0xffffff); b++) ;
                    if (t->own && one == 1 && b < g->n) continue;       /* (the goal's have other colours) */
                    found = 1;                                  /* a strip of the stage is one of the road's and one of the goal's, which move otherwise; */
                    if (used[o] || took & one || t->node == EX_NEVER || ex_al_n == most) continue;     /* with no more like it, it is a copy the original does not draw */
                    used[o] = 1; took |= one; a->k = k; a->p = p + 12 * (i - 1); a->c = t->own ? c + 4 * (i - 1) : NULL; a->on = t->node == EX_GOAL ? NULL : on + t->node * EX_WORDS(d); a->n = (uint16_t)g->n; a->kind = t->kind; a->many = t->many; a->own = t->own; a->faces = t->faces; a->r = 0; all += g->n * (2 + 3 * t->many + (t->own ? t->many : 1));
                    for (b = 0; b < g->n; b++) for (f = 0; f < t->many; f++) for (z = 0; z < 3; z++) {
                        x = a->p[12 * b + 3 * f + z]; if (x < lo[z]) lo[z] = x; if (x > hi[z]) hi[z] = x;
                    }
                    for (z = 0; z < 3; z++) { a->at[z] = W ? 0 : (lo[z] + hi[z]) / 2; x = W ? fmaxf(fabsf(lo[z]), fabsf(hi[z])) : (hi[z] - lo[z]) / 2; a->r += x * x; }
                    a->r = sqrtf(a->r); ex_al_n++;
                }
            }
            if (found) { g->n = 0; gone += !took; }
        }
    }
    free(first); free(head); free(used); if (ex_al && (s = realloc(ex_al, (ex_al_n + 1) * sizeof *ex_al))) ex_al = (void *)s;
    ex_al_v = malloc(all * 4 + 4); ex_see = malloc(ex_al_n * 2 + 2); if (!ex_al_v || !ex_see) ex_al_n = 0;
    for (k = all = 0; k < ex_al_n; k++) {
        struct ex_alive *const a = ex_al + k; const uint32_t n = a->n, nc = a->own ? a->many : 1; const vert_t *const v = m->verts + m->mallas[a->k].v0; float *const o = ex_al_v + all; uint32_t *const q = (uint32_t *)o + 2 * n; float *const w = o + (2 + nc) * n;
        for (j = 0, a->dark = a->own && a->k >= m->inicio[2] ? 15 : 0; j < n; j++) {
            o[2 * j] = v[j].u; o[2 * j + 1] = v[j].v; if (!a->own) q[j] = v[j].c;
            for (f = 0; f < a->many; f++) { memcpy(w + 3 * (n * f + j), a->p + 12 * j + 3 * f, 12); if (a->own && (q[n * f + j] = a->c[4 * j + f]) >> 24) a->dark &= ~(1u << f); }
        }
        a->c = q; a->p = w; all += (2 + nc + 3 * a->many) * n;
    }
    __sync_synchronize(); ex_al_of = ex_al_n ? m->mallas : NULL;
    dbglog(DBG_INFO, "EXTRAS: %s: %u strips that move, of %u; %u never drawn\n", file, (unsigned)ex_al_n, (unsigned)ns, (unsigned)gone);
}
static uint32_t ex_mix(uint32_t a, uint32_t b, uint32_t w)      /* w: 0 to 256 */
{
    const uint32_t x = a & 0xff00ff, y = a >> 8 & 0xff00ff;
    return ((x + (((b & 0xff00ff) - x) * w >> 8)) & 0xff00ff) | ((y + (((b >> 8 & 0xff00ff) - y) * w >> 8)) & 0xff00ff) << 8;
}
static float ex_at[EX_KINDS];                                   /* 103018: the frame each animation is at */
static void ex_moves(void)
{
    const struct ex_item *const t = ex_find("MOVES"); const uint32_t *d, now = (uint32_t)ex_time; uint32_t g, j;
    if (!t) return;
    for (d = (const uint32_t *)(ex_data + t->at), g = *d++; g--; d += 3 + d[2]) for (j = 0; j < d[1]; j++) ex_at[d[0] + j] = ((const float *)(d + 3))[(j * (d[2] / d[1]) + now) % d[2]];
}
static void ex_alive(int l, int section, int goal)
{
    static matrix_t M __attribute__((aligned(32))); static vert_t vb[256]; static modelo_t vm; int t, k;
    if (!ex_al_of) return;
    for (t = 0; t < 2; t++) {
        const modelo_t *const mo = t ? &sig : &etapa; const float *const o = t ? marco_sig : marco_et; const float c = cosf(o[3]), s = sinf(o[3]); const float (*lw)[4] = NULL; int last = -2, loaded = 0;
        const uint32_t here = t || section < 0 ? 0 : (uint32_t)section < ex_al_secs ? (uint32_t)section : ex_al_secs - 1; const uint16_t *e; const struct ex_alive *a;
        if (mo->mallas != ex_al_of || !geo_visible(mo)) continue;
        if (ex_see_at != (int)(here << 1 | goal)) {
            uint16_t *w = ex_see; uint32_t j;
            for (j = 0; j < ex_al_n; j++) if (ex_al[j].on ? ex_al[j].on[here >> 5] >> (here & 31) & 1 : goal) *w++ = (uint16_t)j;
            *w = 0xffff; ex_see_at = (int)(here << 1 | goal);
        }
        for (e = ex_see; *e != 0xffff && ex_al[*e].k < mo->inicio[l]; e++) ;
        geo_vista(mo); vm = *mo; vm.verts = vb; vm.ofs = NULL; vm.vis = NULL;
        memset(&M, 0, sizeof M); M[0][0] = M[2][2] = c; M[0][2] = -s; M[2][0] = s; M[1][1] = M[3][3] = 1; for (k = 0; k < 3; k++) M[3][k] = o[k];
        for (; *e != 0xffff && (a = ex_al + *e)->k < mo->inicio[l + 1]; e++) {
            malla_t g = mo->mallas[a->k]; const nodo_t *const n = g.nodo >= 0 ? mo->nodos + g.nodo : NULL; const float (*W)[4] = a->faces ? (const float (*)[4])mo->carteles[n->cartel] : NULL;
            float p[3], z, x, r = a->r, f = ex_at[a->kind]; const float *q0, *q1, *uv; const uint32_t *c0, *c1; uint32_t i, cst, k0, k1, w;
            if (f < 0) f = 0;
            k0 = (uint32_t)f; w = (uint32_t)((f - k0) * 256); k0 %= a->many; k1 = k0 + 1 < a->many ? k0 + 1 : 0; if (w > 252) { k0 = k1; w = 0; } if (!w) k1 = k0;
            if (a->dark >> k0 & a->dark >> k1 & 1) continue;
            if (W) { x = 0; for (k = 0; k < 3; k++) { p[k] = W[3][k]; z = W[k][0] * W[k][0] + W[k][1] * W[k][1] + W[k][2] * W[k][2]; if (z > x) x = z; } r *= sqrtf(x); }
            else { p[0] = a->at[0] * c + a->at[2] * s + o[0]; p[1] = a->at[1] + o[1]; p[2] = a->at[2] * c - a->at[0] * s + o[2]; }
            g.cx = p[0]; g.cy = p[1]; g.cz = p[2]; g.r = r; g.v0 = 0; g.n = a->n;
            if (t && (sig_antes || sig_crece) && DETRAS_ENTRADA(mo, &g)) continue;
            for (k = 0; k < 3; k++) p[k] -= ojo[k];
            z = p[0] * ade[0] + p[1] * ade[1] + p[2] * ade[2]; x = p[0] * der[0] + p[1] * der[1] + p[2] * der[2];
            if (z < -r || z > lejos + r || r * fx < z || fabsf(x) > (z > 0 ? z : 0) * 440 / fx + r * 1.5f) continue;
            if (n && (n->fl & 15) && z > n->r * fx / 240 * (float)(1u << ((n->fl & 15) - 1))) continue;
            cst = ta_teo_tab[0][g.n] * ta_f >> 8;
            if (ta_bo + cst > ta_bo_tope || ta_vb + cst > ta_lim) { ta_bo_pide += cst; continue; }
            f = w / 256.0f; q0 = a->p + 3 * g.n * k0; q1 = a->p + 3 * g.n * k1; uv = a->p - (2 + (a->own ? a->many : 1)) * g.n; c0 = a->own ? a->c + g.n * k0 : a->c; c1 = a->own ? a->c + g.n * k1 : a->c;
            for (i = 0; i < g.n; i++, q0 += 3, q1 += 3) {
                vb[i].x = q0[0] + (q1[0] - q0[0]) * f; vb[i].y = q0[1] + (q1[1] - q0[1]) * f; vb[i].z = q0[2] + (q1[2] - q0[2]) * f; vb[i].u = uv[2 * i]; vb[i].v = uv[2 * i + 1];
                vb[i].c = a->own ? ex_mix(c0[i], c1[i], w) | (l == 2 ? 0 : 0xff000000u) : c0[i];
            }
            if (g.tex != last) { last = g.tex; pvr_prim(last >= 0 ? &mo->cabs[0][mo->remap ? mo->remap[last] : last] : &cab_col[0][l], sizeof(pvr_poly_hdr_t)); }
            if (W) { if (W != lw) carga_cartel(W); lw = W; loaded = 0; }
            else if (!loaded) { mat_load(&vista); mat_apply(&M); loaded = 1; lw = NULL; }
            dibuja_malla(&vm, &g);
        }
        geo_vista_fin(mo);
    }
    mat_load(&vista);
}
/* the sky's: its model has the strips of the 4 frames, a frame after the other. Before the scene, after the sky */
static void ex_stars(const ex_t *e)
{
    static vert_t vb[16]; static modelo_t vm; const modelo_t *const m = &e->m; const uint32_t n = m->nmallas / 4; uint32_t j, i; int last = -2;
    if (!m->ntex || e->up < m->ntex || cielo != &etapa || ent_fase) return;
    vm = *m; vm.verts = vb; vm.ofs = NULL; mat_load(&vista_cielo);
    for (j = 0; j < n; j++) {
        malla_t g = m->mallas[j]; float f = ex_at[(g.nodo >> 16) & (EX_KINDS - 1)]; const uint32_t k = f > 0 ? (uint32_t)f : 0; const float w = f - k;
        const vert_t *const a = m->verts + m->mallas[(k & 3) * n + j].v0, *const b = m->verts + m->mallas[((k + 1) & 3) * n + j].v0;
        if (g.n > 16 || m->mallas[(k & 3) * n + j].n != g.n || m->mallas[((k + 1) & 3) * n + j].n != g.n) continue;
        for (i = 0; i < g.n; i++) {
            const uint32_t c = (uint32_t)((a[i].c >> 24) + ((float)(b[i].c >> 24) - (float)(a[i].c >> 24)) * w);
            vb[i].x = a[i].x + (b[i].x - a[i].x) * w; vb[i].y = a[i].y + (b[i].y - a[i].y) * w; vb[i].z = a[i].z + (b[i].z - a[i].z) * w;
            vb[i].u = a[i].u + (b[i].u - a[i].u) * w; vb[i].v = a[i].v + (b[i].v - a[i].v) * w; vb[i].c = 0xff000000u | c * 0x010101u;
        }
        g.v0 = 0; if (g.tex != last) { last = g.tex; pvr_prim(&m->cabs[1][last], sizeof(pvr_poly_hdr_t)); }
        cielo_malla(&vm, &g, 2e-4f);
    }
    mat_load(&vista);
}
/* With the PS2's disc, the race has each car whole: its light model, made for the Dreamcast's memory, lost pieces and came out uneven */
static int pnd_full_car(void) { return ex_fd >= 0; }
/* The 15 tuned cars, cards 15 to 29 of the car menu: without them in the file those show and drive the normal one */
static void ex_cars(void)
{
    char n[12]; int k;
    for (k = 0; k < 15; k++) {
        sprintf(n, "XCOCHE%d", k + 15);
        if (ficha_modelo[k] < 15 && ex_find(n)) ficha_modelo[k + 15] = (uint8_t)(ficha_modelo[k] + 15);
    }
    menu_fichas(ficha_modelo, N_FICHAS);
}
/* before each frame: the models of the stage the car is in; their textures, one a frame, or all before the race starts */
static int ex_crew(const rival_t *r) { return r && r->especial && r->rival < 6 ? r->rival + 1 : 0; }
static void ex_step(int title, int count, int paused)
{
    const uint64_t us = timer_us_gettime64(); const float went = us - ex_us < 100000 ? (us - ex_us) * 60e-6f : 6; uint32_t i, j;
    static int away, cars; const int k = cur_nodo; const etapa_t *const s = curso + k; uint32_t key; ex_t *e; char name[12];
    ex_us = us; i = (uint32_t)ex_time; if (!paused) ex_time += went;
    if (!ex_on) return;
    if (!cars) cars = 1, ex_cars();
    if (title && ex_loop) ex_sound(0x8000 | ex_loop);
    if (!ex_loop) ex_quiet = 0; else if (!paused == ex_quiet) { ex_quiet = !ex_quiet; j = (uint32_t)ex_loop; ex_sound((int)j | (paused ? 0x8000 : 0)); ex_loop = (int)j; }
    if (title || k < 0) { if (++away == 8) for (e = ex_m; e < ex_m + EX_N; e++) ex_free(e); ex_pln = away < 8 ? ex_pln : 0; return; }   /* (the last frames are drawn) */
    away = 0;
    key = 1u << 31 | s->seg | (s->izq < 0 ? 127u : curso[s->izq].seg) << 8 | (s->der < 0 ? 127u : curso[s->der].seg) << 16;
    ex_fade = ex_m[EX_SIGN].key != key ? 0 : ex_fade + went / 30 > 1 ? 1 : ex_fade + went / 30;
    if (ex_m[EX_SIGN].key != key || count) for (j = 0; j < EX_PLACES; j++) { memset(ex_cn + j, 0, sizeof *ex_cn); ex_cn[j].t = -1; }
    else ex_cones((int)((uint32_t)ex_time - i));
    if (ex_m[EX_SIGN].key != key) {
        const struct ex_item *t;
        for (e = ex_m + EX_THING; e < ex_m + EX_CREW; e++) ex_free(e);
        sprintf(name, "P%02u", s->seg); t = ex_find(name); ex_pln = t ? *(const uint32_t *)(ex_data + t->at) : 0; ex_pl = t ? (const void *)(ex_data + t->at + 4) : NULL;
        for (i = 0; i < ex_pln; i++) {
            for (j = 0; j < i && memcmp(ex_pl[j].model, ex_pl[i].model, 8); j++) ;
            ex_pm[i] = j < i ? ex_pm[j] : 0; if (j < i) continue;
            for (e = ex_m + EX_THING; e < ex_m + EX_CREW && e->m.datos; e++) ;
            if (e == ex_m + EX_CREW) continue;
            snprintf(name, sizeof name, "%.8s", ex_pl[i].model); ex_load(e, name, ex_pl[i].kind == EX_MOON ? ex_moon : s->luz[ex_pl[i].kind == EX_LAST ? 1 : 2]); ex_pm[i] = (uint8_t)(e - ex_m);
        }
        e = ex_m + EX_SIGN; ex_free(e); e->key = key;
        if (s->izq >= 0 || s->der >= 0) { sprintf(name, "S%02u", s->seg); ex_load(e, name, s->luz[1]); if (e->m.ntex) ex_names(e, k); e->key = key; }
    }
    if (ex_m[EX_SHUT].key != key) {
        e = ex_m + EX_SHUT; ex_free(e); if ((int)(j = (uint32_t)road_shut(s)) >= 0) ex_load(e, j ? "SHUT1" : "SHUT0", s->luz[1]);
        e->key = key;
    }
    if (s->nivel == 0 && ex_m[EX_GATE].key != key) {
        e = ex_m + EX_GATE; ex_free(e);
        ex_load(e, !memcmp(s->zona, "PALM", 4) ? "L00" : !memcmp(s->zona, "BEAC", 4) ? "L17" : "GATE", s->luz[1]); e->key = key;
    }
    for (j = i = 0; i < (uint32_t)rival_n(); i++) j |= 1u << ex_crew(rival_reg((int)i));   /* the drivers this mission needs */
    for (i = 0; i < 7; i++)
        if (j >> i & 1 && !ex_m[EX_CREW + i].key) { ex_m[EX_CREW + i].key = 1; sprintf(name, "D%u", i); ex_load(ex_m + EX_CREW + i, name, ex_seat); }
    for (e = ex_m; e < ex_m + EX_N; e++)
        while (e->up < e->m.ntex) {
            const tex_t *const t = e->m.texs + e->up;
            if (!(e->m.tv[e->up] = pvr_mem_malloc(t->tam))) { key = e->key; ex_free(e); e->key = key; break; }
            pvr_txr_load(e->px[e->up], e->m.tv[e->up], t->tam); compila_cab(&e->m, e->up++, 0);
            if (!count) return;
        }
}
/* one of them, with its axes and place w in the stage (at: marco_et), with the car or in the world; groups: which of its parts */
static int ex_wear;                                             /* the texture for all of it, but 0 */
static void ex_put(const ex_t *e, int l, const float (*w)[3], const float *at, uint32_t groups)
{
    static matrix_t M __attribute__((aligned(32))); const modelo_t *const m = &e->m; uint32_t j, cst; int last = -2, k; float p[3], z, x, o[4][3]; const float r = e->r;
    if (!m->ntex || e->up < m->ntex || m->inicio[l] == m->inicio[l + 1]) return;
    if (at) ex_place_at(w, at, o); else memcpy(o, w, sizeof o);
    for (k = 0; k < 4; k++) { memcpy(M[k], o[k], sizeof o[k]); M[k][3] = k == 3; }
    for (k = 0; k < 3; k++) p[k] = e->c[0] * M[0][k] + e->c[1] * M[1][k] + e->c[2] * M[2][k] + M[3][k] - ojo[k];
    z = p[0] * ade[0] + p[1] * ade[1] + p[2] * ade[2]; x = p[0] * der[0] + p[1] * der[1] + p[2] * der[2];
    if (z < -r || z > lejos + r || r * fx < z || fabsf(x) > (z > 0 ? z : 0) * 440 / fx + r * 1.5f) return;      /* (440: half a wide picture, and some more) */
    mat_load(&vista); mat_apply(&M);
    for (j = m->inicio[l]; j < m->inicio[l + 1]; j++) {
        const malla_t *const g = m->mallas + j;
        if (!(groups >> (g->nodo >> 16) & 1)) continue;
        cst = (g->n <= 256 ? ta_teo_tab[ta_ofs != 0][g->n] : ta_teo(g->n, ta_ofs)) * ta_f >> 8;
        if (ta_bo + cst > ta_bo_tope || ta_vb + cst > ta_lim) { ta_bo_pide += cst; continue; }
        if (g->tex != last) { last = g->tex; if (ex_wear) last = ex_wear; pvr_prim(last >= 0 ? &m->cabs[0][last] : &cab_col[0][l], sizeof(pvr_poly_hdr_t)); }
        dibuja_malla(m, g);
    }
    mat_load(&vista);
}
/* 172780. The sign, from its section on until the junction; at the first stage the START gate, 25 m before the stage's own
   place, and its lights: left, 60ths of a second to go. PALM and BEAC have the gate in the stage */
static void ex_draw(int l, int racing, int left, int goal)
{
    static const float own[4][3] = { { 1 }, { 0, 1 }, { 0, 0, 1 } }, gate[4][3] = { { 1 }, { 0, 1 }, { 0, 0, 1 }, { 0, 0, -25 } };
    const etapa_t *const s = curso + cur_nodo; int at; uint32_t i;
    if (!ex_on || cur_nodo < 0) return;
    enum { off = 0 };
    at = cur_en_union ? 30000 : (int)floorf((yo.s - s_etapa) / m_pos);
    if (l == 0) ex_moves();
    if (!(off & 8)) ex_alive(l, at, goal);
    if (racing && !cur_en_union && at > s->un_p1 && !(off & 1)) ex_put(ex_m + EX_SIGN, l, own, marco_et, ~0u);
    if (racing && uni.tv && road_open >= 0) {                   /* (with the junction's own turn, not the stage's) */
        const float c = cosf(marco_un[3]), n = sinf(marco_un[3]), w[4][3] = { { c, 0, -n }, { 0, 1 }, { n, 0, c }, { marco_un[0], marco_un[1], marco_un[2] } };
        ex_put(ex_m + EX_SHUT, l, w, NULL, ~0u);
    }
    if (s->nivel == 0 && !(off & 2)) ex_put(ex_m + EX_GATE, l, !memcmp(s->zona, "PALM", 4) || !memcmp(s->zona, "BEAC", 4) ? own : gate, marco_et, 1 | (left <= 60 ? 8 : left <= 120 ? 4 : left <= 180 ? 2 : 0));
    for (i = 0; i < ex_pln && !(off & 4); i++) {
        const struct ex_place *const q = ex_pl + i; float w[4][3]; int k;
        if (ex_pm[i] && q->kind == EX_STARS) { if (l == 2) ex_stars(ex_m + ex_pm[i]); continue; }
        if (!ex_pm[i] || (q->kind == EX_LAST && (s->izq >= 0 || s->der >= 0 || !racing || at < 400))) continue;
        if (q->kind == EX_CONE && ex_cn[i].t >= 0) {
            if (ex_cn[i].t < 840 || (ex_cn[i].t < 900 && ex_cn[i].t & 1)) ex_put(ex_m + ex_pm[i], l, (const float (*)[3])ex_cn[i].m, NULL, ~0u);
            continue;
        }
        memcpy(w, q->m, sizeof w);
        if (q->kind == EX_TURNS) {
            const float a = q->start + q->speed * ex_time, c = cosf(a), sn = sinf(a);
            for (k = 0; k < 3; k++) { w[0][k] = c * q->m[0][k] + sn * q->m[1][k]; w[1][k] = c * q->m[1][k] - sn * q->m[0][k]; }
        }
        if (q->kind == EX_MOON && ex_fade < 1) color_mul = (uint32_t)(255 * ex_fade) << 24 | 0xffffff;
        ex_put(ex_m + ex_pm[i], l, (const float (*)[3])w, q->kind == EX_MOON ? yo.pos : marco_et, ~0u);
        color_mul = 0;
    }
}
/* The glass of a rival's car: the original adds a little of its reflection to what is behind. The port's covers it, which with
   somebody inside does not do */
static void ex_glass(modelo_t *mo, int car)
{
    const struct ex_item *const s = ex_on ? ex_find("SEATS") : NULL; uint32_t i, j;
    if (!s || (unsigned)car >= 30) return;
    for (i = mo->inicio[2]; i < mo->inicio[3]; i++) {
        const malla_t *const m = mo->mallas + i; vert_t *const v = mo->verts + m->v0;
        if (m->tex < 0 || !m->n || v->c >> 24 == 0xff) continue;
        for (j = 0; j < m->n; j++) v[j].c = (v[j].c & 0xff000000) | ex_data[s->at + 729 + car] * 0x010101u;
        if (~mo->texs[m->tex].fmt & 0xc00) { mo->texs[m->tex].fmt |= 0xc00; compila_cab(mo, (uint32_t)m->tex, 0); }
    }
}
/* 1d8d08: a rival's driver, and 1d8e18, who goes with it in the missions of type 6; M: the car's axes and place, z: how far */
static void ex_driver(int l, const trafico_t *t, const float (*M)[4], float z)
{
    const struct ex_item *const s = ex_on ? ex_find("SEATS") : NULL; const rival_mision_t *const mi = rival_mis(); const int k = t->modelo - NMODTRAF; int i, j;
    float w[4][3], q[6];
    if (!s || !mi || k < 0 || k >= rc_nmod || (unsigned)rc_mod_id[k] >= 30 || z > 120) return;      /* (120 m: a head is a pixel) */
    memcpy(q, ex_data + s->at + 24 * rc_mod_id[k], sizeof q);
    for (i = 0; i < 1 + (mi->tipo == 6); i++) {
        const int who = i ? 0 : ex_crew(rival_reg(t->rc - 1));
        for (j = 0; j < 3; j++) {
            w[0][j] = M[0][j]; w[1][j] = M[1][j]; w[2][j] = M[2][j];
            w[3][j] = q[3 * i] * M[0][j] + q[3 * i + 1] * M[1][j] + q[3 * i + 2] * M[2][j] + M[3][j];
        }
        ex_wear = who || (unsigned)t->color > 8 ? 0 : ex_data[s->at + 720 + t->color];
        ex_put(ex_m + EX_CREW + who, l, (const float (*)[3])w, NULL, ~0u); ex_wear = 0;
    }
}

/* ---- the grade at the goal, from 3 seconds after it as the goal's table: Heart Attack 0x19ec68, the missions 0x19f090, the
   championships of C2C 0x231698 and 0x231998; and when the time is up, 0x19f2f8. t: 60ths of a second */
enum { GR_ROWS = SPR_CAPAS - 4, GR_LETTER, GR_WHO, GR_HEARTS };   /* its layers */
static struct { int mode, on, t, rows, final, hearts, girl, one, scene, board, sign, last, table; uint8_t g[5]; spr_banco_t *bank[3]; } gr;   /* mode: 1 the goal, 2 the time over; sign: the port's may show; last: when the goal ends, 0: as ever */
/* the missions' table, for 3 seconds before the grade but in kinds 1 and 6 (0x19f090, 0x1a0068): who comes where. The others' times
   are the player's by the road each has done (0x1ee158); where points count, the points */
enum { RS_CARS = 40 };
static struct { int n, points; struct { int who, v; } row[RS_CARS + 1]; const int8_t *font; } rs;
static void rs_take(void)
{
    const rival_mision_t *const m = variante == 6 ? rival_mis() : NULL; const float me = (float)rc_j.pos + rc_j.frac; int j, k;
    rs.n = 0; if (!m || m->tipo == 1 || m->tipo == 6 || me <= 0) return;
    rs.points = m->tipo == 2 || m->tipo == 3;
    for (k = -1; k < rival_n() && k < RS_CARS; k++) {
        const int v = rs.points ? (k < 0 ? mision_puntos() : (int)rival_reg(k)->d98) : k < 0 ? rc_j.cuadros : (int)((float)rc_j.cuadros * (2 - rival_reg(k)->pos / me));
        for (j = rs.n++; j > 0 && (rs.points ? rs.row[j - 1].v < v : rs.row[j - 1].v > v); j--) rs.row[j] = rs.row[j - 1];
        rs.row[j].who = k; rs.row[j].v = v;
    }
    if (rs.n > rival_total()) rs.n = rival_total();
    if (rs.n > 6) rs.n = 6;
}
static void rs_text(const char *s, float x, float y)
{
    for (; *s; s++) {
        const int k = (uint8_t)*s - 32, then = (uint8_t)s[1] - 32;
        if (k < 1 || k > 95) { x += 5; continue; }
        spr_inmediata(0x2c0000, x - rs.font[k - 1], y, GR_LETTER, k - 1); x += rs.font[107 + 96 * (k - 1) + (then > 0 && then < 96 ? then : 0)];
    }
}
static void rs_digits(const char *form, int v, float x, float y)
{
    char b[16], *s = b; snprintf(b, sizeof b, form, v);
    for (; *s; s++, x += 16) if (*s != ' ') { const int k = *s == '\'' ? 10 : *s == '"' ? 11 : *s - '0'; spr_inmediata(0x2c0001, x - rs.font[95 + k], y, GR_LETTER, k); }
}
static void rs_draw(void)
{
    char b[40]; int i;
    spr_inmediata(0x2c00f2, 0, 0, GR_ROWS, rs.n - 1);
    for (i = 0; i < rs.n; i++) {
        const int who = rs.row[i].who, v = rs.row[i].v; const float y = (float)(229 + 32 * i); const char *const me = (const char *)menu_licencia();
        if (who < 0) snprintf(b, sizeof b, "%.16s", me && *me ? me : "PLAYER"); else snprintf(b, sizeof b, "%.16s %d", (const char *)rs.font + 9227, who + 1);
        rs_text(b, 128, y);
        if (rs.points) { rs_digits("%08d", v, 427, y - 9); continue; }
        rs_digits("%2d", v / 3600, 427, y - 9); rs_digits("'", 0, 456, y - 9); rs_digits("%02d", v / 60 % 60, 465, y - 9);
        rs_digits("\"", 0, 497, y - 9); rs_digits("%03d", v % 60 * 1000 / 60, 507, y - 9);
    }
}
static void gr_end(void)
{
    int k;
    for (k = 0; k < 3; k++) if (gr.bank[k]) spr_cierra(gr.bank[k]);
    memset(&gr, 0, sizeof gr); gr.sign = 1;
}
static void gr_ahead(const char *name)                          /* have the card read it by the time it is wanted */
{
    const struct ex_item *const l = la_f[0].data ? ex_in(la_f[0].data, name) : NULL, *const t = l ? l : ex_find(name);
    if (t) posix_fadvise(l ? la_f[0].fd : ex_fd, t->at, t->bytes, POSIX_FADV_WILLNEED);
}
static void gr_start(void)
{
    static const char *const G[4] = { "XG40", "XG3F", "XG41", "XG40" }; const char *who; int k; const int kind = variante == 6 && rival_mis() ? rival_mis()->tipo : 0;
    gr.on = -1; if (!ex_on) return;
    if (variante == 2) { gr.rows = 5; gr.final = infarto_notas(gr.g); gr.girl = 1; who = "XG2B"; }
    else if (variante == 5) { if ((gr.rows = camp_notas(gr.g, &gr.final, &gr.girl, &gr.one)) < 1) return; gr.hearts = camp_total(); who = G[gr.girl & 3]; }
    else { gr.final = gr.mode == 1 || kind == 1 ? mision_nota() : 0; who = "XG3E"; }
    if (gr.mode == 2) { gr.rows = 0; gr.one = kind == 1 || kind == 6; }
    if (gr.final > (variante == 2 ? 7 : 6)) gr.final = variante == 2 ? 7 : 6;
    for (k = 0; k < 5; k++) if (gr.g[k] > 7) gr.g[k] = 7;
    gr_ahead(who); gr_ahead(variante != 6 ? "XG2C" : "XGRES");              /* (the letters and the hearts' digits) */
    if (!(gr.bank[0] = spr_abre(who)) || (variante != 6 && !(gr.bank[1] = spr_abre("XG2C"))) || (gr.one && !(gr.bank[2] = spr_abre("XG2B")))) return;
    if (gr.mode == 1 && rs.n > 0 && (rs.font = ex_own("RES", 0))) gr.bank[1] = spr_abre("XGRES");
    gr.on = 1; dbglog(DBG_INFO, "EXTRAS: grade %d of %d stages, %d hearts, %s\n", gr.final, gr.rows, gr.hearts, who);
}
static void gr_voice(int id)                                    /* (in English each girl has hers) */
{
    char n[12]; const int own = id | (juego_sp ? 3 : gr.girl & 3) << 12; sprintf(n, "A%x", own); ex_sound((vox_mem ? vox_find(n, la_now[1]) >= 0 : ex_in(la_f[1].data ? la_f[1].data : ex_data, n) != NULL) ? own : id);
}
static void gr_enter(void)                                      /* the girl, or the flagman, with the grade */
{
    static const uint8_t G[8] = { 0x1d, 0x1d, 0x1c, 0x1b, 0x1a, 0x19, 0x18, 0x17 }; const uint32_t f = gr.final < 0 ? 0 : (uint32_t)gr.final;
    const uint32_t scene = variante == 2 ? 0x2b0000u | G[f] : variante == 6 ? 0x3e0000u + f : gr.girl == 1 ? 0x3f0000u + (f + 4) % 7 : gr.girl == 2 ? 0x410000u + f : 0x400000u + (f + 1) % 7;
    gr.sign = 0; if (!(gr.scene = spr_crea_entera(scene, GR_WHO, 5) + 1)) gr.scene = -1; ex_sound(0xa8);
}
static void gr_say(void)
{
    const int f = gr.final < 0 ? 0 : gr.final;
    if (variante == 6) { if (voz_ok) sfx_voz(0xa03 - f); } else gr_voice(variante == 5 ? 0x1d5 - f : f < 2 ? 0x1d5 : 0x1d6 - f);
}
static void gr_row(int k, int letter, int of7)
{
    static const uint8_t L[8] = { 0x8f, 0x8f, 0x8e, 0x8d, 0x8c, 0x89, 0x8a, 0x8b };
    spr_inmediata(0x2c0000u | L[(letter + of7) & 7], 120, (float)(32 * k - 5), GR_LETTER, 0);
}
static void gr_number(const char *form, float x, float y, float step, float size)   /* (each digit lies at the corner of a picture of 640 x 480) */
{
    char b[16]; int i; sprintf(b, form, gr.hearts);
    for (i = 0; b[i]; i++) if (b[i] != ' ') spr_inmediata_k(0x2c00b9, x + step * i + 320 * (size - 1), y + 240 * (size - 1), GR_HEARTS, b[i] - '0', size);
}
static void gr_hearts(void) { if (variante == 5) gr_number("%4d", 300, 224, 16, 1); else gr_number("%-4d", gr.final < 3 ? 293 : 299, gr.final < 3 ? 201 : 210, 20, 1.25f); }
static void gr_infarto(int t)
{
    int k;
    if (t < 300) {
        spr_inmediata(0x2c0066, 0, 0, GR_ROWS, 0);
        for (k = 0; k < 5 && t >= 30 * k; k++) gr_row(k, t <= 30 * (k + 1) ? t / 2 & 7 : gr.g[k], 0);
    }
    if (t >= 300 && !gr.scene) gr_enter();
    if (t < 345) gr.hearts = infarto_corazones();
    if (t >= 344 && gr.t < 344) gr_say();
    if (t > 344) gr_hearts();
}
static void gr_camp(int t)                                      /* (0.1 s and 7 times 0.075 s for each row) */
{
    const float s = t / 60.0f, row = 0.625f, girl = row * gr.rows + 2.5f; int k;
    if (s < girl - 0.5f) {
        spr_inmediata(gr.one ? 0x2b0062 : 0x2c0066, 0, 0, GR_ROWS, 0);
        for (k = 0; k < gr.rows && s >= row * k; k++) {
            const float u = s - row * k; const int g = gr.g[k] > 6 ? 6 : gr.g[k];
            gr_row(k, u >= row ? g : ((g + 8) % 6 + (u < 0.1f ? 0 : 1 + (int)((u - 0.1f) / 0.075f))) % 7, 1);
        }
    } else gr.sign = 0;
    if (s >= girl && !gr.scene) gr_enter();
    k = (int)((girl + 0.73f) * 60); if (t >= k && gr.t < k) gr_say();
    if (s >= girl + 1 && s < girl + 5) gr_hearts();
    gr.last = 180 + (int)(girl * 60) + 300;
}
static void gr_mission(int t)
{
    if (t >= 180 && !gr.scene) gr_enter();
    if (t >= 240 && gr.t < 240) gr_say();
    if (t >= 360 && gr.scene > 0) { spr_suelta(gr.scene - 1); gr.scene = -1; }
    gr.last = 180 + 360 + 60;
}
static void gr_over(int t)                                      /* knocked out (missions of kind 1) and left behind (6) have a sign of their own */
{
    const int in = variante == 2 ? 299 : 119, say = variante == 2 ? 344 : 180;
    if (gr.one && !gr.board && t < in) { gr.board = spr_crea_entera(rival_mis() && rival_mis()->tipo == 1 ? 0x2b0056 : 0x2b0050, GR_ROWS, 1) + 1; if (gr.board) gr.sign = 0; else gr.board = -1; }
    if (t >= in && !gr.scene) { if (gr.board > 0) spr_suelta(gr.board - 1); gr.board = -1; gr_enter(); }
    if (variante == 2) gr.hearts = infarto_corazones();
    if (t >= say && gr.t < say) gr_say();
    if (variante == 2 ? t > say : variante == 5 && t >= in + 60 && t < in + 300) gr_hearts();
}
/* each picture: 1 at the goal, 2 when the time is up, 0 the rest; and since when */
static void gr_picture(int mode, int now)
{
    const int t = mode == 1 ? now - 180 : now; int k;
    if (mode != gr.mode) { gr_end(); gr.mode = mode; if (mode == 1) { ex_sound(0xa0); rs_take(); } }
    if (!mode) { gr.sign = 1; return; }
    if ((variante != 2 && variante != 5 && variante != 6) || (mode == 1 && now < 20)) return;     /* (the goal's own pictures come first) */
    if (!gr.on) gr_start();
    gr.table = variante == 6 && gr.bank[1] && t >= 0 && t < 180;
    if (gr.on < 1 || t < 0) return;
    for (k = gr.t; k < t && k < gr.t + 10; k++) spr_paso();
    if (mode == 2) gr_over(t); else if (variante == 2) gr_infarto(t); else if (variante == 5) gr_camp(t); else gr_mission(t);
    gr.t = t;
}
static void gr_draw(void) { if (gr.on < 1) return; if (gr.table) rs_draw(); spr_dibuja(GR_ROWS, SPR_CAPAS, 130, 0); }
/* a stage on its own: what each road is for, from 35 positions before its junction until one is taken (0x1c5228) */
static struct { spr_banco_t *bank; int id, on, end; uint32_t t; } fk;
static void fk_step(int racing)
{
    const float left = (s_union - yo.s) / m_pos; const uint32_t t = (uint32_t)ex_time; int k;
    if (!racing || !ex_on || !camp_una || s_union < 0 || cur_rama >= 0 || left > 60) {
        if (fk.bank && ++fk.end > 8) spr_cierra(fk.bank), fk.bank = NULL;       /* (the last pictures are drawn) */
        if (!fk.bank) memset(&fk, 0, sizeof fk);
        return;
    }
    if (!fk.on) { fk.on = 1; gr_ahead("XG2BS"); }
    if (fk.on == 1 && left < 35) { fk.on = 2; fk.t = t; if ((fk.bank = spr_abre("XG2BS"))) fk.id = spr_crea_entera(0x2b005c, GR_ROWS, 0) + 1; }
    for (k = 0; fk.bank && fk.t != t && k < 10; k++) fk.t++, spr_paso();
    fk.t = t;
}
static int fk_draw(void) { if (fk.bank && !fk.end) spr_dibuja(GR_ROWS, SPR_CAPAS, 130, 0); return fk.on == 1 || fk.bank; }      /* 0: no such sign */
/* the PS2's mode 36, on the way back to the menu: a set of C2C's races has got its A (0x1a0d78, 0x1a1248, 0x1a1008) */
static struct { int on, t, sky; spr_banco_t *bank; int16_t line[8]; } pz;   /* on: 2 when it is over */
static void pz_close(void) { spr_suelta_todas(); pvr_wait_ready(); if (pz.bank) spr_cierra(pz.bank); memset(&pz, 0, sizeof pz); }
static int pz_start(void)
{
    const uint8_t *won; int row;
    if (pz.on) { pz.on = 0; return 0; }
    if (!ex_on || (variante != 5 && variante != 6) || !(won = ex_own("WON", 0)) || (row = menu_premio()) < 0) return 0;
    memcpy(pz.line, won + 16 * row, sizeof pz.line); curso_al_menu_ya(); hud_baja_tex(); spr_suelta_todas(); gr_ahead("XG42");    /* (without the course, or the texts' letters do not fit) */
    if (!(pz.bank = spr_abre("XG42")) || (pz.sky = spr_crea_entera(0x420000, 5, 5)) < 0) { pz_close(); return 0; }
    spr_crea_entera(row == 8 ? 0x420004 : 0x420003, 6, 5); spr_crea_entera(0x420001, 7, 5); ex_sound(0x16b); musica_pon(0x1c);
    menu_premio_visto(row); dbglog(DBG_INFO, "EXTRAS: the prize of set %d\n", row);
    pz.on = 1; fin_on = mundo_fuera = 1; return 1;
}
static int pz_step(uint32_t pad)
{
    int k;
    spr_paso(); if (++pz.t <= 200) return FIN_SIGUE;
    if (pz.sky >= 0 && spr_estado(pz.sky) >= 3) { spr_suelta(pz.sky); spr_crea(0x420000, 5, 0, 100, 1799); pz.sky = -1; }
    for (k = 0; k < 8 && pz.line[k] >= 0; k += 2) spr_inmediata(0x420002, 0, pz.line[k + 1], 9, pz.line[k]);
    if (!(pad & CONT_A)) return FIN_SIGUE;
    sfx_menu(SFX_ACEPTA); musica_para(); pz_close(); pz.on = 2; return FIN_MENU;
}
static void pz_draw(void) { if (pz.on == 1) spr_dibuja(5, 10, 130, 0); }
