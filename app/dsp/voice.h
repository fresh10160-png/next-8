/* SPDX-License-Identifier: MPL-2.0 */
#include "n8.h"
#include "fastmath.h"
#define AI static inline __attribute__((always_inline))
enum { ST_A, ST_D, ST_R, ST_OFF };
typedef struct { float y; uint8_t st; } eg_t;
typedef struct {
    uint8_t on, part, note, p, drum, held;               /* p: which partial */
    uint32_t age;
    const tone_t *t;
    float vel, pit, tgt, ph, d;                          /* note sounding (glides), its goal; phase, turns a sample */
    eg_t ae, fe;
    float amp, l1, l2, l3, l4, a1, a2, a3;               /* loudness now; the filter: two stages, coefficients gliding */
    float lph, lage, last, click;
    const int16_t *tab; uint32_t tn; uint8_t lv;
    const int8_t *lp; uint32_t ln, li; float lr;         /* a loop */
    const uint8_t *dd; uint32_t di, dn; int32_t pred, ix; float h[4], f, inc, da;       /* a one-shot */
    float gl, gr, gv, gc, dk, dz;                         /* a cymbal struck softly is darker */
} vo_t;
static vo_t V[NV];
static uint32_t vage;
static float P_cut[NP], P_res[NP], P_env[NP], P_lfo[NP], P_lev[NP], P_rev[NP], P_cho[NP], P_pan[NP], P_last[NP];
static const tone_t *P_tone[NP];
volatile uint8_t n8_mute;
uint32_t n8_voices, n8_most;

static const int16_t IMA_S[89] = {7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97, 107, 118, 130,
    143, 157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449, 494, 544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282, 1411, 1552, 1707, 1878,
    2066, 2272, 2499, 2749, 3024, 3327, 3660, 4026, 4428, 4871, 5358, 5894, 6484, 7132, 7845, 8630, 9493, 10442, 11487, 12635, 13899, 15289, 16818,
    18500, 20350, 22385, 24623, 27086, 29794, 32767};
