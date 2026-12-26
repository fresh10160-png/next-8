/* SPDX-License-Identifier: MPL-2.0 */
/* The sequencer (seq.h). It lives in the audio's time: sq_run counts samples, plays what is due, lets go of what has ended.
 * The main loop edits the pattern and calls sq_index; the index it swaps in is the only thing the two share. */
#include "str.h"
#include "seq.h"
#include "tones0.h"
#include "voice.h"
#include "grooves.h"
#define SRF 44100.0f
pat_t sq_pat;
volatile uint8_t sq_mute, sq_rmute, sq_rec, sq_erase, sq_dirty, sq_stale, sq_turn;     /* dirty, stale: only ever set to 1 here, to 0 in the main loop */
volatile int8_t sq_trans;
int (*sq_next)(pat_t *);
const uint8_t QRES[7] = {96, 64, 48, 32, 24, 16, 12};
#define P sq_pat

/* ------------------------------------------------------- what plays when --- */
static uint16_t ix_at[2][NEV], ix_ev[2][NEV], ix_n[2];
static volatile uint8_t ix;                                      /* the index in use */
static uint32_t fresh[NEV / 32u], stale[NEV / 32u];              /* just recorded: heard already, not again before the pattern comes round */
#define BIT(b, i) ((b)[(i) >> 5] >> ((i) & 31u) & 1u)

uint32_t sq_qtime(uint32_t t, uint32_t *vel, const pat_t *p)
{
    int32_t near, x = (int32_t)t, k = p->qz[QP_TIME];
    switch (p->qz[QP_TYPE]) {
    case QZ_GRID: {
        int32_t r = QRES[p->qz[QP_RES] % 7u];
        near = (x + r / 2) / r * r;
        x += (near - x) * k / 100;
        break; }
    case QZ_GROOVE: {
        const uint8_t *g = GROOVE[p->qz[QP_TMPL] % NGROOVE];
        uint32_t s = (t + 12u) / 24u, a = s & 15u, v;
        int32_t d = (int32_t)(g[a >> 1] >> (a & 1u) * 4u & 15u);
        near = (int32_t)s * 24 + (d > 7 ? d - 16 : d) * 2;
        x += (near - x) * k / 100;
        if (vel) { v = g[8u + (a >> 1)] >> (a & 1u) * 4u & 15u; v = *vel * (100u + (v * 10u) * p->qz[QP_VEL] / 100u - p->qz[QP_VEL]) / 100u; *vel = v > 127u ? 127u : v ? v : 1u; }
        break; }
    case QZ_SHUFFLE: {                                           /* the second of each pair late, what is between them moved along */
        int32_t u = p->qz[QP_RES] & 1u ? 24 : 48, two = 2 * u, off = two * (50 + k * 40 / 100) / 100, i = x / two, y = x % two;
        x = i * two + (y < u ? y * off / u : off + (y - u) * (two - off) / u);
        break; }
    default: break;
    }
    return x < 0 ? 0u : (uint32_t)x;
}
void sq_index(void)
{
    uint8_t n = ix ^ 1u;
    uint16_t *at = ix_at[n], *ev = ix_ev[n];
    uint32_t i, m = 0, len = pat_ticks(&P);
    for (i = 0; i < NEV; i++) {
        uint32_t e = P.ev[i], t;
        if (e == EV_FREE || (t = EV_T(e)) >= len) continue;
        if (!EV_KIND(e) && !(P.qz[QP_MASK] >> EV_P(e) & 1u)) t = sq_qtime(t, 0, &P);
        if (t >= len) t -= len;
        at[m] = (uint16_t)(t << 1 | !EV_KIND(e)); ev[m++] = (uint16_t)i;                                   /* a knob before a note */
    }
    for (uint32_t gap = m / 2u; gap; gap = gap == 2u ? 1u : gap * 5u / 11u)
        for (i = gap; i < m; i++) {
            uint16_t a = at[i], b = ev[i];
            uint32_t j = i;
            for (; j >= gap && at[j - gap] > a; j -= gap) { at[j] = at[j - gap]; ev[j] = ev[j - gap]; }
            at[j] = a; ev[j] = b;
        }
    ix_n[n] = (uint16_t)m;
    ix = n;
}

