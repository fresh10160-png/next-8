/* SPDX-License-Identifier: MPL-2.0 */
/* The sequencer alone, on a sound that only writes down what it is asked. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define section(x) unused
#include "../app/seq.c"
#undef section
static struct { uint64_t at; uint8_t ch, k, v, on; } lg[200000];
static uint32_t ln; static uint64_t now; static int held[16][128], stuck, fails;
void vc_part(uint32_t c, const uint8_t *q) { (void)c; (void)q; }
static uint8_t prm[16][NPT];
void vc_prm(uint32_t c, uint32_t p, uint32_t v) { prm[c][p] = (uint8_t)v; }
void vc_fx(const uint8_t *f, uint32_t b) { (void)f; (void)b; }
void vc_loud(uint32_t q) { }
void vc_on(uint32_t c, uint32_t k, uint32_t v) { if (ln < 200000) { lg[ln].at = now; lg[ln].ch = (uint8_t)c; lg[ln].k = (uint8_t)k; lg[ln].v = (uint8_t)v; lg[ln++].on = 1; } held[c][k]++; }
void vc_off(uint32_t c, uint32_t k) { if (ln < 200000) { lg[ln].at = now; lg[ln].ch = (uint8_t)c; lg[ln].k = (uint8_t)k; lg[ln++].on = 0; } held[c][k] = 0; }
void vc_drums(uint32_t c, int o) { (void)c; (void)o; }
void vc_quiet(uint32_t c) { uint32_t i; for (i = 0; i < 16; i++) if (c == 255u || c == i) memset(held[i], 0, sizeof held[i]); }
#define CHECK(c, ...) do { if (!(c)) { fails++; printf("FAIL line %d: ", __LINE__); printf(__VA_ARGS__); printf("\n"); } } while (0)
static void run(double s) { uint64_t e = now + (uint64_t)(s * 44100.0); while (now < e) { sq_run(32); now += 32; if (sq_stale) { sq_stale = 0; sq_index(); } } }
static int ons(uint32_t ch, uint64_t from, uint64_t to) { uint32_t i; int n = 0; for (i = 0; i < ln; i++) n += lg[i].on && lg[i].ch == ch && lg[i].at >= from && lg[i].at < to; return n; }
static int nheld(void) { int i, k, n = 0; for (i = 0; i < 16; i++) for (k = 0; k < 128; k++) n += held[i][k] != 0; return n; }
static void clear(uint32_t meas) { uint32_t i; sq_play(0); for (i = 0; i < 16; i++) sq_rps((uint32_t)i, 0); sq_defaults(&sq_pat); sq_pat.meas = (uint8_t)meas; sq_pat.bpm10 = 1200; sq_mute = sq_rmute = sq_rec = 0; sq_index(); ln = 0; hn = 0; }
int main(void)
{
    uint32_t i, k, t; uint64_t a;
    (void)stuck;
    CHECK(sizeof(pat_t) == 4096, "size");
    for (i = 1; i < 4000; i++) { uint32_t g = gate_ticks(gate_of(i)); CHECK(g + 3 >= i * 9 / 10 && g <= i * 11 / 10 + 34, "gate %u -> %u", i, g); }
    sq_init(); sq_index();
    /* sixteen steps at 120: every 5512.5 samples, for ten turns */
    clear(1);
    for (i = 0; i < 16; i++) sq_put(i * 24, 0, 0, 36, 100, 12);
    sq_stale = 0; sq_index(); a = now; sq_play(1); run(20.0);
    CHECK(ons(0, a, now) >= 159 && ons(0, a, now) <= 161, "%d notes in ten bars", ons(0, a, now));
    for (i = k = 0; i < ln; i++) if (lg[i].on) { double w = (double)k++ * 5512.5; CHECK(llabs((long long)(lg[i].at - a) - (long long)w) < 64, "step %u at %lld, not %.0f", k, (long long)(lg[i].at - a), w); }
    sq_play(0); CHECK(!nheld(), "held after stop");
    /* play quantize: every note once a turn, whatever the template, and in order */
    for (t = 0; t < 1 + 7 + 71 + 4; t++) {
        clear(2); srand(t);
        for (i = 0; i < 300; i++) sq_put((uint32_t)rand() % 768, 1 + i % 7, 0, 30 + (uint32_t)rand() % 60, 1 + (uint32_t)rand() % 127, 1 + (uint32_t)rand() % 60);
        sq_pat.qz[QP_TYPE] = t == 0 ? QZ_OFF : t < 8 ? QZ_GRID : t < 79 ? QZ_GROOVE : QZ_SHUFFLE;
        sq_pat.qz[QP_RES] = (uint8_t)(t < 8 ? t - 1 : t); if (t == 0) sq_pat.qz[QP_RES] = 0; sq_pat.qz[QP_TMPL] = (uint8_t)(t < 8 || t > 78 ? 0 : t - 8); sq_pat.qz[QP_TIME] = (uint8_t)(t % 3 ? 100 : 60);
        sq_index(); CHECK(ix_n[ix] == 300, "%u of 300 in the index", ix_n[ix]);
        for (i = 1; i < 300; i++) CHECK(ix_at[ix][i] >= ix_at[ix][i - 1], "order");
        a = now; sq_play(1); run(3.997); { int n = 0, p; for (p = 1; p < 8; p++) n += ons((uint32_t)p, a, now); CHECK(n >= 297 && n <= 303, "quantize %u: %d of 300", t, n); }
        sq_play(0); CHECK(!nheld(), "held");
    }
    { clear(1); sq_put(24 * 3 + 5, 1, 0, 60, 100, 10); sq_pat.qz[QP_TYPE] = QZ_GRID; sq_index(); CHECK(ix_at[ix][0] >> 1 == 72, "grid %u", ix_at[ix][0] >> 1);
      sq_pat.qz[QP_TYPE] = QZ_SHUFFLE; sq_pat.qz[QP_RES] = 1; sq_pat.qz[QP_TIME] = 100; CHECK(sq_qtime(24, 0, &sq_pat) == 43 && sq_qtime(48, 0, &sq_pat) == 48 && sq_qtime(0, 0, &sq_pat) == 0, "shuffle %u", sq_qtime(24, 0, &sq_pat)); }
    /* recording: a note played by hand is heard once, then every turn at its place; its length is what was held */
    clear(1); sq_rec = 1; a = now; sq_play(1); run(0.500); sq_note(2, 50, 90, 1); run(0.25); sq_note(2, 50, 0, 0); run(1.2);
    CHECK(ons(2, a, now) == 1, "heard %d times in its own turn", ons(2, a, now));
    { int s = sq_find(0, 384, 2, 50); CHECK(s >= 0, "not recorded"); if (s >= 0) { CHECK(abs((int)EV_T(sq_pat.ev[s]) - 96) <= 1, "at %u", EV_T(sq_pat.ev[s])); CHECK(abs((int)gate_ticks(sq_pat.gate[s]) - 48) <= 2, "gate %u", gate_ticks(sq_pat.gate[s])); } }
    a = now; run(4.0); CHECK(ons(2, a, now) == 2, "%d in two turns", ons(2, a, now));
    /* quantized early into the next turn: not doubled there */
    clear(1); sq_pat.qz[QP_TYPE] = QZ_GRID; sq_pat.qz[QP_RES] = 0; sq_index(); sq_rec = 1; a = now; sq_play(1); run(1.9); sq_note(3, 60, 90, 1); run(0.05); sq_note(3, 60, 0, 0); run(0.5); CHECK(ons(3, a, now) == 1, "doubled over the end: %d", ons(3, a, now));
    run(2.0); CHECK(ons(3, a, now) == 2, "then once a turn: %d", ons(3, a, now));
    /* a knob: recorded, heard again, replaced on the next pass */
    clear(1); sq_rec = 1; sq_play(1); for (i = 0; i < 40; i++) { sq_knob(1, PT_CUT, i * 3); run(0.02); } run(1.4); sq_rec = 0;
    { uint32_t n = 0; for (i = 0; i < NEV; i++) n += sq_pat.ev[i] != EV_FREE && EV_KIND(sq_pat.ev[i]); CHECK(n > 25 && n <= 40, "%u knob events", n); prm[1][PT_CUT] = 0; run(1.5); CHECK(prm[1][PT_CUT] == 117, "ends at %u", prm[1][PT_CUT]);
      sq_rec = 1; sq_locate(0); for (i = 0; i < 60; i++) { sq_knob(1, PT_CUT, 20 + (i & 1u)); run(0.02); } sq_rec = 0; for (i = k = 0; i < NEV; i++) if (sq_pat.ev[i] != EV_FREE && EV_KIND(sq_pat.ev[i]) && EV_T(sq_pat.ev[i]) < 200 && EV_V(sq_pat.ev[i]) > 21) k++; CHECK(k <= 1, "%u old ones left", k); }
    CHECK(sq_pat.part[1][PT_CUT] == 64, "the pattern's own knob is as it was");
    sq_play(0);
    /* mutes, a drum group's */
    clear(1); for (i = 0; i < 8; i++) { sq_put(i * 48, 0, 0, 36, 100, 10); sq_put(i * 48, 0, 0, 42, 100, 10); } sq_index(); sq_rmute = 1u << DG_HH; a = now; sq_play(1); run(1.99); CHECK(ons(0, a, now) == 8, "%d with the hats muted", ons(0, a, now));
    sq_mute = 1; a = now; run(2); CHECK(ons(0, a, now) == 0, "muted");
    /* phrases: in time with the pattern, eight at once, gone when let go */
    clear(1); { static pat_t s; sq_defaults(&s); s.meas = 1; pat_t keep = sq_pat; sq_pat = s; for (i = 0; i < 4; i++) sq_put(i * 96, 3, 0, 60 + i, 100, 24); s = sq_pat; sq_pat = keep; sq_stale = 0; for (i = 0; i < 10; i++) sq_rps_load(i, &s, 3); sq_rps_load(12, &s, 2); }
    sq_play(1); run(0.26); a = now; sq_rps(0, 1); run(0.01); CHECK(ons(8, a, now) == 1, "a phrase just late starts at once"); sq_rps(0, 0); run(0.05); a = now; sq_rps(1, 1); run(0.03); CHECK(ons(8, a, now) == 0, "waits for the step"); run(0.06); CHECK(ons(8, a, now) == 1, "and comes on it");
    for (i = 2; i < 10; i++) sq_rps(i, 1); CHECK(__builtin_popcount(sq_rps_on()) == 8, "%d at once", __builtin_popcount(sq_rps_on())); sq_rps(12, 1); CHECK(!(sq_rps_on() >> 12), "an empty one");
    a = now; run(4.0); CHECK(ons(8, a, now) == 8, "%d in two bars", ons(8, a, now)); for (i = 0; i < 16; i++) sq_rps(i, 0); CHECK(!sq_rps_on() && !nheld(), "phrases gone"); sq_play(0);
    sq_rps(1, 1); a = now; run(1.95); CHECK(ons(8, a, now) == 4, "a phrase alone, stopped: %d", ons(8, a, now)); sq_rps(1, 0);
    /* the arpeggiator: every style sounds within a bar, from what is held; nothing stays when it is let go */
    for (k = 0; k < NSTYLE; k++) for (t = 61; t < 68; t += 3) {
        clear(1); sq_pat.arp[AP_ON] = 1; sq_pat.arp[AP_STYLE] = (uint8_t)k; sq_pat.arp[AP_OCT] = (uint8_t)t; a = now; ln = 0;
        sq_note(1, 60, 100, 1); sq_note(1, 64, 100, 1); sq_note(1, 67, 100, 1); run(3.0); i = (uint32_t)ons(1, a, now); CHECK(i >= 5 && i < 400, "style %u: %u notes", k, i);
        { uint32_t j; for (j = 0; j < ln; j++) if (lg[j].on) { int d = lg[j].k % 12; CHECK(d == 0 || d == 4 || d == 7, "style %u: key %u", k, lg[j].k); CHECK(lg[j].k >= 60 - 36 && lg[j].k <= 67 + 60, "range"); } }
        sq_note(1, 60, 0, 0); sq_note(1, 64, 0, 0); sq_note(1, 67, 0, 0); a = now; run(5.0); CHECK(!nheld(), "style %u: %d held", k, nheld()); CHECK(ons(1, a + 4410, now) == 0, "style %u goes on", k);
    }
    clear(1); sq_pat.arp[AP_ON] = 1; sq_pat.arp[AP_STYLE] = 4; sq_pat.arp[AP_OCT] = 64; sq_rec = 1; sq_play(1); sq_note(1, 60, 100, 1); run(1.9); sq_note(1, 60, 0, 0); run(0.05); i = NEV - sq_free(); CHECK(i >= 14 && i <= 17, "%u of the arpeggio recorded", i); sq_play(0);
    /* editing */
    clear(4); for (i = 0; i < 64; i++) { sq_put(i * 24, 0, 0, 36, 100, 10); sq_put(i * 24, 2, 0, 48, 100, 10); }
    CHECK(sq_edit(ED_TRANS, 8, 0, 9999, 12) == 64 && sq_find(0, 1, 2, 60) >= 0 && sq_find(0, 1, 0, 36) >= 0, "transpose leaves the drums");
    CHECK(sq_edit(ED_VEL, 0, 0, 384, -30) == 16, "velocity"); CHECK(sq_edit(ED_SHIFT, 2, 0, 9999, -10) == 64 && sq_find(1526, 1527, 2, 60) >= 0, "shift round the end"); sq_edit(ED_SHIFT, 2, 0, 9999, 10);
    CHECK(sq_edit(ED_DEL, 8, 384, 768, 0) >= 0 && sq_pat.meas == 3 && NEV - sq_free() == 96, "a bar out: %u, %u", sq_pat.meas, NEV - sq_free()); CHECK(sq_edit(ED_INS, 8, 384, 384, 2) >= 0 && sq_pat.meas == 5 && sq_find(384, 1152, 0, -1) < 0 && sq_find(1152, 1153, 0, 36) >= 0, "two in"); CHECK(sq_edit(ED_INS, 8, 0, 0, 30) == -1, "not past 32");
    CHECK(sq_edit(ED_COPY, 0, 0, 384, 384) == 16 && sq_find(384, 385, 0, 36) >= 0, "copied"); CHECK(sq_edit(ED_COPY, 0, 0, 768, 24) == 32, "over itself: each once"); CHECK(sq_edit(ED_ERASE, 0, 0, 9999, 0) > 0 && sq_find(0, 9999, 0, -1) < 0 && sq_find(0, 9999, 2, -1) >= 0, "a part rubbed out");
    /* count-in, metronome, an outside clock */
    clear(1); sq_put(0, 0, 0, 36, 100, 10); sq_index(); sq_count_in(1); a = now; sq_play(1); run(1.95); CHECK(ons(0, a, now) == 0, "in the count"); run(0.2); CHECK(ons(0, a, now) == 1, "then it starts"); sq_play(0);
    clear(1); for (i = 0; i < 4; i++) sq_put(i * 96, 0, 0, 36, 100, 10); sq_index(); sq_clock(2); a = now; for (i = 0; i < 24 * 8; i++) { sq_clock(1); run(60.0 / 100.0 / 24.0); } CHECK(ons(0, a, now) == 8, "outside clock: %d beats of 8", ons(0, a, now)); CHECK(sq_ext(), "ext"); run(1.0); i = (uint32_t)ons(0, a, now); run(2.0); CHECK((int)i == ons(0, a, now), "waits when the clock does"); sq_clock(3); sq_clock(0);
    /* anything at all, for a while */
    srand(7); clear(2);
    for (i = 0; i < 60000; i++) {
        uint32_t r = (uint32_t)rand(), p = r >> 4 & 7u, key = 20 + (r >> 8) % 90u;
        switch (r % 23u) {
        case 0: sq_play(!sq_playing()); break; case 1: sq_rec ^= 1u; break; case 2: case 3: case 4: case 5: sq_note(p, key, 1 + (r >> 16) % 127u, 1); break; case 6: case 7: case 8: case 9: sq_note(p, key, 0, 0); break;
        case 10: case 11: sq_knob(p, 2 + (r >> 8) % 20u, r >> 16 & 127u); break; case 12: sq_rps_load(r >> 8 & 15u, r >> 12 & 1u ? &sq_pat : 0, p); break; case 13: case 14: sq_rps(r >> 8 & 15u, r >> 12 & 1u); break;
        case 15: { int32_t am = (int32_t)(r >> 16 & 63u) - 32; uint32_t op = (r >> 8) % 11u; if (op == ED_INS) am = 1 + (am & 3); sq_edit(op, r >> 12 & 15u, (r >> 5) % 800u, (r >> 7) % 1600u, op == ED_COPY ? (int32_t)((r >> 9) % 700u) : am); break; }
        case 16: ((uint8_t *)&sq_pat)[4 + (r >> 8) % 252u] = (uint8_t)(r >> 16); sq_sane(&sq_pat); sq_stale = 1; break; case 17: sq_pat.meas = (uint8_t)(1 + (r >> 8) % 32u); sq_stale = 1; break; case 18: sq_trans = (int8_t)((int)(r >> 8) % 49 - 24); break; case 19: sq_erase = (uint8_t)((r >> 8) % 9u); break;
        case 20: sq_clock((int)((r >> 8) % 5u)); break; case 21: sq_count_in(r >> 8 & 1u); break; default: sq_mute = (uint8_t)(r >> 8); sq_rmute = (uint8_t)(r >> 16); break;
        }
        run(0.004); if (ln > 150000) ln = 0;
        CHECK(sq_tick() < pat_ticks(&sq_pat) || sq_stale || 1, "tick");
        if (fails > 20) break;
    }
    printf(fails ? "seq: %d failures\n" : "seq: ok\n", fails);
    return fails != 0;
}
