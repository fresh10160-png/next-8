/* SPDX-License-Identifier: MPL-2.0 */
/* The front panel, once: the FM-1's own keys and the phone's drawn ones press the same buttons here, and both show the same lamps
 * and the same display. Included by app.c. */
enum { BT_ARP, BT_QTYPE, BT_FX, BT_RND, BT_LFO, BT_ENV, BT_PSEL, BT_PMUTE, BT_RMUTE, BT_OCTD, BT_OCTU, BT_TRANS, BT_PTNS, BT_RPSS, BT_MODE, BT_SELL, BT_SELR, BT_BWD, BT_FWD,
       BT_REC, BT_STOP, BT_PLAY, BT_ENTER, BT_EXIT, BT_SCALE, BT_FUNC, BT_SHIFT, BT_TAP, BT_PART, BT_PAD = BT_PART + 8, NBT = BT_PAD + 16 };
enum { KN_ACC, KN_TIME, KN_FX, KN_LFO, KN_CUT, KN_RES, KN_ENV, KN_BOOST, KN_VOL, NKN };
enum { SL_TEMPO, SL_PSET, SL_PTN, SL_RSET, SL_TONE, NSL };
enum { HOW_SEL, HOW_MUTE, HOW_RHY, HOW_QSEL };
enum { SET_NONE, SET_PTN, SET_RPS };
enum { RC_OFF, RC_READY, RC_ON, RC_STEP };
/* what SHIFT and a pad open: one value the dial turns */
enum { ED_NONE, ED_PAGE = 1, ED_CMD = 32 };                      /* ED_PAGE + pad; ED_CMD + pad */
static struct {
    uint8_t sel, how, set, func, shift, lfo, env, fx, part, scale, rec, edit, field, song, songat, drum, held_rps, held_tr, ldst, vel, gate, keys;
    int8_t oct[2];                                               /* the rhythm part's, the others' */
    int32_t v[4];                                                /* a command's numbers */
    uint8_t pset, rset;
    uint32_t spos, slen;                                         /* step recording: where, how long the last was */
    uint8_t sk[8], sn, sdown; int16_t slast[8];                  /* its keys, and the slots written last */
    uint32_t tap[4];
    uint16_t pads; uint8_t pkey[16], ppart[16], pwas[16];        /* pads held: what each does */
    uint8_t erase;
} pn = {.sel = SL_PTN, .part = 1, .scale = 3, .drum = 36, .vel = 100, .gate = 1, .oct = {-2, 0}, .ldst = PT_LFLT};
static const uint8_t SCL[4] = {16, 32, 12, 24};                  /* the original's: 1/16T 1/8T 1/32 1/16 */
static const char *const SCL_NM[4] = {"1/16 TRIPLET", "1/8 TRIPLET", "1/32", "1/16"};
static const char *const PART_NM[8] = {"RHYTHM", "PART 1", "PART 2", "PART 3", "PART 4", "PART 5", "PART 6", "PART 7"};
static const char *const DG_NM[8] = {"BASS DRUM", "SNARE", "HI-HAT", "CLAP", "CYMBAL", "TOM/PERC", "HIT", "OTHERS"};
static const char *const REV_NM[8] = {"ROOM 1", "ROOM 2", "ROOM 3", "HALL 1", "HALL 2", "PLATE", "DELAY", "PAN DELAY"};
static const char *const CHO_NM[8] = {"CHORUS 1", "CHORUS 2", "CHORUS 3", "CHORUS 4", "FB CHORUS", "FLANGER", "SHORT DELAY", "SHORT DLY FB"};
static const char *const RES_NM[7] = {"1/4", "1/4 TRIPLET", "1/8", "1/8 TRIPLET", "1/16", "1/16 TRIPLET", "1/32"};
static const char *const LW_NM[6] = {"TRIANGLE", "SINE", "SAW", "SQUARE", "TRAPEZOID", "S&H"};
static const char *const STY_NM[NSTYLE] = {"1/4", "1/6", "1/8", "1/12", "1/16", "1/32", "PORTAMENTO", "GLISSANDO", "SEQUENCE A", "SEQUENCE B", "SEQUENCE C", "ECHO", "SYN BASS", "HEAVY SLAP", "LIGHT SLAP", "WALK BASS",
    "RHYTHM GTR 1", "RHYTHM GTR 2", "RHYTHM GTR 3", "RHYTHM GTR 4", "RHYTHM GTR 5", "3 FINGER", "STRUM GTR", "PIANO BACKING", "CLAVICHORD", "WALTZ", "SWING WALTZ", "REGGAE", "PERCUSSION", "HARP", "SHAMISEN", "BOUND BALL", "RANDOM", "LIMITLESS"};
static const char *const PG_NM[16] = {"ARP STYLE", "GRID", "GROOVE", "SHUFFLE", "REVERB TYPE", "REVERB SEND", "CHORUS TYPE", "CHORUS SEND", "LFO WAVE", "LFO PITCH", "LFO FILTER", "LFO AMP", "BEND RANGE", "KEY SHIFT", "ARP OCTAVE", "SYSTEM"};
static const char *const CMD_NM[16] = {"PART COPY", "PATTERN WRITE", "INSERT MEAS", "DELETE MEAS", "ERASE", "TRANSPOSE", "VELOCITY", "GATE TIME", "SHIFT CLOCK", "DATA THIN", "EDIT QUANTIZE", "ERASE KNOBS", "LENGTH", "BEAT", "RPS REGISTER", "INIT PATTERN"};
static char cur3[4], nxt3[4], line[28];
static uint32_t line_t;

