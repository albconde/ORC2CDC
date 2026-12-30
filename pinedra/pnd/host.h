#pragma once
#include <stdint.h>
void pnd_die(const char *what);
extern volatile uint32_t pnd_vblanks;
void pnd_vblank_after(uint32_t last);
void pnd_sound_start(void);
/* leaving with what the game had not saved yet (vmuesc.c) */
extern volatile int pnd_leaving;
void pnd_quit(void);
void pnd_leave(void);
void pnd_save(void);
int pnd_vr2_left(void);
extern volatile int pnd_core_left;
