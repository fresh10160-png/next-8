#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""the rhythm sets -> dsp/kits.h: which drum a key plays, its tuning (semitones), level (%), place, and a shorter end (1/100 s)"""
import json
from pathlib import Path
D = Path(__file__).resolve().parent; NM = json.load(open(D / "drums.json")); LO, N = 24, 64
def I(d, tune=0, lev=100, pan=0, dec=0): return (NM.index(d), round(tune * 2), lev, pan, dec)
# keys as in the General MIDI map; under and over it, the kicks and snares that the set does not have in the middle
B = {24: I("k_dirt"), 25: I("k_elec"), 26: I("k_wood"), 27: I("k_cave"), 28: I("k_break"), 29: I("s_tight"), 30: I("s_break"), 31: I("s_clip"), 32: I("s_snap"), 33: I("s_dry"), 34: I("s_fat"),
     35: I("k_boom"), 36: I("k_club"), 37: I("r_shot"), 38: I("s_club"), 39: I("c_club"), 40: I("s_fat"), 41: I("t_club", -5, pan=24), 42: I("h_club", 0, 100), 43: I("t_club", -2, pan=14), 44: I("h_box", 0, 100), 45: I("t_club", 1, pan=4),
     46: I("o_club", 0, 100), 47: I("t_club", 4, pan=-6), 48: I("t_club", 7, pan=-16), 49: I("crash"), 50: I("t_club", 11, pan=-26), 51: I("ride"), 52: I("crash", -5, 80, 12, 90), 53: I("ride", 5, 90, 8, 60), 54: I("tamb"), 55: I("crash", 7, 80, 14, 40),
     56: I("cowbell"), 57: I("crash", -2, 90, 16), 58: I("tamb_shake", -9, 90), 59: I("ride", -2, 90, -12), 60: I("bongo_hi"), 61: I("bongo_lo"), 62: I("conga_hi", 2, dec=16), 63: I("conga_hi"), 64: I("conga_lo"), 65: I("t_boom", 14, 60, -20), 66: I("t_boom", 10, 60, 20),
     67: I("cowbell", 5, 80, -10, 20), 68: I("cowbell", 1, 80, -10, 20), 69: I("cabasa"), 70: I("shaker"), 71: I("maracas"), 72: I("clave", -9, 90), 73: I("tamb", 5, 80, 40), 74: I("tamb_shake"), 75: I("clave"),
     76: I("blip", 7), 77: I("blip"), 78: I("scratch", 5), 79: I("scratch"), 80: I("tri", 0, 90, 0, 9), 81: I("tri"), 82: I("zap"), 83: I("zap", 9), 84: I("h_minor"), 85: I("h_minor", 5), 86: I("h_fifth"), 87: I("h_fifth", 5)}
def toms(d, *t): return {k: I(d, x, pan=p) for k, x, p in zip((41, 43, 45, 47, 48, 50), t, (24, 14, 4, -6, -16, -26))}
def hats(c, p, o, t=0, l=100): return {42: I(c, t, l), 44: I(p, t, l), 46: I(o, t, l)}
K = [("HOUSE", {}),
     ("TECHNO", {36: I("k_club", -1), 35: I("k_dirt"), 38: I("s_tight"), 40: I("s_club", 2), 37: I("r_tiny"), **hats("h_thin", "h_club", "o_club", 1)}),
     ("ACID", {36: I("k_club", 1, dec=34), 38: I("s_clip"), 40: I("s_club"), 39: I("c_box"), **hats("h_thin", "h_box", "o_box"), **toms("t_boom", -4, -1, 2, 5, 8, 12)}),
     ("TRANCE", {36: I("k_club", 2, 104, 0, 40), 38: I("s_club", 1), 39: I("c_hard"), 40: I("s_hyper" if "s_hyper" in NM else "s_break"), **hats("h_box", "h_club", "o_box", 1)}),
     ("HARD", {36: I("k_dirt", 1, 112), 35: I("k_dirt", -2, 112), 38: I("s_fat", 2), 39: I("c_hard", 1), **hats("h_box", "h_club", "o_club", 2), **toms("t_elec", -4, -1, 2, 5, 8, 12)}),
     ("ELECTRO", {36: I("k_boom", 2, 104, 0, 55), 35: I("k_elec"), 38: I("s_snap"), 40: I("s_clip"), 37: I("r_tiny", 2), 39: I("c_box"), 56: I("cowbell_old"), **hats("h_thin", "h_thin", "o_box", 2), **toms("t_elec", -5, -2, 1, 4, 7, 11)}),
     ("BOOM", {36: I("k_boom"), 35: I("k_boom", -2), 38: I("s_snap", -1), 40: I("s_snap", 2), 37: I("clave", -4), 39: I("c_club", -1), 56: I("cowbell_old"), **hats("h_old", "h_old", "o_box", 0), **toms("t_boom", -5, -2, 1, 4, 7, 11)}),
     ("HIP HOP", {36: I("k_dry"), 35: I("k_wood"), 38: I("s_fat"), 40: I("s_dry"), 37: I("r_tiny", -2), 39: I("c_short"), **hats("h_old", "h_real", "o_real", -1), 56: I("cowbell_old", -3)}),
     ("JUNGLE", {36: I("k_break"), 35: I("k_boom", 1), 38: I("s_break"), 40: I("s_break", 3, 70), 37: I("r_shot", 3), 39: I("c_short", 3), **hats("h_real", "h_real", "o_real", 2), 51: I("ride", 1)}),
     ("BIG BEAT", {36: I("k_wood", 0, 108), 35: I("k_break", -2), 38: I("s_dry"), 40: I("s_fat", -2), 39: I("c_hard", -2), **hats("h_real", "h_box", "o_real")}),
     ("ROOM", {36: I("k_wood"), 35: I("k_dry", -2), 38: I("s_dry", 1), 40: I("s_tight"), 39: I("c_club", 2), **hats("h_real", "h_old", "o_real"), **toms("conga_lo", -7, -4, -1, 2, 5, 9)}),
     ("LO-FI", {36: I("k_dry", -4), 35: I("k_break", -5), 38: I("s_fat", -5), 40: I("s_break", -5), 37: I("r_shot", -6), 39: I("c_short", -5), 49: I("crash", -8), 51: I("ride", -6), **hats("h_old", "h_box", "o_real", -6)})]
ins, rows = [], []
for n, o in K:
    m = {**B, **o}; r = []
    for k in range(LO, LO + N):
        if k not in m: r.append(255); continue
        if m[k] not in ins: ins.append(m[k])
        r.append(ins.index(m[k]))
    rows.append(r)
assert len(ins) < 255
if __name__ == "__main__":
    (D.parent / "dsp/kits.h").write_text("/* SPDX-License-Identifier: MPL-2.0 */\n/* made by tools/kits.py */\ntypedef struct { uint8_t d; int8_t tune; uint8_t lev; int8_t pan; uint8_t dec; } ins_t;                 /* half semitones; %; +-64; 1/100 s to nothing, 0 as it is */\n"
        + f"#define NKIT {len(K)}u\n#define KIT_LO {LO}u\n#define KIT_N {N}u\nstatic const char *const KIT_NAME[NKIT] = {{{', '.join(chr(34) + n + chr(34) for n, _ in K)}}};\n"
        + "static const ins_t INS[] = {" + ", ".join("{%d, %d, %d, %d, %d}" % i for i in ins) + "};\nstatic const uint8_t KIT[NKIT][KIT_N] = {\n" + ",\n".join("    {" + ", ".join(map(str, r)) + "}" for r in rows) + "};\n")
    print(len(K), "sets,", len(ins), "instruments")
