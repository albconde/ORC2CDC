/* NOT IN USE since 2026-12-26: the installer makes the files (tools/extras/ps2make.c). To have the game make them, take the
   comments off what names pnd_make.h in src/demo/main.c, pnd/pnd_extra.h, pnd/host.c and the Makefile.
   The first start with the image of the player's PS2 disc and without the files that come out of it: tools/extras/ps2make.c
   makes them, in a process of its own, and here is what the screen says meanwhile. The image: any .iso in the game's folder, in ps2/ there or
   beside the Dreamcast disc */
#include <dirent.h>
#include <fcntl.h>
#include <spawn.h>
#include <sys/statvfs.h>
#include <sys/wait.h>
int ps2make_is(const char *image);
extern const int ps2make_lines;
void pnd_disc_folder(char *to, size_t n);
extern char **environ;
void pnd_again(void);
static const char MK_BAD[] = "EXTRAS.no";                       /* an image that will not do is not tried again */
static int mk_mark(const char *image, char *to, size_t n) { struct stat s; if (stat(image, &s)) return 0; snprintf(to, n, "%lld %lld\n", (long long)s.st_size, (long long)s.st_mtime); return 1; }
static int mk_image(char *to, size_t n)
{
    char beside[512] = "", mark[64], was[64] = ""; const char *const where[] = { ".", "ps2", beside }; int i; FILE *f;
    pnd_disc_folder(beside, sizeof beside);
    if ((f = fopen(MK_BAD, "r"))) { if (!fgets(was, sizeof was, f)) was[0] = 0; fclose(f); }
    for (i = 0; i < 3; i++) {
        DIR *const d = where[i][0] ? opendir(where[i]) : NULL; const struct dirent *e;
        while (d && (e = readdir(d))) {
            const size_t k = strlen(e->d_name); if (k < 5 || strcasecmp(e->d_name + k - 4, ".iso")) continue;
            snprintf(to, n, "%s/%s", where[i], e->d_name);
            if (mk_mark(to, mark, sizeof mark) && strcmp(mark, was) && ps2make_is(to)) { closedir(d); return 1; }
        }
        if (d) closedir(d);
    }
    return 0;
}
static void mk_refuse(const char *image) { char m[64]; FILE *const f = mk_mark(image, m, sizeof m) ? fopen(MK_BAD, "w") : NULL; if (f) { fputs(m, f); fclose(f); } }
static void mk_show(float done)                                 /* the lines of texto_arriba, and a bar */
{
    pvr_wait_ready(); pvr_set_bg_color(0, 0, 0); pvr_scene_begin(); pvr_list_begin(PVR_LIST_TR_POLY); rect_txr(txt_arr, 512, 128, 64, 168, 512, 128, PVR_LIST_TR_POLY);
    if (done >= 0) { caja(68, 284, 504 * done, 10, 0xffffffff); caja(68 + 504 * done, 284, 504 * (1 - done), 10, 0xff404040); }
    pvr_list_finish(); pvr_scene_finish();
}
static void mk_prepare(void)
{
    static const char *const SAY[5][5] = {
        { "PREPARING THE PS2 DISC'S DATA", "Only this first time.", "Please do not switch the MiSTer off.", "The PS2 disc's data could not be prepared", "The game goes on without them." },
        { "PR\311PARATION DES DONN\311ES DU DISQUE PS2", "Seulement cette premi\350re fois.", "N'\351teignez pas la MiSTer.", "Donn\351es du disque PS2 non pr\351par\351es", "Le jeu continue sans elles." },
        { "DATEN DER PS2-DISC WERDEN VORBEREITET", "Nur dieses erste Mal.", "Bitte die MiSTer nicht ausschalten.", "PS2-Daten konnten nicht vorbereitet werden", "Das Spiel geht ohne sie weiter." },
        { "PREPARAZIONE DEI DATI DEL DISCO PS2", "Solo questa prima volta.", "Non spegnere la MiSTer.", "Dati del disco PS2 non preparati", "Il gioco continua senza." },
        { "PREPARANDO LOS DATOS DEL DISCO DE PS2", "Solo esta primera vez.", "No apagues la MiSTer.", "No se han podido preparar los datos de PS2", "El juego sigue sin ellos." } };
    char image[768], self[512], line[256] = "", why[64] = "", low[3] = { LA[la_own][0] | 32, LA[la_own][1] | 32, 0 }, *arg[] = { self, "--ps2make", image, ".", low, NULL }; const char *const *const say = SAY[la_now[0]];
    int p[2], n = 0, k = 0, state = -1, bad = 0; pid_t pid; posix_spawn_file_actions_t a; struct statvfs v; char c; const uint64_t t = timer_ms_gettime64(); ssize_t r;
    while (!ex_done) thd_sleep(5);
    if (getenv("PND_MADE") && !ex_on && mk_image(image, sizeof image)) mk_refuse(image);
    if (getenv("PND_EXTRAS") || getenv("PND_MADE") || (ex_on && !access("UVPLACES.DAT", R_OK) && !access("CAMPCARS.DAT", R_OK)) || !mk_image(image, sizeof image)) return;
    if ((r = readlink("/proc/self/exe", self, sizeof self - 1)) < 1) return;
    self[r] = 0; dbglog(DBG_INFO, "PS2: making the files from %s\n", image); texto_arriba(say[0], say[1], say[2]); mk_show(0);
    if (!statvfs(".", &v) && (uint64_t)v.f_bavail * v.f_frsize < 100ull << 20) snprintf(why, sizeof why, "no room on the card");
    else if (!pipe2(p, O_CLOEXEC)) {
        posix_spawn_file_actions_init(&a); posix_spawn_file_actions_adddup2(&a, p[1], 1); state = posix_spawn(&pid, self, &a, NULL, arg, environ); posix_spawn_file_actions_destroy(&a); close(p[1]);
        fcntl(p[0], F_SETFL, O_NONBLOCK);
        for (; !state;) {
            while ((r = read(p[0], &c, 1)) == 1) {
                if (c != '\n') { if (k < (int)sizeof line - 1) line[k++] = c; continue; }
                line[k] = 0; k = 0; n++; if (!strncmp(line, "ps2make: ", 9)) snprintf(why, sizeof why, "%s", line + 9);
            }
            if (!r) { if (waitpid(pid, &state, 0) != pid) state = -1; break; }
            mk_show(n < ps2make_lines ? (float)n / ps2make_lines : 1);
        }
        close(p[0]); bad = 1;
    }
    dbglog(DBG_INFO, "PS2: %d things, status %x, %u ms%s%s\n", n, (unsigned)state, (unsigned)(timer_ms_gettime64() - t), why[0] ? ", " : "", why);
    if (!state && !why[0]) { setenv("PND_MADE", "1", 1); pvr_wait_ready(); pnd_again(); }
    if (bad && !strstr(why, "no room") && !strstr(why, "no memory")) mk_refuse(image);
    texto_arriba(say[3], why, say[4]); for (n = 0; n < 480; n++) mk_show(-1);
    texto_arriba("", NULL, NULL);
}
