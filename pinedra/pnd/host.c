/* KallistiOS's kernel side on Linux: memory map, threads, clocks, vertical blank, disc, controller */
#include <kos.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/fb.h>
#include <linux/kd.h>
#include <sched.h>
#include <signal.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <time.h>
#include "dev.h"
#include "vr2.h"
#include "ta.h"
#include "pnd_test.h"
#include "host.h"

pnd_dev *pnd_vr2_dev(void);
unsigned long port_frames;
unsigned char *vr2_vram;
void hw_raise(int bit) { }
void pnd_ev(int what, int arg) { }
void pnd_lost_stats(void) { }
uint32_t pnd_models_ta_limit(uint32_t off) { return off; }
int __real_main(int argc, char **argv);
int pnd_replay(int argc, char **argv) __attribute__((weak));

void pnd_die(const char *what)
{
    fprintf(stderr, "outrun2: %s (%s)\n", what, strerror(errno));
    exit(1);
}

/* --- memory: the console's addresses are ours. Texture memory is the core's, mapped through the framebuffer device,
   the one that gives it write-combined, up to its mode's length: the mode is made long while it is mapped */
#define FB_MODE "/sys/module/MiSTer_fb/parameters/mode"
#define VRAM_PHYS 0x35800000u
#define VRAM_SIZE 0x00800000u

static int text(const char *path, char *s, size_t n, int put)
{
    FILE *f = fopen(path, put ? "w" : "r");
    if (!f)
        return 0;
    int ok = put ? fputs(s, f) >= 0 : fgets(s, n, f) != 0;
    return fclose(f) == 0 && ok;
}

static void fixed(uint32_t at, uint32_t size, int flags, int fd, off_t offset)
{
    void *p = mmap((void *)at, size, PROT_READ | PROT_WRITE, flags, fd, offset);
    if (p != (void *)at)
        pnd_die("the console's memory map");
}

/* before the driver's own mappings, which would take the addresses */
static void reserve_memory(void)
{
    fixed(PVR_RAM_INT_BASE, VRAM_SIZE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED_NOREPLACE, -1, 0);
    fixed(PVR_RAM_BASE, VRAM_SIZE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED_NOREPLACE, -1, 0);
    fixed(0xA05F0000u, 0x10000, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED_NOREPLACE, -1, 0);
}

static void map_memory(void)
{
    struct fb_fix_screeninfo fix;
    char was[96], ours[96], now[96];
    int tty = -1, fb = open("/dev/fb0", O_RDWR | O_CLOEXEC);
    long kd = 0;
    if (fb < 0 || ioctl(fb, FBIOGET_FSCREENINFO, &fix))
        pnd_die("no /dev/fb0");
    const uint32_t start = fix.smem_start, need = VRAM_PHYS + 2 * VRAM_SIZE - start;
    if (fix.smem_len < need) {
        tty = open("/dev/tty0", O_RDWR | O_CLOEXEC);
        if (tty < 0 || ioctl(tty, KDGETMODE, &kd) || ioctl(tty, KDSETMODE, KD_GRAPHICS) || !text(FB_MODE, was, sizeof was, 0))
            pnd_die("the framebuffer's mode");
        snprintf(ours, sizeof ours, "8888 1 640 1 %u", need);
        if (!text(FB_MODE, ours, 0, 1) || ioctl(fb, FBIOGET_FSCREENINFO, &fix) || fix.smem_len < need)
            pnd_die("the framebuffer's length");
    }
    fixed(PVR_RAM_INT_BASE, VRAM_SIZE, MAP_SHARED | MAP_FIXED, fb, VRAM_PHYS - start);
    void *second = mmap(0, VRAM_SIZE, PROT_READ | PROT_WRITE, MAP_SHARED, fb, VRAM_PHYS + VRAM_SIZE - start);
    if (second == MAP_FAILED)
        pnd_die("the second half of texture memory");
    close(fb);
    if (tty >= 0) {
        if (text(FB_MODE, now, sizeof now, 0) && !strncmp(now, ours, strlen(ours)))
            text(FB_MODE, was, 0, 1);
        if (kd != KD_GRAPHICS)
            ioctl(tty, KDSETMODE, KD_TEXT);
        close(tty);
    }
    vr2_vram = (unsigned char *)PVR_RAM_INT_BASE;
    memset(vr2_vram, 0, VRAM_SIZE);
    ta_start(second);
}

