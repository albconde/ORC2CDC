/* KallistiOS's PowerVR interface over the SPEC VR2 core: the parameters written straight into the core's memory */
#include <kos.h>
#include <arm_neon.h>
#include <float.h>
#include <pthread.h>
#include <sched.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/syscall.h>
#include <unistd.h>
#include "pvr_internal.h"
#include "vr2.h"
#include "host.h"
#include "pnd_test.h"
#include "ta.h"
#include "vtx4.h"

extern unsigned long port_frames;
volatile pvr_state_t pvr_state;
uint32_t pvr_dr_addr;                   /* where the next 32-byte parameter goes */
static uint32_t ta_at, ta_end;          /* up to here given to the filter; the area's end */
static int slot, vbl_last;
static volatile int in_frame;
static uint32_t n_kept;
static unsigned long n_frames;
#ifdef PRUEBA_AUTO
static int stats = -1;
#else
enum { stats = 0 };                     /* (test builds measure) */
#endif

#define REG(o) (*(volatile uint32_t *)(0xA05F8000u + (o)))
#define STAGE 0x280000u
static uint32_t stage[STAGE / 4] __attribute__((aligned(64)));  /* the engine's parameters, before ta.c */
static uint32_t ta_first, fill, fill_at;         /* the filter's: the core's copy, what is written, what it has been told of */

/* The filter opens and closes the frames on the core too, so that the game goes on with the next one meanwhile: what
   they need as it was at their moment */
static struct frame {
    uint8_t open[0x2000], shut[0x2000];             /* the registers */
    uint32_t argb, z;
    int slot;
    unsigned long n;
} fr[2] __attribute__((aligned(64)));
static volatile uint32_t n_shut;                    /* frames closed */

/* what the core reads through the 32-bit path: the background polygon and the region array, in the last 4 KB */
#define OBJ32 0x3FF800u
static volatile uint32_t *path32(uint32_t a)
{
    return (volatile uint32_t *)(PVR_RAM_INT_BASE + (((a & 0x3FFFFC) << 1) | (a & 0x400000 ? 4 : 0)));
}
#define POOL_TOP (PVR_RAM_INT_TOP - 4096)

static uintptr_t pool;
extern void *pvr_int_malloc(size_t bytes);
extern void pvr_int_free(void *p);
extern struct mallinfo pvr_int_mallinfo(void);
void *pvr_int_sbrk(size_t n)
{
    if (pool + n > POOL_TOP)
        return (void *)-1;
    void *p = (void *)pool;
    pool += n;
    return p;
}
pvr_ptr_t pvr_mem_malloc(size_t n) { return pvr_int_malloc(n); }
void pvr_mem_free(pvr_ptr_t p) { pvr_int_free(p); }
size_t pvr_mem_available(void) { return pvr_int_mallinfo().fordblks + (POOL_TOP - pool); }

int pvr_init(const pvr_init_params_t *p)
{
    static const struct { uint32_t reg, v; } set[] = {
        { 0x020, 0x300000 }, { 0x02C, 0x3FFC00 }, { 0x074, 1 }, { 0x078, 0x3F800000 }, { 0x07C, 0x0027DF77 },
        { 0x098, 0x00800408 }, { 0x0BC, 0xFFFFFFFF }, { 0x0C0, 0 }, { 0x0E4, 0 }, { 0x108, 0 }, { 0x11C, 0xFF },
    };
    static const uint32_t tile[6] = { 0x80000000, 0x80000000, 0x100, 0x80000000, 0x80000000, 0x80000000 };
    for (unsigned i = 0; i < sizeof set / sizeof *set; i++)
        REG(set[i].reg) = set[i].v;
    for (unsigned i = 0; i < 6; i++)
        *path32(0x3FFC00 + 4 * i) = tile[i];
    if (!pool)
        pool = PVR_RAM_INT_BASE;
    pvr_state.valid = 1;
    pvr_state.w = 640, pvr_state.h = 480;
    pvr_state.zclip = 0.0001f;
    return 0;
}
int pvr_shutdown(void) { return 0; }

