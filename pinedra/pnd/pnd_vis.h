/* VISTAS.DAT, inside the program: what shows from each section of a stage, to the pixel (tools/vistas works it out). The
   disc's own lists were made to fit a console's memory: used as they come they miss pieces, widened they send twice what
   shows. For a stage that is not in it, or whose strips are not the ones it was made from, the disc's. */
struct vis_tab { char name[16]; uint32_t strips, sections, sum, at, bytes; };   /* sum: of the strips it was made from; at: where
                    each list starts, then the lists: a section's changes from the one before; the last ones, whole: from each
                    part of the junction before the stage, the nearest first */
struct vis_head { char id[4]; uint32_t n, parts; float from[29]; struct vis_tab tab[]; };   /* from: the metres to the stage where each part starts */
__asm__(".pushsection .rodata\n.balign 4\nvis_own: .incbin \"w/pnd/VISTAS.DAT\"\n.popsection");
extern const struct vis_head vis_own;
static const struct vis_head *vis_dat = &vis_own;
static uint32_t **vis_data, vis_n;
static pthread_once_t vis_once = PTHREAD_ONCE_INIT;
static pthread_mutex_t vis_lock = PTHREAD_MUTEX_INITIALIZER;
static void vis_read(void)
{
#ifdef PRUEBA_AUTO
    if (getenv("PND_VISTAS")) {       /* another file, or none */
        FILE *const f = fopen(getenv("PND_VISTAS"), "rb");
        void *const b = calloc(1, 16 << 20);
        if (f)
            fread(b, 1, 16 << 20, f), fclose(f);
        vis_dat = b;
    }
#endif
    if (!memcmp(vis_dat->id, "VIS5", 4) && (vis_data = calloc(vis_dat->n, sizeof *vis_data)))
        vis_n = vis_dat->n;
}
/* a copy, made while the stage loads: read where they are, they would come from the card in the middle of a race */
static uint32_t *vis_load(const struct vis_tab *t)
{
    uint32_t *const d = malloc(t->bytes);
    return d ? memcpy(d, (const char *)vis_dat + t->at, t->bytes) : 0;
}
static int vis_part(float left)
{
    int k = vis_dat->parts - 1;
    while (k > 0 && left < vis_dat->from[k])
        k--;
    return k;
}
static int vis_take(const char *name, modelo_t *m)
{
    const uint32_t *w = (const uint32_t *)m->mallas;
    const struct vis_tab *t;
    uint32_t i, sum = 0;
    int ok = 0;
    pthread_once(&vis_once, vis_read);
    for (i = 0; i < vis_n && strncmp(vis_dat->tab[i].name, name, sizeof t->name); i++)
        ;
    t = vis_dat->tab + i;
    if (i == vis_n || t->strips != m->nmallas || t->sections != m->nsec)
        return 0;
    for (const uint32_t *const e = (const uint32_t *)(m->mallas + m->nmallas); w < e; w++)
        sum = sum * 31 + *w;
    if (sum != t->sum)
        return 0;
    pthread_mutex_lock(&vis_lock);
    if (vis_data[i] || (vis_data[i] = vis_load(t)))
        m->sec_ini = vis_data[i], m->pvs_l = (const uint8_t *)(vis_data[i] + m->nsec + vis_dat->parts + 1), ok = 1;
    pthread_mutex_unlock(&vis_lock);
    return ok;
}
