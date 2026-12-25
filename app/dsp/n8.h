/* SPDX-License-Identifier: MPL-2.0 */
/* NEXT-8's sound: thirty-six voices on sixteen channels, two effects. A voice is a wave through a
 * resonant low-pass and an amplifier, or a drum's one-shot. Code, waves and patterns are our own. */
#pragma once
#include <stdint.h>
#include <stddef.h>
#define SR 44100.0f
#define CT 32u                           /* a control tick */
#define BLK 128u
#define NV 36u
#define NP 16u                           /* channels: eight parts, eight phrases */

/* waves: cycles in tables, three to the octave; then sampled ones (tools/rom.py): synthetic strings, moving pulses, breath, noise; a piano, an electric one, a string
 * section, a choir's ah and oh, brass, an organ struck, an upright bass, a clavinet, a plucked wire, dust */
enum { W_SAWA, W_SAWB, W_SQUA, W_SQUB, W_P25, W_TRI, W_SIN, W_ORG, W_KEY, W_FMB, W_FMM, W_DIG, W_VOA, W_VOO, NCYC, W_STR = NCYC, W_PWM, W_AIR, W_NOI, W_PNO, W_EPN, W_VLN, W_CHA, W_CHO, W_BRS, W_OBS, W_UPR, W_CLV, W_PLK, W_DST, NWAVE };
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
/* a sampled wave, four bits a sample and a guess from the last four (a: its weights, the wave's own). Its attack, then from lp round and round: the coding's state there is
 * kept, so every turn is the same. e: places to start from, for waves that have no attack and should not always begin alike */
typedef struct { uint32_t at; int16_t y[4]; uint8_t ix; } rent_t;
typedef struct { const uint8_t *d; uint32_t n; rent_t lp; const rent_t *e; uint16_t rate; uint8_t ne, ix; float root, a[4]; } rom_t;
#define NZONE 3
extern const rom_t *const ROM[NWAVE - NCYC][NZONE];       /* by range, the low one first; 0: no more */
/* a drum's one-shot. ix: the first step of the coding, IX3 and IX2 on it: three and two bits a sample; IX6: six, on a logarithmic scale. two: what sounds with it (its bright
 * part, kept at a higher rate than what lies low), 0 nothing. kind: KD_METAL darker when struck softly, never twice quite the same; KD_WIDE spread to both sides */
typedef struct { const uint8_t *d; uint32_t n; uint16_t rate, two; uint8_t ix; int8_t tune, pan; uint8_t lev, rev, choke, dec, kind; } drm_t;
#define IX3 100
#define IX2 189
#define IX6 254
#define KD_METAL 1u
#define KD_WIDE 2u
extern const drm_t DRM[];