/* the octave under the pads: a bass plays two lower than the rest, so that a line sounds as one at once */
static int32_t oct_(void) { uint32_t c = 9; if (pn.part) (void)vc_tone(P.part[pn.part][PT_TONE] | (uint32_t)P.part[pn.part][PT_TONEH] << 7, &c); return pn.oct[pn.part != 0] - (c ? 0 : 2); }
static int shifted_(void) { return pn.shift || (plat_buttons() >> B_SEL & 1u); }
static void two(uint32_t n, char *b) { b[0] = (char)('0' + n / 10u % 10u); b[1] = (char)('0' + n % 10u); b[2] = 0; }
static void three(int32_t n, char *b) { char t[12]; uint32_t l; itoa_(n, t); for (l = 0; t[l]; l++) { } b[0] = b[1] = b[2] = ' '; b[3] = 0; if (l > 3u) l = 3; for (uint32_t i = 0; i < l; i++) b[3u - l + i] = t[i]; }
static void pat3(int32_t n, char *b) { b[0] = n < (int32_t)NFACT ? "AbCdE"[n / 50] : n < (int32_t)NPAT ? 'U' : 'P'; two((uint32_t)(n < (int32_t)NFACT ? n % 50 : n < (int32_t)NPAT ? n - (int32_t)NFACT : 0) + 1u, b + 1); }
static void tell(const char *a, const char *b)                   /* the line under the display, on both screens */
{
    line[0] = 0; cat(line, a); if (b && *b) { cat(line, " "); cat(line, b); } line_t = plat_ms(); ui.redraw = 1;
}
static void telln(const char *a, int32_t v) { char t[12]; itoa_(v, t); tell(a, t); }
static void tell_s(const char *a, int32_t v) { char t[12]; sgn(v, t); tell(a, t); }

/* ---------------------------------------------------------------- the knobs --- */
static uint32_t kn_prm(uint32_t k)                               /* a part's byte under a knob: PT_*, or 99 */
{
    switch (k) {
    case KN_LFO: return pn.func ? PT_PTIME : pn.lfo ? PT_LRATE : pn.ldst;
    case KN_CUT: return pn.func ? PT_LEVEL : PT_CUT;
    case KN_RES: return pn.func ? PT_PAN : PT_RES;
    case KN_ENV: return pn.func ? PT_REL : pn.env ? PT_ATK : PT_DEC;
    default: return 99;
    }
}
static uint32_t kn_get(uint32_t k)
{
    uint32_t p = kn_prm(k);
    if (p < NPT) return sq_live(pn.part, p);
    if (k == KN_ACC) return pn.func ? (uint32_t)(P.arp[AP_OCT] - 61u) * 21u : P.arp[AP_ACC] * 127u / 100u;
    if (k == KN_TIME) return (pn.func ? P.qz[QP_VEL] : P.qz[QP_TIME]) * 127u / 100u;
    if (k == KN_FX) return P.fx[pn.func ? (pn.fx ? FP_CHOL : FP_REVL) : pn.fx ? FP_CHOR : FP_REVT];
    return k == KN_VOL ? 127u - set.quiet : set.boost;
}
static const char *kn_name(uint32_t k)
{
    static const char *const NM[NPT] = {"TONE", "", "LEVEL", "PANPOT", "KEY SHIFT", "CUTOFF", "RESONANCE", "ATTACK", "DECAY", "RELEASE", "LFO WAVE", "LFO RATE", "LFO PITCH", "LFO FILTER", "LFO AMP", "PORTA TIME", "PORTAMENTO", "REVERB", "CHORUS", "BEND"};
    uint32_t p = kn_prm(k);
    if (p < NPT) return NM[p];
    return k == KN_ACC ? (pn.func ? "OCTAVE RANGE" : "ACCENT RATE") : k == KN_TIME ? (pn.func ? "VELOCITY" : "TIMING") : k == KN_FX ? (pn.func ? "EFX LEVEL" : pn.fx ? "CHORUS RATE" : "REVERB TIME") : k == KN_VOL ? "VOLUME" : "LOW BOOST";
}
static int kn_two(uint32_t k) { uint32_t p = kn_prm(k); return p == PT_CUT || p == PT_RES || p == PT_ATK || p == PT_DEC || p == PT_REL || p == PT_PAN; }     /* from the middle both ways */
static void pn_knob(uint32_t k, uint32_t v)
{
    uint32_t p = kn_prm(k);
    if (v > 127u) v = 127;
    if (p < NPT) { sq_knob(pn.part, p, v); if (kn_two(k)) tell_s(kn_name(k), (int32_t)v - 64); else telln(kn_name(k), (int32_t)v); return; }
    if (k == KN_ACC) { if (pn.func) { P.arp[AP_OCT] = (uint8_t)(61u + v * 6u / 127u); tell_s("OCTAVE RANGE", (int32_t)P.arp[AP_OCT] - 64); } else { P.arp[AP_ACC] = (uint8_t)(v * 100u / 127u); telln("ACCENT RATE", P.arp[AP_ACC]); } }
    else if (k == KN_TIME) { P.qz[pn.func ? QP_VEL : QP_TIME] = (uint8_t)(v * 100u / 127u); sq_stale = 1; telln(kn_name(k), P.qz[pn.func ? QP_VEL : QP_TIME]); }
    else if (k == KN_FX) { sq_fx(pn.func ? (pn.fx ? FP_CHOL : FP_REVL) : pn.fx ? FP_CHOR : FP_REVT, v); telln(kn_name(k), (int32_t)v); }
    else if (k == KN_VOL) { set.quiet = (uint8_t)(127u - v); set_t = plat_ms(); telln("VOLUME", (int32_t)v); return; }
    else { set.boost = (uint8_t)v; set_t = plat_ms(); telln("LOW BOOST", (int32_t)v); return; }
    sq_dirty = 1;
}

