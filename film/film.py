"""The film of the site: the GBA Link, a Game Boy Advance, a phone and a lamp.

  blender -b --factory-startup -P film/film.py -- frames 0-380 PNG_DIR [px] [samples]
  blender -b --factory-startup -P film/film.py -- hero PNG_DIR [px] [samples]      (the opening in two layers: base.png and tiles.png)
  blender -b --factory-startup -P film/film.py -- closing PNG_DIR/closing.png
  blender -b --factory-startup -P film/film.py -- camera docs/film.json            (chapters and where each screen is)
  blender -b --factory-startup -P film/film.py -- save FILE.blend

Run the first three with CASE=black and CASE=white, then film/encode.sh. 1 unit = 5 cm next to the console.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

INDIGO = mat("indigo", "5A4DB8", .42, 0, .25)
PINK, SKY, PAD = mat("pink", "E0458E", .35, 0, .6), mat("sky", "7FB4E8", .3, 0, .6), mat("pad", {"black": "C9CBD6", "white": "3A3557"}[CASE], .4, 0, .4)
CASES = os.path.join(HERE, "..", "docs", "case", "multicolour", "buttons")
dev, base, lid, board = dongle(CASES, {"logo-ab.stl": PINK, "logo-dpad.stl": PAD, "logo-screen.stl": SKY}, dx=44.3, led="FFFFFF")

# ---------- the console (144.5 x 82 x 24.5 mm), upright, its screen to the camera ----------
U = .02                                                              # 1 mm
KEYS, DARK = mat("keys", "8B86A6", .4, 0, .3), mat("dark", "1A1825", .5)
gba = empty("console")
half = [(0, 41), (30, 41), (54, 39.5), (66, 31), (71.5, 16), (72.2, 2), (69.5, -14), (61, -30), (47, -39), (24, -41.5), (0, -42)]
loop = [Vector((x, z, 0)) for x, z in half] + [Vector((-x, z, 0)) for x, z in half[-2:0:-1]]
line = [(p.x * U, p.y * U) for p in spline(loop[-2:] + loop + loop[:3], 8)][16:-16]
BODY = line[:-1][::-1]
prism("back", inset(BODY, .03), .02, .36, .09, INDIGO, gba)
prism("seam", inset(BODY, .012), .008, .03, .003, DARK, gba, seg=1)
prism("face", BODY, -.12, .012, .055, INDIGO, gba, seg=8)
for s in (-1, 1):                                                    # L and R, at the two top corners
    p = [(s * x * U, z * U) for x, z in ((40, 38), (40, 42.6), (54, 41.2), (62, 37), (68.5, 29.5), (66, 27), (58, 33), (50, 37))]
    prism("shoulder", p if s < 0 else p[::-1], .05, .3, .03, KEYS, gba, seg=4)
glass = [(-41, 33), (41, 33), (44.5, 30), (44.5, -16), (41, -20.5), (20, -23.5), (0, -24.5), (-20, -23.5), (-41, -20.5), (-44.5, -16), (-44.5, 30)]
prism("glass", [(x * U, z * U) for x, z in glass][::-1], -.128, -.1, .006, GLASS, gba, seg=3)
prism("hole", rrect(61.2 * U, 40.8 * U, .012, 4, cz=6 * U), -.1305, -.127, .0003, HOLE, gba, seg=1)
prism("well", circle(12.2 * U, 64, -57 * U, 5 * U), -.1225, -.1, .004, DARK, gba, seg=2)
for w, h in ((21, 7), (7, 21)): prism("dpad", rrect(w * U, h * U, 1.2 * U, 6, -57 * U, 5 * U), -.165, -.1, .014, KEYS, gba, seg=4)
for x, z in ((61.5, 9.5), (50.8, 3.5)):
    prism("well", circle(5.6 * U, 48, x * U, z * U), -.1225, -.1, .003, DARK, gba, seg=2)
    prism("key", circle(4.9 * U, 48, x * U, z * U), -.16, -.1, .016, KEYS, gba, seg=5)
for z in (-14.5, -23): prism("small", circle(2.7 * U, 32, -53 * U, z * U), -.14, -.1, .01, KEYS, gba, seg=4)
for i in range(6):                                                   # the speaker
    a = Vector((46.5 + i * 2.5, -16 - i * 1.7)); prism("slot", [((a.x + dx) * U, (a.y + dz) * U) for dx, dz in ((-4.4, -7), (-3.2, -7.8), (1.6, 0), (.4, .8))], -.1215, -.11, .0005, DARK, gba, seg=1)
prism("led", rrect(3 * U, 1.4 * U, .6 * U, 5, 52 * U, 21 * U), -.126, -.11, .003, mat("ledg", "5CFF8A", .4, emit=3), gba, seg=2)
prism("cart", rrect(57 * U, 12 * U, 1.5 * U, 6, 0, 38 * U), .16, .33, .02, mat("cartm", "33313F", .5), gba, seg=3)   # the cartridge, from behind
scr = empty("gba_screen", gba, (0, -.1305, 6 * U))
SCREEN = (480, 320, 61.2 * U / 480)
stand = empty("stand")
slab("foot", 1.7, .9, .1, .08, .03, mat("standm", "E3E5EC", .45), stand, (0, .1, 0)); slab("lip", 1.7, .1, .17, .03, .02, mat("standm2", "E3E5EC", .45), stand, (0, -.32, 0))

# ---------- the link cable: from the top of the console to the short side of the case ----------
TILT = -12
rig = empty("rig")                                                   # everything that stands on the table
gba.parent = stand.parent = rig
UP = Vector((0, .27, 1.72))                                          # the top of the console when it leans on its stand
HOME = Vector((2.38, -.45, .435))                             # where the Link lies
END = HOME + Vector((-1.19 * .57, 0, -17 * MM * .57))
P = [UP + Vector(d) for d in ((0, 0, .1), (0, .01, .34), (.16, .02, .56), (.6, 0, .64), (1.12, -.06, .42))] + [Vector(d) for d in ((1.52, .0, 1.5), (1.6, -.22, .75), (1.53, -.4, .24))] + [END + Vector((-.04, 0, 0)), END + Vector((.06, 0, 0))]
cord = tube("cord", spline(P), .03, CORD, rig); cord.data.splines[0].use_smooth = True
plug = empty("plug", rig, UP)
slab("grip", .3, .19, .24, .05, .03, CORD, plug); slab("neck", .13, .12, .16, .05, .02, CORD, plug, (0, 0, .2)); slab("tip", .24, .13, .12, .03, .01, SILVER, plug, (0, 0, -.1))

ph, phs, phd = phone()
lamp, light_on = pendant()
tiles = [tile("trophy", YELLOW, SLATE), tile("wifi", CERAMIC, INDIGO), tile("cloud", mat("t_sky", "4E8FE0", .3, 0, .7), CERAMIC), tile("house", mat("t_pink", "D63B83", .3, 0, .7), CERAMIC)]
for e_ in tiles:
    for o in e_.children_recursive: o.visible_glossy = False

# ---------- the film ----------
# f, to: first and last frame; hold: screen heights it lasts; zoom: how close on a phone
CHAPTERS = [dict(id="hero", f=30, hold=.15, zoom=0.68), dict(id="link", f=76, to=116, hold=1.9, zoom=0.68), dict(id="play", f=150, to=184, hold=1.8, zoom=0.72),
            dict(id="web", f=212, to=244, hold=2.4, zoom=0.92), dict(id="home", f=272, to=290, hold=1.2, zoom=0.74, dark=True), dict(id="case", f=322, to=380, hold=2.6, zoom=0.92)]

G, X = -1.05, -.86
AT = lambda x: (x + HOME.x, HOME.y, G + HOME.z)
# the Link lies on its side (-90), the cable to the left: its lid is a small console too
for f, p, r, s in ((0, (0, .4, 0), (0, -90, 170), 1), (30, (0, 0, .06), (-10, -78, -24), 1.14), (46, (.2, 0, .1), (-10, -78, -40), .95), (72, AT(X), (0, -90, -10), .57), (150, AT(X), (0, -90, 0), .57),
                   (186, AT(X), (0, -90, 0), .57), (204, (3.4, -1, -4), (0, -90, 60), .57), (205, None, None, 1e-6),
                   (243, (-.5, 0, -4), (0, -90, 120), 1e-6), (244, (-.5, 0, -4), (0, -90, 120), .9), (266, (-.5, 0, -.15), (-6, -84, -20), 1), (290, (-.5, 0, -.1), (-6, -84, -10), 1),
                   (322, (0, 0, 0), (-4, -90, -34), 1.1), (342, (0, 0, 0), (-4, -90, -40), 1.1), (358, (0, 0, 0), (-6, -84, -20), 1.12), (380, (0, 0, .02), (-10, -76, 20), 1.16)): K(dev, f, p, r, s)

K(gba, 0, (0, .0, .95), (TILT, 0, 0))
fly(rig, (42, (-.6, 2.5, -4.4), (0, 0, 70), 1), (68, (X, 0, G), (0, 0, 0), 1), (186, (X, 0, G), (0, 0, 0), 1), (204, (-1.4, 0, -4.8), (0, 0, -30), 1), (205, None, None, 1e-6))
fly(plug, (80, UP + Vector((.5, 0, 1.4)), (0, 60, 0), 1), (92, UP + Vector((0, 0, .3)), (0, 0, 0), 1), (97, UP, (0, 0, 0), 1))
for f, v in ((94, 0), (114, 1)): cord.data.bevel_factor_end = v; cord.data.keyframe_insert("bevel_factor_end", frame=f)
K(cord, 94, s=1e-6); K(cord, 95, s=1)
# the phone: first beside the console, then by itself; then the lamp
fly(ph, (118, (3.6, .8, 3.4), (0, 20, -60), .86), (146, (X + 2.56, .55, .62), (2, 0, -10), .86), (186, (X + 2.56, .55, .62), (2, 0, -6), .86), (208, (0, 0, .02), (3, 0, 22), 1.12), (244, (0, 0, .02), (2, 0, -16), 1.12), (260, (-.6, 0, 4.2), (0, -10, -90), 1.12), (261, None, None, 1e-6))
LP = (1.15, -.75, .78)
fly(lamp, (242, (LP[0], LP[1], 4.4), (0, 14, 0), 1), (262, (LP[0], LP[1], LP[2] - .08), (0, -5, 0), 1), (270, LP, (0, 3, 0), 1), (276, LP, (0, 0, 0), 1), (292, LP, (0, 0, 0), 1), (308, (LP[0], LP[1], 4.4), (0, 8, 0), 1), (309, None, None, 1e-6))
for f, v in ((272, .02), (280, 1), (294, 1), (304, .02)): light_on(f, v)

HOVER = [((-1.36, -.7, .98), (6, -8, 26)), ((1.4, -.7, 1.04), (6, 9, -22)), ((-1.44, -.9, -.6), (8, 6, 20)), ((1.44, -.9, -.5), (6, -8, -22))]
for i, (e_, (hp, hr)) in enumerate(zip(tiles, HOVER)):
    fly(e_, (0, tuple(a * 2.3 for a in hp), (50, 40 * (-1) ** i, 100), 1), (22 + i * 2, hp, hr, 1), (34, hp, hr, 1), (48 + i * 2, tuple(a * 2.6 for a in hp), (30, 40 * (-1) ** i, hr[2] * 3), .9), (50 + i * 2, None, None, 1e-6))
    if i == 0: fly(e_, (268, (.1, -.9, -.95), (0, 0, 120), 1e-6), (276, (1.06, -.7, -.42), (4, -6, -20), .95), (290, (1.06, -.7, -.38), (4, 4, -10), .95), (306, (2.6, -.7, -.4), (0, 0, 90), .9), (307, None, None, 1e-6))


# the case opens towards the camera (in the case's own axes: z = out of the lid) and closes again
def part(o, *steps):
    o0 = Vector((0, -34.55 * MM, -5.25 * MM))
    for f, v in steps: K(o, f, o0 + Vector(v))


part(lid, (302, (0, 0, 0)), (312, (0, -.45, .03)), (324, (0, -.3, 1.15)), (340, (0, -.3, 1.2)), (350, (0, -.45, .03)), (358, (0, 0, 0)))
part(board, (306, (0, 0, 0)), (326, (0, 0, .52)), (340, (0, 0, .55)), (350, (0, 0, 0)))

shots((0, 11, 1.2, 0), (30, 10.8, .5, 0), (72, 13, 2.2, .15), (112, 12.4, 2.2, .15), (150, 12.4, 1.3, .1), (186, 11.8, 1.1, .1), (212, 9.6, .5, 0), (244, 9.2, .3, 0), (272, 10, .5, 0), (290, 9.6, .4, 0), (322, 10.4, 1.2, 0), (342, 10, 1.2, 0), (380, 9.8, .6, 0))
for f, z in ((0, -1.3), (30, -1.3), (44, -1.3), (60, G), (188, G), (206, -14)): K(floor, f, (0, 0, z))
lights((0, DAY, .36), (246, DAY, .36), (266, DIM, .02), (294, DIM, .02), (316, DAY, .36))


def closing():
    for m in (PINK, SKY): bsdf(m).inputs["Emission Color"].default_value = bsdf(m).inputs["Base Color"].default_value; bsdf(m).inputs["Emission Strength"].default_value = 1.4


run(CHAPTERS, {"gba": (scr, *SCREEN, 41, 204), "phone": (phs, *phd, 117, 260)}, tiles, closing)