/* ------------------------------------------------------------ what sounds --- */
#define NACT 64u
static struct { uint8_t ch, key; uint16_t left; } act[NACT];     /* notes with an end coming */
static uint8_t live[NPART][NPT], moved[NPART];                   /* a part as it sounds, recorded knobs counted in */
static void vc_live(uint32_t p) { vc_part(p, live[p]); }
static void part_all(void) { uint32_t p; for (p = 0; p < NPART; p++) { memcpy(live[p], P.part[p], NPT); moved[p] = 0; vc_live(p); } vc_loud(P.loud); }
static void note_end(uint32_t i) { vc_off(act[i].ch, act[i].key); act[i].left = 0; }
static void note_start(uint32_t ch, uint32_t key, uint32_t vel, uint32_t ticks)
{
    uint32_t i, best = 0;
    for (i = 0; i < NACT; i++) if (act[i].left && act[i].ch == ch && act[i].key == key) note_end(i);
    for (i = 0; i < NACT; i++) { if (!act[i].left) { best = i; break; } if (act[i].left < act[best].left) best = i; }
    if (act[best].left) note_end(best);
    act[best].ch = (uint8_t)ch; act[best].key = (uint8_t)key; act[best].left = (uint16_t)ticks;
    vc_on(ch, key, vel);
}
static void ends_all(void) { uint32_t i; for (i = 0; i < NACT; i++) if (act[i].left) note_end(i); }
uint32_t dr_group(uint32_t k)                                    /* by the keys of tools/kits.py */
{
    static const uint8_t G[88 - 35] = {DG_BD, DG_BD, DG_SD, DG_SD, DG_CLP, DG_SD, DG_TOM, DG_HH, DG_TOM, DG_HH, DG_TOM, DG_HH, DG_TOM, DG_TOM, DG_CYM, DG_TOM, DG_CYM, DG_CYM, DG_CYM, DG_TOM, DG_CYM, DG_TOM, DG_CYM, DG_TOM, DG_CYM,
                                       DG_TOM, DG_TOM, DG_TOM, DG_TOM, DG_TOM, DG_TOM, DG_TOM, DG_TOM, DG_TOM, DG_TOM, DG_TOM, DG_TOM, DG_TOM, DG_TOM, DG_TOM, DG_TOM, DG_OTH, DG_OTH, DG_HIT, DG_HIT, DG_TOM, DG_TOM, DG_OTH, DG_OTH, DG_HIT, DG_HIT, DG_HIT, DG_HIT};
    return k < 24u ? DG_OTH : k < 29u ? DG_BD : k < 35u ? DG_SD : k < 88u ? G[k - 35u] : DG_OTH;
}
static uint32_t shifted(uint32_t p, uint32_t k) { int32_t n = (int32_t)k + (p ? sq_trans : 0); return n < 0 ? 0u : n > 127 ? 127u : (uint32_t)n; }

/* -------------------------------------------------------------- transport --- */
static volatile uint8_t on, ext, first;                          /* first: the first tick comes at once */
static volatile int32_t count;
static uint32_t tick, cur;
static uint8_t cur_ix;
static float acc;
static volatile uint32_t ext_due;
static float ext_len; static uint32_t ext_ago;
volatile uint8_t sq_click;                                        /* 2 a bar, 1 a beat: the app makes the sound */
static void seek(void) { uint32_t i; cur_ix = ix; for (i = 0; i < ix_n[cur_ix] && ix_at[cur_ix][i] >> 1 < tick; i++) { } cur = i; }
int sq_playing(void) { return on; }
uint32_t sq_tick(void) { return tick; }
int32_t sq_count(void) { return count; }
int sq_ext(void) { return ext; }
void sq_locate(uint32_t t) { tick = t < pat_ticks(&P) ? t : 0u; seek(); }
void sq_count_in(uint32_t meas) { count = (int32_t)(meas * P.beat * PPQ); }
static struct { uint8_t part, prm, val, on; uint32_t t, last; } kr;                                     /* the knob being recorded */
static struct { uint8_t key, part; uint16_t slot; uint32_t at; } hr[8];                                 /* keys held while recording */
void sq_play(int go)
{
    if (go) { tick = 0; acc = 0; ext_due = 0; memset(fresh, 0, sizeof fresh); memset(stale, 0, sizeof stale); part_all(); sq_turn = 0; seek(); first = 1; on = 1; }
    else { on = 0; count = 0; ends_all(); vc_quiet(255); part_all(); kr.on = 0; memset(hr, 0, sizeof hr); }
}

