/* SPDX-License-Identifier: MPL-2.0 */
/* NEXT-8 on the FM-1: the patterns in flash, sets and songs, MIDI, the phone, the FM-1's own keys. Part of the unity build. */
#include "str.h"
#include "seq.h"
#include "voice.h"
#include "patterns.h"
#include "fastmath.h"
#include "dsp/out.h"
#include "dsp/spk.h"
#define P sq_pat
#define NPAT (NFACT + NUSER)
#define NSETS 30u
#define NSONG 10u
#define SONGLEN 100u
#define SET_MAGIC 0x3153384Eu
static struct { uint32_t magic; uint8_t speaker, vel, sync_out, metro, boost, quiet, fin, nf; } set;           /* fin: 1 without the finish, 16 and 32 the voicing: AUTO, for the loudspeaker, FLAT; nf: how many factory patterns there were when the sets were kept (0: 16) */
static uint32_t set_t, sets_t;                                   /* changed: to be kept a moment later */
static struct { uint32_t magic; uint8_t p[NSETS][NPAD]; struct { uint8_t pat, part; } r[NSETS][NPAD]; } sets;                      /* 255 an empty pad */
static struct { uint32_t magic; uint8_t s[NSONG][SONGLEN]; } song;                                                              /* 255 the end */
static pat_t P_next PLAT_POOL, scratch PLAT_POOL, coming PLAT_POOL;
static uint8_t told[sizeof(pat_t)] PLAT_POOL;                    /* what the phone has */
static int16_t delays[96960] PLAT_POOL;
static volatile uint8_t next_ready, came;
/* the settings, the sets and the songs are kept together, as one object */
#define KEEP (sizeof set + sizeof sets + sizeof song)
_Static_assert(KEEP <= PLAT_STORE_MAX, "one object of the store");
static void keep_save(void) { uint8_t *b = (uint8_t *)&scratch; memcpy(b, &set, sizeof set); memcpy(b + sizeof set, &sets, sizeof sets); memcpy(b + sizeof set + sizeof sets, &song, sizeof song); (void)plat_store_save(OBJ_SETTINGS, b, KEEP); set_t = sets_t = 0; }
static int keep_load(void) { uint8_t *b = (uint8_t *)&scratch; if (plat_store_load(OBJ_SETTINGS, b, KEEP) != (int)KEEP) return 0; memcpy(&set, b, sizeof set); memcpy(&sets, b + sizeof set, sizeof sets); memcpy(&song, b + sizeof set + sizeof sets, sizeof song); return 1; }
static uint8_t reload, spk_quiet, coming_ok;
static struct {
    char msg[2][24];
    uint32_t msg_until, keys, btn;
    uint8_t redraw, kon[NKEYS], knote[NKEYS], kpart[NKEYS];
    int32_t pat, want;
} ui;

static void cat(char *d, const char *s) { while (*d) d++; while (*s) *d++ = *s++; *d = 0; }
static void itoa_(int32_t v, char *b)
{
    char t[12]; int n = 0; uint32_t u = (uint32_t)(v < 0 ? -v : v);
    do t[n++] = (char)('0' + u % 10u); while ((u /= 10u) && n < 11);
    if (v < 0) *b++ = '-';
    while (n) *b++ = t[--n];
    *b = 0;
}
static void sgn(int32_t v, char *b) { if (v > 0) *b++ = '+'; itoa_(v, b); }

/* played by hand, from the main loop: the sound's interrupt waits a moment, or it would find a voice half begun */
static void play_(uint32_t p, uint32_t k, uint32_t v, int on) { uint32_t f = plat_lock(); sq_note(p, k, v, on); plat_unlock(f); }
static void hear_(uint32_t p, uint32_t k, uint32_t v) { uint32_t f = plat_lock(); vc_on(p, k, v); if (p) vc_off(p, k); plat_unlock(f); }

