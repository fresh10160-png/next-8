#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""app/patterns.h: the first patterns, written here. 96 ticks a quarter; a drum's key as in the General MIDI map."""
import json, struct
from pathlib import Path
import kits, tones
TONE = {n: i for i, (_, n, _) in enumerate(tones.T)}; KITS = {n: i for i, (n, _) in enumerate(kits.K)}
NPT = 26; PT = {n: i for i, n in enumerate("tone toneh level pan key cut res atk dec rel lwave lrate lpit lflt lamp ptime porta rev cho bend out mute rnd efx x1 x2".split())}
Q0 = dict(level=100, pan=64, key=64, cut=64, res=64, atk=64, dec=64, rel=64, lrate=64, ptime=20, rev=24, bend=2)
BD, BD2, RIM, SD, CLP, SD2, CH, PH, OH, LT, MT, CR, HT, RD, TB, COW, CG1, CG2, SHK, CAB, MAR, LBG = 36, 35, 37, 38, 39, 40, 42, 44, 46, 41, 45, 49, 48, 51, 54, 56, 62, 63, 70, 69, 71, 61
def gate(t): return t if t <= 96 else 96 + ((t - 94) >> 2) if t < 512 else min(255, 200 + ((t - 480) >> 6))
def note(n): return "C C#D D#E F F#G G#A A#B ".index(n[:-1].ljust(2)) // 2 + 12 * (int(n[-1]) + 1) if isinstance(n, str) else n
class Pat:                                                       # qz: kind, resolution, groove, TIMING, velocity, parts left out. A shuffle of TIMING 0..100 is 50..90 %: 10 is 54 %, not 100
    def __init__(s, name, bpm, meas=2, qz=(0, 4, 0, 100, 50, 0), arp=(0, 4, 50, 65, 1, 0), fx=(3, 64, 80, 40, 2, 24, 48, 64)): s.off = {}; s.name, s.bpm, s.meas, s.qz, s.arp, s.fx = name, bpm, meas, qz, arp, fx; s.q = [dict(Q0) for _ in range(8)]; s.ev = []
    def part(s, p, tone, off=0, **k): s.off[p] = off; tone = (TONE if p else KITS)[tone]; s.q[p].update(k); s.q[p]["tone"] = tone & 127; s.q[p]["toneh"] = tone >> 7; return s
    def add(s, t, p, k, v, g): s.ev.append((int(t) % (s.meas * 384), 0, p, note(k), max(1, min(127, int(v))), gate(max(1, int(g)))))
    def dr(s, key, row, v=100, bars=None):                       # x a hit, X an accent, o a soft one, - none; sixteenths
        row = row.replace(" ", ""); n = len(row); assert n % 16 == 0 and s.meas * 16 % n == 0, (s.name, key, row)
        for b in range(s.meas * 16 // n if bars is None else 1):
            for i, c in enumerate(row):
                if c != "-": s.add(((0 if bars is None else bars * 16) + b * n + i) * 24, 0, key, {"x": v, "X": v + 24, "o": v * .55}[c], 12)
        return s
    def sy(s, p, seq, v=96, step=24, at=0):                      # a word is a sixteenth: a note (or notes with +), how long it sounds after a colon, in steps; ! an accent; . a rest, .5 five of them; | a bar's end
        for n, bar in enumerate(seq.split("|")):
            t = at + n * 16 * step
            for w in bar.split():
                if w[0] == ".": t += step * int(w[1:] or 1); continue
                x, _, l = w.partition(":"); acc = x.endswith("!"); x = x.rstrip("!")
                for k in x.split("+"): s.add(t, p, k, v + 22 * acc, float(l or 1) * step * (.92 if float(l or 1) <= 1 else 1))
                t += step
            assert t == at + (n + 1) * 16 * step and t <= s.meas * 384, (s.name, p, n + 1, bar)              # every bar is whole
        return s
    def knob(s, p, prm, a, b, t0, t1, every=12):
        for t in range(t0, t1, every): s.ev.append((t, 1, p, PT[prm], round(a + (b - a) * (t - t0) / (t1 - t0)), 0))
        return s
    def loop(s, p, bars):                                        # what stands in the first bars, over the rest
        for e in [e for e in s.ev if e[2] == p]:
            for b in range(1, s.meas // bars): s.ev.append((e[0] + b * bars * 384, *e[1:]))
        return s
    def raw(s):
        ev = sorted(set(s.ev))[:768]; h = struct.pack("<I8sHBBB3x", 0x3138584E, s.name.encode().ljust(8)[:8], round(s.bpm * 10), s.meas, 4, 0) + bytes(s.fx) + bytes(s.qz) + bytes(s.arp)
        for q in s.q: h += bytes(q.get(n, 0) for n in PT)
        h = h[:252].ljust(252, b"\0"); return h + struct.pack("<HH", len(ev), 0) + b"".join(struct.pack("<I", t << 18 | p << 15 | k << 14 | a << 7 | v) for t, k, p, a, v, g in ev) + bytes(e[5] for e in ev)
L = []
def P(*a, **k): p = Pat(*a, **k); L.append(p); return p
# 1
p = P("Daylight", 122, 4, qz=(3, 1, 0, 14, 50, 0), fx=(7, 64, 62, 58, 1, 30, 60, 76)); p.part(0, "HOUSE", rev=8).part(1, "HOUSE BASS").part(2, "HOUSE PIANO", rev=22, cho=18).part(3, "WARM PAD", off=-3, rev=0, cho=70).part(4, "PLUCK", off=-2, rev=74, cho=20)
p.dr(BD, "X---X---X---X---" * 3 + "X---X---X---X-o-", 100).dr(CLP, "----X-------X---", 88).dr(CH, "o-xoo-xoo-xoo-xo", 58).dr(OH, "--x---x---x---x-", 74).dr(SHK, "xoooxoooxoooxooo", 40).dr(RIM, "---x--o----o----" + "---x--o---o--o--", 66)
p.dr(CG2, "-" * 16 + "----------o--x--", 66).dr(CG1, "-" * 16 + "-----------x----", 66).dr(SD2, "-" * 48 + "-------o-----o-o", 62)
p.sy(1, "C2!:1.6 .2 C2:.8 .2 D#2:1.4 .3 C2:.8 . G1:.7 A#1:1.3 .2 | C2!:1.6 .2 C2:.8 .2 D#2:1.4 .3 G2:.7 F2:.7 D#2:.8 . C2:1.3 . | G#1!:1.6 .2 G#1:.8 .2 C2:1.4 .3 G#1:.8 . D#2:.7 C2:1.3 .2 | A#1!:1.6 .2 A#1:.8 .2 D2:1.4 .3 F2:.8 . D2:.7 B1:1.3 .2", 98)
CH4 = (("A#3+D4+D#4+G4",) * 2, ("A#3+D4+D#4+G4",) * 2, ("G3+C4+D#4+A#4",) * 2, ("A#3+C4+D4+F4", "G3+B3+D#4+F4"))       # Cm9, Cm9, Ab maj9, Bb9 to G7
p.sy(2, "|".join(f"{c}!:1.5 .2 {c}:1.1 .2 {c}!:1.7 .3 {e}:1.2 .2 {e}!:1.9 .2" for c, e in CH4), 84)
p.sy(3, "D#4+G4+A#4:31.5 .15 | .16 | D#4+G4+C5:15.7 .15 | D4+F4+A#4:9.7 .9 B3+F4+G4:5.7 .5", 84)
p.sy(4, ".6 G5!:1.4 . A#5 .2 G5:1.4 .4 | .4 F5:1.4 . D#5 .3 C5:2 .5 | .6 G5!:1.4 . A#5 .2 C6:1.8 .4 | .4 A#5:1.4 . G5 .3 F5 . D#5 . D5:1.6 .", 92).knob(3, "cut", 52, 70, 0, 1536, 48)
# 2: a slide is a note that lasts into the next
p = P("Acid 16", 130, 4, fx=(6, 64, 50, 52, 2, 24, 48, 64)); p.part(1, "ACID SQUARE", cut=52, res=104, rev=26).part(2, "ORGAN STAB", rev=40).part(0, "ACID", rev=6)
p.dr(BD, "X---x---x---x---", 106).dr(CH, "x-o-x-o-x-o-x-oo", 64).dr(OH, "--x---x---x---x-", 74).dr(CLP, "----x-------x---", 84).dr(SD2, "-" * 48 + "-------------o-o", 70).dr(SHK, "-x-x-x-x-x-x-x-x", 40)
A = "C2! C2 C3:1.3 C2 D#2!:1.3 C2 . A#1:1.3 C2! C3 C2 . F2:1.3 D#2! C2 G1"; B = "C2! C2 C3:1.3 C2 D#2! . C2 A#1 C2:1.3 G2! F2:1.3 D#2 C3! C2 A#1:1.3 B1"
p.sy(1, f"{A} | {B} | {A} | {B}", 94).sy(2, ".10 C4+D#4+G4! .5 | .6 A#3+D4+F4 .2 A#3+D4+F4 .6 | .10 C4+D#4+G4! .5 | .6 A#3+D4+F4! .2 C4+F4+G4 .6", 90).knob(1, "cut", 26, 98, 0, 1152, 24).knob(1, "cut", 98, 40, 1152, 1536, 24)
# 3
p = P("Deep", 122, 4, qz=(3, 1, 0, 22, 50, 0)); p.part(1, "SUB BASS").part(2, "E PIANO", rev=44, cho=50).part(3, "SOFT PAD", off=-3, rev=70).part(0, "HOUSE", rev=12)
p.dr(BD, "X---x---x---x---", 104).dr(CH, "o-xo-ox-o-xo-oxo", 60).dr(OH, "--x---x---x---x-", 76).dr(CLP, "----x-------x---", 88).dr(SHK, "oxoxoxoxoxoxoxox", 44).dr(CG1, "---o--x----o--x-", 66).dr(CG2, "x------o--x-----", 56)
p.sy(1, "F1!:2.5 .2 F1:.8 . G#1:1.5 . F1:1.5 .2 C2:.8 . D#2:.8 .3 | C#1!:2.5 .2 C#1:.8 . F1:1.5 . D#1:1.5 .2 D#1:.8 . G1:.8 . A#1:.8 .", 100).loop(1, 2)
p.sy(2, "G#3+C4+D#4+G4!:2 .3 G#3+C4+D#4+G4:.9 .2 G#3+C4+D#4+G4:2.5 .8 | G#3+C4+D#4+F4!:2 .3 G#3+C4+D#4+F4:.9 .2 G3+A#3+D4+F4:3 .8", 84).loop(2, 2).sy(3, "F3+G#3+C4:15.7 .15 | C#3+G#3+F4:6.8 .6 D#3+A#3+G4:8.7 .8", 70).loop(3, 2)
# 4
p = P("Sunrise", 138, 4, arp=(0, 4, 60, 66, 4, 0)); p.part(1, "ROLLER", cut=60).part(2, "TRANCE LEAD", cut=52, rev=60, cho=50).part(3, "STRING PAD", off=-2, rev=70).part(0, "TRANCE", rev=14)
p.dr(BD, "X---x---x---x---", 108).dr(OH, "--x---x---x---x-", 80).dr(CH, "oooooooooooooooo", 48).dr(CLP, "----x-------x---", 84)
for b, (r, x, y, z) in enumerate((("A1", "A4", "C5", "E5"), ("F1", "A4", "C5", "F5"), ("C2", "G4", "C5", "E5"), ("G1", "G4", "B4", "D5"))): p.sy(1, f". {r} {r} {r}! " * 4, 92, at=b * 384); p.sy(2, f"{x}! {y} {z} {y} {x} {z}! {y} {z} {x}! {y} {z} {y} {x} {y}! {z} {y}", 86, at=b * 384); p.sy(3, f"{x[:-1]}3+{y[:-1]}4+{z[:-1]}4:15.7 .15", 76, at=b * 384)
p.knob(2, "cut", 30, 96, 0, 1536, 24)
# 5
p = P("Big Beat", 112, 2, qz=(2, 4, 13, 70, 60, 0)); p.part(1, "FM BASS").part(2, "CLAV", rev=30).part(3, "RAVE STAB", off=-2, rev=40).part(0, "BIG BEAT", rev=20)
p.dr(BD, "X--x--x---x---x-", 108).dr(SD, "----X--o-o--X---", 104).dr(CH, "x-x-x-x-x-x-x-xx", 62).dr(OH, "------x-------x-", 72)
p.sy(1, "E1! . E1 . G1 .2 E1 . A1! . G1 . E1 D1 . | E1! . E1 . G1 . B1 . A1 . G1 . E1 . D1 D#1", 98).sy(2, ".2 B3+D4 .3 B3+D4! .5 B3+E4 .3", 86).loop(2, 1).sy(3, "E3+B3+E4!:2 .15 | .10 D3+A3+D4!:1.5 .5", 100)
# 6
p = P("Breaks", 172, 4); p.part(1, "SUB BASS").part(2, "SOFT PAD", off=-1, rev=80, cho=60).part(3, "BELL", off=-5, rev=80).part(0, "JUNGLE", rev=16)
p.dr(BD, "X---------x-----X-x-------x-----", 108).dr(SD, "----X-------X---", 106).dr(SD2, "-------o-o-----o", 60).dr(CH, "x-x-x-xox-x-x-x-", 60).dr(RD, "x---x---x---x---", 40)
p.sy(1, "F1!:5.5 .5 F1 .2 G#1:3.5 .3 C2 .2 | D#1!:5.5 .5 D#1 .2 F1:3 .6 | C#1!:5.5 .5 C#1 .2 F1:3.5 .3 G#1 .2 | D#1!:5.5 .5 D#1 .2 G1:3.5 .3 A#1 .2", 104)
p.sy(2, "G#3+C4+F4+G4:31.5 .15 | .16 | G#3+C4+D#4+F4:15.6 .15 | G3+A#3+D#4+F4:15.6 .15", 72).sy(3, ".4 C5 .2 G4 .2 D#5 .5 | .3 A#4 .5 F4 .6", 78).loop(3, 2)
# 7
p = P("Hip Hop", 91, 4, qz=(3, 1, 0, 34, 50, 0), fx=(1, 60, 60, 40, 1, 24, 50, 70)); p.part(1, "SUB BASS").part(2, "E PIANO", rev=34, cho=30, cut=60).part(3, "VOICE OH", off=-5, rev=60).part(0, "HIP HOP", rev=14)
p.dr(BD, "X------x--x-----X--x------x-----", 108).dr(SD, "----X-------X---" * 3 + "----X-------X--o", 102).dr(CH, "x-xox-x-x-xox-xo", 60).dr(OH, "-" * 16 + "--------------x-", 62).dr(TB, "----x-------x---", 48)
p.sy(1, "D1!:3 .6 D1:.8 .2 F1:1.5 . A1:.8 . C2:.8 . | A#0!:2.5 .2 A#0:.8 .6 C1:1.5 . E1:.8 . G1:.8 .", 102).loop(1, 2).sy(2, "F3+A3+C4+E4!:6 .9 F3+A3+C4+E4:1.5 .5 | F3+A3+A#3+D4!:6 .9 E3+G3+A#3+D4:4 .5", 82).loop(2, 2).sy(3, ".16 | .8 A4:3 .3 G4:2 .3", 84, at=768)
# 8
p = P("Electro", 126, 2); p.part(1, "SQUARE BASS", cut=70).part(2, "PLUCK", rev=40).part(3, "BRASS HIT", off=-3, rev=46).part(0, "ELECTRO", rev=10)
p.dr(BD, "X--x--x---x--x--", 108).dr(SD, "----X-------X---", 96).dr(CLP, "----x-------x---", 76).dr(CH, "xoxxoxxoxoxxoxxo", 56).dr(OH, "--x-------x-----", 66).dr(COW, "---x--x----x--x-", 50)
p.sy(1, "G1 G2 . G1 G2! . G1 A#1 . A#2 C2 . G1 G2! F1 F2 | G1 G2 . G1 G2! . G1 D2 . D#2 D2 . A#1 C2! F1 F#1", 96).sy(2, "D5 . A#4 D5 . G4 . A#4 C5! . A#4 G4 . F4 G4 .", 84).loop(2, 1).sy(3, "G3+A#3+D4!:3 .15", 88)
# 9 to 11: the three the sound was first set by, against how loud each part of the original's own patterns stands (docs/ENGINE.md)
p = P("House", 124, 8, qz=(3, 1, 0, 10, 50, 0), fx=(3, 60, 72, 40, 2, 24, 60, 72)); p.part(0, "HOUSE", rev=22).part(1, "HOUSE BASS").part(2, "STRING PAD", rev=48, cho=76).part(3, "HOUSE STAB", rev=54, cho=32)
p.dr(BD, "X---X---X---X---", 100).dr(CLP, "-" * 32 + ("----x-------x---" * 6), 100).dr(OH, "-" * 16 + "--x---x---x---x-" * 7, 80).dr(PH, "-" * 16 + "-o-oo--o-oo--o--" * 7, 80).dr(CAB, "-" * 64 + "--o--o-x--o--o-x" * 4, 78).dr(RIM, ("-" * 64 + "---x--o---x----o" * 4), 80).dr(SD, ("-" * 48 + "-------------o-x") * 2, 80).dr(CG1, "-" * 80 + "-------o--x-----" + "-" * 16 + "-------o--x-----", 84).dr(LBG, "-" * 80 + "----------o--o--" + "-" * 16 + "----------o--o--", 84).dr(CR, "-" * 64 + "x" + "-" * 63, 84)
H1 = "A1!:1.5 .2 A1:.8 .2 C2:1.2 . A1:.8 . G1!:1.5 .2 A1:.7 E1:1.3 ."; H2 = "F1!:1.5 .2 F1:.8 .2 A1:1.2 . F1:.8 . C2!:1.5 .2 A1:.7 F1:1.3 ."; H3 = "E1!:1.5 .2 E1:.8 .2 G1:1.2 . E1:.8 . B1!:1.5 .2 G1:.7 G1:1.3 ."
p.sy(1, "|".join((H2, H3, H1, H1, H2, H3)), 94, at=768)
for b, (c, n) in {0: ("A3+C4+E4+G4+B4", 31.7), 2: ("F3+A3+C4+E4+G4", 15.7), 3: ("E3+G3+B3+D4+F#4", 15.7), 4: ("A3+C4+E4+G4+B4", 31.7), 6: ("F3+A3+C4+E4+G4", 15.7), 7: ("E3+G3+B3+D4+F#4", 15.7)}.items(): p.sy(2, f"{c}:{n} .15", 96, at=b * 384)
p.sy(3, "|".join(f".3 {c}:1.4 .2 {c}:1.2 .4 {c}!:1.4 .2 {c}:1.2 ." for c in ("C4+E4+G4+B4", "C4+E4+G4+B4", "A3+C4+E4+G4", "G3+B3+D4+F#4")), 80, at=1536)
p.knob(2, "cut", 46, 64, 0, 768, 24).knob(3, "cut", 51, 73, 1536, 3072, 24)
p = P("Trance", 142, 8, fx=(7, 64, 80, 66, 5, 40, 48, 55)); p.part(0, "HOUSE", rev=20).part(1, "ROLLER").part(2, "SWEEP PAD", rev=38, cho=80).part(3, "ACID SAW", rev=44, pan=71)
p.dr(BD, "X---X---X---X---", 100).dr(OH, "-" * 32 + "--x---x---x---x-" * 6, 82).dr(PH, "oo-ooo-ooo-ooo-o", 94).dr(CLP, "-" * 64 + "----x-------x---" * 4, 100).dr(TB, "-" * 64 + "-o-o-o-o-o-o-o-o" * 4, 80).dr(SD, "-" * 112 + "--------o-o-oxxX", 84).dr(CR, "-" * 64 + "x" + "-" * 63, 84)
p.sy(1, "|".join((f". {r}1:.7 {r}1!:.75 {r}1:.7 . {r}1:.7 {r}1!:.75 {r}2:.7 " * 2) for r in "AAAAFFGG"), 88)
p.sy(3, "|".join(["A2 A2:.6 A3!:1.1 C3:.6 . A2:.6 E3!:1.1 G3:.7 . A2!:.6 A3:1.1 G#3:.6 A2:.6 . C3!:1.1 G2:.7"] * 6), 88, at=768)
p.sy(2, "|".join(f"{c}:31.5 .15 | .16" for c in ("A3+C4+E4+A4", "A3+C4+E4+A4", "F3+A3+C4+F4", "G3+B3+D4+G4")), 96)
p.knob(3, "cut", 44, 88, 768, 3072, 24).knob(1, "cut", 58, 70, 0, 1536, 48).knob(2, "cut", 60, 82, 0, 3072, 48)
p = P("Trip Hop", 84, 8, qz=(3, 1, 0, 28, 50, 0), fx=(4, 54, 76, 40, 2, 20, 60, 70)); p.part(0, "LO-FI", rev=26).part(1, "SUB BASS").part(2, "WARM PAD", rev=58, cho=64).part(4, "VOICE OH", off=-4, rev=70)
p.dr(BD, "X------x--x-----X--o---x--xo----", 104).dr(SD, "----X-------X---", 100).dr(SD2, "-" * 16 + "-------o-----o-o", 60).dr(PH, "x-o-x-o-x-o-x-o-", 70).dr(RIM, "-" * 16 + "--------------x-", 76).dr(MAR, "--o---o---o---o-", 70).dr(CR, "x" + "-" * 127, 64)
p.sy(1, "A1!:5 .6 A1:1.5 .2 C2:2 .3 G1:1.8 . | F1!:6 .6 F1:1.5 .2 A1:3 .3 C2:1.8 . | A1!:5 .6 A1:1.5 .2 C2:2 .3 G1:1.8 . | E1!:6 .6 E1:1.5 .2 G#1:3 .3 B1:1.8 .", 100).loop(1, 4)
p.sy(2, "|".join(f"{c}:15.6 .15" for c in ("A3+C4+E4+G4+B4", "F3+A3+C4+E4+A4", "A3+C4+E4+G4+C5", "E3+G#3+B3+D4+G4") * 2), 92)
p.sy(4, ".4 E5:6 .7 D5:4 .3 | C5:10 .15 | .4 A4:8 .11 | .8 B4:6 .7", 84, at=1536); p.knob(2, "cut", 51, 68, 0, 1536, 24).knob(2, "cut", 68, 59, 1536, 3072, 24)
# 12
p = P("Garage", 128, 4, qz=(3, 1, 0, 24, 50, 0), fx=(1, 64, 74, 40, 1, 24, 48, 64)); p.part(0, "HOUSE", rev=26).part(1, "ORGAN BASS", rev=6).part(2, "ORGAN STAB", rev=36).part(3, "VOICE CUT", off=-2, rev=58)
p.dr(BD, "X---x---x---x-o-", 100).dr(CLP, "----x-------x---", 96).dr(RIM, "---o--x----o---x", 66).dr(CH, "xoxxxoxxxoxxxoxx", 56).dr(OH, "--x---x---x---x-", 74).dr(SHK, "oxoxoxoxoxoxoxox", 44)
p.sy(1, "C2!:1.5 .2 C2:.8 .2 D#2:1.5 . C2:.8 .2 G1:1.4 . A#1:.8 . B1:.8 | C2!:1.5 .2 C2:.8 .2 G2:1.5 . F2:.8 .2 D#2:1.4 . C2:.8 A#1:.8 G1:.8", 98).loop(1, 2)
p.sy(2, ".3 D#4+G4+A#4 .2 D#4+G4+A#4! .2 D#4+G4+A#4 .4 D4+F4+A#4 . | .3 D#4+G4+C5 .2 D#4+G4+C5! .2 F4+G#4+C5 .3 D4+G4+B4 .2", 94).loop(2, 2).sy(3, ".10 G4 . A#4 .3 | .6 C5 .3 G4 .5", 92).loop(3, 2)
# 13
p = P("Techno", 136, 4, fx=(6, 64, 76, 60, 5, 30, 40, 50)); p.part(0, "TECHNO", rev=16).part(1, "ROUND BASS").part(2, "DUB CHORD", off=-1, rev=64).part(3, "METAL STAB", off=-6, rev=40).part(4, "DARK PAD", off=-6, rev=30)
p.dr(BD, "X---x---x---x---", 106).dr(CH, "--x---x---x---xo", 64).dr(OH, "--x---x---x---x-", 66).dr(RD, "x-o-x-o-x-o-x-o-", 40).dr(CLP, "----x-------x---", 68).dr(LT, "-------x--x-----", 60).dr(RIM, "x--x--x--x--x-x-", 46)
p.sy(1, ".2 D1 D1 .2 D1 F1 .2 D1 D1 . C1 D1 .", 98).loop(1, 1).sy(2, "D3+F3+A3+C4! .10 D3+F3+A3+C4 .4 | .6 D3+F3+A3+C4 .9", 92).loop(2, 2).sy(3, ".3 D5 .2 A4 .4 F5 .4", 78).loop(3, 1).sy(4, "D3+A3+E4:31.5 .15 | .16 | G3+C4+F4:31.5 .15 | .16", 76).knob(2, "cut", 48, 86, 0, 1536, 24)
# 14
p = P("Jungle", 166, 4, fx=(3, 70, 78, 40, 2, 24, 50, 70)); p.part(0, "JUNGLE", rev=20).part(1, "REESE").part(2, "CHOIR", off=-1, rev=74, cho=50).part(3, "VOICE AH", off=-4, rev=66)
p.dr(BD, "X-X-------XX----" * 3 + "X-X-----X-XX----", 106).dr(SD, "----X--o-o--X--o" * 3 + "----X--o-X--X-oX", 100).dr(CH, "x-x-x-x-x-x-x-x-", 62).dr(RD, "x-o-x-o-x-o-x-o-", 38)
p.sy(1, "F1!:9.5 .9 C2:1.8 . D#2:3.8 .3 | C#2!:9.5 .9 D#2:1.8 . C2:3.8 .3 | F1!:9.5 .9 G#1:1.8 . A#1:3.8 .3 | C#2!:7.5 .7 D#2:3.8 .3 C2:1.8 . G1:1.8 .", 104)
p.sy(2, "G#3+C4+D#4+G4:15.7 .15 | G#3+C4+D#4+F4:15.7 .15 | G#3+C4+D#4+G4:15.7 .15 | F3+G#3+C4+D#4:7.7 .7 G3+A#3+D#4+F4:7.7 .7", 82).sy(3, ".8 C5:3 .2 A#4:2.5 .4 | G#4:6 .15", 86, at=768)
# 15
p = P("Hoover", 140, 4, qz=(0, 4, 0, 100, 50, 0), fx=(5, 64, 78, 40, 3, 40, 60, 76)); p.part(0, "HARD", rev=16).part(1, "FIFTH BASS").part(2, "HOOVER", rev=48, cho=70).part(3, "RAVE STAB", rev=44, cho=40)
p.dr(BD, "X---x---x---x---", 106).dr(CLP, "----x-------x---", 96).dr(OH, "--x---x---x---x-", 78).dr(CH, "xoxoxoxoxoxoxoxo", 50).dr(SD, "-" * 48 + "--------x-x-xxxx", 80)
p.sy(1, ".2 E1 .3 E1 .3 E1 .3 G1 E1", 98).loop(1, 1).sy(2, "E3!:2.5 .2 G3:1.5 . E3:1.5 . D3:2.5 .2 E3:4 .5 | B3!:2.5 .2 A3:1.5 . G3:1.5 . F#3:2.5 .2 E3:4 .5", 98).loop(2, 2).sy(3, ".6 E4+G4+B4! .2 E4+G4+B4 .6 | .6 D4+F#4+A4! .2 D4+F#4+A4 .6", 98, at=768)
# 16
p = P("Ambient", 96, 8, qz=(0, 4, 0, 100, 50, 0), arp=(0, 4, 40, 66, 3, 0), fx=(4, 80, 92, 40, 1, 20, 60, 80)); p.part(0, "BOOM", off=-6, rev=50).part(1, "SUB BASS").part(2, "GLASS PAD", rev=80, cho=50).part(3, "BELL", off=-4, rev=90).part(4, "AIRY", off=-7, rev=80)
p.dr(BD, "X---------o-----", 84).dr(RIM, "------------x---", 50).dr(SHK, "-" * 64 + "o-x-o-x-o-x-o-x-" * 4, 40).dr(OH, "-" * 64 + "------x---------" * 4, 42)
for b, (r, c) in enumerate((("D2", "D3+A3+E4+F#4"), ("B1", "B2+F#3+C#4+D4"), ("G1", "G2+D3+A3+B3"), ("A1", "A2+E3+B3+C#4"))): p.sy(1, f"{r}:30 .15", 92, at=b * 768); p.sy(2, f"{c}:31.5 .15", 84, at=b * 768); p.sy(4, f"{c.split('+')[-1]}:31 .15", 70, at=b * 768)
p.sy(3, ".2 A5 .2 F#5 .3 E5 .6 | D5 .4 A4 .4 B4 .5 | .2 F#5 .2 D5 .3 C#5 .6 | E5 .5 C#5 .2 A4 .6", 78).loop(3, 4)
MIX = Path(__file__).resolve().parent / "mix.json"                 # the levels, set by mix.py --balance
for p in L:
    for i, v in (json.load(open(MIX)) if MIX.exists() else {}).get(p.name, {}).items(): p.q[int(i)]["level"] = v
if __name__ == "__main__":
    raw = [p.raw() for p in L]; off = [0]; data = b""
    for r in raw: data += r.ljust((len(r) + 3) // 4 * 4, b"\0"); off.append(len(data))
    o = ["/* SPDX-License-Identifier: MPL-2.0 */", "/* made by tools/make_patterns.py */", f"#define NFACT {len(L)}u", "static const uint32_t FACT[NFACT + 1] = {" + ", ".join(map(str, off)) + "};", f"static const uint8_t FACT_DATA[{len(data)}] __attribute__((aligned(4))) = {{"]
    o += ["    " + ",".join(map(str, data[i:i + 40])) + "," for i in range(0, len(data), 40)] + ["};"]
    (Path(__file__).resolve().parent.parent / "patterns.h").write_text("\n".join(o) + "\n"); print(len(L), "patterns,", len(data), "bytes:", [(p.name, len(set(p.ev))) for p in L])
