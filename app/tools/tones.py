#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""the tones -> dsp/tones.h (thousandths). lev is set by levels.py, so that every tone at LEVEL 100 stands where its kind belongs"""
import json
from pathlib import Path
D = Path(__file__).resolve().parent
FL = "w0 w1 s0 s1 c0 c1 l0 l1 p0 p1 cut res key fenv fa fd fs fr slope aa ad as_ ar vcut vamp lrate ldel lpit lcut lamp porta mono rev cho lev".split()
SAWA, SAWB, SQUA, SQUB, P25, TRI, SIN, ORG, KEY, FMB, FMM, DIG, VOA, VOO, STR, PWM, AIR, NOI, PNO, EPN, VLN, CHA, CHO, BRS, OBS, UPR, CLV, PLK, DST = range(29)
CAT = ["BASS", "LEAD", "STAB", "PAD", "KEYS", "BRASS+VOICE", "SOUND FX"]
def tone(**k):
    d = dict.fromkeys(FL, 0.); d.update(l0=1, cut=8, fs=1, as_=1, lrate=1, lev=1, ar=.05, fd=.3, ad=.3, fr=.1); assert set(k) <= set(FL), set(k) - set(FL); d.update(k); return d
H = dict(zip(FL, map(float, json.load(open(D / "bass.json")))))       # the house bass, its numbers found by a search (docs/ENGINE.md)
T = []
def t(cat, name, d=None, **k): T.append((cat, name, dict(d, **k) if d else tone(**k)))
# ---- bass
t(0, "HOUSE BASS", H, vcut=1.2, vamp=.5, mono=1)
t(0, "ROLLER", w0=SAWA, w1=SQUA, s1=-12, l0=.75, l1=.55, c1=5, cut=3.7, res=.22, fenv=2.6, fd=.16, fs=.05, ad=.35, as_=.55, ar=.03, vcut=2., vamp=.5, mono=1)
t(0, "SUB BASS", w0=SIN, w1=TRI, l0=.9, l1=.45, cut=4.4, fenv=1., fd=.2, fs=.2, ad=.9, as_=.75, ar=.07, vamp=.4, mono=2, porta=.05)
t(0, "ACID SAW", w0=SAWB, cut=4.6, res=.80, fenv=2.3, fd=.17, fs=0., ad=.45, as_=.3, ar=.02, vcut=2.6, vamp=.55, porta=.045, mono=2, key=.2)
t(0, "ACID SQUARE", w0=SQUB, cut=4.6, res=.80, fenv=2.4, fd=.18, fs=0., ad=.45, as_=.3, ar=.02, vcut=2.6, vamp=.55, porta=.045, mono=2, key=.2)
t(0, "ROUND BASS", w0=TRI, w1=SQUA, l0=.9, l1=.28, cut=4.6, res=.1, fenv=1.6, fd=.24, fs=.1, ad=.6, as_=.5, ar=.05, vcut=1., vamp=.45, mono=1, slope=1)
t(0, "SQUARE BASS", w0=SQUA, w1=SQUA, s1=-12, c1=4, l0=.6, l1=.5, cut=4.3, res=.18, fenv=2., fd=.2, fs=.12, ad=.5, as_=.6, ar=.04, vcut=1.4, vamp=.45, mono=1, slope=1)
t(0, "RUBBER", w0=P25, w1=SIN, s1=-12, l0=.6, l1=.7, cut=4.0, res=.42, fenv=2.7, fd=.13, fs=.06, ad=.4, as_=.35, ar=.04, vcut=1.6, vamp=.5, mono=1)
t(0, "FM BASS", w0=FMB, w1=SIN, l0=.75, l1=.5, cut=5.4, fenv=2.4, fd=.16, fs=.1, ad=.5, as_=.35, ar=.04, vcut=2., vamp=.5, mono=1, key=.3)
t(0, "ORGAN BASS", w0=OBS, w1=OBS, s1=-12, c1=4, l0=.75, l1=.5, cut=8.8, fenv=.8, fd=.1, fs=.2, ad=.9, as_=.45, ar=.05, vcut=1., vamp=.4, mono=1)
t(0, "REESE", w0=SAWA, w1=SAWA, c0=-14, c1=15, l0=.62, l1=.62, cut=5.2, res=.12, fenv=.3, fa=.2, fd=.8, fs=.5, ad=1., as_=.95, ar=.09, vamp=.3, mono=2, porta=.07, lrate=.21, lcut=.45)
t(0, "HOLLOW BASS", w0=SQUB, w1=TRI, s1=12, l0=.75, l1=.3, cut=5., res=.28, fenv=1.4, fd=.28, fs=.12, ad=.55, as_=.45, ar=.05, vcut=1.2, vamp=.45, mono=1)
t(0, "WOW BASS", w0=SAWA, w1=SAWB, s1=-12, c1=6, l0=.6, l1=.6, cut=3.6, res=.52, fenv=3., fa=.09, fd=.36, fs=.15, ad=.9, as_=.8, ar=.06, vcut=1.4, vamp=.4, mono=1)
t(0, "PICKED", w0=PLK, w1=SAWB, l0=.8, l1=.18, cut=7.4, res=.05, fenv=1.4, fd=.12, fs=.2, ad=2.6, as_=.1, ar=.06, vcut=2., vamp=.5, mono=1, key=.2)
t(0, "UPRIGHT", w0=UPR, w1=SIN, l0=.85, l1=.28, cut=7.6, fenv=1.2, fd=.2, fs=.3, ad=4., as_=0., ar=.09, vcut=1.8, vamp=.5, mono=1, key=.2)
t(0, "FIFTH BASS", w0=SAWA, w1=P25, s1=7, l0=.75, l1=.4, cut=4.1, res=.3, fenv=2.4, fd=.18, fs=.08, ad=.4, as_=.4, ar=.04, vcut=1.6, vamp=.45, mono=1)
t(0, "BOOMER", w0=SIN, w1=SIN, s1=24, l0=1., l1=.08, cut=6., fenv=1., fd=.05, fs=0., ad=1.6, as_=0., ar=.25, vamp=.4, mono=1)
# ---- lead
t(1, "SAW LEAD", w0=SAWA, w1=SAWB, c0=-7, c1=8, l0=.6, l1=.5, p0=-.2, p1=.2, cut=7.2, res=.18, fenv=1.2, fd=.4, fs=.5, ad=.8, as_=.85, ar=.12, vcut=1., vamp=.4, key=.4, lrate=5.2, ldel=.35, lpit=9)
t(1, "SQUARE LEAD", w0=SQUA, w1=SQUB, c0=-4, c1=5, l0=.6, l1=.35, cut=7.0, res=.12, fenv=.9, fd=.4, fs=.5, ad=.8, as_=.85, ar=.12, vcut=1., vamp=.4, key=.4, lrate=5.4, ldel=.3, lpit=10)
t(1, "HOOVER", w0=PWM, w1=SAWA, s1=-12, c0=-9, c1=9, l0=.75, l1=.4, p0=-.4, p1=.4, cut=7.6, res=.1, fenv=.8, fa=.03, fd=.5, fs=.5, ad=1., as_=.95, ar=.16, vamp=.3, key=.3, porta=.09, mono=2, lrate=6., lpit=7)
t(1, "TRANCE LEAD", w0=STR, w1=SAWA, s1=0, c1=9, l0=.8, l1=.4, p0=-.25, p1=.25, cut=8.2, res=.12, fenv=1., fd=.3, fs=.5, ad=.5, as_=.8, ar=.18, vcut=1., vamp=.35, key=.3)
t(1, "PULSE LEAD", w0=P25, w1=P25, c0=-6, c1=7, l0=.55, l1=.55, p0=-.25, p1=.25, cut=7.0, res=.24, fenv=1.4, fd=.3, fs=.35, ad=.6, as_=.75, ar=.1, vcut=1., vamp=.4, key=.4)
t(1, "SOLO GLIDE", w0=SQUB, w1=SAWB, c1=6, l0=.6, l1=.35, cut=6.6, res=.3, fenv=1.3, fd=.35, fs=.4, ad=.8, as_=.9, ar=.09, vcut=1.2, vamp=.35, key=.5, porta=.11, mono=2, lrate=5.5, ldel=.25, lpit=12)
t(1, "DIGI LEAD", w0=DIG, w1=DIG, s1=12, c0=-3, c1=4, l0=.6, l1=.3, p0=-.2, p1=.2, cut=7.8, res=.1, fenv=.8, fd=.5, fs=.4, ad=.7, as_=.75, ar=.12, vcut=1.2, vamp=.4, key=.4)
t(1, "WHISTLE", w0=SIN, w1=NOI, l0=.9, l1=.035, cut=9.4, aa=.03, ad=.8, as_=.95, ar=.12, vamp=.3, porta=.05, mono=2, lrate=5.2, ldel=.2, lpit=16)
t(1, "SCREAMER", w0=SAWB, w1=SQUB, s1=12, c1=5, l0=.65, l1=.3, cut=6.8, res=.68, fenv=1.6, fd=.45, fs=.4, ad=.9, as_=.9, ar=.08, vcut=1.2, vamp=.35, key=.6, porta=.06, mono=2)
t(1, "SOFT LEAD", w0=TRI, w1=SQUA, c1=4, l0=.8, l1=.18, cut=7., res=.05, fenv=.4, fd=.5, aa=.012, ad=.8, as_=.9, ar=.14, vamp=.4, key=.4, lrate=4.8, ldel=.4, lpit=11)
t(1, "GAME LEAD", w0=P25, l0=.9, cut=9.6, ad=.4, as_=.6, ar=.05, vamp=.4, lrate=6.2, ldel=.18, lpit=14)
# ---- stab
t(2, "HOUSE STAB", w0=SAWA, w1=P25, c0=-6, c1=6, p0=-.35, p1=.35, l0=.6, l1=.5, cut=5.9, res=.22, fenv=2.9, fd=.22, fs=.05, ad=.30, as_=0., ar=.12, vcut=1.4, vamp=.5, key=.4)
t(2, "RAVE STAB", w0=STR, w1=SAWA, s1=-12, c1=4, p0=-.3, p1=.3, l0=.8, l1=.45, cut=7.4, res=.12, fenv=1.6, fd=.3, fs=.2, ad=.42, as_=.1, ar=.12, vcut=1.2, vamp=.45, key=.3)
t(2, "ORGAN STAB", w0=ORG, w1=ORG, s1=12, c0=-3, c1=4, p0=-.2, p1=.2, l0=.7, l1=.2, cut=7.6, res=.02, fenv=1.2, fd=.07, fs=.3, ad=.28, as_=0., ar=.07, vcut=.8, vamp=.45)
t(2, "DUB CHORD", w0=SAWA, w1=SAWB, c0=-9, c1=8, p0=-.3, p1=.3, l0=.6, l1=.5, cut=5.0, res=.46, fenv=2.0, fd=.3, fs=0., ad=.36, as_=0., ar=.2, vcut=1.6, vamp=.5, key=.3)
t(2, "FIFTHS", w0=SAWA, w1=SAWA, s1=7, c0=-4, c1=4, p0=-.3, p1=.3, l0=.6, l1=.55, cut=6.2, res=.2, fenv=2.2, fd=.25, fs=.1, ad=.34, as_=.05, ar=.1, vcut=1.2, vamp=.45, key=.3)
t(2, "CHOPPER", w0=SQUA, w1=SAWA, s1=12, c1=7, p0=-.3, p1=.3, l0=.6, l1=.4, cut=6.6, res=.3, fenv=2., fd=.1, fs=.1, ad=.14, as_=0., ar=.05, vcut=1.4, vamp=.45, key=.3)
t(2, "BRASS HIT", w0=BRS, w1=STR, c0=-4, c1=3, p0=-.3, p1=.3, l0=.75, l1=.4, cut=6.8, res=.05, fenv=2.6, fa=.014, fd=.24, fs=.3, aa=.004, ad=.45, as_=.3, ar=.1, vcut=1.6, vamp=.5, key=.2)
t(2, "BIG HIT", w0=BRS, w1=VLN, s1=12, c0=-5, c1=6, p0=-.35, p1=.35, l0=.7, l1=.6, cut=8.4, fenv=1.6, fd=.3, fs=.1, aa=.002, ad=.55, as_=0., ar=.14, vcut=1.4, vamp=.45)
t(2, "METAL STAB", w0=FMM, w1=SAWA, s1=-12, c1=5, p0=-.3, p1=.3, l0=.5, l1=.5, cut=7.2, res=.1, fenv=1.8, fd=.16, fs=.1, ad=.32, as_=0., ar=.12, vcut=1.6, vamp=.5, key=.3)
# ---- pad
t(3, "STRING PAD", w0=VLN, w1=STR, c0=0, c1=6, p0=-.5, p1=.5, l0=.7, l1=.42, cut=8.4, res=.04, fenv=.6, fa=.8, fd=1.6, fs=.5, fr=.8, aa=.30, ad=1., as_=.9, ar=.8, vamp=.3, lrate=.23, lcut=.25, key=.2)
t(3, "STRINGS", w0=VLN, w1=VLN, c0=-4, c1=5, p0=-.55, p1=.55, l0=.65, l1=.65, cut=9.2, fenv=.6, fa=.12, fd=.8, fs=.5, aa=.085, ad=1., as_=.92, ar=.28, vcut=1., vamp=.4, key=.1)
t(3, "SWEEP PAD", w0=PWM, w1=STR, c0=-4, c1=7, p0=-.6, p1=.6, l0=.7, l1=.45, cut=5.9, res=.40, fenv=1.6, fa=1.2, fd=2.4, fs=.3, fr=1., aa=.25, ad=1., as_=.9, ar=1.1, vamp=.3, lrate=.31, lcut=.35, key=.3)
t(3, "WARM PAD", w0=PWM, w1=AIR, c1=3, p0=-.4, p1=.4, l0=.7, l1=.55, cut=6.5, res=.05, fenv=.5, fa=.5, fd=1.5, fs=.5, aa=.18, ad=1., as_=.88, ar=.8, vamp=.3, lrate=4.6, ldel=.6, lpit=5, key=.4)
t(3, "SOFT PAD", w0=TRI, w1=PWM, c0=-3, c1=4, p0=-.4, p1=.4, l0=.7, l1=.4, cut=6.0, res=.02, fenv=.5, fa=.7, fd=1.5, fs=.6, aa=.4, ad=1., as_=.92, ar=1., vamp=.3, key=.4, lrate=.4, lcut=.2)
t(3, "GLASS PAD", w0=FMM, w1=STR, s0=0, c0=-3, c1=5, p0=-.5, p1=.5, l0=.35, l1=.6, cut=7.6, res=.04, fenv=.8, fa=.4, fd=2., fs=.5, aa=.22, ad=1.4, as_=.8, ar=1.2, vamp=.3, key=.3)
t(3, "CHOIR", w0=CHA, w1=CHO, c0=-3, c1=4, p0=-.5, p1=.5, l0=.6, l1=.65, cut=9.6, aa=.22, ad=1., as_=.95, ar=.6, vamp=.35)
t(3, "DARK PAD", w0=SAWA, w1=SAWA, s1=-12, c0=-8, c1=9, p0=-.45, p1=.45, l0=.55, l1=.6, cut=5.0, res=.24, fenv=.8, fa=1.4, fd=2., fs=.4, aa=.35, ad=1., as_=.95, ar=1., vamp=.3, lrate=.17, lcut=.6, key=.3)
t(3, "AIRY", w0=AIR, w1=CHO, s1=12, c0=-3, c1=5, p0=-.5, p1=.5, l0=.8, l1=.3, cut=8.6, aa=.28, ad=1., as_=.95, ar=1.1, vamp=.3, lrate=4.4, ldel=.5, lpit=8)
t(3, "FIFTH PAD", w0=STR, w1=PWM, s1=7, c0=-4, c1=4, p0=-.5, p1=.5, l0=.65, l1=.45, cut=6.4, res=.16, fenv=1., fa=.9, fd=2., fs=.4, aa=.3, ad=1., as_=.9, ar=.9, vamp=.3, lrate=.27, lcut=.4, key=.3)
t(3, "ORGAN PAD", w0=ORG, w1=PWM, c0=-3, c1=5, p0=-.35, p1=.35, l0=.65, l1=.35, cut=7.2, aa=.08, ad=1., as_=1., ar=.35, vamp=.2, lrate=6.1, lamp=.18, lpit=4)
t(3, "GHOST PAD", w0=VOO, w1=NOI, l0=.9, l1=.05, c0=0, p0=-.1, p1=.3, cut=7.8, res=.3, fenv=1., fa=1., fd=2., fs=.4, aa=.45, ad=1., as_=.9, ar=1.4, vamp=.3, lrate=.35, lcut=.6)
# ---- keys
t(4, "HOUSE PIANO", w0=PNO, w1=PNO, s1=12, c0=-2, c1=4, p0=-.22, p1=.3, l0=.8, l1=.26, cut=9.0, fenv=1.2, fd=1.6, fs=0., ad=6.5, as_=0., ar=.16, vcut=2., vamp=.55, key=.1)
t(4, "PIANO", w0=PNO, w1=PNO, c0=-3, c1=3, p0=-.3, p1=.3, l0=.65, l1=.6, cut=7.6, fenv=1.6, fd=2.4, fs=0., ad=9., as_=0., ar=.22, vcut=2.8, vamp=.65, key=.25)
t(4, "E PIANO", w0=EPN, w1=EPN, c0=-4, c1=5, p0=-.35, p1=.35, l0=.65, l1=.6, cut=8.2, fenv=1., fd=.5, fs=.2, ad=7., as_=0., ar=.2, vcut=2.4, vamp=.6, key=.15)
t(4, "CLAV", w0=CLV, w1=CLV, c0=-4, c1=4, p0=-.18, p1=.18, l0=.6, l1=.5, cut=8.6, res=.18, fenv=1.2, fd=.16, fs=.3, ad=2.6, as_=0., ar=.035, vcut=2., vamp=.55, key=.2)
t(4, "ORGAN", w0=ORG, w1=ORG, s1=12, c1=3, l0=.7, l1=.22, cut=8.6, aa=.003, ad=.3, as_=1., ar=.04, vamp=.15, lrate=6.6, lpit=5, lamp=.1)
t(4, "PERC ORGAN", w0=ORG, w1=SIN, s1=19, l0=.7, l1=.3, cut=7.8, fenv=1., fd=.06, fs=.4, ad=.5, as_=.35, ar=.05, vamp=.4)
t(4, "BELL", w0=SIN, w1=FMM, s1=12, c1=6, l0=.6, l1=.4, p0=-.2, p1=.2, cut=8.8, fenv=1.4, fd=.5, fs=0., ad=2.6, as_=0., ar=.9, vcut=1.6, vamp=.5, key=.3)
t(4, "PLUCK", w0=SAWA, w1=P25, s1=12, c0=-3, c1=4, p0=-.25, p1=.25, l0=.6, l1=.35, cut=6.2, res=.25, fenv=2.6, fd=.11, fs=.02, ad=.5, as_=0., ar=.12, vcut=1.6, vamp=.5, key=.4)
t(4, "SOFT PLUCK", w0=PLK, w1=TRI, l0=.8, l1=.3, cut=7.4, fenv=1.4, fd=.14, fs=.1, ad=2.6, as_=0., ar=.2, vcut=1.8, vamp=.5, key=.3)
t(4, "WIRE", w0=PLK, w1=PLK, s1=12, c0=-4, c1=5, p0=-.3, p1=.3, l0=.7, l1=.3, cut=9.2, fenv=.8, fd=.2, fs=.2, ad=4., as_=0., ar=.3, vcut=1.8, vamp=.55, key=.2)
t(4, "MALLET", w0=SIN, w1=SIN, s1=24, c1=5, l0=.9, l1=.22, cut=8.2, fenv=1.2, fd=.05, fs=0., ad=.75, as_=0., ar=.2, vcut=1.4, vamp=.55)
t(4, "MUSIC BOX", w0=TRI, w1=FMM, s0=12, s1=24, c1=4, l0=.7, l1=.16, p0=-.2, p1=.25, cut=9.2, ad=1.1, as_=0., ar=.5, vamp=.5)
t(4, "DIGI KEYS", w0=DIG, w1=KEY, c0=-4, c1=5, p0=-.3, p1=.3, l0=.5, l1=.5, cut=7.2, res=.05, fenv=1.6, fd=.35, fs=.1, ad=1.2, as_=.1, ar=.16, vcut=2., vamp=.5, key=.35)
# ---- brass and voice
t(5, "BRASS", w0=BRS, w1=SAWA, c0=0, c1=6, p0=-.25, p1=.25, l0=.8, l1=.26, cut=6.4, res=.04, fenv=2.6, fa=.045, fd=.5, fs=.7, aa=.012, ad=.6, as_=.88, ar=.12, vcut=1.6, vamp=.45, key=.25)
t(5, "SOFT BRASS", w0=BRS, w1=BRS, c0=-6, c1=6, p0=-.35, p1=.35, l0=.65, l1=.6, cut=5.6, res=.03, fenv=1.6, fa=.16, fd=.8, fs=.6, aa=.06, ad=.8, as_=.9, ar=.25, vcut=1.2, vamp=.4, key=.3)
t(5, "VOICE AH", w0=CHA, w1=CHA, c0=-5, c1=6, p0=-.35, p1=.35, l0=.6, l1=.55, cut=9.8, aa=.04, ad=.8, as_=.92, ar=.16, vamp=.4)
t(5, "VOICE OH", w0=CHO, w1=CHO, c0=-5, c1=6, p0=-.35, p1=.35, l0=.6, l1=.55, cut=9.6, aa=.05, ad=.8, as_=.92, ar=.2, vamp=.4)
t(5, "FLUTE", w0=TRI, w1=AIR, l0=.8, l1=.3, cut=7.4, fenv=.6, fa=.03, fd=.2, fs=.4, aa=.03, ad=.6, as_=.92, ar=.1, vamp=.4, key=.4, lrate=5.1, ldel=.35, lpit=14)
t(5, "VOICE CUT", w0=CHA, w1=CHO, s1=-12, c0=-4, c1=4, p0=-.25, p1=.25, l0=.8, l1=.3, cut=8.8, res=.05, fenv=1., fd=.08, fs=.3, ad=.26, as_=0., ar=.06, vamp=.5)
# ---- sound effects
t(6, "NOISE SWEEP", w0=NOI, l0=1., cut=4.2, res=.45, fenv=5., fa=2.2, fd=2., fs=0., fr=1., aa=.8, ad=2., as_=.9, ar=1., vamp=.3)
t(6, "NOISE HIT", w0=NOI, l0=1., cut=7.6, res=.1, fenv=2., fd=.12, fs=0., ad=.35, as_=0., ar=.2, vamp=.5, key=.5)
t(6, "SIREN", w0=SQUB, w1=SAWB, c1=5, l0=.6, l1=.4, cut=7.2, res=.3, ad=1., as_=1., ar=.2, vamp=.3, lrate=.45, lpit=700)
t(6, "ALARM", w0=P25, w1=P25, s1=.5, l0=.6, l1=.5, cut=8.2, ad=1., as_=1., ar=.05, vamp=.3, lrate=7.5, lpit=320, lamp=.4)
t(6, "WIND", w0=NOI, w1=AIR, s1=-12, l0=1., l1=.35, cut=5.8, res=.62, aa=.9, ad=2., as_=1., ar=1.6, vamp=.2, key=.6, lrate=.19, lcut=1.1)
t(6, "RISER", w0=STR, w1=NOI, l0=.7, l1=.3, p0=-.3, p1=.3, cut=4.4, res=.45, fenv=5., fa=3.6, fd=2., fs=1., aa=.6, ad=1., as_=1., ar=.5, vamp=.2)
t(6, "DUST", w0=DST, l0=1., cut=9.6, ad=1., as_=1., ar=.3, vamp=.2)
# a tone's number is in the patterns people have made: it never changes. One that came later stands last (0.2.0: these six), and is shown among its kind: ORDER
LATER = ["UPRIGHT", "BIG HIT", "STRINGS", "PIANO", "WIRE", "DUST"]
SHOWN = [n for _, n, _ in T]; T.sort(key=lambda t: LATER.index(t[1]) + 1 if t[1] in LATER else 0); ORDER = [[n for _, n, _ in T].index(n) for n in SHOWN]
f = D / "levels.json"; LV = json.load(open(f)) if f.exists() else {}
if __name__ == "__main__":
    def c(v): i = round(v * 1000); assert -32768 <= i < 32768, v; return str(i)
    assert len({n for _, n, _ in T}) == len(T) and all(len(n) <= 12 for _, n, _ in T)
    o = ["/* SPDX-License-Identifier: MPL-2.0 */", "/* made by tools/tones.py: a tone_t's fields, in thousandths */", f"#define NTONE {len(T)}u",
         "static const char *const TN_NAME[NTONE] = {" + ", ".join(f'"{n}"' for _, n, _ in T) + "};", "static const uint8_t TN_CAT[NTONE] = {" + ", ".join(str(k) for k, _, _ in T) + "};",
         "static const uint8_t TN_ORDER[NTONE] = {" + ", ".join(map(str, ORDER)) + "};      /* as they are shown, kind by kind */",
         f"static const int16_t TN[NTONE][{len(FL)}] = {{"] + ["    {" + ", ".join(c(LV.get(n, .5) if x == "lev" else d[x] / 100 if x == "lpit" else d[x]) for x in FL) + "}," for _, n, d in T] + ["};"]
    DEF = ["HOUSE BASS", "HOUSE STAB", "STRING PAD", "TRANCE LEAD", "HOUSE PIANO", "ACID SAW", "BELL"]      # an empty pattern's parts 1..7
    (D.parent / "tones0.h").write_text("/* SPDX-License-Identifier: MPL-2.0 */\n/* made by tools/tones.py: the tones of an empty pattern */\nstatic const uint8_t TONE0[8] = {0, " + ", ".join(str([n for _, n, _ in T].index(x)) for x in DEF) + "};\n")
    (D.parent / "dsp/tones.h").write_text("\n".join(o) + "\n"); print(len(T), "tones")
