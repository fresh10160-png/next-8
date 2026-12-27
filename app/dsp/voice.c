/* SPDX-License-Identifier: MPL-2.0 */
/* NEXT-8's sound: thirty-six voices, each a wave through a resonant low-pass and an amplifier, or a drum's one-shot; sixteen channels
 * (eight parts, eight phrases); a reverb or an echo, a chorus or a flanger. Tones: tones.h, kits: kits.h, waves and drums beside this. */
#include "../str.h"
#include "plat.h"
#include "../voice.h"
#include "n8.h"
#include "warm.h"
#define inline __inline__ __attribute__((always_inline))        /* code that runs from RAM may call none in the flash */
#include "fastmath.h"
#undef inline
#include "tones.h"
#include "kits.h"
#define AI static inline __attribute__((always_inline))
int (*n8_cpu2_run)(void (*)(uint32_t), uint32_t);
int (*n8_cpu2_wait)(void);
enum { ST_A, ST_D, ST_R, ST_OFF };
typedef struct { float y; uint8_t st; } eg_t;
typedef struct {
    uint8_t on, ch, note, p, drum, held, w, gli;         /* p: which partial (a drum's choke group); w its wave; gli: on its way from another note */
    uint32_t age;
    float vel, pit, tgt, ph;                             /* note sounding (glides), its goal; phase */
    eg_t ae, fe;
    float amp, l1, l2, l3, l4, a1, a2, a3;               /* loudness now; the filter: two stages, coefficients gliding */
    float lph, lage, last, click, pk;
    const int16_t *tab; uint32_t tn; uint8_t lv;
    const rom_t *rom; float lr, y[4];                    /* a sampled wave; where in it: with the one-shot's, below */
    const uint8_t *dd; uint32_t di, dn; int32_t pred, ix; float h[4], da; uint32_t fq, iq; uint8_t bits, side, wait;      /* a one-shot; side: what makes it wide, gone when both sides are one */
    float gl, gr, gv, dk, dz, rp;                        /* pan, reverb, a cymbal struck softly is darker; a pan of its own */
} vo_t;
static vo_t V[NV];
static uint32_t vage, seed = 1u;
/* a channel: the tone in hand and what its knobs make of it */
typedef struct {
    tone_t t;
    uint8_t q[NPT], drum, had, kit, rnd;
    float cut, res, am, aa, dm, rm, lev, pan, rev, cho, semi, glide, last, bend;        /* octaves; 0..1; the times' factors */
    float lph, lrate, lfo, sh, lpit, lcut, lamp;         /* the LFO of the channel */
    float ga[3], gf[3];                                  /* what the envelopes do in a tick: amplifier, filter */
} ch_t;
static ch_t C[NCH];
static float bL, bR, bg, bpm = 130.0f; static float dcL, dcR, loud = 1.0f, loud_to = 1.0f;
static float bus[2][4][CT];
static warm_t warm; uint8_t vc_dry;     /* the last touch: warm.h */

static int16_t IMA_S[89] = {7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97, 107, 118, 130,
    143, 157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449, 494, 544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282, 1411, 1552, 1707, 1878,
    2066, 2272, 2499, 2749, 3024, 3327, 3660, 4026, 4428, 4871, 5358, 5894, 6484, 7132, 7845, 8630, 9493, 10442, 11487, 12635, 13899, 15289, 16818,
    18500, 20350, 22385, 24623, 27086, 29794, 32767};
static int8_t IMA_I[8] = {-1, -1, -1, -1, 2, 4, 6, 8};
/* (101^(k/31) - 1) / 100 */
static const float LG6[32] = {0.000000f, 0.001605f, 0.003468f, 0.005630f, 0.008139f, 0.011051f, 0.014431f, 0.018352f, 0.022904f, 0.028186f, 0.034315f, 0.041429f, 0.049685f, 0.059266f, 0.070385f, 0.083290f, 0.098265f,
    0.115645f, 0.135814f, 0.159221f, 0.186386f, 0.217911f, 0.254497f, 0.296956f, 0.346231f, 0.403417f, 0.469784f, 0.546804f, 0.636189f, 0.739923f, 0.860310f, 1.000000f};
