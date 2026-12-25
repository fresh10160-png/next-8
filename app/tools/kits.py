#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""the rhythm sets -> dsp/kits.h: which drum a key plays, its tuning (semitones), level (%), place, and a shorter end (1/100 s)"""
import json
from pathlib import Path
D = Path(__file__).resolve().parent; NM = json.load(open(D / "drums.json")) if (D / "drums.json").exists() else []; LO, N = 24, 64
USED = []
def I(d, tune=0, lev=100, pan=0, dec=0):
    if d not in USED: USED.append(d)
    return (d, round(tune * 2), lev, pan, dec)
# keys as in the General MIDI map; under it, the kicks and snares that the set does not have in the middle
B = {24: I("k_dirt"), 25: I("k_elec"), 26: I("k_dry3"), 27: I("k_club"), 28: I("k_break"), 29: I("s_tight"), 30: I("s_break"), 31: I("s_clip"), 32: I("s_boom2"), 33: I("s_dry"), 34: I("s_fat"),
     35: I("k_club2"), 36: I("k_club3"), 37: I("r_club"), 38: I("s_club"), 39: I("c_club"), 40: I("s_club3"), 41: I("t_club1", -3, pan=6), 42: I("h_club"), 43: I("t_club1"), 44: I("h_dry"), 45: I("t_club2"), 46: I("o_club"), 47: I("t_club2", 3, pan=-6), 48: I("t_club3"),
     49: I("y_crash"), 50: I("t_club3", 3, pan=-6), 51: I("y_ride"), 52: I("y_boom", 2), 53: I("y_ride3", 2, 80), 54: I("p_tamb"), 55: I("y_crash", 6, 80, 20, 45), 56: I("p_bell"), 57: I("y_crash", -3, 90, 28), 58: I("p_tambshk", -8, 90), 59: I("y_ride2"),
     60: I("p_bongo2"), 61: I("p_bongo"), 62: I("p_congaslap"), 63: I("p_conga2"), 64: I("p_conga"), 65: I("p_timb2"), 66: I("p_timb"), 67: I("p_agogo2"), 68: I("p_agogo"), 69: I("p_cabasa"), 70: I("p_maraca"), 71: I("p_shake2"), 72: I("p_shake2", 4, 80, 20),
     73: I("p_scrape", 3, dec=16), 74: I("p_scrape"), 75: I("p_clave"), 76: I("p_block2"), 77: I("p_block"), 78: I("p_block", -7), 79: I("p_block2", -9), 80: I("p_tri2", 0, 90, 0, 14), 81: I("p_tri2"), 82: I("p_shake"), 83: I("p_tambshk"), 84: I("p_snap"), 85: I("c_real"), 86: I("s_tap"), 87: I("x_noise")}