/* --------------------------------------------------------------- phrases --- */
typedef struct { uint16_t at; uint8_t kv, k, v, g; } phev_t;      /* kv: 1 a knob */
typedef struct { uint16_t n, len; uint8_t part, q[NPT]; phev_t e[PHMAX]; } phr_t;
static phr_t ph[NPAD] __attribute__((section(".pool")));
static struct { uint8_t pad, on; uint16_t pos, cur, wait; } pv[NRPS];
void sq_rps_load(uint32_t pad, const pat_t *s, uint32_t part)
{
    phr_t *h = &ph[pad & 15u];
    uint32_t i, n = 0, len;
    sq_rps(pad, 0);
    h->n = 0; h->len = 0;
    if (!s) return;
    len = pat_ticks(s);
    h->part = (uint8_t)part; memcpy(h->q, s->part[part], NPT);
    for (i = 0; i < NEV && n < PHMAX; i++) {
        uint32_t e = s->ev[i], t, v, j;
        if (e == EV_FREE || EV_P(e) != part || (t = EV_T(e)) >= len) continue;
        v = EV_V(e);
        if (!EV_KIND(e) && !(s->qz[QP_MASK] >> part & 1u)) t = sq_qtime(t, &v, s);
        if (t >= len) t -= len;
        for (j = n++; j && h->e[j - 1u].at > t; j--) h->e[j] = h->e[j - 1u];
        h->e[j].at = (uint16_t)t; h->e[j].kv = (uint8_t)EV_KIND(e); h->e[j].k = (uint8_t)EV_K(e); h->e[j].v = (uint8_t)v; h->e[j].g = s->gate[i];
    }
    h->n = (uint16_t)n; h->len = (uint16_t)len;
}
uint32_t sq_rps_on(void) { uint32_t i, b = 0; for (i = 0; i < NRPS; i++) if (pv[i].on) b |= 1u << pv[i].pad; return b; }
void sq_rps(uint32_t pad, int go)
{
    uint32_t i, f = NRPS;
    for (i = 0; i < NRPS; i++) { if (pv[i].on && pv[i].pad == pad) { pv[i].on = 0; vc_quiet(NPART + i); } if (!pv[i].on && f == NRPS) f = i; }
    if (!go || f == NRPS || !ph[pad].n) return;
    pv[f].pad = (uint8_t)pad; pv[f].cur = 0; pv[f].pos = 0; pv[f].wait = 0;
    if (on) { uint32_t late = tick % 24u; if (late > 8u) pv[f].wait = (uint16_t)(24u - late); else pv[f].pos = (uint16_t)late; }      /* in time: a little late counts as on it */
    vc_drums(NPART + f, ph[pad].part == 0); vc_part(NPART + f, ph[pad].q);
    pv[f].on = 1;
}
static void phrases(void)
{
    uint32_t i;
    for (i = 0; i < NRPS; i++) if (pv[i].on) {
        const phr_t *h = &ph[pv[i].pad];
        if (pv[i].wait) { pv[i].wait--; continue; }
        for (; pv[i].cur < h->n && h->e[pv[i].cur].at <= pv[i].pos; pv[i].cur++) {
            const phev_t *e = &h->e[pv[i].cur];
            if (e->kv) vc_prm(NPART + i, e->k, e->v);
            else note_start(NPART + i, shifted(h->part, e->k), e->v, gate_ticks(e->g));
        }
        if (++pv[i].pos >= h->len) { pv[i].pos = 0; pv[i].cur = 0; }
    }
}

/* ----------------------------------------------------------- arpeggiator --- */
/* a style: the length of a step in ticks, how many, the steps. A step: what sounds in the low four bits (1..6 the held notes from the
 * lowest, 7 the lowest, 8 the highest, 9 all, 10 all but the lowest, 11 on up, 12 up and down, 13 any, 14 on down, 15 all and an octave up);
 * then 16 an accent, 32 and 64 the gate (40, 80, 100, 160 %), 128 an octave up; 0 a rest */
