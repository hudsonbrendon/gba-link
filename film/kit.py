"""What the films of the Link sites share: materials, shapes, light, camera and rendering.
The same file is in ps1-link, sc64-link, saroo-link and gba-link; each has its own film/film.py.

CASE=black (the default) or CASE=white in the environment is the colour of the case: the site shows the
black one in light mode and the white one in dark mode. Front = -Y, up = +Z.
"""
import bpy, bmesh, json, os, random, sys
from math import pi, sin, cos, radians as rad
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[sys.argv.index("--") + 1:]
CASE = os.environ.get("CASE", "black")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.preferences.addon_enable(module="io_curve_svg")
S = bpy.context.scene
COL = S.collection
random.seed(4)


# ---------- materials ----------
def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c] + [1]


def bsdf(m): return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def mat(name, color, rough=.4, metal=0., coat=0., emit=0.):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    i = bsdf(m).inputs
    i["Base Color"].default_value = lin(color)
    i["Roughness"].default_value = rough
    i["Metallic"].default_value = metal
    i["Coat Weight"].default_value = coat
    i["Coat Roughness"].default_value = .06
    if emit:
        i["Emission Color"].default_value = lin(color)
        i["Emission Strength"].default_value = emit
    return m


# ---------- geometry ----------
def link(o, parent=None, loc=(0, 0, 0)):
    COL.objects.link(o)
    o.parent, o.location = parent, loc
    return o


def empty(name, parent=None, loc=(0, 0, 0)): return link(bpy.data.objects.new(name, None), parent, loc)


def loft(name, rings, m, parent=None, loc=(0, 0, 0)):
    """rings: [(points [(x, z)], y)], all with the same number of points"""
    n, k = len(rings[0][0]), len(rings)
    v = [(x, y, z) for pts, y in rings for x, z in pts]
    f = [(r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i) for r in range(k - 1) for i in range(n)]
    f += [tuple(range(n))[::-1], tuple(range((k - 1) * n, k * n))]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    me.shade_smooth()
    me.set_sharp_from_angle(angle=rad(35))
    me.materials.append(m)
    return link(bpy.data.objects.new(name, me), parent, loc)


def inset(pts, d):
    n, out = len(pts), []
    for i in range(n):
        t = (Vector(pts[(i + 1) % n]) - Vector(pts[i - 1])).normalized()
        out.append((pts[i][0] - t.y * d, pts[i][1] + t.x * d))
    return out


def prism(name, pts, y0, y1, bev, m, parent=None, loc=(0, 0, 0), seg=6):
    a = [pi / 2 * i / seg for i in range(seg + 1)]
    r = [(inset(pts, bev * (1 - sin(t))), y0 + bev * (1 - cos(t))) for t in a]
    r += [(inset(pts, bev * (1 - cos(t))), y1 - bev * (1 - sin(t))) for t in a]
    return loft(name, r, m, parent, loc)


def circle(r, n=96, cx=0, cz=0): return [(cx + r * cos(2 * pi * i / n), cz + r * sin(2 * pi * i / n)) for i in range(n)]


def rrect(w, h, r, k=14, cx=0, cz=0):
    p = []
    for q, (sx, sz) in enumerate([(1, 1), (-1, 1), (-1, -1), (1, -1)]):
        for i in range(k + 1):
            a = pi / 2 * (q + i / k)
            p.append((cx + sx * (w / 2 - r) + r * cos(a), cz + sz * (h / 2 - r) + r * sin(a)))
    return p


def tube(name, pts, r, m, parent, taper=None):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", r, 8, True
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for i, (q, c) in enumerate(zip(sp.points, pts)):
        q.co = (*c, 1)
        if taper: q.radius = taper(i / (len(pts) - 1))
    sp.use_smooth = True
    cu.materials.append(m)
    return link(bpy.data.objects.new(name, cu), parent)


