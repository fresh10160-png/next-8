#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""the launcher icon, drawn as the front is: the red eight on its glass, the pads under it -> res/drawable/icon_*.xml (and a PNG to look at, with cairo)"""
import sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent / "app/src/main/res"
def seg(x, y, w, h, t, g=.9, lean=.11):                          # a digit's seven bars as polygons, ends cut to points
    m = h / 2; k = t / 2; P = {}
    H = lambda yy: [(k + g, yy), (t + g * .6, yy - k), (w - t - g * .6, yy - k), (w - k - g, yy), (w - t - g * .6, yy + k), (t + g * .6, yy + k)]
    V = lambda xx, a, b: [(xx, a + g), (xx + k, a + k + g * .6), (xx + k, b - k - g * .6), (xx, b - g), (xx - k, b - k - g * .6), (xx - k, a + k + g * .6)]
    P["a"], P["g"], P["d"] = H(k), H(m), H(h - k); P["f"], P["b"], P["e"], P["c"] = V(k, k, m), V(w - k, k, m), V(k, m, h - k), V(w - k, m, h - k)
    return {n: [(x + a + (h - b) * lean, y + b) for a, b in p] for n, p in P.items()}
rect = lambda x, y, w, h: [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
BG, FG = [], []
BG += [("#170606", rect(0, 0, 108, 69)), ("#C3C7C9", rect(0, 69, 108, 39)), ("#141517", rect(0, 67.8, 108, 2))]
for p in seg(40.2, 26, 23.5, 36.5, 5.8, .75).values(): FG.append(("#FF3322", p))
for i, b in enumerate((0, 1, 0, 1, 0)):
    x = 54 + (i - 2) * 11.4 - 4.3; h = 40 if b else 19; FG += [("#141517", rect(x - .9, 73.5, 10.4, h)), ("#26272A" if b else "#ECEDEF", rect(x, 74.4, 8.6, h - 1.8)), ("#FF3322" if i in (0, 3) else "#5A221E" if b else "#A98882", rect(x + 1.7, 77, 5.2, 2.6))]
path = lambda p: "M" + "L".join(f"{a:.2f},{b:.2f}" for a, b in p) + "z"
def xml(l): return '<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">\n' + "".join(f'    <path android:fillColor="{c}" android:pathData="{path(p)}" />\n' for c, p in l) + "</vector>\n"
(R / "drawable/icon_bg.xml").write_text(xml(BG)); (R / "drawable/icon_fg.xml").write_text(xml(FG)); (R / "drawable/icon.xml").unlink(missing_ok=True)
d = R / "mipmap-anydpi-v26"; d.mkdir(exist_ok=True); (d / "icon.xml").write_text('<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n    <background android:drawable="@drawable/icon_bg" />\n    <foreground android:drawable="@drawable/icon_fg" />\n</adaptive-icon>\n')
if len(sys.argv) > 1:
    import cairocffi as c, math
    S = 432; k = S / 72; o = c.ImageSurface(c.FORMAT_ARGB32, S * 2 + 90, S + 60); x = c.Context(o); x.set_source_rgb(.3, .32, .34); x.paint()
    for j in range(2):
        x.save(); x.translate(30 + j * (S + 30), 30); x.new_path()
        if j: x.arc(S / 2, S / 2, S / 2, 0, 7)
        else:
            r = S * .24
            for cx, cy, a in ((S - r, r, -.5), (S - r, S - r, 0), (r, S - r, .5), (r, r, 1)): x.arc(cx, cy, r, a * math.pi, (a + .5) * math.pi)
        x.close_path(); x.clip(); x.scale(k, k); x.translate(-18, -18)
        for col, p in BG + FG: x.set_source_rgb(*(int(col[i:i + 2], 16) / 255 for i in (1, 3, 5))); x.move_to(*p[0]); [x.line_to(*q) for q in p[1:]]; x.close_path(); x.fill()
        x.restore()
    o.write_to_png(sys.argv[1])
