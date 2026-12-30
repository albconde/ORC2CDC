/* comun/video.c's films from the image of the PS2 disc, where there is one: 640 x 480 and 29.97 pictures a second, as that
   console shows them, for the converted disc's 256 x 256. film.c decodes them */
#include "film.h"
static void film_draw(pvr_ptr_t tex)
{
    pvr_poly_cxt_t cxt; pvr_poly_hdr_t hdr; pvr_vertex_t v; int i;
    pvr_poly_cxt_txr(&cxt, PVR_LIST_OP_POLY, PVR_TXRFMT_YUV422 | PVR_TXRFMT_NONTWIDDLED | PVR_TXRFMT_X32_STRIDE, 1024, 512, tex, PVR_FILTER_NONE);
    cxt.gen.culling = PVR_CULLING_NONE; pvr_poly_compile(&hdr, &cxt); pvr_prim(&hdr, sizeof hdr);
    v.argb = 0xFFFFFFFF; v.oargb = 0; v.z = 1.0f;
    for (i = 0; i < 4; i++) {
        v.flags = i == 3 ? PVR_CMD_VERTEX_EOL : PVR_CMD_VERTEX; v.x = i & 2 ? 640 : 0; v.y = i & 1 ? 0 : 480;
        v.u = v.x / 1024; v.v = v.y / 512; pvr_prim(&v, sizeof v);
    }
}
static void film_scene(pvr_ptr_t tex)
{
    pvr_wait_ready(); pvr_set_bg_color(0, 0, 0); pvr_scene_begin(); pvr_list_begin(PVR_LIST_OP_POLY);
    if (tex) film_draw(tex);
    pvr_list_finish(); pvr_scene_finish();
}
/* as video_reproduce: 1 left with START, 0 over, -1 not there */
static int film_play(const char *name)
{
    static const struct { const char *name; uint32_t at, bytes; } F[2] = { { "MVTS.VQV", 0x679cb800, 12271620 }, { "MVATTR.VQV", 0x68583800, 38273028 } };
    const int fd = pnd_image(), i = strcmp(name, F[0].name) != 0; pvr_ptr_t tex[2] = { NULL, NULL }; int which = 0, some = 0, left = 0, before = 1, last = -1, st, no, k, seen = 0; uint32_t shown = 0; uint64_t t0, t;
    if (fd < 0 || strcmp(name, F[i].name)) return -1;
    if (hv == SND_STREAM_INVALID) hv = snd_stream_alloc((snd_stream_callback_t)film_pcm, 32768);
    tex[0] = pvr_mem_malloc(FILM_BYTES); tex[1] = pvr_mem_malloc(FILM_BYTES);
    if (!tex[0] || !tex[1] || !film_open(fd, F[i].at, F[i].bytes)) {
        dbglog(DBG_INFO, "FILM: %s not from the image (%u KB of the core's memory free)\n", name, (unsigned)(pvr_mem_available() >> 10));
        if (tex[0]) pvr_mem_free(tex[0]);
        if (tex[1]) pvr_mem_free(tex[1]);
        return -1;
    }
    musica_para(); musica_pausa_lectura(1); PVR_SET(0x00E4, FILM_W / 32);
    for (t = timer_ms_gettime64(); film_ready() < 6 && timer_ms_gettime64() - t < 3000 && !left; before = st) { st = boton_start(); left = st && !before; film_scene(NULL); }
    if (hv != SND_STREAM_INVALID) { snd_stream_start(hv, 48000, 1); snd_stream_volume(hv, 255); }
    for (t0 = t = timer_ms_gettime64(); !left; before = st) {
        const uint64_t now = timer_ms_gettime64(); const int due = (int)((now - t0) * 30000 / 1001000); int f = (int)(shown / 2); const void *px;
        if (f - due > 1 || due - f > 1) { f = due; shown = 2u * (uint32_t)f; }     /* two of the screen's fields each, while that keeps time */
        st = boton_start(); left = st && !before; if (hv != SND_STREAM_INVALID) snd_stream_poll(hv);
        if ((px = film_picture(f, &no))) { pvr_wait_ready(); which ^= 1; pvr_txr_load(px, tex[which], FILM_BYTES); film_done(); some = 1; last = no; t = now; seen++; }
        else if (film_end() ? f > last : now - t > 3000) break;
        film_scene(some ? tex[which] : NULL); shown++;
    }
    if (hv != SND_STREAM_INVALID) snd_stream_stop(hv);
    dbglog(DBG_INFO, "FILM: %s, %d pictures seen of %d, %s\n", name, seen, last + 1, left ? "left" : "over");
    film_close(); musica_pausa_lectura(0); film_scene(NULL); pvr_wait_ready(); PVR_SET(0x00E4, 0);
    pvr_mem_free(tex[0]); pvr_mem_free(tex[1]);
    for (k = 0; left && k < 200 && boton_start(); k++) thd_sleep(10);
    return left;
}
