/* The AICA as a mixer of 64 channels and 2 streams, 48 kHz stereo into the kernel's ring (/dev/MrAudio) */
#include <kos.h>
#include <dc/spu.h>
#include <dc/sound/sound.h>
#include <dc/sound/stream.h>
#include <dc/sound/sfxmgr.h>
#include <dc/sound/aica_comm.h>
#include <fcntl.h>
#include <sched.h>
#include <sys/resource.h>
#include "host.h"
#include "pnd_test.h"

#define RATE 48000
#define OUT 256
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;

/* --- sound memory: more than the console's 2 MB, as nothing needs its size */
#define SPU_SIZE (6u << 20)
static uint8_t spu[SPU_SIZE] __attribute__((aligned(64)));
static struct { uint32_t at, n; } blk[512];
static int n_blk;

uint32_t snd_mem_malloc(size_t size)
{
    uint32_t at = 0x1000, i, n = (size + 31) & ~31u;
    pthread_mutex_lock(&lock);
    for (i = 0; i < n_blk && blk[i].at - at < n; i++)
        at = blk[i].at + blk[i].n;
    if (n_blk == sizeof blk / sizeof *blk || at + n > SPU_SIZE)
        at = 0;
    else {
        memmove(blk + i + 1, blk + i, (n_blk++ - i) * sizeof *blk);
        blk[i].at = at, blk[i].n = n;
    }
    pthread_mutex_unlock(&lock);
    return at;
}
void snd_mem_free(uint32_t addr)
{
    pthread_mutex_lock(&lock);
    for (int i = 0; i < n_blk; i++)
        if (blk[i].at == addr) {
            memmove(blk + i, blk + i + 1, (--n_blk - i) * sizeof *blk);
            break;
        }
    pthread_mutex_unlock(&lock);
}
uint32_t snd_mem_available(void)
{
    uint32_t n = SPU_SIZE - 0x1000;
    for (int i = 0; i < n_blk; i++)
        n -= blk[i].n;
    return n;
}
void spu_memload(uintptr_t to, const void *from, size_t n)
{
    if (to + n <= SPU_SIZE)
        memcpy(spu + to, from, n);
}
void spu_memload_sq(uintptr_t to, const void *from, size_t n) { spu_memload(to, from, n); }
void spu_memset_sq(uintptr_t to, uint32_t what, size_t n)
{
    if (to + n <= SPU_SIZE)
        memset(spu + to, what & 0xFF, n);
}
void spu_disable(void) { snd_sfx_stop_all(); }
int snd_init(void) { return 0; }

/* --- ADPCM, as the chip has it */
typedef struct { int pcm, step; } adpcm_t;
static const int16_t step_mul[8] = { 230, 230, 230, 230, 307, 409, 512, 614 };
static inline int adpcm(adpcm_t *a, int n)
{
    int d = a->step * (2 * (n & 7) + 1) >> 3, s = a->step * step_mul[n & 7] >> 8;
    a->pcm += n & 8 ? -d : d;
    a->pcm = a->pcm > 32767 ? 32767 : a->pcm < -32768 ? -32768 : a->pcm;
    a->step = s < 127 ? 127 : s > 24576 ? 24576 : s;
    return a->pcm;
}

/* --- and as the PS2 has it, 28 samples in 16 bytes: pcm and step are the last two */
static inline int adpcm_ps2(adpcm_t *a, const uint8_t *b, uint32_t i)
{
    static const int8_t k[8][2] = { { 0, 0 }, { 60, 0 }, { 115, -52 }, { 98, -55 }, { 122, -60 } };
    const int8_t *const q = k[b[0] >> 4 & 7];
    int s = (int16_t)((b[2 + i / 2] >> (i & 1 ? 4 : 0) & 15) << 12) >> (b[0] & 15);
    s += (a->pcm * q[0] + a->step * q[1] + 32) >> 6;
    a->step = a->pcm;
    return a->pcm = s > 32767 ? 32767 : s < -32768 ? -32768 : s;
}

/* --- channels */
typedef struct {
    int on, type, loop, pan, vol;
    uint32_t base, start, end, pos;     /* samples */
    uint32_t frac, step;                /* 16.16 */
    int s0, s1, gl, gr;
    adpcm_t st, at_loop;
} chan_t;
static chan_t ch[64];
static uint8_t used[64];
static float level[256], pans[16];

