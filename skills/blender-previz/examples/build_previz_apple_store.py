# Apple Store dilemma previz for Higgsfield (MAGI-2 video reference)
# Run inside Blender through the Blender MCP:
#   ns = {}; exec(compile(open(path, encoding="utf-8").read(), path, "exec"), ns); result = ns["result"]
# Builds its own scene "AppleStore_Previz": the glass cube on the Fifth Avenue plaza (shot 1) and the
# store below it (shots 2-7), jointed dummies with a procedural walk, hand IK and head look-at,
# seven cameras bound to timeline markers, 720 frames at 24 fps, 1:1.
# Set DEFER_BAKE = True in the namespace to build first and call bake_all(i0, i1) / finish() in steps.
import bpy, bmesh, math, random
from math import sin, cos, pi, radians, atan2, hypot, acos
from mathutils import Vector, Matrix

FPS = 24
NF = 720
SCENE_NAME = "AppleStore_Previz"
PX = "AS_"
random.seed(18)
Z = Vector((0, 0, 1))
DEFER = bool(globals().get("DEFER_BAKE", False))
INT_AT = Vector((600.0, 0.0, 0.0))            # the store interior is built far from the plaza
T2, T3, T4, T5, T6, T7 = 4.5, 8.5, 13.5, 17.5, 21.0, 24.5      # cut points, seconds

# Options a camera plan may put in the namespace before the build. The defaults give cuts A and B.
#   STAIR_SPEC = dict(y=, phase=, n=, rise=, step=, glass=)   the spiral staircase in the store: where its axis
#       is, the angle of the bottom tread, how many treads, their rise and turn, and whether a glass tube wraps it
#   OPEN_STAIRWELL = True   cut a real round well through the plaza inside the cube and build the same staircase
#       down it to a floor at store level, so a camera can follow the hero down before the cut to the store set
ST = dict(y=-1.2, phase=0.6, n=17, rise=0.32, step=0.40, glass=True)
ST.update(globals().get("STAIR_SPEC") or {})
OPEN_WELL = bool(globals().get("OPEN_STAIRWELL", False))
WELL_C = (0.0, 0.6)                 # the stair axis inside the cube
WELL_R = 2.9                        # radius of the well
WELL_DROP = 6.5                     # the plaza is this far above the store floor (the store is 5.6 m high)

# ------------------------------------------------------------------ scene
scn = bpy.data.scenes.get(SCENE_NAME)
if scn is None:
    scn = bpy.data.scenes.new(SCENE_NAME)
else:
    for o in list(scn.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(scn.timeline_markers):
        scn.timeline_markers.remove(m)
    for c in list(scn.collection.children):
        scn.collection.children.unlink(c)
for _ in range(3):
    for coll in (bpy.data.objects, bpy.data.collections, bpy.data.meshes, bpy.data.curves, bpy.data.materials,
                 bpy.data.cameras, bpy.data.lights, bpy.data.actions, bpy.data.worlds):
        for d in list(coll):
            if d.name.startswith(PX) and d.users == 0:
                coll.remove(d)

for w in bpy.context.window_manager.windows:
    w.scene = scn


def mkcoll(name):
    c = bpy.data.collections.new(PX + name)
    scn.collection.children.link(c)
    return c


C_EXT, C_INT, C_PROPS, C_PEOPLE, C_CAM = (mkcoll("Plaza"), mkcoll("Store"), mkcoll("Props"), mkcoll("People"),
                                          mkcoll("Cameras"))

scn.render.engine = 'BLENDER_EEVEE'
scn.render.resolution_x = 1080
scn.render.resolution_y = 1080
scn.render.resolution_percentage = 100
scn.render.fps = FPS
scn.frame_start = 1
scn.frame_end = NF
try:
    scn.eevee.taa_render_samples = 16
    scn.view_settings.view_transform = 'Standard'
    scn.view_settings.look = 'None'
except Exception:
    pass


# ------------------------------------------------------------------ materials
def _bsdf(m):
    m.use_nodes = True
    nt = m.node_tree
    b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b is None:
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        b = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(b.outputs[0], out.inputs[0])
    return nt, b


def paint_mat(name, emit=0.0, alpha=1.0, rough=0.85):
    """Colour comes from the per-face 'shade' attribute."""
    m = bpy.data.materials.new(PX + name)
    nt, b = _bsdf(m)
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "shade"
    nt.links.new(at.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    if emit > 0:                                          # light box: the colour as it is, whatever the lighting
        nt.links.remove(b.inputs["Base Color"].links[0])
        b.inputs["Base Color"].default_value = (0, 0, 0, 1)
        nt.links.new(at.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        for attr, val in (("surface_render_method", 'BLENDED'), ("blend_method", 'BLEND')):
            try:
                setattr(m, attr, val)
            except Exception:
                pass
    return m


def flat_mat(name, col, emit=0.0):
    m = bpy.data.materials.new(PX + name)
    nt, b = _bsdf(m)
    b.inputs["Base Color"].default_value = (col[0], col[1], col[2], 1)
    b.inputs["Roughness"].default_value = 0.8
    if emit > 0:
        b.inputs["Emission Color"].default_value = (col[0], col[1], col[2], 1)
        b.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = (col[0], col[1], col[2], 1)
    return m


M_PAINT = paint_mat("Paint")
M_GLOW = paint_mat("Glow", emit=1.0)
M_GLASS = paint_mat("Glass", alpha=0.20, rough=0.1)
M_INK = flat_mat("Ink", (0.02, 0.02, 0.02))
M_RED = flat_mat("RedInk", (0.85, 0.04, 0.04), 0.5)
M_WHITE = flat_mat("WhiteInk", (1.0, 1.0, 1.0), 0.9)
M_GREY = flat_mat("GreyInk", (0.35, 0.35, 0.37))


class PB:
    """Painted bmesh: every primitive takes a colour, stored in the 'shade' colour attribute."""

    def __init__(self, mat=None):
        self.bm = bmesh.new()
        self.L = self.bm.loops.layers.float_color.new("shade")
        self.mat = mat or M_PAINT

    def _paint(self, verts, col):
        c = (col[0], col[1], col[2], 1.0)
        L = self.L
        for v in verts:
            for f in v.link_faces:
                for l in f.loops:
                    l[L] = c

    def box(self, x0, x1, y0, y1, z0, z1, col):
        M = Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)) @ \
            Matrix.Diagonal((max(abs(x1 - x0), 1e-4), max(abs(y1 - y0), 1e-4), max(abs(z1 - z0), 1e-4), 1.0))
        self._paint(bmesh.ops.create_cube(self.bm, size=1.0, matrix=M)['verts'], col)

    def cbox(self, c, s, col, M=None):
        m = Matrix.Translation(Vector(c)) @ Matrix.Diagonal((s[0], s[1], s[2], 1.0))
        if M is not None:
            m = M @ m
        self._paint(bmesh.ops.create_cube(self.bm, size=1.0, matrix=m)['verts'], col)

    def limb(self, p0, p1, r, col, seg=8, r2=None):
        p0 = Vector(p0)
        p1 = Vector(p1)
        d = p1 - p0
        M = Matrix.Translation((p0 + p1) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        ret = bmesh.ops.create_cone(self.bm, cap_ends=True, segments=seg, radius1=r,
                                    radius2=(r if r2 is None else r2), depth=d.length, matrix=M)
        self._paint(ret['verts'], col)

    def ell(self, c, s, col, u=12, v=8):
        M = Matrix.Translation(Vector(c)) @ Matrix.Diagonal((s[0], s[1], s[2], 1.0))
        self._paint(bmesh.ops.create_uvsphere(self.bm, u_segments=u, v_segments=v, radius=1.0, matrix=M)['verts'], col)

    def poly(self, pts, col):
        f = self.bm.faces.new([self.bm.verts.new(p) for p in pts])
        c = (col[0], col[1], col[2], 1.0)
        for l in f.loops:
            l[self.L] = c

    def frustum(self, z0, s0, z1, s1, col):
        cs = ((-1, -1), (1, -1), (1, 1), (-1, 1))
        a = [self.bm.verts.new((sx * s0[0] / 2, sy * s0[1] / 2, z0)) for sx, sy in cs]
        b = [self.bm.verts.new((sx * s1[0] / 2, sy * s1[1] / 2, z1)) for sx, sy in cs]
        fs = [self.bm.faces.new(a[::-1]), self.bm.faces.new(b)]
        for i in range(4):
            fs.append(self.bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i])))
        c = (col[0], col[1], col[2], 1.0)
        for f in fs:
            for l in f.loops:
                l[self.L] = c
        bmesh.ops.recalc_face_normals(self.bm, faces=fs)

    def mesh(self, name):
        me = bpy.data.meshes.new(PX + name)
        self.bm.to_mesh(me)
        self.bm.free()
        me.materials.append(self.mat)
        return me

    def obj(self, name, coll, parent=None, shadow=True):
        ob = bpy.data.objects.new(PX + name, self.mesh(name))
        coll.objects.link(ob)
        if parent is not None:
            ob.parent = parent
        if not shadow:
            ob.visible_shadow = False
        return ob


def tone(c, k):
    return (c[0] * k, c[1] * k, c[2] * k)


def empty(name, coll, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(PX + name, None)
    e.empty_display_size = 0.3
    coll.objects.link(e)
    e.location = loc
    if parent is not None:
        e.parent = parent
    return e


# ------------------------------------------------------------------ text
def _font(*names):
    for n in names:
        try:
            return bpy.data.fonts.load("C:\\Windows\\Fonts\\" + n, check_existing=True)
        except Exception:
            continue
    return None


F_BOLD = _font("arialbd.ttf", "seguisb.ttf")
F_HAND = _font("segoepr.ttf", "Inkfree.ttf")
TEXTS = []


def text(name, body, width, max_h, loc, rot, mat, coll, parent, font=None, basis=None):
    """A text object scaled to fit `width` (and `max_h`). rot is an XYZ euler; basis overrides loc/rot."""
    cu = bpy.data.curves.new(PX + "T_" + name, 'FONT')
    cu.body = body
    cu.size = 1.0
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    f = font or F_BOLD
    if f is not None:
        cu.font = f
    cu.materials.append(mat)
    ob = bpy.data.objects.new(PX + "T_" + name, cu)
    ob.visible_shadow = False
    coll.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    if basis is not None:
        ob.matrix_basis = basis
    else:
        ob.location = loc
        ob.rotation_euler = rot
    TEXTS.append((ob, width, max_h))
    return ob


def fit_texts():
    bpy.context.view_layer.update()
    for ob, width, max_h in TEXTS:
        d = ob.dimensions
        k = width / max(d.x, 1e-6)
        if max_h and d.y * k > max_h:
            k = max_h / d.y
        ob.data.size = k
    TEXTS.clear()
    bpy.context.view_layer.update()


R90 = radians(90)
FACE_S = (R90, 0, 0)             # readable from the south (viewer looks north)
FACE_N = (R90, 0, radians(180))  # readable from the north
FACE_W = (R90, 0, -R90)          # readable from the west (viewer looks east)
FACE_E = (R90, 0, R90)
FACE_UP = (0, 0, 0)              # lying flat, top of the text to the north


def wrapped_text(name, body, size, font, r, z0, phi_c, mat, coll, parent):
    """Text bent around a vertical cylinder of radius r, centred on azimuth phi_c (from +Y towards +X)."""
    cu = bpy.data.curves.new(PX + "tmp", 'FONT')
    cu.body = body
    cu.size = size
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    if font is not None:
        cu.font = font
    tmp = bpy.data.objects.new(PX + "tmp", cu)
    scn.collection.objects.link(tmp)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp, do_unlink=True)
    bpy.data.curves.remove(cu)
    for v in me.vertices:
        a = phi_c - v.co.x / r
        v.co = Vector((r * sin(a), r * cos(a), z0 + v.co.y))
    me.name = PX + name
    me.materials.clear()
    me.materials.append(mat)
    ob = bpy.data.objects.new(PX + name, me)
    ob.visible_shadow = False
    coll.objects.link(ob)
    ob.parent = parent
    return ob