void pvr_set_bg_color(float r, float g, float b) { pvr_state.bg_color = PVR_PACK_COLOR(0, r, g, b); }
void pvr_set_shadow_scale(bool enable, float scale) { REG(0x074) = (enable ? 0x100 : 0) | ((uint32_t)(scale * 255.0f) & 0xFF); }
int pvr_get_stats(pvr_stats_t *s)
{
    memset(s, 0, sizeof *s);
    s->vbl_count = pnd_vblanks, s->frame_count = n_frames;
    return 0;
}
void pvr_set_pal_format(pvr_palfmt_t f) { REG(0x108) = f; }

void pvr_txr_load(const void *src, pvr_ptr_t dst, uint32_t n)
{
    n = (n + 3) & ~3u;
    memcpy(dst, src, n);
    ta_loaded(src, (uintptr_t)dst, n);
}
int pvr_txr_load_dma(const void *src, pvr_ptr_t dst, size_t n, bool block, pvr_dma_callback_t cb, void *d)
{
    pvr_txr_load(src, dst, n);
    if (cb)
        cb(d);
    return 0;
}

/* PND_STATS: a frame's times, ms: the game thread's own, its waits for the core and for the filter; and how many
   screen fields frames took */
static double cpu_ms, core_ms, filter_ms, late_cpu, late_core;
static unsigned fields[5], lates;
static double stamp(clockid_t c)
{
    struct timespec t;
    clock_gettime(c, &t);
    return t.tv_sec * 1e3 + t.tv_nsec / 1e6;
}
__attribute__((unused)) static void measure(void)
{
    static double cpu0, core0;
    static uint32_t v0;
    const double c = stamp(CLOCK_THREAD_CPUTIME_ID);
    const uint32_t f = pnd_vblanks - v0;
    fields[f > 4 ? 4 : f]++;
    if (f > 1)
        lates++, late_cpu += c - cpu0, late_core += core_ms - core0;
    cpu_ms += c - cpu0, cpu0 = c, core0 = core_ms, v0 = pnd_vblanks;
}

/* a frame a vertical blank at most (in a race the engine keeps the pace itself), and one before this still drawing
   at most; near the starting grid, or with the filter busy, two: neither processor waits for the other */
int pnd_paced, pnd_start;
volatile int pnd_busy;                  /* frames left since the filter last took nearly a whole one */
int pvr_wait_ready(void)
{
    if (pnd_leaving)
        pnd_leave();
    if (!pnd_paced && pnd_vblanks == vbl_last)
        pnd_vblank_after(vbl_last);
    const double t = stats > 0 ? stamp(CLOCK_MONOTONIC) : 0;
    double f = t;
    for (unsigned n = 0; ; n++) {
        const uint32_t in_filter = (uint32_t)n_frames - n_shut;
        __sync_synchronize();           /* (a frame closed in between counts twice, not never) */
        if (in_filter + pnd_vr2_pending() <= 1u + (pnd_start || pnd_busy))
            break;
        usleep(in_filter ? 50 : 100);
        if (in_filter && stats > 0)
            f = stamp(CLOCK_MONOTONIC);
        if (n % 2000 == 1999 && pnd_vr2_left())
            pnd_quit();
        if (pnd_leaving)
            pnd_leave();
        if (n == 20000)                 /* over a second: the core does not end that frame */
            pnd_save(), pnd_vr2_hung();
    }
    if (stats > 0)
        filter_ms += f - t, core_ms += stamp(CLOCK_MONOTONIC) - f;
    return 0;
}

/* back at the area's start while the filter may still read from wrap_lo on, until it has done the piece wrap_at */
static uint32_t wrap_lo, wrap_at, most, wrap_waits, wrap_hits;

/* The filter runs on the other processor: pieces of whole strips go to it in order, between a frame's opening and its
   closing (no strips: e says which) */