def arc(r, a0, a1, y=0, n=60): return [(r * cos(rad(a0 + (a1 - a0) * i / n)), y, r * sin(rad(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def ball(name, r, m, parent, loc, sc=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=r)
    o = bpy.context.object
    o.name, o.parent, o.location, o.scale = name, parent, loc, sc
    o.data.shade_smooth(); o.data.materials.append(m)
    return o


def lathe(name, prof, m, parent, loc=(0, 0, 0), n=96):
    """profile [(radius, z)] turned around Z"""
    v = [(r * cos(2 * pi * i / n), r * sin(2 * pi * i / n), z) for r, z in prof for i in range(n)]
    f = [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i) for a in range(len(prof) - 1) for i in range(n)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f)
    me.shade_smooth(); me.set_sharp_from_angle(angle=rad(35)); me.materials.append(m)
    return link(bpy.data.objects.new(name, me), parent, loc)


def svg(name, m, parent, size, y, line=None):
    """an icon from film/icons, 24 x 24: strokes as round tubes (line = radius) or a filled shape"""
    before = set(bpy.data.objects)
    bpy.ops.import_curve.svg(filepath=os.path.join(HERE, "icons", name + ".svg"))
    k = size / (24 * .0254 / 72)  # the importer works at 72 dpi, in metres
    e_ = empty("ico_" + name, parent, (0, y, 0))
    new = [o for o in bpy.data.objects if o not in before and o != e_]
    for o in new:
        d = o.data
        d.transform(Matrix.Translation(o.location))
        d.resolution_u, d.bevel_resolution = 12, 4
        if line: d.dimensions, d.fill_mode, d.bevel_depth, d.use_fill_caps = "3D", "FULL", line / k, True
        else: d.dimensions, d.fill_mode, d.extrude, d.bevel_depth = "2D", "BOTH", .012 / k, .003 / k
        d.materials.clear(); d.materials.append(m)
        for c in o.users_collection: c.objects.unlink(o)
        link(o, e_)
        o.scale, o.rotation_euler = (k,) * 3, (pi / 2, 0, 0)
    bpy.context.view_layer.update()
    c = [o.matrix_basis @ Vector(b) for o in new for b in o.bound_box]
    dx, dz = ((min(v[i] for v in c) + max(v[i] for v in c)) / 2 for i in (0, 2))
    for o in new: o.location.x -= dx; o.location.z -= dz
    return e_


PLA = mat("pla", *{"black": ("1B1D20", .42), "white": ("F3F3F0", .5)}[CASE])
CORD = mat("cord", {"black": "1E2024", "white": "E9EEF2"}[CASE], .45)  # the cable matches the case
SILVER = mat("silver", "C9CCD2", .32, .9)
GLASS = mat("glass", "030406", .07, 0, 1)
CERAMIC = mat("ceramic", "F6F8FA", .26, 0, .8)
YELLOW = mat("yellow", "FFB931", .3, 0, .7)
SLATE = mat("slate", "16222D", .35, 0, .6)
HOLE = bpy.data.materials.new("hole")
HOLE.use_nodes = True
hout = next(n for n in HOLE.node_tree.nodes if n.type == "OUTPUT_MATERIAL")
HOLE.node_tree.links.new(HOLE.node_tree.nodes.new("ShaderNodeHoldout").outputs[0], hout.inputs["Surface"])


def stl(path, scale, m, parent=None):
    bpy.ops.wm.stl_import(filepath=path)
    o = bpy.context.object
    o.data.transform(Matrix.Scale(scale, 4))
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(o.data); bm.free()
    o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=rad(28))
    o.data.materials.clear(); o.data.materials.append(m)
    o.parent = parent
    return o


def slab(name, w, d, h, r, bev, m, parent=None, loc=(0, 0, 0)):
    """a box lying down: w across, d deep, h high, its underside at loc"""
    o = prism(name, rrect(w, d, r), 0, h, bev, m, parent, loc)
    o.rotation_euler.x = pi / 2
    return o


def spline(P, q=14):
    """a smooth line through the points (Catmull-Rom)"""
    P, line = [Vector(p) for p in P], []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
        line += [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in (k / q for k in range(q))]
    return line + [P[-1]]


# ---------- things that are in every film ----------
MM = 1 / 29  # the Link seen close; next to a console it shrinks to its real size


def dongle(folder, colours, lid_file="lid.stl", dx=38.7, led="2FD6A2"):
    """the printed case with the board inside, standing on its USB end and facing the camera.
    folder: the parts as they go to the printer (mm), the base dx to the left of the lid; colours: {file: material}"""
    root = empty("link")
    turn = empty("link_turn", root); turn.rotation_euler.x = pi / 2
    put = lambda o: setattr(o, "location", (0, -34.55 * MM, -5.25 * MM))
    base = empty("case_base", turn); put(base)
    lid = empty("case_lid", turn); put(lid)
    board = empty("case_board", turn); put(board)
    stl(os.path.join(folder, "base.stl"), MM, PLA, base).location.x = dx * MM
    for f, m in {lid_file: PLA, **colours}.items(): stl(os.path.join(folder, f), MM, m, lid).location.z = 8.5 * MM
    pcb, chip, gold = mat("pcb", "15181C", .45), mat("chip", "2A2D33", .5), mat("gold", "E0B45A", .3, .9)

    def box(w, d, h, x, y, z, m, r=.3, bev=.12): return slab("part", w * MM, d * MM, h * MM, r * MM, bev * MM, m, board, (x * MM, y * MM, z * MM))
    box(27.94, 57.15, 1.6, 0, 31.07, 3.2, pcb, 1)
    box(18, 25.5, .8, 0, 53.25, 4.8, pcb)
    box(16, 17.6, 2.4, 0, 50.6, 5.5, SILVER, .6, .3)
    for i in range(5): box(1 if i % 2 else 15, 4.6 if i % 2 else .6, .1, -7 + i * 3.5 if i % 2 else 0, 62.4, 5.6, gold, .02, .02)
    for x in (-5.93, 5.93): box(8.94, 7.35, 3.26, x, 5.9, 4.8, SILVER, 1.4, .5)
    for x, y, w, d in ((0, 25, 6, 6), (-6, 32, 5, 4), (6, 31, 4, 5)): box(w, d, 1.1, x, y, 4.8, chip)
    for x in (-8, 8): box(4, 4, 1.6, x, 16.6, 4.8, SILVER)
    for x in (-12.7, 12.7):
        for i in range(22): box(1.5, 1.5, .1, x, 4.6 + i * 2.54, 4.76, gold, .7, .02)
    lamp_ = mat("led", led, .4, emit=3)
    box(6, 6, 1.2, -5.15, 20.9, 4.8, lamp_)
    return root, base, lid, board


def television():
    """a tube TV, 4:3; returns it and its screen (640 x 480, unit 2/640)"""
    tv = empty("tv")
    case, dark = mat("tvcase", "2B2F36", .5), mat("tvdark", "101216", .6)
    prism("bezel", rrect(2.5, 2.06, .16), 0, .5, .05, case, tv)
    loft("back", [(rrect(2.36, 1.92, .16), .48), (rrect(2.3, 1.86, .2), .8), (rrect(1.5, 1.2, .2), 1.5), (rrect(1.4, 1.1, .2), 1.55)], case, tv)
    prism("mask", rrect(2.16, 1.66, .12, cz=.12), -.012, .02, .01, dark, tv, seg=3)
    prism("hole", rrect(2, 1.5, .09, cz=.12), -.018, -.0125, .0005, HOLE, tv, seg=1)
    for i in range(14): prism("slot", rrect(.03, .1, .014, 4, -1.02 + i * .062, -.87), -.004, .01, .002, dark, tv, seg=1)
    prism("knob", rrect(.2, .1, .05, 8, .72, -.87), -.03, .01, .01, dark, tv, seg=3)
    prism("led", circle(.022, 24, .98, -.87), -.012, .01, .004, mat("red", "FF5A5F", .4, emit=4), tv, seg=2)
    scr = empty("tv_screen", tv, (0, -.018, .12))
    return tv, scr, (640, 480, 2 / 640)


def phone():
    """returns it and its screen (300 x 600, unit .98/300)"""
    ph = empty("phone")
    prism("frame", rrect(1.1, 2.1, .17), 0, .1, .035, SILVER, ph)
    prism("front", rrect(1.07, 2.07, .155), -.006, .02, .006, GLASS, ph, seg=3)
    prism("hole", rrect(.98, 1.96, .11), -.0085, -.0066, .0003, HOLE, ph, seg=1)
    return ph, empty("phone_screen", ph, (0, -.0085, 0)), (300, 600, .98 / 300)


def pendant():
    """a hanging lamp and its on(frame, 0..1)"""
    lamp = empty("lamp")
    shade = mat("shade", "FFB931", .35, 0, .6, emit=.01)
    bulb = mat("bulb", "FFD9A0", .4, emit=.01)
    lathe("shade", [(.05, .40), (.09, .385), (.13, .33), (.2, .22), (.33, .06), (.4, -.06), (.405, -.08), (.39, -.08), (.38, -.05), (.31, .06), (.18, .21), (.1, .3), (.03, .33)], shade, lamp)
    tube("cap", [(0, 0, .37), (0, 0, .47)], .055, SILVER, lamp)
    tube("wire", [(0, 0, .45), (0, 0, 5)], .014, SLATE, lamp)
    ball("bulb", .15, bulb, lamp, (0, 0, -.02))
    bl = bpy.data.lights.new("bulb", "POINT"); bl.color, bl.shadow_soft_size = lin("FFD9A6")[:3], .16
    link(bpy.data.objects.new("bulbl", bl), lamp, (0, 0, -.24))

    def on(f, v): KV(bl, f, 1100 * v ** 1.6, "energy"); KV(bsdf(bulb).inputs["Emission Strength"], f, 30 * v); KV(bsdf(shade).inputs["Emission Strength"], f, .55 * v)
    return lamp, on


def pixels(rows, cell, h, m, parent, loc):
    """a small drawing in blocks, one per '#', facing +Z; loc is its centre, at the underside"""
    v, f, n = [], [], len(rows)
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c != "#": continue
            k, x, y = len(v), (i - len(row) / 2) * cell, (n / 2 - j - 1) * cell
            v += [(x + a * cell, y + b * cell, z) for z in (0, h) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
            f += [(k + 4, k + 5, k + 6, k + 7)] + [(k + a, k + (a + 1) % 4, k + (a + 1) % 4 + 4, k + a + 4) for a in range(4)]
    me = bpy.data.meshes.new("pixels"); me.from_pydata(v, [], f); me.materials.append(m)
    return link(bpy.data.objects.new("pixels", me), parent, loc)


def tile(icon, m, mi):
    e_ = empty("tile_" + icon)
    prism("t", rrect(.74, .74, .19), -.075, .075, .045, m, e_, seg=8)
    svg(icon, mi, e_, .42, -.083, .018)
    if icon == "wifi": ball("dot", .024, mi, e_, (0, -.083, -.128))
    return e_


# ---------- light, floor, camera ----------
def area(name, loc, size, color="FFFFFF", target=(0, 0, 0), sy=None):
    l = bpy.data.lights.new(name, "AREA")
    l.shape, l.size, l.size_y, l.color = "RECTANGLE", size, sy or size, lin(color)[:3]
    o = link(bpy.data.objects.new(name, l), None, loc)
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


key = area("key", (-2.5, -4.6, 8.4), 6)
fill = area("fill", (7, -5, 2), 4, "E4F3FF")
face = area("face", (-2.5, -9, 3), 4)
strip = area("strip", (4.5, 2.5, 5), 1.2, sy=6)
edge = area("edge", (-5.5, .5, 1.5), .8, sy=6)
rimv = area("rim_warm", (-4.5, 3.5, 2.5), 2.5, "FFB45A")
rimb = area("rim_blue", (5, 3, 1), 2, "35B4FF")
moonl = area("moonl", (-3, -5, 5), 3, "BFE0FF")
W = bpy.data.worlds.new("w"); S.world = W
W.use_nodes = True
bg = next(n for n in W.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value = lin("EDF5FA")

bpy.ops.mesh.primitive_plane_add(size=300)
floor = bpy.context.object
floor.is_shadow_catcher = True
nf = bpy.data.collections.new("no_floor")  # only the key light casts a shadow on the floor
nf.objects.link(floor)
nf.collection_objects[0].light_linking.link_state = "EXCLUDE"
for l in (fill, strip, edge, face): l.light_linking.receiver_collection = nf

cam = link(bpy.data.objects.new("cam", bpy.data.cameras.new("cam")))
S.camera = cam
cam.data.lens = 85
aim = empty("aim")
tc = cam.constraints.new("TRACK_TO")
tc.target, tc.track_axis, tc.up_axis = aim, "TRACK_NEGATIVE_Z", "UP_Y"


# ---------- animation ----------
def K(o, f, loc=None, rot=None, s=None):
    if loc is not None: o.location = loc; o.keyframe_insert("location", frame=f)
    if rot is not None: o.rotation_euler = [rad(a) for a in rot]; o.keyframe_insert("rotation_euler", frame=f)
    if s is not None: o.scale = (s,) * 3; o.keyframe_insert("scale", frame=f)


def KV(sock, f, v, attr="default_value"):
    setattr(sock, attr, v); sock.keyframe_insert(attr, frame=f)


def fly(o, *steps):
    """steps: (frame, position, rotation, scale); outside of them the object is gone"""
    K(o, steps[0][0] - 1, s=1e-6)
    for f, p, r, s in steps: K(o, f, p, r, s)


DAY = {face: 420, key: 560, fill: 170, strip: 520, edge: 260, rimv: 0, rimb: 0, moonl: 0}
DIM = {face: 0, key: 14, fill: 6, strip: 40, edge: 40, rimv: 120, rimb: 520, moonl: 60}
NIGHT = {face: 0, key: 6, fill: 6, strip: 60, edge: 60, rimv: 160, rimb: 900, moonl: 330}
if CASE == "black":  # black on a dark background needs a stronger outline
    for L in (DIM, NIGHT):
        for l in (strip, edge, rimv, rimb): L[l] *= 1.8


def lights(*steps):
    for t, L, w in steps:
        for l in DAY: KV(l.data, t, float(L[l]), "energy")
        KV(bg.inputs[1], t, w)


def shots(*steps):
    """(frame, distance, height, height of what it looks at)"""
    for f, d, h, az in steps: K(cam, f, (0, -d, h)); K(aim, f, (0, 0, az))


# ---------- render ----------
LAST, HERO = 380, 30
S.frame_start, S.frame_end = 0, LAST
R = S.render
R.engine = "CYCLES"
R.film_transparent = True
R.image_settings.file_format, R.image_settings.color_mode = "PNG", "RGBA"
R.use_persistent_data = True
S.view_settings.view_transform = "Khronos PBR Neutral"
C = S.cycles
C.use_denoising, C.denoiser = True, "OPENIMAGEDENOISE"
C.use_adaptive_sampling, C.adaptive_threshold = True, .03
C.max_bounces, C.transparent_max_bounces = 6, 6
C.caustics_reflective = C.caustics_refractive = False
C.seed = 3
try:
    pr = bpy.context.preferences.addons["cycles"].preferences
    pr.compute_device_type = "METAL"; pr.get_devices()
    for d in pr.devices: d.use = d.type == "METAL"
    C.device, C.denoising_use_gpu = "GPU", True
except TypeError: pass


def size(px, sm): R.resolution_x = R.resolution_y = px; R.resolution_percentage = 100; C.samples = sm


# ---------- the screens: real HTML goes in their place ----------
def projection(scr, w, h, u):
    """4x4 matrix (as columns, for matrix3d) that takes a screen point to the canvas, 0..1"""
    dg = bpy.context.evaluated_depsgraph_get()
    pr = cam.evaluated_get(dg).calc_matrix_camera(dg, x=1, y=1)
    m = pr @ cam.evaluated_get(dg).matrix_world.inverted() @ scr.evaluated_get(dg).matrix_world
    m = m @ Matrix(((u, 0, 0, -w * u / 2), (0, 0, -u, 0), (0, -u, 0, h * u / 2), (0, 0, 0, 1)))
    m = Matrix(((.5, 0, 0, .5), (0, -.5, 0, .5), (0, 0, 1, 0), (0, 0, 0, 1))) @ m
    k = (m @ Vector((w / 2, h / 2, 0, 1))).w
    m = [[m[r][c] / k for c in range(4)] for r in (0, 1, 3)]
    return [float(f"{m[r][c]:.5g}") for c in range(4) for r in range(3)]


def camera(path, chapters, screens, tiles):
    """chapters: what docs/site.js needs to know; screens: {name: (empty, width, height, unit, first frame, last frame)}"""
    out = {"last": LAST, "chapters": chapters, "hero": [], "screens": {k: {"w": s[1], "h": s[2], "from": s[4], "m": []} for k, s in screens.items()}}
    for f in range(LAST + 1):
        S.frame_set(f)
        for k, (scr, w, h, u, a, b) in screens.items():
            if a <= f <= b: out["screens"][k]["m"].append(projection(scr, w, h, u))
        if f == HERO:  # where each tile is, so the site can make it float
            for e_ in tiles:
                q = [world_to_camera_view(S, cam, c.matrix_world @ Vector(b)) for c in e_.children if c.type == "MESH" for b in c.bound_box]
                x0, x1, y0, y1 = min(v.x for v in q), max(v.x for v in q), min(1 - v.y for v in q), max(1 - v.y for v in q)
                out["hero"].append([round(v, 4) for v in (x0 - .008, y0 - .008, x1 - x0 + .016, y1 - y0 + .016)])
    json.dump(out, open(path, "w"), separators=(",", ":"))


def run(chapters, screens, tiles, closing):
    """closing(): sets the last scene, the hero at night"""
    if ARGS[0] == "frames":
        out = ARGS[2]
        size(int(ARGS[3]) if len(ARGS) > 3 else 1280, int(ARGS[4]) if len(ARGS) > 4 else 64)
        for p in ARGS[1].split(","):
            lo, _, hi = p.partition("-")
            for f in range(int(lo), int(hi or lo) + 1):
                R.filepath = os.path.join(os.path.abspath(out), f"{f:04d}.png")
                if os.path.exists(R.filepath): continue
                S.frame_set(f)
                bpy.ops.render.render(write_still=True)
    elif ARGS[0] == "hero":  # the site makes the tiles float: they come apart from the rest, which keeps their shadow
        size(int(ARGS[2]) if len(ARGS) > 2 else 1280, int(ARGS[3]) if len(ARGS) > 3 else 64)
        S.frame_set(HERO)
        floating = {o for e_ in tiles for o in e_.children_recursive}
        for name in ("base", "tiles"):
            for o in S.objects: o.visible_camera = (o in floating) == (name == "tiles")
            if name == "tiles": floor.hide_render = True
            R.filepath = os.path.join(os.path.abspath(ARGS[1]), name + ".png")
            bpy.ops.render.render(write_still=True)
    elif ARGS[0] == "closing":
        size(int(ARGS[2]) if len(ARGS) > 2 else 1280, 96)
        S.frame_set(HERO)
        for l, e in NIGHT.items(): l.data.animation_data_clear(); l.data.energy = e
        W.node_tree.animation_data_clear(); bg.inputs[1].default_value = .02
        closing()
        R.filepath = os.path.abspath(ARGS[1])
        bpy.ops.render.render(write_still=True)
    elif ARGS[0] == "camera": size(1000, 1); camera(ARGS[1], chapters, screens, tiles)
    elif ARGS[0] == "save": bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(ARGS[1]))
