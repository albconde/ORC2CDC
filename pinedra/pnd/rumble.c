/* rumble.c   the pad's two motors, as the engine drives the DualShock's (main.c, vib_paso), by Linux's force feedback.
   MiSTer's main program holds the pads for itself, so their events don't come here, but the state of their buttons can be asked for
   and effects can be sent. With several pads the one that shakes is the one last moved. */
#include <errno.h>
#include <fcntl.h>
#include <linux/input.h>
#include <pthread.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>
#include "pnd_test.h"

enum { PADS = 8, AXES = ABS_HAT0Y + 1, LAST = 1000, AGAIN = 400 };      /* ms: an effect ends by itself if the game stops */
static struct pad { int fd, id, axis[AXES], step[AXES]; unsigned char keys[KEY_MAX / 8 + 1]; } pads[PADS];
static int n_pads, mine = -1;
static struct timespec seen;                                    /* /dev/input's time: it changes when a pad comes or goes */
static pthread_mutex_t m = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t wake;
static unsigned want;                                           /* the big motor << 16 | the small one */
static int moved, started;
static volatile long called;

static int bit(const unsigned char *b, int i) { return b[i / 8] >> (i % 8) & 1; }
static long now(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1000L + t.tv_nsec / 1000000;
}

/* what is pressed or moved on a pad since the last look */
static int look(struct pad *p)
{
    unsigned char k[sizeof p->keys] = { 0 };
    struct input_absinfo a;
    int hit = 0;
    if (ioctl(p->fd, EVIOCGKEY(sizeof k), k) < 0)
        return 0;
    for (unsigned i = 0; i < sizeof k; i++)
        hit |= k[i] & ~p->keys[i];
    memcpy(p->keys, k, sizeof k);
    for (int i = 0; i < AXES; i++)
        if (p->step[i] && ioctl(p->fd, EVIOCGABS(i), &a) >= 0 && abs(a.value - p->axis[i]) >= p->step[i])
            p->axis[i] = a.value, hit = 1;
    return hit;
}

static void find(void)
{
    struct stat s;
    if (stat("/dev/input", &s) || (s.st_mtim.tv_sec == seen.tv_sec && s.st_mtim.tv_nsec == seen.tv_nsec))
        return;
    seen = s.st_mtim;
    while (n_pads)
        close(pads[--n_pads].fd);
    mine = -1;
    for (int i = 0; i < 32 && n_pads < PADS; i++) {
        char name[32];
        unsigned char ff[FF_MAX / 8 + 1] = { 0 }, ab[ABS_MAX / 8 + 1] = { 0 };
        struct pad *p = &pads[n_pads];
        snprintf(name, sizeof name, "/dev/input/event%d", i);
        int fd = open(name, O_RDWR | O_NONBLOCK | O_CLOEXEC);
        if (fd < 0)
            continue;
        if (ioctl(fd, EVIOCGBIT(EV_FF, sizeof ff), ff) < 0 || !bit(ff, FF_RUMBLE)) {
            close(fd);
            continue;
        }
        memset(p, 0, sizeof *p);
        p->fd = fd, p->id = -1;
        ioctl(fd, EVIOCGBIT(EV_ABS, sizeof ab), ab);
        for (int k = 0; k < AXES; k++) {
            struct input_absinfo a;
            if (bit(ab, k) && ioctl(fd, EVIOCGABS(k), &a) >= 0) {
                p->axis[k] = a.value, p->step[k] = (a.maximum - a.minimum) / 6;
                if (p->step[k] < 1)
                    p->step[k] = 1;
            }
        }
        n_pads++;
    }
    if (n_pads == 1)
        mine = 0;
    const char *t = test_env("PND_RUMBLE");                     /* a pad's number, for the runs without a player */
    if (t && atoi(t) < n_pads)
        mine = atoi(t);
}

