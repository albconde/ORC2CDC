/* what goes between the engine's parameters and the core (ta.c) */
#pragma once
#include <stdint.h>
void ta_start(void *second_half);
void ta_loaded(const void *src, uint32_t to, uint32_t n);
void ta_frame(void *to);
const uint32_t *ta_filter(const uint32_t *s, const uint32_t *e, void **end);
extern float ta_least;                  /* the area in pixels from which a triangle hides others */
void ta_catch_up(void **end);
void ta_moved(void);
void ta_want(const uint32_t *h, int small);
void ta_stats(unsigned n);
#define TA_HUD_AT 0x7E0000u             /* its last 128 KB: the overlay's font (pnd_hud.c) */
void *ta_alt_mem(void);                 /* the second half of texture memory, the copies' */
