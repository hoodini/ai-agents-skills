# previz_kit.py: a block-out previz toolkit for Blender 4.2+ / 5.x.
#
# A previz here is a rough animated scene: simple painted shapes, jointed dummies that walk and reach, readable
# signs, and cameras that cut on timeline markers. It is rendered to a short video that an AI video model then
# follows shot for shot. The kit is plain Python that a scene script loads into its own namespace:
#
#   KIT = r"C:\Users\User\.claude\skills\blender-previz\scripts\previz_kit.py"
#   exec(compile(open(KIT, encoding="utf-8").read(), KIT, "exec"), globals())
#   setup("Kiosk_Previz", "KS_", seconds=30)        # own scene, own name prefix: nothing else in the file is touched
#   ...build the set, add characters, add shots...
#   bake_all(); result = finish()
#
# The scene script itself is run in Blender through the MCP:
#   ns = {}; exec(compile(open(path, encoding="utf-8").read(), path, "exec"), ns); result = ns["result"]
#
# Conventions: metres, +Y is north, +Z is up, time in seconds, frames start at 1. A character faces +Y at psi = 0
# and psi turns it counter-clockwise seen from above. Everything the kit creates is named <prefix>...
# references/kit-api.md in the skill describes every function with examples.
import bpy, bmesh, math, os, random
from math import sin, cos, pi, radians, atan2, hypot, acos
from mathutils import Vector, Matrix

Z = Vector((0, 0, 1))
R90 = radians(90)
TEXTS, CHARS, SHOTS, SUN_KEYS = [], [], [], []
MESH_CACHE = {}
_look_n = [0]
_rl = random.Random(7)
wld = sun = sun_d = None


# ------------------------------------------------------------------ scene
def mkcoll(name):
    c = bpy.data.collections.new(PX + name)
    scn.collection.children.link(c)
    return c