/* ------------------------------------------------------------ the value dial --- */
static int32_t turn(uint8_t *b, int32_t e, int32_t lo, int32_t hi) { *b = (uint8_t)clamp((int32_t)*b + e, lo, hi); sq_dirty = sq_stale = 1; return *b; }
static void page_show(void)
{
    uint8_t *q = P.part[pn.part];
    switch (pn.edit - ED_PAGE) {
    case 0: tell("ARP", STY_NM[P.arp[AP_STYLE]]); break;
    case 1: tell("GRID", RES_NM[P.qz[QP_RES]]); break;
    case 2: telln("GROOVE", P.qz[QP_TMPL] + 1); break;
    case 3: tell("SHUFFLE", P.qz[QP_RES] & 1u ? "1/16" : "1/8"); break;
    case 4: tell("REVERB", REV_NM[P.fx[FP_REV]]); break;
    case 5: telln("REVERB SEND", q[PT_REV]); break;
    case 6: tell("CHORUS", CHO_NM[P.fx[FP_CHO]]); break;
    case 7: telln("CHORUS SEND", q[PT_CHO]); break;
    case 8: tell("LFO WAVE", LW_NM[q[PT_LWAVE] % 6u]); break;
    case 9: case 10: case 11: telln(PG_NM[pn.edit - ED_PAGE], q[PT_LPIT + pn.edit - ED_PAGE - 9u]); break;
    case 12: telln("BEND RANGE", q[PT_BEND]); break;
    case 13: tell_s("KEY SHIFT", (int32_t)q[PT_KEY] - 64); break;
    case 14: tell_s("ARP OCTAVE", (int32_t)P.arp[AP_OCT] - 64); break;
    default: { static const char *const M[4] = {"OFF", "ALWAYS", "REC", "PLAY+REC"}; static const char *const S[3] = {"SPEAKER AUTO", "SPEAKER ON", "SPEAKER OFF"};
               if (pn.field == 0) tell("METRONOME", M[set.metro & 3u]); else if (pn.field == 1u) telln("PAD VELOCITY", set.vel); else if (pn.field == 2u) tell("SYNC OUT", set.sync_out ? "ON" : "OFF"); else if (pn.field == 3u) tell(S[set.speaker % 3u], ""); else if (pn.field == 4u) tell("FINISH", set.fin & 1u ? "OFF" : "ON"); else tell("VOICED", (set.fin >> 4 & 3u) == 1u ? "SPEAKER" : (set.fin >> 4 & 3u) ? "FLAT" : "AUTO"); break; }
    }
}
static void cmd_show(void)
{
    uint32_t c = pn.edit - ED_CMD;
    char t[24], n[8];
    static const char *const F[4] = {"FROM", "TO", "BY", "AT"};
    t[0] = 0;
    if (c == 0u) { static const char *const Q[3] = {"COPY FROM", "COPY TO", "COPY AT"}; tell(Q[pn.field % 3u], pn.field < 2u ? PART_NM[pn.v[pn.field] & 7] : (itoa_(pn.v[2], n), n)); return; }
    if (c == 1u) { pat3((int32_t)NFACT + pn.v[0], n); tell("WRITE TO", n); return; }
    if (c == 14u) { itoa_(pn.v[0] + 1, n); tell("REGISTER ON PAD", n); return; }
    if (c == 15u || c == 10u || c == 11u) { tell(CMD_NM[c], "? ENTER"); return; }
    if (c == 12u) { telln("LENGTH", pn.v[0]); return; }
    if (c == 13u) { itoa_(pn.v[0], n); cat(n, "/4"); tell("BEAT", n); return; }
    cat(t, CMD_NM[c]); cat(t, " "); cat(t, c == 2u ? (pn.field ? "BARS" : "AT") : F[pn.field]); cat(t, " ");
    if (pn.field == 2u) sgn(pn.v[2], n); else itoa_(pn.v[pn.field], n);
    cat(t, n); tell(t, "");
}
static void cmd_open(uint32_t c)
{
    pn.edit = (uint8_t)(ED_CMD + c); pn.field = 0; pn.v[0] = 1; pn.v[1] = P.meas; pn.v[2] = 0;
    if (c == 0u) { pn.v[0] = pn.part; pn.v[1] = pn.part; pn.v[2] = 1; }
    if (c == 1u) { pn.v[0] = ui.pat >= (int32_t)NFACT && ui.pat < (int32_t)NPAT ? ui.pat - (int32_t)NFACT : 0; }
    if (c == 2u) { pn.v[0] = P.meas + 1; pn.v[1] = 1; }
    if (c == 3u) pn.v[1] = 1;
    if (c == 12u) pn.v[0] = P.meas;
    if (c == 13u) pn.v[0] = P.beat;
    if (c == 14u) pn.v[0] = 0;
    cmd_show();
}
static uint32_t cmd_fields(uint32_t c) { return c == 0u ? 3u : c == 2u || c == 3u || c == 4u ? 2u : c >= 5u && c <= 9u ? 3u : 1u; }
static void cmd_turn(int32_t e)
{
    uint32_t c = pn.edit - ED_CMD, f = pn.field;
    int32_t lo = 1, hi = MEAS_MAX;
    if (c == 0u) { lo = f < 2u ? 0 : 1; hi = f < 2u ? 7 : P.meas; }
    else if (c == 1u) { lo = 0; hi = (int32_t)NUSER - 1; }
    else if (c == 2u) hi = f ? (int32_t)MEAS_MAX - P.meas : P.meas + 1;
    else if (c == 13u) { lo = 2; hi = 4; }
    else if (c == 14u) { lo = 0; hi = 15; }
    else if (c == 12u) hi = MEAS_MAX;
    else if (f == 2u) { lo = c == 5u ? -24 : -99; hi = c == 5u ? 24 : 99; if (c == 9u) lo = 0; }
    else hi = P.meas;
    if (hi < lo) hi = lo;
    pn.v[f] = clamp(pn.v[f] + e, lo, hi);
    cmd_show();
}
static void cmd_do(void)
{
    uint32_t c = pn.edit - ED_CMD, bar = P.beat * PPQ, a, b;
    int r = 0;
    char t[8];
    if (pn.v[1] < pn.v[0] && c != 0u && c != 2u && cmd_fields(c) > 1u) pn.v[1] = pn.v[0];
    a = (uint32_t)(pn.v[0] - 1) * bar; b = (uint32_t)pn.v[1] * bar;
    switch (c) {
    case 0: {                                                    /* one part's notes over another's */
        uint32_t i, from = (uint32_t)pn.v[0], to = (uint32_t)pn.v[1], at = (uint32_t)(pn.v[2] - 1) * bar, len = pat_ticks(&P);
        if (from == to && !at) break;
        if (from != to) (void)sq_edit(ED_ERASE, to, at, len, 0);
        for (i = 0; i < NEV && r >= 0; i++) { uint32_t e = P.ev[i]; if (e != EV_FREE && EV_P(e) == from && EV_T(e) + at < len && !(from == to && EV_T(e) >= at)) r = sq_put(EV_T(e) + at, to, EV_KIND(e), EV_K(e), EV_V(e), P.gate[i]); }
        if (from && to) { memcpy(P.part[to], P.part[from], NPT); reload = 1; }
        break; }
    case 1: r = save_to((uint32_t)pn.v[0]); if (r == 0) { pat3((int32_t)NFACT + pn.v[0], t); pn.edit = 0; tell("WRITTEN", t); return; } break;
    case 2: r = sq_edit(ED_INS, 8, a, a, pn.v[1]); break;
    case 3: if ((uint32_t)(pn.v[1] - pn.v[0] + 1) >= P.meas) { tell("KEEP ONE BAR", ""); return; } r = sq_edit(ED_DEL, 8, a, b, 0); break;
    case 4: r = sq_edit(ED_ERASE, pn.part, a, b, 0); break;
    case 5: r = sq_edit(ED_TRANS, pn.part, a, b, pn.v[2]); break;
    case 6: r = sq_edit(ED_VEL, pn.part, a, b, pn.v[2]); break;
    case 7: r = sq_edit(ED_GATE, pn.part, a, b, pn.v[2]); break;
    case 8: r = sq_edit(ED_SHIFT, pn.part, a, b, pn.v[2]); break;
    case 9: r = sq_edit(ED_THIN, pn.part, a, b, pn.v[2]); break;
    case 10: r = sq_edit(ED_QUANT, 8, 0, 0xFFFFFFu, 0); break;
    case 11: r = sq_edit(ED_KNOBS, pn.part, 0, 0xFFFFFFu, 0); break;
    case 12: {                                                   /* longer: what is there goes on repeating */
        uint32_t i, was = pat_ticks(&P), len, t;
        P.meas = (uint8_t)pn.v[0]; len = pat_ticks(&P);
        for (i = 0; i < NEV; i++) if (P.ev[i] != EV_FREE && EV_T(P.ev[i]) >= was) P.ev[i] = EV_FREE;          /* left over from when it was longer */
        for (t = was; t < len && r >= 0; t += was) for (i = 0; i < NEV && r >= 0; i++) { uint32_t e = P.ev[i]; if (e != EV_FREE && EV_T(e) < was && EV_T(e) + t < len) r = sq_put(EV_T(e) + t, EV_P(e), EV_KIND(e), EV_K(e), EV_V(e), P.gate[i]); }
        sq_dirty = sq_stale = 1; break; }
    case 13: P.beat = (uint8_t)pn.v[0]; sq_dirty = sq_stale = 1; break;
    case 14:                                                     /* the part in hand, as the pattern was saved */
        if (ui.pat >= (int32_t)NPAT) { tell("WRITE IT FIRST", ""); return; }
        sets.r[pn.rset][pn.v[0]].pat = (uint8_t)ui.pat; sets.r[pn.rset][pn.v[0]].part = pn.part; sets_t = plat_ms(); rps_fill(1u << pn.v[0]); break;
    default: sq_play(0); { uint32_t f = plat_lock(); sq_defaults(&P); plat_unlock(f); } sq_dirty = sq_stale = 1; reload = 1; break;
    }
    pn.edit = 0;
    tell(r < 0 ? "NO ROOM" : "DONE", "");
}
static void tone_step(int32_t e)
{
    uint8_t *q = P.part[pn.part];
    int32_t n = (int32_t)(q[PT_TONE] | (uint32_t)q[PT_TONEH] << 7);
    n = clamp((pn.part ? (int32_t)vc_place((uint32_t)n) : n) + e, 0, (int32_t)(pn.part ? vc_ntones() : vc_nkits()) - 1); if (pn.part) n = (int32_t)vc_placed((uint32_t)n);
    sq_knob(pn.part, PT_TONEH, (uint32_t)n >> 7); sq_knob(pn.part, PT_TONE, (uint32_t)n & 127u);
    tell(pn.part ? vc_tone((uint32_t)n, 0) : vc_kit((uint32_t)n), "");
}
static void pn_dial(int32_t e)
{
    uint8_t *q = P.part[pn.part];
    if (pn.held_tr) { sq_trans = (int8_t)clamp(sq_trans + e, -24, 24); pn.held_tr = 2; tell_s("TRANSPOSE", sq_trans); return; }
    if (pn.edit >= ED_CMD) { cmd_turn(e); return; }
    if (pn.edit) {
        switch (pn.edit - ED_PAGE) {
        case 0: turn(&P.arp[AP_STYLE], e, 0, NSTYLE - 1); break;
        case 1: turn(&P.qz[QP_RES], e, 0, 6); P.qz[QP_TYPE] = QZ_GRID; break;
        case 2: turn(&P.qz[QP_TMPL], e, 0, NGROOVE - 1); P.qz[QP_TYPE] = QZ_GROOVE; break;
        case 3: P.qz[QP_RES] = e > 0; P.qz[QP_TYPE] = QZ_SHUFFLE; sq_dirty = sq_stale = 1; break;
        case 4: sq_fx(FP_REV, (uint32_t)clamp(P.fx[FP_REV] + (e > 0 ? 1 : -1), 0, 7)); break;
        case 5: sq_knob(pn.part, PT_REV, (uint32_t)clamp(q[PT_REV] + e * 2, 0, 127)); break;
        case 6: sq_fx(FP_CHO, (uint32_t)clamp(P.fx[FP_CHO] + (e > 0 ? 1 : -1), 0, 7)); break;
        case 7: sq_knob(pn.part, PT_CHO, (uint32_t)clamp(q[PT_CHO] + e * 2, 0, 127)); break;
        case 8: sq_knob(pn.part, PT_LWAVE, (uint32_t)clamp(q[PT_LWAVE] + (e > 0 ? 1 : -1), 0, 5)); break;
        case 9: case 10: case 11: pn.ldst = (uint8_t)(PT_LPIT + pn.edit - ED_PAGE - 9u); sq_knob(pn.part, pn.ldst, (uint32_t)clamp(q[pn.ldst] + e * 2, 0, 127)); break;
        case 12: sq_knob(pn.part, PT_BEND, (uint32_t)clamp(q[PT_BEND] + e, 0, 24)); break;
        case 13: sq_knob(pn.part, PT_KEY, (uint32_t)clamp(q[PT_KEY] + e, 40, 88)); break;
        case 14: turn(&P.arp[AP_OCT], e > 0 ? 1 : -1, 61, 67); break;
        default: if (pn.field == 0) set.metro = (uint8_t)clamp(set.metro + (e > 0 ? 1 : -1), 0, 3); else if (pn.field == 1u) set.vel = (uint8_t)clamp(set.vel + e, 0, 127); else if (pn.field == 2u) set.sync_out = e > 0; else if (pn.field == 3u) set.speaker = (uint8_t)clamp(set.speaker + (e > 0 ? 1 : -1), 0, 2); else if (pn.field == 4u) set.fin = (uint8_t)((set.fin & ~1u) | (e < 0)); else set.fin = (uint8_t)((set.fin & 1u) | (uint32_t)clamp((int32_t)(set.fin >> 4 & 3u) + (e > 0 ? 1 : -1), 0, 2) << 4); set_t = plat_ms(); break;
        }
        page_show();
        return;
    }
    switch (pn.sel) {
    case SL_TEMPO: { char t[12]; P.bpm10 = (uint16_t)clamp((int32_t)P.bpm10 + e * (shifted_() ? 1 : 10), 200, 2400); sq_dirty = 1; vc_fx(P.fx, P.bpm10); itoa_(P.bpm10 / 10, t); cat(t, "."); { char u[2] = {(char)('0' + P.bpm10 % 10u), 0}; cat(t, u); } tell("TEMPO", t); break; }
    case SL_PSET: pn.pset = (uint8_t)clamp(pn.pset + e, 0, (int32_t)NSETS - 1); telln("PATTERN SET", pn.pset + 1); break;
    case SL_PTN: if (pn.song) { pn.song = (uint8_t)clamp(pn.song + e, 1, (int32_t)NSONG); pn.songat = 0; telln("SONG", pn.song); } else pat_ask(clamp(ui.want + e, 0, (int32_t)NPAT - 1)); break;
    case SL_RSET: pn.rset = (uint8_t)clamp(pn.rset + e, 0, (int32_t)NSETS - 1); rps_fill(0xFFFFu); telln("RPS SET", pn.rset + 1); break;
    default: tone_step(e); break;
    }
}