# ------------------------------------------------------------------ world + sun
wld = bpy.data.worlds.new(PX + "World")
wld.use_nodes = True
wnt = wld.node_tree
wnt.nodes.clear()
w_out = wnt.nodes.new("ShaderNodeOutputWorld")
w_bg = wnt.nodes.new("ShaderNodeBackground")
w_tc = wnt.nodes.new("ShaderNodeTexCoord")
w_sep = wnt.nodes.new("ShaderNodeSeparateXYZ")
w_ramp = wnt.nodes.new("ShaderNodeValToRGB")
wnt.links.new(w_tc.outputs["Generated"], w_sep.inputs[0])
wnt.links.new(w_sep.outputs[2], w_ramp.inputs[0])
w_ramp.color_ramp.elements[0].position = 0.0
w_ramp.color_ramp.elements[0].color = (0.86, 0.87, 0.90, 1)
w_ramp.color_ramp.elements[1].position = 0.6
w_ramp.color_ramp.elements[1].color = (0.36, 0.54, 0.86, 1)
wnt.links.new(w_ramp.outputs[0], w_bg.inputs[0])
w_bg.inputs[1].default_value = 0.70
wnt.links.new(w_bg.outputs[0], w_out.inputs[0])
scn.world = wld

sun_d = bpy.data.lights.new(PX + "Sun", 'SUN')
sun_d.energy = 2.2
sun_d.angle = radians(2.0)
sun = bpy.data.objects.new(PX + "Sun", sun_d)
C_EXT.objects.link(sun)
L_dir = Vector((0.33, 0.46, -0.82)).normalized()      # plaza: high sun from the south-west
L_int = Vector((0.08, -0.12, -0.99)).normalized()     # store: light from straight above, shadows under the feet
sun.rotation_mode = 'QUATERNION'
SUN_Q = ((-L_dir).to_track_quat('Z', 'Y'), (-L_int).to_track_quat('Z', 'Y'))
sun.rotation_quaternion = SUN_Q[0]
sun.location = (0, 0, 80)

EXT_ROOT = empty("Plaza_Root", C_EXT)
INT_ROOT = empty("Store_Root", C_INT, INT_AT)

# ================================================================== EXTERIOR: Fifth Avenue plaza and the glass cube
EXT = PB()
EXG = PB(M_GLASS)
EXL = PB(M_GLOW)
ASPH = (0.21, 0.21, 0.23)
GRAN = (0.62, 0.61, 0.59)
SIDEW = (0.58, 0.57, 0.55)
LIME = [(0.80, 0.76, 0.68), (0.74, 0.70, 0.63), (0.84, 0.80, 0.73), (0.68, 0.62, 0.55)]
GLASSB = [(0.36, 0.46, 0.56), (0.30, 0.38, 0.48), (0.44, 0.54, 0.62)]
WIN = (0.13, 0.16, 0.21)

WH = 3.1                                                 # half the side of the square cut out around the well
wx0, wx1, wy0, wy1 = WELL_C[0] - WH, WELL_C[0] + WH, WELL_C[1] - WH, WELL_C[1] + WH
GP = PB() if OPEN_WELL else EXT                          # the ground: its own object when the well is open,
if OPEN_WELL:                                            # in four pieces around the well, casting no shadow into it
    for (ax0, ax1, ay0, ay1) in ((-280, 280, -220, wy0), (-280, 280, wy1, 320), (-280, wx0, wy0, wy1), (wx1, 280, wy0, wy1)):
        GP.poly([(ax0, ay0, 0), (ax1, ay0, 0), (ax1, ay1, 0), (ax0, ay1, 0)], ASPH)
    for (ax0, ax1, ay0, ay1) in ((-36, 36, -20, wy0), (-36, 36, wy1, 24), (-36, wx0, wy0, wy1), (wx1, 36, wy0, wy1)):
        GP.box(ax0, ax1, ay0, ay1, 0, 0.15, GRAN)
else:
    EXT.poly([(-280, -220, 0), (280, -220, 0), (280, 320, 0), (-280, 320, 0)], ASPH)
    EXT.box(-36, 36, -20, 24, 0, 0.15, GRAN)             # plaza and its pavement on the avenue
EXT.box(-36, 36, -20.3, -20, 0, 0.17, tone(SIDEW, 0.8))  # kerb


def _joint(x0, x1, y0, y1):                              # a paving joint, split where it would cross the well
    c = tone(GRAN, 0.86)
    if OPEN_WELL and x0 < wx1 and x1 > wx0 and y0 < wy1 and y1 > wy0:
        if x1 - x0 > y1 - y0:
            EXT.box(x0, wx0, y0, y1, 0.15, 0.155, c)
            EXT.box(wx1, x1, y0, y1, 0.15, 0.155, c)
        else:
            EXT.box(x0, x1, y0, wy0, 0.15, 0.155, c)
            EXT.box(x0, x1, wy1, y1, 0.15, 0.155, c)
    else:
        EXT.box(x0, x1, y0, y1, 0.15, 0.155, c)


for gx in range(-36, 37, 6):                             # paving joints
    _joint(gx - 0.03, gx + 0.03, -20, 24)
for gy in range(-20, 25, 6):
    _joint(-36, 36, gy - 0.03, gy + 0.03)
EXT.box(-280, 280, -44, -36, 0, 0.15, SIDEW)             # far pavement of the avenue
for y in (-23.6, -26.8, -30.0, -33.2):                   # lane dashes
    x = -276.0
    while x < 276:
        EXT.box(x, x + 3.0, y - 0.07, y + 0.07, 0.0, 0.012, (0.85, 0.85, 0.82))
        x += 9.0
for x0 in (-49.5, 36.5):                                  # zebra crossings at the two corners
    for k in range(9):
        EXT.box(x0 + k * 1.45, x0 + k * 1.45 + 0.75, -35.6, -20.6, 0.0, 0.012, (0.85, 0.85, 0.82))


def tower(x0, x1, y0, y1, h, col, sides=('S',), glass=False):
    EXT.box(x0, x1, y0, y1, 0, h, col)
    step = 3.6
    n = int((h - 5) / step)
    for s in sides:
        for k in range(n):
            z = 5.0 + k * step
            c = tone(col, 1.25) if glass else WIN
            zt = z + (0.12 if glass else 1.9)
            if s == 'S':
                EXT.box(x0 + 0.6, x1 - 0.6, y0 - 0.06, y0, z, zt, c)
            elif s == 'N':
                EXT.box(x0 + 0.6, x1 - 0.6, y1, y1 + 0.06, z, zt, c)
            elif s == 'E':
                EXT.box(x1, x1 + 0.06, y0 + 0.6, y1 - 0.6, z, zt, c)
            else:
                EXT.box(x0 - 0.06, x0, y0 + 0.6, y1 - 0.6, z, zt, c)
        if not glass:                                     # shop fronts at street level
            if s == 'S':
                EXT.box(x0 + 1, x1 - 1, y0 - 0.08, y0, 0.3, 3.8, WIN)
            elif s == 'E':
                EXT.box(x1, x1 + 0.08, y0 + 1, y1 - 1, 0.3, 3.8, WIN)
            elif s == 'W':
                EXT.box(x0 - 0.08, x0, y0 + 1, y1 - 1, 0.3, 3.8, WIN)


# the white marble tower behind the cube: vertical piers and dark window strips
EXT.box(-31, 31, 27, 66, 0, 215, (0.90, 0.89, 0.86))
k = 0
x = -30.2
while x < 29.5:
    EXT.box(x + 0.75, x + 1.95, 26.92, 27.0, 10.0, 213.0, (0.17, 0.20, 0.25))
    x += 2.42
EXT.box(-31, 31, 24.5, 27, 0, 9.5, (0.20, 0.24, 0.29))   # glass podium
x = -31.0
while x < 31.1:
    EXT.box(x - 0.3, x + 0.3, 24.3, 24.6, 0, 9.5, (0.90, 0.89, 0.86))
    x += 6.2
EXT.box(-31.5, 31.5, 24.2, 27.2, 9.5, 10.6, (0.90, 0.89, 0.86))

# street walls left and right of the plaza, and the cross streets
tower(-80, -50, -20, 30, 96, LIME[0], ('S', 'E'))
tower(-112, -80, -20, 28, 58, LIME[1], ('S',))
tower(-150, -112, -20, 28, 132, GLASSB[0], ('S',), glass=True)
tower(-200, -150, -20, 28, 74, LIME[2], ('S',))
tower(-260, -200, -20, 28, 110, LIME[3], ('S',))
tower(50, 82, -20, 30, 128, GLASSB[1], ('S', 'W'), glass=True)
tower(82, 116, -20, 28, 70, LIME[2], ('S',))
tower(116, 158, -20, 28, 150, LIME[0], ('S',))
tower(158, 210, -20, 28, 88, GLASSB[2], ('S',), glass=True)
tower(210, 262, -20, 28, 120, LIME[1], ('S',))
tower(-76, -50, 36, 80, 150, GLASSB[2], ('S', 'E'), glass=True)
tower(50, 78, 36, 80, 182, LIME[3], ('S', 'W'))
for gx in range(-9, 10):                                  # the city beyond
    for gy in range(0, 7):
        cx = gx * 30 + random.uniform(-5, 5)
        cy = 96 + gy * 34 + random.uniform(-6, 6)
        w_, d_ = random.uniform(18, 26), random.uniform(18, 26)
        h_ = random.choice((60, 90, 120, 150, 190, 240, 280))
        col = random.choice(LIME + GLASSB)
        EXT.box(cx - w_ / 2, cx + w_ / 2, cy - d_ / 2, cy + d_ / 2, 0, h_, tone(col, random.uniform(0.85, 1.0)))


def tree(P, x, y, h=7.0, r=2.4, planter=True):
    if planter:
        P.box(x - 1.1, x + 1.1, y - 1.1, y + 1.1, 0.15, 0.6, (0.62, 0.61, 0.58))
    P.limb((x, y, 0.15), (x, y, h * 0.6), 0.14, (0.30, 0.22, 0.15), 8)
    P.ell((x, y, h * 0.78), (r, r, r * 0.8), (0.24, 0.44, 0.22), 10, 6)
    P.ell((x + r * 0.4, y - r * 0.2, h * 0.9), (r * 0.6, r * 0.6, r * 0.5), (0.28, 0.50, 0.25), 8, 5)


for sx in (-1, 1):
    for ty in (-14, -5, 4, 13):
        tree(EXT, sx * 29.0, ty)
    for ty in (-12.5, -3.5):
        EXT.box(sx * 13.0 - 3.2, sx * 13.0 + 3.2, ty - 0.35, ty + 0.35, 0.15, 0.62, (0.66, 0.65, 0.62))   # stone benches
for lx in (-33, -11, 11, 33):                             # street lamps
    if OPEN_WELL:                                         # chunky, so they read as lamps: post, arm, round lantern
        EXT.limb((lx, -19.3, 0.15), (lx, -19.3, 8.0), 0.17, (0.20, 0.22, 0.22), 10)
        EXT.limb((lx, -19.3, 8.0), (lx, -21.4, 8.25), 0.11, (0.20, 0.22, 0.22), 8)
        EXT.ell((lx, -21.5, 8.0), (0.50, 0.50, 0.36), (0.96, 0.93, 0.78), 12, 8)
    else:
        EXT.limb((lx, -19.3, 0.15), (lx, -19.3, 8.0), 0.09, (0.20, 0.22, 0.22), 8)
        EXT.box(lx - 0.1, lx + 0.1, -21.6, -19.3, 7.9, 8.05, (0.20, 0.22, 0.22))
        EXT.box(lx - 0.25, lx + 0.25, -22.0, -21.3, 7.75, 7.9, (0.92, 0.90, 0.75))
for tx in (-37.5, 37.5):                                  # traffic lights
    EXT.limb((tx, -20.8, 0.15), (tx, -20.8, 5.6), 0.08, (0.85, 0.72, 0.10), 8)
    EXT.box(tx - 0.2, tx + 0.2, -21.1, -20.7, 4.4, 5.6, (0.85, 0.72, 0.10))
    EXT.box(tx - 0.1, tx + 0.1, -21.15, -21.1, 5.15, 5.4, (0.9, 0.1, 0.1))

# the glass cube: 10 m, three tall panes a side, the glowing logo hanging inside, the round stairwell
CB, CZ0, CZ1 = 5.0, 0.15, 10.15
GL = (0.74, 0.88, 0.96)
FR = (0.93, 0.94, 0.95)
EXG.box(-CB, CB, -CB - 0.03, -CB + 0.03, CZ0, CZ1, GL)
EXG.box(-CB, CB, CB - 0.03, CB + 0.03, CZ0, CZ1, GL)
EXG.box(-CB - 0.03, -CB + 0.03, -CB, CB, CZ0, CZ1, GL)
EXG.box(CB - 0.03, CB + 0.03, -CB, CB, CZ0, CZ1, GL)
EXG.box(-CB, CB, -CB, CB, CZ1 - 0.03, CZ1 + 0.03, GL)
for a in (-CB, -CB / 3, CB / 3, CB):                      # glass fins and edges
    for b in (-CB, CB):
        EXT.box(a - 0.04, a + 0.04, b - 0.05, b + 0.05, CZ0, CZ1, FR)
        EXT.box(b - 0.05, b + 0.05, a - 0.04, a + 0.04, CZ0, CZ1, FR)
    EXT.box(a - 0.04, a + 0.04, -CB, CB, CZ1 - 0.05, CZ1 + 0.05, FR)
