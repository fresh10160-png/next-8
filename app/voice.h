/* SPDX-License-Identifier: MPL-2.0 */
/* What the sequencer asks of the sound: 28 voices on sixteen channels (eight parts, eight phrases), two effects. */
#pragma once
#include <stdint.h>
#include "seq.h"
void vc_init(void *mem, uint32_t bytes);
void vc_part(uint32_t ch, const uint8_t *q);                 /* a channel's PT_* bytes, all of them */
void vc_prm(uint32_t ch, uint32_t prm, uint32_t v);          /* one */
void vc_fx(const uint8_t *fx, uint32_t bpm10);
void vc_loud(uint32_t q);                                    /* the whole louder, quarters of a decibel */
void vc_on(uint32_t ch, uint32_t key, uint32_t vel);         /* channel 0 and a phrase of the rhythm part: key is the drum's */
void vc_off(uint32_t ch, uint32_t key);
void vc_drums(uint32_t ch, int on);                          /* the channel plays the rhythm set, or a tone */
void vc_quiet(uint32_t ch);                                  /* let go of all it holds; 255 all channels */
void vc_reset(void);
void vc_render(float *l, float *r, uint32_t n);
uint32_t vc_voices(void);
uint32_t vc_level(void);                                     /* channels sounding, a bit each */
void vc_bend(uint32_t ch, float semi);
void vc_load(uint32_t pct);                                 /* the processor's load, now and then: too much, and fewer voices sound */
void vc_boost(float g);                                      /* LOW BOOST: how much of what lies under 95 Hz again, 0..1.4 */
extern uint8_t vc_dry;                   /* 1: without the soft curve on the way out (dsp/warm.h) */
uint32_t vc_ntones(void);
const char *vc_tone(uint32_t n, uint32_t *cat);
uint32_t vc_place(uint32_t n);                               /* where a tone stands among its kind, as they are shown; and which one stands there */
uint32_t vc_placed(uint32_t at);
uint32_t vc_nkits(void);
const char *vc_kit(uint32_t n);
extern int (*n8_cpu2_run)(void (*)(uint32_t), uint32_t);         /* the second core, where there is one */
extern int (*n8_cpu2_wait)(void);
