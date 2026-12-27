#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""app/patterns.h: the first patterns, written here. 96 ticks a quarter; a drum's key as in the General MIDI map."""
import json, struct
from collections import Counter
from pathlib import Path
import kits, tones
TONE = {n: i for i, (_, n, _) in enumerate(tones.T)}; KITS = {n: i for i, (n, _) in enumerate(kits.K)}
NPT = 26; PT = {n: i for i, n in enumerate("tone toneh level pan key cut res atk dec rel lwave lrate lpit lflt lamp ptime porta rev cho bend out mute rnd efx x1 x2".split())}
Q0 = dict(level=100, pan=64, key=64, cut=64, res=64, atk=64, dec=64, rel=64, lrate=64, ptime=20, rev=24, bend=2)
BD, BD2, RIM, SD, CLP, SD2, CH, PH, OH, LT, MT, CR, HT, RD, TB, COW, CGS, CGH, CGL, SHK, CAB, MAR, BGH, BGL, CLV, RB = 36, 35, 37, 38, 39, 40, 42, 44, 46, 41, 45, 49, 48, 51, 54, 56, 62, 63, 64, 82, 69, 70, 60, 61, 75, 53
def gate(t): return t if t <= 96 else 96 + ((t - 94) >> 2) if t < 512 else min(255, 200 + ((t - 480) >> 6))
def note(n): return "C C#D D#E F F#G G#A A#B ".index(n[:-1].ljust(2)) // 2 + 12 * (int(n[-1]) + 1) if isinstance(n, str) else n
class Pat:                                                       # qz: kind, resolution, groove, TIMING, velocity, parts left out. A shuffle of TIMING 0..100 is 50..90 %: 10 is 54 %, not 100
    def __init__(s, name, bpm, meas=2, qz=(0, 4, 0, 100, 50, 0), arp=(0, 4, 50, 65, 1, 0), fx=(3, 64, 80, 40, 2, 24, 48, 64)): s.off = {}; s.loud = 0; s.name, s.bpm, s.meas, s.qz, s.arp, s.fx = name, bpm, meas, qz, arp, fx; s.q = [dict(Q0) for _ in range(8)]; s.ev = []
    def part(s, p, tone, off=0, **k): s.off[p] = off; tone = (TONE if p else KITS)[tone]; s.q[p].update(k); s.q[p]["tone"] = tone & 127; s.q[p]["toneh"] = tone >> 7; return s
    def add(s, t, p, k, v, g):
        k = note(k); k += 12 * (p > 0 and k < 28)               # a bass stays over 41 Hz, where the original's do
        s.ev.append((int(t) % (s.meas * 384), 0, p, k, max(1, min(127, int(v))), gate(max(1, int(g)))))
    def dr(s, key, row, v=100, bars=None):                       # x a hit, X an accent, o a soft one, - none; sixteenths
        row = row.replace(" ", ""); n = len(row); assert n % 16 == 0 and s.meas * 16 % n == 0, (s.name, key, row)
        for b in range(s.meas * 16 // n if bars is None else 1):
            for i, c in enumerate(row):
                if c != "-": s.add(((0 if bars is None else bars * 16) + b * n + i) * 24, 0, key, {"x": v, "X": v + 24, "o": v * .55}[c], 12)
        return s
    def vr(s, key, row, at=0, bars=None):                        # sixteenths with a loudness each: 1..9, - none; over and over to the end, or for so many bars
        row = row.replace(" ", ""); n = len(row); assert n % 16 == 0, (s.name, key, row); end = (at + bars if bars else s.meas) * 16
        for i in range(at * 16, end):
            c = row[(i - at * 16) % n]
            if c != "-": s.add(i * 24, 0, key, 10 + 13 * int(c), 12)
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
        ev = sorted(set(s.ev))[:768]; assert len(set(s.ev)) <= 768, (s.name, len(set(s.ev))); h = struct.pack("<I8sHBBBB2x", 0x3138584E, s.name.encode().ljust(8)[:8], round(s.bpm * 10), s.meas, 4, 0, s.loud) + bytes(s.fx) + bytes(s.qz) + bytes(s.arp)
        for q in s.q: h += bytes(q.get(n, 0) for n in PT)
        h = h[:252].ljust(252, b"\0"); return h + struct.pack("<HH", len(ev), 0) + b"".join(struct.pack("<I", t << 18 | p << 15 | k << 14 | a << 7 | v) for t, k, p, a, v, g in ev) + bytes(e[5] for e in ev)
L = []
def P(*a, **k): p = Pat(*a, **k); L.append(p); return p
def each(f, *rows): return "|".join(f.format(*r) for r in rows)
# 1: an organ that is struck, a piano that answers it, strings over both
p = P("Showtime", 124, 4, qz=(3, 1, 0, 14, 50, 0), fx=(4, 56, 84, 50, 2, 26, 60, 66))
p.part(0, "HOUSE", rev=22).part(1, "ORGAN BASS", rev=10).part(2, "SUB BASS", off=-4).part(3, "HOUSE PIANO", rev=44, cho=30).part(4, "STRING PAD", off=2, rev=70, cho=40).part(5, "WARM PAD", rev=60).part(6, "VOICE AH", off=-3, rev=90, cho=40)
p.vr(BD, "9---9---9---9---" * 3 + "9---9---9---9-6-").vr(CLP, "----8-------8---").vr(SD, "----5-------5---" * 3 + "----5-------5-34").vr(OH, "--9---9---9---9-").vr(CH, "64-764-764-764-7")
p.vr(RIM, "---5--6---5-----" "---5--6----5--6-").vr(CGH, "--4--------4--5-").vr(CGL, "-----4----5-----").vr(CR, "7" + "-" * 63)
OR = (("A2", "C3", "D3", "G2"), ("F2", "A2", "C3", "G2"), ("D3", "F3", "D3", "A2"), ("E3", "G#3", "E3", "B2"))
p.sy(1, each("{0}!:1.6 .2 {0}:1.2 .2 {1}!:1.6 .2 {2}:1.4 . {1}:1.2 .2 {3}:1.4 .", *OR), 100).sy(2, each("{0}!:2.7 .2 {0}:2.7 .2 {0}:4.6 .4 {0}:4.6 .4", ("A1",), ("F1",), ("D2",), ("E1",)), 100)
p.sy(3, each(".2 {0}!:1.5 .2 {0}:1.2 . {0}!:2.2 .3 {0}:1.2 . {0}:2.4 .2", ("A3+C4+E4+G4",), ("A3+C4+E4+G4",), ("A3+C4+D4+F4",), ("G#3+B3+D4+E4",)), 92)
p.sy(4, "E4+A4+C5+E5:15.7 .15 | F4+A4+C5+E5:15.7 .15 | D4+F4+A4+E5:15.7 .15 | E4+G#4+B4+D5:15.7 .15", 84).sy(5, "A3+C4+E4+G4:15.7 .15 | F3+A3+C4+E4:15.7 .15 | D3+A3+C4+F4:15.7 .15 | E3+G#3+B3+D4:15.7 .15", 80)
p.sy(6, ".6 E5!:3 .2 D5:1.6 . C5:4 .4 | .16 | .6 F5!:3 .2 E5:1.6 . D5:4 .4 | .8 G#4:3.4 .3 B4:4 .3", 80)
# and where it goes from there: up, and home by the fifth
p = P("Showtim2", 124, 4, qz=(3, 1, 0, 14, 50, 0), fx=(4, 56, 84, 50, 2, 26, 60, 66))
p.part(0, "HOUSE", rev=22).part(1, "ORGAN BASS", rev=10).part(2, "SUB BASS", off=-4).part(3, "HOUSE PIANO", rev=44, cho=30).part(4, "STRING PAD", off=2, rev=70, cho=40).part(5, "WARM PAD", rev=60).part(6, "VOICE AH", off=-2, rev=90, cho=40)
p.vr(BD, "9---9---9---9---" * 3 + "9---9---9-6-9-66").vr(CLP, "----8-------8---" * 3 + "----8-------8--6").vr(SD, "----5-------5---" * 3 + "----5--3-3--5-45").vr(OH, "--9---9---9---9-").vr(CH, "64-764-764-764-7").vr(RD, "6---6---6---6---")
p.vr(RIM, "---5--6---5-----" "---5--6----5--6-").vr(CGH, "--4--5-----4--5-").vr(CGL, "-----4----5--4--").vr(TB, "--5---5---5---5-").vr(CR, "7" + "-" * 63)
OR = (("F2", "A2", "C3", "G2"), ("G2", "B2", "D3", "G2"), ("A2", "C3", "E3", "D3"), ("E3", "D3", "B2", "G#2"))
p.sy(1, each("{0}!:1.6 .2 {0}:1.2 .2 {1}!:1.6 .2 {2}:1.4 . {1}:1.2 .2 {3}:1.4 .", *OR), 100).sy(2, each("{0}!:2.7 .2 {0}:2.7 .2 {0}:4.6 .4 {0}:4.6 .4", ("F1",), ("G1",), ("A1",), ("E1",)), 100)
p.sy(3, each(".2 {0}!:1.5 .2 {0}:1.2 . {1}!:2.2 .3 {1}:1.2 . {0}:2.4 .2", ("A3+C4+E4+G4", "A3+C4+F4+A4"), ("B3+D4+F4+A4", "B3+D4+G4+B4"), ("C4+E4+G4+B4", "C4+E4+A4+C5"), ("B3+D4+E4+G#4", "B3+E4+G#4+B4")), 92)
p.sy(4, "A4+C5+E5+A5:15.7 .15 | B4+D5+G5:15.7 .15 | C5+E5+G5+B5:15.7 .15 | B4+D5+G#5:15.7 .15", 84).sy(5, "F3+A3+C4+E4:15.7 .15 | G3+B3+D4+F4:15.7 .15 | A3+C4+E4+G4:15.7 .15 | E3+G#3+B3+D4:15.7 .15", 80)
p.sy(6, ".6 A5!:3 .2 G5:1.6 . E5:4 .4 | .6 G5!:3 .2 F5:1.6 . D5:4 .4 | .6 E5!:3 .2 G5:1.6 . B5:4 .4 | .8 G#5:3.4 .3 E5:4 .3", 80)
# 2: warm and late
p = P("Deep", 121, 4, qz=(3, 1, 0, 22, 50, 0), fx=(3, 66, 82, 46, 1, 26, 60, 70)); p.part(0, "HOUSE", rev=26).part(1, "ROUND BASS").part(2, "E PIANO", off=1, rev=46, cho=50).part(3, "WARM PAD", off=1, rev=66, cho=40).part(4, "STRINGS", off=-3, rev=76, cho=30).part(5, "FLUTE", off=-3, rev=84).part(6, "SUB BASS", off=-5)
p.vr(BD, "9---9---9---9---").vr(CLP, "----7-------7--4").vr(RIM, "--5--5----5--5--" "--5--5-----5--4-").vr(OH, "--9---9---9---9-").vr(CH, "5-6-56-65-6-5665").vr(CGH, "---5--4----6----").vr(CGL, "4------5-4----55")
p.sy(1, "C2!:2.6 .2 C2:.8 . D#2:1.6 . C2:1.6 .2 G1:.8 . A#1:1.6 . B1:.8 . | F1!:2.6 .2 F1:.8 . G#1:1.6 . C2:1.6 .2 F1:.8 . D#2:1.6 . D2:.8 . | A#1!:2.6 .2 A#1:.8 . D2:1.6 . F2:1.6 .2 A#1:.8 . C2:1.6 . D2:.8 . | G1!:2.6 .2 G1:.8 . A#1:1.6 . D2:1.6 .2 G1:.8 . F2:1.6 . D#2:.8 .", 100)
p.sy(2, each("{0}!:2.4 .2 {0}:1 .3 {0}!:2.6 .2 {1}:1 .2 {1}:2.2 .2", ("D#3+G3+A#3+D4", "D#3+G3+A#3+D4"), ("D#3+G#3+C4+G4", "D#3+G#3+C4+F4"), ("D3+F3+C4+D#4", "D3+F3+A#3+D4"), ("D3+F3+A#3+D4", "B2+F3+G#3+D4")), 88)
p.sy(3, "G3+A#3+D4+G4:15.7 .15 | G#3+C4+D#4+G4:15.7 .15 | F3+A#3+C4+F4:15.7 .15 | F3+A#3+D4+G4:7.8 .7 F3+B3+D4+G4:7.6 .7", 80).sy(4, "D5+G5:15.7 .15 | C5+G5:15.7 .15 | C5+F5:15.7 .15 | A#4+D5:7.8 .7 B4+F5:7.6 .7", 74)
p.sy(5, ".16 | .6 G5:3 .2 F5:1.4 . D#5:2 . C5:2.4 .2 | .16 | .6 F5:3 .2 D#5:1.4 . D5:4 .4", 80).sy(6, "C1:15.5 .15 | F1:15.5 .15 | A#0:15.5 .15 | G1:15.5 .15", 96)
# 3
p = P("Sunrise", 138, 4, arp=(0, 4, 60, 66, 4, 0), fx=(4, 62, 84, 50, 1, 30, 60, 74)); p.part(0, "TRANCE", rev=22).part(1, "ROLLER", cut=62).part(2, "TRANCE LEAD", off=1, cut=52, rev=56, cho=50).part(3, "STRING PAD", off=1, rev=70, cho=30).part(4, "CHOIR", off=-2, rev=80).part(5, "SUB BASS", off=-3).part(6, "PLUCK", off=-3, rev=84, cho=40)
p.vr(BD, "9---9---9---9---").vr(OH, "--9---9---9---9-").vr(CH, "6-746-746-746-74").vr(CLP, "----8-------8---" * 3 + "----8-------8-45").vr(RD, "7---7---7---7---").vr(CR, "8" + "-" * 63).vr(SD2, "-" * 56 + "--3-4567")
for b, (r, x, y, z) in enumerate((("A1", "A4", "C5", "E5"), ("F1", "A4", "C5", "F5"), ("C2", "G4", "C5", "E5"), ("G1", "G4", "B4", "D5"))):
    p.sy(1, f". {r} {r} {r}! " * 4, 92, at=b * 384).sy(2, f"{x}! {y} {z} {y} {x} {z}! {y} {z} {x}! {y} {z} {y} {x} {y}! {z} {y}", 90, at=b * 384).sy(5, f"{r}:15.5 .15", 92, at=b * 384)
p.knob(2, "cut", 34, 92, 0, 1536, 24).sy(3, "A3+C4+E4+A4:15.7 .15 | A3+C4+F4+A4:15.7 .15 | G3+C4+E4+G4:15.7 .15 | G3+B3+D4+G4:15.7 .15", 84).sy(4, "E5+A5:15.7 .15 | F5+A5:15.7 .15 | E5+G5:15.7 .15 | D5+G5:15.7 .15", 76)
p.sy(6, ".3 E5 .2 A5 .3 E5 .2 C5 .2 | .3 F5 .2 A5 .3 F5 .2 C5 .2 | .3 E5 .2 G5 .3 E5 .2 C5 .2 | .3 D5 .2 G5 .3 D5 .2 B4 .2", 84)
# 4: a room full of drums
p = P("Big Beat", 110, 4, qz=(3, 1, 0, 12, 60, 0), fx=(1, 62, 84, 40, 2, 24, 48, 64)); p.part(0, "BIG BEAT", rev=34).part(1, "FM BASS", off=1).part(2, "CLAV", off=1, rev=26, cho=20).part(3, "ORGAN", off=-1, rev=40).part(4, "BRASS HIT", off=1, rev=50).part(5, "FIFTH BASS", off=-4).part(6, "STRINGS", off=-2, rev=60)
p.vr(BD, "9--7--9---7---6-" "9--7--9---9--66-").vr(SD, "----9--3-4--9--4" "----9--3-3--9-45").vr(SD2, "----6-------6---").vr(CH, "8-5-8-5-8-5-8-55").vr(OH, "------8-------8-" "------8-----8---").vr(TB, "4-6-4-6-4-6-4-6-").vr(RD, "6---6---6---6---").vr(CR, "8" + "-" * 63).vr(COW, "--5---5---5-5---").vr(BD2, "5-----4---5-----")
BB = "E1!:1.4 . E2:.7 E1:.7 . G1:1.4 . E1:.7 A1!:1.4 . G1:.7 . E1:.7 . D1:.8 D#1:.8 | E1!:1.4 . E2:.7 E1:.7 . G1:1.4 . B1:.7 A1!:1.4 . G1:.7 . E1:.7 D2:.8 . B1:.8"
p.sy(1, BB, 102).loop(1, 2).sy(5, BB, 96).loop(5, 2)
p.sy(2, "E4+G4! . E4 .2 D4+G4! . B3 .2 E4+A4! . D4 . B3 D4 | . E4+G4! .2 E4 . D4+G4! .3 B3+E4! . G3 . A3 B3", 88).loop(2, 2).sy(3, "E3+B3+D4+G4:7.6 .7 A3+E4+G4:7.6 .7 | E3+B3+D4+G4:7.6 .7 D3+A3+C4+F#4:7.6 .7", 76).loop(3, 2)
p.sy(4, "E3+B3+E4+G4!:2 .15 | .16 | .16 | .10 D3+A3+D4+F#4!:1.5 .2 D3+A3+D4+F#4!:1.8 .2", 104).sy(6, ".16 | .16 | B4+E5:15.7 .15 | A4+D5:15.7 .15", 80)
# 5: fast drums, slow chords
p = P("Breaks", 172, 8, fx=(4, 66, 84, 42, 1, 26, 60, 70)); p.part(0, "JUNGLE", rev=26).part(1, "SUB BASS", off=1).part(2, "E PIANO", off=2, rev=60, cho=40).part(3, "STRING PAD", off=1, rev=80, cho=30).part(4, "REESE", off=-6, rev=20).part(5, "VOICE OH", off=-2, rev=90).part(6, "WIRE", off=-3, rev=84)
p.vr(BD, "9---------7-----" "9-----5---7-----").vr(SD, "----9-------9---").vr(SD2, "--3----4-3-----4" "-------4-34----5").vr(CH, "8-5-8-5-8-5-8-5-").vr(RD, "6---6---6---6---").vr(SHK, "4646464646464646").vr(OH, "-" * 30 + "7-" + "-" * 32).vr(TB, "----5-------5---").vr(CR, "7" + "-" * 127)
p.sy(1, each("{0}!:5.5 .5 {0}:1 .2 {1}:3.5 .3 {2}:1.6 .2 | {0}:7.5 .7 {2}:3.5 .3 {1}:3 .3", ("F1", "G#1", "C2"), ("C#1", "F1", "G#1"), ("D#1", "G1", "A#1"), ("C2", "D#2", "G1")), 104).sy(4, "F1:31 .15 | .16 | C#1:31 .15 | .16 | D#1:31 .15 | .16 | C1:31 .15 | .16", 88)
p.sy(2, each("{0}!:3 .3 {0}:1.4 .4 {0}:4 .6 | .2 {0}:2.6 .5 {1}!:5 .7", ("G#3+C4+D#4+G4", "G#3+C4+F4+G4"), ("G#3+C4+D#4+F4", "F3+G#3+C4+D#4"), ("G3+A#3+D4+F4", "G3+A#3+D#4+F4"), ("G3+A#3+C4+D#4", "G3+C4+D4+F4")), 86)
p.sy(3, "C4+D#4+G4+C5:31.5 .15 | .16 | C4+F4+G#4+C5:31.5 .15 | .16 | D4+G4+A#4+D5:31.5 .15 | .16 | C4+D#4+G4+A#4:31.5 .15 | .16", 80)
p.sy(5, ".16 | .16 | .8 C5:6 .7 | D#5:7 .15 | .16 | .16 | .8 D5:3.4 .3 C5:3.4 .3 | A#4:7 .15", 84).sy(6, "G5 .5 C5 .3 D#5 .5 | .16 | F5 .5 C5 .3 G#4 .5 | .16 | F5 .5 D5 .3 A#4 .5 | .16 | G5 .5 D#5 .3 C5 .5 | .16", 80)
# 6: a bar and a half late at night
p = P("Hip Hop", 88, 4, qz=(3, 1, 0, 40, 50, 0), fx=(1, 62, 78, 44, 1, 22, 50, 70)); p.part(0, "HIP HOP", rev=26).part(1, "UPRIGHT", off=1).part(2, "E PIANO", off=2, rev=34, cho=36, cut=60).part(3, "STRINGS", off=-2, rev=56).part(4, "SOFT BRASS", off=-2, rev=60).part(5, "DUST", off=-4).part(6, "WIRE", off=-2, rev=60)
p.vr(BD, "9------7--8-----" "9--5---7--8----6").vr(SD, "----9-------9---" "----9--3----9-2-").vr(SD2, "----5-------5---").vr(CH, "8-687-6-8-687-6-").vr(OH, "-" * 30 + "7-" + "-" * 32).vr(PH, "----5-------5---").vr(RIM, "---3------3-----").vr(TB, "----5-------5---").vr(BD2, "4---------4-----")
p.sy(1, "D1!:3.4 .3 D2:.8 . C2:.8 A1:1.6 . D1:1 .2 F1:1.6 .3 | G1!:3.4 .3 D2:.8 . G1:.8 B1:1.6 . D2:1 .2 G1:1.6 .3 | C2!:3.4 .3 C2:.8 . B1:.8 G1:1.6 . E1:1 .2 G1:1.6 .3 | A1!:3.4 .3 A1:.8 . G1:.8 E1:1.6 . C#1:1.6 . E1:.8 .4", 104)
p.sy(2, "F3+A3+C4+E4!:5.6 .6 F3+A3+C4+E4:1.2 .2 E4:1 .2 C4:1 .2 | F3+B3+E4+A4!:5.6 .6 F3+B3+E4:1.2 .5 D4:2 .2 | E3+G3+B3+D4!:5.6 .6 E3+G3+B3+D4:1.2 .2 D4:1 .2 B3:1 .2 | G3+C#4+E4+A#4!:5.6 .6 G3+C#4+F4:1.2 .2 E4:3 .5", 86)
p.sy(3, "A4+E5:7.6 .15 | .16 | B4+D5:7.6 .15 | A#4+E5:3.6 .3 A4+C#5:7 .11", 82).sy(4, ".16 | .8 A4+D5:3 .3 B4+E5:3 .3 | .16 | .16", 88).sy(5, "C4:63 .15 | .16 | .16 | .16", 90).sy(6, ".10 A4 . C5 D5 . E5 | .16 | .10 G4 . B4 C5 . D5 | .16", 80)
# 7: machines that sing
p = P("Electro", 126, 4, fx=(6, 48, 74, 54, 1, 30, 50, 66)); p.part(0, "ELECTRO", rev=14).part(1, "SQUARE BASS", cut=70).part(2, "STRINGS", off=1, rev=40, cho=30).part(3, "VOICE OH", off=-1, rev=50).part(4, "PLUCK", off=1, rev=56, cho=20).part(5, "SUB BASS", off=-4).part(6, "BIG HIT", off=1, rev=40)
p.vr(BD, "9--7--7---9--7--" "9--7--7---9-7---").vr(SD, "----9-------9---").vr(CLP, "----7-------7---" * 3 + "----7-------7-5-").vr(CH, "8587858785878587").vr(OH, "--------------8-" "------8-------8-").vr(COW, "---6--6----6--6-" "---6--6-6--6----").vr(CGH, "------5--5------").vr(CGL, "-----------5--5-").vr(CLV, "6--6--6---6-6---").vr(MAR, "5-6-5-6-5-6-5-6-").vr(CR, "7" + "-" * 63)
EL = "G1:.7 G2:.7 . G1:.7 G2!:.7 . G1:.7 A#1:.7 . A#2:.7 C2:.7 . G1:.7 G2!:.7 F1:.7 F2:.7 | {0}:.7 {1}:.7 . {0}:.7 {1}!:.7 . {0}:.7 D2:.7 . D#2:.7 D2:.7 . A#1:.7 C2!:.7 F1:.7 F#1:.7"
p.sy(1, EL.format("D#1", "D#2") + "|" + EL.format("C1", "C2"), 98).sy(5, "G1:15.5 .15 | D#1:15.5 .15 | G1:15.5 .15 | C1:15.5 .15", 92)
p.sy(2, "G3+D4+G4+A#4:7.6 .7 A3+D4+F4+A4:7.6 .7 | G3+A#3+D#4+G4:15.6 .15 | G3+D4+G4+A#4:7.6 .7 A3+D4+F4+C5:7.6 .7 | G3+C4+D#4+G4:7.6 .7 F#3+C4+D4+A4:7.6 .7", 88).sy(3, ".16 | .8 G4:2.6 .2 A#4:2.6 . A4:1.4 .2 | .16 | .8 C5:2.6 .2 A#4:2.6 . A4:1.4 .2", 86)
p.sy(4, "D5! . A#4 D5 . G4 . A#4 C5! . A#4 G4 . F4 G4 . | D5! . A#4 D5 . G4 . A#4 D#5! . D5 A#4 . G4 A#4 .", 86).loop(4, 2).sy(6, "G3+D4+G4!:3 .15 | .16 | .16 | .12 C4+G4+C5!:1.5 .3", 104)
# 8: hands on the keys
p = P("House", 125, 4, qz=(3, 1, 0, 10, 50, 0), fx=(3, 60, 80, 44, 1, 26, 60, 72)); p.part(0, "HOUSE", rev=24).part(1, "HOUSE BASS", off=1).part(2, "HOUSE PIANO", off=3, rev=40, cho=24).part(3, "STRINGS", off=1, rev=64, cho=40).part(4, "VOICE AH", off=-2, rev=76).part(5, "PERC ORGAN", off=-1, rev=36).part(6, "SUB BASS", off=-5)
p.vr(BD, "9---9---9---9---" * 3 + "9---9---9---9--6").vr(CLP, "----8-------8---").vr(SD, "----6-------6---" * 3 + "----6--3-3--6-46").vr(OH, "--9---9---9---9-").vr(CH, "7-477-477-477-47").vr(TB, "--7---7---7---7-").vr(CGH, "---4------5--5--").vr(CR, "7" + "-" * 63).vr(RD, "-" * 32 + "6---6---6---6---" * 2)
p.sy(1, each("{0}!:1.5 .2 {0}:.8 .2 {1}:1.2 . {0}:.8 . {2}!:1.5 .2 {2}:.7 {3}:1.3 .", ("C2", "E2", "C2", "G1"), ("G1", "B1", "G1", "B1"), ("A1", "C2", "A1", "E1"), ("F1", "A1", "G1", "B1")), 98).sy(6, "C1:15.5 .15 | G1:15.5 .15 | A1:15.5 .15 | F1:7.6 .7 G1:7.6 .7", 92)
p.sy(2, each("{0}!:2.2 .2 {0}:1 .2 {0}!:1.4 .2 {0}:1.4 . {0}:1 .2 {1}!:2 .", ("C3+G3+C4+E4+G4", "C3+G3+C4+E4+A4"), ("B2+G3+B3+D4+G4", "B2+G3+B3+D4+A4"), ("A2+A3+C4+E4+G4", "A2+A3+C4+E4+A4"), ("F2+A3+C4+E4+A4", "G2+B3+D4+F4+A4")), 94)
p.sy(3, "E5+G5:15.7 .15 | D5+G5:15.7 .15 | C5+E5:15.7 .15 | C5+A5:7.7 .7 B4+G5:7.7 .7", 86).sy(4, ".16 | .6 G4!:1.6 . A4:1.6 . B4:4 .5 | .16 | .6 A4!:1.6 . C5:1.6 . B4:4 .5", 86).sy(5, each(".2 {0} .2 {0} .2 {0} .2 {0} .2 {0} .", ("E4+G4",), ("D4+G4",), ("E4+A4",), ("F4+A4",)), 80)
# 9: a piano in the small hours
p = P("Dream", 137, 8, fx=(6, 70, 84, 64, 1, 30, 60, 74)); p.part(0, "TRANCE", rev=16).part(1, "ROLLER", cut=58).part(2, "PIANO", off=4, rev=74, cho=20).part(3, "STRING PAD", off=2, rev=40, cho=40).part(4, "CHOIR", off=-1, rev=40).part(5, "SUB BASS", off=-3).part(6, "STRINGS", off=-2, rev=50)
p.vr(BD, "9---9---9---9---").vr(OH, "--8---8---8---8-").vr(CH, "6-656-656-656-65").vr(CLP, "-" * 64 + "----7-------7---" * 4).vr(RD, "-" * 64 + "6---6---6---6---" * 4).vr(CR, "7" + "-" * 63).vr(SD2, "-" * 120 + "3-456789")
for b, r in enumerate(("D2", "D2", "A#1", "A#1", "F1", "F1", "C2", "C2")): p.sy(1, f". {r}:.8 {r}:.8 {r}!:.8 " * 4, 90, at=b * 384)
p.sy(5, "D1:31 .15 | .16 | A#0:31 .15 | .16 | F1:31 .15 | .16 | C1:31 .15 | .16", 90)
p.sy(2, "A4+D5!:2.6 .2 F5:1.6 . E5:1.6 . D5:2.6 .2 A4:2.4 .2 C5:1.6 .2 | D5:5 .9 F4:1.6 . A4:1.6 . C5:1.4 . | A#4+D5!:2.6 .2 F5:1.6 . G5:1.6 . F5:2.6 .2 D5:2.4 .2 C5:1.6 .2 | D5:5 .9 A#4:1.6 . C5:1.6 . D5:1.4 . | A4+C5!:2.6 .2 F5:1.6 . A5:1.6 . G5:2.6 .2 F5:2.4 .2 E5:1.6 .2 | F5:5 .9 C5:1.6 . D5:1.6 . F5:1.4 . | G4+E5!:2.6 .2 D5:1.6 . C5:1.6 . G5:4.6 .4 E5:1.6 .3 | C5:6 .9 A4:1.6 . C5:1.6 . E5:1.4 .", 100)
p.sy(3, "D3+A3+D4+F4:31.5 .15 | .16 | D3+A#3+D4+F4:31.5 .15 | .16 | C3+A3+C4+F4:31.5 .15 | .16 | C3+G3+C4+E4:31.5 .15 | .16", 84).sy(4, "A4+D5:31.5 .15 | .16 | A#4+D5:31.5 .15 | .16 | A4+C5:31.5 .15 | .16 | G4+C5:31.5 .15 | .16", 76).sy(6, "D5+A5:31 .15 | .16 | D5+F5:31 .15 | .16 | C5+F5:31 .15 | .16 | C5+G5:31 .15 | .16", 74, )
# 10
p = P("Trip Hop", 82, 4, qz=(3, 1, 0, 34, 50, 0), fx=(4, 54, 82, 40, 1, 20, 60, 72)); p.part(0, "LO-FI", rev=34).part(1, "SUB BASS", off=1).part(2, "E PIANO", off=1, rev=50, cho=50, cut=58).part(3, "STRINGS", off=1, rev=70, cho=30).part(4, "VOICE OH", off=-2, rev=84).part(5, "DUST", off=-3).part(6, "UPRIGHT", off=-4)
p.vr(BD, "9------7--7-----" "9--5---7--7--5--").vr(BD2, "6------5--5-----").vr(SD, "----9-------9---").vr(SD2, "----7--3----7---" "----7----3--7-34").vr(CH, "8-6-8-6-8-6-8-6-").vr(OH, "-" * 30 + "6-" + "-" * 32).vr(RIM, "-" * 14 + "4-" + "---4------------").vr(MAR, "--5---5---5---5-").vr(TB, "----5-------5---").vr(CR, "6" + "-" * 63)
BT = "A1!:5 .6 A1:1.5 .2 C2:2 .3 G1:1.8 . | F1!:6 .6 F1:1.5 .2 A1:3 .3 C2:1.8 . | D1!:5 .6 D2:1.5 .2 C2:2 .3 A1:1.8 . | E1!:6 .6 E1:1.5 .2 G#1:3 .3 B1:1.8 ."
p.sy(1, BT, 102).sy(6, BT, 90).sy(2, "G3+C4+E4+B4!:7 .9 G3+C4+E4:1.4 . A4:2 .3 | A3+C4+E4+G4!:7 .9 E4:1.4 . C4:2 .3 | F3+A3+C4+E4!:7 .9 F3+A3+C4:1.4 . E4:2 .3 | G#3+B3+D4+F4!:7 .9 E4:1.4 . D4:2 .3", 88)
p.sy(3, "E4+B4:15.7 .15 | E4+A4:15.7 .15 | D4+A4:15.7 .15 | D4+G#4:15.7 .15", 88).sy(4, ".16 | .4 E5:6 .7 D5:3 .3 | .16 | .4 F5:3 .3 E5:2 . D5:5 .5", 84).sy(5, "C4:63 .15 | .16 | .16 | .16", 92)
# 11: two steps and a skip
p = P("Garage", 131, 4, qz=(3, 1, 0, 40, 50, 0), fx=(2, 64, 80, 40, 1, 26, 48, 64)); p.part(0, "HOUSE", rev=26).part(1, "ORGAN BASS", off=1, rev=6).part(2, "E PIANO", off=1, rev=36, cho=36).part(3, "VOICE CUT", off=1, rev=58).part(4, "STRINGS", rev=60, cho=30).part(5, "SUB BASS", off=-2).part(6, "PLUCK", off=-2, rev=60)
p.vr(BD, "9---------8-----" "9-----5---8--5--").vr(CLP, "----8-------8---").vr(SD, "----7--3-4--7--4" "----7--4-3--7-44").vr(CH, "8-687-688-687-68").vr(OH, "--8---8---8---8-").vr(RIM, "---5--5----5--5-").vr(TB, "----6-------6---").vr(CR, "7" + "-" * 63)
p.sy(1, "C2!:1.6 .2 C2:.8 .2 D#2:1.6 . C2:.8 .2 G1:1.4 . A#1:.8 . B1:.8 | G#1!:1.6 .2 G#1:.8 .2 C2:1.6 . D#2:.8 .2 G1!:1.4 . G1:.8 A#1:.8 B1:.8 | F1!:1.6 .2 F1:.8 .2 G#1:1.6 . C2:.8 .2 F1:1.4 . G#1:.8 . A1:.8 | A#1!:1.6 .2 A#1:.8 .2 D2:1.6 . F2:.8 .2 G1!:1.4 . B1:.8 D2:.8 F2:.8", 100)
p.sy(5, "C1:15.4 .15 | G#0:7.6 .7 G1:7.6 .7 | F1:15.4 .15 | A#0:7.6 .7 G1:7.6 .7", 92).sy(2, ".3 D#4+G4+A#4+D5!:1.4 .2 D#4+G4+A#4:1 .2 D#4+G4+A#4+D5!:2.4 .6 | .3 D#4+G4+C5!:1.4 .2 D#4+G4+C5:1 .2 D4+F4+B4!:2.4 .6 | .3 D#4+G#4+C5+G5!:1.4 .2 D#4+G#4+C5:1 .2 D#4+G#4+C5!:2.4 .6 | .3 D4+F4+A#4+C5!:1.4 .2 D4+F4+A#4:1 .2 D4+F4+G#4+B4!:2.4 .6", 92)
p.sy(3, ".10 G4! . A#4 .3 | .6 C5! .3 G4 .5 | .10 G4! . C5 .3 | .3 D5! .2 C5 .3 B4 .5", 94).sy(4, "G4+D5:15.7 .15 | G4+C5:7.7 .7 G4+B4:7.7 .7 | G#4+C5:15.7 .15 | F4+A#4:7.7 .7 F4+B4:7.7 .7", 80).sy(6, ".14 G5 . | A#5 .2 G5 .12 | .14 C6 . | A#5 .2 G5 .12", 80)
# 12: strings over iron
p = P("Techno", 134, 8, fx=(6, 48, 80, 66, 5, 30, 40, 50)); p.part(0, "TECHNO", rev=16).part(1, "ROUND BASS", off=1).part(2, "DUB CHORD", off=2, rev=70).part(3, "STRINGS", off=2, rev=30).part(4, "DARK PAD", rev=30).part(5, "SUB BASS", off=-2).part(6, "METAL STAB", off=-3, rev=60)
p.vr(BD, "9---9---9---9---").vr(CH, "6-646-646-646-64").vr(OH, "--9---9---9---9-").vr(RD, "-" * 64 + "8-6-8-6-8-6-8-6-" * 4).vr(CLP, "----7-------7---").vr(LT, "-------5--5-----" "---5---5--5---5-").vr(RIM, "6--5--6--5--6-5-").vr(BD2, "-" * 32 + "--------------4-" * 2).vr(CR, "7" + "-" * 63)
p.sy(1, ". D1:.8 D1:.8 D1:.8 . D1:.8 D1:.8 F1:.8 . D1:.8 D1:.8 D1:.8 . C1:.8 D1:.8 D1:.8", 94).loop(1, 1).sy(5, "D1:15.4 .15", 90).loop(5, 1)
p.sy(2, ".3 D3+F3+A3+C4!:1.4 .2 D3+F3+A3+C4:1.4 .9 | .16 | .3 D3+F3+A3+C4!:1.4 .2 D3+F3+A3+C4:1.4 .5 C3+E3+G3+B3!:1.4 .3 | .16", 94).loop(2, 4).knob(2, "cut", 48, 80, 0, 1536, 48).knob(2, "cut", 80, 50, 1536, 3072, 48)
p.sy(3, "D4+A4+C5!:3 .2 D4+A4+C5:1.4 . D4+G4+B4:3.4 .3 D4+F4+A4!:5 .6 | .16 | C4+G4+B4!:3 .2 C4+G4+B4:1.4 . C4+F4+A4:3.4 .3 C4+E4+G4!:5 .6 | .16", 88, at=1536).sy(4, "D3+A3+E4:31.5 .15 | .16 | F3+C4+G4:31.5 .15 | .16", 84).loop(4, 4).sy(6, ".14 A4 . | .16 | .6 D5 .9 | .16", 84).loop(6, 4)
# 13
p = P("Jungle", 165, 8, fx=(4, 62, 84, 42, 1, 24, 50, 70)); p.part(0, "JUNGLE", rev=30).part(1, "SUB BASS", off=2).part(2, "CHOIR", off=1, rev=74, cho=50).part(3, "STRING PAD", off=1, rev=70).part(4, "REESE", off=-4).part(5, "E PIANO", off=1, rev=64, cho=40).part(6, "VOICE AH", off=-1, rev=80)
p.vr(BD, "9-8-------78----" "9-8-----7-78----").vr(SD, "----9--5-4--9--5" "----9--5-8--9-58").vr(CLP, "-" * 48 + "----------8-----").vr(CH, "8-6-8-6-8-6-8-6-").vr(RD, "7-5-7-5-7-5-7-5-").vr(TB, "4-4-7-4-4-4-7-4-").vr(OH, "-" * 28 + "--8-" + "-" * 32).vr(SHK, "4545454545454545").vr(CR, "8" + "-" * 127)
p.sy(1, "F1!:9.5 .9 C2:1.8 . D#2:3.8 .3 | C#2!:9.5 .9 D#2:1.8 . C2:3.8 .3 | F1!:9.5 .9 G#1:1.8 . A#1:3.8 .3 | C#2!:7.5 .7 D#2:3.8 .3 C2:1.8 . G1:1.8 .", 106).loop(1, 4).sy(4, "F1:15.5 .15 | C#1:15.5 .15 | F1:15.5 .15 | C#1:7.5 .7 D#1:7.5 .7", 90).loop(4, 4)
p.sy(2, "G#3+C4+D#4+G4:15.7 .15 | G#3+C4+D#4+F4:15.7 .15 | G#3+C4+D#4+G4:15.7 .15 | F3+G#3+C4+D#4:7.7 .7 G3+A#3+D#4+F4:7.7 .7", 84).loop(2, 4).sy(3, "C5+G5:31.5 .15 | .16 | C5+D#5:31.5 .15 | .16", 78).loop(3, 4)
p.sy(5, ".6 G4+C5+D#5!:1.4 .2 G4+C5+D#5:1.4 .3 G4+C5:2 .2 | .16 | .6 F4+C5+D#5!:1.4 .2 F4+C5+D#5:1.4 .6 | .16", 88).loop(5, 4).sy(6, ".16 | .16 | .16 | .16 | .8 C5:3 .2 A#4:2.5 .4 | G#4:6 .15 | .8 D#5:3 .2 C5:2.5 .4 | A#4:6 .15", 90)
# 14: a warehouse, 1991
p = P("Rave", 138, 4, fx=(3, 62, 82, 44, 1, 34, 60, 76)); p.part(0, "HARD", rev=22).part(1, "FIFTH BASS", off=1).part(2, "HOOVER", off=2, rev=48, cho=60).part(3, "RAVE STAB", off=3, rev=44, cho=40).part(4, "HOUSE PIANO", off=1, rev=40).part(5, "SUB BASS", off=-3).part(6, "STRING PAD", off=0, rev=60)
p.vr(BD, "9---9---9---9---").vr(SD, "----8--4-5--8---" "----8--4-5--8-55").vr(CLP, "----7-------7---").vr(OH, "--9---9---9---9-").vr(CH, "8-6-8-6-8-6-8-66").vr(BD2, "------5---5-----").vr(CR, "8" + "-" * 63)
p.sy(1, ".2 E1:1.4 .3 E1:1.4 .3 E1:1.4 .3 G1:1.2 E1:.8 | .2 E1:1.4 .3 E1:1.4 .3 D1:1.4 .3 D1:1.2 D#1:.8", 100).loop(1, 2).sy(5, "E1:15.4 .15 | E1:7.6 .7 D1:7.6 .7", 90).loop(5, 2)
p.sy(2, "E3!:2.5 .2 G3:1.5 . E3:1.5 . D3:2.5 .2 E3:4 .5 | B3!:2.5 .2 A3:1.5 . G3:1.5 . F#3:2.5 .2 D3:4 .5", 100).loop(2, 2).sy(3, ".16 | .16 | .3 E4+G4+B4!:1.4 .2 E4+G4+B4:1.4 .3 G4+B4+D5!:1.4 .5 | .3 D4+F#4+A4!:1.4 .2 D4+F#4+A4:1.4 .3 E4+G4+B4!:1.4 .5", 104)
p.sy(4, each("{0}!:1.6 .2 {0}:1 .2 {0}!:1.6 . {0}:1 .2 {0}:1.4 .2 {0}!:2 .", ("E3+B3+E4+G4",), ("D3+B3+E4+G4",), ("G3+B3+D4+G4",), ("F#3+A3+D4+F#4",)), 90).sy(6, "E4+B4:31.5 .15 | .16 | D4+B4:15.7 .15 | D4+A4:15.7 .15", 80)
# 15
p = P("Ambient", 90, 8, fx=(4, 84, 96, 40, 1, 20, 60, 80)); p.part(0, "BOOM", off=-6, rev=60).part(1, "SUB BASS", off=1).part(2, "GLASS PAD", off=3, rev=80, cho=50).part(3, "PIANO", off=2, rev=96).part(4, "CHOIR", off=1, rev=90).part(5, "STRING PAD", off=1, rev=80, cho=30).part(6, "WIND", off=-3, rev=60)
p.vr(BD, "7---------3-----").vr(RIM, "------------4---").vr(SHK, "-" * 64 + "4-6-4-6-4-6-4-6-" * 4).vr(OH, "-" * 64 + "------5---------" * 4)
for b, (r, c, h) in enumerate((("D2", "D3+A3+E4+F#4", "A4+D5"), ("B1", "B2+F#3+C#4+D4", "F#4+D5"), ("G1", "G2+D3+A3+B3", "G4+B4"), ("A1", "A2+E3+B3+C#4", "A4+E5"))): p.sy(1, f"{r}:30 .15", 94, at=b * 768).sy(2, f"{c}:31.5 .15", 88, at=b * 768).sy(4, f"{h}:31 .15", 76, at=b * 768).sy(5, f"{c}:31.5 .15", 76, at=b * 768)
p.sy(3, ".2 A4+F#5:3 .3 E5:2 .2 D5:5 .6 | .16 | .2 F#5:3 .3 E5:2 .2 C#5:5 .6 | .16 | .2 B4+D5:3 .3 G5:2 .2 F#5:5 .6 | .16 | .2 A4+E5:3 .3 C#5:2 .2 B4:5 .6 | .16", 88).sy(6, "A3:127 .15" + " | .16" * 7, 84)
# 16: the one with the line that bends. Low in the mix, where it belongs
p = P("Acid", 128, 4, fx=(6, 48, 76, 56, 1, 24, 48, 64)); p.part(0, "ACID", rev=16).part(1, "ACID SQUARE", cut=48, res=70, rev=30).part(2, "STRING PAD", off=3, rev=40, cho=40).part(3, "SUB BASS", off=0).part(4, "ORGAN STAB", off=1, rev=44).part(5, "VOICE OH", rev=50)
p.vr(BD, "9---9---9---9---").vr(CH, "7-6-7-6-7-6-7-66").vr(OH, "--9---9---9---9-").vr(CLP, "----8-------8---").vr(SD, "-" * 48 + "----5--4-5--5-55").vr(COW, "--------------4-" "---4------4-----").vr(RIM, "---5--5---5--5--").vr(CR, "7" + "-" * 63)
AC = "C2! C2 C3:1.3 C2 D#2!:1.3 C2 . A#1:1.3 C2! C3 C2 . F2:1.3 D#2! C2 G1 | C2! C2 C3:1.3 C2 D#2! . C2 A#1 C2:1.3 G2! F2:1.3 D#2 C3! C2 A#1:1.3 B1"
p.sy(1, AC, 94).loop(1, 2).knob(1, "cut", 34, 74, 0, 1152, 24).knob(1, "cut", 74, 40, 1152, 1536, 24).sy(3, "C1:15.5 .15 | C1:7.6 .7 A#0:7.6 .7 | G#0:15.5 .15 | F1:7.6 .7 G1:7.6 .7", 94)
p.sy(2, "C4+D#4+G4+A#4:15.7 .15 | C4+D#4+F4+A#4:15.7 .15 | C4+D#4+G4+G#4:15.7 .15 | C4+D#4+F4+G#4:7.7 .7 B3+D4+F4+G4:7.7 .7", 86).sy(4, ".10 C4+D#4+G4! .5 | .6 A#3+D4+F4 .2 A#3+D4+F4 .6 | .10 C4+D#4+G#4! .5 | .6 C4+D#4+F4! .2 B3+D4+G4 .6", 92).sy(5, "G4:15 .15 | F4:15 .15 | D#4:15 .15 | F4:7 .7 D4:7 .7", 78)
# 17: a filter and a string section
p = P("Daylight", 122, 4, qz=(3, 1, 0, 14, 50, 0), fx=(7, 60, 70, 54, 1, 30, 60, 76)); p.part(0, "HOUSE", rev=12).part(1, "PICKED", off=1).part(2, "CLAV", off=1, rev=30, cho=24).part(3, "STRINGS", off=2, rev=40, cho=60).part(4, "E PIANO", off=1, rev=40, cho=40).part(5, "SUB BASS", off=-4).part(6, "BRASS", off=-1, rev=50)
p.vr(BD, "9---9---9---9---" * 3 + "9---9---9---9-5-").vr(CLP, "----8-------8---").vr(SD, "----6-------6---" * 3 + "----6--3-3--6-46").vr(OH, "--9---9---9---9-").vr(CH, "7-577-577-577-57").vr(CGH, "--5--5----5-5---").vr(CGL, "-------4------44").vr(CR, "7" + "-" * 63).vr(COW, "-" * 16 + "----------4---4-")
p.sy(1, "C2!:1.6 .2 C2:.8 .2 D#2:1.4 .3 C2:.8 . G1:.7 A#1:1.3 .2 | C2!:1.6 .2 C3:.8 .2 A#2:1.4 .3 G2:.7 F2:.7 D#2:.8 . C2:1.3 . | G#1!:1.6 .2 G#1:.8 .2 C2:1.4 .3 G#1:.8 . D#2:.7 C2:1.3 .2 | A#1!:1.6 .2 A#1:.8 .2 D2:1.4 .3 F2:.8 . D2:.7 B1:1.3 .2", 100).sy(5, "C1:15.4 .15 | C1:15.4 .15 | G#0:15.4 .15 | A#0:7.6 .7 G1:7.6 .7", 90)
p.sy(2, "G4 . C5! . A#4 G4 . D#4 G4! . F4 . D#4 F4 G4 . | G4 . C5! . A#4 G4 . D#5 C5! . A#4 . G4 A#4 C5 . | G4 . C5! . A#4 G4 . D#4 G#4! . G4 . D#4 F4 G4 . | F4 . A#4! . D5 A#4 . F4 G4! . B4 . D5 B4 G4 .", 86)
p.sy(3, "D#4+G4+A#4+D5:15.7 .15 | D#4+G4+C5+D#5:15.7 .15 | D#4+G4+C5+D#5:15.7 .15 | D4+F4+A#4+D5:7.7 .7 D4+F4+B4+D5:7.7 .7", 90).knob(3, "cut", 40, 70, 0, 1536, 48).sy(4, each("{0}!:1.5 .2 {0}:1.1 .2 {0}!:1.7 .3 {1}:1.2 .2 {1}!:1.9 .2", ("A#3+D4+D#4+G4",) * 2, ("A#3+D4+D#4+G4",) * 2, ("G3+C4+D#4+A#4",) * 2, ("A#3+C4+D4+F4", "G3+B3+D#4+F4")), 86)
p.sy(6, ".16 | .16 | .16 | .4 D4+F4+A#4!:1.4 .2 D4+F4+A#4:1.2 . D4+F4+B4!:3 .6", 96)
# 18: a street
p = P("Carnival", 124, 4, qz=(0, 4, 0, 100, 50, 0), fx=(2, 62, 84, 40, 1, 22, 50, 64)); p.part(0, "ROOM", rev=30).part(1, "UPRIGHT", off=2).part(2, "PIANO", off=4, rev=30, cho=10).part(3, "BRASS", off=2, rev=44).part(4, "STRINGS", off=0, rev=50).part(5, "WIRE", off=0, rev=40).part(6, "SUB BASS", off=-4)
p.vr(BD, "9--67--69--67--6").vr(SD, "----6-----5-6---" "--5-6---5---6-5-").vr(RIM, "7-7--7-7-7-7--7-").vr(CH, "7575757575757575").vr(OH, "--7---7---7---7-").vr(78, "8-------------5-").vr(79, "--------9-------").vr(65, "6-456-456-456-45").vr(66, "------5-------5-").vr(CGH, "5-5---5-5-5---5-").vr(CGL, "---55------55---").vr(67, "7---7-----7-7---").vr(68, "--7---7-7-----7-").vr(SHK, "6464646464646464").vr(BGH, "---5--5----5--5-").vr(CR, "7" + "-" * 63)
p.sy(1, "D2!:2.6 .2 D2:.8 A1:2.6 .2 A1:.8 D2:2.6 .2 D2:.8 F2:1.6 . A1:.8 . | G1!:2.6 .2 G1:.8 D2:2.6 .2 D2:.8 G1:2.6 .2 G1:.8 B1:1.6 . D2:.8 . | C2!:2.6 .2 C2:.8 G1:2.6 .2 G1:.8 C2:2.6 .2 C2:.8 E2:1.6 . G1:.8 . | A1!:2.6 .2 A1:.8 E2:2.6 .2 E2:.8 A1:2.6 .2 A1:.8 C#2:1.6 . E2:.8 .", 100).sy(6, "D1:15.4 .15 | G1:15.4 .15 | C1:15.4 .15 | A1:15.4 .15", 86)
p.sy(2, each("{0}+{3}!:1.4 . {1}:1 {2}+{3}!:1.4 . {1}:1 {0}+{3}:1.4 . . {2}!:1.4 . {1}:1 {0}+{3}!:1.4 . {1}:1 {2}:1", ("D4", "F4", "A4", "D5"), ("D4", "F4", "B4", "D5"), ("E4", "G4", "C5", "E5"), ("E4", "G4", "C#5", "E5")), 92)
p.sy(3, ".16 | .16 | .2 G4+C5+E5!:1.2 . G4+C5+E5:1.2 .2 A4+C5+F5!:1.2 . G4+C5+E5!:4 .6 | .2 E4+A4+C#5!:1.2 . G4+C#5+E5:1.2 .2 A4+C#5+E5!:5 .8", 100).sy(4, "F4+A4+C5:15.7 .15 | F4+B4+D5:15.7 .15 | E4+G4+B4:15.7 .15 | E4+G4+C#5:15.7 .15", 80).sy(5, each(". {0}! . {0} . {0}! {0} . . {0}! . {0} . {0}! . {0}", ("F4+A4+C5",), ("F4+B4+D5",), ("E4+G4+B4",), ("E4+G4+C#5",)), 82)
# ROOFTOP, the song. One bar, chosen by ear: a bass that walks, chords behind a filter that opens. And five more ways to play it. Song 1 has them in order (app.c, WAY)
RF = {CH: .6, OH: .6, BD: .62, CLP: .95, SHK: 1.69, TB: 1.69, CGH: 1.69, CGL: 1.69, CR: .5, RD: .48}          # how hard that bar's drums are struck
def roof(n, drums, bass=None, sub=None, chords=None, strings=None, voice=None, cut=(58, 52, 50), **k):
    p = P(f"Rooftop{n}", 123, 4, qz=(3, 1, 0, 16, 50, 0), fx=(3, 58, 82, 46, 2, 26, 56, 66)); p.loud = 11
    p.part(0, "HOUSE", rev=22).part(1, "PICKED", rev=8, level=58).part(6, "SUB BASS", level=58).part(2, "E PIANO", rev=30, cho=44, cut=cut[0], level=126).part(5, "HOUSE PIANO", rev=30, cho=20, cut=cut[2], level=126).part(3, "STRINGS", rev=56, cho=50, cut=cut[1], rel=46, level=127).part(4, "VOICE AH", rev=78, cho=30, level=127)
    for key, row in drums:
        row = row.replace(" ", "") * (64 // len(row.replace(" ", "")))
        for t, c in enumerate(row):
            if c != "-": p.add(t * 24, 0, key, (10 + 13 * int(c)) * RF[key], 12)
    ST = "{0}!:1.6 .2 {0}:1 .2 {1}!:2.4 .3 {1}:1 .2 {1}:1.6 .2"; four = lambda x: x * (4 // len(x))
    if bass: p.sy(1, each("{0}!:1.4 .2 {0}:.7 . {1}:.5 {2}!:1.5 . {2}:.9 . {3}:.7 {4}:.9 . {5}:.7 . {6}:.8", *four(bass)), 100)
    if sub: p.sy(6, each("{0}!:2.6 .2 {0}:2.4 .2 {1}!:3.4 .3 {1}:2.6 .5", *four(sub)), 94)
    if chords: p.sy(2, each(ST, *four(chords)), 90).sy(5, each(ST, *[["+".join(c.split("+")[2:]) for c in r] for r in four(chords)]), 90)     # the piano strikes the chord's upper two
    if strings: p.sy(3, "|".join(four(strings)), 84)
    if voice: p.sy(4, "|".join(four(voice)), 88)
    for q, a, b, t0, t1 in k.get("open", ()): p.knob(q, "cut", a, b, round(t0 * 384), round(t1 * 384), 24)
    return p
RB4, RCP, RCH, ROH, RSH, RTB, RCG, RCL = "9---9---9---9---", "----9-------9---", "7-476-486-477-48", "--9---9---9---9-", "5353535353535353", "--5---5---5---5-", "---4--5----4----", "----------5---4-"
RTOP = [(CH, RCH), (OH, ROH), (SHK, RSH), (TB, RTB), (CGH, RCG), (CGL, RCL)]; RCRASH = (CR, "6" + "-" * 63)
RC = [("F3+C4+E4+A4", "A3+C4+E4+G4")]; RBS = [("D2", "D3", "A1", "E2", "G2", "A2", "C2")]; RSB = [("D2", "A1")]; RST = ["A4+C5:5.8 .5 G4+C5:9.7 .9"]; RVO = [".4 E5!:1.6 . D5:.8 . C5:3 .7"]
RC2 = [("A3+C4+E4+G4", "B3+D4+E4+G4"), ("A3+C4+E4+G4", "G3+C4+D4+A4"), ("A3+C4+E4+G4", "B3+D4+F4+A4"), ("G3+B3+D4+E4", "G3+C4+E4+A4")]
RST2 = ["A4+C5:5.8 .5 G4+B4:9.7 .9", "G4+C5:15.7 .15", "A4+C5:5.8 .5 G4+D5:9.7 .9", "G4+B4:5.8 .5 A4+C5:9.7 .9"]; RVO2 = [".4 E5!:1.6 . G5:.8 . D5:3 .7", ".4 E5!:1.6 . D5:.8 . C5:3 .7", ".4 E5!:1.6 . G5:.8 . A5:3 .7", ".4 G5!:1.6 . E5:.8 . C5:3 .7"]
roof(1, [(BD, RB4 * 3 + "9---9---9-----7-"), (CLP, RCP * 3 + "----9-------9--5")] + RTOP, RBS, RSB, RC, RST, RVO)
# the turn: up through F and G, and home
roof(2, [(BD, RB4 * 3 + "9---9---9-------"), (CLP, RCP * 3 + "----9-------9-57"), RCRASH] + RTOP, [("F1", "F2", "G1", "D2", "F2", "G2", "B1"), ("A1", "A2", "A1", "E2", "G2", "A2", "C2"), ("F1", "F2", "G1", "D2", "F2", "G2", "D2"), ("E1", "E2", "A1", "E2", "G2", "A2", "C2")], [("F1", "G1"), ("A1", "A1"), ("F1", "G1"), ("E1", "A1")], RC2, RST2, RVO2)
# how it begins: a kick, and the chords behind a closed filter
roof(3, [(BD, RB4 * 3 + "9---9---9-------"), (CH, "-" * 32 + "5-354-364-355-36" + "6-465-475-466-7-"), (OH, "-" * 48 + "--5---6---7-----"), (CLP, "-" * 60 + "--57")], None, None, RC, RST, None, cut=(26, 24, 22), open=[(2, 26, 58, 0, 4), (3, 24, 52, 0, 4), (5, 22, 50, 0, 4)])
# drums and the bass, and the strings coming up from below
roof(4, [(BD, RB4 * 3 + "9---9---9-----7-"), (CLP, RCP)] + RTOP, RBS, RSB, None, RST, [".16", ".16", ".16", RVO[0]], cut=(58, 22, 50), open=[(3, 22, 50, 1, 4)])
# the drums go: the chords close, and open all the way
roof(5, [(BD, "9" + "-" * 63), RCRASH, (CLP, "-" * 48 + "--------7-7-7777"), (CH, "-" * 32 + "3-3-3-3-3-3-3-3-" + "4444555566667777")], None, None, RC2, RST2, RVO2, cut=(58, 52, 50), open=[(2, 58, 34, 0, 2), (2, 34, 72, 2, 4), (5, 50, 28, 0, 2), (5, 28, 66, 2, 4), (3, 52, 40, 0, 2), (3, 40, 64, 2, 4)])
# all of it, wide open
roof(6, [(BD, RB4 * 3 + "9---9---9-------"), (CLP, RCP * 3 + "----9-------9-57"), RCRASH, (RD, "6---6---6---6---")] + RTOP, RBS * 3 + [("D2", "D3", "A1", "E2", "G2", "A2", "E2")], RSB, RC, ["A4+C5:5.8 .5 G4+C5:9.7 .9", "A4+D5:5.8 .5 C5+E5:9.7 .9"], [RVO[0], ".4 E5!:1.6 . G5:.8 . E5:3 .7", RVO[0], ".4 A5!:1.6 . G5:.8 . E5:5 .7"], cut=(72, 62, 66))
# where a new one begins: nothing in it, the parts balanced for a bass (1, and 6 under it), keys (2, 5), strings (3) and a voice (4)
p = P("Init", 123, 1, qz=(0, 1, 0, 0, 50, 0), fx=(3, 58, 82, 46, 2, 26, 56, 66)); p.loud = 11
p.part(0, "HOUSE", rev=22).part(1, "HOUSE BASS", rev=8, level=59).part(6, "ROUND BASS", level=59).part(2, "ORGAN", rev=30, cho=44, cut=58, level=127).part(5, "ORGAN", rev=30, cho=20, cut=50, level=127).part(3, "WARM PAD", rev=56, cho=50, cut=52, rel=46, level=122).part(4, "CHOIR", rev=78, cho=30, level=125)
MIX = Path(__file__).resolve().parent / "mix.json"                 # the levels, set by mix.py --balance
for p in L:
    for i, v in (json.load(open(MIX)) if MIX.exists() else {}).get(p.name, {}).items(): p.q[int(i)]["level"] = v
L.sort(key=lambda p: 0 if p.name.startswith("Rooftop") else 2 if p.name == "Init" else 1)      # the song comes first, the empty one last
TUNED = MIX.with_name("tuned.json")                                # what was turned after that, knob by knob, while a measuring ear listened
for p in L:
    for k, v in (json.load(open(TUNED)) if TUNED.exists() else {}).get(p.name, {}).items():
        if k == "all":                                             # last: every part by so many dB, so that the patterns are as loud as each other (mix.py --even)
            for q in p.q: q["level"] = max(1, min(127, round(q["level"] * 10 ** (v / 40))))
            continue
        a, b = k.split("."); v = max(0, min(127, v))
        if a == "fx": p.fx = tuple(v if j == int(b) else w for j, w in enumerate(p.fx))
        else: p.q[int(a)][b] = v
def pack(r, G):                                                    # as it lies in flash (pat_read in app.c): the header, how many; an event is the ticks since the last (255: more to come), its part, kind and length, its key, how hard - or a bit that says as hard as this key was before
    n = r[252] | r[253] << 8; o = bytearray(r[:254]); last = [0] * 128; t0 = 0
    for i in range(n):
        w = struct.unpack_from("<I", r, 256 + i * 4)[0]; g = r[256 + n * 4 + i]; t, pk, a, v = w >> 18, w >> 14 & 15, w >> 7 & 127, w & 127; d = t - t0; t0 = t
        while d >= 255: o.append(255); d -= 255
        same = last[a] == v; last[a] = v; o += bytes((d, pk << 4 | (G.index(g) if g in G else 15), a | same << 7)) + (b"" if g in G else bytes((g,))) + (b"" if same else bytes((v,)))
    return bytes(o)
if __name__ == "__main__":
    raw = [p.raw() for p in L]; off = [0]; data = b""
    G = [g for g, _ in Counter(g for p in L for g in (e[5] for e in set(p.ev))).most_common(15)]              # the fifteen lengths met most: half a byte each
    for r in raw: data += pack(r, G); off.append(len(data))
    o = ["/* SPDX-License-Identifier: MPL-2.0 */", "/* made by tools/make_patterns.py */", f"#define NFACT {len(L)}u", "static const uint8_t FACT_GATE[15] = {" + ", ".join(map(str, G)) + "};", "static const uint32_t FACT[NFACT + 1] = {" + ", ".join(map(str, off)) + "};", f"static const uint8_t FACT_DATA[{len(data)}] __attribute__((aligned(4))) = {{"]
    o += ["    " + ",".join(map(str, data[i:i + 40])) + "," for i in range(0, len(data), 40)] + ["};"]
    (Path(__file__).resolve().parent.parent / "patterns.h").write_text("\n".join(o) + "\n"); print(len(L), "patterns,", len(data), "bytes:", [(p.name, len(set(p.ev))) for p in L])
