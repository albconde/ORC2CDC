/* the engine's strips to the PowerVR's vertices (main.c and, for the stage's, ta.c on the other processor) */
#pragma once
#include <arm_neon.h>
#include <stdint.h>
/* A whole strip, four vertices at a time: the A9 waits for each result of a chain, so four chains go side by side, in
   assembly because the compiler spends as long moving registers. vtx_1's operations in its order: the same bits. Up to
   three vertices more than n are read and written. q8-q11 the matrix xm (only d0-d15 can be multiplied by one lane), q15
   the command, d29 the offset colour */
#define VTX_4(OFS1, OFS2, OFS3, OFS4) __asm__ volatile( \
    "vldmia %[m], {d16-d23}\n vmov.i32 q15, #0xE0000000\n vdup.32 q14, %[o]\n mov r12, #24\n" \
    "1: pld [%[p], #128]\n" \
    "vld1.32 {d0-d1}, [%[p]], r12\n vld1.32 {d2-d3}, [%[p]], r12\n" \
    "vld1.32 {d4-d5}, [%[p]], r12\n vld1.32 {d6-d7}, [%[p]], r12\n" \
    "vmov q4, q11\n vmov q5, q11\n vmov q6, q11\n vmov q7, q11\n" \
    "vmla.f32 q4, q8, d0[0]\n vmla.f32 q5, q8, d2[0]\n vmla.f32 q6, q8, d4[0]\n vmla.f32 q7, q8, d6[0]\n" \
    "pld [%[p], #64]\n" \
    "vmla.f32 q4, q9, d0[1]\n vmla.f32 q5, q9, d2[1]\n vmla.f32 q6, q9, d4[1]\n vmla.f32 q7, q9, d6[1]\n" \
    "sub r12, %[p], #88\n" \
    "vmla.f32 q4, q10, d1[0]\n vmla.f32 q5, q10, d3[0]\n vmla.f32 q6, q10, d5[0]\n vmla.f32 q7, q10, d7[0]\n" \
    /* q0 = w of the four, q1 = 1 / |w| */ \
    "vmov d0, d9\n vmov d1, d13\n vtrn.32 d0, d11\n vtrn.32 d1, d15\n vmov d0, d11\n vmov d1, d15\n" \
    "vabs.f32 q0, q0\n vrecpe.f32 q1, q0\n vrecps.f32 q2, q0, q1\n vmul.f32 q1, q1, q2\n" \
    "vrecps.f32 q2, q0, q1\n vmul.f32 q1, q1, q2\n" \
    "vmul.f32 d8, d8, d2[0]\n vmul.f32 d10, d10, d2[1]\n vmul.f32 d12, d12, d3[0]\n vmul.f32 d14, d14, d3[1]\n" \
    "vrev64.32 q2, q1\n" \
    /* z u v c of each, then u v c o */ \
    "vld1.32 {d6-d7}, [r12]\n add r12, r12, #24\n" \
    "vext.32 d9, d8, d2, #1\n vext.32 d8, d30, d8, #1\n vext.32 d11, d10, d4, #1\n vext.32 d10, d30, d10, #1\n" \
    "vld1.32 {d24-d25}, [r12]\n add r12, r12, #24\n" \
    "vext.32 d13, d12, d3, #1\n vext.32 d12, d30, d12, #1\n vext.32 d15, d14, d5, #1\n vext.32 d14, d30, d14, #1\n" \
    "vld1.32 {d0-d1}, [r12]\n add r12, r12, #24\n" \
    OFS1 "vext.32 q3, q3, q14, #1\n" OFS2 "vext.32 q12, q12, q14, #1\n" \
    "vld1.32 {d2-d3}, [r12]\n mov r12, #24\n" \
    OFS3 "vext.32 q0, q0, q14, #1\n" OFS4 "vext.32 q1, q1, q14, #1\n" \
    "vst1.32 {d8-d9}, [%[d]:128]!\n vst1.32 {d6-d7}, [%[d]:128]!\n" \
    "subs %[n], %[n], #4\n" \
    "vst1.32 {d10-d11}, [%[d]:128]!\n vst1.32 {d24-d25}, [%[d]:128]!\n" \
    "vst1.32 {d12-d13}, [%[d]:128]!\n vst1.32 {d0-d1}, [%[d]:128]!\n" \
    "vst1.32 {d14-d15}, [%[d]:128]!\n vst1.32 {d2-d3}, [%[d]:128]!\n" \
    "bgt 1b\n" \
    : [p] "+r"(p), [d] "+r"(d), [n] "+r"(left), [of] "+r"(ofs) : [m] "r"(xm), [o] "r"(o) \
    : "r12", "cc", "memory", "q0", "q1", "q2", "q3", "q4", "q5", "q6", "q7", "q8", "q9", "q10", "q11", "q12", "q14", "q15")
#define VTX_OFS "vld1.32 {d28[]}, [%[of]]!\n"
static inline __attribute__((always_inline)) uintptr_t vtx_strip(const float *xm, const float *p, const uint32_t *ofs, uint32_t n, uintptr_t a, uint32_t s, uint32_t o)
{
    uint32_t *d = (uint32_t *)a;
    int32_t left = n;
    if (ofs)
        VTX_4(VTX_OFS, VTX_OFS, VTX_OFS, VTX_OFS);
    else
        VTX_4("", "", "", "");
    if (s)
        for (uint32_t *q = (uint32_t *)a + 6, *e = q + 8 * n; q < e; q += 8) {
            const uint32_t c = *q;
            *q = (c & 0xFF000000) | ((c & 0xFF00FF) * s >> 8 & 0xFF00FF) | ((c >> 8 & 0xFF) * s & 0xFF00);
        }
    a += n * 32;
    ((uint32_t *)a)[-8] = 0xF0000000u;
    return a;
}

/* a strip for ta_filter to do: a parameter of a type the PowerVR has not. What it points to stays until the frame ends */
#define PARA_STRIP 0xC0000000u
struct para_strip { uint32_t n; const float *xm, *v; const uint32_t *ofs; uint32_t pad[4]; };
extern uint32_t pvr_later;              /* bytes such strips will become, of those not handed over yet */
extern const float *pvr_keep_xm(void);  /* the matrix as it is now, kept until the frame ends */
