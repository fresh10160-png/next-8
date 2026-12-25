/* SPDX-License-Identifier: MPL-2.0 */
/* two effects: a reverb or a delay; a chorus or a flanger. And the bass boost. */
#include "n8.h"
#include "fastmath.h"
#define AI static inline __attribute__((always_inline))
static int16_t *M; static uint32_t MN;
static struct {
    uint32_t at, d[8]; float lp[8], g[8], dmp;           /* the reverb's eight lines */
    uint32_t ap[4]; float pre;
    int type; uint32_t dl, dn; float fb, dz, hz, lev;
    int typb; float ph, rate, dep, cfb, z, levb, zl;
} F;
#define LN 4096u                         /* a line of the reverb */
static const uint16_t LEN[8] = {1637, 1861, 2053, 2251, 2399, 2617, 2777, 2963}, APL[4] = {241, 173, 613, 443};
void fx_init(int16_t *m, uint32_t n) { uint32_t i; M = m; MN = n; for (i = 0; i < n; i++) m[i] = 0; }
void fx_set(const pat_t *p)
{
    uint32_t i;
    F.type = p->fxa; F.typb = p->fxb; F.lev = p->alev; F.levb = p->blev;
    if (F.type == 0) { for (i = 0; i < 8u; i++) F.g[i] = fm_exp2f(-9.966f * (float)LEN[i] / (p->a1 * SR)) * 0.35355339f; F.dmp = p->a2; }
    else { F.dl = (uint32_t)(p->a1 * 60.0f / p->bpm * SR); if (F.dl > MN - LN - 64u) F.dl = MN - LN - 64u; F.fb = p->a2; }
    F.rate = p->b1 / SR; F.dep = p->b2; F.cfb = p->fxb ? 0.62f : 0.0f;
}
AI int16_t s16(float x) { x = x > 32000.0f ? 32000.0f : x < -32000.0f ? -32000.0f : x; return (int16_t)x; }
void fx_run(const float *a, const float *b, float *l, float *r, uint32_t n)
{
    uint32_t i, j, at = F.at;
    int16_t *C = M + MN - LN;            /* the chorus's line */
    if (F.type == 0) {
        for (i = 0; i < n; i++) {
            uint32_t w = at + i;
            float x = a[i] * 9000.0f, o[8], s = 0.0f;
            int16_t *q = M + 8u * LN;
            F.pre += (x - F.pre) * 0.72f; x = F.pre;
            for (j = 0; j < 4u; j++) { float y = q[(w - APL[j]) & 1023u], u = x - 0.62f * y; q[w & 1023u] = s16(u); x = y + 0.62f * u; q += 1024; }      /* four that only smear */
            for (j = 0; j < 8u; j++) { float y = M[j * LN + ((w - LEN[j]) & (LN - 1u))]; F.lp[j] += (y - F.lp[j]) * F.dmp; o[j] = F.lp[j]; }
            {                            /* mixed by a Hadamard matrix */
                float a0 = o[0] + o[1], a1 = o[0] - o[1], a2 = o[2] + o[3], a3 = o[2] - o[3], a4 = o[4] + o[5], a5 = o[4] - o[5], a6 = o[6] + o[7], a7 = o[6] - o[7];
                float b0 = a0 + a2, b1 = a1 + a3, b2 = a0 - a2, b3 = a1 - a3, b4 = a4 + a6, b5 = a5 + a7, b6 = a4 - a6, b7 = a5 - a7;
                float m[8] = {b0 + b4, b1 + b5, b2 + b6, b3 + b7, b0 - b4, b1 - b5, b2 - b6, b3 - b7};
                (void)s;
                for (j = 0; j < 8u; j++) M[j * LN + (w & (LN - 1u))] = s16(m[j] * F.g[j] + (j & 1u ? -x : x) * 0.5f);
            }
            l[i] += (o[0] - o[3] + o[4] - o[7]) * (F.lev * 0.6f / 9000.0f); r[i] += (o[1] - o[2] + o[5] - o[6]) * (F.lev * 0.6f / 9000.0f);
        }
    } else {                             /* repeats, each a little duller; the third kind walks across */
        uint32_t w = F.dn, N = MN - LN;
        for (i = 0; i < n; i++) {
            uint32_t q = w >= F.dl ? w - F.dl : w + N - F.dl, q2 = w >= F.dl / 2u ? w - F.dl / 2u : w + N - F.dl / 2u;
            float y = M[q], z = M[q2];
            F.dz += (y - F.dz) * 0.42f; F.hz += (F.dz - F.hz) * 0.012f;
            M[w] = s16(a[i] * 12000.0f + (F.dz - F.hz) * F.fb);
            if (F.type == 1) { float u = F.dz * (F.lev / 12000.0f); l[i] += u; r[i] += u; }
            else { l[i] += z * (F.lev / 12000.0f); r[i] += F.dz * (F.lev / 12000.0f); }
            if (++w >= N) w = 0;
        }
        F.dn = w;
    }
    {
        float ph = F.ph, k0 = F.typb ? 34.0f : 340.0f, dp = F.typb ? 30.0f * F.dep : 190.0f * F.dep;      /* samples */
        for (i = 0; i < n; i++) {
            uint32_t w = at + i, u;
            float t1 = ph < 0.5f ? 4.0f * ph - 1.0f : 3.0f - 4.0f * ph, p2 = ph + 0.25f, t2, e, f, y1, y2;
            if (p2 >= 1.0f) p2 -= 1.0f;
            t2 = p2 < 0.5f ? 4.0f * p2 - 1.0f : 3.0f - 4.0f * p2;
            C[w & (LN - 1u)] = s16(b[i] * 12000.0f + F.zl * F.cfb);
            e = k0 + dp * t1; u = (uint32_t)e; f = e - (float)u; y1 = C[(w - u) & (LN - 1u)]; y1 += f * ((float)C[(w - u - 1u) & (LN - 1u)] - y1);
            e = k0 + dp * t2 * (F.typb ? 1.0f : -1.0f); u = (uint32_t)e; f = e - (float)u; y2 = C[(w - u) & (LN - 1u)]; y2 += f * ((float)C[(w - u - 1u) & (LN - 1u)] - y2);
            F.zl = y1;
            l[i] += y1 * (F.levb / 12000.0f); r[i] += y2 * (F.levb / 12000.0f);
            ph += F.rate; if (ph >= 1.0f) ph -= 1.0f;
        }
        F.ph = ph;
    }
    F.at = at + n;
}
