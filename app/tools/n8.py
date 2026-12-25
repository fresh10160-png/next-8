# SPDX-License-Identifier: MPL-2.0
"""the firmware's sound and sequencer as a library on this computer: render(), loudness(), a pattern played"""
import ctypes as C, subprocess, sys, tempfile, numpy as np
from pathlib import Path
from scipy import signal
R = Path(__file__).resolve().parent.parent.parent; SR = 44100
_so = None
def lib():                                                       # a fresh one each time: nothing left sounding, the same start
    global _so
    if not _so:
        _so = Path(tempfile.mkdtemp()) / "n8.so"; g = Path(tempfile.gettempdir()) / "n8_data.o"; src = [R / "app/dsp/waves.c", R / "app/dsp/rom.c", R / "app/dsp/drums.c"]; sh = _so.with_suffix(".c")
        sh.write_text('#include "voice.h"\nvoid n8_song(float *l, float *r, uint32_t n, uint32_t *most) { while (n--) { uint32_t v; sq_run(32); vc_render(l, r, 32); l += 32; r += 32; if ((v = vc_voices()) > *most) *most = v; } }\n')
        if not g.exists() or g.stat().st_mtime < max(x.stat().st_mtime for x in src + [R / "app/dsp/n8.h"]):
            subprocess.run(["gcc", "-r", "-nostdlib", "-O1", "-fPIC", f"-I{R}/base/include", "-o", g, *src], check=True)
        subprocess.run(["gcc", "-O3", "-ffast-math", "-march=native", "-shared", "-fPIC", "-w", "-DPLAT_HOST", f"-I{R}/app", f"-I{R}/base/include", "-o", _so, sh, R / "app/dsp/voice.c", R / "app/dsp/fx.c", R / "app/seq.c", g, "-lm"], check=True)
    f = Path(tempfile.mkstemp(suffix=".so")[1]); f.write_bytes(_so.read_bytes()); L = C.CDLL(str(f)); f.unlink()
    L.vc_tone.restype = L.vc_kit.restype = C.c_char_p; L._m = (C.c_int16 * 96960)(); L.vc_init(L._m, C.sizeof(L._m)); L.vc_boost.argtypes = [C.c_float]; L.vc_boost(.41); return L
def song(L, sec):
    n = int(sec * SR / 32); l = np.zeros(n * 32, "f4"); r = np.zeros(n * 32, "f4"); m = C.c_uint32(0); pf = C.POINTER(C.c_float); L.n8_song(l.ctypes.data_as(pf), r.ctypes.data_as(pf), n, C.byref(m)); return np.stack([l, r], 1).astype(float), m.value
NPT = 26; PT = {n: i for i, n in enumerate("tone toneh level pan key cut res atk dec rel lwave lrate lpit lflt lamp ptime porta rev cho bend out mute rnd efx x1 x2".split())}
Q0 = dict(level=100, pan=64, key=64, cut=64, res=64, atk=64, dec=64, rel=64, lrate=64, ptime=20, bend=2)
def q(**k): d = {**Q0, **k}; t = d.get("tone", 0); d["tone"], d["toneh"] = t & 127, t >> 7; return bytes(d.get(n, 0) for n in PT)
def render(L, sec, at=(), run=None):                             # at: (second, function)
    n = int(sec * SR / 32); l = np.zeros((n, 32), "f4"); r = np.zeros((n, 32), "f4"); at = sorted(at, key=lambda z: z[0]); i = 0; pf = C.POINTER(C.c_float)
    for b in range(n):
        while i < len(at) and at[i][0] * SR <= b * 32: at[i][1](); i += 1
        if run: run(32)
        L.vc_render(l[b].ctypes.data_as(pf), r[b].ctypes.data_as(pf), 32)
    return np.stack([l.ravel(), r.ravel()], 1).astype(float)
def loudness(x):                                                 # BS.1770, gated
    b, a = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585]; y = signal.lfilter(b, a, x, axis=0); y = signal.lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], y, axis=0)
    w, h = int(.4 * SR), int(.1 * SR); c = np.concatenate([np.zeros((1, 2)), np.cumsum(y ** 2, 0)]); p = np.array([((c[i + w] - c[i]) / w).sum() for i in range(0, len(x) - w, h)]) + 1e-12; g = p[p > 10 ** ((-70 + .691) / 10)]
    if not len(g): return -99.
    g = g[g > g.mean() * .1]; return -.691 + 10 * np.log10(g.mean())
