# SPDX-License-Identifier: MPL-2.0
"""NEXT-8's knobs, dial, keys and pads. python parts.py [names]; lib.py and keys.py are APM-5's."""
from lib import *
from keys import cap, frame, rr
RUB = (.022, .023, .025)
def ribbed(R, H, N, top, m, groove=.055, foot=.10):          # a skirt with N ribs, its edge rounded, hollow on top where the cap sits
    P = rounded([(0, H - .10), (top, H - .10), (top + .03, H), (R - .22, H), (R - .06, H - .10), (R - .01, .10), (R + foot, .05), (R + foot + .02, 0)], .09, 170)
    def f(a, i, r, z):
        t = min(1, max(0, (r - (R - .30)) / .10)) * (1 - min(1, max(0, (r - R - foot * .4) / .06))); return r - groove * t * (.5 + .5 * math.cos(a * N)) ** 3, z
    return lathe('skirt', P, m, K=N * 14, f=f)
def disc(R, z, m, dome=.02, edge=.07): return lathe('cap', rounded([(0, z + dome), (R * .6, z + dome * .7), (R - edge, z), (R, z - edge), (R, z - .3)], .05, 120), m, K=200)
def alu(name='alu', col=(.90, .91, .92), rough=.36):         # turned: fine rings, the light drawn out over them
    m = mat(name, col, rough, metal=.8); t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Anisotropic'].default_value = .70; tg = t.nodes.new('ShaderNodeTangent'); tg.direction_type = 'RADIAL'; tg.axis = 'Z'; t.links.new(tg.outputs[0], b.inputs['Tangent']); return m
def knob(): reset(5.2, 5.2); ribbed(1.62, .95, 40, 1.08, mat('rub', RUB, .44, spec=.5, bump=.10, scale=30)); disc(1.05, .99, alu())
def ptr(): 
    reset(5.2, 5.2, shadow=False); k = mat('blk', (.012, .012, .013), .5); w = mat('wh', (.93, .93, .93), .4, emit=((1, 1, 1), .10))
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, .60, 1.012)); o = bpy.context.object; o.scale = (.15, .84, .02); o.data.materials.append(k)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 1.33, .985)); o = bpy.context.object; o.scale = (.15, .44, .05); o.data.materials.append(w)
def dial(): reset(12.4, 12.4); ribbed(4.35, .85, 90, 3.86, mat('rub', RUB, .42, spec=.5, bump=.08, scale=30), groove=.07, foot=.16); disc(3.82, .86, mat('top', (.034, .036, .039), .34, spec=.5, bump=.05, scale=60), dome=.05, edge=.10)
def dimple(): reset(3.4, 3.4, shadow=False); lathe('bowl', [(r, -.55 * (1 - (r / 1.05) ** 2) ** 1.0) for r in np.linspace(0, 1.05, 40)] + [(1.10, .012), (1.16, .018), (1.22, 0)], mat('d', (.040, .042, .046), .30, spec=.55), K=160)
GREY, BLK, LIGHT, WHITE = (.205, .225, .240), (.026, .028, .031), (.70, .72, .735), (.84, .85, .86)
def key(col, w, h, down, H=.42, r=.20): reset(w + 1.0, h + 1.0); frame(w, h, r, g=.06, lip=.05, col=(.62, .64, .66), rise=.03); cap('key', w, h, r, H if not down else .15, .15 if not down else .10, mat('k', col, .50, spec=.42, bump=.05, scale=50), cy=.10 if not down else .05, cx=.02)
def pad(col, down, w=4.2, h=7.4): reset(w + 1.0, h + 1.0); frame(w, h, .26, g=.07, lip=.05, col=(.62, .64, .66), rise=.03); cap('pad', w, h, .26, .62 if not down else .22, .20 if not down else .14, mat('k', col, .42, spec=.48, bump=.03, scale=60), cy=.14 if not down else .06, cx=.02, tilt=.018, hole=(0, h / 2 - 1.15, 1.9, .72, .14, .10, .06))
def lens(on): reset(3.0, 1.6, shadow=False); cap('l', 1.62, .50, .10, .08, .07, mat('r', (.85, .012, .008) if on else (.16, .012, .012), .22, spec=.6, coat=.5, emit=((1, .012, .007), 1.25) if on else None), cy=.03)
def glass(): reset(10.6, 6.6, shadow=False); cap('rim', 10, 6, .34, .14, .09, mat('rim', (.020, .021, .023), .38, spec=.5), hole=(0, 0, 9.5, 5.5, .22, .26, .08)); cap('gl', 9.5, 5.5, .22, .01, .01, mat('gl', (.0085, .0012, .0012), .10, spec=.45), z0=-.10)
S = dict(knob=knob, ptr=ptr, dial=dial, dimple=dimple, glass=glass, lens0=lambda: lens(0), lens1=lambda: lens(1))
for n, c in (('g', GREY), ('b', BLK), ('l', LIGHT)):
    for d in (0, 1): S[f'key_{n}{d}'] = (lambda c=c, d=d: key(c, 6, 3, d))
for n, c in (('w', WHITE), ('b', BLK)):
    for d in (0, 1): S[f'pad_{n}{d}'] = (lambda c=c, d=d: pad(c, d))
if __name__ == '__main__':
    for n in (sys.argv[1:] or S): S[n](); shot(n)