/* ---------------------------------------------------------------- patterns --- */
static uint32_t sum32(const uint8_t *p, uint32_t n) { uint32_t s = 0x811C9DC5u; while (n--) s = (s ^ *p++) * 16777619u; return s; }
#define SUM_AT 252u                                              /* the last four bytes before the events: a sum of the rest */
static const pat_t *user_pat(uint32_t s)
{
    const pat_t *d = (const pat_t *)(const void *)plat_data(USER_AT(s));
    uint32_t c;
    if (!d || d->magic != PAT_MAGIC) return 0;
    memcpy(&c, (const uint8_t *)d + SUM_AT, 4);
    return (sum32((const uint8_t *)d, SUM_AT) ^ sum32((const uint8_t *)d + 256, 3840)) == c ? d : 0;
}
static int pat_read(int32_t n, pat_t *p)
{
    uint32_t i;
    if (n < 0 || n >= (int32_t)NPAT) { sq_defaults(p); return -1; }
    if (n < (int32_t)NFACT) {                                    /* packed: tools/make_patterns.py, pack */
        const uint8_t *d = FACT_DATA + FACT[n];
        uint32_t m = (uint32_t)d[252] | (uint32_t)d[253] << 8, t = 0;
        uint8_t last[128];
        memcpy(p, d, 252); memset((uint8_t *)p + 252, 0, 4);
        for (i = 0; i < NEV; i++) p->ev[i] = EV_FREE;
        memset(p->gate, 0, NEV);
        memset(last, 0, sizeof last);
        for (d += 254, i = 0; i < m && i < NEV; i++) {
            uint32_t k, a;
            while (*d == 255u) { t += 255u; d++; }
            t += *d++; k = *d++; a = *d++;
            p->gate[i] = (k & 15u) == 15u ? *d++ : FACT_GATE[k & 15u];
            if (!(a & 128u)) last[a] = *d++;
            a &= 127u; p->ev[i] = t << 18 | (k >> 4) << 14 | a << 7 | last[a];
        }
    } else { const pat_t *u = user_pat((uint32_t)n - NFACT); if (!u) { sq_defaults(p); return -1; } memcpy(p, u, sizeof *p); }
    sq_sane(p);
    return 0;
}
static int next_cb(pat_t *p) { if (!next_ready) return 0; memcpy(p, &P_next, sizeof *p); next_ready = 0; came = 1; return 1; }        /* the audio, at a pattern's end */
static void pat_take(void)
{
    uint32_t f = plat_lock();
    next_ready = 0; P = P_next; came = 1; sq_sane(&P); sq_index(); sq_locate(0);
    { uint32_t i, k; for (i = 0; i < NPART; i++) for (k = 0; k < NPT; k++) sq_knob(i, k, P.part[i][k]); vc_fx(P.fx, P.bpm10); vc_loud(P.loud); }
    plat_unlock(f);
}
static void pat_ask(int32_t n) { ui.want = n; next_ready = 0; pat_read(n, &P_next); if (sq_playing()) next_ready = 1; else pat_take(); ui.redraw = 1; }
static void next_drop(void) { next_ready = 0; }
static int save_to(uint32_t s)
{
    uint32_t sec = USER_AT(s), i, c;
    if (s >= NUSER) return -1;
    scratch = P; scratch.magic = PAT_MAGIC;
    if (scratch.gate[518] == 0x41u && scratch.gate[519] == 0x54u) scratch.gate[519]++;            /* never what the update's loader takes for its record (plat.h, PLAT_XDATA1) */
    c = sum32((const uint8_t *)&scratch, SUM_AT) ^ sum32((const uint8_t *)&scratch + 256, 3840);
    memcpy((uint8_t *)&scratch + SUM_AT, &c, 4);
    if (plat_data_erase(sec)) return -1;
    for (i = 0; i < 4096u; i += 256u) if (plat_data_write(sec + i, (const uint8_t *)&scratch + i, 256u)) return -1;
    if (!user_pat(s)) return -1;
    ui.pat = ui.want = (int32_t)(s + NFACT); sq_dirty = 0;
    return 0;
}
static void song_go(int first);
static void rps_fill(uint32_t pads);
#include "panel.h"
static void rps_fill(uint32_t pads)                              /* the set's phrases, ready under the pads */
{
    uint32_t i;
    for (i = 0; i < NPAD; i++) if (pads >> i & 1u) {
        uint32_t n = sets.r[pn.rset][i].pat;
        if (n == 255u || pat_read((int32_t)n, &scratch)) sq_rps_load(i, 0, 0); else sq_rps_load(i, &scratch, sets.r[pn.rset][i].part & 7u);
    }
}
static void song_go(int first)                                   /* the next pattern is put ready while one plays */
{
    uint32_t s = pn.song - 1u, p = first ? 0u : pn.songat + 1u;
    if (!pn.song) return;
    if (p >= SONGLEN || song.s[s][p] == 255u) p = 0;
    if (song.s[s][p] >= NPAT) return;
    ui.want = song.s[s][p]; pn.songat = (uint8_t)p; next_ready = 0;
    pat_read(ui.want, &P_next);
    if (first && !sq_playing()) pat_take(); else next_ready = 1;
}
void app_say(const char *a, const char *b)
{
    uint32_t i;
    for (i = 0; i < 23u && a && a[i]; i++) ui.msg[0][i] = a[i];
    ui.msg[0][i] = 0;
    for (i = 0; i < 23u && b && b[i]; i++) ui.msg[1][i] = b[i];
    ui.msg[1][i] = 0;
    ui.msg_until = plat_ms() + 1200u; ui.redraw = 1;
}

/* ------------------------------------------------------------------- SysEx --- */
#define FQ 8192u
static uint8_t fq[FQ] PLAT_POOL;
static volatile uint32_t fq_w, fq_r;
static uint32_t fq_at, sxn;
static uint8_t fq_in, sx[300];
int app_sysex(const uint8_t *p, uint32_t n) { return n > 2u && p[0] == 0x7Du && p[1] == 0x4Eu && p[2] == 0x38u; }       /* ours, taken byte by byte below */
void app_sysex_byte(uint8_t b)           /* the USB interrupt */
{
    if (b == 0xF0u) { fq_at = fq_w; fq_in = 1; return; }
    if (!fq_in) return;
    if (fq_in == 1u) { if (b != 0x7Du) { fq_in = 0; return; } fq_in = 2; }
    if (fq_at + 1u - fq_r > FQ) { fq_in = 0; return; }           /* no room: the frame is let go, never half taken */
    fq[fq_at++ % FQ] = b;
    if (b == 0xF7u) { fq_in = 0; fq_w = fq_at; }
}
static int sysex_take(void)
{
    uint32_t r = fq_r, n = 0;
    if (r == fq_w) return 0;
    for (;;) { uint8_t b = fq[r++ % FQ]; if (b == 0xF7u) break; if (n < sizeof sx) sx[n++] = b; }
    fq_r = r; sxn = n;
    return 1;
}