#define STEP_ p = p > 32767 ? 32767 : p < -32768 ? -32768 : p; x = x < 0 ? 0 : x > 88 ? 88 : x; *o++ = (float)p * (1.0f / 32768.0f);
#define FOUR_ for (; k < m; k++) { st = IMA_S[x]; c = q[k >> 1] >> ((k & 1u) << 2) & 15u; d = st >> 3; if (c & 1u) d += st >> 2; if (c & 2u) d += st >> 1; if (c & 4u) d += st; p += c & 8u ? -d : d; x += IMA_I[c & 7u]; STEP_ }
AI void state(vo_t *s, const rent_t *e) { uint32_t i; s->di = e->at; s->ix = e->ix; for (i = 0; i < 4u; i++) s->y[i] = (float)e->y[i]; }
PLAT_RAM_CODE static void around(vo_t *s, float *o, uint32_t n)        /* the next n samples of a sampled wave, round its loop */
{
    const rom_t *r = s->rom;
    const uint8_t *q = r->d;
    const float a0 = r->a[0], a1 = r->a[1], a2 = r->a[2], a3 = r->a[3];
    while (n) {
        uint32_t k = s->di, m = k + n > r->n ? r->n : k + n, c;
        int32_t x = s->ix, d;
        float y0 = s->y[0], y1 = s->y[1], y2 = s->y[2], y3 = s->y[3], y;
        n -= m - k;
        for (; k < m; k++) {
            c = q[k >> 1] >> ((k & 1u) << 2) & 15u; d = (int32_t)((c & 7u) * 2u + 1u) * IMA_S[x] >> 3;
            y = a0 * y0 + a1 * y1 + a2 * y2 + a3 * y3 + (float)(c & 8u ? -d : d);
            y3 = y2; y2 = y1; y1 = y0; y0 = y; x += IMA_I[c & 7u]; x = x < 0 ? 0 : x > 88 ? 88 : x;
            *o++ = y * (1.0f / 32768.0f);
        }
        s->y[0] = y0; s->y[1] = y1; s->y[2] = y2; s->y[3] = y3; s->ix = x; s->di = k;
        if (k == r->n) state(s, &r->lp);
    }
}
PLAT_RAM_CODE static void pull(vo_t *s, float *o, uint32_t n)          /* the next n samples of a one-shot; silence after its end */
{
    uint32_t k = s->di, e = k + n, m = e > s->dn ? s->dn : e, c;
    int32_t p = s->pred, x = s->ix, st, d;
    const uint8_t *q = s->dd;
    switch (s->bits) {
    case 2: for (; k < m; k++) { st = IMA_S[x]; c = q[k >> 2] >> ((k & 3u) << 1); d = c & 1u ? st + (st >> 1) : st >> 1; p += c & 2u ? -d : d; x += c & 1u ? 2 : -1; STEP_ } break;
    case 3: for (; k < m; k++) {
            const uint8_t *z = q + (k >> 3) * 3u;
            uint32_t b = (k & 7u) * 3u;
            st = IMA_S[x]; c = ((uint32_t)z[b >> 3] | (uint32_t)(b < 16u ? z[(b >> 3) + 1u] : 0u) << 8) >> (b & 7u);
            d = (int32_t)(2u * (c & 3u) + 1u) * st >> 2; p += c & 4u ? -d : d; x += (c & 3u) == 3u ? 3 : (c & 2u) ? 1 : -1; STEP_
        } break;
    case 6: for (; k < m; k++) {
            const uint8_t *z = q + (k >> 2) * 3u;
            uint32_t b = (k & 3u) * 6u;
            c = ((uint32_t)z[b >> 3] | (uint32_t)(b < 18u ? z[(b >> 3) + 1u] : 0u) << 8) >> (b & 7u) & 63u; *o++ = c & 32u ? -LG6[c & 31u] : LG6[c];
        } break;
    default: FOUR_ break;
    }
    for (; k < e; k++) *o++ = 0.0f;
    s->pred = p; s->ix = x; s->di = e;
}
/* ---------------------------------------------------------------- channels --- */
uint32_t vc_ntones(void) { return NTONE; }
uint32_t vc_nkits(void) { return NKIT; }
uint32_t vc_placed(uint32_t at) { return TN_ORDER[at < NTONE ? at : NTONE - 1u]; }
uint32_t vc_place(uint32_t n) { uint32_t i = 0; while (i < NTONE - 1u && TN_ORDER[i] != n) i++; return i; }
const char *vc_tone(uint32_t n, uint32_t *cat) { if (n >= NTONE) n = 0; if (cat) *cat = TN_CAT[n]; return TN_NAME[n]; }
const char *vc_kit(uint32_t n) { return KIT_NAME[n < NKIT ? n : 0]; }
static void rates(float *g, float a, float d, float r) { const float T = (float)CT / SR; g[0] = T / (a + 0.0015f); g[1] = 1.0f - fm_exp2f(-6.6f * T / (d + 0.004f)); g[2] = 1.0f - fm_exp2f(-6.6f * T / (r + 0.006f)); }
static void settle(ch_t *c)                              /* the channel's bytes into numbers */
{
    const uint8_t *q = c->q;
    uint32_t n = (uint32_t)q[PT_TONE] | (uint32_t)q[PT_TONEH] << 7, i;
    float v;
    if (c->drum) c->kit = (uint8_t)(n < NKIT ? n : 0);
    else {
        float *f = (float *)&c->t;
        if (n >= NTONE) n = 0;
        for (i = 0; i < sizeof(tone_t) / 4u; i++) f[i] = (float)TN[n][i] * 0.001f;
    }
#define P64(i) ((float)q[i] - 64.0f)
    c->cut = P64(PT_CUT) * (5.0f / 64.0f); c->res = P64(PT_RES) * (0.9f / 64.0f);
    v = P64(PT_ATK); c->am = v < 0.0f ? fm_exp2f(v * 0.1f) : 1.0f; c->aa = v > 0.0f ? 0.004f * (fm_exp2f(v * (1.0f / 7.0f)) - 1.0f) : 0.0f;
    c->dm = fm_exp2f(P64(PT_DEC) * (1.0f / 14.0f)); c->rm = fm_exp2f(P64(PT_REL) * (1.0f / 13.0f));
    v = (float)q[PT_LEVEL] * 0.01f; c->lev = v * v; v = P64(PT_PAN) * (1.0f / 63.0f); c->pan = fm_clampf(v, -1.0f, 1.0f); c->rnd = q[PT_RND];
    if (c->drum) c->lev *= 0.7f;                         /* the rhythm part at 100 beside the others at 100 */
    c->rev = (float)q[PT_REV] * (1.0f / 127.0f); c->cho = (float)q[PT_CHO] * (1.0f / 127.0f); c->semi = P64(PT_KEY);
    rates(c->ga, c->t.aa * c->am + c->aa, c->t.ad * c->dm, c->t.ar * c->rm); rates(c->gf, c->t.fa * c->am + c->aa, c->t.fd * c->dm, c->t.fr * c->rm);
    c->glide = q[PT_PORTA] ? 0.02f * fm_exp2f((float)q[PT_PTIME] * 0.05f) : 0.0f;
    c->lrate = 0.05f * fm_exp2f((float)q[PT_LRATE] * 0.068f); v = (float)q[PT_LPIT] * (1.0f / 127.0f); c->lpit = v * v * 12.0f; c->lcut = (float)q[PT_LFLT] * (4.0f / 127.0f); c->lamp = (float)q[PT_LAMP] * (1.0f / 127.0f);
}
void vc_part(uint32_t ch, const uint8_t *q) { ch_t *c = &C[ch & 15u]; if (c->had && !memcmp(c->q, q, NPT)) return; c->had = 1; memcpy(c->q, q, NPT); settle(c); }
void vc_prm(uint32_t ch, uint32_t p, uint32_t v) { ch_t *c = &C[ch & 15u]; if (p >= NPT || c->q[p] == v) return; c->q[p] = (uint8_t)v; settle(c); }
void vc_drums(uint32_t ch, int on) { ch_t *c = &C[ch & 15u]; if (c->drum != (on != 0)) { c->drum = (uint8_t)(on != 0); c->had = 0; } }
void vc_bend(uint32_t ch, float semi) { C[ch & 15u].bend = semi; }
void vc_boost(float g) { bg = g; }