typedef struct { uint8_t t, n, s[16]; } style_t;
#define A 16
#define N 32
#define F 64
#define T 96
#define O 128
static const style_t STY[NSTYLE] = {
    {96, 1, {11 | A | N}}, {64, 3, {11 | A | N, 11 | N, 11 | N}}, {48, 2, {11 | A | N, 11 | N}}, {32, 3, {11 | A | N, 11 | N, 11 | N}}, {24, 4, {11 | A | N, 11 | N, 11 | N, 11 | N}}, {12, 4, {11 | A | N, 11 | N, 11 | N, 11 | N}},
    {48, 2, {12 | A | T, 12 | T}}, {12, 8, {11 | A | T, 11 | T, 11 | T, 11 | T, 11 | T, 11 | T, 11 | T, 11 | T}},
    {24, 16, {7 | A, 7 | O, 7, 8 | A, 7, 7 | O | A, 7, 8, 7 | A, 7, 7 | O, 8 | A, 7, 8 | O, 7 | A, 8}}, {24, 16, {7 | A | N, 0, 2, 7, 3 | A, 0, 2 | O, 7, 7 | A | N, 7, 0, 3 | A, 2, 7 | O | A, 0, 3}},
    {24, 16, {11 | A, 7, 11, 11 | A, 7, 11, 11 | A, 7, 11, 11 | A, 7, 11, 11 | A, 7, 11 | A, 7 | O}}, {24, 8, {11 | A | N, 11, 0, 11, 0, 0, 0, 0}},
    {24, 16, {7 | A | N, 7, 7 | O, 7, 0, 7 | A, 7 | O, 0, 7 | A | N, 7, 7 | O, 7, 7 | A, 0, 7 | O | A, 7}}, {24, 16, {7 | A, 0, 7 | O | A, 0, 7, 7, 0, 7 | O | A, 7 | A, 0, 7 | O | A, 7, 0, 7, 7 | O | A, 0}},
    {24, 16, {7 | N, 0, 0, 7 | O | A, 0, 7, 0, 0, 7 | N, 0, 7 | O | A, 0, 0, 7, 0, 7 | O}}, {96, 4, {7 | A | F, 2 | F, 3 | F, 2 | O | F}},
    {24, 16, {9 | A | N, 0, 9, 9, 0, 9 | A, 0, 9, 9 | A | N, 0, 9, 9, 0, 9 | A, 9, 0}}, {48, 8, {9 | A | N, 10, 9 | N, 10 | A, 0, 10, 9 | N, 10}}, {24, 16, {0, 9, 9 | A, 9, 0, 9, 9 | A, 0, 9, 9, 9 | A, 9, 0, 9 | A, 0, 9}},
    {24, 16, {9 | A | F, 0, 0, 9 | A, 0, 0, 9 | N, 0, 0, 0, 9 | A, 0, 9 | N, 0, 0, 0}}, {32, 12, {9 | A | N, 0, 9, 9 | A | N, 0, 9, 9 | A | N, 9, 9, 9 | A | N, 0, 9}},
    {24, 16, {7 | A | N, 8 | N, 3 | N, 8 | N, 2 | A | N, 8 | N, 3 | N, 2 | N, 7 | A | N, 8 | N, 3 | N, 8 | N, 2 | A | N, 3 | N, 8 | N, 3 | N}}, {48, 8, {9 | A | F, 9 | N, 10, 9 | N, 9 | A | F, 10, 9 | N, 10}},
    {48, 8, {7 | A | N, 10 | N, 7 | N, 10 | A | N, 7 | N, 10 | N, 7 | A | N, 10 | N}}, {24, 16, {7 | A, 10, 0, 10 | A, 7, 10, 10 | A, 0, 7 | A, 0, 10, 10 | A, 7, 10 | A, 0, 10}},
    {96, 3, {7 | A | N, 10 | N, 10 | N}}, {32, 9, {7 | A | N, 0, 0, 10 | N, 0, 10, 10 | A | N, 0, 0}}, {48, 8, {0, 10 | A, 0, 10 | A, 0, 10 | A, 0, 10 | A}},
    {24, 16, {1 | A, 3, 2 | A, 3, 1, 4 | A, 2, 1 | A, 3, 1, 4 | A, 2, 1 | A, 3, 2 | A, 4}}, {12, 16, {11 | A | T, 11 | T, 11 | T, 11 | T, 11 | T, 11 | T, 11 | T, 11 | T, 11 | A | T, 11 | T, 11 | T, 11 | T, 11 | T, 11 | T, 11 | T, 11 | T}},
    {24, 16, {7 | A, 7 | A, 0, 8, 2, 0, 8 | A, 0, 7 | A, 0, 3, 2, 7 | A, 0, 8, 8}}, {12, 16, {7 | A, 0, 0, 0, 0, 0, 7, 0, 0, 0, 7, 0, 7, 7, 7, 7}}, {24, 4, {13 | A | N, 13 | N, 13, 13 | N}}, {24, 4, {11 | A | N, 11 | N | O, 14 | N, 11 | N}},
};
#undef A
#undef N
#undef F
#undef T
#undef O
static volatile uint8_t hk[16], hv[16], hn;                      /* the keys it has, from the lowest */
static uint8_t arp_i;
static uint32_t arp_up, rnd = 1;
static void arp_hold(uint32_t k, uint32_t v, int down)
{
    uint32_t i, j;
    for (i = 0; i < hn && hk[i] < k; i++) { }
    if (i < hn && hk[i] == k) { if (!down) { for (j = i; j + 1u < hn; j++) { hk[j] = hk[j + 1u]; hv[j] = hv[j + 1u]; } hn--; } return; }
    if (!down || hn >= 16u) return;
    if (!hn) { arp_up = 0; arp_i = 0; }
    for (j = hn; j > i; j--) { hk[j] = hk[j - 1u]; hv[j] = hv[j - 1u]; }
    hk[i] = (uint8_t)k; hv[i] = (uint8_t)v; hn++;
}
void sq_arp_drop(void) { hn = 0; }
static int rec_note(uint32_t part, uint32_t key, uint32_t vel, uint32_t gate);
static void arp_play(int32_t key, uint32_t vel, uint32_t gate)
{
    uint32_t p = P.arp[AP_PART] & 7u;
    if (key < 0 || key > 127) return;
    note_start(p, p ? shifted(p, (uint32_t)key) : (uint32_t)key, vel, gate);
    if (sq_rec && on && !count) rec_note(p, (uint32_t)key, vel, gate);
}
static void arp_tick(uint32_t t)
{
    const style_t *y = &STY[P.arp[AP_STYLE] % NSTYLE];
    static const uint8_t GT[4] = {40, 80, 100, 160};
    uint32_t back, s, hot = 0, n = hn, c, i, v, gate, m;
    int32_t oct = (int32_t)P.arp[AP_OCT] - 64, k;
    if (!n || !P.arp[AP_ON]) return;
    for (back = 0; back <= 20u && !hot; back++) {                /* a step that play quantize brings to now */
        uint32_t t0 = t - back, q;
        if (t < back || t0 % y->t) continue;
        q = P.qz[QP_MASK] >> (P.arp[AP_PART] & 7u) & 1u ? t0 : sq_qtime(t0, 0, &P);
        if (q < t0) q = t0;
        hot = q == t;
    }
    if (!hot) return;
    s = y->s[arp_i % y->n]; arp_i = (uint8_t)((arp_i + 1u) % y->n);
    if (!s) return;
    m = n * (uint32_t)((oct < 0 ? -oct : oct) + 1);
    gate = y->t * GT[s >> 5 & 3u] / 100u; if (!gate) gate = 1;
    c = s & 15u;
#define KEY(i_) ((int32_t)hk[(i_) % n] + 12 * (oct < 0 ? -(int32_t)((i_) / n) : (int32_t)((i_) / n)) + (s & 128u ? 12 : 0))
#define VEL(i_) (v = hv[(i_) % n], s & 16u ? v : v - v * P.arp[AP_ACC] / 160u ? v - v * P.arp[AP_ACC] / 160u : 1u)
    if (c == 9u || c == 10u || c == 15u) { for (i = c == 10u && n > 1u; i < n; i++) arp_play(KEY(i) + (c == 15u ? 12 : 0), VEL(i), gate); return; }
    if (c == 11u) i = arp_up++ % m;
    else if (c == 14u) i = m - 1u - arp_up++ % m;
    else if (c == 12u) { uint32_t w = m > 1u ? 2u * m - 2u : 1u; i = arp_up++ % w; if (i >= m) i = w - i; }
    else if (c == 13u) { rnd = rnd * 1664525u + 1013904223u; i = (rnd >> 16) % m; }
    else i = c == 7u ? 0u : c == 8u ? n - 1u : (c - 1u) % m;
    k = KEY(i);
    arp_play(k, VEL(i), gate);
}