/* ------------------------------------------------------------ step recording --- */
static uint32_t scl(void) { return SCL[pn.scale & 3u]; }
static uint32_t win(void) { return pn.scale == 0u || pn.scale == 2u ? 2u * PPQ : (uint32_t)P.beat * PPQ; }     /* what the sixteen pads cover */
static void step_go(int32_t t) { int32_t len = (int32_t)pat_ticks(&P); char a[24], n[8]; pn.spos = (uint32_t)((t % len + len) % len); a[0] = 0; itoa_((int32_t)(pn.spos / (P.beat * PPQ)) + 1, n); cat(a, n); cat(a, "-"); itoa_((int32_t)(pn.spos % (P.beat * PPQ) / PPQ) + 1, n); cat(a, n); cat(a, "-"); itoa_((int32_t)(pn.spos % PPQ), n); cat(a, n); tell("STEP", a); }
static void step_key(uint32_t key, int down)                     /* parts 1..7: a chord goes in when its last key is up */
{
    static const uint8_t GT[4] = {50, 80, 100, 100};
    uint32_t i, g;
    if (down) { if (!pn.sdown) pn.sn = 0; pn.sdown++; if (pn.sn < 8u) pn.sk[pn.sn++] = (uint8_t)key; return; }
    if (pn.sdown && --pn.sdown == 0 && pn.sn) {
        g = scl() * GT[pn.gate & 3u] / 100u;
        for (i = 0; i < 8u; i++) pn.slast[i] = -1;
        for (i = 0; i < pn.sn; i++) { int s = sq_find(pn.spos, pn.spos + 1u, pn.part, pn.sk[i]); if (s >= 0) P.ev[s] = EV_FREE; s = sq_put(pn.spos, pn.part, 0, pn.sk[i], pn.vel, gate_of(g)); if (s < 0) { tell("PATTERN FULL", ""); return; } pn.slast[i] = (int16_t)s; }
        pn.slen = scl();
        step_go((int32_t)(pn.spos + scl()));
    }
}
static void step_pad(uint32_t pad)                               /* the rhythm part: the pads are the steps */
{
    uint32_t t = pn.spos / win() * win() + pad * scl();
    int s;
    if (pad * scl() >= win() || t >= pat_ticks(&P)) return;
    if ((s = sq_find(t, t + scl(), 0, pn.drum)) >= 0) { P.ev[s] = EV_FREE; sq_dirty = sq_stale = 1; }
    else if (sq_put(t, 0, 0, pn.drum, pn.vel, 12) < 0) tell("PATTERN FULL", "");
}