/* --- clocks */
static uint64_t t_first;
uint64_t timer_ns_gettime64(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1000000000ull + t.tv_nsec - t_first;
}
uint64_t timer_us_gettime64(void) { return timer_ns_gettime64() / 1000; }
uint64_t timer_ms_gettime64(void) { return timer_ns_gettime64() / 1000000; }

/* --- threads */
struct kthread { pthread_t id; void *(*f)(void *); void *arg; };
static struct kthread th_main;
static __thread kthread_t *th_self;

static void *th_run(void *p)
{
    th_self = p;
    return th_self->f(th_self->arg);
}
kthread_t *thd_create(bool detach, void *(*f)(void *), void *arg)
{
    kthread_t *t = calloc(1, sizeof *t);
    t->f = f, t->arg = arg;
    if (pthread_create(&t->id, 0, th_run, t)) {
        free(t);
        return 0;
    }
    if (detach)
        pthread_detach(t->id);
    return t;
}
kthread_t *thd_create_ex(const kthread_attr_t *a, void *(*f)(void *), void *arg) { return thd_create(a->create_detached, f, arg); }
kthread_t *thd_get_current(void) { return th_self; }
int thd_join(kthread_t *t, void **r)
{
    int e = pthread_join(t->id, r);
    free(t);
    return e;
}
int thd_set_prio(kthread_t *t, int prio) { return 0; }
void thd_sleep(unsigned ms) { usleep(ms * 1000); }
void thd_pass(void) { sched_yield(); }

static pthread_mutex_t irq = PTHREAD_RECURSIVE_MUTEX_INITIALIZER_NP;
static pthread_cond_t wake;
irq_mask_t irq_disable(void) { pthread_mutex_lock(&irq); return 0; }
void irq_restore(irq_mask_t m) { pthread_mutex_unlock(&irq); }
/* called with interrupts off, once: the wait opens the lock */
int genwait_wait(void *obj, const char *mesg, int timeout)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    t.tv_nsec += (timeout ? timeout : 1000) % 1000 * 1000000L, t.tv_sec += (timeout ? timeout : 1000) / 1000;
    if (t.tv_nsec >= 1000000000L)
        t.tv_nsec -= 1000000000L, t.tv_sec++;
    return pthread_cond_timedwait(&wake, &irq, &t) ? -1 : 0;
}
void genwait_wake_all(void *obj) { pthread_cond_broadcast(&wake); }

/* --- the vertical blank: a thread on the clock, 59.94 a second */
static struct { vbl_hnd_t f; void *data; } vbl[8];
static int n_vbl;
volatile uint32_t pnd_vblanks;
int vblank_handler_add(vbl_hnd_t h, void *data)
{
    irq_disable();
    vbl[n_vbl].f = h, vbl[n_vbl].data = data;
    int k = n_vbl++;
    irq_restore(0);
    return k;
}
/* with the core there, the screen's own (its fields' count): the clock's drifts from it, and a picture every some seconds stayed twice */
int pnd_lock = 1;
static void *vbl_thread(void *a)
{
    struct timespec t;
    uint32_t seen = 0;
    int lost = 0;
#ifdef PRUEBA_AUTO
    pnd_lock = !getenv("PND_LOCK") || atoi(getenv("PND_LOCK"));
#endif
    clock_gettime(CLOCK_MONOTONIC, &t);
    for (;;) {
        t.tv_nsec += 16683333;
        if (t.tv_nsec >= 1000000000L)
            t.tv_nsec -= 1000000000L, t.tv_sec++;
        clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &t, 0);
        const uint32_t now = pnd_lock ? pnd_vr2_fields() : seen;
        if (now != seen)                /* it had begun: earlier next time */
            lost++, t.tv_nsec -= lost > 2 ? 500000 : 0, seen = now;
        else if (pnd_lock && now) {
            for (int i = 0; i < 30 && pnd_vr2_fields() == seen; i++)
                usleep(50);
            if (pnd_vr2_fields() != seen) {
                seen = pnd_vr2_fields(), lost = 0;
                clock_gettime(CLOCK_MONOTONIC, &t);
                t.tv_nsec -= 316667;    /* (16.6667 ms from here, and .3 before) */
            }
        }
        if (t.tv_nsec < 0)
            t.tv_nsec += 1000000000L, t.tv_sec--;
        irq_disable();
        pnd_vblanks++;
        for (int i = 0; i < n_vbl; i++)
            vbl[i].f(0, vbl[i].data);
        pthread_cond_broadcast(&wake);
        irq_restore(0);
    }
    return 0;
}
void pnd_vblank_after(uint32_t last)
{
    irq_disable();
    while (pnd_vblanks == last && !pnd_leaving)
        genwait_wait(0, 0, 100);
    irq_restore(0);
}