for b in (-CB, CB):
    EXT.box(-CB, CB, b - 0.05, b + 0.05, CZ1 - 0.06, CZ1 + 0.06, FR)
    EXT.box(b - 0.05, b + 0.05, -CB, CB, CZ1 - 0.06, CZ1 + 0.06, FR)
EXT.box(-1.25, -1.17, -CB - 0.07, -CB + 0.07, CZ0, 3.0, (0.75, 0.77, 0.79))      # the door in the middle pane
EXT.box(1.17, 1.25, -CB - 0.07, -CB + 0.07, CZ0, 3.0, (0.75, 0.77, 0.79))
EXT.box(-1.25, 1.25, -CB - 0.07, -CB + 0.07, 2.94, 3.02, (0.75, 0.77, 0.79))
EXG.limb((0, 0.6, 0.16), (0, 0.6, 1.25), 2.95, GL, 28)                           # glass balustrade
if OPEN_WELL:
    # a real well: a stone collar from the round rim out to the square cut, a dark wall through the slab, the
    # store's own staircase continued up to plaza level, the glass core, and a pale floor at store level
    NSEG = 32
    DK = (0.20, 0.20, 0.22)
    z_ceil = 5.6 - WELL_DROP                                                     # the store ceiling, seen from here
    for i in range(NSEG):
        a0, a1 = 2 * pi * i / NSEG, 2 * pi * (i + 1) / NSEG
        u0, u1 = (cos(a0), sin(a0)), (cos(a1), sin(a1))
        r0 = (WELL_C[0] + WELL_R * u0[0], WELL_C[1] + WELL_R * u0[1])
        r1 = (WELL_C[0] + WELL_R * u1[0], WELL_C[1] + WELL_R * u1[1])
        k0, k1 = (WH + 0.02) / max(abs(u0[0]), abs(u0[1])), (WH + 0.02) / max(abs(u1[0]), abs(u1[1]))
        q0 = (WELL_C[0] + k0 * u0[0], WELL_C[1] + k0 * u0[1])
        q1 = (WELL_C[0] + k1 * u1[0], WELL_C[1] + k1 * u1[1])
        GP.poly([(r0[0], r0[1], 0.15), (r1[0], r1[1], 0.15), (q1[0], q1[1], 0.15), (q0[0], q0[1], 0.15)], GRAN)
        GP.poly([(r0[0], r0[1], 0.15), (r1[0], r1[1], 0.15), (r1[0], r1[1], z_ceil), (r0[0], r0[1], z_ceil)], DK)
    # the store floor seen down the well: emissive, so it is as bright as the real one in the store set, with
    # the same joints in the same places relative to the stair
    FL_ = (0.66, 0.74, 0.82)
    EXL.box(-11, 11, -8, 12, -WELL_DROP - 0.1, -WELL_DROP, FL_)
    dy_ = WELL_C[1] - ST['y']
    for gx in range(-10, 11, 2):
        EXL.box(gx - 0.012, gx + 0.012, -8, 12, -WELL_DROP, -WELL_DROP + 0.004, tone(FL_, 0.90))
    for gy in range(-4, 13, 2):
        if -8 < gy + dy_ < 12:
            EXL.box(-11, 11, gy + dy_ - 0.012, gy + dy_ + 0.012, -WELL_DROP, -WELL_DROP + 0.004, tone(FL_, 0.90))
    EXG.limb((0, 0.6, -WELL_DROP), (0, 0.6, 3.4), 0.9, tone(GL, 0.9), 20)        # the glass core of the stair
    k_top = int(round((WELL_DROP - 0.3) / ST['rise']))                           # the tread that meets the plaza
    for kk in range(k_top + 1):
        EXT.cbox((1.62, 0, 0), (1.4, 0.46, 0.06), (0.86, 0.88, 0.90),
                 M=Matrix.Translation((0, 0.6, 0.3 + kk * ST['rise'] - WELL_DROP)) @
                 Matrix.Rotation(kk * ST['step'] + ST['phase'], 4, 'Z'))
else:
    EXT.limb((0, 0.6, 0.155), (0, 0.6, 0.165), 2.9, (0.10, 0.10, 0.12), 28)      # the stairwell opening
    EXG.limb((0, 0.6, 0.16), (0, 0.6, 3.4), 1.05, tone(GL, 0.9), 20)             # glass lift
    for kk in range(9):                                                          # the top of the spiral stair
        ang = kk * 0.42
        EXT.cbox((1.95, 0, 0), (1.5, 0.5, 0.05), (0.88, 0.90, 0.92),
                 M=Matrix.Translation((0, 0.6, 0.16 - kk * 0.02)) @ Matrix.Rotation(ang, 4, 'Z'))
EXL.ell((-0.30, 0, 6.75), (0.62, 0.07, 0.74), (1, 1, 1), 16, 10)                 # the glowing white logo
EXL.ell((0.30, 0, 6.75), (0.62, 0.07, 0.74), (1, 1, 1), 16, 10)
EXL.cbox((0, 0, 0), (0.16, 0.06, 0.42), (1, 1, 1), M=Matrix.Translation((0.16, 0, 7.72)) @ Matrix.Rotation(radians(-32), 4, 'Y'))
EXT.limb((0, 0, 7.9), (0, 0, CZ1), 0.012, (0.8, 0.8, 0.8), 6)

EXT.obj("Plaza_Blockout", C_EXT, EXT_ROOT)
if OPEN_WELL:
    GP.obj("Plaza_Ground", C_EXT, EXT_ROOT, shadow=False)
EXL.obj("Cube_Logo", C_EXT, EXT_ROOT, shadow=False)
EXG.obj("Cube_Glass", C_EXT, EXT_ROOT, shadow=False)


# vehicles on the avenue (local +X forward)
def vehicle(name, body, L=4.7, W=1.85, taxi=False, bus=False):
    v = PB()
    if bus:
        v.box(-L / 2, L / 2, -W / 2, W / 2, 0.35, 3.1, body)
        v.box(-L / 2 + 0.3, L / 2 - 0.3, -W / 2 - 0.02, W / 2 + 0.02, 1.5, 2.6, (0.10, 0.13, 0.17))
        v.box(L / 2 - 0.02, L / 2 + 0.02, -W / 2 + 0.2, W / 2 - 0.2, 1.3, 2.7, (0.10, 0.13, 0.17))
    else:
        v.box(-L / 2, L / 2, -W / 2, W / 2, 0.30, 0.98, body)
        v.box(-L / 2 + 0.9, L / 2 - 1.2, -W / 2 + 0.08, W / 2 - 0.08, 0.98, 1.48, (0.10, 0.12, 0.15))
        v.box(-L / 2 + 1.0, L / 2 - 1.3, -W / 2 + 0.14, W / 2 - 0.14, 1.48, 1.52, body)
        if taxi:
            v.box(-0.35, 0.05, -0.28, 0.28, 1.52, 1.68, (0.98, 0.95, 0.80))
    for wx in (-L / 2 + 0.9, L / 2 - 0.9):
        for wy in (-W / 2 - 0.02, W / 2 - 0.2):
            v.limb((wx, wy, 0.34), (wx, wy + 0.22, 0.34), 0.34 if not bus else 0.48, (0.05, 0.05, 0.05), 12)
    ob = v.obj(name, C_PROPS, EXT_ROOT)
    return ob


TAXI = (0.96, 0.76, 0.06)
VEHICLES = [(vehicle("Taxi_1", TAXI, taxi=True), -22.0, -9.0, 8.0),
            (vehicle("Taxi_2", TAXI, taxi=True), -25.4, -21.0, 10.0),
            (vehicle("Taxi_3", TAXI, taxi=True), -22.0, -31.0, 8.0),
            (vehicle("Car_Black", (0.06, 0.06, 0.07), L=5.0, W=1.95), -25.4, 4.0, 10.0),
            (vehicle("Taxi_4", TAXI, taxi=True), -28.6, -4.0, 9.0),
            (vehicle("Bus", (0.90, 0.91, 0.93), L=12.0, W=2.55, bus=True), -28.6, -30.0, 9.0),
            (vehicle("Car_Silver", (0.62, 0.64, 0.67)), -25.4, -40.0, 10.0),
            (vehicle("Taxi_5", TAXI, taxi=True), -22.0, -52.0, 8.0)]

# ================================================================== INTERIOR: the store under the plaza
INT = PB()                 # shell: floor, walls, ceiling (casts no shadow, so the sun reads as store light)
INP = PB()                 # furniture
ING = PB(M_GLOW)           # light boxes, skylights, screens
INGL = PB(M_GLASS)
FLOOR = (0.68, 0.68, 0.67)
WALL = (0.84, 0.82, 0.78)
OAK = (0.74, 0.58, 0.38)
ORANGE = (0.93, 0.47, 0.13)        # iPhone 18 Pro colour code
BLUE = (0.22, 0.46, 0.86)          # iPhone Duo colour code
PURPLE = (0.33, 0.26, 0.42)        # his own iPhone 14 Pro
SCREEN = (0.82, 0.90, 0.97)
RX0, RX1, RY0, RY1, RH = -11.0, 11.0, -4.0, 30.0, 5.6

INT.box(RX0, RX1, -12, RY1, -0.2, 0.0, FLOOR)
for gx in range(-10, 11, 2):
    INT.box(gx - 0.012, gx + 0.012, -4, RY1, 0.0, 0.004, tone(FLOOR, 0.90))
for gy in range(-4, 31, 2):
    INT.box(RX0, RX1, gy - 0.012, gy + 0.012, 0.0, 0.004, tone(FLOOR, 0.90))
INT.box(RX0 - 0.3, RX0, -12, RY1, 0, RH, WALL)
INT.box(RX1, RX1 + 0.3, -12, RY1, 0, RH, WALL)
INT.box(RX0 - 0.3, RX1 + 0.3, RY1, RY1 + 0.3, 0, RH, WALL)
INT.box(RX0, -3.6, RY0 - 0.3, RY0, 0, RH, WALL)
INT.box(3.6, RX1, RY0 - 0.3, RY0, 0, RH, WALL)
INT.box(-3.6, 3.6, RY0 - 0.3, RY0, 3.3, RH, WALL)
INT.box(RX0 - 0.3, RX1 + 0.3, -12.3, -12, 0, RH, tone(WALL, 0.75))
INT.box(RX0 - 0.3, RX1 + 0.3, -12.3, RY1 + 0.3, RH, RH + 0.3, (0.93, 0.93, 0.93))
for z in (1.4, 2.8, 4.2):                                 # stone joints
    INT.box(RX0, RX0 + 0.012, RY0, RY1, z - 0.012, z + 0.012, tone(WALL, 0.85))
    INT.box(RX1 - 0.012, RX1, RY0, RY1, z - 0.012, z + 0.012, tone(WALL, 0.85))
    INT.box(RX0, RX1, RY1 - 0.012, RY1, z - 0.012, z + 0.012, tone(WALL, 0.85))
for sx_ in (-6.0, 0.0, 6.0):                              # round skylights
    yy = 1.5
    while yy < 29.5:
        ING.limb((sx_, yy, RH - 0.03), (sx_, yy, RH), 1.0, (1, 1, 1), 24)
        yy += 4.5

# wall display bays with accessories, and the two giant backlit product pictures
ACC = [(0.85, 0.30, 0.25), (0.25, 0.55, 0.75), (0.95, 0.80, 0.30), (0.30, 0.65, 0.45), (0.20, 0.20, 0.22),
       (0.90, 0.90, 0.92), (0.65, 0.40, 0.75), (0.95, 0.55, 0.20)]
for sgn, xw in ((-1, RX0), (1, RX1)):
    for y0 in (0.0, 14.0, 19.5, 25.0):
        xa, xb = (xw, xw + 0.06) if sgn < 0 else (xw - 0.06, xw)
        ING.box(xa, xb, y0, y0 + 4.2, 0.9, 3.5, (0.96, 0.96, 0.95))
        for row in range(4):
            yy = y0 + 0.3
            while yy < y0 + 3.8:
                ww = random.uniform(0.18, 0.34)
                xc, xd = (xw + 0.06, xw + 0.16) if sgn < 0 else (xw - 0.16, xw - 0.06)
                INT.box(xc, xd, yy, yy + ww, 1.1 + row * 0.6, 1.1 + row * 0.6 + random.uniform(0.25, 0.45), random.choice(ACC))
                yy += ww + random.uniform(0.1, 0.3)