/* --------------------------------------------------------------- the buttons --- */
static void rec_off(void) { pn.rec = RC_OFF; sq_rec = 0; sq_erase = 0; }
static void play_go(void)
{
    if (sq_playing()) { sq_play(0); rec_off(); return; }
    if (pn.song) song_go(1);
    if (pn.rec == RC_READY) { pn.rec = RC_ON; sq_rec = 1; sq_play(1); sq_count_in(1); tell("RECORDING", PART_NM[pn.part]); return; }
    sq_play(1);
}
static void part_to(uint32_t p) { pn.part = (uint8_t)(p & 7u); if (P.arp[AP_PART] != pn.part && P.arp[AP_ON] && pn.part) { P.arp[AP_PART] = pn.part; sq_dirty = 1; } tell(PART_NM[pn.part], pn.part ? vc_tone(P.part[pn.part][PT_TONE] | (uint32_t)P.part[pn.part][PT_TONEH] << 7, 0) : ""); }
static void pn_pad(uint32_t i, int down, uint32_t vel)
{
    uint32_t sh = (uint32_t)shifted_();
    if (!down) {
        if (!(pn.pads >> i & 1u)) return;
        pn.pads &= (uint16_t)~(1u << i);
        if (pn.pwas[i] == 1u) { play_(pn.ppart[i], pn.pkey[i], 0, 0); plat_midi_send(0x08u | (0x80u | (pn.ppart[i] ? pn.ppart[i] - 1u : 9u)) << 8 | (uint32_t)pn.pkey[i] << 16, TO_USB); }
        if (pn.pwas[i] == 2u) sq_rps(i, 0);
        if (pn.pwas[i] == 3u) step_key(pn.pkey[i], 0);
        pn.pwas[i] = 0;
        return;
    }
    pn.pads |= (uint16_t)(1u << i); pn.pwas[i] = 0;
    if (pn.held_rps) { pn.held_rps = 2; if (ui.pat >= (int32_t)NPAT) { tell("WRITE IT FIRST", ""); return; } sets.r[pn.rset][i].pat = (uint8_t)ui.pat; sets.r[pn.rset][i].part = pn.part; sets_t = plat_ms(); rps_fill(1u << i); telln("PHRASE ON PAD", (int32_t)i + 1); return; }
    if (sh && pn.rec == RC_STEP && !pn.part) { pn.drum = (uint8_t)clamp(59 + (int32_t)i + 12 * pn.oct[0], 0, 127); hear_(0, pn.drum, 100); telln("INSTRUMENT", pn.drum); return; }
    if (sh && pn.func) { cmd_open(i); return; }
    if (sh) { pn.edit = (uint8_t)(ED_PAGE + i); if (i == 15u) pn.field = 0; page_show(); return; }
    if (pn.set == SET_PTN) { uint32_t n = sets.p[pn.pset][i]; if (n < NPAT) { pn.song = 0; pat_ask((int32_t)n); } return; }
    if (pn.set == SET_RPS) { sq_rps(i, 1); pn.pwas[i] = 2; return; }
    if (pn.rec == RC_STEP && !pn.part) { step_pad(i); return; }
    {
        int32_t k = clamp(59 + (int32_t)i + 12 * oct_(), 0, 127);
        if (pn.rec == RC_STEP) { step_key((uint32_t)k, 1); hear_(pn.part, (uint32_t)k, pn.vel); pn.pkey[i] = (uint8_t)k; pn.pwas[i] = 3; return; }
        if (!pn.part) pn.drum = (uint8_t)k;
        pn.pkey[i] = (uint8_t)k; pn.ppart[i] = pn.part; pn.pwas[i] = 1;
        if (set.vel) vel = set.vel;
        if (sq_erase) return;
        play_(pn.part, (uint32_t)k, vel ? vel : 1u, 1);
        plat_midi_send(0x09u | (0x90u | (pn.part ? pn.part - 1u : 9u)) << 8 | (uint32_t)k << 16 | (vel ? vel : 1u) << 24, TO_USB);
    }
}
static void pn_button(uint32_t b, int down)
{
    uint32_t sh = (uint32_t)shifted_(), i, bar = P.beat * PPQ;
    static const char *const QT[4] = {"OFF", "GRID", "GROOVE", "SHUFFLE"};
    ui.redraw = 1;
    if (b >= BT_PAD) { pn_pad(b - BT_PAD, down, 100); return; }
    if (!down) {
        if (b == BT_TRANS) { if (pn.held_tr == 1u && !pn.erase) { sq_trans = 0; tell("TRANSPOSE", "0"); } pn.held_tr = 0; pn.erase = 0; sq_erase = 0; }
        if (b == BT_RPSS) { if (pn.held_rps == 1u) { pn.set = pn.set == SET_RPS ? SET_NONE : SET_RPS; if (pn.set != SET_RPS) for (i = 0; i < NPAD; i++) sq_rps(i, 0); tell("RPS", pn.set ? "ON THE PADS" : "OFF"); } pn.held_rps = 0; }
        return;
    }
    if (b >= BT_PART && b < BT_PART + 8u) {
        i = b - BT_PART;
        if (pn.rec == RC_STEP && pn.part && pn.how == HOW_SEL && sh) { static const uint8_t V[4] = {20, 64, 100, 127}; if (i < 4u) { pn.vel = V[i]; telln("STEP VELOCITY", pn.vel); } else { static const char *const G[4] = {"STACCATO", "NORMAL", "TENUTO", "TENUTO"}; pn.gate = (uint8_t)(i - 4u); tell("STEP GATE", G[i - 4u]); } return; }
        if (sq_rec && pn.erase) { sq_erase = (uint8_t)(i + 1u); return; }
        switch (pn.how) {
        case HOW_SEL: part_to(i); break;
        case HOW_MUTE: sq_mute ^= (uint8_t)(1u << i); tell(sq_mute >> i & 1u ? "MUTED" : "ON", PART_NM[i]); break;
        case HOW_RHY: sq_rmute ^= (uint8_t)(1u << i); tell(sq_rmute >> i & 1u ? "MUTED" : "ON", DG_NM[i]); break;
        default: P.qz[QP_MASK] ^= (uint8_t)(1u << i); sq_dirty = sq_stale = 1; tell(P.qz[QP_MASK] >> i & 1u ? "NOT QUANTIZED" : "QUANTIZED", PART_NM[i]); break;
        }
        return;
    }
    switch (b) {
    case BT_ARP: P.arp[AP_ON] ^= 1u; if (P.arp[AP_ON] && pn.part) P.arp[AP_PART] = pn.part; sq_dirty = 1; if (!P.arp[AP_ON]) sq_arp_drop(); tell("ARPEGGIO", P.arp[AP_ON] ? STY_NM[P.arp[AP_STYLE]] : "OFF"); break;
    case BT_QTYPE: P.qz[QP_TYPE] = (uint8_t)((P.qz[QP_TYPE] + 1u) & 3u); sq_dirty = sq_stale = 1; tell("QUANTIZE", QT[P.qz[QP_TYPE]]); break;
    case BT_FX: pn.fx ^= 1u; tell("EFFECT", pn.fx ? CHO_NM[P.fx[FP_CHO]] : REV_NM[P.fx[FP_REV]]); break;
    case BT_RND: i = pn.func ? PT_PORTA : PT_RND; sq_knob(pn.part, i, !P.part[pn.part][i]); tell(pn.func ? "PORTAMENTO" : "RANDOM PAN", P.part[pn.part][i] ? "ON" : "OFF"); break;
    case BT_LFO: pn.lfo ^= 1u; tell("LFO KNOB", pn.lfo ? "RATE" : kn_name(KN_LFO)); break;
    case BT_ENV: pn.env ^= 1u; tell("ENVELOPE KNOB", pn.env ? "ATTACK" : "DECAY"); break;
    case BT_PSEL: pn.how = sh ? HOW_QSEL : HOW_SEL; tell(sh ? "QUANTIZE SELECT" : "PART SELECT", ""); break;
    case BT_PMUTE: if (sh) { sq_mute = sq_mute == 255u ? 0 : 255; tell("ALL PARTS", sq_mute ? "MUTED" : "ON"); } else { pn.how = HOW_MUTE; tell("PART MUTE", ""); } break;
    case BT_RMUTE: pn.how = HOW_RHY; tell("RHYTHM MUTE", ""); break;
    case BT_OCTD: case BT_OCTU: { int8_t *o = &pn.oct[pn.part != 0]; *o = (int8_t)clamp(*o + (b == BT_OCTU ? 1 : -1), -4, 4); tell_s("OCTAVE", *o); break; }
    case BT_TRANS: if (sh) { pn.erase = 1; pn.held_tr = 1; tell("ERASE", "HOLD A PART"); } else pn.held_tr = 1; break;
    case BT_PTNS: pn.set = pn.set == SET_PTN ? SET_NONE : SET_PTN; tell("PATTERN SET", pn.set ? "ON THE PADS" : "OFF"); break;
    case BT_RPSS: pn.held_rps = 1; break;
    case BT_MODE: pn.song = pn.song ? 0 : 1; pn.songat = 0; pn.sel = SL_PTN; tell(pn.song ? "SONG MODE" : "PATTERN MODE", ""); break;
    case BT_SELL: case BT_SELR:
        if (pn.edit >= ED_CMD) { uint32_t n = cmd_fields(pn.edit - ED_CMD); pn.field = (uint8_t)((pn.field + (b == BT_SELR ? 1u : n - 1u)) % n); cmd_show(); break; }
        if (pn.edit == ED_PAGE + 15u) { pn.field = (uint8_t)((pn.field + (b == BT_SELR ? 1u : 5u)) % 6u); page_show(); break; }
        { static const char *const SN[NSL] = {"TEMPO", "PATTERN SET", "PATTERN", "RPS SET", "TONE"}; pn.edit = 0; pn.sel = (uint8_t)((pn.sel + (b == BT_SELR ? 1u : NSL - 1u)) % NSL); tell(pn.sel == SL_PTN && pn.song ? "SONG" : SN[pn.sel], ""); }
        break;
    case BT_BWD:
        if (pn.rec == RC_STEP) {
            if (sh) { for (i = 0; i < 8u; i++) if (pn.slast[i] >= 0) { P.ev[pn.slast[i]] = EV_FREE; pn.slast[i] = -1; sq_dirty = sq_stale = 1; } step_go((int32_t)pn.spos - (int32_t)scl()); }
            else if (!pn.part) step_go((int32_t)(pn.spos / win() * win()) - (int32_t)win());
            else { int any = 0; for (i = 0; i < 8u; i++) if (pn.slast[i] >= 0) { P.gate[pn.slast[i]] = (uint8_t)gate_of(gate_ticks(P.gate[pn.slast[i]]) + scl()); any = 1; } sq_dirty = sq_stale = 1; step_go((int32_t)pn.spos + (any ? (int32_t)scl() : -(int32_t)scl())); if (any) tell("TIE", ""); }
            break;
        }
        i = sq_tick(); sq_locate(i % bar > 24u || i < bar ? i / bar * bar : i / bar * bar - bar); telln("MEASURE", (int32_t)(sq_tick() / bar) + 1); break;
    case BT_FWD:
        if (pn.rec == RC_STEP) { for (i = 0; i < 8u; i++) pn.slast[i] = -1; step_go(pn.part ? (int32_t)(pn.spos + scl()) : (int32_t)(pn.spos / win() * win() + win())); break; }
        i = (sq_tick() / bar + 1u) * bar; sq_locate(i < pat_ticks(&P) ? i : 0u); telln("MEASURE", (int32_t)(sq_tick() / bar) + 1); break;
    case BT_REC:
        if (sq_playing() && pn.rec != RC_STEP) { sq_rec = !sq_rec; pn.rec = sq_rec ? RC_ON : RC_OFF; tell(sq_rec ? "RECORDING" : "PLAYING", sq_rec ? PART_NM[pn.part] : ""); }
        else if (pn.rec == RC_OFF) { pn.rec = RC_READY; tell("REC", "PRESS PLAY"); }
        else if (pn.rec == RC_READY) { pn.rec = RC_STEP; for (i = 0; i < 8u; i++) pn.slast[i] = -1; pn.sdown = 0; step_go(0); tell("STEP REC", SCL_NM[pn.scale]); }
        else { rec_off(); tell("REC OFF", ""); }
        break;
    case BT_STOP: if (sq_playing()) { sq_play(0); ui.want = ui.pat; next_drop(); } else sq_locate(0); rec_off(); pn.songat = 0; break;
    case BT_PLAY: play_go(); break;
    case BT_ENTER: if (pn.edit >= ED_CMD) cmd_do(); else if (pn.edit) { pn.edit = 0; tell("SET", ""); } else if (sq_dirty) cmd_open(1); break;
    case BT_EXIT: pn.edit = 0; pn.set = SET_NONE; pn.func = 0; pn.shift = 0; if (pn.rec == RC_STEP || pn.rec == RC_READY) rec_off(); line[0] = 0; break;
    case BT_SCALE: if (pn.func) { set.metro = (uint8_t)((set.metro + 1u) & 3u); set_t = plat_ms(); pn.edit = ED_PAGE + 15; pn.field = 0; page_show(); pn.edit = 0; } else if (pn.rec) { pn.scale = (uint8_t)((pn.scale + 1u) & 3u); tell("SCALE", SCL_NM[pn.scale]); } else { char t[12]; itoa_((int32_t)(sq_tick() / bar) + 1, t); cat(t, " OF "); { char u[6]; itoa_(P.meas, u); cat(t, u); } tell("MEASURE", t); } break;
    case BT_FUNC: pn.func ^= 1u; tell("KNOBS", pn.func ? "SECOND ROW" : "FIRST ROW"); break;
    case BT_SHIFT: pn.shift ^= 1u; break;
    case BT_TAP: {
        uint32_t t = plat_ms(), n = 1, d;
        for (i = 3; i; i--) pn.tap[i] = pn.tap[i - 1u];
        pn.tap[0] = t;
        while (n < 4u && pn.tap[n] && pn.tap[n - 1u] - pn.tap[n] < 2000u) n++;
        if (n > 1u && (d = (pn.tap[0] - pn.tap[n - 1u]) / (n - 1u)) > 200u) { P.bpm10 = (uint16_t)clamp((int32_t)(600000u / d), 200, 2400); sq_dirty = 1; vc_fx(P.fx, P.bpm10); telln("TEMPO", P.bpm10 / 10); }
        break; }
    default: break;
    }
}

