/* The SPEC VR2 core's driver (pnd_vr2.c) and our side of it */
#pragma once
#include <stddef.h>
#include <stdint.h>
int pnd_vr2_on(void);
void pnd_vr2_list_init(int slot);
uint8_t *pnd_vr2_ta_next(uint32_t *room);
void pnd_vr2_ta_commit(uint32_t bytes);
int pnd_vr2_render(int slot, int to_texture);
void pnd_vr2_tick(void);
int pnd_vr2_pending(void);
uint32_t pnd_vr2_fields(void);
int pnd_vr2_shown(uint32_t *field, uint32_t *frame);    /* the screen's refreshes (16 bits) and the game's frame on it; 0: not known */
extern uint32_t pnd_frame_n;            /* the game's number of the frame being opened */
void pnd_vr2_hung(void);
void pnd_vr2_stats(unsigned long n);
double pnd_vr2_core_ms(void);
int pnd_vr2_keys(uint32_t *pos, uint32_t *keys, int max);
void pnd_hud_frame(void);
extern unsigned char *vr2_vram;
extern unsigned pnd_w, pnd_h;          /* the open frame's size */
extern const void *pnd_open_regs;
#define pvr_regs ((uint8_t *)0xA05F8000u)