/* ------------------------------------------------------------- recording --- */
uint32_t sq_free(void) { uint32_t i, n = 0; for (i = 0; i < NEV; i++) n += P.ev[i] == EV_FREE; return n; }
int sq_put(uint32_t t, uint32_t p, uint32_t kind, uint32_t k, uint32_t v, uint32_t gate)
{
    uint32_t i;
    for (i = 0; i < NEV; i++) if (P.ev[i] == EV_FREE) { P.gate[i] = (uint8_t)gate; P.ev[i] = EV(t, p, kind, k & 127u, v & 127u); sq_dirty = sq_stale = 1; return (int)i; }
    return -1;
}
int sq_find(uint32_t t0, uint32_t t1, uint32_t p, int key)
{
    uint32_t i;
    for (i = 0; i < NEV; i++) { uint32_t e = P.ev[i]; if (e != EV_FREE && !EV_KIND(e) && EV_P(e) == p && EV_T(e) >= t0 && EV_T(e) < t1 && (key < 0 || EV_K(e) == (uint32_t)key)) return (int)i; }
    return -1;
}
static int rec_note(uint32_t p, uint32_t key, uint32_t vel, uint32_t gate)
{
    uint32_t t = acc > 0.5f * SRF * 600.0f / ((float)P.bpm10 * 96.0f) ? tick + 1u : tick;
    int s;
    if (t >= pat_ticks(&P)) t = 0;
    if ((s = sq_find(t, t + 1u, p, (int)key)) >= 0) P.ev[s] = EV_FREE;
    s = sq_put(t, p, 0, key, vel, gate_of(gate));
    if (s >= 0) fresh[s >> 5] |= 1u << (s & 31);
    return s;
}
void sq_note(uint32_t p, uint32_t key, uint32_t vel, int down)
{
    uint32_t i;
    p &= 7u;
    if (P.arp[AP_ON] && p == (P.arp[AP_PART] & 7u)) { if (down || !P.arp[AP_HOLD]) arp_hold(key, vel, down); return; }
    if (down) {
        vc_on(p, shifted(p, key), vel);
        if (sq_rec && on && !count) {
            int s = rec_note(p, key, vel, 24);
            for (i = 0; i < 8u && s >= 0; i++) if (!hr[i].at) { hr[i].key = (uint8_t)key; hr[i].part = (uint8_t)p; hr[i].slot = (uint16_t)s; hr[i].at = 1; break; }
        }
    } else {
        vc_off(p, shifted(p, key));
        for (i = 0; i < 8u; i++) if (hr[i].at && hr[i].key == key && hr[i].part == p) { if (P.ev[hr[i].slot] != EV_FREE && p) P.gate[hr[i].slot] = (uint8_t)gate_of(hr[i].at); hr[i].at = 0; sq_dirty = 1; }
    }
}
uint32_t sq_live(uint32_t p, uint32_t prm) { return live[p & 7u][prm]; }
void sq_fx(uint32_t prm, uint32_t v) { P.fx[prm % NFP] = (uint8_t)v; vc_fx(P.fx, P.bpm10); sq_dirty = 1; }
void sq_knob(uint32_t p, uint32_t prm, uint32_t v)
{
    p &= 7u; prm %= NPT;
    live[p][prm] = (uint8_t)v; vc_prm(p, prm, v);
    if (sq_rec && on && !count && prm != PT_TONE && prm != PT_TONEH) { if (!kr.on || kr.part != p || kr.prm != prm) kr.last = 0xFFFFFF00u; kr.part = (uint8_t)p; kr.prm = (uint8_t)prm; kr.val = (uint8_t)v; kr.t = 0; moved[p] = 1; kr.on = 1; }
    else { P.part[p][prm] = (uint8_t)v; sq_dirty = 1; }
}
static void rec_tick(void)                                       /* a knob being moved takes the place of what was there; a drum rubbed out while ERASE is held */
{
    uint32_t i;
    for (i = 0; i < 8u; i++) if (hr[i].at) hr[i].at++;
    if (!sq_rec) { kr.on = 0; return; }
    if (sq_erase) for (i = 0; i < NEV; i++) { uint32_t e = P.ev[i]; if (e != EV_FREE && EV_T(e) == tick && EV_P(e) == sq_erase - 1u && !BIT(fresh, i)) { P.ev[i] = EV_FREE; sq_dirty = sq_stale = 1; } }
    if (!kr.on) return;
    for (i = 0; i < NEV; i++) { uint32_t e = P.ev[i]; if (e != EV_FREE && EV_KIND(e) && EV_T(e) == tick && EV_P(e) == kr.part && EV_K(e) == kr.prm) { P.ev[i] = EV_FREE; sq_dirty = sq_stale = 1; } }
    if (kr.val != 255u && tick % 3u == 0) { (void)sq_put(tick, kr.part, 1, kr.prm, kr.val, 0); kr.val = 255u; }
    if (++kr.t > 72u) kr.on = 0;
}

