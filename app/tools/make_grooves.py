#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""app/grooves.h: 71 play quantize templates, a bar of sixteenths each: how late or early a step is, how hard it is hit.
The original has 71 too, in the same families; what is in them is worked out here, not taken from it."""
import json, sys
from pathlib import Path
G = []
def add(name, tim, vel): G.append((name, [max(-8, min(7, round(t))) for t in tim], [max(3, min(13, round(v))) for v in vel]))      # two ticks a unit; tenths of the played velocity
B = [0] * 16
def acc(*w): return [w[i % len(w)] for i in range(16)]
def sw(k): return [k if i % 2 else 0 for i in range(16)]                       # every second sixteenth late by k * 2 ticks
def late(k, on=lambda i: True): return [k if on(i) else 0 for i in range(16)]
mix = lambda *a: [sum(x) for x in zip(*a)]
back = lambda i: i % 8 == 4; off8 = lambda i: i % 4 == 2; one = lambda i: i % 4 == 0
L, H = acc(11, 8, 10, 8), acc(12, 5, 9, 6)
for i, (t, v) in enumerate([(B, L), (B, H), (sw(1), L), (sw(1), H), (sw(2), L), (sw(2), H), (sw(3), L), (sw(3), H), (late(1, off8), H), (late(-1, off8), H), (B, acc(12, 6, 12, 6)), (B, acc(9, 6, 13, 7))], 1): add(f"DANCE 16 {i}", t, v)
for i, (t, v) in enumerate([(late(1, back), L), (late(1, back), H), (mix(late(1, back), sw(1)), L), (mix(late(1, back), sw(1)), H), (mix(late(1), late(-1, one)), L), (mix(late(1), late(-1, one)), H), (mix(sw(2), late(1, back)), L), (mix(sw(2), late(1, back)), H), (late(-1, lambda i: i % 4 == 3), L), (late(-1, lambda i: i % 4 == 3), H), (mix(sw(1), late(1)), acc(11, 6, 9, 9)), (mix(sw(1), late(2, back)), acc(12, 7, 8, 10))], 1): add(f"FUSION 16 {i}", t, v)
for i, (t, v) in enumerate([(late(1, off8), acc(6, 5, 13, 6)), (late(2, off8), acc(6, 5, 13, 6)), (sw(3), acc(7, 5, 13, 7)), (sw(4), acc(7, 5, 13, 7)), (mix(sw(4), late(1, off8)), acc(5, 5, 12, 9)), (late(2), acc(8, 6, 13, 6))], 1): add(f"REGGAE {i}", t, v)
for i, (t, v) in enumerate([(B, acc(12, 7, 9, 7)), (B, acc(10, 9, 10, 9)), (sw(1), acc(12, 7, 9, 7)), (sw(2), acc(10, 8, 10, 8)), (late(1), acc(11, 7, 9, 7)), (late(-1), acc(11, 7, 9, 7)), (mix(sw(3)), acc(11, 7, 10, 8)), (mix(sw(4)), acc(12, 6, 10, 8))], 1): add(f"POPS {i}", t, v)
for i, (t, v) in enumerate([(late(-1, off8), acc(11, 6, 8, 12)), (B, acc(11, 6, 8, 12)), (late(1, lambda i: i % 4 == 3), acc(11, 6, 8, 12)), (late(-1, lambda i: i % 4 == 3), acc(10, 6, 9, 13))], 1): add(f"RHUMBA {i}", t, v)
S = [12, 6, 6, 10, 6, 6, 11, 6, 6, 6, 11, 6, 10, 6, 6, 8]; C = [12, 6, 6, 12, 6, 6, 12, 6, 6, 6, 12, 6, 12, 6, 6, 6]
for i, (t, v) in enumerate([([0, -1, -1, 0] * 4, acc(9, 6, 7, 12)), ([0, -2, -1, -1] * 4, acc(9, 6, 7, 13)), ([0, -1, -2, 0] * 4, acc(8, 7, 7, 13)), (B, acc(8, 6, 7, 13)), (sw(-1), S), (late(-1, one), S)], 1): add(f"SAMBA {i}", t, v)
for i, (t, v) in enumerate([([0, -1, 0, -1] * 4, S), ([0, 0, -1, 1] * 4, S)], 1): add(f"AXE {i}", t, v)
for i, (t, v) in enumerate([(B, C), ([0, -1, -1, -1] * 4, C), (sw(1), C[8:] + C[:8]), (late(-1), C[8:] + C[:8])], 1): add(f"SALSA {i}", t, v)
trip = [0, 4, 4, 0]                                                           # a sixteenth grid bent to triplets: 0 32 56 72
for i, (t, v) in enumerate([([0, 4, 4, 0] * 4, acc(12, 8, 8, 7)), ([0, 4, 4, 0] * 4, acc(10, 7, 11, 7)), ([0, 5, 5, 1] * 4, acc(12, 8, 8, 7)), ([0, 3, 3, -1] * 4, acc(12, 8, 8, 7)), ([0, 4, 2, 6] * 4, acc(12, 7, 9, 7)), ([0, 6, 0, 6] * 4, acc(12, 7, 9, 7))], 1): add(f"TRIPLET {i}", t, v)
for i, k in enumerate((5, 6, 7), 1): add(f"LAG TRIPLET {i}", [0, k, k - 2, 2] * 4, acc(12, 8, 9, 7))
for i, n in enumerate((5, 5, 6, 6, 7, 7), 1):                                  # n notes in the space of a half bar: each step to the nearest
    h = 192; pos = [h * j / n for j in range(n + 1)]; t = [];
    for s in range(16): x = s % 8 * 24; t.append((min(pos, key=lambda p: abs(p - x)) - x) / 2)
    add(f"{n} IN 2 {'A' if i % 2 else 'B'}", t, L if i % 2 else H)
fill = [("BEHIND 1", late(2), L), ("BEHIND 2", late(3), H), ("PUSHED 1", late(-2), L), ("PUSHED 2", late(-3), H)]
for n, t, v in fill:
    if len(G) < 71: add(n, t, v)
i = 1
while len(G) < 71: add(f"HUMAN {i}", [((s * 7919 * i + 31 * i) % 5) - 2 for s in range(16)], [10 + ((s * 104729 * i) % 5) - 2 + (2 if s % 4 == 0 else 0) for s in range(16)]); i += 1
assert len(G) == 71, len(G)
nib = lambda a: [(a[j] & 15) | (a[j + 1] & 15) << 4 for j in range(0, 16, 2)]
o = ["/* SPDX-License-Identifier: MPL-2.0 */", "/* made by tools/make_grooves.py: 71 templates, sixteen steps: late (4 bits, signed, two ticks each), then how hard (tenths) */", "static const uint8_t GROOVE[71][16] = {"]
o += ["    {" + ", ".join(map(str, nib(t) + nib(v))) + "}," for _, t, v in G] + ["};"]
(Path(__file__).resolve().parent.parent / "grooves.h").write_text("\n".join(o) + "\n")
if len(sys.argv) > 1: json.dump([g[0] for g in G], open(sys.argv[1], "w"))
