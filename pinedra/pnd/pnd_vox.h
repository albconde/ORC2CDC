/* The image of the player's own PS2 disc, where the game's folder has it in ps2/ (PND_PS2: another one, or 0): its songs and
   its voices are played from it as they are, not the copies that the converted disc has in the Dreamcast's sound format, and
   the voices in the disc's five languages. VOICES.DAT, inside the program, has only where each one is (tools/extras/voices.py
   works it out): a voices' file is put together from pieces of the image and of the table. Without the image, the disc's */
#include <dirent.h>
#define VOX_IMAGE 0x80000000u                                   /* from this sector on: the image's own */
struct vox_file { char name[12]; uint32_t lang, size, first, n; };
struct vox_piece { uint32_t at, bytes, from; };                 /* from: a place in the image, or from VOX_IMAGE on in the table */
struct vox_head { char id[4]; uint32_t files, pieces, songs, own, own_size, dir[2][3], song[67][2]; struct vox_file f[]; };   /* dir: a pack's place, how long its list is, its sum */
__asm__(".pushsection .rodata\n.balign 4\nvox_own: .incbin \"w/pnd/VOICES.DAT\"\n.popsection");
extern const struct vox_head vox_own;
static int vox_fd = -1; static uint8_t *volatile vox_mem; static uint32_t vox_at[512];   /* the loose voices, in memory: they are asked for in the middle of a race */
static int vox_good(int fd)
{
    int i; uint32_t k, h; uint8_t *b;
    for (i = 0; i < 2; i++) {
        const uint32_t *const d = vox_own.dir[i];
        if (!(b = malloc(d[1]))) return 0;
        for (h = 0x811c9dc5, k = ex_part(fd, b, d[1], d[0]) ? 0 : ~0u; k < d[1]; k++) h = (h ^ b[k]) * 0x1000193;
        free(b); if (h != d[2]) return 0;
    }
    return 1;
}
static void vox_open(void)
{
    const char *const own = getenv("PND_PS2"); char name[512]; DIR *const d = own ? NULL : opendir("ps2"); const struct dirent *e;
    if (own && (vox_fd = open(own, O_RDONLY | O_CLOEXEC)) >= 0 && !vox_good(vox_fd)) { close(vox_fd); vox_fd = -1; }
    while (d && vox_fd < 0 && (e = readdir(d))) {
        const size_t n = strlen(e->d_name); if (n < 5 || strcasecmp(e->d_name + n - 4, ".iso")) continue;
        snprintf(name, sizeof name, "ps2/%s", e->d_name);
        if ((vox_fd = open(name, O_RDONLY | O_CLOEXEC)) >= 0 && !vox_good(vox_fd)) { close(vox_fd); vox_fd = -1; }
    }
    if (d) closedir(d);
    dbglog(DBG_INFO, "PS2: %s\n", vox_fd < 0 ? "no image: music and voices from the disc" : "music and voices from the image");
}
static int vox_find(const char *name, int lang)
{
    uint32_t k;
    for (k = 0; vox_fd >= 0 && k < vox_own.files; k++) if (vox_own.f[k].lang == (uint32_t)lang && !strncmp(vox_own.f[k].name, name, 12)) return (int)k;
    return -1;
}
static int vox_read(int file, uint32_t from, void *to, uint32_t n)
{
    const struct vox_file *const f = vox_own.f + file; const struct vox_piece *p = (const struct vox_piece *)(vox_own.f + vox_own.files) + f->first; uint32_t k, a, b;
    for (memset(to, 0, n), k = f->n; k--; p++) {
        a = p->at > from ? p->at : from; b = p->at + p->bytes < from + n ? p->at + p->bytes : from + n; if (a >= b) continue;
        if (p->from & VOX_IMAGE) memcpy((char *)to + (a - from), (const char *)&vox_own + vox_own.own + (p->from & ~VOX_IMAGE) + (a - p->at), b - a);
        else if (!ex_part(vox_fd, (char *)to + (a - from), b - a, (off_t)p->from + (a - p->at))) return 0;
    }
    return 1;
}
static void vox_ahead(int file)                                 /* all of its pieces asked for at once */
{
    const struct vox_file *const f = vox_own.f + file; const struct vox_piece *p = (const struct vox_piece *)(vox_own.f + vox_own.files) + f->first; uint32_t k;
    for (k = f->n; k--; p++) if (!(p->from & VOX_IMAGE)) posix_fadvise(vox_fd, p->from, p->bytes, POSIX_FADV_WILLNEED);
}
static void *vox_loose(void *lang)
{
    uint32_t k, n = 0; uint8_t *d; int pass;
    for (d = NULL, pass = 0; pass < 2; pass++, n = 0) {
        for (k = 0; k < vox_own.files && k < 512; k++) {
            const struct vox_file *const f = vox_own.f + k; if (f->name[0] != 'A' || f->lang != (uint32_t)(intptr_t)lang) continue;
            if (d) { if (!vox_read((int)k, 0, d + n, f->size)) return NULL; vox_at[k] = n; } n += (f->size + 31) & ~31u;
        }
        if (!pass && !(d = memalign(32, n + 32))) return NULL;
    }
    __sync_synchronize(); vox_mem = d; return NULL;
}
static const void *vox_voice(const char *name, int lang) { const int k = vox_mem ? vox_find(name, lang) : -1; return k < 0 ? NULL : vox_mem + vox_at[k]; }