static const int8_t IMA_I[8] = {-1, -1, -1, -1, 2, 4, 6, 8};
static float MU[256];
static void mu_init(void) { int i; for (i = 0; i < 256; i++) { int a = i & 127; float y = (fm_exp2f((float)a * (8.0f / 127.0f)) - 1.0f) * (1.0f / 255.0f); MU[i] = i & 128 ? -y : y; } }
AI float ima(vo_t *s)
{
    uint32_t c;
    int32_t st, d;
    if (s->di >= s->dn) { s->di++; return 0.0f; }
    if (s->ix == 255) return MU[s->dd[s->di++]];
    c = s->dd[s->di >> 1] >> ((s->di & 1u) << 2) & 15u;
    s->di++;
    st = IMA_S[s->ix]; d = st >> 3;
    if (c & 1u) d += st >> 2;
    if (c & 2u) d += st >> 1;
    if (c & 4u) d += st;
    s->pred += c & 8u ? -d : d;
    if (s->pred > 32767) s->pred = 32767; else if (s->pred < -32768) s->pred = -32768;
    s->ix += IMA_I[c & 7u];
    if (s->ix < 0) s->ix = 0; else if (s->ix > 88) s->ix = 88;
    return (float)s->pred * (1.0f / 32768.0f);
}
/* ---------------------------------------------------------------- starting --- */
static vo_t *take(void)                  /* a free voice, else the quietest let go, else the quietest */
{
    uint32_t i, b = 0;
    float lo = 1e9f;
    for (i = 0; i < NV; i++) {
        float q;
        if (!V[i].on) { V[i].click = 0.0f; return &V[i]; }
        q = V[i].amp * V[i].vel + (V[i].held ? 1.0f : 0.0f) + (V[i].drum ? 0.25f : 0.0f) + (vage - V[i].age < 8u ? 4.0f : 0.0f);
        if (q < lo) { lo = q; b = i; }
    }
    V[b].click = V[b].last;              /* what it was at fades, so nothing ticks */
    return &V[b];
}
static void pan_(vo_t *v, float p)       /* -1..1 */
{
    float x = (fm_clampf(p, -1.0f, 1.0f) + 1.0f) * 0.7853982f;
    v->gl = fm_cosf(x) * 1.2f; v->gr = fm_sinf(x) * 1.2f;
}
void n8_note(uint32_t part, uint32_t note, uint32_t vel)
{
    const tone_t *t = P_tone[part];
    uint32_t p, i;
    vage++;
    if (part == 0u) {
        const drm_t *m;
        vo_t *v;
        uint32_t k = note >= 36u && note < 97u ? KIT[0][note - 36u] : 255u;
        if (k == 255u) return;
        m = &DRM[k];
        if (m->choke) for (i = 0; i < NV; i++) if (V[i].on && V[i].drum && V[i].p == m->choke) { V[i].da = 0.9965f; }
        v = take();
        v->on = 1; v->drum = 1; v->part = 0; v->note = (uint8_t)note; v->p = m->choke; v->age = vage; v->held = 0;
        v->dd = m->d; v->di = 0; v->dn = m->n; v->pred = 0; v->ix = m->ix; v->h[0] = 0.0f;
        for (i = 1; i < 4u; i++) v->h[i] = ima(v);
        v->f = 0.0f; v->inc = (float)m->rate * (1.0f / SR) * fm_exp2f((float)m->tune * (1.0f / 24.0f));
        v->vel = (float)m->lev * (1.0f / 100.0f) * (0.12f + 0.88f * (float)(vel * vel) * (1.0f / 16129.0f)); v->amp = 1.0f; v->da = m->dec ? fm_exp2f(-9.97f / ((float)m->dec * 0.02f * SR)) : 1.0f;
        v->gv = (float)m->rev * (1.0f / 100.0f); v->gc = 0.0f; v->dz = 0.0f; v->dk = m->ix == 255 && vel < 112u ? 0.50f + 0.50f * (float)vel * (1.0f / 112.0f) : 1.0f;
        pan_(v, (float)m->pan * (1.0f / 64.0f) + P_pan[0]);
        return;
    }
    if (!t) return;
    for (p = 0; p < 2u; p++) {
        vo_t *v = 0;
        int leg = 0;
        uint32_t w = (uint32_t)t->wave[p];
        if (p && t->lev[1] <= 0.0f) break;
        if (t->mono > 0.0f) for (i = 0; i < NV; i++) if (V[i].on && !V[i].drum && V[i].part == part && V[i].p == p) { v = &V[i]; leg = v->held && t->mono > 1.5f; break; }
        if (!v) { v = take(); v->on = 0; } else v->click = leg ? 0.0f : v->last;
        v->age = vage; v->held = 1; v->note = (uint8_t)note; v->tgt = (float)note;
        if (leg) continue;
        if (!v->on) { v->l1 = v->l2 = v->l3 = v->l4 = 0.0f; v->ph = p ? 0.37f : 0.0f; v->amp = 0.0f; v->a1 = -1.0f; }
        if (t->mono > 0.0f) { v->ph = p ? 0.37f : 0.02f; v->a1 = -1.0f; v->l1 = v->l2 = v->l3 = v->l4 = 0.0f; v->amp = 0.0f; }
        v->pit = t->porta > 0.0f && P_last[part] > 0.0f ? P_last[part] : (float)note;
        v->on = 1; v->drum = 0; v->part = (uint8_t)part; v->p = (uint8_t)p; v->t = t; v->vel = (float)vel * (1.0f / 127.0f);
        v->ae.y = v->fe.y = 0.0f; v->ae.st = v->fe.st = ST_A; v->lage = 0.0f; v->lph = (float)(vage * 37u & 63u) * (1.0f / 64.0f);
        v->lv = 255;
        if (w >= NCYC) {
            const loop_t *z = LOOP[w - NCYC];
            if ((float)note + t->semi[p] > 0.5f * (z[0].root + z[1].root)) z++;
            v->lp = z->d; v->ln = z->n; v->lr = z->rate * (1.0f / SR) * fm_exp2f(-z->root * (1.0f / 12.0f)); v->li = (vage * 977u + p * 4001u) % (z->n - 8u); v->ph = 0.0f;
        } else v->lp = 0;
    }
    P_last[part] = (float)note;
}
void n8_off(uint32_t part, uint32_t note)
{
    uint32_t i;
    for (i = 0; i < NV; i++) if (V[i].on && !V[i].drum && V[i].part == part && V[i].held && V[i].note == note) { V[i].held = 0; V[i].ae.st = V[i].fe.st = ST_R; }
}
/* ------------------------------------------------------------------ a tick --- */
AI float eg(eg_t *e, float a, float d, float s, float r)         /* a straight rise, falls that slow down, as a Roland's */
{
    const float T = (float)CT / SR;
    if (e->st == ST_A) { e->y += T / (a + 0.0015f); if (e->y >= 1.0f) { e->y = 1.0f; e->st = ST_D; } }
    else if (e->st == ST_D) e->y += (s - e->y) * (1.0f - fm_exp2f(-6.6f * T / (d + 0.004f)));
    else e->y += (-0.0004f - e->y) * (1.0f - fm_exp2f(-6.6f * T / (r + 0.006f)));
    return e->y;
}
static void run(vo_t *v, float *L, float *R, float *A, float *B)
{
    float x[CT], amp, da, g1, g2, gv, gc;
    uint32_t i;
    if (v->drum) {
        float f = v->f, inc = v->inc, a = v->amp, d = v->da, h0 = v->h[0], h1 = v->h[1], h2 = v->h[2], h3 = v->h[3], g = v->vel;
        for (i = 0; i < CT; i++) {
            float c1 = 0.5f * (h2 - h0), c2 = h0 - 2.5f * h1 + 2.0f * h2 - 0.5f * h3, c3 = 0.5f * (h3 - h0) + 1.5f * (h1 - h2);
            x[i] = (((c3 * f + c2) * f + c1) * f + h1) * a * g;
            a *= d; f += inc;
            while (f >= 1.0f) { f -= 1.0f; h0 = h1; h1 = h2; h2 = h3; h3 = ima(v); }
        }
        if (v->dk < 1.0f) { float z = v->dz, c = v->dk; for (i = 0; i < CT; i++) { z += (x[i] - z) * c; x[i] = z; } v->dz = z; }
        v->f = f; v->amp = a; v->h[0] = h0; v->h[1] = h1; v->h[2] = h2; v->h[3] = h3;
        if (v->di > v->dn + 4u || a < 0.0002f) v->on = 0;
        g1 = v->gl * P_lev[0]; g2 = v->gr * P_lev[0]; gv = v->gv * P_lev[0] * P_rev[0]; gc = 0.0f;
    } else {
        const tone_t *t = v->t;
        uint32_t P = v->part, p = v->p, w = (uint32_t)t->wave[p];
        float lfo, e, f, pit, a, k, g, A1, A2, A3, d1, d2, d3, s1 = v->l1, s2 = v->l2, s3 = v->l3, s4 = v->l4, lev;
        /* the LFO: a triangle, coming in after its delay */
        v->lph += t->lrate * ((float)CT / SR); if (v->lph >= 1.0f) v->lph -= 1.0f;
        lfo = v->lph < 0.5f ? 4.0f * v->lph - 1.0f : 3.0f - 4.0f * v->lph;
        if (v->lage < t->ldel) lfo *= v->lage / t->ldel;
        v->lage += (float)CT / SR; lfo *= P_lfo[P];
        if (t->porta > 0.0f) v->pit += (v->tgt - v->pit) * (1.0f - fm_exp2f(-6.0f * ((float)CT / SR) / t->porta)); else v->pit = v->tgt;
        pit = v->pit + t->semi[p] + t->cent[p] * 0.01f + lfo * t->lpit * 0.01f;
        a = eg(&v->ae, t->aa, t->ad, t->as, t->ar);
        e = eg(&v->fe, t->fa, t->fd, t->fs, t->fr);
        a = a > 0.0f ? a * a * (0.35f + 0.65f * a) : 0.0f;                       /* falls as decibels, near enough */
        lev = t->lev[p] * (1.0f - t->vamp + t->vamp * v->vel * v->vel) * (1.0f + t->lamp * 0.5f * (lfo - 1.0f));
        if (v->lp) {                     /* a loop */
            float inc = v->lr * fm_exp2f(pit * (1.0f / 12.0f)), ph = v->ph;
            uint32_t j = v->li, n = v->ln;
            const int8_t *q = v->lp;
            for (i = 0; i < CT; i++) {
                float h0 = q[j], h1 = q[j + 1u], h2 = q[j + 2u], h3 = q[j + 3u], c1 = 0.5f * (h2 - h0), c2 = h0 - 2.5f * h1 + 2.0f * h2 - 0.5f * h3, c3 = 0.5f * (h3 - h0) + 1.5f * (h1 - h2);
                uint32_t s;
                x[i] = (((c3 * ph + c2) * ph + c1) * ph + h1) * (1.0f / 128.0f);
                ph += inc; s = (uint32_t)ph; ph -= (float)s; j += s; if (j >= n) j -= n;
            }
            v->li = j; v->ph = ph;
        } else {                         /* a cycle */
            float d = 440.0f / SR * fm_exp2f((pit - 69.0f) * (1.0f / 12.0f)), ph = v->ph, nf;
            const int16_t *q;
            uint32_t m;
            if (d > 0.4f) d = 0.4f;
            { int l = (int)((pit - 24.0f) * 0.25f + 0.5f); l = l < 0 ? 0 : l > 24 ? 24 : l; if (l != v->lv) { v->lv = (uint8_t)l; v->tab = CYC[w][l]; v->tn = CYC_N[w][l]; } }
            q = v->tab; m = v->tn; nf = (float)m;
            for (i = 0; i < CT; i++) {
                float z = ph * nf;
                uint32_t j = (uint32_t)z;
                float u = z - (float)j, h0 = q[j], h1 = q[j + 1u], h2 = q[j + 2u], h3 = q[j + 3u], c1 = 0.5f * (h2 - h0), c2 = h0 - 2.5f * h1 + 2.0f * h2 - 0.5f * h3, c3 = 0.5f * (h3 - h0) + 1.5f * (h1 - h2);
                x[i] = (((c3 * u + c2) * u + c1) * u + h1) * (1.0f / 32768.0f);
                ph += d; if (ph >= 1.0f) ph -= 1.0f;
            }
            v->ph = ph;
        }
        /* the filter */
        f = t->cut + P_cut[P] + t->key * (pit - 60.0f) * (1.0f / 12.0f) + t->fenv * P_env[P] * e + t->lcut * lfo + t->vcut * (v->vel - 0.7f);
        f = 16.0f * fm_exp2f(fm_clampf(f, 0.0f, 10.25f));
        k = fm_clampf(t->res + P_res[P], 0.0f, 1.0f);
        g = fm_tanf(FM_PI * f / SR);
        {
            float K = 2.0f * fm_exp2f(-5.4f * k), D;                             /* Q .5 .. 21 */
            if (t->slope > 0.5f) K *= 0.72f;
            D = 1.0f / (1.0f + g * (g + K));
            A1 = D; A2 = g * D; A3 = g * A2;
            lev *= 1.0f - 0.45f * k;                                             /* room for the peak */
        }
        if (v->a1 < 0.0f) { v->a1 = A1; v->a2 = A2; v->a3 = A3; }
        d1 = (A1 - v->a1) * (1.0f / CT); d2 = (A2 - v->a2) * (1.0f / CT); d3 = (A3 - v->a3) * (1.0f / CT);
        A1 = v->a1; A2 = v->a2; A3 = v->a3;
        for (i = 0; i < CT; i++) {
            float y3, y1, y2;
            A1 += d1; A2 += d2; A3 += d3;
            y3 = x[i] - s2; y1 = A1 * s1 + A2 * y3; y2 = s2 + A2 * s1 + A3 * y3; s1 = 2.0f * y1 - s1; s2 = 2.0f * y2 - s2; x[i] = y2;
        }
        if (t->slope > 0.5f) {           /* two more, that do not ring */
            float D = 1.0f / (1.0f + g * (g + 1.55f)), b2 = g * D, b3 = g * b2;
            for (i = 0; i < CT; i++) { float y3 = x[i] - s4, y1 = D * s3 + b2 * y3, y2 = s4 + b2 * s3 + b3 * y3; s3 = 2.0f * y1 - s3; s4 = 2.0f * y2 - s4; x[i] = y2; }
        }
        v->a1 = A1; v->a2 = A2; v->a3 = A3; v->l1 = s1; v->l2 = s2; v->l3 = s3; v->l4 = s4;
        amp = v->amp; lev *= a; da = (lev - amp) * (1.0f / CT);
        for (i = 0; i < CT; i++) { amp += da; x[i] *= amp; }
        v->amp = lev;
        if (v->ae.st == ST_R && v->ae.y < 0.003f) v->on = 0;
        pan_(v, t->pan[p] + P_pan[P]);
        g1 = v->gl * P_lev[P] * t->lev_; g2 = v->gr * P_lev[P] * t->lev_; gv = P_lev[P] * t->lev_ * t->rev * P_rev[P]; gc = P_lev[P] * t->lev_ * t->cho * P_cho[P];
    }
    if (v->click != 0.0f) { float c = v->click; for (i = 0; i < CT; i++) { x[i] += c; c *= 0.93f; } v->click = c > 1e-4f || c < -1e-4f ? c : 0.0f; }
    v->last = x[CT - 1u];
    for (i = 0; i < CT; i++) { float y = x[i]; L[i] += y * g1; R[i] += y * g2; A[i] += y * gv; B[i] += y * gc; }
}