static void gains(chan_t *c)
{
    /* vol and pan as KallistiOS's driver turns them into the chip's attenuations */
    const int p = c->pan == 128 ? 0 : c->pan < 128 ? (127 - c->pan) >> 3 : (c->pan - 128) >> 3;
    const float v = level[c->vol & 255] * 4096, w = v * pans[p & 15];
    c->gl = c->pan > 128 ? w : v;
    c->gr = c->pan < 128 ? w : v;
}
static int fetch(chan_t *c)
{
    if (c->pos >= c->end) {
        if (!c->loop) {
            c->on = 0;
            return 0;
        }
        c->pos = c->start;
        c->st = c->at_loop;
    }
    const uint32_t p = c->pos++;
    if (c->type == AICA_SM_16BIT)
        return c->base + 2 * p + 1 < SPU_SIZE ? *(int16_t *)(spu + (c->base & ~1u) + 2 * p) : 0;
    if (c->type == AICA_SM_8BIT)
        return (int8_t)spu[(c->base + p) % SPU_SIZE] << 8;
    if (c->type == 3)
        return c->base + p / 28 * 16 + 16 <= SPU_SIZE ? adpcm_ps2(&c->st, spu + c->base + p / 28 * 16, p % 28) : 0;
    if (p == c->start)
        c->at_loop = c->st;
    return adpcm(&c->st, spu[(c->base + p / 2) % SPU_SIZE] >> (p & 1 ? 4 : 0) & 15);
}
int snd_sh4_to_aica(void *packet, uint32_t size)
{
    const aica_cmd_t *k = packet;
    const aica_channel_t *a = (const aica_channel_t *)k->cmd_data;
    if (k->cmd != AICA_CMD_CHAN || k->cmd_id >= 64)
        return 0;
    chan_t *c = ch + k->cmd_id;
    pthread_mutex_lock(&lock);
    switch (a->cmd & AICA_CH_CMD_MASK) {
    case AICA_CH_CMD_START:
        memset(c, 0, sizeof *c);
        c->base = a->base, c->type = a->type & 3, c->loop = a->loop != 0;
        c->start = a->loopstart, c->end = a->loopend ? a->loopend : a->length;
        c->vol = a->vol, c->pan = a->pan;
        c->step = ((uint64_t)a->freq << 16) / RATE;
        c->st.step = c->at_loop.step = c->type == 3 ? 0 : 127;
        c->on = 1;
        gains(c);
        c->s0 = fetch(c), c->s1 = fetch(c);
        break;
    case AICA_CH_CMD_STOP:
        c->on = 0;
        break;
    case AICA_CH_CMD_UPDATE:
        if (a->cmd & AICA_CH_UPDATE_SET_FREQ) c->step = ((uint64_t)a->freq << 16) / RATE;
        if (a->cmd & AICA_CH_UPDATE_SET_VOL) c->vol = a->vol;
        if (a->cmd & AICA_CH_UPDATE_SET_PAN) c->pan = a->pan;
        gains(c);
        break;
    }
    pthread_mutex_unlock(&lock);
    return 0;
}
int snd_sfx_chn_alloc(void)
{
    for (int i = 0; i < 64; i++)
        if (!used[i])
            return used[i] = 1, i;
    return -1;
}
void snd_sfx_chn_free(int c) { used[c & 63] = 0; }
void snd_sfx_stop(int c)
{
    pthread_mutex_lock(&lock);
    ch[c & 63].on = 0;
    pthread_mutex_unlock(&lock);
}
void snd_sfx_stop_all(void)
{
    for (int i = 0; i < 64; i++)
        snd_sfx_stop(i);
}

/* --- streams: decoded into a ring by the poll, as the chip's buffer is filled */
#define RING 65536u
typedef struct {
    int there, on, type, bytes, vol;
    snd_stream_callback_t cb;
    snd_stream_callback_direct_t direct;
    uint32_t side[2];                   /* a direct callback's buffers */
    volatile uint32_t wr, rd;
    uint32_t frac, step;
    adpcm_t l, r;
    int16_t pcm[RING][2];
} stream_t;
static stream_t strm[2];

