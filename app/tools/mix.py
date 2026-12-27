#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""a pattern as the FM-1 plays it: how loud, which octaves, each part alone; with a folder, WAV files too.  mix.py [folder] [name ...]
mix.py --even: every pattern as loud as the next one.  mix.py --balance [name ...]: sets every part's LEVEL by how loud it stands alone -> mix.json (GOAL, and the pattern's own `off`, in dB)"""
import ctypes as C, json, struct, sys, numpy as np
from pathlib import Path
import n8, tones, make_patterns as mp
from concurrent.futures import ProcessPoolExecutor
from levels import GOAL; DRUMS = -13.5; WHOLE = -12.3                           # bass, lead, stab, pad, keys, brass and voice, sound effects; why so: levels.py
EDGE = (25, 60, 120, 250, 500, 1000, 2000, 4000, 8000, 16000)
def full(p):                                                     # the 4 KB the sequencer holds
    r = p.raw(); n = struct.unpack("<H", r[252:254])[0]; ev = r[256:256 + 4 * n]; g = r[256 + 4 * n:256 + 5 * n]
    return r[:252] + b"\0" * 4 + ev + b"\xff" * (4 * (768 - n)) + g + b"\0" * (768 - n)
def play(p, bars=None, mute=0, boost=.29):
    L = n8.lib(); L.sq_init(); C.memmove(C.addressof((C.c_uint8 * 4096).in_dll(L, "sq_pat")), full(p), 4096); L.sq_index(); L.sq_locate(0); L.vc_boost(boost)
    pat = (C.c_uint8 * 4096).in_dll(L, "sq_pat")
    for i in range(8):
        for k in range(n8.NPT): L.sq_knob(i, k, pat[40 + i * n8.NPT + k])
    L.vc_fx(C.c_void_p(C.addressof(pat) + 20), round(p.bpm * 10)); L.vc_loud(p.loud); C.c_uint8.in_dll(L, "sq_mute").value = mute; L.sq_play(1)
    return n8.song(L, (bars or p.meas) * 240 / p.bpm + .02)
def bands(x):
    S = np.abs(np.fft.rfft(x, axis=0)) ** 2; f = np.fft.rfftfreq(len(x), 1 / n8.SR); b = np.array([S[(f >= a) & (f < c)].sum() for a, c in zip(EDGE, EDGE[1:])]); return np.round(10 * np.log10(b / b.max() + 1e-12)).astype(int)
def balance(p):
    out = {}
    for i in sorted({e[2] for e in p.ev}):
        t = tones.T[p.q[i]["tone"] | p.q[i]["toneh"] << 7]; g = (DRUMS if i == 0 else -22. if t[1].startswith('ACID') else GOAL[t[0]]) + p.off.get(i, 0)
        for _ in range(3):
            l = n8.loudness(play(p, mute=255 & ~(1 << i))[0]); v = min(127, max(20, round(p.q[i]["level"] * 10 ** ((g - l) / 40))))
            if v == p.q[i]["level"]: break
            p.q[i]["level"] = v
        out[i] = p.q[i]["level"]
    return p.name, out
if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--balance"]:
        f = Path(mp.__file__).parent / "mix.json"; d = json.load(open(f)) if f.exists() else {}
        with ProcessPoolExecutor(2) as ex: d.update(ex.map(balance, [p for p in mp.L if not a[1:] or p.name in a[1:]]))
        json.dump(d, open(f, "w"), indent=0); print(d); sys.exit()
    if a[:1] == ["--even"]:                                      # the whole of each pattern to WHOLE, as "all" in tuned.json
        d = json.load(open(mp.TUNED)); g = {p.name: WHOLE - n8.loudness(play(p)[0]) for p in mp.L}
        for n, v in g.items(): t = d.setdefault(n, {}); v = round(t.pop("all", 0) + v, 1); t["all"] = v
        json.dump(d, open(mp.TUNED, "w"), indent=0); print({n: d[n]["all"] for n in g}); sys.exit()
    out = Path(a[0]) if a and "/" in a[0] else None; pick = a[1:] if out else a
    for p in mp.L:
        if pick and p.name not in pick: continue
        x, v = play(p); used = [i for i in range(8) if any(e[2] == i for e in p.ev)]
        solo = [round(float(n8.loudness(play(p, mute=255 & ~(1 << i))[0])), 1) for i in used]; w = np.std(x[:, 0] - x[:, 1]) / np.std(x.sum(1))
        print(f"{p.name:9}{n8.loudness(x):6.1f} LUFS peak {abs(x).max():.2f} voices {v:2} width {w:.2f} ", *bands(x), " parts", dict(zip(used, solo)), flush=True)
        if out: import soundfile as sf; out.mkdir(exist_ok=True, parents=True); sf.write(out / f"{p.name.replace(' ', '')}.wav", x, n8.SR, subtype="PCM_16")
