#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""every tone as loud at LEVEL 100 as its kind should stand beside the drums (LUFS alone, dry) -> levels.json, then tones.py. Run it twice after new tones"""
import json, subprocess, sys
from pathlib import Path
import n8, tones
# bass, lead, stab, pad, keys, brass and voice, effects, beside drums at -13.5: as separated recordings of the instrument's own patterns have it (27 of them:
# the bass 1.3 dB under the drums, all the rest together 9 dB)
GOAL = [-14.8, -25., -25., -25., -24.5, -25., -27.]
def phrase(cat):                                               # (start, length, notes) in seconds
    s = .121
    if cat == 0: return [(i * s, s * (1.8 if i % 4 == 0 else .9), (n,)) for i, n in zip((0, 2, 3, 6, 8, 10, 11, 14, 16, 18, 19, 22, 24, 26, 27, 30), (33, 33, 36, 33, 31, 33, 40, 28) * 2)], 4.
    if cat == 1: return [(i * s * 2, s * 1.8, (n,)) for i, n in enumerate((69, 72, 76, 72, 67, 71, 74, 79, 69, 72, 76, 81, 65, 69, 72, 76))], 4.
    if cat in (2,): return [(i * s, s * 1.4, c) for i, c in zip((0, 3, 6, 10, 13, 16, 19, 22, 26, 29), ((57, 60, 64), (57, 60, 64), (55, 59, 62), (57, 60, 64), (53, 57, 60)) * 2)], 4.
    if cat == 3: return [(0, 1.9, (57, 60, 64, 67)), (1.95, 1.9, (53, 57, 60, 64))], 4.
    if cat == 6: return [(0, 1.9, (60,)), (2., 1.8, (55,))], 4.
    return [(i * s * 2, s * 1.8, c) for i, c in enumerate(((57, 60, 64), (60, 64, 69), (55, 59, 62), (59, 62, 67)) * 4)], 4.
def measure(L, i, cat):
    L.vc_reset(); L.vc_drums(1, 0); L.vc_part(1, n8.q(tone=i)); ph, sec = phrase(cat); at = []
    for t, d, ns in ph:
        for n in ns: at += [(t, lambda n=n: L.vc_on(1, n, 100)), (t + d, lambda n=n: L.vc_off(1, n))]
    x = n8.render(L, sec, at); return n8.loudness(x), abs(x).max()
if __name__ == "__main__":
    L = n8.lib(); out = {}; bad = []
    for i, (cat, name, _) in enumerate(tones.T):
        l, pk = measure(L, i, cat); goal = -22. if name.startswith('ACID') else GOAL[cat]; g = tones.LV.get(name, .5) * min(10 ** ((goal - l) / 20), (1.1 if cat == 0 else .55) / pk); out[name] = round(min(g, 30.), 3); bad.append((name, round(l - goal, 1), round(pk, 2)))
    json.dump(out, open(tones.f, "w"), indent=0); subprocess.run([sys.executable, Path(__file__).parent / "tones.py"], check=True)
    print("off before, dB; peak:", *(f"{n} {a:+} {p}" for n, a, p in bad), sep="\n  ")
