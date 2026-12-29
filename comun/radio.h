#ifndef RADIO_H
#define RADIO_H
/* La radio del HUD de la carrera (pedido de Arkretro, 2026-12-29): su dibujo, con el repertorio y la cancion en letra de
   puntos ambar, las ruedas del casete girando y un ecualizador. Datos: RADIO.DAT (tools/radio.py). El mismo modulo vale para
   RetroCars y para la Clasica: no lee nada de main.c. */
#define RADIO_VRAM (30u * 1024)             /* las dos texturas VQ (28 KB): a sumar a la reserva de antes de la zona del curso */
#define RADIO_ALTO(ancho) ((ancho) * (114.0f / 512.0f))
int radio_carga(void);                      /* detras de la zona; 0 si esta lista (sin RADIO.DAT o sin memoria, no) */
void radio_suelta(void);
/* una vez por cuadro, en la lista translucida. (x, y): la esquina de arriba a la izquierda; ancho en pixeles. Textos en ASCII
   (los que no caben se desplazan). niveles: n bandas de 0 a 1, graves primero (n = 0 o NULL: barras a cero y casete parado).
   dt en segundos */
void radio_dibuja(float x, float y, float ancho, const char *repertorio, const char *cancion, const float *niveles, int n, float dt);
void radio_alfa(float a);                   /* 0 a 1: la opacidad del radio_dibuja siguiente (despues vuelve a 1); letras y barras, 5/3 de eso */
void radio_flecha(int cual);                /* 0 arriba, 1 abajo, 2 izquierda, 3 derecha: se enciende un momento */
#endif
