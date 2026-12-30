/* The vertex loops of main.c (its store queue assembly) in NEON: a is where the vertex goes, the next one's returned */
#include <arm_neon.h>
static inline float inv_w(float w) { return 1.0f / fabsf(w); }

static inline void vtx_1(uintptr_t a, uint32_t cmd, float32x4_t p, uint32_t u, uint32_t v, uint32_t c, uint32_t o)
{
    const float32x2_t w = vabs_f32(vdup_lane_f32(vget_high_f32(p), 1));
    float32x2_t i = vrecpe_f32(w);
    i = vmul_f32(i, vrecps_f32(w, i));
    i = vmul_f32(i, vrecps_f32(w, i));
    const uint32x2_t xy = vreinterpret_u32_f32(vmul_f32(vget_low_f32(p), i));
    uint32_t *d = (uint32_t *)a;
    vst1q_u32(d, vcombine_u32(vset_lane_u32(cmd, vdup_lane_u32(xy, 0), 0), vzip_u32(vdup_lane_u32(xy, 1), vreinterpret_u32_f32(i)).val[0]));
    d[4] = u, d[5] = v, d[6] = c, d[7] = o;
}
static inline uintptr_t sq_pt(const pt_t *p, uint32_t cnt, uintptr_t a, uint32_t cmd)
{
    for (; cnt; cnt--, p++, a += 32) {
        const uint32_t *w = (const uint32_t *)p;
        vtx_1(a, cmd, vcombine_f32(vld1_f32((const float *)p), vdup_n_f32(((const float *)p)[2])), w[3], w[4], w[5], w[6]);
    }
    return a;
}
#include "vtx4.h"
static inline void malla_luego(const float *xm, const vert_t *v, const uint32_t *ofs, uint32_t n)
{
    *(struct para_strip *)pvr_dr_addr = (struct para_strip){ PARA_STRIP | n, xm, (const float *)v, ofs };
    pvr_dr_addr += 32, pvr_later += n * 32;
}