ING.box(RX1 - 0.06, RX1, 7.0, 12.0, 0.8, 4.6, (0.97, 0.97, 0.96))                # east wall: the 18 Pro
INT.box(RX1 - 0.16, RX1 - 0.06, 8.95, 10.05, 1.5, 3.9, ORANGE)
INT.box(RX1 - 0.19, RX1 - 0.16, 9.55, 10.0, 3.25, 3.8, tone(ORANGE, 0.8))
for cy_, cz_ in ((9.68, 3.62), (9.88, 3.62), (9.78, 3.40)):
    INT.limb((RX1 - 0.22, cy_, cz_), (RX1 - 0.19, cy_, cz_), 0.085, (0.08, 0.08, 0.09), 14)
ING.box(RX0, RX0 + 0.06, 7.0, 12.0, 0.8, 4.6, (0.97, 0.97, 0.96))                # west wall: the Duo, open like a book
INT.cbox((0, 0, 0), (0.08, 1.05, 2.3), BLUE, M=Matrix.Translation((RX0 + 0.22, 8.93, 2.7)) @ Matrix.Rotation(radians(-14), 4, 'Z'))
INT.cbox((0, 0, 0), (0.08, 1.05, 2.3), BLUE, M=Matrix.Translation((RX0 + 0.22, 10.07, 2.7)) @ Matrix.Rotation(radians(14), 4, 'Z'))
ING.cbox((0, 0, 0), (0.02, 0.95, 2.2), SCREEN, M=Matrix.Translation((RX0 + 0.27, 8.93, 2.7)) @ Matrix.Rotation(radians(-14), 4, 'Z'))
ING.cbox((0, 0, 0), (0.02, 0.95, 2.2), SCREEN, M=Matrix.Translation((RX0 + 0.27, 10.07, 2.7)) @ Matrix.Rotation(radians(14), 4, 'Z'))


def table(cx, cy, sx, sy, h=0.92):
    INP.box(cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, h - 0.08, h, OAK)
    if sy >= sx:
        for yy in (cy - sy / 2 + 0.3, cy + sy / 2 - 0.3):
            INP.box(cx - sx / 2 + 0.06, cx + sx / 2 - 0.06, yy - 0.04, yy + 0.04, 0, h - 0.08, tone(OAK, 0.88))
    else:
        for xx in (cx - sx / 2 + 0.3, cx + sx / 2 - 0.3):
            INP.box(xx - 0.04, xx + 0.04, cy - sy / 2 + 0.06, cy + sy / 2 - 0.06, 0, h - 0.08, tone(OAK, 0.88))


TX, TY, TSX, TSY = 4.2, 9.5, 1.3, 3.0          # the two product tables: +X is the 18 Pro, -X is the Duo
CMP_Y = 15.0                                    # the comparison table in the middle aisle
table(TX, TY, TSX, TSY)
table(-TX, TY, TSX, TSY)
table(0.0, CMP_Y, 2.4, 1.0)
table(5.2, 22.0, 1.3, 3.0)
table(-5.2, 22.0, 1.3, 3.0)
table(0.0, 24.5, 2.4, 1.0)
for (lx, ly) in ((5.2, 21.0), (5.2, 22.2), (5.2, 23.0), (-5.2, 21.2), (-5.2, 22.6), (-0.6, 24.5), (0.5, 24.5)):
    INP.box(lx - 0.16, lx + 0.16, ly - 0.11, ly + 0.11, 0.92, 0.935, (0.72, 0.73, 0.75))            # laptops
    ING.cbox((0, 0, 0), (0.30, 0.012, 0.20), SCREEN, M=Matrix.Translation((lx, ly + 0.13, 1.02)) @ Matrix.Rotation(radians(-14), 4, 'X'))

# two stone piers flanking the comparison table; the east one carries the sign
INP.box(4.6, 5.1, 13.4, 16.6, 0, RH, tone(WALL, 0.95))
INP.box(-5.1, -4.6, 13.4, 16.6, 0, RH, tone(WALL, 0.95))
ING.box(-4.6, -4.54, 13.7, 16.3, 1.1, 3.1, (0.95, 0.95, 0.96))
for kk, c_ in enumerate((ORANGE, BLUE, PURPLE, (0.3, 0.7, 0.5))):
    INT.box(-4.54, -4.50, 14.0 + kk * 0.58, 14.42 + kk * 0.58, 1.5, 2.7, c_)
SIGN_C = Vector((4.54, CMP_Y, 2.05))
SIGN_W, SIGN_H = 3.0, 1.7
ING.box(4.54, 4.6, CMP_Y - SIGN_W / 2, CMP_Y + SIGN_W / 2, SIGN_C.z - SIGN_H / 2, SIGN_C.z + SIGN_H / 2, (1, 1, 1))
INP.box(4.52, 4.6, CMP_Y - SIGN_W / 2 - 0.05, CMP_Y + SIGN_W / 2 + 0.05, SIGN_C.z - SIGN_H / 2 - 0.05, SIGN_C.z - SIGN_H / 2, (0.1, 0.1, 0.1))
INP.box(4.52, 4.6, CMP_Y - SIGN_W / 2 - 0.05, CMP_Y + SIGN_W / 2 + 0.05, SIGN_C.z + SIGN_H / 2, SIGN_C.z + SIGN_H / 2 + 0.05, (0.1, 0.1, 0.1))
for (ln, body, wd, mh, zz) in (("a", "YOUR SCREEN SHOWS ONLY", 2.15, 0.17, 2.66),
                               ("b", "3-4 MILLION PIXELS", 2.60, 0.34, 2.28),
                               ("c", "YOU WON'T NOTICE THE DIFFERENCE", 2.60, 0.17, 1.86),
                               ("d", "THE CAMERA IS NOT A REASON TO BUY THE 18", 2.60, 0.12, 1.50)):
    text("Sign_" + ln, body, wd, mh, (4.525, CMP_Y, zz), FACE_W, M_INK, C_INT, INT_ROOT)


def indoor_tree(x, y):
    INP.limb((x, y, 0), (x, y, 0.46), 1.05, (0.86, 0.85, 0.82), 20)
    INP.limb((x, y, 0.46), (x, y, 0.5), 0.8, (0.25, 0.2, 0.16), 20)
    INP.limb((x, y, 0.46), (x, y, 2.7), 0.09, (0.33, 0.25, 0.18), 8)
    INP.ell((x, y, 3.5), (1.25, 1.25, 1.0), (0.22, 0.42, 0.22), 10, 6)
    INP.ell((x + 0.4, y + 0.3, 4.1), (0.8, 0.8, 0.6), (0.27, 0.48, 0.25), 8, 5)


for sgn in (-1, 1):
    indoor_tree(sgn * 8.3, 3.2)
    indoor_tree(sgn * 8.3, 18.2)
    indoor_tree(sgn * 8.3, 27.0)

# the glass spiral staircase he came down
STAIR = Vector((0.0, ST['y'], 0.0))
if ST['glass']:
    INGL.limb((STAIR.x, STAIR.y, 0.0), (STAIR.x, STAIR.y, RH), 2.45, GL, 28)
INGL.limb((STAIR.x, STAIR.y, 0.0), (STAIR.x, STAIR.y, RH), 0.9, tone(GL, 0.85), 20)
for kk in range(ST['n']):
    INP.cbox((1.62, 0, 0), (1.4, 0.46, 0.06), (0.86, 0.88, 0.90),
             M=Matrix.Translation((STAIR.x, STAIR.y, 0.3 + kk * ST['rise'])) @
             Matrix.Rotation(kk * ST['step'] + ST['phase'], 4, 'Z'))

# hanging light-box signs above the two product tables, readable from both ends of the store
for sgn, nm, price, col in ((1, "iPhone 18 Pro", "from $1,199", ORANGE), (-1, "iPhone Duo", "from $2,399", BLUE)):
    cx = sgn * TX
    tag = "Pro" if sgn > 0 else "Duo"
    ING.box(cx - 1.4, cx + 1.4, TY - 0.04, TY + 0.04, 3.0, 3.95, (1, 1, 1))
    ING.box(cx - 1.4, cx + 1.4, TY - 0.05, TY + 0.05, 3.0, 3.09, col)
    for dx in (-1.2, 1.2):
        INP.limb((cx + dx, TY, 3.95), (cx + dx, TY, RH), 0.012, (0.5, 0.5, 0.5), 6)
    for face, yy, rot in (("N", TY + 0.052, FACE_N), ("S", TY - 0.052, FACE_S)):
        text("Hang_%s_%s_name" % (tag, face), nm, 2.35, 0.36, (cx, yy, 3.62), rot, M_INK, C_INT, INT_ROOT)
        text("Hang_%s_%s_price" % (tag, face), price, 1.25, 0.17, (cx, yy, 3.28), rot, M_GREY, C_INT, INT_ROOT)

INT.obj("Store_Shell", C_INT, INT_ROOT, shadow=False)
INP.obj("Store_Furniture", C_INT, INT_ROOT)
ING.obj("Store_Lightboxes", C_INT, INT_ROOT, shadow=False)
INGL.obj("Store_Glass", C_INT, INT_ROOT, shadow=False)


# ------------------------------------------------------------------ phones, the coffee cup, sold-out signs
def phone_mesh(name, w, h, body, photo=False, fold=False):
    """Lying flat, screen up: local X = width, Y = length."""
    p = PB()
    p.box(-w / 2, w / 2, -h / 2, h / 2, 0.0, 0.009, body)
    g = PB(M_GLOW)
    sc_ = (0.46, 0.37, 0.28) if photo else SCREEN
    g.box(-w / 2 + 0.004, w / 2 - 0.004, -h / 2 + 0.004, h / 2 - 0.004, 0.009, 0.0102, sc_)
    if photo:                                             # the same photo of the coffee cup on every screen
        k = min(w / 0.075, 1.6)
        g.poly([(-0.013 * k, -0.034 * k, 0.0106), (0.013 * k, -0.034 * k, 0.0106), (0.019 * k, 0.026 * k, 0.0106),
                (-0.019 * k, 0.026 * k, 0.0106)], (0.98, 0.98, 0.96))
        g.box(-0.021 * k, 0.021 * k, 0.026 * k, 0.034 * k, 0.0104, 0.0108, (0.92, 0.92, 0.90))
        g.box(-0.0075 * k, 0.0075 * k, -0.002 * k, 0.013 * k, 0.0106, 0.011, (0.0, 0.40, 0.24))
        g.box(-0.011 * k, 0.011 * k, -0.019 * k, -0.013 * k, 0.0106, 0.011, (0.08, 0.08, 0.08))
        g.box(-w / 2 + 0.004, w / 2 - 0.004, -h / 2 + 0.004, -0.046 * k, 0.0102, 0.0105, (0.74, 0.58, 0.38))
    if fold:
        g.box(-0.0012, 0.0012, -h / 2 + 0.004, h / 2 - 0.004, 0.0102, 0.0104, tone(sc_, 0.72))
    return p.mesh(name + "_body"), g.mesh(name + "_screen")


def phone_obj(name, meshes, parent, loc=(0, 0, 0), rot=(0, 0, 0)):
    ob = bpy.data.objects.new(PX + name, meshes[0])
    C_PROPS.objects.link(ob)
    ob.parent = parent
    ob.location = loc
    ob.rotation_euler = rot
    sc_ = bpy.data.objects.new(PX + name + "_screen", meshes[1])
    C_PROPS.objects.link(sc_)
    sc_.parent = ob
    sc_.visible_shadow = False
    return ob


PH14 = (0.0715, 0.1475)
PHPRO = (0.077, 0.160)
PHDUO = (0.150, 0.162)
PH_Y = CMP_Y - 0.20
PH_X = {'14': -0.24, 'pro': -0.03, 'duo': 0.21}
ME_14, ME_14P = phone_mesh("Ph14", *PH14, PURPLE), phone_mesh("Ph14_photo", *PH14, PURPLE, photo=True)
ME_PRO, ME_PROP = phone_mesh("PhPro", *PHPRO, ORANGE), phone_mesh("PhPro_photo", *PHPRO, ORANGE, photo=True)
ME_DUO = phone_mesh("PhDuo", *PHDUO, BLUE, fold=True)
ME_DUOP = phone_mesh("PhDuo_photo", *PHDUO, BLUE, photo=True, fold=True)
PH_TABLE = {
    '14': phone_obj("Phone_14Pro_on_table", ME_14P, INT_ROOT, (PH_X['14'], PH_Y, 0.92)),
    'pro': phone_obj("Phone_18Pro_on_table", ME_PROP, INT_ROOT, (PH_X['pro'], PH_Y, 0.92)),
    'duo': phone_obj("Phone_Duo_on_table", ME_DUOP, INT_ROOT, (PH_X['duo'], PH_Y, 0.92)),
}