/* ------------------------------------------------------------------- phone --- */
static uint32_t phone, ph_sync;          /* the USB session it said hello in; the bytes of a whole pattern sent */
static uint8_t ph_ack, ph_acked, ph_seen;
static uint32_t ph_hi;                   /* hellos: what has been told is told again */
#define PH_VER 1u
static int ph_on(void) { return phone && phone == plat_usb_session(); }
static uint32_t ph_head(uint8_t *f, uint8_t cmd) { f[0] = 0xF0; f[1] = 0x7D; f[2] = 0x4E; f[3] = 0x38; f[4] = cmd; return 5; }
static int ph_send(uint8_t *f, uint32_t n) { f[n++] = 0xF7; return plat_sysex_room() >= n + 8u && plat_sysex_send(f, n) == 0; }
static uint32_t ph_put(uint8_t *f, uint32_t n, uint32_t v) { f[n] = (uint8_t)(v >> 7 & 127u); f[n + 1u] = (uint8_t)(v & 127u); return n + 2u; }
static int ph_same(void) { return ph_sync >= sizeof P && memcmp((const uint8_t *)&P + 4, told + 4, sizeof P - 4u) == 0; }
static void ph_status(uint32_t now)
{
    static uint8_t last[80];
    static uint32_t at, sum;
    uint8_t f[96];
    uint32_t n = ph_head(f, 1), i, d = 0, m;
    int same = ph_same();
    pn_lamps(); pn_text();
    f[n++] = (uint8_t)((sq_playing() ? 1u : 0u) | (sq_rec ? 2u : 0u) | (sq_dirty ? 4u : 0u) | (sq_ext() ? 8u : 0u) | (same ? 16u : 0u) | (spk_quiet ? 32u : 0u) | (sq_count() ? 64u : 0u));
    for (i = 0; i < 3u; i++) { f[n++] = (uint8_t)cur3[i] & 127u; } for (i = 0; i < 3u; i++) { f[n++] = (uint8_t)nxt3[i] & 127u; }
    for (i = 0; i < 4u; i++) f[n++] = (uint8_t)(lamps_b >> 7u * i & 127u);
    for (i = 0; i < 4u; i++) f[n++] = (uint8_t)(lamps_p >> 7u * i & 127u);
    for (i = 0; i < NKN; i++) f[n++] = (uint8_t)kn_get(i);
    f[n++] = pn.sel; f[n++] = pn.how; f[n++] = (uint8_t)(pn.set | pn.func << 2 | pn.shift << 3 | pn.lfo << 4 | pn.env << 5 | pn.fx << 6); f[n++] = pn.part; f[n++] = pn.rec; f[n++] = pn.edit; f[n++] = pn.drum;
    n = ph_put(f, n, (uint32_t)ui.pat); n = ph_put(f, n, (uint32_t)ui.want); f[n++] = (uint8_t)(oct_() + 64); f[n++] = pn.scale; n = ph_put(f, n, pn.spos);
    if (same) sum = sum32((const uint8_t *)&P + 4, sizeof P - 4u);
    n = ph_put(f, n, sum); f[n++] = PH_VER; f[n++] = NFACT; f[n++] = NUSER; f[n++] = pn.pset; f[n++] = pn.rset; f[n++] = pn.song;
    m = n;
    n = ph_put(f, n, sq_tick()); f[n++] = sq_turn; f[n++] = (uint8_t)(plat_cpu_pct() & 127u); f[n++] = (uint8_t)vc_voices();           /* these alone are no reason to hurry */
    for (i = 5; i < m; i++) if (f[i] != last[i - 5u]) d = 1;
    if (now - at < (d ? 16u : sq_playing() ? 60u : 400u)) return;
    for (i = 5; i < m; i++) last[i - 5u] = f[i];
    if (ph_send(f, n)) at = now;
}
static void ph_line(void)                /* the words under the display */
{
    static char was[28]; static uint32_t hi;
    uint8_t f[40];
    uint32_t n = ph_head(f, 6), i;
    if (!strcmp(was, line) && hi == ph_hi) return;
    for (i = 0; line[i]; i++) f[n++] = (uint8_t)line[i] & 127u;
    if (ph_send(f, n)) { strcpy(was, line); hi = ph_hi; }
}
static void ph_sets(void)                /* what lies under the pads: the pattern set, the phrases */
{
    static uint32_t was[2];
    uint32_t i, k, c;
    for (k = 0; k < 2u; k++) {
        uint8_t f[48]; uint32_t n = ph_head(f, 7);
        f[n++] = (uint8_t)k; f[n++] = k ? pn.rset : pn.pset;
        for (i = 0; i < NPAD; i++) { uint32_t p = k ? sets.r[pn.rset][i].pat : sets.p[pn.pset][i]; f[n++] = (uint8_t)(p == 255u ? 127u : p); f[n++] = k ? sets.r[pn.rset][i].part : 0; }
        c = sum32(f, n) ^ phone ^ ph_hi;
        if (c != was[k] && ph_send(f, n)) was[k] = c;
    }
}
static void ph_run(uint32_t from, uint32_t n)                    /* pattern bytes: seven at a time, their top bits before them */
{
    uint8_t f[220];
    uint32_t k = ph_head(f, 4), i, j;
    const uint8_t *b = (const uint8_t *)&P;
    k = ph_put(f, k, from); f[k++] = (uint8_t)n;
    for (i = 0; i < n; i += 7u) {
        uint32_t h = k++, top = 0;
        for (j = 0; j < 7u && i + j < n; j++) { uint8_t v = b[from + i + j]; top |= (uint32_t)(v >> 7) << j; f[k++] = v & 127u; told[from + i + j] = v; }
        f[h] = (uint8_t)top;
    }
    if (!ph_send(f, k)) for (i = 0; i < n; i++) told[from + i] = (uint8_t)~b[from + i];           /* next time */
}
static void phone_tick(uint32_t now)
{
    uint32_t i, k, m;
    const uint8_t *b = (const uint8_t *)&P;
    if (!ph_on()) return;
    if (ph_ack != ph_acked) { uint8_t f[8]; k = ph_head(f, 3); f[k++] = ph_ack & 127u; if (ph_send(f, k)) ph_acked = ph_ack; }
    ph_status(now); ph_line(); ph_sets();
    for (m = 0; m < 5u && ph_sync < sizeof P; m++) {
        k = (uint32_t)sizeof P - ph_sync; if (k > 126u) k = 126;
        if (plat_sysex_room() < 170u) return;
        ph_run(ph_sync, k); ph_sync += k;
    }
    if (ph_sync < sizeof P) return;
    for (i = 4, m = 0; i < sizeof P && m < 6u; i++) if (b[i] != told[i]) {
        k = i;
        while (k + 1u < sizeof P && k + 1u - i < 120u && (b[k + 1u] != told[k + 1u] || (k + 2u < sizeof P && b[k + 2u] != told[k + 2u]))) k++;
        if (plat_sysex_room() < 170u) return;
        ph_run(i, k + 1u - i); i = k; m++;
    }
}
static void phone_in(const uint8_t *p, uint32_t n)
{
    uint32_t v = n > 1u ? p[1] : 0u, v2 = n > 2u ? p[1] << 7 | p[2] : 0u, i, j, c;
    ph_ack++;
    switch (p[0]) {
    case 0x10: phone = plat_usb_session(); ph_sync = 0; ph_ack = 1; ph_acked = 0; if (!ph_seen) app_say("PHONE", "CONNECTED"); ph_seen = 1; ph_hi++; break;
    case 0x12: if (n > 2u && v2 < NPAT) { pn.song = 0; pat_ask((int32_t)v2); } break;
    case 0x16: case 0x17:                /* bytes for the pattern that plays, or for one that is coming: offset, count, sevens with their top bits */
        if (n < 5u) break;
        c = p[3];
        for (i = 0, j = 4; i < c && j < n; i += 7u) {
            uint32_t t = p[j++], m;
            for (m = 0; m < 7u && i + m < c && j < n; m++) {
                uint8_t x = (uint8_t)(p[j++] | (t >> m & 1u) << 7); uint32_t o = v2 + i + m;
                if (o >= sizeof P || (o < 4u && p[0] == 0x17u)) continue;
                if (p[0] == 0x16u) { ((uint8_t *)&coming)[o] = x; continue; }
                told[o] = x; ((uint8_t *)&P)[o] = x;
            }
        }
        if (p[0] == 0x17u) { sq_sane(&P); sq_dirty = sq_stale = 1; if (v2 < 256u) reload = 1; } else coming_ok = 1;
        break;
    case 0x18:                           /* the patterns' names, up to eight at a time */
        if (n > 3u) {
            uint8_t o[112]; uint32_t k = ph_head(o, 2);
            c = p[3] > 8u ? 8u : p[3]; if (v2 + c > NPAT) c = NPAT > v2 ? NPAT - v2 : 0;
            k = ph_put(o, k, v2); o[k++] = (uint8_t)c;
            for (i = 0; i < c; i++) { const char *nm = v2 + i < NFACT ? (const char *)FACT_DATA + FACT[v2 + i] + 4 : user_pat(v2 + i - NFACT) ? user_pat(v2 + i - NFACT)->name : 0; o[k++] = nm != 0; for (j = 0; j < 8u; j++) o[k++] = nm && nm[j] >= 32 && nm[j] < 127 ? (uint8_t)nm[j] : 32u; }
            ph_send(o, k);
        }
        break;
    case 0x1B: if (coming_ok) { coming_ok = 0; next_ready = 0; P_next = coming; sq_sane(&P_next); ui.want = (int32_t)NPAT; pn.song = 0; if (sq_playing()) next_ready = 1; else pat_take(); } break;      /* the one that came plays next */
    case 0x1C: if (coming_ok && n > 2u) { coming_ok = 0; sq_sane(&coming); sq_rps_load(v & 15u, &coming, p[2] & 7u); } break;                                                             /* a part of it goes under a pad */
    case 0x1E: ph_sync = 0; break;
    case 0x20: if (n > 3u) play_(v & 7u, p[2], p[3] ? p[3] : 1u, 1); break;
    case 0x21: if (n > 2u) play_(v & 7u, p[2], 0, 0); break;
    case 0x26: break;
    case 0x29: if (v < NSONG) { memset(song.s[v], 255, SONGLEN); for (i = 0; i < SONGLEN && i + 2u < n; i++) song.s[v][i] = p[i + 2u] < NPAT ? p[i + 2u] : 255u; sets_t = plat_ms(); } break;
    case 0x2A: if (v < NSONG) { uint8_t o[SONGLEN + 8u]; uint32_t k = ph_head(o, 5); o[k++] = (uint8_t)v; for (i = 0; i < SONGLEN && song.s[v][i] != 255u; i++) o[k++] = song.s[v][i]; ph_send(o, k); } break;
    case 0x2C: if (n > 34u) { if (v < NSETS) { for (i = 0; i < NPAD; i++) sets.p[v][i] = p[2u + i] < NPAT ? p[2u + i] : 255u; sets_t = plat_ms(); } } break;
    case 0x30: if (n > 2u && v < NBT) pn_button(v, p[2] & 1u); break;                             /* the front, as it is touched there */
    case 0x31: if (n > 2u && v < NKN) pn_knob(v, p[2]); break;
    case 0x32: pn_dial((int32_t)v - 64); break;
    case 0x33: if (n > 3u) pn_pad(v & 15u, p[2] & 1u, p[3]); break;                               /* a pad, how hard */
    case 0x34: if (n > 2u) { if (v == 0u) part_to(p[2]); else if (v == 1u) tone_step((int32_t)(p[2] | (n > 3u ? (uint32_t)p[3] << 7 : 0u)) - (int32_t)(P.part[pn.part][PT_TONE] | (uint32_t)P.part[pn.part][PT_TONEH] << 7)); else if (v == 2u) pn.sel = p[2] < NSL ? p[2] : SL_PTN; } break;
    default: break;
    }
    ui.redraw = 1;
}
static void sysex_do(void) { if (sxn > 3u && sx[0] == 0x7Du && sx[1] == 0x4Eu && sx[2] == 0x38u) phone_in(sx + 3, sxn - 3u); }