#define PIECES 1024u
#define OPEN ((const uint32_t *)1)
#define SHUT ((const uint32_t *)2)
static struct { const uint32_t *s, *e; } piece[PIECES];
static volatile uint32_t p_in, p_out;
static volatile int asleep;
static pthread_mutex_t p_lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t p_more = PTHREAD_COND_INITIALIZER;

static void dump(unsigned long n);
static void open_frame(const struct frame *f)
{
    uint32_t room;
    pnd_open_regs = f->open;
    pnd_frame_n = (uint32_t)f->n;
    pnd_vr2_list_init(f->slot);
    ta_first = fill = fill_at = (uintptr_t)pnd_vr2_ta_next(&room);
    ta_frame((void *)(uintptr_t)fill);
}
static void shut_frame(struct frame *f)
{
    static unsigned k;
    const uint32_t at = OBJ32 + 64 * (k++ & 3);
    const union { float f; uint32_t u; } e = { FLT_EPSILON }, w = { pnd_w }, h = { pnd_h };
    const uint32_t bg[15] = { 0x90800000, 0x20800440, 0, 0, h.u, e.u, f->argb, 0, 0, e.u, f->argb, w.u, h.u, e.u, f->argb };
    for (int i = 0; i < 15; i++)
        *path32(at + 4 * i) = bg[i];
    *(uint32_t *)(f->shut + 0x08C) = 0x01000000 | (at - 0x300000) << 1;
    *(uint32_t *)(f->shut + 0x088) = f->z;
    pnd_open_regs = f->shut;
    dump(f->n);
    port_frames = f->n;
    pnd_vr2_render(f->slot, 0);
    pnd_vr2_tick();
}

static volatile int want_all;           /* the strips that wait in ta.c are to be done now */
static void *filter(void *unused)
{
    cpu_set_t c;
    CPU_ZERO(&c);
    CPU_SET(1, &c);
    pthread_setaffinity_np(pthread_self(), sizeof c, &c);
    prctl(PR_SET_TIMERSLACK, 1000ul);
    setpriority(PRIO_PROCESS, syscall(SYS_gettid), -10);    /* (lower and MiSTer's main program reads the pads late) */
    double took = 0;
    for (unsigned idle = 0;;) {
        if (p_in == p_out) {
            if (want_all) {
                void *end;
                ta_catch_up(&end);
                if (in_frame && (uintptr_t)end != fill_at)
                    pnd_vr2_ta_commit((uintptr_t)end - fill_at), fill_at = fill = (uintptr_t)end;
                __sync_synchronize();
                want_all = 0;
            }
            if (++idle < 400) {
                __asm__ volatile("yield");
                continue;
            }
            if (in_frame) {             /* (each wake-up would cost the game thread 30 us) */
                usleep(50);
                continue;
            }
            pthread_mutex_lock(&p_lock);
            asleep = 1;
            __sync_synchronize();
            while (p_in == p_out && !want_all)
                pthread_cond_wait(&p_more, &p_lock);
            asleep = 0;
            pthread_mutex_unlock(&p_lock);
        }
        idle = 0;
        __sync_synchronize();
        const uint32_t *const s = piece[p_out % PIECES].s, *const e = piece[p_out % PIECES].e;
        if (e == OPEN)
            open_frame((const struct frame *)s);
        else if (e == SHUT) {
            /* what hides costs this thread, what is not hidden costs the core: whoever is late gets less */
            if (pnd_vr2_pending())
                ta_least = ta_least > 206 ? ta_least * .97f : 200;
            else
                ta_least = took > 14 ? ta_least < 1550 ? ta_least * 1.03f : 1600 : ta_least + (400 - ta_least) * .02f;
            shut_frame((struct frame *)s);
            pnd_busy = took > 15.5 ? 120 : pnd_busy ? pnd_busy - 1 : 0;
            took = 0;
        } else {
            void *end;
            const double t = stamp(CLOCK_MONOTONIC);
            ta_filter(s, e, &end);
            took += stamp(CLOCK_MONOTONIC) - t;
            fill = (uintptr_t)end;
            if (fill != fill_at)
                pnd_vr2_ta_commit(fill - fill_at);
            fill_at = fill;
        }
        __sync_synchronize();
        n_shut += e == SHUT;
        p_out++;
    }
    return 0;
}