/* --- disc: the data track's file, 2048 bytes a sector from LBA 45000 */
static int disc = -1;
int cdrom_read_sectors_ex(void *buffer, uint32_t sector, size_t cnt, bool dma)
{
    size_t n = cnt * 2048, k = 0;
    off_t at = ((off_t)sector - 150 - 45000) * 2048;
    if (at < 0)
        return ERR_SYS;
    while (k < n) {
        ssize_t r = pread(disc, (char *)buffer + k, n - k, at + k);
        if (r < 0)
            return ERR_SYS;
        if (!r) {
            memset((char *)buffer + k, 0, n - k);
            break;
        }
        k += r;
    }
    return ERR_OK;
}
int cdrom_reinit(void) { return ERR_OK; }
int cdrom_read_toc(cd_toc_t *toc, bool high) { return ERR_SYS; }

/* --- controller: the core's input ring, which has it as MiSTer's main program maps it (bits: right left down up,
   A B X Y, L R Select Start, L2 R2 L3 R3) */
static unsigned scripted(void)
{
    /* PND_KEYS=seconds:pad,...: each held for a fifth of a second (negative: held until the next) */
    static const char *keys;
    static int asked;
    if (!asked)
        keys = test_env("PND_KEYS"), asked = 1;
    unsigned on = 0;
    double t = timer_us_gettime64() / 1e6;
    for (const char *p = keys; p && *p; p = strchr(p, ',') ? strchr(p, ',') + 1 : 0) {
        double at = fabs(atof(p));
        const char *c = strchr(p, ':'), *n = strchr(p, ',');
        double until = *p == '-' ? (n ? fabs(atof(n + 1)) : 1e9) : at + 0.2;
        if (c && t >= at && t < until)
            on |= strtoul(c + 1, 0, 0);
    }
    return on;
}

extern void pnd_rumble_start(void), pnd_rumble_look(void);       /* rumble.c */
static void pad_read(cont_state_t *s)
{
    static uint32_t next = ~0u, pad, stick, keys;
    pnd_dev *d = pnd_vr2_dev();
    memset(s, 0, sizeof *s);
    if (d) {
        volatile uint32_t *c = dev_ptr(d, PND_CTRL);
        uint32_t n = c[0x2000 / 4];
        if (next == ~0u || (int32_t)(n - next) < 0)
            next = n;
        if (n - next > 256)
            next = n - 256;
        for (; next != n; next++) {
            volatile uint32_t *e = c + 0x2800 / 4 + 2 * (next & 255);
            uint32_t p = e[0], h = e[1];
            if ((h >> 16) != (next & 0xFFFF))
                break;
            switch ((h >> 12) & 15) {
            case 1: {
                /* arrows, Z X A S as A B X Y, Enter, Q W as the triggers */
                static const uint16_t code[] = { 0x174, 0x16B, 0x172, 0x175, 0x1A, 0x22, 0x1C, 0x1B, 0, 0, 0, 0x5A, 0x15, 0x1D };
                for (unsigned i = 0; i < sizeof code / sizeof *code; i++)
                    if (code[i] && code[i] == (p & 0x1FF))
                        keys = (p >> 9) & 1 ? keys | 1u << i : keys & ~(1u << i);
                break;
            }
            case 3: pad = p; pnd_rumble_look(); break;
            case 4: stick = p; pnd_rumble_look(); break;
            }
        }
    }
    static const struct { int bit; uint32_t to; } map[] = {
        { 4, CONT_A }, { 5, CONT_B }, { 6, CONT_X }, { 7, CONT_Y }, { 11, CONT_START },
    };
    const uint32_t on = pad | keys | scripted();
    const int x = (int8_t)stick, y = (int8_t)(stick >> 8);
    for (unsigned i = 0; i < sizeof map / sizeof *map; i++)
        if (on >> map[i].bit & 1)
            s->buttons |= map[i].to;
    /* the main program presses the d-pad too while the stick is past its threshold */
    if ((on & 1) && x < 32) s->buttons |= CONT_DPAD_RIGHT;
    if ((on & 2) && x > -32) s->buttons |= CONT_DPAD_LEFT;
    if ((on & 4) && y < 32) s->buttons |= CONT_DPAD_DOWN;
    if ((on & 8) && y > -32) s->buttons |= CONT_DPAD_UP;
    s->joyx = x, s->joyy = y;
    s->joy2x = (int8_t)(stick >> 16), s->joy2y = (int8_t)(stick >> 24);
    s->ltrig = on & (1 << 8 | 1 << 12) ? 255 : 0;
    s->rtrig = on & (1 << 9 | 1 << 13) ? 255 : 0;
    if ((on & 0xC00) == 0xC00)          /* Select and Start: back to the menu */
        pnd_quit();
}