/* -------------------------------------------------------------------- MIDI --- */
/* parts 1..7 on channels 1..7, the rhythm part on 10, as the original has them */
static uint32_t frames;
static volatile int32_t pc_ask = -1;
static void midi_in(void)
{
    uint32_t pkt; int port;
    static uint32_t quiet;
    while (plat_midi_in(&pkt, &port)) {
        uint32_t st = pkt >> 8 & 0xFFu, d1 = pkt >> 16 & 127u, d2 = pkt >> 24 & 127u, ch = st & 15u, p = ch < 7u ? ch + 1u : ch == 9u ? 0u : 99u;
        if (st >= 0xF8u) { if (st == 0xF8u) { sq_clock(1); quiet = frames; } else if (st == 0xFAu) sq_clock(2); else if (st == 0xFBu) sq_clock(4); else if (st == 0xFCu) sq_clock(3); continue; }
        if (p == 99u) continue;
        switch (st & 0xF0u) {
        case 0x90: sq_note(p, d1, d2, d2 != 0); break;
        case 0x80: sq_note(p, d1, 0, 0); break;
        case 0xB0: { static const uint8_t M[][2] = {{7, PT_LEVEL}, {10, PT_PAN}, {74, PT_CUT}, {71, PT_RES}, {73, PT_ATK}, {75, PT_DEC}, {72, PT_REL}, {76, PT_LRATE}, {77, PT_LFLT}, {1, PT_LPIT}, {5, PT_PTIME}, {65, PT_PORTA}, {91, PT_REV}, {93, PT_CHO}}; uint32_t i; for (i = 0; i < sizeof M / 2u; i++) if (M[i][0] == d1) sq_knob(p, M[i][1], M[i][1] == PT_PORTA ? d2 >> 6 : d2); break; }
        case 0xE0: vc_bend(p, ((float)(d2 << 7 | d1) - 8192.0f) * (1.0f / 8192.0f) * (float)P.part[p][PT_BEND]); break;
        case 0xC0: if (p == 0u) pc_ask = (int32_t)d1; break;
        default: break;
        }
    }
    if (sq_ext() && !sq_playing() && frames - quiet > 88200u) sq_clock(0);
}
#define ROOM 0.56f                        /* 5 dB kept over the mix for the peaks: the limiter (out.h) is there for what goes over all the same */
static int32_t cap[2u * APP_BLOCK];
const int32_t *app_usb_capture(const int32_t *lr, uint32_t n) { (void)lr; (void)n; return cap; }
void app_render(int32_t *lr, uint32_t n, uint32_t master_q12)
{
    static float l[APP_BLOCK], r[APP_BLOCK], ck, gain, cph, cenv;
    static out_t out;
    static uint8_t was;
    uint32_t i, on = (uint32_t)sq_playing(), k;
    float want = (float)master_q12 * (1.0f / 4096.0f) * 7600000.0f, full = 7600000.0f, dg, vo = (float)(127u - set.quiet) * (1.0f / 127.0f);
    vo *= vo;
    vc_boost((float)set.boost * (1.4f / 127.0f)); vc_dry = set.fin & 1u;
    midi_in();
    for (i = 0; i < n; i += 32u) { k = n - i > 32u ? 32u : n - i; sq_run(k); vc_render(l + i, r + i, k); }
    if (sq_click) { if ((set.metro == 1u) || (set.metro >= 2u && sq_rec) || (set.metro == 3u && on) || sq_count()) { cenv = sq_click == 2u ? 0.5f : 0.3f; cph = sq_click == 2u ? 0.0f : 0.5f; } sq_click = 0; }
    frames += n;
    dg = (want - gain) * (1.0f / (float)n);
    for (i = 0; i < n; i++) {
        float c = 0;
        if (cenv > 0.001f) { cph += cph < 0.5f ? 0.0f : 0.0f; c = cenv * fm_sin_turns((float)(frames + i) * (cenv > 0.3f ? 0.045f : 0.034f)); cenv *= 0.9985f; }
        l[i] = (l[i] + c) * vo; r[i] = (r[i] + c) * vo;
    }
    out_run(&out, l, r, n, ROOM);
    for (i = 0; i < n; i++) { cap[2u * i] = (int32_t)(l[i] * full); cap[2u * i + 1u] = (int32_t)(r[i] * full); }   /* the cable has the sound even while the speaker rests, and never its voicing */
    k = set.fin >> 4 & 3u;
    spk_run(l, r, n, !spk_quiet && (k == 1u || (k == 0u && plat_headphones() != 1)));       /* the FM-1's own loudspeaker: spared what it cannot play */
    for (i = 0; i < n; i++) {
        gain += dg; lr[2u * i] = spk_quiet ? 0 : (int32_t)(l[i] * gain); lr[2u * i + 1u] = spk_quiet ? 0 : (int32_t)(r[i] * gain);
    }
    if (set.sync_out && !sq_ext()) {
        if (on != was) { plat_midi_send(0x0Fu | (on ? 0xFAu : 0xFCu) << 8, TO_USB); ck = 0; }
        ck += (float)n * (float)P.bpm10 * (24.0f / (10.0f * 60.0f * 44100.0f));
        while (ck >= 1.0f) { ck -= 1.0f; plat_midi_send(0x0Fu | 0xF8u << 8, TO_USB); }
    }
    was = (uint8_t)on;
}
void app_panic(void) { sq_play(0); vc_reset(); }