static void drained(void)
{
    while (p_out != p_in)
        usleep(50);
    __sync_synchronize();
}
void pvr_strips_read(void)                          /* before a model's vertices go or move */
{
    drained();
    if (in_frame) {
        want_all = 1;
        __sync_synchronize();
        if (asleep) {
            pthread_mutex_lock(&p_lock);
            pthread_cond_signal(&p_more);
            pthread_mutex_unlock(&p_lock);
        }
        while (want_all)
            usleep(50);
    }
    ta_moved();
}

static void put(const void *s, const void *e)
{
    static pthread_t id;
    if (!id)
        pthread_create(&id, 0, filter, 0);
    while (p_in - p_out == PIECES)
        usleep(50);
    piece[p_in % PIECES].s = s, piece[p_in % PIECES].e = e;
    __sync_synchronize();
    p_in++;
    __sync_synchronize();
    if (asleep) {
        pthread_mutex_lock(&p_lock);
        pthread_cond_signal(&p_more);
        pthread_mutex_unlock(&p_lock);
    }
}

static void give(uint32_t least);
uint32_t pvr_later;
static float kept[256][16] __attribute__((aligned(32)));
const float *pvr_keep_xm(void)
{
    #define KEPT (sizeof kept / sizeof *kept / 2)       /* a frame's (it takes some 15), those of the one before in use */
    if (n_kept == KEPT)
        give(0), drained(), n_kept = 0;
    float *m = kept[(n_frames & 1) * KEPT + n_kept++];
    return memcpy(m, pnd_xm, sizeof *kept);
}

static void give(uint32_t least)
{
    if (pvr_dr_addr - ta_at + pvr_later < least || pvr_dr_addr == ta_at)
        return;
    pvr_later = 0;
    const int caught_up = p_in == p_out;
    const uint32_t size = pvr_dr_addr - ta_at;
    if (size > most)
        most = size;
    put((const void *)ta_at, (const void *)pvr_dr_addr);
    /* around in a small area while the filter keeps up, so that it stays in the cache */
    const uint32_t from = (uintptr_t)stage;
    if (pvr_dr_addr - from > STAGE - 0x100000) {
        drained();
        pvr_dr_addr = from;
        wrap_lo = 0;
    } else if (caught_up && !wrap_lo && ta_at - from >= 0x30000)
        wrap_lo = ta_at, wrap_at = p_in, pvr_dr_addr = from;
    if (wrap_lo && (int32_t)(p_out - wrap_at) >= 0)
        wrap_lo = 0;
    else if (wrap_lo && pvr_dr_addr + 0x20000 > wrap_lo) {    /* (more than any texture's strips take) */
        wrap_hits += pvr_dr_addr > wrap_lo, wrap_waits++;
        while ((int32_t)(p_out - wrap_at) < 0)
            usleep(50);
        wrap_lo = 0;
    }
    ta_at = pvr_dr_addr;
}

int pvr_prim(const void *data, size_t size)
{
    const uint32_t *s = data;
    uint32_t *d = (uint32_t *)pvr_dr_addr;
    if (pvr_dr_addr + size > ta_end)
        return -1;
    if (s[0] >> 29 != 7) {
        give(4096);
        d = (uint32_t *)pvr_dr_addr;
    }
    for (; size >= 32; size -= 32, s += 8, d += 8) {
        vst1q_u32(d, vld1q_u32(s));
        vst1q_u32(d + 4, vld1q_u32(s + 4));
    }
    pvr_dr_addr = (uintptr_t)d;
    return 0;
}

int pvr_list_begin(pvr_list_t list) { return 0; }
int pvr_list_finish(void)
{
    static const uint32_t end[8];
    return pvr_prim(end, 32);
}