# demo phones on the two product tables (gone once everything is sold)
DEMO = {}
for sgn, me_, dims, tag in ((1, ME_PRO, PHPRO, "Pro"), (-1, ME_DUO, PHDUO, "Duo")):
    root = empty("Demo_" + tag, C_PROPS, (sgn * TX, TY, 0.92), INT_ROOT)
    for side in (-1, 1):
        for k in range(5):
            phone_obj("Demo_%s_%d_%d" % (tag, side, k), me_, root, (side * 0.36, -1.1 + k * 0.55, 0.0),
                      (0, 0, radians(90 * side)))
    DEMO[tag] = root

# "SOLD OUT": a red band across each hanging sign and a tent card on each table
SOLD = {}
for sgn, tag in ((1, "Pro"), (-1, "Duo")):
    cx = sgn * TX
    root = empty("SoldOut_" + tag, C_PROPS, (0, 0, 0), INT_ROOT)
    sb = PB(M_GLOW)
    tilt = Matrix.Translation((cx, TY, 3.47)) @ Matrix.Rotation(radians(-7), 4, 'Y')
    sb.cbox((0, 0, 0), (2.95, 0.13, 0.50), (0.86, 0.05, 0.05), M=tilt)
    sb.obj("SoldOut_%s_band" % tag, C_PROPS, root, shadow=False)
    for face, off, rot in (("N", 0.07, FACE_N), ("S", -0.07, FACE_S)):
        rm = Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[0], 4, 'X')
        text("SoldOut_%s_%s_big" % (tag, face), "SOLD OUT", 2.5, 0.36, None, None, M_WHITE, C_PROPS, root,
             basis=tilt @ Matrix.Translation((0, off, 0)) @ rm)
    SOLD[tag] = root

# the coffee cup with "Logan" written on it
CUP_AT = Vector((0.15, CMP_Y + 0.05, 0.92))
CUP_H, CUP_R0, CUP_R1 = 0.150, 0.031, 0.044
CUP_PHI = atan2(0.28, 0.62)                    # the side that faces the shot-4 camera
cup_root = empty("Coffee_Cup", C_PROPS, CUP_AT, INT_ROOT)
cp_ = PB()
cp_.limb((0, 0, 0), (0, 0, CUP_H), CUP_R0, (0.97, 0.97, 0.95), 24, r2=CUP_R1)
cp_.limb((0, 0, CUP_H), (0, 0, CUP_H + 0.012), CUP_R1 + 0.003, (0.99, 0.99, 0.99), 24)
cp_.limb((0, 0, CUP_H + 0.012), (0, 0, CUP_H + 0.022), CUP_R1 - 0.004, (0.99, 0.99, 0.99), 24, r2=CUP_R1 - 0.012)
r_logo = CUP_R0 + (CUP_R1 - CUP_R0) * 0.70
a_logo = CUP_PHI
cp_.limb((sin(a_logo) * (r_logo - 0.002), cos(a_logo) * (r_logo - 0.002), CUP_H * 0.70),
         (sin(a_logo) * (r_logo + 0.0012), cos(a_logo) * (r_logo + 0.0012), CUP_H * 0.70), 0.021, (0.0, 0.40, 0.24), 20)
cp_.obj("Coffee_Cup_body", C_PROPS, cup_root)
wrapped_text("Coffee_Cup_name", "Logan", 0.021, F_HAND, CUP_R0 + (CUP_R1 - CUP_R0) * 0.27 + 0.0008, CUP_H * 0.27, CUP_PHI,
             M_INK, C_PROPS, cup_root)


def hand_cup(name, parent):
    c = PB()
    c.limb((0, -0.07, -0.335), (0, 0.08, -0.335), CUP_R0, (0.97, 0.97, 0.95), 16, r2=CUP_R1)
    c.limb((0, 0.08, -0.335), (0, 0.095, -0.335), CUP_R1 + 0.003, (0.99, 0.99, 0.99), 16)
    c.limb((0, 0.0, -0.335 - 0.036), (0, 0.045, -0.335 - 0.040), 0.02, (0.0, 0.40, 0.24), 12)
    return c.obj(name, C_PROPS, parent)


bag_p = PB()
bag_p.cbox((0, 0, -0.52), (0.09, 0.27, 0.31), (0.97, 0.97, 0.97))
bag_p.cbox((0, 0, -0.35), (0.02, 0.10, 0.06), (0.75, 0.75, 0.75))
ME_BAG = bag_p.mesh("Shopping_Bag")

# ------------------------------------------------------------------ jointed dummies (local: +Y forward, +X right)
SKINS = [(0.80, 0.62, 0.50), (0.87, 0.70, 0.58), (0.62, 0.44, 0.32), (0.42, 0.29, 0.21), (0.90, 0.76, 0.64)]
HAIRS = [(0.10, 0.09, 0.08), (0.22, 0.15, 0.10), (0.45, 0.32, 0.18), (0.72, 0.60, 0.36), (0.55, 0.55, 0.55),
         (0.36, 0.13, 0.08)]
TOPS = [(0.55, 0.56, 0.58), (0.92, 0.92, 0.90), (0.14, 0.18, 0.32), (0.70, 0.16, 0.16), (0.20, 0.42, 0.30),
        (0.85, 0.68, 0.22), (0.86, 0.56, 0.62), (0.80, 0.74, 0.62), (0.10, 0.10, 0.11), (0.18, 0.50, 0.55),
        (0.42, 0.52, 0.70), (0.50, 0.30, 0.52), (0.36, 0.38, 0.28)]
LOWS = [(0.16, 0.22, 0.38), (0.24, 0.30, 0.46), (0.10, 0.10, 0.12), (0.62, 0.56, 0.44), (0.35, 0.35, 0.37),
        (0.20, 0.18, 0.16)]
SHOES = [(0.93, 0.93, 0.93), (0.08, 0.08, 0.08), (0.45, 0.30, 0.20), (0.70, 0.15, 0.15)]
LOOK_HERO = dict(id="hero", top=(0.03, 0.03, 0.035), low=(0.13, 0.20, 0.36), shoe=(0.93, 0.93, 0.93),
                 hair=(0.14, 0.13, 0.13), skin=SKINS[0], short=True, hat='kippah', stubble=True, logo=True, temples=True)
LOOK_STAFF = [dict(id="staff%d" % i, top=(0.05, 0.30, 0.78), low=(0.10, 0.10, 0.12), shoe=(0.08, 0.08, 0.08),
                   hair=HAIRS[i], skin=SKINS[(i * 2 + 1) % 5], short=True, lanyard=True, long=(i == 1)) for i in range(2)]
_rl = random.Random(7)
_look_n = [0]


def random_look():
    _look_n[0] += 1
    return dict(id="p%d" % _look_n[0], top=_rl.choice(TOPS), low=_rl.choice(LOWS), shoe=_rl.choice(SHOES),
                hair=_rl.choice(HAIRS), skin=_rl.choice(SKINS), short=_rl.random() < 0.5, long=_rl.random() < 0.42,
                hat=('cap' if _rl.random() < 0.12 else None), beard=_rl.random() < 0.15)


MESH_CACHE = {}


def dummy_meshes(K):
    if K['id'] in MESH_CACHE:
        return MESH_CACHE[K['id']]
    skin = K['skin']
    sleeve = skin if K.get('short') else K['top']
    tag = K['id'] + "_"
    M = {}
    p = PB()
    p.cbox((0, 0, 0), (0.34, 0.21, 0.20), K['low'])
    M['pelvis'] = p.mesh(tag + "pelvis")

    t = PB()
    t.frustum(0.02, (0.32, 0.20), 0.50, (0.44, 0.22), K['top'])
    t.limb((0, 0, 0.50), (0, 0, 0.60), 0.05, skin)
    for sx in (1, -1):
        t.ell((sx * 0.215, 0, 0.465), (0.06, 0.07, 0.06), K['top'], 10, 6)
    if K.get('logo'):                                        # the phoenix logo on the chest
        t.box(-0.075, -0.005, 0.10, 0.118, 0.27, 0.40, (0.20, 0.70, 0.90))
        t.box(0.005, 0.075, 0.10, 0.118, 0.27, 0.40, (0.95, 0.55, 0.10))
        t.box(-0.03, 0.03, 0.10, 0.122, 0.22, 0.31, (0.90, 0.20, 0.50))
    if K.get('lanyard'):
        t.box(-0.02, 0.02, 0.10, 0.116, 0.24, 0.50, (0.95, 0.95, 0.95))
        t.box(-0.05, 0.05, 0.10, 0.120, 0.14, 0.25, (0.95, 0.95, 0.95))
    M['torso'] = t.mesh(tag + "torso")

    h = PB()
    h.ell((0, 0.01, 0.12), (0.095, 0.11, 0.125), skin)
    h.cbox((0, 0.125, 0.11), (0.03, 0.05, 0.05), skin)
    for sx in (1, -1):
        h.box(sx * 0.036 - 0.015, sx * 0.036 + 0.015, 0.098, 0.116, 0.135, 0.158, (0.08, 0.07, 0.07))
    h.ell((0, -0.018, 0.15), (0.10, 0.112, 0.11), K['hair'])
    if K.get('long'):
        h.ell((0, -0.07, 0.04), (0.105, 0.07, 0.19), K['hair'], 10, 6)
    if K.get('temples'):
        for sx in (1, -1):
            h.ell((sx * 0.088, -0.005, 0.125), (0.018, 0.07, 0.05), (0.50, 0.50, 0.50), 8, 5)
    if K.get('beard'):
        h.ell((0, 0.06, 0.02), (0.082, 0.075, 0.085), tone(K['hair'], 1.1), 10, 6)
    if K.get('stubble'):
        h.ell((0, 0.045, 0.045), (0.086, 0.086, 0.06), (0.52, 0.42, 0.36), 10, 6)
    hat = K.get('hat')
    if hat == 'kippah':                                      # knitted kippah on the back of the crown
        h.ell((0, -0.06, 0.25), (0.066, 0.066, 0.022), (0.80, 0.70, 0.52), 12, 6)
        h.ell((0, -0.06, 0.252), (0.045, 0.045, 0.022), (0.50, 0.38, 0.26), 12, 6)
    elif hat == 'cap':
        h.ell((0, -0.01, 0.17), (0.104, 0.116, 0.10), tone(K['top'], 0.7))
        h.box(-0.08, 0.08, 0.08, 0.20, 0.175, 0.19, tone(K['top'], 0.7))
    M['head'] = h.mesh(tag + "head")

    a = PB()
    a.limb((0, 0, 0), (0, 0, -0.29), 0.048, sleeve)
    if K.get('short'):
        a.limb((0, 0, 0.03), (0, 0, -0.13), 0.058, K['top'])
    M['uarm'] = a.mesh(tag + "uarm")
    f = PB()
    f.limb((0, 0, 0), (0, 0, -0.26), 0.042, sleeve)
    f.ell((0, 0, -0.31), (0.04, 0.03, 0.06), skin, 8, 6)
    M['farm'] = f.mesh(tag + "farm")
    th = PB()
    th.limb((0, 0, 0), (0, 0, -0.44), 0.075, K['low'])
    M['thigh'] = th.mesh(tag + "thigh")
    sh = PB()
    sh.limb((0, 0, 0), (0, 0, -0.43), 0.058, K['low'])
    sh.cbox((0, 0.065, -0.465), (0.10, 0.27, 0.07), K['shoe'])
    M['shin'] = sh.mesh(tag + "shin")
    MESH_CACHE[K['id']] = M
    return M


