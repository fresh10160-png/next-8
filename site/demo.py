#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""The front page's twelve patterns, by the firmware's own code:  site/demo.py OUT.mp3
also writes site/demo.json: place, name, BPM, start, length, a bar, and where the page's two knobs stand"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "app/tools"))
import make_patterns as mp, mix
N = [p.name for p in mp.L]; out = []; js = []; fs = 44100; t0 = 0
for k, (n, b) in enumerate((("Rooftop1", 4), ("Deep", 4), ("Daylight", 4), ("Garage", 4), ("Hip Hop", 3), ("House", 4), ("Trip Hop", 3), ("Breaks", 4), ("Electro", 4), ("Carnival", 4), ("Jungle", 4), ("Ambient", 3))):
    p = mp.L[N.index(n)]; bar = 240 / p.bpm; x = mix.play(p, max(b, p.meas)); x = (x[0] if isinstance(x, tuple) else x)[:int(b * bar * fs)].copy(); f = int(.45 * fs); x[-f:] *= np.linspace(1, 0, f)[:, None] ** 2
    q = p.q[next((e[2] for e in p.ev if e[2]), 1)]; js.append(["A%02d" % (N.index(n) + 1), n, round(p.bpm), round(t0, 3), round(len(x) / fs, 3), round(bar, 3), round(q["cut"] / 127, 3), round(q["res"] / 127, 3)]); t0 += len(x) / fs; out.append(x)
y = np.concatenate(out); y *= .89 / np.abs(y).max()
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(fs), "-ac", "2", "-i", "-", "-b:a", "192k", sys.argv[1]], input=y.astype("<f4").tobytes(), check=True)
(HERE / "demo.json").write_text(json.dumps(js)); print(js)