/* ---------------------------------------------------------------- a tick --- */
static void one_tick(void)
{
    uint32_t i, len;
    for (i = 0; i < NACT; i++) if (act[i].left && !--act[i].left) vc_off(act[i].ch, act[i].key);
    if (count > 0) {
        uint32_t b = (uint32_t)count % (P.beat * PPQ);
        if (count % (int32_t)PPQ == 0) sq_click = b ? 1 : 2;
        if (--count == 0) { tick = 0; seek(); }
        return;
    }
    if (on) {
        if (tick % PPQ == 0) sq_click = tick % (P.beat * PPQ) ? 1 : 2;
        if (tick == 24u) memset(stale, 0, sizeof stale);
        if (cur_ix != ix) { seek(); }
        rec_tick();
        for (; cur < ix_n[cur_ix] && ix_at[cur_ix][cur] >> 1 <= tick; cur++) {
            uint32_t s = ix_ev[cur_ix][cur], e = P.ev[s], p, v;
            if (e == EV_FREE || BIT(fresh, s) || BIT(stale, s)) continue;
            p = EV_P(e); v = EV_V(e);
            if (EV_KIND(e)) { uint32_t k = EV_K(e); if (k < NPT && !(kr.on && kr.part == p && kr.prm == k)) { live[p][k] = (uint8_t)v; moved[p] = 1; vc_prm(p, k, v); } continue; }
            if (sq_mute >> p & 1u) continue;
            if (!p && sq_rmute >> dr_group(EV_K(e)) & 1u) continue;
            if (!(P.qz[QP_MASK] >> p & 1u)) (void)sq_qtime(EV_T(e), &v, &P);
            note_start(p, shifted(p, EV_K(e)), v, gate_ticks(P.gate[s]));
        }
    }
    arp_tick(on ? tick : tick);
    phrases();
    len = pat_ticks(&P);
    if (++tick >= len) {
        tick = 0;
        if (on) {
            memcpy(stale, fresh, sizeof stale); memset(fresh, 0, sizeof fresh);
            sq_turn = (uint8_t)((sq_turn + 1u) & 127u);
            if (sq_next && sq_next(&P)) { memset(stale, 0, sizeof stale); sq_sane(&P); sq_index(); part_all(); vc_fx(P.fx, P.bpm10); }
        }
        seek();
    }
}
void sq_clock(int what)
{
    if (what == 0) { ext = 0; return; }
    if (what == 2) { ext = 1; ext_ago = 0; ext_len = 0; sq_play(1); return; }
    if (what == 3) { sq_play(0); return; }
    if (what == 4) { ext = 1; on = 1; return; }
    ext = 1;
    if (ext_ago) ext_len = ext_len > 0.0f ? ext_len + 0.25f * ((float)ext_ago - ext_len) : (float)ext_ago;
    ext_ago = 0;
    ext_due += 4u;
}
void sq_run(uint32_t n)
{
    float t = ext && ext_len > 0.0f ? ext_len * 0.25f : SRF * 600.0f / ((float)(P.bpm10 ? P.bpm10 : 1200u) * (float)PPQ);
    ext_ago += n;
    acc += (float)n;
    if (first) { first = 0; acc = t; }
    if (ext) { if (ext_due > 8u) acc += t; if (acc > t && !ext_due) acc = t; }
    while (acc >= t) {
        if (ext && !ext_due) break;
        if (ext) ext_due--;
        acc -= t;
        one_tick();
    }
}

