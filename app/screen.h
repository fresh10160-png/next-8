/* SPDX-License-Identifier: MPL-2.0 */
/* The screen: a piece of the front it belongs to. A red display with CURRENT and NEXT, four knobs on silver, eight part keys, sixteen
 * pads laid like a keyboard. Included by app.c. */
#define COL_SIL RGB(196, 198, 196)                  /* as near to the panel as sixteen bits of colour get without turning blue */
#define COL_INK RGB(23, 24, 26)
#define COL_GLASS RGB(24, 7, 7)
#define COL_OFF RGB(54, 15, 14)
#define COL_RED RGB(255, 52, 32)
#define COL_REDH RGB(255, 150, 120)
#define COL_DIM RGB(206, 160, 154)
#define COL_LAMPD RGB(104, 40, 34)
static void txt_c(int32_t x, int32_t y, const felucca_font_t *f, const char *s, uint16_t c) { cv_text(x - text_w(f, s) / 2, y, f, s, c); }
static void cv_mix(int32_t x, int32_t y, uint16_t c, float a)    /* c over what is there, a 0..1 */
{
    uint32_t p, k = (uint32_t)(fm_clampf(a, 0.0f, 1.0f) * 32.0f), r, g, b;
    if ((uint32_t)x >= cv_w || (uint32_t)y >= cv_h || !k) return;
    p = swap16(cv_px[(uint32_t)y * cv_w + (uint32_t)x]);
    r = ((p >> 11) * (32u - k) + (uint32_t)(c >> 11) * k) >> 5; g = ((p >> 5 & 63u) * (32u - k) + (uint32_t)(c >> 5 & 63u) * k) >> 5; b = ((p & 31u) * (32u - k) + (uint32_t)(c & 31u) * k) >> 5;
    cv_px[(uint32_t)y * cv_w + (uint32_t)x] = swap16(r << 11 | g << 5 | b);
}
static uint8_t seg_of(char c)            /* a b c d e f g, from the low bit */
{
    static const uint8_t D[10] = {63, 6, 91, 79, 102, 109, 125, 7, 127, 111}, A[26] = {119, 124, 57, 94, 121, 113, 61, 118, 6, 14, 118, 56, 84, 84, 92, 115, 103, 80, 109, 120, 62, 28, 62, 118, 110, 91};
    if (c >= '0' && c <= '9') return D[c - '0'];
    if (c >= 'A' && c <= 'Z') return A[c - 'A'];
    if (c >= 'a' && c <= 'z') return A[c - 'a'];
    return c == '-' ? 64 : 0;
}
/* a digit w x h, its bars t thick, leaning a little; ends cut to a point where bars meet */
static void seg7(int32_t x, int32_t y, char ch, float lit)
{
    uint32_t m = seg_of(ch), i;
    int32_t w = 21, h = 38, t = 5, k, j;
    uint16_t on = lit >= 1.0f ? COL_RED : RGB((uint32_t)(54.0f + 201.0f * lit), (uint32_t)(15.0f + 37.0f * lit), (uint32_t)(14.0f + 18.0f * lit));
    for (i = 0; i < 7u; i++) {
        uint16_t c = m >> i & 1u ? on : COL_OFF;
        int hor = i == 0u || i == 3u || i == 6u;
        int32_t y0 = i == 0u ? 0 : i == 3u ? h - t : i == 6u ? h / 2 - 2 : i == 1u || i == 5u ? 2 : h / 2 + 1, x0 = i == 1u || i == 2u ? w - t : 0;
        for (k = 0; k < (hor ? t : h / 2 - 3); k++) {
            int32_t yy = y + y0 + k, lean = (h - (y0 + k)) / 9;
            if (hor) { int32_t cut = i == 6u ? (k < 2 ? 5 - k : 1 + k) : i == 0u ? 2 + k : 2 + t - 1 - k; j = w - 2 * cut; if (j > 0) cv_rect(x + lean + cut, yy, j, 1, c); }
            else { int32_t n = h / 2 - 3, a = k < 3 ? 3 - k : k > n - 4 ? k - (n - 4) : 0, l = x0 ? a : 0, r = x0 ? 0 : a; if (i == 5u || i == 4u) { l = a / 2; r = a - a / 2; } else { l = a - a / 2; r = a / 2; } if (t - l - r > 0) cv_rect(x + lean + x0 + l, yy, t - l - r, 1, c); }
        }
    }
}
static void lamp(int32_t x, int32_t y, int32_t w, int on) { cv_rect(x, y, w, 3, on ? COL_RED : COL_LAMPD); if (on) cv_rect(x + 1, y + 1, w - 2, 1, COL_REDH); }
static void glass_text(const char *a, const char *b, float lit, int run)
{
    uint32_t i;
    cv_begin(240, 84, COL_INK);
    cv_rect(0, 0, 240, 82, COL_GLASS);
    txt_c(52, 2, &FONT_XS, "CURRENT", COL_DIM); txt_c(188, 2, &FONT_XS, "NEXT", COL_DIM);
    for (i = 0; i < 3u; i++) { seg7(12 + (int32_t)i * 27, 18, a[i], lit); seg7(148 + (int32_t)i * 27, 18, b[i], lit); }
    for (i = 0; i < 11u; i++) cv_rect(113 + (int32_t)(i < 6u ? 0u : 0u), 31 + (int32_t)i, (int32_t)(i < 6u ? 2u + 2u * i : 2u + 2u * (10u - i)), 1, run ? COL_RED : COL_OFF);
}
static void draw_top(void)
{
    char t[16];
    pn_text(); pn_lamps();
    glass_text(cur3, nxt3, 1.0f, sq_playing() && sq_tick() % PPQ < 48u);
    if (ui.msg_until) { t[0] = 0; cv_text(8, 62, &FONT_S, ui.msg[0], COL_REDH); cv_text(232 - text_w(&FONT_S, ui.msg[1]), 62, &FONT_S, ui.msg[1], COL_REDH); }
    else if (line[0]) txt_c(120, 62, &FONT_S, line, COL_REDH);
    else {
        memcpy(t, P.name, 8); t[8] = 0; cv_text(8, 62, &FONT_S, t, COL_DIM);
        txt_c(126, 62, &FONT_S, pn.song ? "SONG" : pn.rec == RC_STEP ? (pn.part ? "STEP REC" : DG_NM[dr_group(pn.drum)]) : pn.rec ? "REC" : pn.set == SET_RPS ? "RPS" : pn.set == SET_PTN ? "SET" : "PATTERN", pn.rec ? COL_RED : COL_DIM);
        itoa_(P.bpm10 / 10, t); cat(t, "."); { char u[2] = {(char)('0' + P.bpm10 % 10u), 0}; cat(t, u); } cv_text(232 - text_w(&FONT_S, t), 62, &FONT_S, t, COL_DIM);
    }
    cv_blit(0, 0);
}
static void silver(int32_t h, int32_t y0) { (void)y0; cv_rect(0, 0, 240, h, COL_SIL); }
/* black, ribbed, an aluminium cap set in it, a black line on the cap's edge */
static void knob(int32_t cx, int32_t cy, float v)
{
    int32_t x, y, i;
    float an = (v * 270.0f - 135.0f) * (1.0f / 360.0f), sn = fm_sin_turns(an), cs = fm_sin_turns(an + 0.25f);
    for (i = 0; i <= 8; i++) { float a = ((float)i * 33.75f - 135.0f) * (1.0f / 360.0f), s = fm_sin_turns(a), c = fm_sin_turns(a + 0.25f); cv_line(cx + (int32_t)(s * 17.5f + 30.5f) - 30, cy - (int32_t)(c * 17.5f + 30.5f) + 30, cx + (int32_t)(s * 20.0f + 30.5f) - 30, cy - (int32_t)(c * 20.0f + 30.5f) + 30, COL_INK); }
    for (y = -16; y <= 20; y++) for (x = -16; x <= 18; x++) {
        float r = fm_sqrtf((float)(x * x + y * y)), q = fm_sqrtf((float)((x - 2) * (x - 2) + (y - 4) * (y - 4))), l, u, w;
        if (r > 15.2f) { cv_mix(cx + x, cy + y, 0, 0.42f * fm_clampf((16.5f - q) * 0.3f, 0.0f, 1.0f)); if (r > 16.0f) continue; }
        l = fm_clampf(0.5f - (float)(x + y) * 0.030f, 0.0f, 1.0f);
        if (r > 9.6f) { uint32_t g = (uint32_t)(16.0f + 58.0f * l * l); if (r > 12.0f && ((x * 5 + y * 3) & 3) == 0) g = g * 5u / 9u; cv_mix(cx + x, cy + y, RGB(g, g + 1u, g + 3u), fm_clampf(16.0f - r, 0.0f, 1.0f)); }
        else { uint32_t g = (uint32_t)(168.0f + 74.0f * l) - (r > 8.6f ? 46u : 0u); cv_pset(cx + x, cy + y, RGB(g, g + 1u, g + 3u)); }
        u = (float)x * sn - (float)y * cs; w = fm_fabsf((float)x * cs + (float)y * sn);
        if (u > 2.0f && u < 9.6f) cv_mix(cx + x, cy + y, COL_INK, fm_clampf(1.9f - w, 0.0f, 1.0f)); else if (u >= 9.6f && u < 15.0f) cv_mix(cx + x, cy + y, 0xFFFFu, fm_clampf(1.6f - w, 0.0f, 1.0f));
    }
}
static void draw_knobs(void)
{
    static const char *const N[8] = {"LFO", "CUTOFF", "RESO", "ENV", "PORTA", "LEVEL", "PANPOT", "RELEASE"};
    uint32_t i;
    cv_begin(240, 74, COL_SIL);
    silver(74, 84);
    for (i = 0; i < 4u; i++) {
        int32_t cx = 30 + (int32_t)i * 60; uint32_t v = kn_get(KN_LFO + i);
        char t[8];
        const char *n = pn.func ? N[4u + i] : i == 0 ? (pn.lfo ? "RATE" : "LFO") : i == 3u ? (pn.env ? "ATTACK" : "DECAY") : N[i];
        if (pn.func) cv_rect(cx - 27, 2, 54, 12, COL_INK);
        txt_c(cx, 1, &FONT_XS, n, pn.func ? 0xFFFFu : COL_INK);
        knob(cx, 34, (float)v * (1.0f / 127.0f));
        if (kn_two(KN_LFO + i)) sgn((int32_t)v - 64, t); else itoa_((int32_t)v, t);
        txt_c(cx, 57, &FONT_S, t, COL_INK);
    }
    cv_blit(0, 84);
}
static void draw_keys(void)
{
    uint32_t i, blk = 1u << 2 | 1u << 4 | 1u << 7 | 1u << 9 | 1u << 11 | 1u << 14;
    pn_lamps();
    cv_begin(240, 82, COL_SIL);
    silver(82, 158);
    for (i = 0; i < 8u; i++) {
        int32_t x = 3 + (int32_t)i * 30; int on = lamps_p >> (16u + i) & 1u, me = pn.part == i && pn.how != HOW_RHY;
        char t[2] = {(char)(i ? '0' + i : 'R'), 0};
        static const char *const D[8] = {"BD", "SD", "HH", "CLP", "CYM", "TOM", "HIT", "OTH"};
        cv_rect(x - 1, 2, 28, 26, COL_INK); cv_rect(x, 3, 26, 24, me ? RGB(66, 70, 74) : RGB(118, 124, 128));
        txt_c(x + 13, 4, pn.how == HOW_RHY ? &FONT_XS : &FONT_S, pn.how == HOW_RHY ? D[i] : t, 0xFFFFu);
        lamp(x + 7, 22, 12, on);
    }
    for (i = 0; i < 16u; i++) {
        int32_t x = 2 + (int32_t)i * 15, b = blk >> i & 1u, on = lamps_p >> i & 1u, h = b ? 46 : 38;
        uint32_t g = b ? 34u : 230u;
        cv_rect(x - 1, 32, 13, h + 2, COL_INK); cv_rect(x, 33, 11, h, RGB(g, g + 1u, g));
        cv_rect(x + 2, 37, 7, 4, on ? COL_RED : b ? RGB(84, 32, 28) : RGB(170, 136, 132));
    }
    cv_blit(0, 158);
}
/* the start: the display lights, the name comes up in its bars, the pads run through */
#define INTRO_MS 2300
static uint8_t intro_on;
static uint32_t intro_t0;
static void draw_intro(int32_t ms)
{
    static const char N[7] = "nEHt-8";
    char a[4] = "   ", b[4] = "   ";
    uint32_t i, k = ms < 250 ? 0u : (uint32_t)(ms - 250) / 130u, run = ms < 300 ? 99u : (uint32_t)(ms - 300) / 62u;
    if (ms > 60 && ms < 200) { a[0] = a[1] = a[2] = b[0] = b[1] = b[2] = '8'; }                   /* every bar, once */
    for (i = 0; i < 6u && i < k; i++) (i < 3u ? a : b - 3)[i] = N[i];
    glass_text(a, b, 1.0f, ms > 1200 && (ms / 230 & 1));
    if (ms > 1050) txt_c(120, 62, &FONT_S, "HALFBOX SERIES  " APP_VERSION, COL_DIM);
    cv_blit(0, 0);
    { uint32_t keep = pn.part, p = lamps_p; (void)keep; draw_knobs(); lamps_p = p; }
    cv_begin(240, 82, COL_SIL);
    silver(82, 158);
    for (i = 0; i < 8u; i++) { int32_t x = 3 + (int32_t)i * 30; cv_rect(x - 1, 2, 28, 26, COL_INK); cv_rect(x, 3, 26, 24, RGB(118, 124, 128)); lamp(x + 7, 22, 12, run != 99u && run / 2u >= i); }
    for (i = 0; i < 16u; i++) {
        uint32_t bk = (1u << 2 | 1u << 4 | 1u << 7 | 1u << 9 | 1u << 11 | 1u << 14) >> i & 1u, g = bk ? 34u : 230u; int32_t x = 2 + (int32_t)i * 15, h = bk ? 46 : 38; int on = run != 99u && (run < 20u ? run >= i && run < i + 4u : (run & 3u) == (i & 3u) || run > 27u);
        cv_rect(x - 1, 32, 13, h + 2, COL_INK); cv_rect(x, 33, 11, h, RGB(g, g + 1u, g)); cv_rect(x + 2, 37, 7, 4, on ? COL_RED : bk ? RGB(84, 32, 28) : RGB(170, 136, 132));
    }
    cv_blit(0, 158);
}
