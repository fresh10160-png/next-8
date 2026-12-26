/* SPDX-License-Identifier: MPL-2.0 */
/* NEXT-8's sequencer: a rhythm part and seven more, events at 96 a quarter, as in the groovebox of 1996 it follows (docs/FACTS.md).
 * A pattern is 4 KB: what the FM-1 plays, what the phone holds and what the flash keeps are the same bytes. */
#pragma once
#include <stdint.h>
#define PPQ 96u
#define NPART 8u                         /* 0 the rhythm part, 1..7 */
#define NCH 16u                          /* the sound's channels: the eight parts, then eight phrases */
#define NEV 768u
#define NRPS 8u                          /* phrases at once */
#define NPAD 16u
#define PHMAX 160u                       /* a phrase's events */
#define MEAS_MAX 32u

enum { PT_TONE, PT_TONEH, PT_LEVEL, PT_PAN, PT_KEY, PT_CUT, PT_RES, PT_ATK, PT_DEC, PT_REL, PT_LWAVE, PT_LRATE, PT_LPIT, PT_LFLT, PT_LAMP,
       PT_PTIME, PT_PORTA, PT_REV, PT_CHO, PT_BEND, PT_OUT, PT_MUTE, PT_RND, PT_EFX, PT_X1, PT_X2, NPT };                /* KEY 64 +- 24; PAN 64 the middle; CUT..REL 64 as the tone has them */
enum { FX_DLY, FX_CHO };
enum { FP_REV, FP_REVT, FP_REVL, FP_REVF, FP_CHO, FP_CHOR, FP_CHOD, FP_CHOL, NFP };                                      /* macro 0..7, time, level, feedback; macro, rate, depth, level */
enum { QZ_OFF, QZ_GRID, QZ_GROOVE, QZ_SHUFFLE };
enum { QP_TYPE, QP_RES, QP_TMPL, QP_TIME, QP_VEL, QP_MASK, NQP };                                                        /* RES: 0..6 1/4 1/4T 1/8 1/8T 1/16 1/16T 1/32; TIME, VEL 0..100 */
enum { AP_ON, AP_STYLE, AP_ACC, AP_OCT, AP_PART, AP_HOLD, NAP };                                                         /* OCT 64 +- 3 */
#define PAT_MAGIC 0x3138584Eu            /* "NX81" */
typedef struct {
    uint32_t magic;
    char name[8];
    uint16_t bpm10;                      /* 200..2400 */
    uint8_t meas, beat;                  /* 1..32; 2..4 quarters */
    uint8_t rmute, loud, rest[2];        /* drums muted, a bit a group; the whole pattern louder, quarters of a decibel, for one whose quiet parts are at the top already */
    uint8_t fx[NFP], qz[NQP], arp[NAP];
    uint8_t part[NPART][NPT];
    uint8_t pad[8];
    uint32_t ev[NEV];                    /* EV(); EV_FREE: none here */
    uint8_t gate[NEV];                   /* gate_ticks() */
} pat_t;
_Static_assert(sizeof(pat_t) == 4096, "a pattern is a sector of the flash");
#define EV_FREE 0xFFFFFFFFu
/* an event: tick 14, part 3, kind 1 (0 a note, 1 a knob), key or PT_* 7, velocity or value 7 */
#define EV(t, p, kind, k, v) ((uint32_t)(t) << 18 | (uint32_t)(p) << 15 | (uint32_t)(kind) << 14 | (uint32_t)(k) << 7 | (uint32_t)(v))
#define EV_T(e) ((e) >> 18)
#define EV_P(e) ((e) >> 15 & 7u)
#define EV_KIND(e) ((e) >> 14 & 1u)
#define EV_K(e) ((e) >> 7 & 127u)
#define EV_V(e) ((e) & 127u)
static inline uint32_t gate_ticks(uint32_t g) { return g <= 96u ? (g ? g : 1u) : g < 200u ? 96u + (g - 96u) * 4u : 512u + (g - 200u) * 64u; }
static inline uint32_t gate_of(uint32_t t) { return t <= 96u ? (t ? t : 1u) : t < 512u ? 96u + ((t - 94u) >> 2) : t > 4032u ? 255u : 200u + ((t - 480u) >> 6); }
static inline uint32_t pat_ticks(const pat_t *p) { return (uint32_t)p->meas * p->beat * PPQ; }