int snd_stream_init(void) { return 0; }
snd_stream_hnd_t snd_stream_alloc(snd_stream_callback_t cb, int bufsize)
{
    for (int i = 0; i < 2; i++) {
        stream_t *s = strm + i;
        if (s->there)
            continue;
        s->there = 1, s->cb = cb, s->bytes = bufsize, s->vol = 255;
        s->side[0] = snd_mem_malloc(bufsize), s->side[1] = snd_mem_malloc(bufsize);
        return i;
    }
    return SND_STREAM_INVALID;
}
void snd_stream_set_callback_direct(snd_stream_hnd_t h, snd_stream_callback_direct_t cb) { strm[h].direct = cb; }
void snd_stream_volume(snd_stream_hnd_t h, int vol) { strm[h].vol = vol; }

static void put(stream_t *s, int l, int r)
{
    int16_t *d = s->pcm[s->wr % RING];
    d[0] = l, d[1] = r;
    s->wr++;
}
int snd_stream_poll(snd_stream_hnd_t h)
{
    stream_t *s = strm + h;
    /* its two channels' bytes; a sample half a byte or two bytes. Half the buffer at a time with a direct callback; small
       pieces otherwise: one as large as the ring would fit only once that is empty, which the mixer never leaves it */
    const uint32_t half = s->direct || s->bytes < 8192 ? s->bytes / 2 : 4096, smp = s->type == 3 ? half / 16 * 28 : s->type == AICA_SM_ADPCM ? half * 2 : half / 2;
    const uint32_t want = s->type == AICA_SM_ADPCM || s->type == 3 ? s->bytes * 2 : s->bytes / 2, cap = want < RING ? want : RING;
    while (s->on && s->wr - s->rd + smp <= cap) {
        int got = 0;
        if (s->direct) {
            s->direct(h, s->side[0], s->side[1], half * 2);
            const uint8_t *a = spu + s->side[0], *b = spu + s->side[1];
            for (uint32_t i = 0; i < smp; i++) {
                const int sh = i & 1 ? 4 : 0;
                put(s, adpcm(&s->l, a[i / 2] >> sh & 15), adpcm(&s->r, b[i / 2] >> sh & 15));
            }
            continue;
        }
        const uint8_t *p = s->cb(h, half * 2, &got);
        if (!p || got <= 0)
            break;
        if (s->type == 3)               /* 16 bytes of the left and 16 of the right */
            for (int i = 0; i + 31 < got; i += 32)
                for (int k = 0; k < 28; k++) {
                    const int l = adpcm_ps2(&s->l, p + i, k);
                    put(s, l, adpcm_ps2(&s->r, p + i + 16, k));
                }
        else if (s->type == AICA_SM_ADPCM)   /* a byte a pair: the right in its low half */
            for (int i = 0; i < got; i++) {
                const int l = adpcm(&s->l, p[i] >> 4);
                put(s, l, adpcm(&s->r, p[i] & 15));
            }
        else
            for (int i = 0; i + 3 < got; i += 4)
                put(s, *(int16_t *)(p + i), *(int16_t *)(p + i + 2));
    }
    return 0;
}
static void start(snd_stream_hnd_t h, uint32_t freq, int type)
{
    stream_t *s = strm + h;
    pthread_mutex_lock(&lock);
    s->type = type;
    s->wr = s->rd = s->frac = 0;
    s->step = ((uint64_t)freq << 16) / RATE;
    s->l = s->r = (adpcm_t){ 0, type == 3 ? 0 : 127 };
    s->on = 1;
    pthread_mutex_unlock(&lock);
    snd_stream_poll(h);
}
void snd_stream_start(snd_stream_hnd_t h, uint32_t freq, int st) { start(h, freq, AICA_SM_16BIT); }
void snd_stream_start_adpcm(snd_stream_hnd_t h, uint32_t freq, int st) { start(h, freq, AICA_SM_ADPCM); }
void snd_stream_start_ps2(snd_stream_hnd_t h, uint32_t freq) { start(h, freq, 3); }
void snd_stream_stop(snd_stream_hnd_t h)
{
    pthread_mutex_lock(&lock);
    strm[h].on = 0;
    pthread_mutex_unlock(&lock);
}