/* --------------------------------------------------------------- pattern --- */
void sq_defaults(pat_t *p)
{
    uint32_t i;
    static const uint8_t Q0[NPT] = {[PT_LEVEL] = 100, [PT_PAN] = 64, [PT_KEY] = 64, [PT_CUT] = 64, [PT_RES] = 64, [PT_ATK] = 64, [PT_DEC] = 64, [PT_REL] = 64, [PT_LRATE] = 64, [PT_LPIT] = 0, [PT_PTIME] = 20,
                                    [PT_REV] = 24, [PT_CHO] = 0, [PT_BEND] = 2};
    memset(p, 0, sizeof *p);
    p->magic = PAT_MAGIC; memcpy(p->name, "INIT    ", 8); p->bpm10 = 1300; p->meas = 1; p->beat = 4;
    p->fx[FP_REV] = 3; p->fx[FP_REVT] = 64; p->fx[FP_REVL] = 80; p->fx[FP_REVF] = 40; p->fx[FP_CHO] = 2; p->fx[FP_CHOR] = 24; p->fx[FP_CHOD] = 48; p->fx[FP_CHOL] = 64;
    p->qz[QP_RES] = 4; p->qz[QP_TIME] = 100; p->qz[QP_VEL] = 50;
    p->arp[AP_STYLE] = 4; p->arp[AP_ACC] = 50; p->arp[AP_OCT] = 65; p->arp[AP_PART] = 1;
    for (i = 0; i < NPART; i++) { memcpy(p->part[i], Q0, NPT); p->part[i][PT_TONE] = TONE0[i]; }
    for (i = 0; i < NEV; i++) p->ev[i] = EV_FREE;
}
void sq_sane(pat_t *p)
{
    uint32_t i, k;
    if (p->magic != PAT_MAGIC) { sq_defaults(p); return; }
    p->bpm10 = p->bpm10 < 200u ? 200u : p->bpm10 > 2400u ? 2400u : p->bpm10;
    if (p->beat < 2u || p->beat > 4u) p->beat = 4;
    p->meas = !p->meas ? 1u : p->meas > MEAS_MAX ? MEAS_MAX : p->meas;
    for (i = 0; i < 8u; i++) p->name[i] = p->name[i] >= 32 && p->name[i] < 127 ? p->name[i] : ' ';
    for (i = 0; i < NFP; i++) if (p->fx[i] > 127u) p->fx[i] = 127;
    p->fx[FP_REV] &= 7u; p->fx[FP_CHO] &= 7u; if (p->loud > 48u) p->loud = 48;
    p->qz[QP_TYPE] &= 3u; p->qz[QP_RES] %= 7u; p->qz[QP_TMPL] %= NGROOVE; if (p->qz[QP_TIME] > 100u) p->qz[QP_TIME] = 100; if (p->qz[QP_VEL] > 100u) p->qz[QP_VEL] = 100;
    p->arp[AP_ON] &= 1u; p->arp[AP_STYLE] %= NSTYLE; p->arp[AP_PART] &= 7u; if (p->arp[AP_ACC] > 100u) p->arp[AP_ACC] = 100; if (p->arp[AP_OCT] < 61u || p->arp[AP_OCT] > 67u) p->arp[AP_OCT] = 64;
    for (i = 0; i < NPART; i++) for (k = 0; k < NPT; k++) if (p->part[i][k] > 127u) p->part[i][k] = 127;
}
void sq_init(void) { sq_defaults(&P); vc_drums(0, 1); for (uint32_t i = 1; i < NPART; i++) vc_drums(i, 0); part_all(); vc_fx(P.fx, P.bpm10); sq_index(); seek(); }

