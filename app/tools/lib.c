/* the engine as a library, for the tools */
#include "../dsp/eng.c"
static int16_t mem[1 << 18];
void one(const tone_t *t, float note, float gate, float vel, float *out, int n)      /* a note alone, both effects as in a pattern of nothing */
{
    static pat_t p; int i, on = 0; static float l[CT], r[CT];
    p.name = ""; p.bpm = 120; p.ticks = 65000; p.fxa = 0; p.a1 = 1.2f; p.a2 = 0.6f; p.alev = 0.5f; p.b1 = 0.5f; p.b2 = 0.6f; p.blev = 0.7f; p.plev[1] = 1; p.tone[1] = t;
    for (i = 0; i < (int)NV; i++) V[i].on = 0;
    PT = 0; n8_init(mem, sizeof mem); n8_play(&p); lim = 1.0f;
    for (i = 0; i + (int)CT <= n; i += CT) {
        uint32_t j;
        if (!i) { n8_render(l, r, CT); n8_note(1, (uint32_t)note, (uint32_t)vel); on = 1; }
        if (on && (float)i > gate * SR) { n8_off(1, (uint32_t)note); on = 0; }
        n8_render(l, r, CT); for (j = 0; j < CT; j++) out[i + j] = 0.5f * (l[j] + r[j]);
    }
}
void song(const pat_t *p, float *out, int n, float boost)
{
    int i; uint32_t j; static float l[CT], r[CT];
    for (i = 0; i < (int)NV; i++) V[i].on = 0;
    PT = 0; n8_init(mem, sizeof mem); n8_boost(boost); lim = 1.0f; n8_most = 0; n8_play(p);
    for (i = 0; i + (int)CT <= n; i += CT) { n8_render(l, r, CT); for (j = 0; j < CT; j++) { out[2 * (i + j)] = l[j]; out[2 * (i + j) + 1] = r[j]; } }
}
extern const pat_t PATS[];
void songi(int i, float *out, int n, float boost) { song(&PATS[i], out, n, boost); }
void demo(int i, float *out, int n, int stop, int mute, float boost)      /* a pattern, stopped, and what rings on */
{
    int k; uint32_t j; static float l[CT], r[CT];
    for (k = 0; k < (int)NV; k++) V[k].on = 0;
    PT = 0; vage = 0; n8_init(mem, sizeof mem); n8_boost(boost); lim = 1.0f; n8_mute = (uint8_t)mute; n8_play(&PATS[i]);
    for (k = 0; k + (int)CT <= n; k += CT) { if (k >= stop && k < stop + (int)CT) n8_play(0); n8_render(l, r, CT); for (j = 0; j < CT; j++) { out[2 * (k + j)] = l[j]; out[2 * (k + j) + 1] = r[j]; } }
    n8_mute = 0;
}
void hit(int note, int vel, float *out, int n)            /* a drum alone, dry */
{
    int k; uint32_t j; static float l[CT], r[CT]; static pat_t p;
    for (k = 0; k < (int)NV; k++) V[k].on = 0;
    PT = 0; vage = 0; n8_init(mem, sizeof mem); n8_boost(0.0f); lim = 1.0f; p.ticks = 65000; p.bpm = 120; p.a1 = 1.0f; p.a2 = 0.5f; p.plev[0] = 0.5f; n8_play(&p); n8_render(l, r, CT); n8_note(0, (uint32_t)note, (uint32_t)vel);
    for (k = 0; k + (int)CT <= n; k += CT) { n8_render(l, r, CT); for (j = 0; j < CT; j++) out[k + j] = l[j] + r[j]; }
}
