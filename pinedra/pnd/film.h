/* film.c: a film of the PS2 disc's image, decoded ahead by a thread of its own */
#define FILM_W 640
#define FILM_H 480
#define FILM_BYTES (FILM_W * FILM_H * 2)
int film_open(int fd, long long at, unsigned n);                /* where it is in the image; 0: it is not there */
int film_ready(void);                                           /* pictures waiting */
int film_end(void);
const void *film_picture(int f, int *no);                       /* NULL: nothing new for the time f; else film_done when it is used */
void film_done(void);
const void *film_pcm(int h, int bytes, int *got);               /* its sound, 48000 Hz, 16 bits, both sides */
void film_close(void);
int pnd_image(void);                                            /* the image, open (pnd_vox.h), or -1 */