int sq_edit(uint32_t op, uint32_t part, uint32_t from, uint32_t to, int32_t amt)
{
    uint32_t i, n = 0, len = pat_ticks(&P), w, made[NEV / 32u] = {0};
    if (to > len) to = len;
    if (from >= to && op != ED_INS) return 0;
    w = to - from;
    if (op == ED_INS && P.meas * P.beat * PPQ + (uint32_t)amt * P.beat * PPQ > MEAS_MAX * P.beat * PPQ) return -1;
    for (i = 0; i < NEV; i++) {
        uint32_t e = P.ev[i], t, p, k, v, kind;
        int32_t x;
        if (e == EV_FREE || BIT(made, i)) continue;
        t = EV_T(e); p = EV_P(e); k = EV_K(e); v = EV_V(e); kind = EV_KIND(e);
        if (op == ED_INS) { if (t >= from) { P.ev[i] = EV(t + (uint32_t)amt * P.beat * PPQ, p, kind, k, v); n++; } continue; }
        if (op == ED_DEL) { if (t >= to) P.ev[i] = EV(t - w, p, kind, k, v); else if (t >= from) P.ev[i] = EV_FREE; else continue; n++; continue; }
        if ((part < NPART && p != part) || t < from || t >= to) continue;
        n++;
        switch (op) {
        case ED_ERASE: P.ev[i] = EV_FREE; break;
        case ED_KNOBS: if (kind) P.ev[i] = EV_FREE; else n--; break;
        case ED_TRANS: x = (int32_t)k + amt; if (kind || !p) { n--; break; } P.ev[i] = EV(t, p, 0, x < 0 ? 0 : x > 127 ? 127 : x, v); break;
        case ED_VEL: x = (int32_t)v + amt; if (kind) { n--; break; } P.ev[i] = EV(t, p, 0, k, x < 1 ? 1 : x > 127 ? 127 : x); break;
        case ED_GATE: x = (int32_t)gate_ticks(P.gate[i]) + amt; if (kind) { n--; break; } P.gate[i] = (uint8_t)gate_of(x < 1 ? 1u : (uint32_t)x); break;
        case ED_SHIFT: x = (int32_t)t + amt; P.ev[i] = EV((uint32_t)((x % (int32_t)len + (int32_t)len) % (int32_t)len), p, kind, k, v); break;
        case ED_THIN: if (kind && amt > 0 && t % (uint32_t)(amt + 1)) P.ev[i] = EV_FREE; else n--; break;
        case ED_QUANT: if (kind) { n--; break; } t = sq_qtime(t, &v, &P); P.ev[i] = EV(t % len, p, 0, k, v); break;
        case ED_COPY: { uint32_t at = (uint32_t)amt + t - from; if (at < len) { int j = sq_put(at, p, kind, k, v, P.gate[i]); if (j < 0) return -1; made[j >> 5] |= 1u << (j & 31); } break; }        /* amt: where to; what lies there stays */
        default: break;
        }
    }
    if (op == ED_INS) P.meas = (uint8_t)(P.meas + amt);
    if (op == ED_DEL) { uint32_t m = P.meas - w / (P.beat * PPQ); P.meas = (uint8_t)(m ? m : 1u); }
    if (op == ED_QUANT) { P.qz[QP_TYPE] = QZ_OFF; }
    sq_dirty = sq_stale = 1;
    return (int)n;
}