/* ------------------------------------------------------- lamps and display --- */
static uint32_t lamps_b, lamps_p;                                /* a bit a button (BT_ARP .. BT_TAP), parts 0..7 in lamps_p's high half, pads in its low */
static uint32_t pn_now(void) { return sq_playing() && !sq_count() ? sq_tick() : 0xFFFFu; }
static void pn_lamps(void)
{
    uint32_t b = 0, p = 0, i, t = sq_tick(), beat = sq_playing() && t % PPQ < 24u, blink = plat_ms() >> 8 & 1u, lv;
#define L(x, c) if (c) b |= 1u << (x)
    L(BT_ARP, P.arp[AP_ON]); L(BT_QTYPE, P.qz[QP_TYPE]); L(BT_FX, 1); L(BT_RND, P.part[pn.part][pn.func ? PT_PORTA : PT_RND]); L(BT_LFO, pn.lfo); L(BT_ENV, pn.env);
    L(BT_PSEL, pn.how == HOW_SEL || (pn.how == HOW_QSEL && blink)); L(BT_PMUTE, pn.how == HOW_MUTE); L(BT_RMUTE, pn.how == HOW_RHY); L(BT_TRANS, sq_trans || pn.held_tr); L(BT_PTNS, pn.set == SET_PTN); L(BT_RPSS, pn.set == SET_RPS || pn.held_rps);
    L(BT_REC, pn.rec == RC_ON || (pn.rec && blink)); L(BT_PLAY, sq_playing() ? beat || !sq_count() : 0); L(BT_FUNC, pn.func && blink); L(BT_SHIFT, shifted_()); L(BT_MODE, pn.song); L(BT_ENTER, pn.edit && blink); L(BT_SCALE, 1); L(BT_TAP, beat);
#undef L
    lv = vc_level();
    for (i = 0; i < 8u; i++) {
        uint32_t x = pn.how == HOW_SEL ? pn.part == i : pn.how == HOW_MUTE ? !(sq_mute >> i & 1u) : pn.how == HOW_RHY ? !(sq_rmute >> i & 1u) : !(P.qz[QP_MASK] >> i & 1u);
        if (pn.how == HOW_SEL && pn.part != i && lv >> i & 1u && sq_playing()) x = 1;
        if (x) p |= 1u << (16u + i);
    }
    if (pn.set == SET_PTN) { for (i = 0; i < 16u; i++) if (sets.p[pn.pset][i] == ui.pat || (sets.p[pn.pset][i] == ui.want && blink)) p |= 1u << i; }
    else if (pn.set == SET_RPS || pn.held_rps) p |= sq_rps_on();
    else if (pn.rec == RC_STEP && !pn.part) {
        uint32_t w = pn.spos / win() * win(), n = pn_now();
        for (i = 0; i * scl() < win() && i < 16u; i++) { uint32_t a = w + i * scl(); uint32_t x = sq_find(a, a + scl(), 0, pn.drum) >= 0; if (n >= a && n < a + scl()) x ^= 1u; if (x) p |= 1u << i; }
    } else {
        p |= pn.pads;
        if (pn.rec == RC_STEP) { if (blink) p |= 1u << (pn.spos % win() / scl() & 15u); }
        else if (sq_playing() && !pn.pads) { uint32_t s = t / 24u & 15u; p ^= 1u << s; }
    }
    lamps_b = b; lamps_p = p;
}
static void pn_text(void)                                        /* the two halves of the display */
{
    uint32_t n = P.part[pn.part][PT_TONE] | (uint32_t)P.part[pn.part][PT_TONEH] << 7, c = 0;
    if (pn.edit >= ED_CMD) { cur3[0] = 'E'; two(pn.edit - ED_CMD + 1u, cur3 + 1); three(pn.v[pn.field], nxt3); return; }
    if (pn.edit) {
        static const uint8_t PV[16] = {0, 0, 0, 0, 0, PT_REV, 0, PT_CHO, PT_LWAVE, PT_LPIT, PT_LFLT, PT_LAMP, PT_BEND, PT_KEY, 0, 0};
        uint32_t e = pn.edit - ED_PAGE; int32_t v = PV[e] ? P.part[pn.part][PV[e]] : e == 0 ? P.arp[AP_STYLE] + 1 : e == 1u || e == 3u ? P.qz[QP_RES] + 1 : e == 2u ? P.qz[QP_TMPL] + 1 : e == 4u ? P.fx[FP_REV] + 1 : e == 6u ? P.fx[FP_CHO] + 1 : e == 14u ? P.arp[AP_OCT] - 64 : pn.field + 1;
        if (e == 13u) v -= 64;
        cur3[0] = 'P'; two(e + 1u, cur3 + 1); three(v, nxt3); return;
    }
    if (pn.rec == RC_STEP) { three((int32_t)(pn.spos / (P.beat * PPQ)) + 1, cur3); three((int32_t)(pn.spos % (P.beat * PPQ) / scl()) + 1, nxt3); return; }
    switch (pn.sel) {
    case SL_TEMPO: three(P.bpm10 / 10, cur3); nxt3[0] = '-'; nxt3[1] = ' '; nxt3[2] = (char)('0' + P.bpm10 % 10u); nxt3[3] = 0; break;
    case SL_PSET: cur3[0] = 'S'; two(pn.pset + 1u, cur3 + 1); pat3(ui.pat, nxt3); break;
    case SL_RSET: cur3[0] = 'r'; two(pn.rset + 1u, cur3 + 1); nxt3[0] = 'n'; nxt3[1] = '-'; nxt3[2] = (char)('0' + (uint32_t)__builtin_popcount(sq_rps_on())); nxt3[3] = 0; break;
    case SL_TONE: (void)vc_tone(n, &c); cur3[0] = pn.part ? 't' : 'd'; two(c + 1u, cur3 + 1); three((int32_t)(pn.part ? vc_place(n) : n) + 1, nxt3); break;
    default: if (pn.song) { cur3[0] = 'S'; two(pn.song, cur3 + 1); three(pn.songat + 1, nxt3); } else { pat3(ui.pat, cur3); pat3(ui.want == ui.pat && ui.pat + 1 < (int32_t)NPAT && !sq_playing() ? ui.pat : ui.want, nxt3); } break;
    }
}