def toms(d, *t): a = t or (-3, 0, 0, 3, 0, 3); return {k: I(d + str(j), x) for k, j, x in zip((41, 43, 45, 47, 48, 50), (1, 1, 2, 2, 3, 3), a)}
def hats(c, p, o, t=0, l=100): return {42: I(c, t, l), 44: I(p, t, l), 46: I(o, t, l)}
BOX = {49: I("y_boom"), 57: I("y_boom", -2), 56: I("p_bellbox"), 62: I("p_cboom3"), 63: I("p_cboom2"), 64: I("p_cboom1"), 70: I("p_marbox"), 75: I("p_clavebox"), 37: I("r_boom"), **toms("t_boom")}
WORLD = {60: I("p_tabla", 3), 61: I("p_tabla"), 65: I("p_pand"), 66: I("p_pand2"), 78: I("p_surdo"), 79: I("p_surdo2")}
K = [("HOUSE", {}),
     ("TECHNO", {36: I("k_club3", -1.5), 35: I("k_dirt"), 38: I("s_club2"), 40: I("s_tight"), 37: I("r_tiny"), 39: I("c_box"), **hats("h_club2", "h_box", "o_club", 1), 82: I("p_shake2")}),
     ("ACID", {36: I("k_box"), 35: I("k_club2"), 38: I("s_box"), 40: I("s_box2"), 39: I("c_boom"), 37: I("r_boom"), **hats("h_box", "h_dry", "o_dry"), **toms("t_syn"), 56: I("p_bellbox")}),
     ("TRANCE", {36: I("k_club3", 1.5, 100, 0, 42), 35: I("k_club"), 38: I("s_club4"), 40: I("s_hyper"), 39: I("c_wide"), **hats("h_club", "h_dry", "o_club", .5)}),
     ("HARD", {36: I("k_dirt2"), 35: I("k_dirt"), 38: I("s_hard"), 40: I("s_hyper2"), 39: I("c_hard"), **hats("h_club2", "h_box", "o_club", 2), **toms("t_elec"), 86: I("s_hyper", -5)}),
     ("ELECTRO", {**BOX, 36: I("k_boom"), 35: I("k_elec"), 38: I("s_boom2"), 40: I("s_boom"), 39: I("c_boom"), **hats("h_boom", "h_boom", "o_boom")}),
     ("BOOM", {**BOX, 36: I("k_boom3"), 35: I("k_boom2"), 38: I("s_both"), 40: I("s_boom3"), 39: I("c_short"), 37: I("r_tiny2"), **hats("h_boom", "h_box", "o_boom2", 2), 84: I("p_snap")}),
     ("HIP HOP", {36: I("k_dry"), 35: I("k_dry2"), 38: I("s_fat"), 40: I("s_funk"), 37: I("r_snare"), 39: I("c_dry"), **hats("h_real", "h_foot", "o_real"), 56: I("p_bellold"), 51: I("y_ride2"), **toms("t_room")}),
     ("JUNGLE", {36: I("k_break"), 35: I("k_break2"), 38: I("s_break"), 40: I("s_break2"), 37: I("x_ghost"), 39: I("s_break3"), 29: I("s_break4"), **hats("h_real2", "h_foot2", "o_real2"), 51: I("y_ride3"), 59: I("y_ride2"), 54: I("p_tambbrk"), **toms("t_room", -1, 2, 2, 5, 2, 5)}),
     ("BIG BEAT", {36: I("k_dirt", -1), 35: I("k_dry3"), 38: I("s_dry"), 40: I("s_dry2"), 39: I("c_real"), 37: I("r_shot"), **hats("h_room", "h_foot", "o_room"), 51: I("y_ride2"), **toms("t_room"), 54: I("p_tambhit")}),
     ("ROOM", {**WORLD, 36: I("k_dry3", -1), 35: I("k_stomp"), 38: I("s_funk2"), 40: I("s_brush"), 37: I("r_snare2"), 39: I("s_tap"), **hats("h_real", "h_foot", "o_real2"), 51: I("y_ride2"), **toms("t_roomb")}),
     ("LO-FI", {36: I("k_old"), 35: I("k_dry2", -4), 38: I("s_old"), 40: I("s_fat", -5), 37: I("r_tiny3"), 39: I("c_dry2", -4), **hats("h_old", "h_old2", "o_old"), 56: I("p_bellold"), 54: I("p_tambold"), 49: I("y_crash", -7), 51: I("y_ride2", -5), **toms("t_old")})]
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
    miss = [d for d in USED if d not in NM]; assert not miss, miss
    (D.parent / "dsp/kits.h").write_text("/* SPDX-License-Identifier: MPL-2.0 */\n/* made by tools/kits.py */\ntypedef struct { uint8_t d; int8_t tune; uint8_t lev; int8_t pan; uint8_t dec; } ins_t;                 /* half semitones; %; +-63; hundredths of a second */\n"
        + f"#define NKIT {len(K)}u\n#define KIT_LO {LO}u\n#define KIT_N {N}u\nstatic const char *const KIT_NAME[NKIT] = {{{', '.join(chr(34) + n + chr(34) for n, _ in K)}}};\n"
        + "static const ins_t INS[] = {" + ", ".join("{%d, %d, %d, %d, %d}" % (NM.index(i[0]), *i[1:]) for i in ins) + "};\nstatic const uint8_t KIT[NKIT][KIT_N] = {\n" + ",\n".join("    {" + ", ".join(map(str, r)) + "}" for r in rows) + "};\n")
    print(len(K), "sets,", len(ins), "instruments,", len(USED), "drums")