/* --------------------------------------------------------- the FM-1's own keys --- */
static const uint8_t WK[16] = PLAT_WHITE_KEYS, BK[11] = PLAT_BLACK_KEYS;
static void key(uint32_t k, int down)
{
    uint32_t i, w = 99, b = 99, v = set.vel ? set.vel : touch_vel(k);
    for (i = 0; i < 16u; i++) if (WK[i] == k) w = i;
    for (i = 0; i < 11u; i++) if (BK[i] == k) b = i;
    ui.redraw = 1;
    if (!down && ui.kon[k]) { ui.kon[k] = 0; if (pn.rec == RC_STEP && ui.kpart[k]) step_key(ui.knote[k], 0); else play_(ui.kpart[k], ui.knote[k], 0, 0); return; }
    if (pn.keys && !shifted_() && !(pn.rec == RC_STEP && !pn.part)) {                              /* the FM-1's keyboard as a keyboard */
        if (down) { int32_t n = clamp(53 + (int32_t)k + 12 * oct_(), 0, 127); ui.kon[k] = 1; ui.knote[k] = (uint8_t)n; ui.kpart[k] = pn.part; if (pn.rec == RC_STEP) { step_key((uint32_t)n, 1); hear_(pn.part, (uint32_t)n, pn.vel); } else play_(pn.part, (uint32_t)n, v ? v : 1u, 1); }
        return;
    }
    if (w < 16u) { pn_pad(w, down, v ? v : 1u); return; }
    if (b < 8u) pn_button(BT_PART + b, down);
    else if (b == 8u) { if (down) pn_button(pn.how == HOW_MUTE ? BT_PSEL : BT_PMUTE, 1); }
    else if (b == 9u) { if (down) pn_button(pn.how == HOW_RHY ? BT_PSEL : BT_RMUTE, 1); }
    else pn_button(BT_TAP, down);
}
static void press(uint32_t k, int down, int sh)
{
    static const uint8_t M[NB] = {BT_FX, 0, BT_ENV, BT_LFO, BT_FUNC, BT_SELR, BT_MODE, BT_ENTER, BT_ARP, BT_PTNS, BT_PLAY, BT_REC, BT_OCTD, BT_OCTU};
    if (k == B_SEL) return;
    if (sh && down) {
        if (k == B_HOME) { pn_button(BT_EXIT, 1); return; }
        if (k == B_SEQ) { pn.keys ^= 1u; tell("KEYS", pn.keys ? "KEYBOARD" : "PADS"); return; }
        if (k == B_GLO) { pn_button(BT_SELL, 1); return; }
        if (k == B_PLAY) { pn_button(BT_STOP, 1); return; }
        if (k == B_FX) { pn_button(BT_QTYPE, 1); return; }
        if (k == B_LFO) { pn_button(BT_RND, 1); return; }
        if (k == B_EDIT) { pn_button(BT_SCALE, 1); return; }
        if (k == B_SAVE) { pn_button(BT_EXIT, 1); return; }
        if (k == B_OCTDN) { pn_button(BT_BWD, 1); return; }
        if (k == B_OCTUP) { pn_button(BT_FWD, 1); return; }
    }
    if (k == B_SEQ && down && pn.set == SET_PTN) { pn.set = SET_RPS; tell("RPS", "ON THE PADS"); ui.redraw = 1; return; }     /* off, patterns, phrases */
    if (k == B_SEQ && down && pn.set == SET_RPS) { uint32_t i; pn.set = SET_NONE; for (i = 0; i < NPAD; i++) sq_rps(i, 0); tell("PADS", "NOTES"); ui.redraw = 1; return; }
    if (pn.rec == RC_STEP && (k == B_OCTDN || k == B_OCTUP)) { pn_button(k == B_OCTUP ? BT_FWD : BT_BWD, down); return; }
    pn_button(M[k], down);
}
static void lights(void)
{
    uint32_t b = 0, k = 0, dk = 0, i;
    static const uint8_t M[NB] = {BT_FX, BT_SHIFT, BT_ENV, BT_LFO, BT_FUNC, 99, BT_MODE, BT_ENTER, BT_ARP, BT_PTNS, 99, BT_REC, 99, 99};
    pn_lamps();
    for (i = 0; i < NB; i++) if (M[i] != 99u && lamps_b >> M[i] & 1u) b |= 1u << i;
    if (pn.set) b |= 1u << B_SEQ;
    if (sq_dirty) b |= 1u << B_SAVE;
    for (i = 0; i < 16u; i++) if (lamps_p >> i & 1u) k |= 1u << WK[i]; else dk |= 1u << WK[i];
    for (i = 0; i < 8u; i++) if (lamps_p >> (16u + i) & 1u) k |= 1u << BK[i]; else dk |= 1u << BK[i];
    if (pn.how == HOW_MUTE) k |= 1u << BK[8]; if (pn.how == HOW_RHY) k |= 1u << BK[9]; if (lamps_b >> BT_TAP & 1u) k |= 1u << BK[10];
    plat_lights(b | (lamps_b >> BT_PLAY & 1u ? LED_PLAY_GREEN : 0), k, 0x3FFFu & ~b, dk, 1);
}
static void input(void)
{
    uint32_t keys, btn = plat_buttons(), k, sh = btn >> B_SEL & 1u, ch;
    int32_t e;
    touch_poll();
    keys = touch_keys(); ch = keys ^ ui.keys; ui.keys = keys;
    for (k = 0; k < NKEYS; k++) if (ch >> k & 1u) key(k, (int)(keys >> k & 1u));
    for (k = 0; k < NB; k++) if ((btn ^ ui.btn) >> k & 1u) press(k, (int)(btn >> k & 1u), (int)sh);
    if (btn != ui.btn) ui.redraw = 1;
    ui.btn = btn;
    if ((e = plat_enc(EN_PRESET)) != 0) pn_dial(e);
    if ((e = plat_enc(EN_ALGO)) != 0) pn_knob(sh ? KN_FX : KN_TIME, (uint32_t)clamp((int32_t)kn_get(sh ? KN_FX : KN_TIME) + e * 2, 0, 127));
    if ((e = plat_enc(EN_SELECT)) != 0) { if (sh) pn_knob(KN_BOOST, (uint32_t)clamp((int32_t)set.boost + e * 3, 0, 127)); else part_to((uint32_t)(pn.part + 8 + (e > 0 ? 1 : -1))); }
    for (k = 0; k < 4u; k++) if ((e = plat_enc((int)(EN_K1 + k))) != 0) pn_knob(KN_LFO + k, (uint32_t)clamp((int32_t)kn_get(KN_LFO + k) + e * (sh ? 1 : 2), 0, 127));
    lights();
}
void app_input_only(void) { input(); }
#include "screen.h"
void app_splash(void) { draw_intro(0); }
void app_ui_init(void) { touch_on(1); plat_usb_audio_full(1); intro_on = 1; intro_t0 = plat_ms(); ui.redraw = 1; }
static void speaker(void)                /* AUTO: while a phone or a computer records, the FM-1 itself rests */
{
    uint8_t q = set.speaker == 2u || (set.speaker == 0u && plat_usb_audio_rec());
    if (q != spk_quiet) ui.redraw = 1;
    spk_quiet = q;
}
void app_frame(void)
{
    static uint32_t drawn, seen_b, seen_p;
    uint32_t now = plat_ms(), k, asked = ui.redraw;
    ui.redraw = 0;
    vc_load(plat_cpu_pct());
    input();
    if (intro_on && (ui.redraw || ui.keys || ui.btn || ui.msg_until || sq_playing() || now - intro_t0 >= INTRO_MS)) { intro_on = 0; asked = 1; }
    ui.redraw |= (uint8_t)asked;
    for (k = 0; k < 24u && sysex_take(); k++) sysex_do();
    speaker();
    if (sq_stale) { sq_stale = 0; sq_index(); }
    if (reload) { uint32_t i; reload = 0; k = sq_dirty; for (i = 0; i < NPART; i++) for (uint32_t j = 0; j < NPT; j++) if (sq_live(i, j) != P.part[i][j]) sq_knob(i, j, P.part[i][j]); vc_fx(P.fx, P.bpm10); vc_loud(P.loud); sq_dirty = (uint8_t)k; }
    if (came) { came = 0; ui.pat = ui.want; sq_dirty = 0; if (pn.song) song_go(0); { char t[12]; memcpy(t, P.name, 8); t[8] = 0; tell(t, ""); } ui.redraw = 1; }
    phone_tick(now);
    if (pc_ask >= 0) { pat_ask(clamp(pc_ask, 0, (int32_t)NPAT - 1)); pc_ask = -1; }
    if ((set_t || sets_t) && now - (set_t > sets_t ? set_t : sets_t) > 2500u && !sq_playing()) keep_save();
    if (ui.msg_until && now >= ui.msg_until) { ui.msg_until = 0; ui.redraw = 1; }
    if (line[0] && line_t && now - line_t > 2500u && !pn.edit) { line[0] = 0; ui.redraw = 1; }
    if (intro_on) { draw_intro((int32_t)(now - intro_t0)); return; }
    if (ui.redraw || now - drawn > 500u) { ui.redraw = 0; drawn = now; draw_top(); draw_knobs(); draw_keys(); seen_b = lamps_b; seen_p = lamps_p; }
    else if (lamps_p != seen_p || lamps_b != seen_b) { seen_p = lamps_p; seen_b = lamps_b; draw_keys(); if (sq_playing()) draw_top(); }
}
static int cpu2_go(void (*fn)(uint32_t), uint32_t a) { return plat_cpu2_run(fn, a); }
/* song 1, as it comes: ROOFTOP, the last six patterns in order */
static void song_first(void)
{
    static const uint8_t WAY[] = {3, 4, 1, 2, 1, 2, 5, 6, 2, 6, 1, 4, 5};
    memset(song.s[0], 255, SONGLEN);
    for (uint32_t i = 0; i < sizeof WAY; i++) song.s[0][i] = (uint8_t)(NFACT - 7u + WAY[i]);
}
void app_init(void)
{
    uint32_t i, k;
    int kept = keep_load();
    if (!kept || set.magic != SET_MAGIC) { memset(&set, 0, sizeof set); set.magic = SET_MAGIC; set.sync_out = 1; set.metro = 2; set.boost = 26; }
    if (kept && set.nf != NFACT) {       /* another version's factory patterns come before one's own: the sets and songs still mean the same of these */
        uint32_t nf = set.nf ? set.nf : 16u, own = 0;
#define MOVED(v) ((v) == 255u ? 255u : (v) >= nf ? ((v) - nf + NFACT < NPAT ? (v) - nf + NFACT : 255u) : (v) < NFACT ? (v) : 0u)
        for (i = 0; i < NSETS * NPAD; i++) own |= sets.p[i / NPAD][i % NPAD] != (i < nf + NUSER ? i : 255u);
        for (i = 0; i < NSETS; i++) for (k = 0; k < NPAD; k++) {
            uint32_t n = i * NPAD + k, v = sets.p[i][k], q = sets.r[i][k].pat;
            sets.p[i][k] = (uint8_t)(own ? MOVED(v) : n < NPAT ? n : 255u); sets.r[i][k].pat = (uint8_t)MOVED(q);       /* never touched: as a new one has them */
        }
        for (i = 0; i < NSONG; i++) for (k = 0; k < SONGLEN; k++) { uint32_t v = song.s[i][k]; song.s[i][k] = (uint8_t)MOVED(v); }
        for (i = 0; i < nf && song.s[0][i] == i; i++) { }
        if (song.s[0][i] == 255u && (i == nf || !i)) song_first();              /* the list of patterns that stood there, never touched, or nothing */
        sets_t = 1;
    }
    set.nf = NFACT;
    if (!kept || sets.magic != SET_MAGIC) {
        sets.magic = SET_MAGIC;
        for (i = 0; i < NSETS; i++) for (k = 0; k < NPAD; k++) { uint32_t n = i * NPAD + k; sets.p[i][k] = n < NPAT ? (uint8_t)n : 255u; n = (i * 5u + k / 4u) % NFACT; sets.r[i][k].pat = (uint8_t)n; sets.r[i][k].part = (uint8_t)(k % 4u ? k % 4u : 0u); }
    }
    if (!kept || song.magic != SET_MAGIC) { memset(&song, 255, sizeof song); song.magic = SET_MAGIC; song_first(); }
    vc_init(delays, sizeof delays);
    if (plat_cpu2_set(1) == 0) { n8_cpu2_run = cpu2_go; n8_cpu2_wait = plat_cpu2_wait; }
    sq_init();
    sq_next = next_cb;
    ui.pat = ui.want = 0; pat_read(0, &P_next); pat_take(); came = 0; sq_dirty = 0;
    rps_fill(0xFFFFu);
}
#ifdef PLAT_HOST
int app_expect(const char *what, int *got)
{
    if (!strcmp(what, "pat")) *got = ui.pat; else if (!strcmp(what, "want")) *got = ui.want; else if (!strcmp(what, "part")) *got = pn.part; else if (!strcmp(what, "playing")) *got = sq_playing();
    else if (!strcmp(what, "bpm")) *got = P.bpm10; else if (!strcmp(what, "dirty")) *got = sq_dirty; else if (!strcmp(what, "mute")) *got = sq_mute; else if (!strcmp(what, "rmute")) *got = sq_rmute; else if (!strcmp(what, "rec")) *got = pn.rec;
    else if (!strcmp(what, "rps")) *got = (int)sq_rps_on(); else if (!strcmp(what, "events")) *got = (int)(NEV - sq_free()); else if (!strcmp(what, "voices")) *got = (int)vc_voices(); else if (!strcmp(what, "tick")) *got = (int)sq_tick(); else if (!strcmp(what, "set")) *got = pn.set; else if (!strcmp(what, "sel")) *got = pn.sel; else if (!strcmp(what, "edit")) *got = pn.edit;
    else if (what[0] == 'q' && what[1] >= '0' && what[1] <= '9') *got = P.part[pn.part][atoi(what + 1) % NPT]; else if (what[0] == 'x' && what[1] == 'y') *got = 0;
    else return 0;
    return 1;
}
#endif
