/* The parts of KallistiOS the engine uses, on Linux: threads, interrupts as one lock, clocks, the log */
#ifndef KOS_HOST_H
#define KOS_HOST_H
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include <kos/cdefs.h>
#include <ctype.h>
#ifndef PND_NO_MALLOC_H
#include <malloc.h>
#endif
#include <math.h>
#include <pthread.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#undef unix
#undef linux
#define KOS_INIT_FLAGS(...) extern int kos_init_flags_none
typedef int file_t;
typedef void (*g2_dma_callback_t)(void *data);
typedef struct { int count; } semaphore_t;
#ifndef __pure
#define __pure __attribute__((pure))
#endif
#define __printflike(a, b) __attribute__((format(printf, a, b)))
#undef __nonnull
#define __nonnull(x) __attribute__((nonnull x))
#define __nonnull_all __attribute__((nonnull))
#define hardware_sys_mode(x) 0
#define HW_TYPE_RETAIL 0

typedef struct kthread kthread_t;
typedef struct { bool create_detached; size_t stack_size; void *stack_ptr; int prio; const char *label; bool disable_tls; } kthread_attr_t;
#define PRIO_DEFAULT 10
kthread_t *thd_create(bool detach, void *(*f)(void *), void *arg);
kthread_t *thd_create_ex(const kthread_attr_t *a, void *(*f)(void *), void *arg);
kthread_t *thd_get_current(void);
int thd_join(kthread_t *t, void **r);
int thd_set_prio(kthread_t *t, int prio);
void thd_sleep(unsigned ms);
void thd_pass(void);

typedef pthread_mutex_t mutex_t;
#define MUTEX_INITIALIZER PTHREAD_RECURSIVE_MUTEX_INITIALIZER_NP
#define RECURSIVE_MUTEX_INITIALIZER PTHREAD_RECURSIVE_MUTEX_INITIALIZER_NP
#define mutex_lock(m) pthread_mutex_lock(m)
#define mutex_unlock(m) pthread_mutex_unlock(m)

/* interrupts off: the lock the vertical blank's handlers run under */
typedef int irq_mask_t;
typedef int irq_t;
typedef struct irq_context irq_context_t;
irq_mask_t irq_disable(void);
void irq_restore(irq_mask_t m);
#define irq_inside_int() 0
int genwait_wait(void *obj, const char *mesg, int timeout);
void genwait_wake_all(void *obj);

uint64_t timer_us_gettime64(void);
uint64_t timer_ms_gettime64(void);
uint64_t timer_ns_gettime64(void);

enum { DBG_DEAD, DBG_CRITICAL, DBG_ERROR, DBG_WARNING, DBG_NOTICE, DBG_INFO, DBG_DEBUG, DBG_KDEBUG };
#ifdef PRUEBA_AUTO
#define dbglog(level, ...) printf(__VA_ARGS__)
#else                                   /* (only what goes wrong) */
#define dbglog(level, ...) ((void)((level) <= DBG_WARNING ? printf(__VA_ARGS__) : 0))
#endif
typedef struct { const char *name; } dbgio_handler_t;
#define assert_msg(c, m) ((void)0)

typedef void (*vbl_hnd_t)(uint32_t code, void *data);
int vblank_handler_add(vbl_hnd_t h, void *data);
#define arch_exec(i, n) ((void)(i), (void)(n))
#define dcache_flush_range(a, n) ((void)0)
#define dcache_inval_range(a, n) ((void)0)
#define dcache_purge_range(a, n) ((void)0)
#define dcache_alloc_line_with_value(a, v) (*(uint32_t *)(a) = (v))
#define mutex_lock_irqsafe(m) pthread_mutex_lock(m)
#define dcache_pref_block(a) __builtin_prefetch(a)
uint32_t g2_read_32(uintptr_t a);
void g2_write_32(uintptr_t a, uint32_t v);
#endif
