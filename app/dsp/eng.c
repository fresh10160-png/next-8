/* SPDX-License-Identifier: MPL-2.0 */
/* the parts, the clock and the way out */
#include "voice.h"
int (*n8_cpu2_run)(void (*)(uint32_t), uint32_t);
int (*n8_cpu2_wait)(void);
static const pat_t *PT, *NXT;
static uint32_t tk, tk_inc;              /* ticks, 24 bits below the point: the same on every machine */
static int32_t tk_now;
static uint32_t evi, mvi;
static struct { uint16_t left; uint8_t part, note; } GT[64];
static float bL, bR, bg, lim = 1.0f;
static float bus[2][4][CT];
void n8_tone(uint32_t p, const tone_t *t) { P_tone[p] = t; }
void n8_boost(float db) { bg = fm_exp2f(db * 0.1661f) - 1.0f; }
int32_t n8_tick(void) { return tk_now; }
static void knobs(void)
{
    uint32_t i;
    for (i = 0; i < NP; i++) { P_cut[i] = P_res[i] = 0.0f; P_env[i] = P_lfo[i] = P_rev[i] = P_cho[i] = 1.0f; P_lev[i] = PT ? PT->plev[i] : 0.8f; P_pan[i] = PT ? PT->ppan[i] : 0.0f; if (PT) P_tone[i] = PT->tone[i]; }
}
void n8_init(void *mem, uint32_t bytes) { mu_init(); fx_init((int16_t *)mem, bytes / 2u); PT = 0; knobs(); n8_boost(0.0f); }
static void start(const pat_t *p) { PT = p; evi = mvi = 0; tk = 0; tk_now = -1; tk_inc = (uint32_t)(p->bpm * 100.0f + 0.5f) * 19478u / 100u; knobs(); fx_set(p); }
void n8_play(const pat_t *p)
{
    uint32_t i;
    if (!p) { for (i = 0; i < 64u; i++) if (GT[i].left) { n8_off(GT[i].part, GT[i].note); GT[i].left = 0; } PT = 0; tk_now = 0; return; }
    if (PT) NXT = p; else start(p);      /* the next one waits for the bar's end */
}
static void tick(void)
{
    uint32_t i;
    for (i = 0; i < 64u; i++) if (GT[i].left && !--GT[i].left) n8_off(GT[i].part, GT[i].note);
    if (++tk_now >= PT->ticks) { if (NXT) { start(NXT); NXT = 0; tk_now = 0; } else { tk_now = 0; evi = mvi = 0; } }
    while (mvi < PT->nmv && PT->mv[mvi].at <= tk_now) {
        const mv_t *m = &PT->mv[mvi++];
        float *q[7] = {P_cut, P_res, P_env, P_lfo, P_lev, P_rev, P_cho};
        q[m->q][m->part] = m->v;
    }
    while (evi < PT->n && PT->ev[evi].at <= tk_now) {
        const ev_t *e = &PT->ev[evi++];
        if (n8_mute >> e->part & 1u) continue;
        n8_note(e->part, e->note, e->vel);
        if (e->part) for (i = 0; i < 64u; i++) if (!GT[i].left) { GT[i].left = e->len; GT[i].part = e->part; GT[i].note = e->note; break; }
    }
}
static void job(uint32_t c)              /* a core takes every second voice */
{
    uint32_t i, j;
    float *q = bus[c][0];
    for (i = 0; i < 4u * CT; i++) q[i] = 0.0f;
    for (j = c; j < NV; j += 2u) if (V[j].on) run(&V[j], bus[c][0], bus[c][1], bus[c][2], bus[c][3]);
}
void n8_render(float *l, float *r, uint32_t n)
{
    while (n >= CT) {
        uint32_t i, k = 0;
        float A[CT], B[CT];
        if (PT) { tk += tk_inc; while (tk >> 24) { tk -= 1u << 24; tick(); if (!PT) break; } if (PT && tk_now < 0) tick(); }
        for (i = 0; i < NV; i++) k += V[i].on;
        n8_voices = k; if (k > n8_most) n8_most = k;
        if (n8_cpu2_run && n8_cpu2_run(job, 1u)) { job(0u); if (n8_cpu2_wait && n8_cpu2_wait() != 0) job(1u); }
        else { job(0u); job(1u); }
        for (i = 0; i < CT; i++) { l[i] = bus[0][0][i] + bus[1][0][i]; r[i] = bus[0][1][i] + bus[1][1][i]; A[i] = bus[0][2][i] + bus[1][2][i]; B[i] = bus[0][3][i] + bus[1][3][i]; }
        fx_run(A, B, l, r, CT);
        for (i = 0; i < CT; i++) {       /* the boost: what lies under 95 Hz again; then a soft ceiling */
            float x = l[i], y = r[i], a;
            bL += (x - bL) * 0.0135f; bR += (y - bR) * 0.0135f;
            x = (x + bL * bg) * 0.62f; y = (y + bR * bg) * 0.62f;
            a = fm_maxf(fm_fabsf(x), fm_fabsf(y)) * lim;
            if (a > 0.92f) lim += (0.92f / a * lim - lim) * 0.08f; else lim += (1.0f - lim) * 0.00006f;
            x *= lim; y *= lim;
            l[i] = fm_clampf(x, -0.98f, 0.98f); r[i] = fm_clampf(y, -0.98f, 0.98f);
        }
        l += CT; r += CT; n -= CT;
    }
}
