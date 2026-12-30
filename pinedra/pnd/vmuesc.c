/* The memory card: a file a name in PND_SAVES (or .) */
#include <kos.h>
#include "vmuesc.h"
#include "host.h"
#include <signal.h>
#include <sys/time.h>

static const char *path(const char *name)
{
    static char p[512];
    const char *d = getenv("PND_SAVES");
    snprintf(p, sizeof p, "%s/%s", d ? d : ".", name);
    return p;
}

#undef vmufs_read
int vmufs_read(maple_device_t *dev, const char *fn, void **out, int *size)
{
    FILE *f = fopen(path(fn), "rb");
    if (!f)
        return -2;
    fseek(f, 0, SEEK_END);
    *size = ftell(f);
    rewind(f);
    *out = malloc(*size + 1);
    int ok = *out && fread(*out, 1, *size, f) == (size_t)*size;
    fclose(f);
    if (!ok)
        free(*out);
    return ok ? 0 : -1;
}

int vmuesc_escribe(maple_device_t *dev, const char *name, const uint8_t *buf, int n, vmuesc_diag_t *d)
{
    char tmp[520];
    snprintf(tmp, sizeof tmp, "%s.new", path(name));
    FILE *f = fopen(tmp, "wb");
    int ok = f && fwrite(buf, 1, n, f) == (size_t)n;
    ok = ok && !fflush(f) && !fsync(fileno(f));
    if (f)
        ok = !fclose(f) && ok;
    ok = ok && !rename(tmp, path(name));
    d->cod = ok ? 0 : VE_BLOQUE;
    d->fase = ok ? '-' : 'B';
    d->libres = 200, d->necesarios = n / 512;
    return d->cod;
}
void vmuesc_codigo(const vmuesc_diag_t *d, char *s, int n) { snprintf(s, n, "E%d", d->cod); }
void vmuesc_pantalla(maple_device_t *dev, const vmuesc_diag_t *last) { }
void vmuesc_letra(void) { }
void vmuesc_aviso(const char *a, const char *b) { fprintf(stderr, "%s\n%s\n", a, b); }

/* Leaving (MiSTer's menu, Select and Start, the core gone): the marks, miles and options that the game would only save at its
   next menu are saved first, by the game's own thread between two frames. After 2.5 s it ends without */
extern int menu_sin_guardar(void) __attribute__((weak));
extern int menu_guarda_vmu(void) __attribute__((weak));
volatile int pnd_leaving;
void pnd_save(void)
{
    static int once;
    if (menu_sin_guardar && menu_sin_guardar() && !once++)
        menu_guarda_vmu();
}
extern int dev_core_gone(void);
static void left(void) { _exit(dev_core_gone() || pnd_core_left ? 75 : 0); }      /* 75: the daemon's, another core was loaded */
static void time_up(int s) { left(); }
void pnd_quit(void)
{
    const struct itimerval t = { { 0, 0 }, { 2, 500000 } };
    if (pnd_leaving)
        return;
    if (!menu_sin_guardar || !menu_sin_guardar())
        left();
    signal(SIGALRM, time_up);
    setitimer(ITIMER_REAL, &t, 0);
    pnd_leaving = 1;
}
void pnd_leave(void)
{
    pnd_save();
    left();
}