static maple_device_t m_pad = { .valid = 1, .port = 0, .unit = 0, .info = { .functions = MAPLE_FUNC_CONTROLLER } };
static maple_device_t m_card = { .valid = 1, .port = 0, .unit = 1, .info = { .functions = MAPLE_FUNC_MEMCARD } };
maple_device_t *maple_enum_type(size_t n, uint32_t func)
{
    return n ? 0 : func & MAPLE_FUNC_CONTROLLER ? &m_pad : func & MAPLE_FUNC_MEMCARD ? &m_card : 0;
}
maple_device_t *maple_enum_dev(int p, int u) { return p ? 0 : u == 0 ? &m_pad : u == 1 ? &m_card : 0; }
void *maple_dev_status(maple_device_t *dev)
{
    static pthread_mutex_t m = PTHREAD_MUTEX_INITIALIZER;
    static cont_state_t s;
    cont_state_t now;
    pthread_mutex_lock(&m);
    pad_read(&now);
    s = now;
    pthread_mutex_unlock(&m);
    return &s;
}
int purupuru_rumble(maple_device_t *dev, const purupuru_effect_t *effect) { return 0; }
int vmu_draw_lcd(maple_device_t *dev, const void *bitmap) { return 0; }

/* --- the rest of the machine */
int flashrom_get_region(void) { return FLASHROM_REGION_US; }
uint32_t g2_read_32(uintptr_t a) { return 0; }
void g2_write_32(uintptr_t a, uint32_t v) { }
uint16_t net_crc16ccitt(const uint8_t *data, int size, uint16_t start)
{
    uint16_t rv = start, tmp;
    while (size--) {
        tmp = (rv >> 8) ^ *data++;
        tmp ^= tmp >> 4;
        rv = (rv << 8) ^ (tmp << 12) ^ (tmp << 5) ^ tmp;
    }
    return rv;
}
#include "font.h"
size_t bfont_draw(void *b, uint32_t width, bool opaque, uint32_t c)
{
    uint16_t *o = b;
    if (c < 32 || c > 255)
        return 12;
    for (int y = 0; y < 24; y++, o += width)
        for (int x = 0; x < 12; x++)
            if (font[c - 32][y] & 0x8000 >> x)
                o[x] = 0xFFFF;
            else if (opaque)
                o[x] = 0;
    return 12;
}
void bfont_draw_str(void *b, uint32_t width, bool opaque, const char *str)
{
    uint16_t *o = b;
    for (; *str; str++)
        o += *str == '\n' ? 0 : bfont_draw(o, width, opaque, (uint8_t)*str);
}

int8_t vid_check_cable(void) { return CT_VGA; }
uint16_t *vram_s = (uint16_t *)PVR_RAM_BASE;
static vid_mode_t mode = { .generic = DM_640x480, .width = 640, .height = 480, .pm = PM_RGB565 };
vid_mode_t *vid_mode = &mode;
void vid_set_mode(int dm, vid_pixel_mode_t pm) { }
void vid_clear(uint8_t r, uint8_t g, uint8_t b) { }
void vid_waitvbl(void) { pnd_vblank_after(pnd_vblanks); }

/* --- the matrix bank */
float pnd_xm[16] __attribute__((aligned(16)));
void mat_load(const matrix_t *m) { memcpy(pnd_xm, m, sizeof pnd_xm); }
void mat_store(matrix_t *m) { memcpy(m, pnd_xm, sizeof pnd_xm); }
void mat_apply(const matrix_t *m)
{
    const float *b = (const float *)m;
    float r[16];
    for (int i = 0; i < 4; i++)
        for (int j = 0; j < 4; j++)
            r[4 * i + j] = b[4 * i] * pnd_xm[j] + b[4 * i + 1] * pnd_xm[4 + j] + b[4 * i + 2] * pnd_xm[8 + j] + b[4 * i + 3] * pnd_xm[12 + j];
    memcpy(pnd_xm, r, sizeof r);
}