/* effects: the eight macros of each, bent by their knobs (64 leaves them) */
void vc_loud(uint32_t q) { loud_to = q ? fm_exp2f((float)(q > 48u ? 48u : q) * 0.0415241f) : 1.0f; }
void vc_fx(const uint8_t *f, uint32_t b)
{
    static const float RT[6] = {0.45f, 0.8f, 1.2f, 1.8f, 2.8f, 1.5f}, RD[6] = {0.62f, 0.52f, 0.42f, 0.45f, 0.36f, 0.80f};                      /* rooms 1..3, halls 1..2, plate: seconds, brightness */
    static const float DT[8] = {0.125f, 1.0f / 6.0f, 0.25f, 1.0f / 3.0f, 0.75f, 0.5f, 1.0f, 1.5f};                                              /* the echo, in quarters */
    static const float CR[8] = {0.35f, 0.6f, 0.9f, 0.5f, 0.3f, 0.16f, 0.2f, 0.2f}, CD[8] = {0.45f, 0.7f, 0.5f, 1.0f, 0.8f, 0.75f, 0.1f, 0.1f}, CF[8] = {0.0f, 0.0f, 0.0f, 0.12f, 0.45f, 0.62f, 0.0f, 0.5f};
    static const uint8_t CT_[8] = {0, 0, 0, 0, 0, 1, 2, 2};
    fxset_t s;
    uint32_t r = f[FP_REV] & 7u, c = f[FP_CHO] & 7u;
    bpm = (float)b * 0.1f; if (bpm < 20.0f) bpm = 20.0f;
    s.bpm = bpm;
    if (r < 6u) { s.fxa = 0; s.a1 = RT[r] * fm_exp2f(((float)f[FP_REVT] - 64.0f) * (1.0f / 32.0f)); s.a2 = RD[r]; }
    else { s.fxa = (uint8_t)(r - 5u); s.a1 = DT[f[FP_REVT] >> 4 & 7u]; s.a2 = (float)f[FP_REVF] * (0.92f / 127.0f); }
    s.alev = (float)f[FP_REVL] * (1.0f / 80.0f) * (r < 6u ? 0.62f : 0.55f);
    s.fxb = CT_[c]; s.b1 = CR[c] * fm_exp2f(((float)f[FP_CHOR] - 40.0f) * 0.04f); s.b2 = fm_clampf(CD[c] * (float)f[FP_CHOD] * (1.0f / 64.0f), 0.0f, s.fxb == 1 ? 1.0f : 1.7f); s.cfb = CF[c]; s.blev = (float)f[FP_CHOL] * (0.8f / 80.0f);
    fx_set(&s);
}
void vc_init(void *mem, uint32_t bytes) { fx_init((int16_t *)mem, bytes / 2u); memset(V, 0, sizeof V); }
void vc_reset(void) { uint32_t i; for (i = 0; i < NV; i++) V[i].on = 0; for (i = 0; i < NCH; i++) C[i].last = 0.0f; fx_quiet(); }

