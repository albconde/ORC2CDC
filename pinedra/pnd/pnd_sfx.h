/* The engine's, tyres', crashes' and menus' sounds: the converted disc has them put into the Dreamcast's sound format, with a noise
   14 to 25 dB under the sound in half of them. Where the PS2 disc's image is there (pnd_vox.h) they are played as they are in it */
static const struct { uint32_t at, blocks; } sfx_own[] = {     /* in the order of SFX.DAT; 16 bytes a block, 28 samples */
    { 696839600, 1242 }, { 696862896, 309 }, { 697399184, 331 }, { 697404496, 285 }, { 697409072, 376 }, { 697415104, 444 }, { 697422224, 630 },
    { 697432320, 108 }, { 696859488, 212 }, { 697434064, 361 }, { 697439856, 644 }, { 697450176, 732 }, { 697461904, 237 }, { 697465712, 619 },
    { 696399888, 374 }, { 696405888, 704 }, { 696417168, 1390 }, { 696439424, 1695 }, { 696666688, 845 }, { 696680224, 1007 }, { 696696352, 2339 },
    { 696733792, 2335 }, { 696771168, 2218 }, { 696806672, 2057 }, { 698005520, 850 }, { 698032736, 520 }, { 698019136, 849 }, { 695486816, 804 },
    { 698071056, 784 }, { 697481232, 1069 }, { 697808416, 680 }, { 697827824, 379 }, { 697833904, 324 }, { 697522336, 268 }, { 697839104, 409 },
    { 697529168, 2038 }, { 697636688, 1538 }, { 697951200, 596 }, { 697692752, 2260 }, { 697728928, 288 }, { 697960752, 494 } };
void *pnd_sfx(void *was, uint32_t *size)                        /* SFX.DAT, with the image's samples if they are all there */
{
    struct { char name[12]; uint32_t at, bytes, rate, from, to; uint8_t kind, loop; uint16_t vol; } *s;
    const uint32_t n = sizeof sfx_own / sizeof *sfx_own, *const h = was; uint32_t k, i, o, all = 0, sum = 0x811c9dc5; uint8_t *d; const int fd = pnd_image();
    if (fd < 0 || (getenv("PND_SFX") && getenv("PND_SFX")[0] == '0') || h[1] != n || h[3] + n * sizeof *s > h[5]) return was;
    for (s = (void *)((char *)was + h[3]), k = 0; k < n; k++) { if (s[k].to - s[k].from != sfx_own[k].blocks * 28) return was; all += (sfx_own[k].blocks * 16 + 31) & ~31u; }
    if (!(d = calloc(1, h[5] + all))) return was;
    memcpy(d, was, h[5]); s = (void *)(d + h[3]);
    for (o = k = 0; k < n; k++) {
        const uint32_t b = sfx_own[k].blocks * 16; uint8_t *const p = d + h[5] + o;
        if (!ex_part(fd, p, b, sfx_own[k].at)) { free(d); return was; }
        for (i = 0; i < b; i++) sum = (sum ^ p[i]) * 0x1000193;
        s[k].at = o; s[k].bytes = b; s[k].from = 0; s[k].to = sfx_own[k].blocks * 28; s[k].kind = 3; o += (b + 31) & ~31u;
    }
    if (sum != 0xf6d2caae) { free(d); return was; }
    ((uint32_t *)d)[7] = *size = h[5] + all; free(was); dbglog(DBG_INFO, "SFX: from the image\n"); return d;
}