def setup(scene, prefix, seconds=30.0, fps=24, size=(1080, 1080), seed=18, samples=16):
    """Create the previz scene (or empty it if it exists) and the kit's globals. Call it once, first.
    size is (width, height) in pixels: (1080, 1080), (1920, 1080) or (1080, 1920)."""
    global scn, PX, FPS, NF, H, ALLF, C_SET, C_PROPS, C_PEOPLE, C_CAM
    global M_PAINT, M_GLOW, M_GLASS, M_INK, M_RED, M_WHITE, M_GREY, F_BOLD, F_HAND, wld, sun, sun_d, _rl
    PX = prefix
    FPS = int(fps)
    NF = int(round(seconds * FPS))
    H = 1.0 / FPS
    ALLF = [float(f) for f in range(1, NF + 1)]
    random.seed(seed)
    _rl = random.Random(seed + 7)
    _look_n[0] = 0
    for reg in (TEXTS, CHARS, SHOTS, SUN_KEYS):
        reg.clear()
    MESH_CACHE.clear()
    wld = sun = sun_d = None

    scn = bpy.data.scenes.get(scene)
    if scn is None:
        scn = bpy.data.scenes.new(scene)
    else:
        for o in list(scn.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        for m in list(scn.timeline_markers):
            scn.timeline_markers.remove(m)
        for c in list(scn.collection.children):
            scn.collection.children.unlink(c)
    for _ in range(3):                                       # drop what the last build left behind
        for coll in (bpy.data.objects, bpy.data.collections, bpy.data.meshes, bpy.data.curves, bpy.data.materials,
                     bpy.data.cameras, bpy.data.lights, bpy.data.actions, bpy.data.worlds):
            for d in list(coll):
                if d.name.startswith(PX) and d.users == 0:
                    coll.remove(d)
    for w in bpy.context.window_manager.windows:
        w.scene = scn
    C_SET, C_PROPS, C_PEOPLE, C_CAM = mkcoll("Set"), mkcoll("Props"), mkcoll("People"), mkcoll("Cameras")

    scn.render.engine = 'BLENDER_EEVEE'
    scn.render.resolution_x, scn.render.resolution_y = int(size[0]), int(size[1])
    scn.render.resolution_percentage = 100
    scn.render.fps = FPS
    scn.render.image_settings.file_format = 'JPEG'
    scn.render.image_settings.quality = 92
    scn.frame_start = 1
    scn.frame_end = NF
    try:
        scn.eevee.taa_render_samples = samples
        scn.view_settings.view_transform = 'Standard'       # flat colours: the shapes are colour-coded
        scn.view_settings.look = 'None'
    except Exception:
        pass

    M_PAINT = paint_mat("Paint")                             # colour per face, from the 'shade' attribute
    M_GLOW = paint_mat("Glow", emit=1.0)                     # light boxes, screens, skylights: exact colour, no shading
    M_GLASS = paint_mat("Glass", alpha=0.20, rough=0.1)
    M_INK = flat_mat("Ink", (0.02, 0.02, 0.02))
    M_RED = flat_mat("RedInk", (0.85, 0.04, 0.04), 0.5)
    M_WHITE = flat_mat("WhiteInk", (1.0, 1.0, 1.0), 0.9)
    M_GREY = flat_mat("GreyInk", (0.35, 0.35, 0.37))
    F_BOLD = _font("arialbd.ttf", "seguisb.ttf")
    F_HAND = _font("segoepr.ttf", "Inkfree.ttf")
    return scn


def fr(t):
    """Frame number for a time in seconds."""
    return int(round(t * FPS)) + 1


def snap(t):
    """A time moved to the nearest frame boundary. Wrap every cut time in it (T2 = snap(5.6)): a character or
    prop that switches on `t >= T2` then changes on exactly the frame the camera cuts, not one frame late."""
    return round(t * FPS) / FPS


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


# ------------------------------------------------------------------ light
def sky(strength=0.70, horizon=(0.86, 0.87, 0.90), zenith=(0.36, 0.54, 0.86)):
    """A plain gradient sky that also fills the shadows. Lower `strength` if white surfaces burn out."""
    global wld
    wld = bpy.data.worlds.new(PX + "World")
    wld.use_nodes = True
    nt = wld.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    rmp = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs[2], rmp.inputs[0])
    rmp.color_ramp.elements[0].position = 0.0
    rmp.color_ramp.elements[0].color = (horizon[0], horizon[1], horizon[2], 1)
    rmp.color_ramp.elements[1].position = 0.6
    rmp.color_ramp.elements[1].color = (zenith[0], zenith[1], zenith[2], 1)
    nt.links.new(rmp.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = strength
    nt.links.new(bg.outputs[0], out.inputs[0])
    scn.world = wld
    return wld


def sun_light(direction=(0.33, 0.46, -0.82), energy=2.2, angle=2.0):
    """One sun for the whole scene; `direction` is the way the light travels. Outdoors a slanted sun gives
    readable shadows; indoors use an almost vertical one (0.08, -0.12, -0.99) and give the room shell
    shadow=False, so the sun reads as ceiling light and people keep a shadow under their feet."""
    global sun, sun_d
    sun_d = bpy.data.lights.new(PX + "Sun", 'SUN')
    sun_d.energy = energy
    sun_d.angle = radians(angle)
    sun = bpy.data.objects.new(PX + "Sun", sun_d)
    C_SET.objects.link(sun)
    d = Vector(direction).normalized()
    sun.rotation_mode = 'QUATERNION'
    sun.rotation_quaternion = (-d).to_track_quat('Z', 'Y')
    sun.location = (0, 0, 80)
    SUN_KEYS.clear()
    SUN_KEYS.append((0.0, d))
    return sun


def sun_from(t, direction):
    """From second t on (put it on a cut) the sun shines along another direction, e.g. when the film moves from
    a street to a room that is built elsewhere in the same scene."""
    SUN_KEYS.append((float(t), Vector(direction).normalized()))


def set_root(name, at=(0, 0, 0)):
    """An empty that one location hangs from. Build every location around its own origin and move the roots far
    apart (600 m is enough), then pass the root as parent to its meshes, characters and shots: the coordinates
    you write stay local to that location."""
    return empty(name, C_SET, at)


# ------------------------------------------------------------------ a few ready shapes
FACES = {'S': ((0, -1, 0), FACE_S), 'N': ((0, 1, 0), FACE_N), 'W': ((-1, 0, 0), FACE_W), 'E': ((1, 0, 0), FACE_E)}
_OPPOSITE = {'S': 'N', 'N': 'S', 'E': 'W', 'W': 'E'}


def sign_board(name, lines, centre, width, height, face='S', parent=None, coll=None, ink=None, both=False):
    """A white light-box panel with centred lines of text, readable from the side it faces ('S' = a viewer who
    stands south of it and looks north). lines: strings, or (string, weight) to make a line taller.
    both=True writes the text on the back as well. Call fit_texts() (finish() does) before measuring anything."""
    c = Vector(centre)
    coll = coll or C_SET
    g = PB(M_GLOW)
    if face in 'SN':
        g.box(c.x - width / 2, c.x + width / 2, c.y - 0.03, c.y + 0.03, c.z - height / 2, c.z + height / 2, (1, 1, 1))
    else:
        g.box(c.x - 0.03, c.x + 0.03, c.y - width / 2, c.y + width / 2, c.z - height / 2, c.z + height / 2, (1, 1, 1))
    g.obj(name + "_panel", coll, parent, shadow=False)
    items = [(l, 1.0) if isinstance(l, str) else l for l in lines]
    tot = float(sum(w for _, w in items))
    usable = height * 0.84
    for fc in ([face, _OPPOSITE[face]] if both else [face]):
        n, rot = FACES[fc]
        zz = c.z + usable / 2
        for i, (body, w) in enumerate(items):
            hh = usable * w / tot
            text("%s_%s_%d" % (name, fc, i), body, width * 0.88, hh * 0.62,
                 (c.x + n[0] * 0.036, c.y + n[1] * 0.036, zz - hh / 2), rot, ink or M_INK, coll, parent)
            zz -= hh


def tower(P, x0, x1, y0, y1, h, col, sides=('S',), glass=False, win=(0.13, 0.16, 0.21)):
    """A city block with rows of windows on the listed sides ('S', 'N', 'E', 'W')."""
    P.box(x0, x1, y0, y1, 0, h, col)
    step = 3.6
    for s in sides:
        for k in range(int((h - 5) / step)):
            z = 5.0 + k * step
            c = tone(col, 1.25) if glass else win
            zt = z + (0.12 if glass else 1.9)
            if s == 'S':
                P.box(x0 + 0.6, x1 - 0.6, y0 - 0.06, y0, z, zt, c)
            elif s == 'N':
                P.box(x0 + 0.6, x1 - 0.6, y1, y1 + 0.06, z, zt, c)
            elif s == 'E':
                P.box(x1, x1 + 0.06, y0 + 0.6, y1 - 0.6, z, zt, c)
            else:
                P.box(x0 - 0.06, x0, y0 + 0.6, y1 - 0.6, z, zt, c)


def tree(P, x, y, h=7.0, r=2.4, planter=True):
    """A street tree: trunk, two green blobs, an optional stone planter."""
    if planter:
        P.box(x - 1.1, x + 1.1, y - 1.1, y + 1.1, 0.0, 0.45, (0.62, 0.61, 0.58))
    P.limb((x, y, 0.0), (x, y, h * 0.6), 0.14, (0.30, 0.22, 0.15), 8)
    P.ell((x, y, h * 0.78), (r, r, r * 0.8), (0.24, 0.44, 0.22), 10, 6)
    P.ell((x + r * 0.4, y - r * 0.2, h * 0.9), (r * 0.6, r * 0.6, r * 0.5), (0.28, 0.50, 0.25), 8, 5)


def potted_tree(P, x, y):
    """An indoor tree in a round planter, about 4.5 m tall."""
    P.limb((x, y, 0), (x, y, 0.46), 1.05, (0.86, 0.85, 0.82), 20)
    P.limb((x, y, 0.46), (x, y, 0.5), 0.8, (0.25, 0.2, 0.16), 20)
    P.limb((x, y, 0.46), (x, y, 2.7), 0.09, (0.33, 0.25, 0.18), 8)
    P.ell((x, y, 3.5), (1.25, 1.25, 1.0), (0.22, 0.42, 0.22), 10, 6)
    P.ell((x + 0.4, y + 0.3, 4.1), (0.8, 0.8, 0.6), (0.27, 0.48, 0.25), 8, 5)


def table(P, cx, cy, sx, sy, h=0.92, col=(0.74, 0.58, 0.38)):
    """A slab table on two panel legs."""
    P.box(cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, h - 0.08, h, col)
    if sy >= sx:
        for yy in (cy - sy / 2 + 0.3, cy + sy / 2 - 0.3):
            P.box(cx - sx / 2 + 0.06, cx + sx / 2 - 0.06, yy - 0.04, yy + 0.04, 0, h - 0.08, tone(col, 0.88))
    else:
        for xx in (cx - sx / 2 + 0.3, cx + sx / 2 - 0.3):
            P.box(xx - 0.04, xx + 0.04, cy - sy / 2 + 0.06, cy + sy / 2 - 0.06, 0, h - 0.08, tone(col, 0.88))


def street_lamp(P, x, y, h=7.0, arm=(0.0, -1.6)):
    """A street lamp that reads as one: a thick post, a short arm and a round lantern. Thin bent lines get
    copied literally by video models (they came out as odd black poles), so keep lamps chunky."""
    P.limb((x, y, 0.0), (x, y, h), 0.13, (0.20, 0.22, 0.22), 10)
    P.limb((x, y, h), (x + arm[0], y + arm[1], h + 0.25), 0.08, (0.20, 0.22, 0.22), 8)
    P.ell((x + arm[0], y + arm[1], h + 0.05), (0.38, 0.38, 0.30), (0.96, 0.93, 0.78), 12, 8)


def vehicle(name, body, L=4.7, W=1.85, taxi=False, bus=False, parent=None):
    """A car, a taxi (roof light) or a bus; local +X is forward. Drive it with move(ob, fn)."""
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
    return v.obj(name, C_PROPS, parent)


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
# Yuval as a block-out dummy: black t-shirt with the logo blocks, jeans, white shoes, kippah, stubble, grey temples
LOOK_HERO = dict(id="hero", top=(0.03, 0.03, 0.035), low=(0.13, 0.20, 0.36), shoe=(0.93, 0.93, 0.93),
                 hair=(0.14, 0.13, 0.13), skin=SKINS[0], short=True, hat='kippah', stubble=True, logo=True, temples=True)


def random_look():
    _look_n[0] += 1
    return dict(id="p%d" % _look_n[0], top=_rl.choice(TOPS), low=_rl.choice(LOWS), shoe=_rl.choice(SHOES),
                hair=_rl.choice(HAIRS), skin=_rl.choice(SKINS), short=_rl.random() < 0.5, long=_rl.random() < 0.42,
                hat=('cap' if _rl.random() < 0.12 else None), beard=_rl.random() < 0.15)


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
    if hat == 'kippah':                                      # small knitted kippah, flat on the back of the crown
        def on_hair(r, k, up, n=16):                         # a point on the hair ellipsoid, r from the kippah's centre
            a = 2 * math.pi * k / n
            x, y = r * math.cos(a), -0.078 + r * math.sin(a)
            return (x, y, 0.15 + 0.11 * math.sqrt(1 - (x / 0.10) ** 2 - ((y + 0.018) / 0.112) ** 2) + up)
        beige, brown = (0.62, 0.49, 0.33), (0.26, 0.17, 0.10)
        for r0, r1, u0, u1, col in ((0.001, 0.015, 0.006, 0.006, beige), (0.015, 0.024, 0.006, 0.006, brown),
                                    (0.024, 0.038, 0.006, 0.005, beige), (0.038, 0.046, 0.005, -0.002, brown)):
            for k in range(16):
                h.poly((on_hair(r0, k, u0), on_hair(r1, k, u1), on_hair(r1, k + 1, u1), on_hair(r0, k + 1, u0)), col)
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


CHAR_NOTE = """Pose keys a character function may return for time t (all optional except 'pos'):
  pos (x, y[, z])        where the feet are, in the parent's space; the walk cycle comes from the distance moved
  psi                    heading in radians (0 faces +Y); left out, the body turns to face where it walks
  armL / armR            (upper arm rx, upper arm ry, elbow bend, weight 0..1): a pose by angles
  handL / handR          (Vector target in the parent's space, weight): the hand is put there with two-bone IK
  look                   (Vector target, weight): the head turns to it
  head_yaw, head_pitch   extra head turn, radians
  lean                   forward lean of the torso, radians;  tor_rz: torso twist
  crouch, jump, kneel    0..1 crouch, metres off the ground, 0..1 down on both knees"""


def look(id, top, low, shoe=(0.08, 0.08, 0.08), hair=(0.10, 0.09, 0.08), skin=None, **kw):
    """A colour-coded dummy look. id must be unique per look (meshes are cached by it). Extra flags:
    short=True (short sleeves), long=True (long hair), beard, stubble, temples (grey temples), logo (chest logo
    blocks), lanyard, hat='cap' or 'kippah'."""
    d = dict(id=id, top=top, low=low, shoe=shoe, hair=hair, skin=skin or SKINS[0])
    d.update(kw)
    return d


def add_char(name, K, fn, scale=1.0, parent=None, phase0=0.0):
    """A dummy with look K that follows fn(t) -> pose dict (see CHAR_NOTE). phase0 offsets the walk cycle so a
    crowd does not march in step. Returns the part dict: D['faR'] / D['faL'] are the forearms (parent a held prop
    to one, at about (0, 0.035, -0.37) for the hand), D['head'], D['tor'], D['root']."""
    D = make_dummy(name, K, scale, parent)
    D.update(fn=fn, scale=scale, phase0=phase0, name=name)
    CHARS.append(D)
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


# ------------------------------------------------------------------ bake
def set_curve(idb, path, index, frames, values):
    """Write one animation channel in bulk (linear keys). Writing a channel again replaces it."""
    ad = idb.animation_data or idb.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new(PX + "A_" + idb.name[len(PX):])
    fc = ad.action.fcurve_ensure_for_datablock(idb, path, index=index)
    n = len(frames)
    kp = fc.keyframe_points
    if len(kp):
        kp.clear()
    kp.add(n)
    co = [0.0] * (2 * n)
    co[0::2] = frames
    co[1::2] = values
    kp.foreach_set("co", co)
    kp.foreach_set("interpolation", [1] * n)                  # linear
    fc.update()


def pos3(P):
    p = P['pos']
    return Vector((p[0], p[1], p[2] if len(p) > 2 else 0.0))


def show(ob, test):
    """Visible on the frames where test(t) is true, hidden otherwise (baked into the scale, so it also hides
    children and survives a headless render). Use it for props that appear, change hands or vanish on a cut."""
    vals = [1.0 if test(i / FPS) else 0.0001 for i in range(NF)]
    for idx in range(3):
        set_curve(ob, "scale", idx, ALLF, vals)


def animate(idb, path, fn, index=0):
    """Bake any property from fn(t), e.g. animate(light.data, "energy", lambda t: 6.0 if abs(t - 16.05) < 0.07 else 0.0)."""
    set_curve(idb, path, index, ALLF, [fn(i / FPS) for i in range(NF)])


def move(ob, fn):
    """Bake an object's location from fn(t) -> (x, y, z) in its parent's space (cars, doors, thrown things)."""
    vals = [fn(i / FPS) for i in range(NF)]
    for idx in range(3):
        set_curve(ob, "location", idx, ALLF, [v[idx] for v in vals])


def arc(p0, p1, t0, t1, g=9.81):
    """A thrown thing: fn(t) -> Vector on a true parabola that leaves p0 at t0 and arrives at p1 at t1 (it stays
    at p0 before and at p1 after). Use it with move(), and for a camera or a look that follows the throw.
    A throw from hand to hand takes three copies of the prop: one parented to the thrower's forearm, one free
    (moved along the arc), one parented to the catcher's forearm, each shown for its part with show(). Measure
    both hand positions with where() after a bake so the arc starts and ends where the hands really are."""
    p0, p1 = Vector(p0), Vector(p1)
    T = float(t1 - t0)

    def fn(t):
        u = clamp01((t - t0) / T)
        s = u * T
        p = p0.lerp(p1, u)
        p.z += 0.5 * g * s * (T - s)
        return p
    return fn


def gait_leg(u, a, pz):
    """One leg of the walk at cycle position u (0..1, mid-swing at 0) and stride amount a, hips at height pz: thigh and shank
    angles. The foot stays planted on the ground for 58% of the cycle and rolls up on its toe, so the hips can travel level."""
    u = u % 1.0
    if 0.21 <= u < 0.79:
        k = (u - 0.21) / 0.58
        x, z = 0.33 - 0.75 * k, 0.055 - 0.015 * min(1.0, k * 6) + 0.10 * smooth(clamp01((k - 0.62) / 0.38))
    else:
        k = ((u - 0.79) % 1.0) / 0.42
        e = smooth(k)
        x, z = -0.42 + 0.75 * e, 0.14 - 0.085 * e + 0.05 * sin(pi * k)
    x, dz = x * a, pz - (0.04 + (z - 0.04) * a)
    d = min(hypot(x, dz), 0.938)
    knee = pi - acos(max(-1.0, min(1.0, (0.44 ** 2 + 0.50 ** 2 - d * d) / (2 * 0.44 * 0.50))))
    return atan2(x, dz) + acos(max(-1.0, min(1.0, (0.44 ** 2 + d * d - 0.50 ** 2) / (2 * 0.44 * d)))), -knee


def bake_char(ch):
    fn = ch['fn']
    sc = ch['scale']
    names = ('rx', 'ry', 'rz', 'psi', 'pz', 'pel_rz', 'tor_rx', 'tor_rz', 'hd_rx', 'hd_rz', 'uaL_rx', 'uaL_ry',
             'uaR_rx', 'uaR_ry', 'faL', 'faR', 'thL', 'thR', 'shL', 'shR')
    A = {k: [0.0] * NF for k in names}
    s = ch['phase0'] / (2 * pi)                               # walk cycles so far
    psi_prev = None
    p_prev = None
    for i in range(NF):
        t = i / FPS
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
        amp = min((v / (1.30 * sc)) ** 0.6, 1.08)
        s += v * H / (1.29 * sc * max(amp, 0.35))             # 1.29 m per cycle at a normal pace: long, calm steps
        ph = 2 * pi * s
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
        pz = 0.04 + reach
        w = 1.0 - clamp01(max(q, P.get('kneel', 0.0)) / 0.15)
        if w > 0:                                             # upright: planted feet, level hips (about 2 cm of rise and fall)
            hz = 0.970 - 0.026 * amp + 0.012 * amp * cos(2 * ph)
            gl, gr = gait_leg(s, amp, hz), gait_leg(s + 0.5, amp, hz)
            thL, shL = thL * (1 - w) + gl[0] * w, shL * (1 - w) + gl[1] * w
            thR, shR = thR * (1 - w) + gr[0] * w, shR * (1 - w) + gr[1] * w
            pz = pz * (1 - w) + hz * w
        pz += P.get('jump', 0.0)
        kn = P.get('kneel', 0.0)
        if kn > 0:                                            # down on both knees
            thL = thL * (1 - kn) + 0.14 * kn
            thR = thR * (1 - kn) + 0.14 * kn
            shL = shL * (1 - kn) - 1.74 * kn
            shR = shR * (1 - kn) - 1.74 * kn
            pz = pz * (1 - kn) + 0.56 * kn
        lean = P.get('lean', 0.0) + 0.02 * amp
        pel_rz = -0.03 * amp * sp
        tor_rz = 0.05 * amp * sp + P.get('tor_rz', 0.0)
        swing = 0.27 * amp * sp                               # arms hang and swing from the shoulder, elbows nearly still
        dL = (-swing, radians(8), 0.18 + 0.10 * amp * max(0.0, -sp))
        dR = (swing, -radians(8), 0.18 + 0.10 * amp * max(0.0, sp))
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
        hd_rz = P.get('head_yaw', 0.0) - 0.02 * amp * sp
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


# ------------------------------------------------------------------ cameras and shots
def rolled(d, up, roll):
    """`up` tipped by `roll` radians around the view direction d: return it as the 4th item of a camera function
    for a Dutch angle or a rolling shot (roll > 0 tips the camera clockwise)."""
    d = d.normalized()
    r = d.cross(up).normalized()
    u = r.cross(d)
    return u * cos(roll) + r * sin(roll)


def shot(name, start, fn, root=None, clip=0.1, subject=None):
    """A camera that is live from `start` (seconds) until the next shot starts; the cut is a timeline marker.
    fn(t) -> (position, target, lens_mm[, up[, clip_start]]) with t in seconds from the start of the film.
    Positions are in the space of `root` (a set_root, or None for the world). `up` (default +Z) is needed when
    the camera looks straight down or up, and for roll. `clip` is the near clip in metres: 0.02 for macro shots.
    subject: a character (from add_char) to count as 'in frame' in the report."""
    SHOTS.append(dict(name=str(name), start=float(start), fn=fn, root=root, clip=clip, subject=subject))


def finish():
    """Fit the texts, bake the sun switches and build the cameras with their markers. Returns a report:
    per shot the frame range, how many frames keep the subject in frame and the distance to it.
    It can be called again after the shot list changed: the old cameras are replaced."""
    if TEXTS:
        fit_texts()
    if sun is not None and len(SUN_KEYS) > 1:
        keys = sorted(SUN_KEYS, key=lambda k: k[0])
        qs = [(-d).to_track_quat('Z', 'Y') for _, d in keys]

        def q_at(t):
            j = 0
            for i, (tk, _) in enumerate(keys):
                if t >= tk - 1e-6:
                    j = i
            return qs[j]
        for idx in range(4):
            set_curve(sun, "rotation_quaternion", idx, ALLF, [q_at(i / FPS)[idx] for i in range(NF)])
    for m in list(scn.timeline_markers):
        scn.timeline_markers.remove(m)
    for o in list(C_CAM.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for cd in list(bpy.data.cameras):
        if cd.name.startswith(PX + "Cam_") and cd.users == 0:
            bpy.data.cameras.remove(cd)

    asp = scn.render.resolution_x / scn.render.resolution_y
    order = sorted(SHOTS, key=lambda s: s['start'])
    report = {}
    for i, S in enumerate(order):
        f0 = 1 if i == 0 else fr(S['start'])
        f1 = NF if i == len(order) - 1 else fr(order[i + 1]['start']) - 1
        name, fn, root = S['name'], S['fn'], S['root']
        cd = bpy.data.cameras.new(PX + "Cam_" + name)
        cd.clip_start = S['clip']
        cd.clip_end = 3000
        cd.sensor_width = 36
        cam = bpy.data.objects.new(PX + "Cam_" + name, cd)
        C_CAM.objects.link(cam)
        if root is not None:
            cam.parent = root
        cam.rotation_mode = 'QUATERNION'
        mk = scn.timeline_markers.new("Shot_" + name, frame=f0)
        mk.camera = cam
        if i == 0:
            scn.camera = cam
        subj = S['subject'] or (CHARS[0] if CHARS else None)
        sfn = subj['fn'] if isinstance(subj, dict) else subj
        frames, locs, quats, lenses, clips = [], [], [], [], []
        st = {"frames": [f0, f1], "subject_in_frame": 0, "dist_min": 1e9, "dist_max": 0.0}
        qp = None
        for f in range(f0, f1 + 1):
            t = (f - 1) / FPS
            r = fn(t)
            cp, tg, lens = Vector(r[0]), Vector(r[1]), float(r[2])
            up = r[3] if len(r) > 3 and r[3] is not None else Z
            q = cam_orient(tg - cp, up)
            if qp is not None and q.dot(qp) < 0:
                q.negate()
            qp = q
            frames.append(float(f))
            locs.append(cp)
            quats.append(q.copy())
            lenses.append(lens)
            clips.append(float(r[4]) if len(r) > 4 and r[4] is not None else S['clip'])
            if sfn is not None:
                hp = pos3(sfn(t)) + Vector((0, 0, 1.6))
                v = q.inverted() @ (hp - cp)
                dist = (hp - cp).length
                st["dist_min"] = min(st["dist_min"], dist)
                st["dist_max"] = max(st["dist_max"], dist)
                tx = 18.0 / lens if asp >= 1 else 18.0 / lens * asp
                ty = 18.0 / lens / asp if asp >= 1 else 18.0 / lens
                if v.z < 0 and abs(v.x / -v.z) < tx and abs(v.y / -v.z) < ty:
                    st["subject_in_frame"] += 1
        for idx in range(3):
            set_curve(cam, "location", idx, frames, [p[idx] for p in locs])
        for idx in range(4):
            set_curve(cam, "rotation_quaternion", idx, frames, [q[idx] for q in quats])
        set_curve(cd, "lens", 0, frames, lenses)
        if max(clips) - min(clips) > 1e-6:
            set_curve(cd, "clip_start", 0, frames, clips)
        st["subject_in_frame"] = "%d/%d" % (st["subject_in_frame"], f1 - f0 + 1)
        for k_ in ("dist_min", "dist_max"):
            st[k_] = round(st[k_], 2) if st[k_] < 1e8 else None
        report[name] = st
    scn.frame_set(1)
    return {"scene": scn.name, "frames": NF, "fps": FPS, "size": [scn.render.resolution_x, scn.render.resolution_y],
            "objects": len(scn.objects), "characters": len(CHARS),
            "markers": [(m.name, m.frame, m.camera.name if m.camera else None) for m in scn.timeline_markers],
            "shots": report}


# ------------------------------------------------------------------ looking at the result
def test_frames(out_dir, frames=None, pct=50):
    """Render stills for a quick look (four per shot unless `frames` is given) and return their paths.
    Tile them with scripts/sheet.sh and read the sheet before rendering the whole film."""
    os.makedirs(out_dir, exist_ok=True)
    marks = sorted(((m.frame, m.camera) for m in scn.timeline_markers), key=lambda x: x[0])
    if frames is None:
        frames = []
        for i, (f0, _) in enumerate(marks):
            f1 = (marks[i + 1][0] - 1) if i + 1 < len(marks) else NF
            frames += sorted({f0, f0 + (f1 - f0) // 3, f0 + 2 * (f1 - f0) // 3, f1})
    keep = (scn.render.resolution_percentage, scn.render.filepath)
    scn.render.resolution_percentage = pct
    paths = []
    for f in frames:
        scn.frame_set(f)
        scn.camera = [c for (m, c) in marks if m <= f][-1]
        scn.render.filepath = os.path.join(out_dir, "t_%04d.jpg" % f)
        bpy.ops.render.render(write_still=True, scene=scn.name)
        paths.append(scn.render.filepath)
    scn.render.resolution_percentage, scn.render.filepath = keep
    scn.frame_set(1)
    scn.camera = marks[0][1]
    return paths


def where(ob, frames, root=None):
    """Where an object really is on the given frames (after bake_all), minus the position of a set root: use it
    to line a camera up with something a dummy carries, since IK clamps a reach the arm cannot make."""
    out = {}
    base = root.matrix_world.translation.copy() if root is not None else Vector((0, 0, 0))
    for f in frames:
        scn.frame_set(f)
        bpy.context.view_layer.update()
        v = ob.matrix_world.translation - base
        out[f] = (round(v.x, 3), round(v.y, 3), round(v.z, 3))
    scn.frame_set(1)
    return out


def save_blend(path):
    """Write the previz scene, and only it, to its own .blend for the headless render. The file that is open in
    Blender is neither saved nor renamed, and other scenes in it are not copied along. The previz scene stays
    in the open session too, so it can be looked at there; it reaches the open file on disk only if the user
    saves that file himself."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    scn.frame_set(1)
    # absolute paths: a font path that is relative to the open file would point nowhere from the new file
    bpy.data.libraries.write(path, {scn}, path_remap='ABSOLUTE', fake_user=True)
    return path
