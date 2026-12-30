/* The SH-4's second bank as 16 floats: r[i] = sum of v[j] * xmtrx[4 * j + i] */
#pragma once
#include <kos_host.h>
#include <dc/vector.h>
extern float pnd_xm[16] __attribute__((aligned(16)));
void mat_load(const matrix_t *m);
void mat_store(matrix_t *m);
void mat_apply(const matrix_t *m);
void mat_identity(void);
#define mat_trans_nodiv_(x, y, z, w) do { \
    const float a_ = (x), b_ = (y), c_ = (z), d_ = (w), *m_ = pnd_xm; \
    (x) = a_ * m_[0] + b_ * m_[4] + c_ * m_[8] + d_ * m_[12]; \
    (y) = a_ * m_[1] + b_ * m_[5] + c_ * m_[9] + d_ * m_[13]; \
    (z) = a_ * m_[2] + b_ * m_[6] + c_ * m_[10] + d_ * m_[14]; \
    (w) = a_ * m_[3] + b_ * m_[7] + c_ * m_[11] + d_ * m_[15]; } while (0)
#define mat_trans_single3_nodivw(x, y, z, w) do { (w) = 1.0f; mat_trans_nodiv_(x, y, z, w); } while (0)
#define mat_trans_single(x, y, z) do { float w_ = 1.0f; mat_trans_nodiv_(x, y, z, w_); \
    w_ = 1.0f / w_; (x) *= w_; (y) *= w_; (z) = w_; } while (0)
