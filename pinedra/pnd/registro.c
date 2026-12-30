/* The console's serial log: the standard output */
#include <stdarg.h>
#include <stdio.h>
#include "registro.h"
void registro_inicia(void) { }
void registro_diferido(int on) { }
void registro_paso(void) { }
void registro_guarda(void) { }
void reg_dbglog(int lvl, const char *fmt, ...)
{
    va_list a;
    va_start(a, fmt);
    vprintf(fmt, a);
    va_end(a);
}
