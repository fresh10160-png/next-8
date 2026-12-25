#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""the sampled waves -> dsp/rom.c. Every one is worked out here, sine by sine: sections of players who each have a pitch and a vibrato of their own, singers with a
throat, a struck string, a tine before its pickup. The piano follows how the partials of three notes rise and die (piano.json: numbers measured on Alexander
Holm's Salamander Grand Piano, CC BY 3.0; none of its sound is in here). Whatever repeats turns a whole number of times in its loop, so that no loop is heard.
rom.py [name ...]: these only; the rest from rom.npz"""
import json, sys, numba as nb, numpy as np
from pathlib import Path
from scipy import signal
D = Path(__file__).resolve().parent; sys.path[:0] = [str(D)]
import adpcm
TAU = 2 * np.pi; hz = lambda n: 440 * 2 ** ((n - 69) / 12)
def res(f, *p):                                                  # a body: resonances (Hz, dB, octaves wide) on a floor
    y = np.zeros_like(f, float)
    for c, g, w in p: y += g * np.exp(-(np.log2(np.maximum(f, 1) / c) / w) ** 2)
    return y
def ring(n, rate, fn): X = np.fft.rfft(n); f = np.fft.rfftfreq(len(n), 1 / rate); return np.fft.irfft(X * 10 ** (fn(f) / 20), len(n))          # a filter round a loop
def hiss(n, rate, fn, rng): X = np.exp(1j * rng.uniform(0, TAU, n // 2 + 1)); X[0] = 0; y = ring(np.fft.irfft(X, n), rate, fn); return y / y.std()
def section(root, rate, sec, env, players, vib=(5.0, 6.2), depth=(8, 15), cents=6, noise=None, amp=.0, seed=1, top=.46, tone=None, spread=0.):
    """players in unison, round a loop: env(f, h) dB of a partial"""
    rng = np.random.default_rng(seed); n = int(rate * sec) // 32 * 32; T = n / rate; t = np.arange(n) / n; f0 = hz(root); y = np.zeros(n)
    for k in range(players):
        c = (k - (players - 1) / 2) / max(1, players - 1) * 2 * cents + rng.normal(0, cents * .25); N = max(1, round(f0 * 2 ** (c / 1200) * T)); f = N / T
        v = rng.integers(max(1, int(np.ceil(vib[0] * T))), max(2, int(vib[1] * T)) + 1); d = rng.uniform(*depth) / 1200 * np.log(2) * f / (v / T); a = rng.uniform(0, TAU, 4)
        ph = TAU * N * t + d * np.sin(TAU * v * t + a[0]) + .35 * d * np.sin(TAU * max(1, v // 2) * t + a[1]); g = 1 + amp * np.sin(TAU * v * t + a[2]) + .6 * amp * np.sin(TAU * 2 * t + a[3]); sh = 2 ** rng.normal(0, spread)
        w = rng.uniform(0, TAU, 400) if tone == "loose" else np.zeros(400)
        for h in range(1, int(rate * top / f) + 1): y += 10 ** (env(h * f / sh, h) / 20) * np.sin(h * ph + w[h]) * g
    if noise: y += hiss(n, rate, noise[1], rng) * y.std() * 10 ** (noise[0] / 20)
    return y, 0
def piano(name, rate, at, turns, bright, seed=3, knock=1.):
    P = json.load(open(D / "piano.json"))[name]; f0 = P["f0"]; f0 = 440 * 2 ** (round(12 * np.log2(f0 / 440)) / 12); T = turns / f0; nl = int(round(T * rate / 32)) * 32; rate_ = nl / T; na = int(at * rate_ / 32) * 32; n = na + nl
    rng = np.random.default_rng(seed); t = np.arange(n) / rate_; y = np.zeros(n); PT = np.array(P["T"]); tq = np.minimum(t, at)
    for h, a in enumerate(P["H"], 1):
        f = round(h * f0 * np.sqrt(1 + P["B"] * h * h) * T) / T
        if f > rate_ * .47: break
        a = np.array(a); a = np.where(PT > at * .8, np.median(a[(PT > at * .7) & (PT < at * 1.4)]), a); y += np.interp(tq, PT, a) * 10 ** (bright(f) / 20) * np.sin(TAU * f * t + rng.uniform(0, TAU))
    e = np.sqrt(np.convolve(np.pad(y ** 2, 600, "edge"), np.hanning(1201) / 600, "same")[600:-600]); m = int(.03 * rate_); g = 1 / np.maximum(e, e.max() * .02); g[:m] = g[m]; y = y * (g / g[m]) ** .85          # the fall is the amplifier's
    k = np.zeros(n); q = np.arange(0, .2, .004)
    for b, row in enumerate(P["N"]):
        c = 60 * 2 ** (b / 3)
        if c > rate_ * .44: break
        s = signal.butter(2, (c / 2 ** (1 / 6) / (rate_ / 2), min(.98, c * 2 ** (1 / 6) / (rate_ / 2))), "band", output="sos"); z = signal.sosfilt(s, rng.standard_normal(n)); k += z / z.std() * np.interp(t, q, row, right=0) * 10 ** (bright(c) / 20)
    y = y + knock * k; y[:int(.0015 * rate_)] *= np.linspace(0, 1, int(.0015 * rate_)); return y, na, rate_
def struck(f0, rate, at, turns, amps, falls, stiff=0., click=None, seed=1, drive=0., keep=.35):
    """partials that die each at its own pace until the loop, where they stay as they are; the fall they share is left to the amplifier"""
    T = turns / f0; nl = int(round(T * rate / 32)) * 32; rate_ = nl / T; na = int(at * rate_ / 32) * 32; n = na + nl; t = np.arange(n) / rate_; tq = np.minimum(t, at); y = np.zeros(n); rng = np.random.default_rng(seed)
    for h, (a, d) in enumerate(zip(amps, falls), 1):
        f = round(h * f0 * np.sqrt(1 + stiff * h * h) * T) / T
        if f < rate_ * .47 and a > 0: y += a * np.exp(-tq / d) * np.sin(TAU * f * t + (rng.uniform(0, TAU) if h > 1 else 0))
    if drive: y = np.tanh(drive * y / np.abs(y).max()) / drive
    m = int(.03 * rate_); e = np.sqrt(np.convolve(np.pad(y ** 2, 600, "edge"), np.hanning(1201) / 600, "same")[600:-600]); g = 1 / np.maximum(e, e.max() * .02); g[:m] = g[m]; y = y * (g / g[m]) ** (1 - keep)
    if keep: g0 = y[na]                                          # what is left of the fall ends before the loop
    if click: y += click(t, rng) * np.abs(y).max()
    y[:int(.001 * rate_)] *= np.linspace(0, 1, int(.001 * rate_)); return y, na, rate_
def tine(note, rate, at, turns, off=.42, amt=.62, bell=.16, seed=1):
    """a tine swings before a pickup: the nearer it comes, the harder the wave bends; the bell is the tine's second mode"""
    f0 = hz(note); T = turns / f0; nl = int(round(T * rate / 32)) * 32; os = 4; r = nl / T; na = int(at * r / 32) * 32; n = (na + nl) * os; t = np.arange(n) / (r * os); tq = np.minimum(t, at); fb = round(6.27 * f0 * T) / T
    x = amt * (.30 + .70 * np.exp(-tq / .38)) * np.sin(TAU * f0 * t) + bell * np.exp(-t / .055) * np.sin(TAU * fb * t + 1) + .05 * np.exp(-t / .02) * np.sin(TAU * round(17.5 * f0 * T) / T * t)
    p = 1 / (1 + ((x - off) / .55) ** 2) ** 1.5; y = np.gradient(p); y = signal.resample_poly(np.r_[y, y[na * os:]], 1, os)[:na + nl]; y -= y[na:].mean(); y += .05 * hiss(len(y), r, lambda f: res(f, (900, 0, 9)) - 9 * np.log2(np.maximum(f, 200) / 200), np.random.default_rng(seed)) * np.exp(-np.arange(len(y)) / r / .006) * np.abs(y).max()
    e = np.sqrt(np.convolve(np.pad(y ** 2, 600, "edge"), np.hanning(1201) / 600, "same")[600:-600]); y = y * (e.max() / np.maximum(e, e.max() * .05)) ** .7; return y, na, r
def saws(root, rate, sec, osc, bright, seed=11):
    rng = np.random.default_rng(seed); n = int(rate * sec) // 32 * 32; T = n / rate; X = np.zeros(n // 2 + 1, complex)
    for cents, octv, amp in osc:
        c = round(hz(root) * 2 ** (cents / 1200 + octv) * T); ph = rng.uniform(0, TAU)
        for h in range(1, int(rate * .47 * T / c) + 1): X[h * c] += amp / h / np.sqrt(1 + (h * c / T / bright) ** 2) * np.exp(1j * (h * ph - np.pi / 2))
    return np.fft.irfft(X), 0
def pulses(root, rate, sec, osc, bright, seed=12):
    rng = np.random.default_rng(seed); n = int(rate * sec) // 32 * 32; T = n / rate; t = np.arange(n) / n; y = np.zeros(n)
    for cents, octv, amp, k in osc:
        c = round(hz(root) * 2 ** (cents / 1200 + octv) * T); m = max(1, round(k * T)); ph = rng.uniform(0, 1); w = .5 + .32 * np.sin(TAU * (m * t + ph))
        for h in range(1, int(rate * .45 * T / c) + 1): y += amp / h / np.sqrt(1 + (h * c / T / bright) ** 2) * (np.sin(TAU * h * (c * t + ph)) - np.sin(TAU * h * (c * t + ph + w)))
    return y, 0
def breath(root, rate, sec, seed=13):
    rng = np.random.default_rng(seed); n = int(rate * sec) // 32 * 32; f = np.fft.rfftfreq(n, 1 / rate); f0 = hz(root); A = sum((1 / h ** .9) * np.exp(-((f - h * f0) / (3. + 1.4 * h)) ** 2) for h in range(1, 13)) + .012 * np.exp(-((f - 3200) / 2200) ** 2)
    return np.fft.irfft(A * np.exp(1j * rng.uniform(0, TAU, len(A)))), 0
# ---- what a violin's, a throat's, a bell's body does to the partials, dB
fiddle = lambda lo: lambda f, h: -3.2 * np.log2(h) + res(f, (lo * 1.0, 5, .35), (lo * 1.75, 6, .3), (lo * 3.6, 3, .4), (1450, -5, .3), (2700, 7, .55)) - 14 * np.maximum(0, np.log2(np.maximum(f, 1) / 4200)) - 10 * np.maximum(0, np.log2(lo * .8 / np.maximum(f, 1)))
def throat(F): return lambda f, h: -5.5 * np.log2(h) + 20 * np.log10(sum(10 ** (g / 20) / np.sqrt((1 - (f / c) ** 2) ** 2 + (f * w / c ** 2) ** 2) * (w / c) for c, g, w in F) + 2e-3)
AH = ((720, 2, 95), (1180, 0, 110), (2650, -3, 160), (3400, -6, 200), (4300, -12, 300)); OH = ((440, 3, 80), (820, -2, 95), (2550, -15, 160), (3250, -18, 200), (4100, -24, 300))
horn = lambda c, hard: lambda f, h: res(f, (c, 5, .8)) - hard * np.maximum(0, np.log2(np.maximum(f, 1) / c)) - .8 * np.log2(h)
SAW8 = [(-13, 0, 1), (-7, 0, .9), (-2, 0, 1), (4, 0, .95), (9, 0, .9), (14, 0, .8), (3, 1, .35), (-6, 1, .3)]
knock = lambda c, w, d, g: lambda t, rng: g * signal.sosfilt(signal.butter(2, (c / w * (t[1] * 2), min(.98, c * w * (t[1] * 2))), "band", output="sos"), rng.standard_normal(len(t))) * np.exp(-t / d)
def dust():
    rng = np.random.default_rng(21); r = 16000; n = r * 3 // 2; y = hiss(n, r, lambda f: -4 * np.log2(np.maximum(f, 60) / 60) + res(f, (3000, 8, 1.2)), rng) * .035
    for i in range(46):
        a = rng.pareto(2.2) * .05 + .02; k = rng.integers(0, n); m = int(rng.uniform(.0004, .003) * r) + 2; z = np.exp(-np.arange(90) / m) * np.sin(TAU * rng.uniform(900, 5200) / r * np.arange(90) + rng.uniform(0, TAU)); y[(k + np.arange(90)) % n] += min(a, .8) * z
    return y, 0
WAVES = {   # name: zones of (root, rate, make, how many places to start from)
    "STR": [(48, 22050, lambda: saws(48, 22050, 1.2, SAW8, 2600), 8), (66, 28000, lambda: saws(66, 28000, .95, SAW8, 4200), 8)],
    "PWM": [(48, 22050, lambda: pulses(48, 22050, 1.25, [(-5, 0, 1, .66), (4, 0, 1, 1.33), (0, -1, .4, .66)], 3000), 8), (66, 28000, lambda: pulses(66, 28000, .95, [(-5, 0, 1, .9), (4, 0, 1, 1.8), (0, -1, .4, .9)], 5000), 8)],
    "AIR": [(60, 22050, lambda: breath(60, 22050, 1.1), 8)],
    "NOI": [(60, 22050, lambda: (hiss(8192, 22050, lambda f: f * 0, np.random.default_rng(3)), 0), 8)],
    "PNO": [(51, 0, lambda: piano("D#3", 22050, .50, 22, lambda f: 3.5 * np.clip(np.log2(np.maximum(f, 1) / 500), -.6, 2.4)), 0), (63, 0, lambda: piano("D#4", 26000, .46, 40, lambda f: 4.5 * np.clip(np.log2(np.maximum(f, 1) / 700), -.6, 2.2)), 0), (75, 0, lambda: piano("D#5", 32000, .36, 72, lambda f: 6 * np.clip(np.log2(np.maximum(f, 1) / 900), -.5, 2.0)), 0)],
    "EPN": [(48, 0, lambda: tine(48, 16000, .75, 26), 0), (64, 0, lambda: tine(64, 22050, .60, 60, amt=.55, bell=.13), 0)],
    "VLN": [(50, 24000, lambda: section(50, 24000, 1.2, fiddle(190), 7, noise=(-25, lambda f: res(f, (2600, 14, 1.3)) - 6 * np.maximum(0, np.log2(np.maximum(f, 1) / 5000))), amp=.10, cents=7, seed=31), 8), (69, 28000, lambda: section(69, 28000, 1.1, fiddle(290), 9, noise=(-26, lambda f: res(f, (3600, 14, 1.2))), amp=.10, cents=7, seed=32), 8)],
    "CHA": [(55, 22050, lambda: section(55, 22050, 1.2, throat(AH), 8, vib=(4.8, 6.), depth=(12, 26), cents=8, noise=(-27, lambda f: res(f, (2600, 10, 1.4))), amp=.08, seed=41, spread=.06), 8), (69, 25000, lambda: section(69, 25000, 1.05, throat([(c * 1.14, g, w * 1.2) for c, g, w in AH]), 8, vib=(5., 6.3), depth=(14, 28), cents=8, noise=(-27, lambda f: res(f, (3000, 10, 1.4))), amp=.08, seed=42, spread=.06), 8)],
    "CHO": [(55, 18000, lambda: section(55, 18000, 1.2, throat(OH), 8, vib=(4.8, 6.), depth=(12, 26), cents=8, noise=(-28, lambda f: res(f, (2300, 10, 1.4))), amp=.08, seed=43, spread=.06), 8)],
    "BRS": [(53, 22050, lambda: section(53, 22050, .95, horn(620, 7.5), 4, vib=(3., 5.), depth=(1, 4), cents=6, noise=(-33, lambda f: res(f, (2500, 10, 1.5))), amp=.03, seed=51), 8), (67, 27000, lambda: section(67, 27000, .9, horn(1150, 8.5), 4, vib=(3., 5.), depth=(1, 4), cents=6, noise=(-33, lambda f: res(f, (3000, 10, 1.5))), amp=.03, seed=52), 8)],
    "OBS": [(45, 0, lambda: struck(hz(45), 16000, .22, 18, [1, .72, .62, .30, .05, .22, .0, .16, 0, .05], [9, 9, .16, 9, .2, .10, 1, .06, 1, .05], click=knock(1900, 1.8, .004, .55), keep=.5), 0), (60, 0, lambda: struck(hz(60), 22050, .20, 40, [1, .62, .55, .26, .04, .20, .0, .13, 0, .04], [9, 9, .14, 9, .2, .09, 1, .05, 1, .05], click=knock(2300, 1.8, .004, .5), keep=.5), 0)],
    "UPR": [(33, 0, lambda: struck(hz(33), 12000, .70, 10, [.55, 1, .72, .46, .36, .22, .16, .12, .09, .07, .05, .05, .04, .03, .03, .02], [2.2, 1.1, .7, .5, .4, .32, .26, .22, .18, .15, .13, .12, .1, .1, .1, .1], stiff=2e-4, click=lambda t, rng: knock(170, 1.7, .03, .9)(t, rng) + knock(1500, 2.2, .010, .30)(t, rng), keep=.3), 0)],
    "CLV": [(48, 0, lambda: struck(hz(48), 24000, .42, 30, [abs(np.sin(np.pi * h * .115) * np.sin(np.pi * h * .21)) * (1.0 / h ** .55) * 1.6 + .02 for h in range(1, 64)], [.9 / (1 + h * .085) for h in range(1, 64)], stiff=1.5e-4, click=knock(1200, 2, .003, .35), keep=.4), 0), (64, 0, lambda: struck(hz(64), 30000, .36, 60, [abs(np.sin(np.pi * h * .125) * np.sin(np.pi * h * .23)) * (1.0 / h ** .5) * 1.6 + .02 for h in range(1, 40)], [.7 / (1 + h * .11) for h in range(1, 40)], stiff=2e-4, click=knock(1500, 2, .003, .3), keep=.4), 0)],
    "PLK": [(52, 0, lambda: struck(hz(52), 22050, .60, 34, [abs(np.sin(np.pi * h * .21)) / h ** 1.05 + .004 for h in range(1, 60)], [1.5 / (1 + (h / 5) ** 1.35) for h in range(1, 60)], stiff=6e-5, click=knock(900, 2.4, .006, .28), keep=.35), 0), (67, 0, lambda: struck(hz(67), 28000, .45, 70, [abs(np.sin(np.pi * h * .23)) / h ** 1.05 + .004 for h in range(1, 40)], [1.1 / (1 + (h / 4) ** 1.35) for h in range(1, 40)], stiff=8e-5, click=knock(1200, 2.4, .005, .25), keep=.35), 0)],
    "DST": [(60, 16000, dust, 8)]}
S, I = adpcm.S, adpcm.I
@nb.njit(cache=True)
def enc(x, ix0, y0, P, A, W):                                    # a beam through the codes: P guesses, A weighs the error so that it hides under the wave's own spectrum
    n = len(x); M = len(A); bk = np.zeros((n, W), np.uint8); bp = np.zeros((n, W), np.int16); Y = np.zeros((W, 4)); Y[0] = y0; X = np.zeros(W, np.int64); X[0] = ix0; C = np.full(W, 1e300); C[0] = 0; H = np.zeros((W, M)); m = 1; cc = np.zeros(W * 16); ee = np.zeros(W * 16)
    for t in range(n):
        k = 0
        for w in range(m):
            st = S[X[w]]; g = P[0] * Y[w, 0] + P[1] * Y[w, 1] + P[2] * Y[w, 2] + P[3] * Y[w, 3]; h = 0.
            for z in range(M): h += A[z] * H[w, z]
            for c in range(16):
                d = (2 * (c & 7) + 1) * st >> 3; e = x[t] - (g - d if c & 8 else g + d); ee[k] = e; cc[k] = C[w] + (e + h) ** 2; k += 1
        o = np.argsort(cc[:k])[:W]; Y2 = np.zeros((W, 4)); X2 = np.zeros(W, np.int64); C2 = np.full(W, 1e300); H2 = np.zeros((W, M))
        for j in range(len(o)):
            q = o[j]; w = q // 16; c = q % 16; Y2[j, 0] = x[t] - ee[q]; Y2[j, 1:] = Y[w, :3]; X2[j] = min(88, max(0, X[w] + I[c & 7])); C2[j] = cc[q] - cc[o[0]]; H2[j, 0] = ee[q]; H2[j, 1:] = H[w, :M - 1]; bk[t, j] = c; bp[t, j] = w
        Y, X, C, H, m = Y2, X2, C2, H2, len(o)
    out = np.zeros(n, np.uint8); w = 0
    for t in range(n - 1, -1, -1): out[t] = bk[t, w]; w = bp[t, w]
    return out, C[0]
@nb.njit(cache=True)
def run(c, ix, P):                                               # what the decoder has after every sample, the step it had before it
    Y = np.zeros(len(c) + 4); X = np.zeros(len(c) + 1, np.int64); X[0] = ix
    for t in range(len(c)): v = int(c[t]); s = S[X[t]]; d = (2 * (v & 7) + 1) * s >> 3; Y[t + 4] = P[0] * Y[t + 3] + P[1] * Y[t + 2] + P[2] * Y[t + 1] + P[3] * Y[t] + (-d if v & 8 else d); X[t + 1] = min(88, max(0, X[t] + I[v & 7]))
    return Y[4:], X
def guess(y):                                                    # four weights that foretell the next sample
    r = np.array([(y[:len(y) - k] * y[k:]).sum() for k in range(5)]); r[0] *= 1 + 2e-6; return np.linalg.solve(np.array([[r[abs(i - j)] for j in range(4)] for i in range(4)]), r[1:]).astype(np.float32).astype(float)
def pack(y, at, places, soft=.55):                               # -> codes, first step, the state at the loop's start, places to start from
    y = np.asarray(y, float); y = y - y[at:].mean(); y = y / np.abs(y).max() * 31000; P = guess(y); A = adpcm.white(y, 10, soft); n = len(y); z4 = np.zeros(4)
    st = lambda Y, X, a: (a, *(int(np.clip(round(Y[a - 1 - k]), -32768, 32767)) for k in range(4)), int(X[a]))
    if places:                                                   # no attack: the second time round is kept
        z = np.r_[y, y, y[:64]]; c, _ = enc(z, 40, z4, P, A, 8); Y, X = run(c, 40, P); e = [st(Y, X, n + k * n // places // 2 * 2) for k in range(places)]; e = [(a - n, *q) for a, *q in e]; return c[n:2 * n], 0, e[0], e, Y[n:2 * n], y, P
    z = np.r_[y, y[at:], y[at:at + 64]]; ix = min((0, 12, 24, 36, 48, 58), key=lambda i: enc(z[:3000], i, z4, P, A, 8)[1]); c, _ = enc(z, ix, z4, P, A, 8); Y, X = run(c, ix, P); return c[:n], ix, st(Y, X, at), [], Y[:n], y, P
if __name__ == "__main__":
    F = D / "rom.npz"; old = dict(np.load(F, allow_pickle=True)) if F.exists() else {}; pick = sys.argv[1:]; tot = 0
    o = ["/* SPDX-License-Identifier: MPL-2.0 */", "/* made by tools/rom.py */", '#include "n8.h"']; refs = []
    for w, zs in WAVES.items():
        r = []
        for k, (root, rate, make, places) in enumerate(zs):
            key = f"{w}_{k}"
            if key not in old or w in pick or "all" in pick:
                q = make(); y, at = q[:2]; rate = q[2] if len(q) > 2 else rate; c, ix, st, e, d, y, P = pack(y, at, places); old[key] = np.array([c, ix, st, e, rate, root, P, d.astype(np.int16)], dtype=object); s = 10 * np.log10((y ** 2).sum() / ((y - d) ** 2).sum()); print(f"{key}: {len(c)} samples at {rate:.0f}, loop from {st[0]}, {s:.0f} dB over its own noise", flush=True)
            c, ix, st, e, rate, root, P, _ = old[key]; ent = lambda z: '{%d, {%d, %d, %d, %d}, %d}' % tuple(z); b = c[0::2] | (c[1::2] << 4); tot += len(b); o.append(f"static const uint8_t {key}[{len(b)}] = {{{','.join(map(str, b))}}};")
            if e: o.append(f"static const rent_t {key}e[{len(e)}] = {{{', '.join(map(ent, e))}}};")
            fix = root + 12 * np.log2(round(rate) / rate); o.append(f"static const rom_t {key}r = {{{key}, {len(c)}, {ent(st)}, {key + 'e' if e else '0'}, {round(rate)}, {len(e)}, {ix}, {fix:.4f}f, {{{', '.join('%.8ff' % q for q in P)}}}}};"); r.append(f"&{key}r")
        refs.append("{" + ", ".join(r + ["0"] * (3 - len(r))) + "}")
    o.append("const rom_t *const ROM[NWAVE - NCYC][NZONE] = {" + ", ".join(refs) + "};"); (D.parent / "dsp/rom.c").write_text("\n".join(o) + "\n"); np.savez_compressed(F, **{k: v for k, v in old.items() if k.split("_")[0] in WAVES}); print(tot, "bytes")
