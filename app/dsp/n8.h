/* SPDX-License-Identifier: MPL-2.0 */
/* NEXT-8: twenty-eight voices for eight parts, two effects, a pattern of events at 96 a quarter. A voice is a wave through a
 * resonant low-pass and an amplifier, or a drum's one-shot. Code, waves and patterns are our own. */
#pragma once
#include <stdint.h>
#include <stddef.h>
#define SR 44100.0f
#define CT 32u                           /* a control tick */
#define BLK 128u
#define NV 28u
#define NP 8u                            /* parts: R, 1..7 */
#define PPQ 96

/* waves: cycles in tables, three to the octave; then loops */
enum { W_SAWA, W_SAWB, W_SQUA, W_SQUB, W_P25, W_TRI, W_SIN, NCYC, W_STR = NCYC, W_PWM, W_AIR, NWAVE };
typedef struct {
    float wave[2], semi[2], cent[2], lev[2], pan[2];     /* two partials; lev[1] 0: one voice a note */
    float cut, res, key, fenv, fa, fd, fs, fr, slope;    /* cut: octaves over 16 Hz; key: of an octave an octave; fenv: octaves; times: seconds; slope 0: two poles, 1: four */
    float aa, ad, as, ar, vcut, vamp;
    float lrate, ldel, lpit, lcut, lamp;                 /* Hz, s, cents, octaves, 0..1 */
    float porta, mono, rev, cho, lev_;
} tone_t;
typedef struct { uint16_t at; uint8_t part, note, vel; uint16_t len; } ev_t;     /* ticks */
typedef struct { uint16_t at; uint8_t part, q; float v; } mv_t;                  /* a knob, recorded */
enum { K_CUT, K_RES, K_ENV, K_LFO, K_LEV, K_REV, K_CHO };
typedef struct {
    const char *name;
    float bpm;
    uint16_t ticks, n, nmv;
    const ev_t *ev;
    const mv_t *mv;
    const tone_t *tone[NP];              /* [0] is the kit's own */
    float plev[NP], ppan[NP];
    uint8_t fxa, fxb;                    /* 0 reverb, 1 delay, 2 pan delay; 0 chorus, 1 flanger */
    float a1, a2, alev, b1, b2, blev;    /* reverb: seconds, damping; delay: quarters, feedback; chorus: rate, depth */
    uint8_t shuffle;                     /* percent the even sixteenths wait, 50..75 */
} pat_t;
typedef struct { const uint8_t kit[128]; } kit_t;

void n8_init(void *mem, uint32_t bytes);
void n8_play(const pat_t *p);            /* 0 stops */
void n8_render(float *l, float *r, uint32_t n);
void n8_note(uint32_t part, uint32_t note, uint32_t vel);
void n8_off(uint32_t part, uint32_t note);
void n8_tone(uint32_t part, const tone_t *t);
void n8_boost(float db);
extern volatile uint8_t n8_mute;         /* a bit a part */
extern uint32_t n8_voices;               /* sounding now, and the most since the start */
extern uint32_t n8_most;
extern int (*n8_cpu2_run)(void (*)(uint32_t), uint32_t);
extern int (*n8_cpu2_wait)(void);
int32_t n8_tick(void);

/* the second file: effects */
void fx_init(int16_t *m, uint32_t n);
void fx_set(const pat_t *p);
void fx_run(const float *a, const float *b, float *l, float *r, uint32_t n);
/* waves */
extern const int16_t *const CYC[NCYC][25];
extern const uint16_t CYC_N[NCYC][25];
typedef struct { const int8_t *d; uint32_t n; float rate, root; } loop_t;     /* eight bits a sample, from end to end */
extern const loop_t LOOP[NWAVE - NCYC][2];
typedef struct { const uint8_t *d; uint32_t n; uint16_t rate; uint8_t ix; int8_t tune, pan; uint8_t lev, rev, choke, dec; } drm_t;     /* ix 255: eight bits a sample, on a logarithmic scale (the cymbals), else four */
extern const drm_t DRM[];
extern const uint8_t KIT[2][61];         /* from note 36; 255 none */
