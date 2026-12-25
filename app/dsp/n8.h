/* SPDX-License-Identifier: MPL-2.0 */
/* NEXT-8's sound: twenty-eight voices on sixteen channels, two effects. A voice is a wave through a
 * resonant low-pass and an amplifier, or a drum's one-shot. Code, waves and patterns are our own. */
#pragma once
#include <stdint.h>
#include <stddef.h>
#define SR 44100.0f
#define CT 32u                           /* a control tick */
#define BLK 128u
#define NV 28u
#define NP 16u                           /* channels: eight parts, eight phrases */

/* waves: cycles in tables, three to the octave; then loops */
enum { W_SAWA, W_SAWB, W_SQUA, W_SQUB, W_P25, W_TRI, W_SIN, W_ORG, W_KEY, W_FMB, W_FMM, W_DIG, W_VOA, W_VOO, NCYC, W_STR = NCYC, W_PWM, W_AIR, W_NOI, NWAVE };
typedef struct {
    float wave[2], semi[2], cent[2], lev[2], pan[2];     /* two partials; lev[1] 0: one voice a note */
    float cut, res, key, fenv, fa, fd, fs, fr, slope;    /* cut: octaves over 16 Hz; key: of an octave an octave; fenv: octaves; times: seconds; slope 0: two poles, 1: four */
    float aa, ad, as, ar, vcut, vamp;
    float lrate, ldel, lpit, lcut, lamp;                 /* Hz, s, semitones, octaves, 0..1 */
    float porta, mono, rev, cho, lev_;
} tone_t;
/* what the effects do */
typedef struct {
    uint8_t fxa, fxb;                    /* 0 reverb, 1 delay, 2 pan delay; 0 chorus, 1 flanger, 2 a short delay */
    float a1, a2, alev, b1, b2, blev, cfb;               /* reverb: seconds, damping; delay: quarters, feedback; chorus: rate, depth, feedback */
    float bpm;
} fxset_t;
/* the second file: effects */
void fx_init(int16_t *m, uint32_t n);
void fx_quiet(void);
void fx_set(const fxset_t *p);
void fx_run(const float *a, const float *b, float *l, float *r, uint32_t n);
/* waves */
extern const int16_t *const CYC[NCYC][25];
extern const uint16_t CYC_N[NCYC][25];
typedef struct { const int8_t *d; uint32_t n; float rate, root; } loop_t;     /* eight bits a sample, from end to end */
extern const loop_t LOOP[NWAVE - NCYC][2];
typedef struct { const uint8_t *d; uint32_t n; uint16_t rate; uint8_t ix; int8_t tune, pan; uint8_t lev, rev, choke, dec; } drm_t;     /* ix 255: eight bits a sample, on a logarithmic scale (the cymbals), else four */
extern const drm_t DRM[];