static void play(struct pad *p, int on)
{
    struct input_event e = { .type = EV_FF, .code = p->id, .value = on };
    if (p->id >= 0 && write(p->fd, &e, sizeof e) < 0 && test_env("PND_RUMBLE"))
        fprintf(stderr, "rumble: write %s\n", strerror(errno));
}
static void send(struct pad *p, unsigned v)
{
    struct ff_effect e = { .type = FF_RUMBLE, .id = p->id, .replay = { .length = LAST } };
    if (!v) {
        play(p, 0);
        return;
    }
    e.u.rumble.strong_magnitude = v >> 16;
    e.u.rumble.weak_magnitude = v & 0xFFFF;
    if (ioctl(p->fd, EVIOCSFF, &e) < 0) {
        if (test_env("PND_RUMBLE"))
            fprintf(stderr, "rumble: effect %s\n", strerror(errno));
        return;
    }
    p->id = e.id;
    play(p, 1);
}

static void *run(void *arg)
{
    cpu_set_t c;
    unsigned sent = 0;
    long at = 0, checked = -10000, looked = -10000;
    CPU_ZERO(&c);
    CPU_SET(0, &c);
    CPU_SET(1, &c);
    sched_setaffinity(0, sizeof c, &c);
    for (;;) {
        pthread_mutex_lock(&m);
        while (want == sent && !moved && !(sent && now() - at >= AGAIN)) {
            struct timespec t;
            long ms = now() + (sent ? 50 : 60000);
            t.tv_sec = ms / 1000, t.tv_nsec = ms % 1000 * 1000000;
            pthread_cond_timedwait(&wake, &m, &t);
        }
        if (now() - called > 500)                               /* the race is over, or loading */
            want = 0;
        unsigned v = want;
        int see = moved || test_env("PND_RUMBLE");
        moved = 0;
        pthread_mutex_unlock(&m);
        long t = now();
        if (t - checked > 1000)
            checked = t, find();
        if (see && t - looked >= 100) {
            looked = t;
            for (int i = 0; i < n_pads; i++)
                if (look(&pads[i]) && i != mine) {
                    if (mine >= 0 && sent)
                        send(&pads[mine], 0);
                    mine = i, sent = ~v;
                }
        }
        if (v != sent || (v && t - at >= AGAIN)) {
            if (mine >= 0)
                send(&pads[mine], v);
            if (test_env("PND_RUMBLE"))
                fprintf(stderr, "rumble %ld pad %d big %u small %u, %ld us\n", t, mine, v >> 24, (v & 0xFFFF) >> 8, (now() - t) * 1000);
            sent = v, at = t;
        }
        usleep(15000);                                          /* never more often than the game's own steps */
    }
    return 0;
}

/* each step of the game, 0 to 1 */
void pnd_rumble(float big, float small)
{
    const unsigned b = big <= 0 ? 0 : big >= 1 ? 0xFFFF : (unsigned)(big * 0xFFFF);
    /* the DualShock's small motor is only on or off: it is on in as many of each 8 steps as this number has ones (PS2 0x1023a0) */
    const unsigned s = __builtin_popcount((unsigned)(small * 24.0f) & 0xFF) * 0xFFFF / 8, v = b << 16 | s;
    called = now();
    if (v == want)
        return;
    pthread_mutex_lock(&m);
    want = v;
    pthread_cond_signal(&wake);
    pthread_mutex_unlock(&m);
}
/* the pad sent something */
void pnd_rumble_look(void)
{
    if (moved || !started)
        return;
    pthread_mutex_lock(&m);
    moved = 1;
    pthread_cond_signal(&wake);
    pthread_mutex_unlock(&m);
}
void pnd_rumble_start(void)
{
    pthread_t t;
    pthread_condattr_t a;
    pthread_condattr_init(&a);
    pthread_condattr_setclock(&a, CLOCK_MONOTONIC);
    pthread_cond_init(&wake, &a);
    started = !pthread_create(&t, 0, run, 0);
}