/* ---------------------------------------------------------------- starting --- */
static uint32_t most = NV;               /* how many may sound: fewer for a moment when the processor has too much to do, and nobody hears a gap */
void vc_load(uint32_t pct) { if (pct > 91u) most = most > 22u ? most - 2u : 20u; else if (pct < 80u && most < NV) most++; }
static vo_t *take(void)                  /* a free voice, else the quietest let go, else the quietest */
{
    uint32_t i, b = 0;
    float lo = 1e9f;
    for (i = 0; i < most; i++) {
        float q;
        if (!V[i].on) { V[i].click = 0.0f; return &V[i]; }
        q = V[i].amp * V[i].vel * C[V[i].ch].lev + (V[i].held ? 1.0f : 0.0f) + (V[i].drum ? 0.25f : 0.0f) + (vage - V[i].age < 8u ? 4.0f : 0.0f);
        if (q < lo) { lo = q; b = i; }
    }
    V[b].click = V[b].last;              /* what it was at fades, so nothing ticks */
    return &V[b];
}
AI void pan_(vo_t *v, float p)       /* -1..1 */
{
    float x = (fm_clampf(p, -1.0f, 1.0f) + 1.0f) * 0.7853982f;
    v->gl = fm_cosf(x) * 1.2f; v->gr = fm_sinf(x) * 1.2f;
}
static float chance(void) { seed = seed * 1664525u + 1013904223u; return (float)(int32_t)seed * (1.0f / 2147483648.0f); }      /* -1..1 */
static void strike(ch_t *c, uint32_t ch, uint32_t key, uint32_t vel, const ins_t *z, const drm_t *m, uint32_t side, float dt, float dl)
{
    vo_t *v = take();
    float f;
    v->on = 1; v->drum = 1; v->ch = (uint8_t)ch; v->note = (uint8_t)key; v->p = m->choke; v->age = vage; v->held = 0;
    v->dd = m->d; v->di = 0; v->dn = m->n; v->pred = 0;
    if (m->ix == IX6) { v->bits = 6; v->ix = 0; } else if (m->ix >= IX2) { v->bits = 2; v->ix = m->ix - IX2; } else if (m->ix >= IX3) { v->bits = 3; v->ix = m->ix - IX3; } else { v->bits = 4; v->ix = m->ix; }
    v->h[0] = 0.0f; PLAT_FAR(pull)(v, v->h + 1, 3u);
    f = (float)m->rate * (1.0f / SR) * fm_exp2f(((float)(m->tune + z->tune) * 0.5f + c->semi + dt) * (1.0f / 12.0f)); v->fq = 0; v->iq = (uint32_t)((f > 7.9f ? 7.9f : f) * 1048576.0f);
    v->vel = (float)m->lev * (float)z->lev * 0.0001f * (0.12f + 0.88f * (float)(vel * vel) * (1.0f / 16129.0f)) * dl; v->amp = 1.0f; v->pk = 1.0f;
    v->da = m->dec ? fm_exp2f(-9.97f / ((float)m->dec * 0.02f * SR)) : 1.0f;
    if (z->dec) v->da *= fm_exp2f(-9.97f / ((float)z->dec * 0.01f * SR));                 /* cut short: hundredths of a second to -60 dB */
    if (c->dm < 0.99f) v->da *= fm_exp2f(-9.97f / (1.5f * c->dm * SR));
    v->gv = (float)m->rev * (1.0f / 20.0f); v->dz = 0.0f;
    v->dk = vel < 112u ? (m->kind & KD_METAL ? 0.42f + 0.58f * (float)vel * (1.0f / 112.0f) : 0.30f + 0.70f * (float)vel * (1.0f / 112.0f)) : 1.0f;             /* struck softly: darker */
    if (c->cut < -0.05f) { float d = fm_exp2f(c->cut * 0.9f); if (d < v->dk) v->dk = d; }
    v->rp = (float)(m->pan + z->pan) * (1.0f / 64.0f); v->side = (uint8_t)side; v->wait = side ? 7u : 0u;
}
static void hit(uint32_t ch, uint32_t key, uint32_t vel)
{
    ch_t *c = &C[ch];
    const ins_t *z;
    const drm_t *m;
    uint32_t i, k = key >= KIT_LO && key < KIT_LO + KIT_N ? KIT[c->kit][key - KIT_LO] : 255u;
    float dt, dl;
    if (k == 255u) return;
    z = &INS[k]; m = &DRM[z->d];
    if (m->choke) for (i = 0; i < NV; i++) if (V[i].on && V[i].drum && V[i].p == m->choke && V[i].ch == ch) V[i].da = 0.9965f;
    dt = m->kind & KD_METAL ? 0.05f * chance() : 0.0f; dl = 1.0f + 0.06f * chance();        /* a hand is not a machine: five hundredths of a semitone, half a decibel */
    for (;;) {
        strike(c, ch, key, vel, z, m, 0u, dt, dl);
        if (m->kind & KD_WIDE) strike(c, ch, key, vel, z, m, 1u, dt - 0.17f, dl * 0.22f);
        if (!m->two) break;
        m = &DRM[m->two];
    }
}
void vc_on(uint32_t ch, uint32_t note, uint32_t vel)
{
    ch_t *c = &C[ch &= 15u];
    const tone_t *t = &c->t;
    uint32_t p, i;
    float rp;
    if (!c->had) return;
    vage++; seed = seed * 1664525u + 1013904223u;
    if (c->drum) { hit(ch, note, vel); return; }
    rp = c->rnd ? (float)(int32_t)seed * (0.85f / 2147483648.0f) : 0.0f;
    for (p = 0; p < 2u; p++) {
        vo_t *v = 0;
        int leg = 0;
        uint32_t w = (uint32_t)t->wave[p];
        float g = c->glide > 0.0f ? c->glide : t->porta;
        if ((p && t->lev[1] <= 0.0f) || w >= NWAVE) break;
        if (t->mono > 0.0f) for (i = 0; i < NV; i++) if (V[i].on && !V[i].drum && V[i].ch == ch && V[i].p == p) { v = &V[i]; leg = v->held && t->mono > 1.5f && v->w == w; break; }
        if (!v) { v = take(); v->on = 0; } else v->click = leg ? 0.0f : v->last;
        v->age = vage; v->held = 1; v->note = (uint8_t)note; v->tgt = (float)note;
        if (leg) { v->gli = 1; continue; }
        if (!v->on || t->mono > 0.0f) { v->l1 = v->l2 = v->l3 = v->l4 = 0.0f; v->ph = p ? 0.37f : 0.02f; v->amp = 0.0f; v->a1 = -1.0f; }
        v->gli = g > 0.0f && c->last > 0.0f && (c->glide > 0.0f || t->mono < 1.5f);          /* a legato tone glides only from a note still held */
        v->pit = v->gli ? c->last : (float)note;
        v->on = 1; v->drum = 0; v->ch = (uint8_t)ch; v->p = (uint8_t)p; v->w = (uint8_t)w; v->vel = (float)vel * (1.0f / 127.0f); v->pk = 1.0f; v->rp = rp;
        v->ae.y = v->fe.y = 0.0f; v->ae.st = v->fe.st = ST_A; v->lage = 0.0f; v->lph = (float)(vage * 37u & 63u) * (1.0f / 64.0f);
        v->lv = 255;
        if (w >= NCYC) {
            const rom_t *const *z = ROM[w - NCYC], *m;
            float at = (float)note + c->semi + t->semi[p];
            for (i = 1; i < NZONE && z[1] && at > 0.5f * (z[0]->root + z[1]->root); i++) z++;
            m = *z; v->rom = m; v->lr = (float)m->rate * (1048576.0f / SR) * fm_exp2f(-m->root * (1.0f / 12.0f)); v->fq = 0;
            if (m->ne) state(v, &m->e[(vage * 5u + p * 3u) % m->ne]); else { v->di = 0; v->y[0] = v->y[1] = v->y[2] = v->y[3] = 0.0f; v->ix = m->ix; }
            PLAT_FAR(around)(v, v->h, 4u); if (!m->ne) v->h[0] = 0.0f;
        } else v->rom = 0;
    }
    c->last = (float)note;
}
static void let(vo_t *v) { v->held = 0; v->ae.st = v->fe.st = ST_R; }
void vc_off(uint32_t ch, uint32_t note) { uint32_t i; for (i = 0; i < NV; i++) if (V[i].on && !V[i].drum && V[i].ch == ch && V[i].held && V[i].note == note) let(&V[i]); }
void vc_quiet(uint32_t ch) { uint32_t i; for (i = 0; i < NV; i++) if (V[i].on && !V[i].drum && V[i].held && (ch == 255u || V[i].ch == ch)) let(&V[i]); }
uint32_t vc_voices(void) { uint32_t i, n = 0; for (i = 0; i < NV; i++) n += V[i].on; return n; }
uint32_t vc_level(void) { uint32_t i, n = 0; for (i = 0; i < NV; i++) if (V[i].on && V[i].pk > 0.03f) n |= 1u << V[i].ch; return n; }
/* ------------------------------------------------------------------ a tick --- */
#define TURN _Pragma("clang loop unroll_count(4)")                  /* a loop's branch costs five cycles, an addition one */
AI float eg(eg_t *e, const float *g, float s)            /* a straight rise, falls that slow down, as a Roland's */
{
    if (e->st == ST_A) { e->y += g[0]; if (e->y >= 1.0f) { e->y = 1.0f; e->st = ST_D; } }
    else if (e->st == ST_D) e->y += (s - e->y) * g[1];
    else e->y += (-0.0004f - e->y) * g[2];
    return e->y;
}
AI void run(vo_t *v, float *L, float *R, float *A, float *B)
{
    const ch_t *c = &C[v->ch];
    float x[CT], amp, da, g1, g2, gv, gc;
    uint32_t i;
    if (v->drum) {
        float b[CT * 8u + 4u], a = v->amp * v->vel, d = v->da;
        uint32_t p = v->fq, inc = v->iq, w = (p + inc * CT) >> 20;
        if (v->wait) { v->wait--; return; }
        for (i = 0; i < 4u; i++) b[i] = v->h[i];
        pull(v, b + 4, w);
        TURN
        for (i = 0; i < CT; i++, p += inc) {
            const float *h = b + (p >> 20);
            float u = (float)(p & 0xFFFFFu) * (1.0f / 1048576.0f), h0 = h[0], h1 = h[1], h2 = h[2], h3 = h[3], d1 = h2 - h1, c1 = 0.5f * (h2 - h0), c3 = 0.5f * (h3 - h0) - 1.5f * d1, c2 = d1 - c1 - c3;
            x[i] = (((c3 * u + c2) * u + c1) * u + h1) * a;
            a *= d;
        }
        for (i = 0; i < 4u; i++) v->h[i] = b[w + i];
        v->fq = p & 0xFFFFFu; d *= d; d *= d; d *= d; d *= d; d *= d; a = v->amp * d;                    /* thirty-two samples' fall */
        if (v->dk < 1.0f) { float z = v->dz, c = v->dk; TURN
            for (i = 0; i < CT; i++) { z += (x[i] - z) * c; x[i] = z; } v->dz = z; }
        v->amp = a;
        if (v->di > v->dn + 4u || a < 0.0002f) v->on = 0;
        pan_(v, v->rp + c->pan);
        g1 = v->gl * c->lev; g2 = v->gr * c->lev; if (v->side) { g1 = c->lev; g2 = -g1; }
        gv = v->side ? 0.0f : v->gv * c->lev * c->rev * (1.0f + 0.5f * c->rev); gc = c->lev * c->cho * 0.6f;
    } else {
        const tone_t *t = &c->t;
        uint32_t p = v->p, w = v->w;
        float lfo, e, f, pit, a, k, g, A1, A2, A3, d1, d2, d3, s1 = v->l1, s2 = v->l2, s3 = v->l3, s4 = v->l4, lev;
        /* the LFO: a triangle, coming in after its delay */
        v->lph += t->lrate * ((float)CT / SR); if (v->lph >= 1.0f) v->lph -= 1.0f;
        lfo = v->lph < 0.5f ? 4.0f * v->lph - 1.0f : 3.0f - 4.0f * v->lph;
        if (v->lage < t->ldel) lfo *= v->lage / t->ldel;
        v->lage += (float)CT / SR; 
        if (v->gli) { float h = c->glide > 0.0f ? c->glide : t->porta; if (h > 0.0f) v->pit += (v->tgt - v->pit) * (1.0f - fm_exp2f(-6.0f * ((float)CT / SR) / h)); else v->pit = v->tgt; } else v->pit = v->tgt;
        pit = v->pit + c->semi + c->bend + t->semi[p] + t->cent[p] * 0.01f + lfo * t->lpit + c->lfo * c->lpit;
        a = eg(&v->ae, c->ga, t->as);
        e = eg(&v->fe, c->gf, t->fs);
        a = a > 0.0f ? a * a * (0.35f + 0.65f * a) : 0.0f;                       /* falls as decibels, near enough */
        lev = t->lev[p] * (1.0f - t->vamp + t->vamp * v->vel * v->vel) * (1.0f + t->lamp * 0.5f * (lfo - 1.0f)) * (1.0f + c->lamp * 0.5f * (c->lfo - 1.0f));
        if (v->rom) {                    /* a sampled wave */
            float b[CT * 8u + 4u], inc = v->lr * fm_exp2f(pit * (1.0f / 12.0f));
            uint32_t q = v->fq, iq = (uint32_t)(inc > 8.2e6f ? 8.2e6f : inc), n = (q + iq * CT) >> 20;
            for (i = 0; i < 4u; i++) b[i] = v->h[i];
            around(v, b + 4, n);
            TURN
        for (i = 0; i < CT; i++, q += iq) {
                const float *h = b + (q >> 20);
                float u = (float)(q & 0xFFFFFu) * (1.0f / 1048576.0f), h0 = h[0], h1 = h[1], h2 = h[2], h3 = h[3], d1 = h2 - h1, c1 = 0.5f * (h2 - h0), c3 = 0.5f * (h3 - h0) - 1.5f * d1, c2 = d1 - c1 - c3;
                x[i] = ((c3 * u + c2) * u + c1) * u + h1;
            }
            for (i = 0; i < 4u; i++) v->h[i] = b[n + i];
            v->fq = q & 0xFFFFFu;
        } else {                         /* a cycle */
            float d = 440.0f / SR * fm_exp2f((pit - 69.0f) * (1.0f / 12.0f)), ph = v->ph, nf;
            const int16_t *q;
            uint32_t m;
            if (d > 0.4f) d = 0.4f;
            { int l = (int)((pit - 24.0f) * 0.25f + 0.5f); l = l < 0 ? 0 : l > 24 ? 24 : l; if (l != v->lv) { v->lv = (uint8_t)l; v->tab = CYC[w][l]; v->tn = CYC_N[w][l]; } }
            q = v->tab; m = v->tn; nf = (float)m;
            TURN
        for (i = 0; i < CT; i++) {
                float z = ph * nf;
                uint32_t j = (uint32_t)z;
                float u = z - (float)j, h0 = q[j], h1 = q[j + 1u], h2 = q[j + 2u], h3 = q[j + 3u], d1 = h2 - h1, c1 = 0.5f * (h2 - h0), c3 = 0.5f * (h3 - h0) - 1.5f * d1, c2 = d1 - c1 - c3;
                x[i] = (((c3 * u + c2) * u + c1) * u + h1) * (1.0f / 32768.0f);
                ph += d; if (ph >= 1.0f) ph -= 1.0f;
            }
            v->ph = ph;
        }
        /* the filter */
        f = t->cut + c->cut + t->key * (pit - 60.0f) * (1.0f / 12.0f) + t->fenv * e + t->lcut * lfo + c->lcut * c->lfo + t->vcut * (v->vel - 0.7f);
        f = 16.0f * fm_exp2f(fm_clampf(f, 0.0f, 10.25f));
        k = fm_clampf(t->res + c->res, 0.0f, 1.0f);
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
        TURN
        for (i = 0; i < CT; i++) {
            float y3, y1, y2;
            A1 += d1; A2 += d2; A3 += d3;
            y3 = x[i] - s2; y1 = A1 * s1 + A2 * y3; y2 = s2 + A2 * s1 + A3 * y3; s1 = 2.0f * y1 - s1; s2 = 2.0f * y2 - s2; x[i] = y2;
        }
        if (t->slope > 0.5f) {           /* two more, that do not ring */
            float D = 1.0f / (1.0f + g * (g + 1.55f)), b2 = g * D, b3 = g * b2;
            TURN
            for (i = 0; i < CT; i++) { float y3 = x[i] - s4, y1 = D * s3 + b2 * y3, y2 = s4 + b2 * s3 + b3 * y3; s3 = 2.0f * y1 - s3; s4 = 2.0f * y2 - s4; x[i] = y2; }
        }
        v->a1 = A1; v->a2 = A2; v->a3 = A3; v->l1 = s1; v->l2 = s2; v->l3 = s3; v->l4 = s4;
        amp = v->amp; lev *= a; da = (lev - amp) * (1.0f / CT);
        TURN
        for (i = 0; i < CT; i++) { amp += da; x[i] *= amp; }
        v->amp = lev;
        if (v->ae.st == ST_R && v->ae.y < 0.003f) v->on = 0;
        pan_(v, t->pan[p] + c->pan + v->rp);
        gv = c->lev * t->lev_; g1 = v->gl * gv; g2 = v->gr * gv; gc = gv * c->cho; gv *= c->rev;
    }
    if (v->click != 0.0f) { float c = v->click; for (i = 0; i < CT; i++) { x[i] += c; c *= 0.93f; } v->click = c > 1e-4f || c < -1e-4f ? c : 0.0f; }
    v->last = x[CT - 1u]; { float z = fm_fabsf(x[0]) + fm_fabsf(x[CT / 2u]); v->pk += ((v->drum ? z : v->amp) - v->pk) * (z > v->pk ? 0.5f : 0.01f); }
    TURN
        for (i = 0; i < CT; i++) { float y = x[i]; L[i] += y * g1; R[i] += y * g2; A[i] += y * gv; B[i] += y * gc; }
}