/* PND_PROF=FILE: the last 32768 samples, written every 2000: program counter, thread (from the main one), system call (r7),
   microseconds since the start */
#include <sys/time.h>
#include <ucontext.h>
#define PROF 32768u
static uint32_t prof_pc[PROF][4];
static volatile uint32_t prof_n;
static const char *prof_file;
static void prof_tick(int s, siginfo_t *i, void *context)
{
    const int keep = errno;
    const mcontext_t *m = &((ucontext_t *)context)->uc_mcontext;
    uint32_t *o = prof_pc[prof_n++ & (PROF - 1)];
    o[0] = m->arm_pc, o[1] = gettid() - getpid(), o[2] = m->arm_r7, o[3] = timer_us_gettime64();
    if (prof_n % 2000 == 0) {
        const int fd = open(prof_file, O_WRONLY | O_CREAT | O_TRUNC, 0644);
        if (fd >= 0 && (write(fd, (void *)&prof_n, 4) < 0 || write(fd, prof_pc, sizeof prof_pc) < 0))
            prof_file = "/dev/null";
        close(fd);
    }
    errno = keep;
}
static void prof_start(void)
{
    struct sigaction a = { .sa_sigaction = prof_tick, .sa_flags = SA_SIGINFO | SA_RESTART };
    const struct itimerval t = { { 0, 2000 }, { 0, 2000 } };
    if (!(prof_file = test_env("PND_PROF")))
        return;
    sigaction(SIGPROF, &a, 0);
    setitimer(ITIMER_PROF, &t, 0);
}

#ifdef PGO                              /* (pgo.sh: the training build) */
extern void __gcov_dump(void);
static void quit(int s) { __gcov_dump(); _exit(0); }
#else
static void quit(int s) { pnd_quit(); }
#endif

/* the whole program again, as when it is left and started: this processor and priority were the game's thread's */
static char **args;
void pnd_again(void)
{
    cpu_set_t c;
    CPU_ZERO(&c);
    CPU_SET(0, &c);
    CPU_SET(1, &c);
    sched_setaffinity(0, sizeof c, &c);
    setpriority(PRIO_PROCESS, 0, 0);
    setitimer(ITIMER_PROF, &(struct itimerval){ { 0, 0 }, { 0, 0 } }, 0);
    setenv("PND_AGAIN", "1", 1);
    execv("/proc/self/exe", args);
    _exit(0);
}

/* pnd_make.h
void pnd_disc_folder(char *to, size_t n)
{
    const char *const d = args[1] ? args[1] : "", *const e = strrchr(d, '/');
    snprintf(to, n, "%.*s", e ? (int)(e - d) : 0, d);
}
int ps2make(const char *image, const char *dir, const char *lang, const char *track);
*/
int __wrap_main(int argc, char **argv)
{
//    if (argc == 5 && !strcmp(argv[1], "--ps2make")) return ps2make(argv[2], argv[3], argv[4], NULL);      /* pnd_make.h */
    args = argv;
    const char *d = argc > 1 ? argv[1] : "track03.iso";
    pthread_condattr_t a;
    cpu_set_t c;
    pthread_t v;
    if ((disc = open(d, O_RDONLY | O_CLOEXEC)) < 0)
        pnd_die(d);
    setvbuf(stdout, 0, _IOLBF, 0);
    t_first = timer_ns_gettime64();
    setenv("PND_VR2", "1", 1);
    setenv("PND_VR2_FIELD", "0", 0);
    signal(SIGTERM, quit);
    signal(SIGINT, quit);
    reserve_memory();
    if (pnd_vr2_on() != 1)
        pnd_die("the core");
    map_memory();
    pthread_condattr_init(&a);
    pthread_condattr_setclock(&a, CLOCK_MONOTONIC);
    pthread_cond_init(&wake, &a);
    extern int dev_thread_nice(void);
    setpriority(PRIO_PROCESS, 0, dev_thread_nice());    /* (files copied over the network took frames from the game) */
    pthread_create(&v, 0, vbl_thread, 0);
    pnd_sound_start();
    pnd_rumble_start();
    /* MiSTer's main program keeps the other processor busy */
    CPU_ZERO(&c);
    CPU_SET(0, &c);
    th_main.id = pthread_self();
    th_self = &th_main;
    pthread_setaffinity_np(th_main.id, sizeof c, &c);
    prof_start();
    if (pnd_replay)
        return pnd_replay(argc, argv);
    return __real_main(1, argv);
}