def make_dummy(name, K, scale=1.0, parent=None):
    M = dummy_meshes(K)
    root = bpy.data.objects.new(PX + name, None)
    root.empty_display_size = 0.3
    C_PEOPLE.objects.link(root)
    root.rotation_mode = 'XYZ'
    root.scale = (scale, scale, scale)
    if parent is not None:
        root.parent = parent

    def part(pn, mesh, par, loc):
        ob = bpy.data.objects.new(PX + name + "_" + pn, M[mesh])
        C_PEOPLE.objects.link(ob)
        ob.parent = par
        ob.location = loc
        ob.rotation_mode = 'XYZ'
        return ob

    D = {'root': root}
    D['pel'] = part('pelvis', 'pelvis', root, (0, 0, 0.98))
    D['tor'] = part('torso', 'torso', D['pel'], (0, 0, 0.08))
    D['head'] = part('head', 'head', D['tor'], (0, 0, 0.58))
    D['uaL'] = part('uarmL', 'uarm', D['tor'], (-0.23, 0, 0.47))
    D['uaR'] = part('uarmR', 'uarm', D['tor'], (0.23, 0, 0.47))
    D['faL'] = part('farmL', 'farm', D['uaL'], (0, 0, -0.29))
    D['faR'] = part('farmR', 'farm', D['uaR'], (0, 0, -0.29))
    D['thL'] = part('thighL', 'thigh', D['pel'], (-0.10, 0, -0.04))
    D['thR'] = part('thighR', 'thigh', D['pel'], (0.10, 0, -0.04))
    D['shL'] = part('shinL', 'shin', D['thL'], (0, 0, -0.44))
    D['shR'] = part('shinR', 'shin', D['thR'], (0, 0, -0.44))
    return D


# ------------------------------------------------------------------ animation math
def clamp01(t):
    return max(0.0, min(1.0, t))


def smooth(t):
    t = clamp01(t)
    return t * t * (3 - 2 * t)


def ramp(t, a, b):
    return smooth((t - a) / (b - a))


def bump(t, a, b, c, d):
    return smooth((t - a) / (b - a)) * (1 - smooth((t - c) / (d - c)))