int pnd_dump_next;                      /* (tests) the next frame too */
/* PND_DUMP=N,N... (tests): those frames' parameters, registers and texture memory to /tmp/orc_N.bin, for build/replay */
static void dump(unsigned long n)
{
    static const char *list;
    char name[64];
    if (!list && !(list = test_env("PND_DUMP")))
        list = "";
    char now[24] = "";
    if (pnd_dump_next)
        snprintf(now, sizeof now, "%lu", n), pnd_dump_next = 0;
    for (const char *q = *now ? now : list; *q; q += strcspn(q, ","), q += *q == ',')
        if (strtoul(q, 0, 0) == n) {
            const uint32_t len = fill - ta_first;
            snprintf(name, sizeof name, "/tmp/orc_%lu.bin", n);
            FILE *f = fopen(name, "wb");
            if (!f)
                return;
            fwrite(&len, 4, 1, f), fwrite(pnd_open_regs, 8192, 1, f);
            fwrite((void *)ta_first, len, 1, f), fwrite((void *)PVR_RAM_INT_BASE, 0x800000, 1, f);
            if (ta_alt_mem())
                fwrite(ta_alt_mem(), 0x800000, 1, f);
            fclose(f);
        }
}

uint32_t pnd_frame_next(void) { return (uint32_t)n_frames; }    /* the one the game is about to make */
void pvr_scene_begin(void)
{
    vbl_last = pnd_vblanks;
    slot = slot == 6 ? 2 : slot + 2;    /* (0 and 1 are the second half of texture memory) */
    while (n_frames - n_shut > 1) {
        if (pnd_leaving)
            pnd_leave();
        usleep(50);
    }
    struct frame *f = &fr[n_frames & 1];
    memcpy(f->open, (const void *)0xA05F8000u, sizeof f->open);
    f->slot = slot, f->n = n_frames;
    if (p_in == p_out)
        pvr_dr_addr = ta_at = (uintptr_t)stage, wrap_lo = 0;
    ta_end = (uintptr_t)stage + STAGE;
    in_frame = 1;
    n_kept = 0;
    put(f, OPEN);
}

int pvr_scene_finish(void)
{
    pnd_hud_frame();
    struct frame *f = &fr[n_frames & 1];
    const union { float f; uint32_t u; } z = { pvr_state.zclip };
    memcpy(f->shut, (const void *)0xA05F8000u, sizeof f->shut);
    f->argb = pvr_state.bg_color, f->z = z.u;
    give(0);
    in_frame = 0;
    put(f, SHUT);
    n_frames++;
#ifdef PRUEBA_AUTO
    if (stats > 0)
        measure();
    if (stats < 0)
        stats = getenv("PND_STATS") ? atoi(getenv("PND_STATS")) : 0;
    if (stats > 0 && n_frames % stats == 0) {
        static uint64_t t0;
        uint64_t t = timer_us_gettime64();
        pnd_vr2_stats(stats);
        ta_stats(stats);
        fprintf(stderr, "outrun2: a frame: own %.2f ms, waiting for the core %.2f, for the filter %.2f; fields 0-1 %u, 2 %u, 3 %u, "
                "more %u; late ones: own %.2f, core %.2f\n", cpu_ms / stats, core_ms / stats, filter_ms / stats, fields[0] + fields[1],
                fields[2], fields[3], fields[4], lates ? late_cpu / lates : 0, lates ? late_core / lates : 0);
        memset(fields, 0, sizeof fields);
        cpu_ms = core_ms = filter_ms = late_cpu = late_core = lates = 0;
        extern uint32_t snd_played[2], snd_dry[2], pnd_fb_waits, pnd_fb_three;
        fprintf(stderr, "outrun2: area: the largest piece %u KB, waits %u, over %u; on screen %u, of three %u; music %.1f s, empty %.1f s\n", most >> 10, wrap_waits,
                wrap_hits, pnd_fb_waits, pnd_fb_three, snd_played[0] / 48000.0, snd_dry[0] / 48000.0);
        fprintf(stderr, "outrun2: %.1f frames a second\n", stats * 1e6 / (t - t0));
        t0 = t;
    }
#endif
    return 0;
}
