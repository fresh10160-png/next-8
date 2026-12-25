# SPDX-License-Identifier: MPL-2.0
"""Clean the renders' edges and write them where the app wants them."""
import numpy as np, os
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__)); R = H + '/out/'; D = H + '/../app/src/main/res/drawable-nodpi/'; os.makedirs(D, exist_ok=True); T = 0
def put(n, a):
    global T
    f = D + 'r_' + n + '.webp'; Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(f, quality=92, method=6, exact=False, alpha_quality=100); T += os.path.getsize(f)
for f in sorted(os.listdir(R)):
    n = f[:-4]; a = np.asarray(Image.open(R + f).convert('RGBA')).astype(float) / 255; h, w = a.shape[:2]
    if n in ('knob', 'dial') or n[:3] in ('key', 'pad'):
        al = a[..., 3].copy(); y, x = np.mgrid[:h, :w]; e = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)); b = np.median(np.r_[al[0], al[-1], al[:, 0], al[:, -1]]); a[..., 3] = np.clip((al - b) / (1 - b), 0, 1) * np.clip(e / 8, 0, 1)
    put(n, a)
g = np.random.default_rng(3).normal(0, 1, (192, 192)); g = g + np.roll(g, 1, 0) * .5 + np.roll(g, 1, 1) * .5; g /= np.abs(g).max(); a = np.zeros((192, 192, 4)); a[..., :3] = (g > 0)[..., None]; a[..., 3] = np.abs(g) ** 1.2 * .16; put('grain', a)
y, x = np.mgrid[:96, :96]; r = np.hypot(x - 47.5, y - 47.5) / 47.5; h = np.zeros((96, 96, 4)); h[..., :3] = (1, .12, .08); h[..., 3] = np.clip(1 - r, 0, 1) ** 2.2 * .75; put('glow', h)
print('%d KB' % (T / 1024))