def skey(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * smooth((t - t0) / (t1 - t0))
    return keys[-1][1]


def trap(u, a, b):
    """0..1 travel for 0..1 time, with an ease-in over fraction a and an ease-out over fraction b."""
    u = clamp01(u)
    vm = 1.0 / (1.0 - a / 2 - b / 2)
    if u < a:
        return vm * u * u / (2 * a)
    if u <= 1 - b:
        return vm * (u - a / 2)
    d = 1 - u
    return 1 - vm * d * d / (2 * b)


class Path:
    """Catmull-Rom/Hermite spline through timed points, held outside the range."""

    def __init__(self, keys):
        self.k = [(t, Vector(p)) for t, p in keys]
        n = len(self.k)
        self.m = []
        for i in range(n):
            a = self.k[max(i - 1, 0)]
            b = self.k[min(i + 1, n - 1)]
            self.m.append((b[1] - a[1]) / (b[0] - a[0]))
        self.m[-1] = Vector((0, 0, 0))                        # settle at the end

    def __call__(self, t):
        k = self.k
        if t <= k[0][0]:
            return k[0][1].copy()
        if t >= k[-1][0]:
            return k[-1][1].copy()
        for i in range(len(k) - 1):
            t0, p0 = k[i]
            t1, p1 = k[i + 1]
            if t <= t1:
                h = t1 - t0
                u = (t - t0) / h
                return (p0 * (2 * u ** 3 - 3 * u ** 2 + 1) + self.m[i] * ((u ** 3 - 2 * u ** 2 + u) * h) +
                        p1 * (-2 * u ** 3 + 3 * u ** 2) + self.m[i + 1] * ((u ** 3 - u ** 2) * h))


def cam_orient(d, up=Z):
    d = d.normalized()
    r = d.cross(up)
    if r.length < 1e-5:
        r = Vector((1, 0, 0))
    r.normalize()
    u = r.cross(d).normalized()
    return Matrix((r, u, -d)).transposed().to_quaternion()


def psi_of(d):
    """Heading angle for a direction: forward = (-sin psi, cos psi)."""
    return atan2(-d[0], d[1])


L1, L2 = 0.29, 0.31                 # upper arm, forearm to the middle of the hand


def arm_ik(rel, sx):
    """Shoulder-relative target in the torso frame -> (upper arm rx, upper arm ry, forearm rx)."""
    tx, ty, tz = rel
    if tz > 0 and abs(tx) < 0.02:
        tx = sx * 0.02
    b = atan2(-tx, -tz)
    w_ = hypot(tx, tz)
    d = max(abs(L1 - L2) + 1e-3, min(hypot(ty, w_), L1 + L2 - 1e-3))
    c = acos(max(-1.0, min(1.0, (d * d - L1 * L1 - L2 * L2) / (2 * L1 * L2))))
    a = atan2(ty, w_) - atan2(L2 * sin(c), L1 + L2 * cos(c))
    return a, b, c


# ------------------------------------------------------------------ blocking: who is where, and when
HS = Vector((0.0, 11.8, 0.0))              # where he stops, just past the two crowds
HT = Vector((0.0, CMP_Y - 0.72, 0.0))      # where he stands at the comparison table
CUP_CARRY = (0.25, 0.10, 1.32, 1.0)        # left forearm level, cup upright
LEAN5 = radians(22)                        # how far he bends over the table in shot 5


def hero_y2(u):
    return 7.6 + 4.2 * trap(u / 3.3, 0.0, 0.25)


def hero_ext(t):
    return {'pos': (0.4, -15.6 + 1.45 * t), 'psi': 0.0, 'armL': CUP_CARRY,
            'head_pitch': radians(14) * ramp(t, 1.5, 3.5)}


EMP_A = Vector((6.4, 12.3, 0.0))
EMP_B = Vector((-1.45, CMP_Y - 0.5, 0.0))
SCALE_PHASE = lambda u: 2 * pi * (0.55 * u + 0.11 * u * u)


def hero_int(t):
    P = {}
    if t < T3:                                               # shot 2: walks in between the two crowds
        u = max(t - T2, 0.0)
        P['pos'] = (0.0, hero_y2(u))
        P['psi'] = 0.0
        P['head_yaw'] = radians(55) * bump(u, 0.3, 0.7, 1.2, 1.6) - radians(55) * bump(u, 1.6, 2.0, 2.5, 2.9)
        P['armL'] = CUP_CARRY
    elif t < T4:                                             # shot 3: a phone in each hand, weighing them
        u = t - T3
        P['pos'] = (HS.x, HS.y)
        P['psi'] = 0.0
        k = sin(SCALE_PHASE(u)) * (1 - ramp(u, 4.1, 4.5))
        P['handR'] = (Vector((0.27, HS.y + 0.32, 1.27 + 0.16 * k)), 1.0)
        P['handL'] = (Vector((-0.27, HS.y + 0.32, 1.27 - 0.16 * k)), 1.0)
        idea = ramp(u, 4.1, 4.6)
        P['head_yaw'] = -radians(38) * k
        P['head_pitch'] = -radians(20) * (1 - idea) + radians(6) * idea
        P['tor_rz'] = -radians(9) * k
    elif t < T5:                                             # shot 4: his own phone comes out, he shoots the cup
        u = t - T4
        P['pos'] = (HT.x, HT.y)
        P['psi'] = 0.0
        pocket = Vector((0.25, HT.y - 0.02, 0.92))
        aim_r, aim_l = Vector((0.15, HT.y + 0.40, 1.25)), Vector((-0.01, HT.y + 0.42, 1.23))
        view_r, view_l = Vector((0.11, HT.y + 0.28, 1.38)), Vector((-0.03, HT.y + 0.30, 1.35))
        a = ramp(u, 0.55, 1.4)
        b = ramp(u, 2.9, 3.6)
        hr = pocket.lerp(aim_r, a).lerp(view_r, b)
        P['handR'] = (hr, ramp(u, 0.0, 0.45))
        P['handL'] = (aim_l.lerp(view_l, b), ramp(u, 0.9, 1.6))
        P['lean'] = radians(20) * ramp(u, 0.8, 1.7) - radians(11) * b
        P['look'] = ((CUP_AT + Vector((0, 0, 0.08))).lerp(hr, b), ramp(u, 0.5, 1.2))
    elif t < T6:                                             # shot 5: points at the three identical photos
        u = t - T5
        P['pos'] = (HT.x, HT.y)
        P['psi'] = 0.0
        P['lean'] = LEAN5
        xs = skey([(0.0, PH_X['14']), (0.85, PH_X['14']), (1.2, PH_X['pro']), (1.95, PH_X['pro']), (2.3, PH_X['duo']),
                   (3.5, PH_X['duo'])], u)
        hop = 0.05 * (bump(u, 0.85, 1.02, 1.03, 1.2) + bump(u, 1.95, 2.12, 2.13, 2.3))
        tap = 0.018 * max(0.0, sin(2 * pi * 1.6 * u))
        P['handR'] = (Vector((xs + 0.015, PH_Y - 0.06, 0.99 + hop + tap)), 1.0)
        P['handL'] = (Vector((-0.36, HT.y + 0.37, 0.97)), 1.0)
        P['look'] = (Vector((xs, PH_Y, 0.93)), 1.0)
    elif t < T7:                                             # shot 6: he looks up and sees the sign
        u = t - T6
        P['pos'] = (HT.x, HT.y)
        P['psi'] = -radians(22) * ramp(u, 0.5, 1.2)
        P['lean'] = LEAN5 * (1 - ramp(u, 0.15, 0.9))
        P['look'] = (Vector((PH_X['pro'], PH_Y, 0.93)).lerp(SIGN_C, ramp(u, 0.45, 1.0)), 1.0)
        rest = 1 - ramp(u, 0.2, 0.9)
        P['handR'] = (Vector((PH_X['duo'] + 0.015, PH_Y - 0.06, 0.99)), rest)
        P['handL'] = (Vector((-0.36, HT.y + 0.37, 0.97)), rest)
    else:                                                    # shot 7: "the Duo!" ... sold out
        u = t - T7
        P['pos'] = (HT.x, HT.y)
        P['psi'] = radians(28) * bump(u, 0.0, 0.5, 2.5, 3.2)
        up = bump(u, 0.1, 0.7, 2.2, 3.0)
        P['handL'] = (Vector((-0.36, HT.y + 0.05, 2.14)), up)
        P['look'] = (Vector((EMP_B.x, EMP_B.y, 1.62)), bump(u, 0.3, 0.8, 2.5, 3.1))
        P['kneel'] = ramp(u, 3.1, 3.9)
        w = ramp(u, 3.3, 4.2)
        tr = radians(4) * sin(11 * u)
        P['armR'] = (0.0, -radians(132) - tr, radians(28), w)
        P['armL'] = (0.0, radians(132) + tr, radians(28), w)
        P['head_pitch'] = radians(36) * w
        P['lean'] = -radians(9) * w
    return P


def emp1(t):
    if t < T7:
        return {'pos': (EMP_A.x, EMP_A.y), 'psi': radians(90) + radians(8) * sin(0.5 * t),
                'armR': (0.30, 0.30, 1.35, 1.0), 'armL': (0.30, -0.30, 1.35, 1.0)}
    u = t - T7
    P = {'pos': (EMP_B.x, EMP_B.y), 'psi': -radians(90)}
    shake = bump(u, 0.8, 1.1, 2.3, 2.6)
    P['head_yaw'] = radians(30) * sin(2 * pi * 1.5 * (u - 0.8)) * shake
    shrug = bump(u, 0.7, 1.2, 2.2, 2.7)
    point = bump(u, 2.4, 3.0, 4.8, 5.4)
    tot = shrug + point + 1e-6
    P['armR'] = ((0.35 * shrug) / tot, (-0.45 * shrug - 1.48 * point) / tot, (1.25 * shrug + 0.12 * point) / tot,
                 max(shrug, point))
    P['armL'] = (0.35, 0.45, 1.25, max(shrug, 0.6 * ramp(u, 2.4, 3.0)))
    P['look'] = (Vector((HT.x, HT.y, 1.6 - 0.5 * ramp(u, 3.1, 3.9))), 1.0)
    return P


def emp2(t):
    return {'pos': (-6.7, 12.6), 'psi': -radians(90) + radians(10) * sin(0.4 * t + 1),
            'armR': (0.30, 0.30, 1.35, 1.0), 'armL': (0.30, -0.30, 1.35, 1.0)}


def shopper(spot, face_psi, style, t_leave, pts, speed, seed):
    dist = [0.0]
    for a, b in zip(pts, pts[1:]):
        dist.append(dist[-1] + (Vector(b) - Vector(a)).length)
    path = Path([(t_leave + d / speed, (p[0], p[1], 0.0)) for d, p in zip(dist, pts)])
    t_end = t_leave + dist[-1] / speed

    def fn(t):
        if t < t_leave:
            sway = sin(1.1 * t + seed)
            P = {'pos': (spot[0], spot[1]), 'psi': face_psi + radians(6) * sin(0.7 * t + seed)}
            if style == 'handle':                            # hands on a demo phone
                P['armR'] = (0.55 + 0.08 * sway, -0.05, 1.15 + 0.10 * sin(1.7 * t + seed), 1.0)
                P['armL'] = (0.50, 0.05, 1.10, 1.0)
                P['head_pitch'] = -radians(22)
                P['lean'] = radians(10)
            elif style == 'film':                            # on tiptoe behind the others, filming over their heads
                P['armR'] = (0.0, -radians(152) - radians(5) * sway, radians(25), 1.0)
                P['head_pitch'] = radians(8)
                P['jump'] = 0.03 * max(0.0, sin(2.3 * t + seed))
            else:
                P['armR'] = (0.50, 0.35, 1.6, 1.0)
                P['armL'] = (0.50, -0.35, 1.6, 1.0)
                P['head_yaw'] = radians(20) * sin(0.9 * t + seed)
            return P
        p = path(min(t, t_end))
        return {'pos': (p.x, p.y), 'armL': (0.05, 0.14, 0.22, 1.0)}      # the bag hangs from the left hand

    return fn


CHARS = []


def add_char(name, K, fn, scale=1.0, parent=None, phase0=0.0):
    D = make_dummy(name, K, scale, parent)
    D.update(fn=fn, scale=scale, phase0=phase0, name=name)
    CHARS.append(D)
    return D


HERO_E = add_char("Hero_on_plaza", LOOK_HERO, hero_ext, parent=EXT_ROOT)
HERO = add_char("Hero", LOOK_HERO, hero_int, parent=INT_ROOT)
EMP1 = add_char("Staff_1", LOOK_STAFF[0], emp1, parent=INT_ROOT)
EMP2 = add_char("Staff_2", LOOK_STAFF[1], emp2, parent=INT_ROOT)

# the two crowds
BAGS = []
SPOTS = []
_rc = random.Random(11)
for sgn, tag in ((1, "Pro"), (-1, "Duo")):
    face_in = psi_of((sgn, 0))
    face_out = psi_of((-sgn, 0))
    spots = []
    for y in (8.25, 9.05, 9.9, 10.7):
        spots.append(((sgn * 3.17, y), face_in, 'handle', 'aisle'))
    for y in (8.5, 9.4):
        spots.append(((sgn * 2.45, y), face_in, 'film', 'aisle'))
    for y in (8.4, 9.5, 10.6):
        spots.append(((sgn * 5.23, y), face_out, 'handle', 'far'))
    for x in (3.9, 4.55):
        spots.append(((sgn * x, 7.55), 0.0, 'handle', 'south'))
    for k, x in enumerate((3.95, 4.6)):
        spots.append(((sgn * x, 11.45), pi, 'watch' if k else 'handle', 'north'))
    for i, (spot, fpsi, style, grp) in enumerate(spots):
        r = _rc.uniform
        tail = [(sgn * r(2.9, 3.4), 1.2), (sgn * r(2.75, 3.2), -3.2), (sgn * r(1.4, 2.6), -5.6),
                (sgn * r(6.0, 9.5), -r(7.5, 10.5))]
        if grp == 'aisle':
            pts = [spot, (sgn * r(2.2, 3.0), 6.4)] + tail
            tl = r(13.0, 14.4)
        elif grp == 'far':
            pts = [spot, (sgn * r(5.5, 6.2), 6.9), (sgn * r(3.8, 4.6), 3.0)] + tail
            tl = r(13.5, 15.0)
        elif grp == 'south':
            pts = [spot, (sgn * r(3.0, 4.0), 5.2)] + tail
            tl = r(13.0, 14.0)
        else:
            pts = [spot, (sgn * r(2.0, 2.4), 11.6), (sgn * r(2.2, 2.8), 6.4)] + tail
            tl = r(13.6, 15.0)
        D = add_char("Shopper_%s_%02d" % (tag, i + 1), random_look(),
                     shopper(spot, fpsi, style, tl, pts, r(1.55, 1.8), r(0, 6.28)), scale=r(0.93, 1.04),
                     parent=INT_ROOT, phase0=r(0, 6.28))
        bag = bpy.data.objects.new(PX + "Bag_%s_%02d" % (tag, i + 1), ME_BAG)
        C_PROPS.objects.link(bag)
        bag.parent = D['faL']
        BAGS.append((bag, tl))
        SPOTS.append(Vector((spot[0], spot[1], 0)))
        if style == 'film':
            ph = phone_obj("Filming_%s_%02d" % (tag, i + 1), ME_14, D['faR'], (0, 0.02, -0.38), (-R90, 0, 0))
            BAGS.append((ph, -1.0 - tl))                     # visible until he leaves

# a few people deeper in the store, and on the plaza
for i, (pos, fpsi) in enumerate((((4.25, 21.4), psi_of((1, 0))), ((-4.25, 22.4), psi_of((-1, 0))), ((0.3, 23.7), 0.0))):
    add_char("Browser_%d" % (i + 1), random_look(),
             shopper(pos, fpsi, 'handle', 999.0, [pos, (pos[0], pos[1] + 1.0)], 1.0, i * 1.7), parent=INT_ROOT)


def walker(x0, y0, vx, vy):
    return lambda t: {'pos': (x0 + vx * t, y0 + vy * t)}


def stander(x, y, toward, film=False, seed=0.0):
    ps = psi_of((toward[0] - x, toward[1] - y))

    def fn(t):
        P = {'pos': (x, y), 'psi': ps, 'head_pitch': radians(14)}
        if film:
            P['armR'] = (0.9, -0.15, 1.5 + 0.05 * sin(1.3 * t + seed), 1.0)
            P['armL'] = (0.9, 0.15, 1.5, 1.0)
        return P
    return fn


for i, fn_ in enumerate((walker(-15.0, -18.4, 1.3, 0.0), walker(13.0, -17.4, -1.4, 0.0), walker(-22.0, -17.0, 1.25, 0.0),
                         walker(-9.0, -6.5, 0.45, -1.2), walker(-7.5, -14.5, 0.72, 1.07), walker(-8.3, -14.9, 0.72, 1.07),
                         walker(1.9, -5.6, 0.95, -0.95), walker(20.0, -9.0, -1.1, 0.35))):
    add_char("Passerby_%d" % (i + 1), random_look(), fn_, parent=EXT_ROOT, phase0=i * 0.9)
add_char("Tourist_1", random_look(), stander(7.6, -9.6, (0, 0), True, 0.3), parent=EXT_ROOT)
add_char("Tourist_2", random_look(), stander(8.5, -9.0, (0, 0)), parent=EXT_ROOT)
add_char("Tourist_3", random_look(), stander(-11.5, -11.0, (0, 0), True, 1.9), parent=EXT_ROOT)

# things he holds
CUP_H_EXT = hand_cup("Cup_in_hand_plaza", HERO_E['faL'])
CUP_H_INT = hand_cup("Cup_in_hand_store", HERO['faL'])
PRO_HAND = phone_obj("Phone_18Pro_in_hand", ME_PRO, HERO['faR'], (0, 0.035, -0.37), (-R90, 0, 0))
DUO_HAND = phone_obj("Phone_Duo_in_hand", ME_DUO, HERO['faL'], (0, 0.035, -0.37), (-R90, 0, 0))
OWN_HAND = phone_obj("Phone_14Pro_in_hand", ME_14, HERO['faR'], (0, 0.085, -0.33), (0, 0, 0))

flash_d = bpy.data.lights.new(PX + "Camera_Flash", 'POINT')
flash_d.energy = 0.0
flash_d.color = (1.0, 0.97, 0.9)
flash = bpy.data.objects.new(PX + "Camera_Flash", flash_d)
C_PROPS.objects.link(flash)
flash.parent = INT_ROOT
flash.location = (0.12, HT.y + 0.5, 1.3)
T_FLASH = T4 + 2.55

fit_texts()

# ------------------------------------------------------------------ cameras: seven shots
P1 = Path([(0, (5.0, -46.0, 30.0)), (1.5, (3.8, -37.5, 19.5)), (3.0, (1.8, -24.0, 6.5)), (4.5, (0.9, -12.9, 2.05))])
P2 = Path([(0, (0.0, 11.2, 1.6)), (1.3, (0.0, 13.4, 1.95)), (2.6, (0.1, 15.7, 2.65)), (4.0, (0.15, 17.3, 3.1))])
P7 = Path([(0, (0.55, 17.0, 2.1)), (1.6, (0.6, 17.2, 2.15)), (3.4, (0.5, 18.4, 3.4)), (5.5, (0.3, 19.1, 4.3))])


def cam1(t):                                                 # crane down over Fifth Avenue onto his back
    tg = Vector((0, 4, 14)).lerp(Vector((0.2, -5.0, 3.75)), smooth(t / 4.2))
    return P1(t), tg, 22.0


def cam2(t):                                                 # leads him in, then cranes back and up
    u = t - T2
    tg = Vector((0, hero_y2(u), 1.5)).lerp(Vector((0, 10.9, 1.45)), ramp(u, 2.2, 4.0))
    return P2(u), tg, skey([(0, 24), (4.0, 22)], u)


def cam3(t):                                                 # a full circle around him, closing on his face
    u = t - T3
    x = clamp01(u / 4.3)
    s = 0.4 * x + 0.6 * smooth(x)
    th = -2 * pi * s
    R = 2.4 - 1.15 * s - 0.2 * ramp(u, 4.3, 5.0)
    cp = Vector((HS.x + R * sin(th), HS.y + R * cos(th), 1.55 + 0.05 * sin(th)))
    return cp, Vector((HS.x, HS.y, 1.42 + 0.2 * s)), 30 + 12 * s


def cam4(t):                                                 # low across the table: the cup in front, him behind
    u = t - T4
    k = smooth(u / 4.0)
    cp = Vector((0.80, CMP_Y + 1.5, 1.32)).lerp(Vector((0.44, CMP_Y + 0.72, 1.05)), k)
    tg = Vector((0.02, HT.y + 0.08, 1.32)).lerp(Vector((0.09, CMP_Y - 0.25, 1.14)), k)
    return cp, tg, 30 + 8 * k


def cam5(t):                                                 # straight down on the three phones
    u = t - T5
    c = Vector((0.0, CMP_Y - 0.06, 2.3 - 0.4 * smooth(u / 3.5)))
    ang = radians(-3 + 6 * u / 3.5)
    return c, Vector((c.x, c.y, 0.92)), 50.0, Vector((sin(ang), cos(ang), 0))


def cam6(t):                                                 # his face, then a whip pan to the sign
    u = t - T6
    lean = LEAN5 * (1 - ramp(u, 0.15, 0.9))
    head = Vector((HT.x, HT.y + 0.62 * sin(lean), 1.05 + 0.60 * cos(lean)))
    w = ramp(u, 1.15, 1.75)
    cp = Vector((1.0, CMP_Y + 1.35, 1.56)).lerp(Vector((1.05, CMP_Y, 2.0)), ramp(u, 1.05, 2.0))
    cp = cp.lerp(Vector((1.18, CMP_Y, 2.04)), ramp(u, 2.0, 3.5))
    return cp, head.lerp(SIGN_C, w), 50 + (36 - 50) * w


def cam7(t):                                                 # two-shot, then up and back over the empty store
    u = t - T7
    tg = Vector((-0.75, HT.y + 0.12, 1.29)).lerp(Vector((0.0, 11.9, 1.1)), ramp(u, 1.6, 4.6))
    return P7(u), tg, skey([(0, 50), (1.6, 50), (5.5, 24)], u)


def fr(t):
    return int(round(t * FPS)) + 1


SHOTS = [("1", 1, fr(T2) - 1, cam1, 0.1, EXT_ROOT, hero_ext), ("2", fr(T2), fr(T3) - 1, cam2, 0.1, INT_ROOT, hero_int),
         ("3", fr(T3), fr(T4) - 1, cam3, 0.05, INT_ROOT, hero_int), ("4", fr(T4), fr(T5) - 1, cam4, 0.03, INT_ROOT, hero_int),
         ("5", fr(T5), fr(T6) - 1, cam5, 0.03, INT_ROOT, hero_int), ("6", fr(T6), fr(T7) - 1, cam6, 0.05, INT_ROOT, hero_int),
         ("7", fr(T7), NF, cam7, 0.1, INT_ROOT, hero_int)]


# ------------------------------------------------------------------ bake
def set_curve(idb, path, index, frames, values):
    ad = idb.animation_data or idb.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new(PX + "A_" + idb.name[len(PX):])
    fc = ad.action.fcurve_ensure_for_datablock(idb, path, index=index)
    n = len(frames)
    kp = fc.keyframe_points
    if len(kp):
        kp.clear()                                            # writing a channel again replaces it
    kp.add(n)
    co = [0.0] * (2 * n)
    co[0::2] = frames
    co[1::2] = values
    kp.foreach_set("co", co)
    kp.foreach_set("interpolation", [1] * n)                  # linear
    fc.update()


ALLF = [float(f) for f in range(1, NF + 1)]
H = 1.0 / FPS


def pos3(P):
    p = P['pos']
    return Vector((p[0], p[1], p[2] if len(p) > 2 else 0.0))


def show(ob, test):
    """Visible on the frames where test(t) is true (scale 1), hidden otherwise."""
    vals = [1.0 if test(i * H) else 0.0001 for i in range(NF)]
    for idx in range(3):
        set_curve(ob, "scale", idx, ALLF, vals)


def bake_char(ch):
    fn = ch['fn']
    sc = ch['scale']
    cyc = 1.53 * sc                                           # metres travelled per full walk cycle
    names = ('rx', 'ry', 'rz', 'psi', 'pz', 'pel_rz', 'tor_rx', 'tor_rz', 'hd_rx', 'hd_rz', 'uaL_rx', 'uaL_ry',
             'uaR_rx', 'uaR_ry', 'faL', 'faR', 'thL', 'thR', 'shL', 'shR')
    A = {k: [0.0] * NF for k in names}
    s = ch['phase0'] * cyc / (2 * pi)
    psi_prev = None
    p_prev = None
    for i in range(NF):
        t = i * H
        P = fn(t)
        p = pos3(P)
        d = pos3(fn(t + H)) - p
        d.z = 0.0
        if d.length > 0.5:                                    # a cut: use the step behind instead
            d = p - pos3(fn(t - H))
            d.z = 0.0
            if d.length > 0.5:
                d = Vector((0, 0, 0))
        v = d.length / H
        s += v * H
        ph = 2 * pi * s / cyc
        amp = min(v / (1.25 * sc), 1.15)
        cut = p_prev is not None and (p - p_prev).length > 0.5
        psi = P.get('psi')
        free = psi is None
        if free:
            psi = atan2(-d.x, d.y) if v > 0.2 else (psi_prev if psi_prev is not None else 0.0)
        if psi_prev is not None:
            while psi - psi_prev > pi:
                psi -= 2 * pi
            while psi - psi_prev < -pi:
                psi += 2 * pi
            if free and not cut:                              # turn, do not snap
                psi = psi_prev + max(-0.22, min(0.22, psi - psi_prev))
        psi_prev = psi
        p_prev = p
        sp, cp = sin(ph), cos(ph)
        q = P.get('crouch', 0.0)
        thL = 0.42 * amp * sp + 0.5 * q
        thR = -0.42 * amp * sp + 0.5 * q
        shL = -(0.10 + 0.85 * amp * max(0.0, cp) ** 1.5) - q
        shR = -(0.10 + 0.85 * amp * max(0.0, -cp) ** 1.5) - q
        reach = max(0.44 * cos(thL) + 0.50 * cos(thL + shL), 0.44 * cos(thR) + 0.50 * cos(thR + shR))
        pz = 0.04 + reach + P.get('jump', 0.0)
        kn = P.get('kneel', 0.0)
        if kn > 0:                                            # down on both knees
            thL = thL * (1 - kn) + 0.14 * kn
            thR = thR * (1 - kn) + 0.14 * kn
            shL = shL * (1 - kn) - 1.74 * kn
            shR = shR * (1 - kn) - 1.74 * kn
            pz = pz * (1 - kn) + 0.56 * kn
        lean = P.get('lean', 0.0) + 0.03 * amp
        pel_rz = -0.07 * amp * sp
        tor_rz = 0.17 * amp * sp + P.get('tor_rz', 0.0)
        swing = 0.42 * amp * sp
        dL = (-swing, radians(5), 0.15 + 0.30 * amp * max(0.0, -sp) + 0.10 * amp)
        dR = (swing, -radians(5), 0.15 + 0.30 * amp * max(0.0, sp) + 0.10 * amp)
        Minv = None
        if ('handR' in P) or ('handL' in P) or ('look' in P):
            Minv = (Matrix.Translation(p) @ Matrix.Rotation(psi, 4, 'Z') @ Matrix.Diagonal((sc, sc, sc, 1.0)) @
                    Matrix.Translation((0, 0, pz)) @ Matrix.Rotation(pel_rz, 4, 'Z') @
                    Matrix.Translation((0, 0, 0.08)) @ Matrix.Rotation(tor_rz, 4, 'Z') @
                    Matrix.Rotation(-lean, 4, 'X')).inverted()

        def arm(default, key, hkey, sx):
            res = default
            hnd = P.get(hkey)
            if hnd is not None and hnd[1] > 0:
                ik = arm_ik(Minv @ Vector(hnd[0]) - Vector((sx * 0.23, 0, 0.47)), sx)
                res = tuple(res[j] * (1 - hnd[1]) + ik[j] * hnd[1] for j in range(3))
            o = P.get(key)
            if o is not None:
                res = tuple(res[j] * (1 - o[3]) + o[j] * o[3] for j in range(3))
            return res

        aL, aR = arm(dL, 'armL', 'handL', -1), arm(dR, 'armR', 'handR', 1)
        hd_rx = P.get('head_pitch', 0.0)
        hd_rz = P.get('head_yaw', 0.0) - 0.10 * amp * sp
        lk = P.get('look')
        if lk is not None and lk[1] > 0:
            rel = Minv @ Vector(lk[0]) - Vector((0, 0, 0.72))
            hd_rz += max(-1.35, min(1.35, atan2(-rel.x, rel.y))) * lk[1]
            hd_rx += max(-0.9, min(0.9, atan2(rel.z, hypot(rel.x, rel.y)))) * lk[1]
        A['rx'][i], A['ry'][i], A['rz'][i], A['psi'][i] = p.x, p.y, p.z, psi
        A['pz'][i] = pz
        A['pel_rz'][i] = pel_rz
        A['tor_rx'][i] = -lean
        A['tor_rz'][i] = tor_rz
        A['hd_rx'][i] = hd_rx
        A['hd_rz'][i] = hd_rz
        A['uaL_rx'][i], A['uaL_ry'][i], A['faL'][i] = aL
        A['uaR_rx'][i], A['uaR_ry'][i], A['faR'][i] = aR
        A['thL'][i], A['thR'][i], A['shL'][i], A['shR'][i] = thL, thR, shL, shR
    for idx, key in enumerate(('rx', 'ry', 'rz')):
        set_curve(ch['root'], "location", idx, ALLF, A[key])
    set_curve(ch['root'], "rotation_euler", 2, ALLF, A['psi'])
    set_curve(ch['pel'], "location", 2, ALLF, A['pz'])
    set_curve(ch['pel'], "rotation_euler", 2, ALLF, A['pel_rz'])
    set_curve(ch['tor'], "rotation_euler", 0, ALLF, A['tor_rx'])
    set_curve(ch['tor'], "rotation_euler", 2, ALLF, A['tor_rz'])
    set_curve(ch['head'], "rotation_euler", 0, ALLF, A['hd_rx'])
    set_curve(ch['head'], "rotation_euler", 2, ALLF, A['hd_rz'])
    for part, kx, ky in (('uaL', 'uaL_rx', 'uaL_ry'), ('uaR', 'uaR_rx', 'uaR_ry')):
        set_curve(ch[part], "rotation_euler", 0, ALLF, A[kx])
        set_curve(ch[part], "rotation_euler", 1, ALLF, A[ky])
    for part, key in (('faL', 'faL'), ('faR', 'faR'), ('thL', 'thL'), ('thR', 'thR'), ('shL', 'shL'), ('shR', 'shR')):
        set_curve(ch[part], "rotation_euler", 0, ALLF, A[key])


def bake_all(i0=0, i1=None):
    for ch in CHARS[i0:i1]:
        bake_char(ch)
    return len(CHARS[i0:i1])


def finish():
    # what is visible when
    show(CUP_H_INT, lambda t: t < T3)
    show(cup_root, lambda t: t >= T3)
    show(PRO_HAND, lambda t: T3 <= t < T4)
    show(DUO_HAND, lambda t: T3 <= t < T4 or t >= T7)
    show(OWN_HAND, lambda t: T4 + 0.55 <= t < T5)
    show(PH_TABLE['pro'], lambda t: t >= T4)
    show(PH_TABLE['duo'], lambda t: T4 <= t < T7)
    show(PH_TABLE['14'], lambda t: t >= T5)
    for tag in ("Pro", "Duo"):
        show(DEMO[tag], lambda t: t < T5)
        show(SOLD[tag], lambda t: t >= T7)
    for ob, tl in BAGS:
        if tl < 0:
            show(ob, lambda t, a=-1.0 - tl: t < a)
        else:
            show(ob, lambda t, a=tl: t >= a)
    set_curve(flash_d, "energy", 0, ALLF, [6.0 if abs(i * H - T_FLASH) < 0.07 else 0.0 for i in range(NF)])
    for idx in range(4):                                      # plaza sun for shot 1, store light after it
        set_curve(sun, "rotation_quaternion", idx, ALLF, [SUN_Q[0 if i * H < T2 else 1][idx] for i in range(NF)])
    for ob, lane, x0, v in VEHICLES:
        set_curve(ob, "location", 0, ALLF, [x0 + v * i * H for i in range(NF)])
        set_curve(ob, "location", 1, ALLF, [lane] * NF)

    report = {}
    for name, f0, f1, fn, clip, root, hfn in SHOTS:
        cd = bpy.data.cameras.new(PX + "Cam_" + name)
        cd.clip_start = clip
        cd.clip_end = 3000
        cd.sensor_width = 36
        cam = bpy.data.objects.new(PX + "Cam_" + name, cd)
        C_CAM.objects.link(cam)
        cam.parent = root
        cam.rotation_mode = 'QUATERNION'
        mk = scn.timeline_markers.new("Shot_" + name, frame=f0)
        mk.camera = cam
        if f0 == 1:
            scn.camera = cam
        frames, locs, quats, lenses = [], [], [], []
        st = {"frames": [f0, f1], "hero_in_frame": 0, "dist_min": 1e9, "dist_max": 0.0, "near_person": 1e9}
        qp = None
        for f in range(f0, f1 + 1):
            t = (f - 1) / FPS
            r = fn(t)
            cp, tg, lens = r[0], r[1], r[2]
            q = cam_orient(tg - cp, r[3] if len(r) > 3 else Z)
            if qp is not None and q.dot(qp) < 0:
                q.negate()
            qp = q
            frames.append(float(f))
            locs.append(cp)
            quats.append(q.copy())
            lenses.append(lens)
            hp = pos3(hfn(t)) + Vector((0, 0, 1.6))
            v = q.inverted() @ (hp - cp)
            dist = (hp - cp).length
            st["dist_min"] = min(st["dist_min"], dist)
            st["dist_max"] = max(st["dist_max"], dist)
            if v.z < 0 and abs(v.x / -v.z) < 18.0 / lens and abs(v.y / -v.z) < 18.0 / lens:
                st["hero_in_frame"] += 1
            if root is INT_ROOT and t < T4:
                for sp_ in SPOTS:
                    st["near_person"] = min(st["near_person"], hypot(cp.x - sp_.x, cp.y - sp_.y))
        for idx in range(3):
            set_curve(cam, "location", idx, frames, [p[idx] for p in locs])
        for idx in range(4):
            set_curve(cam, "rotation_quaternion", idx, frames, [q[idx] for q in quats])
        set_curve(cd, "lens", 0, frames, lenses)
        st["hero_in_frame"] = "%d/%d" % (st["hero_in_frame"], f1 - f0 + 1)
        for k_ in ("dist_min", "dist_max", "near_person"):
            st[k_] = round(st[k_], 2) if st[k_] < 1e8 else None
        report[name] = st
    scn.frame_set(1)
    return {"scene": scn.name, "objects": len(scn.objects), "characters": len(CHARS),
            "markers": [(m.name, m.frame, m.camera.name if m.camera else None) for m in scn.timeline_markers],
            "shots": report}


if DEFER:
    result = {"scene": scn.name, "objects": len(scn.objects), "characters": len(CHARS), "deferred": True}
else:
    bake_all()
    result = finish()
