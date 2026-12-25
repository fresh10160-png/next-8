#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""the drums: shots/drums/ (all made on a computer, docs/SOUNDS.md; drums.tsv says how each is kept, how loud, where it stands) -> dsp/drums.c. A sound is
kept whole, or in two: what lies low at a low rate and four bits, its bright part at a full rate and two or three. Noise can take that: the coding's
own noise is led under its spectrum and is only a little more of the same."""
import hashlib, json, pickle, tempfile, numpy as np, soundfile as sf
from pathlib import Path
from scipy import signal as S
import adpcm, bitn, logq
SR = 44100; D = Path(__file__).resolve().parent; T = D / "shots/drums"
TRIM = json.load(open(D / "trim.json"))                          # dB for each family, so that the whole stands as the original's drums do (measure/, kitfit.py)
def rs(x, a, b): g = int(np.gcd(a, b)); return S.resample_poly(x, b // g, a // g, window=("kaiser", 7.)) if a != b else x
def split(x, fx):
    y = np.r_[np.zeros(1024), x, np.zeros(1024)]; n = 1 << int(np.ceil(np.log2(len(y)))); f = np.fft.rfftfreq(n, 1 / SR); h = 1 / (1 + (np.maximum(f, 1) / fx) ** 10); lo = np.fft.irfft(np.fft.rfft(y, n) * h, n)[:len(y)]; return lo[1024:1024 + len(x)], (y - lo)[1024:1024 + len(x)]
def lev(x, k): return np.sqrt(np.convolve(x ** 2, np.ones(k) / k, "same"))
def aud(x, top, db):                                             # as long as it is heard beside the whole sound's loudest moment
    w = np.where(lev(x, 265) > top * 10 ** (db / 20))[0]; i = min(len(x), w[-1] + 200); y = x[:i].copy(); q = min(i, 300 + i // 10); y[-q:] *= np.linspace(1, 0, q) ** 1.4; return y
def tail(x, db): e = lev(x, 441); i = min(len(x), np.where(e > e.max() * 10 ** (db / 20))[0][-1] + 301); y = x[:i].copy(); q = min(i, int(.012 * SR) + i // 12); y[-q:] *= np.linspace(1, 0, q) ** 1.5; return y
def loud(x):                                                     # its loudest thirty milliseconds, as an ear weighs them
    b, a = S.butter(2, 60 / (SR / 2), "high"); y = S.lfilter(b, a, x); b, a = S.butter(1, 1600 / (SR / 2), "high"); y = y + .58 * S.lfilter(b, a, y); return 10 * np.log10(np.convolve(y ** 2, np.ones(1323) / 1323)[::100].max() + 1e-12)
def code(x, q, b):                                               # -> bytes, samples, the first step, peak
    z = rs(x, SR, q); z = z[:len(z) // 8 * 8]; p = np.abs(z).max(); z = z / p * .98; z[-16:] *= np.linspace(1, 0, 16)
    if b == 6: return bytes(logq.enc(z, 6)[0]), len(z), 254, p
    if b == 4: c, ix, _ = adpcm.encode(z); return bytes((c[0::2] | c[1::2] << 4).astype(np.uint8)), len(z), ix, p
    c, ix, _ = bitn.enc(z, b, W=16)
    if b == 2 and ix > 63: v = np.round(z * 31000); ix = 63; c = bitn.encn(v, 63, bitn.white(v), 2, bitn.S_, bitn.I2, 16)
    c = c.astype(np.uint32).reshape(-1, 8); w = sum(c[:, k] << (b * k) for k in range(8)); return np.stack([w >> 8 * k & 255 for k in range(b)], 1).astype(np.uint8).tobytes(), len(z), (189 if b == 2 else 100) + ix, p
KEEP = Path(tempfile.gettempdir()) / "n8_codes.pkl"; kept = pickle.loads(KEEP.read_bytes()) if KEEP.exists() else {}; seen = set()
def code_(n, j, z, r, b):                                        # coding takes long: what is the same as last time is not done again
    k = (n, j, r, b, hashlib.sha1(z.tobytes()).hexdigest()); seen.add(k)
    if k not in kept: kept[k] = code(z, r, b)
    return kept[k]
EQ = {"k_club3": (205, -5.5, .9), "k_club2": (200, -4, .9), "k_club": (190, -4, .9)}                                # Hz, dB, Q: less of the knock's boxiness
def bell(x, f, g, q): A = 10 ** (g / 40); w = 2 * np.pi * f / SR; a = np.sin(w) / 2 / q; return S.lfilter(np.array([1 + a * A, -2 * np.cos(w), 1 - a * A]), np.array([1 + a / A, -2 * np.cos(w), 1 - a / A]), x)
TOP = {"k": 220, "s": 220, "t": 200}     # no louder than this, however short
R = [l.rstrip("\n").split("\t") for l in open(T / "drums.tsv") if l[0] != "#"]; NAME = [r[0] for r in R]; dat, one, two, lvl = [], {}, [], {}; tot = 0
for n, f, how, db, pan, rev, ch, kd in R:
    db = float(db) + TRIM.get(n.split("_")[0], 0) + TRIM.get(n, 0); lvl[n] = db
    if how[0] == "=": continue
    x, _ = sf.read(T / (f + ".flac")); x = bell(x, *EQ[n]) if n in EQ else x; h = [int(v) for v in how.split()]; g = 130 * 10 ** ((db - 3.5 - loud(x)) / 20) / .98
    if len(h) == 3: q = [(tail(x, h[2]), h[0], h[1])]
    else: a, b = split(x, h[0]); top = lev(x, 265).max(); q = [(aud(a, top, h[5]), h[1], h[2]), (aud(b, top, h[5]), h[3], h[4])]
    q = [code_(n, j, z, r, b) + (r,) for j, (z, r, b) in enumerate(q)]; one[n] = [(len(dat) + j, k, r, ix, p * g) for j, (d, k, ix, p, r) in enumerate(q)]; dat += [z[0] for z in q]; tot += sum(len(z[0]) for z in q)
KEEP.write_bytes(pickle.dumps({k: v for k, v in kept.items() if k in seen}))
rows, late = [], []
for n, f, how, db, pan, rev, ch, kd in R:
    b, t, d = n, 0, 0.
    if how[0] == "=": _, b, t, d = how.split(); t = int(t); d = float(d)
    c = 10 ** ((lvl[n] - lvl[b]) / 20); kd = int(kd); L = one[b]; k0 = len(R) + len(late); c = min(c, TOP.get(n[0], 200) / max(z[4] for z in L))
    for j, (i, k, r, ix, g) in enumerate(L):
        wide = kd & 2 and (len(L) == 1 or j == 1); s = "{D%d, %d, %d, %d, %d, %d, %s, %d, %s, %s, %d, %d}" % (i, k, r, k0 if j == 0 and len(L) == 2 else 0, ix, t, pan, min(255, max(1, round(g * c))), rev, ch, min(255, round(d * 50)), kd & 1 | (2 if wide else 0)); (late if j else rows).append(s + ",   /* %s */" % n)
o = ["/* SPDX-License-Identifier: MPL-2.0 */", "/* made by tools/drums.py */", '#include "n8.h"'] + ["static const uint8_t D%d[%d] = {%s};" % (i, len(d), ",".join(map(str, d))) for i, d in enumerate(dat)]
o += ["const drm_t DRM[] = {"] + ["    " + r for r in rows + late] + ["};"]; (D.parent / "dsp/drums.c").write_text("\n".join(o) + "\n"); json.dump(NAME, open(D / "drums.json", "w")); print(len(R), "drums,", len(dat), "pieces,", tot, "bytes")