/* ---------------------------------------------------------------- the way out --- */
PLAT_RAM_CODE static void job(uint32_t c)              /* a core takes every second voice */
{
    uint32_t i, j;
    float *q = bus[c][0];
    TURN
    for (i = 0; i < 4u * CT; i++) q[i] = 0.0f;
    for (j = c; j < NV; j += 2u) if (V[j].on) run(&V[j], bus[c][0], bus[c][1], bus[c][2], bus[c][3]);
}
static void lfos(void)                   /* a channel's own LFO, the same for all its notes */
{
    uint32_t i;
    for (i = 0; i < NCH; i++) {
        ch_t *c = &C[i];
        float p;
        if (c->drum || c->lpit + c->lcut + c->lamp <= 0.0f) { c->lfo = 0.0f; continue; }
        c->lph += c->lrate * ((float)CT / SR);
        if (c->lph >= 1.0f) { c->lph -= 1.0f; seed = seed * 1664525u + 1013904223u; c->sh = (float)(int32_t)seed * (1.0f / 2147483648.0f); }
        p = c->lph;
        switch (c->q[PT_LWAVE]) {
        case 1: c->lfo = fm_sin_turns(p); break;
        case 2: c->lfo = 1.0f - 2.0f * p; break;
        case 3: c->lfo = p < 0.5f ? 1.0f : -1.0f; break;
        case 4: c->lfo = fm_clampf(2.2f * (p < 0.5f ? 4.0f * p - 1.0f : 3.0f - 4.0f * p), -1.0f, 1.0f); break;
        case 5: c->lfo = c->sh; break;
        default: c->lfo = p < 0.5f ? 4.0f * p - 1.0f : 3.0f - 4.0f * p; break;
        }
    }
}
void vc_render(float *l, float *r, uint32_t n)           /* n: thirty-twos */
{
    while (n >= CT) {
        uint32_t i;
        float A[CT], B[CT];
        lfos();
        if (n8_cpu2_run && n8_cpu2_run(job, 1u)) { PLAT_FAR(job)(0u); if (n8_cpu2_wait && n8_cpu2_wait() != 0) PLAT_FAR(job)(1u); }
        else { PLAT_FAR(job)(0u); PLAT_FAR(job)(1u); }
        for (i = 0; i < CT; i++) { l[i] = bus[0][0][i] + bus[1][0][i]; r[i] = bus[0][1][i] + bus[1][1][i]; A[i] = bus[0][2][i] + bus[1][2][i]; B[i] = bus[0][3][i] + bus[1][3][i]; }
        PLAT_FAR(fx_run)(A, B, l, r, CT);
        for (i = 0; i < CT; i++) {       /* the boost: what lies under 95 Hz again. No ceiling here: the limiter on the way out has the peaks (out.h) */
            float x = l[i] - dcL, y = r[i] - dcR;
            dcL += x * 0.00057f; dcR += y * 0.00057f;                 /* no offset (4 Hz): it took room, and ticked at a stop */
            bL += (x - bL) * 0.0135f; bR += (y - bR) * 0.0135f;
            l[i] = (x + bL * bg) * 0.62f; r[i] = (y + bR * bg) * 0.62f;
        }
        if (!vc_dry) warm_run(&warm, l, r, CT, 2.75f);
        if (loud != 1.0f || loud_to != 1.0f) {                                          /* from one pattern's loudness to the next in thirty milliseconds */
            loud += (loud_to - loud) * 0.024f; if (fm_fabsf(loud - loud_to) < 0.0005f) loud = loud_to;
            for (i = 0; i < CT; i++) { l[i] *= loud; r[i] *= loud; }
        }
        l += CT; r += CT; n -= CT;
    }
}