/* --- the mixer */
uint32_t snd_played[2], snd_dry[2];      /* samples since the start, and those with the stream empty */
static void mix(int16_t *out)
{
    int32_t b[OUT][2];
    memset(b, 0, sizeof b);
    pthread_mutex_lock(&lock);
    for (int k = 0; k < 64; k++) {
        chan_t *c = ch + k;
        for (int i = 0; c->on && i < OUT; i++) {
            const int s = c->s0 + ((c->s1 - c->s0) * (int)(c->frac >> 2) >> 14);
            b[i][0] += s * c->gl >> 12, b[i][1] += s * c->gr >> 12;
            for (c->frac += c->step; c->frac >= 65536 && c->on; c->frac -= 65536)
                c->s0 = c->s1, c->s1 = fetch(c);
        }
    }
    for (int k = 0; k < 2; k++) {
        stream_t *s = strm + k;
        const int g = level[s->vol & 255] * 4096;
        for (int i = 0; s->on && i < OUT && s->wr - s->rd >= 2; i++) {
            const int16_t *p = s->pcm[s->rd % RING], *q = s->pcm[(s->rd + 1) % RING];
            const int f = s->frac >> 2;
            b[i][0] += (p[0] + ((q[0] - p[0]) * f >> 14)) * g >> 12;
            b[i][1] += (p[1] + ((q[1] - p[1]) * f >> 14)) * g >> 12;
            s->frac += s->step;
            s->rd += s->frac >> 16, s->frac &= 65535;
            if ((int32_t)(s->wr - s->rd) < 0)
                s->rd = s->wr;
        }
    }
    for (int k = 0; k < 2; k++)
        if (strm[k].on)
            snd_played[k] += OUT, snd_dry[k] += strm[k].wr - strm[k].rd < 2 ? OUT : 0;
    pthread_mutex_unlock(&lock);
    for (int i = 0; i < 2 * OUT; i++) {
        const int v = b[i / 2][i % 2];
        out[i] = v > 32767 ? 32767 : v < -32768 ? -32768 : v;
    }
}

static int ring_ms(void)
{
    char m[96] = "";
    int fd = open("/dev/MrAudio", O_RDONLY | O_CLOEXEC);
    ssize_t n = fd < 0 ? -1 : read(fd, m, sizeof m - 1);
    if (fd >= 0)
        close(fd);
    const char *p = n > 0 ? strstr(m, "len:") : 0;
    return p ? atoi(p + 4) / 192 : -1;
}
static void *run(void *a)
{
    const int fd = open("/dev/MrAudio", O_WRONLY | O_CLOEXEC);
    const char *e = getenv("PND_SOUND_MS");
    const double hold = e ? atof(e) : 50;
    double end = 0;                     /* when the ring will have played what it holds, ms */
    int16_t out[2 * OUT];
    FILE *raw = test_env("PND_WAV") ? fopen(test_env("PND_WAV"), "wb") : 0;     /* (tests: what is played, raw) */
    cpu_set_t c;
    CPU_ZERO(&c);
    CPU_SET(1, &c);
    pthread_setaffinity_np(pthread_self(), sizeof c, &c);
    setpriority(PRIO_PROCESS, 0, -10);
    for (unsigned n = 0;; n++) {
        mix(out);
        if (raw)
            fwrite(out, sizeof out, 1, raw);
        double t = timer_us_gettime64() / 1000.0;
        if (end < t)
            end = t;
        if (fd >= 0 && n % 32 == 0) {
            const int real = ring_ms();
            if (real >= 0)
                end += (t + real - end) * (fabs(t + real - end) > 30 ? 1 : 0.1);
        }
        while (end - t > hold) {
            usleep((end - t - hold) * 1000 + 100);
            t = timer_us_gettime64() / 1000.0;
        }
        if (pnd_leaving || (fd >= 0 && write(fd, out, sizeof out) < 0))
            return 0;
        end += OUT * 1000.0 / RATE;
    }
}
void pnd_sound_start(void)
{
    pthread_t t;
    for (int i = 1; i < 256; i++)
        level[i] = i / 255.0f;
    for (int i = 0; i < 15; i++)
        pans[i] = powf(2, -i / 2.0f);
    if (getenv("PND_SOUND") && getenv("PND_SOUND")[0] == '0')
        return;
    pthread_create(&t, 0, run, 0);
}