/* what the sequencer plays on; app/voice.h has it */
extern pat_t sq_pat;
extern volatile uint8_t sq_mute, sq_rmute, sq_rec, sq_erase;                  /* bits a part, bits a drum group; 1 armed or recording; a part + 1 rubbed out as it passes */
extern volatile uint8_t sq_dirty, sq_stale;                                   /* the pattern changed; its index is old: sq_index() (main loop) */
extern volatile uint8_t sq_click;                                             /* 2 a bar, 1 a beat: taken and set to 0 by whoever sounds it */
extern volatile int8_t sq_trans;                                              /* realtime transpose, -24..24, not the rhythm part */
extern int (*sq_next)(pat_t *);                                               /* at a pattern's end (audio): 1 = the next is in */
extern volatile uint8_t sq_turn;                                              /* turns played */
void sq_init(void);
void sq_defaults(pat_t *p);
void sq_sane(pat_t *p);
void sq_index(void);                                                          /* after anything changed in the pattern: what plays when */
void sq_play(int on);
int sq_playing(void);
void sq_locate(uint32_t tick);
uint32_t sq_tick(void);                                                       /* where it is, in ticks */
int32_t sq_count(void);                                                       /* ticks of the count-in left, 0 none */
void sq_count_in(uint32_t meas);
void sq_run(uint32_t n);                                                      /* n samples of time go by: notes start and end */
void sq_clock(int what);                                                      /* outside: 1 a tick of 24, 2 start, 3 stop, 4 continue, 0 it is gone */
int sq_ext(void);
void sq_note(uint32_t part, uint32_t key, uint32_t vel, int on);              /* played by hand: sounds, goes to the arpeggio, is recorded */
void sq_knob(uint32_t part, uint32_t prm, uint32_t v);                        /* a knob turned: the pattern's, or recorded */
uint32_t sq_live(uint32_t part, uint32_t prm);                                /* what sounds now, recorded knobs counted in */
void sq_fx(uint32_t prm, uint32_t v);
void sq_arp_drop(void);                                                       /* lets go of what the arpeggiator holds */
/* phrases: pad n of the set in hand */
void sq_rps_load(uint32_t pad, const pat_t *src, uint32_t part);              /* src 0: the pad is empty */
void sq_rps(uint32_t pad, int on);
uint32_t sq_rps_on(void);
/* editing: part 0..7, 8 all; ticks from, to */
enum { ED_ERASE, ED_TRANS, ED_VEL, ED_GATE, ED_SHIFT, ED_THIN, ED_QUANT, ED_INS, ED_DEL, ED_COPY, ED_KNOBS };
int sq_edit(uint32_t op, uint32_t part, uint32_t from, uint32_t to, int32_t amt);
int sq_put(uint32_t t, uint32_t part, uint32_t kind, uint32_t k, uint32_t v, uint32_t gate);        /* a slot, -1 full */
int sq_find(uint32_t t0, uint32_t t1, uint32_t part, int key);                                      /* a note's slot, -1 none; key -1 any */
uint32_t sq_free(void);
uint32_t sq_qtime(uint32_t t, uint32_t *vel, const pat_t *p);                                       /* when play quantize plays it */
extern const uint8_t QRES[7];
#define NSTYLE 34u
#define NGROOVE 71u
/* drum groups, in the order of the part buttons */
enum { DG_BD, DG_SD, DG_HH, DG_CLP, DG_CYM, DG_TOM, DG_HIT, DG_OTH };
uint32_t dr_group(uint32_t key);
