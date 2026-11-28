# NYC fighter-jet previz for Higgsfield (MAGI-2 / Seedance 2.5 video reference)
# Run inside Blender (through the Blender MCP). Builds its own scene "NYC_Jet_Previz":
# grey-box Manhattan grid, a low-poly fighter jet with a pilot dummy, three police
# helicopters, six cameras bound to timeline markers, 720 frames at 24 fps, 1:1.
import bpy, bmesh, math, random
from math import sin, cos, pi, radians, atan2, atan
from mathutils import Vector, Matrix, Quaternion

FPS = 24
SCENE_NAME = "NYC_Jet_Previz"
PX = "PZ_"
random.seed(11)
Z = Vector((0, 0, 1))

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
for coll in (bpy.data.collections, bpy.data.meshes, bpy.data.materials, bpy.data.cameras,
             bpy.data.lights, bpy.data.actions, bpy.data.worlds):
    for d in list(coll):
        if d.name.startswith(PX) and d.users == 0:
            coll.remove(d)

for w in bpy.context.window_manager.windows:
    w.scene = scn


def mkcoll(name):
    c = bpy.data.collections.new(PX + name)
    scn.collection.children.link(c)
    return c


C_CITY, C_JET, C_HELI, C_CAM = mkcoll("City"), mkcoll("Jet"), mkcoll("Police_Helis"), mkcoll("Cameras")

scn.render.engine = 'BLENDER_EEVEE'
scn.render.resolution_x = 1080
scn.render.resolution_y = 1080
scn.render.resolution_percentage = 100
scn.render.fps = FPS
scn.frame_start = 1
scn.frame_end = 720
try:
    scn.eevee.taa_render_samples = 16
    scn.view_settings.view_transform = 'Standard'
    scn.view_settings.look = 'None'
except Exception:
    pass


# ------------------------------------------------------------------ materials
def principled(m):
    m.use_nodes = True
    nt = m.node_tree
    b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b is None:
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        b = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(b.outputs[0], out.inputs[0])
    return nt, b


def mat_flat(name, color, rough=0.75, metallic=0.0, alpha=1.0):
    m = bpy.data.materials.new(PX + name)
    nt, b = principled(m)
    b.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metallic
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            pass
    return m


def nmath(nt, op, a, b=None):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def mat_building():
    m = bpy.data.materials.new(PX + "Building")
    nt, b = principled(m)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sp = nt.nodes.new("ShaderNodeSeparateXYZ")
    sn = nt.nodes.new("ShaderNodeSeparateXYZ")
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "shade"
    nt.links.new(geo.outputs["Position"], sp.inputs[0])
    nt.links.new(geo.outputs["Normal"], sn.inputs[0])
    px, py, pz = sp.outputs[0], sp.outputs[1], sp.outputs[2]
    colm = nmath(nt, 'GREATER_THAN', nmath(nt, 'FRACT', nmath(nt, 'DIVIDE', nmath(nt, 'ADD', px, py), 5.0)), 0.32)
    flrm = nmath(nt, 'GREATER_THAN', nmath(nt, 'FRACT', nmath(nt, 'DIVIDE', pz, 6.0)), 0.45)
    wall = nmath(nt, 'LESS_THAN', nmath(nt, 'ABSOLUTE', sn.outputs[2]), 0.5)
    msk = nmath(nt, 'MULTIPLY', nmath(nt, 'MULTIPLY', colm, flrm), wall)
    val = nmath(nt, 'MULTIPLY', at.outputs["Fac"], nmath(nt, 'SUBTRACT', 1.0, nmath(nt, 'MULTIPLY', msk, 0.45)))
    nt.links.new(val, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.8
    return m


def mat_ground():
    m = bpy.data.materials.new(PX + "Ground")
    nt, b = principled(m)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sp = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sp.inputs[0])
    px, py = sp.outputs[0], sp.outputs[1]
    ax = nmath(nt, 'MULTIPLY', nmath(nt, 'ABSOLUTE', nmath(nt, 'SUBTRACT', nmath(nt, 'FRACT', nmath(nt, 'ADD', nmath(nt, 'DIVIDE', px, 150.0), 0.5)), 0.5)), 150.0)
    ay = nmath(nt, 'MULTIPLY', nmath(nt, 'ABSOLUTE', nmath(nt, 'SUBTRACT', nmath(nt, 'FRACT', nmath(nt, 'ADD', nmath(nt, 'DIVIDE', py, 100.0), 0.5)), 0.5)), 100.0)
    dashy = nmath(nt, 'LESS_THAN', nmath(nt, 'FRACT', nmath(nt, 'DIVIDE', py, 14.0)), 0.5)
    dashx = nmath(nt, 'LESS_THAN', nmath(nt, 'FRACT', nmath(nt, 'DIVIDE', px, 14.0)), 0.5)
    ave_c = nmath(nt, 'LESS_THAN', ax, 0.3)
    ave_l = nmath(nt, 'MULTIPLY', nmath(nt, 'LESS_THAN', nmath(nt, 'ABSOLUTE', nmath(nt, 'SUBTRACT', ax, 8.0)), 0.22), dashy)
    st_c = nmath(nt, 'MULTIPLY', nmath(nt, 'LESS_THAN', ay, 0.25), dashx)
    line = nmath(nt, 'MAXIMUM', nmath(nt, 'MAXIMUM', ave_c, ave_l), st_c)
    val = nmath(nt, 'ADD', 0.30, nmath(nt, 'MULTIPLY', line, 0.5))
    nt.links.new(val, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.9
    return m


def mat_attr(name, rough=0.6):
    m = bpy.data.materials.new(PX + name)
    nt, b = principled(m)
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "shade"
    nt.links.new(at.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    return m


M_BLD = mat_building()
M_GROUND = mat_ground()
M_PAD = mat_flat("Sidewalk", (0.36, 0.36, 0.36))
M_WATER = mat_flat("Water", (0.16, 0.22, 0.3), rough=0.35)
M_LAND = mat_flat("FarLand", (0.3, 0.31, 0.3))
M_CAR = mat_attr("Cars")
M_JET = mat_flat("Jet", (0.09, 0.10, 0.12), rough=0.45, metallic=0.4)
M_GLASS = mat_flat("Canopy", (0.25, 0.4, 0.5), rough=0.1, alpha=0.14)
M_PILOT = mat_flat("PilotSuit", (0.42, 0.44, 0.36))
M_SKIN = mat_flat("PilotHead", (0.78, 0.66, 0.56))
M_DARK = mat_flat("Headset", (0.04, 0.04, 0.04))
M_HELI = mat_flat("Heli", (0.2, 0.24, 0.42), rough=0.5)
M_ROTOR = mat_flat("Rotor", (0.03, 0.03, 0.03))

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
w_ramp.color_ramp.elements[0].color = (0.82, 0.84, 0.86, 1)
w_ramp.color_ramp.elements[1].position = 0.6
w_ramp.color_ramp.elements[1].color = (0.33, 0.5, 0.8, 1)
wnt.links.new(w_ramp.outputs[0], w_bg.inputs[0])
w_bg.inputs[1].default_value = 0.5
wnt.links.new(w_bg.outputs[0], w_out.inputs[0])
scn.world = wld

sun_d = bpy.data.lights.new(PX + "Sun", 'SUN')
sun_d.energy = 3.2
sun_d.angle = radians(2.0)
sun = bpy.data.objects.new(PX + "Sun", sun_d)
C_CITY.objects.link(sun)
L_dir = Vector((0.35, 0.6, -0.72)).normalized()
sun.rotation_mode = 'QUATERNION'
sun.rotation_quaternion = (-L_dir).to_track_quat('Z', 'Y')
sun.location = (0, 0, 800)


# ------------------------------------------------------------------ mesh helpers
def add_box(bm, x0, x1, y0, y1, z0, z1, col=None, layer=None):
    v = [bm.verts.new(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                                   (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
    for q in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        f = bm.faces.new([v[i] for i in q])
        if layer is not None:
            for l in f.loops:
                l[layer] = col


def bm_obj(bm, name, mat, coll, parent=None, recalc=True):
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(PX + name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(PX + name, me)
    coll.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def cbox(bm, c, s, M=None):
    mat = Matrix.Translation(Vector(c)) @ Matrix.Diagonal((s[0], s[1], s[2], 1.0))
    if M is not None:
        mat = M @ mat
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def limb(bm, p0, p1, r, seg=8):
    p0 = Vector(p0)
    p1 = Vector(p1)
    d = p1 - p0
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation((p0 + p1) / 2) @ q.to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=d.length, matrix=M)


def ellipsoid(bm, c, s, u=14, v=8):
    M = Matrix.Translation(Vector(c)) @ Matrix.Diagonal((s[0], s[1], s[2], 1.0))
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0, matrix=M)


def prism(bm, pts, offset):
    a = [bm.verts.new(p) for p in pts]
    b = [bm.verts.new(Vector(p) + Vector(offset)) for p in pts]
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    n = len(pts)
    for i in range(n):
        bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))


def loft(bm, secs, n=14):
    rings = []
    for (y, hw, hh, zc) in secs:
        rings.append([bm.verts.new((hw * cos(2 * pi * i / n), y, zc + hh * sin(2 * pi * i / n))) for i in range(n)])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((r0[i], r0[(i + 1) % n], r1[(i + 1) % n], r1[i]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1][::-1])


def arch(bm, y, hw, z0, hh, r, seg=8):
    pts = [(hw * cos(pi * i / seg), y, z0 + hh * sin(pi * i / seg)) for i in range(seg + 1)]
    for p0, p1 in zip(pts, pts[1:]):
        limb(bm, p0, p1, r, 6)


# ------------------------------------------------------------------ city
AVE_P, ST_P, AVE_W, ST_W = 150.0, 100.0, 40.0, 20.0
K0, K1 = -6, 6
J0, J1 = -21, 23
X_MIN, X_MAX = K0 * AVE_P - 40, K1 * AVE_P + 40
Y_MIN, Y_MAX = J0 * ST_P - 40, J1 * ST_P + 40
BOXES = []

SPECIAL = {
    (1, 3): ("empire", 372), (-2, 6): ("slender", 425), (2, -4): ("slender", 400), (-3, -2): ("empire", 330),
    (0, 19): ("tower", 430), (-1, 20): ("tower", 400), (3, 10): ("slender", 410), (-4, 12): ("empire", 350),
    (2, 16): ("slender", 390), (-2, -10): ("empire", 340), (3, -12): ("slender", 380),
}

bmb = bmesh.new()
LB = bmb.loops.layers.float_color.new("shade")
bmp = bmesh.new()


def col(s):
    return (s, s, s, 1.0)


def bbox(x0, x1, y0, y1, z0, z1, shade):
    add_box(bmb, x0, x1, y0, y1, z0, z1, col(shade), LB)
    BOXES.append((x0, x1, y0, y1, z0, z1))


def height_at(cx, cy):
    core = max(0.0, 1.0 - math.hypot(cx / 800.0, (cy - 300.0) / 2100.0))
    h = random.lognormvariate(math.log(62.0), 0.42) * (0.75 + 1.9 * core)
    return max(28.0, min(h, 280.0))


def building(x0, x1, y0, y1, h, shade, kind="auto"):
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    w, d = (x1 - x0), (y1 - y0)
    if kind == "empire":
        z = 0.0
        for zt, fr in ((0.16, 1.0), (0.62, 0.7), (0.84, 0.48), (0.94, 0.3)):
            bbox(cx - w * fr / 2, cx + w * fr / 2, cy - d * fr / 2, cy + d * fr / 2, z, h * zt, shade)
            z = h * zt
        bbox(cx - 4, cx + 4, cy - 4, cy + 4, z, h, shade)
        bbox(cx - 1, cx + 1, cy - 1, cy + 1, h, h + 45, shade)
    elif kind == "slender":
        bbox(x0, x1, y0, y1, 0, 22, shade * 0.9)
        bbox(cx - 15, cx + 15, cy - 15, cy + 15, 22, h, shade)
    elif kind == "tower":
        bbox(x0, x1, y0, y1, 0, h * 0.78, shade)
        bbox(x0 + w * 0.18, x1 - w * 0.18, y0 + d * 0.18, y1 - d * 0.18, h * 0.78, h, shade)
        bbox(cx - 1.2, cx + 1.2, cy - 1.2, cy + 1.2, h, h + 40, shade)
    else:
        nt = 1 if h < 75 else random.choice((1, 2, 2, 3))
        fr = {1: (1.0,), 2: (0.62, 1.0), 3: (0.45, 0.76, 1.0)}[nt]
        z = 0.0
        for t in range(nt):
            bbox(x0, x1, y0, y1, z, h * fr[t], shade)
            z = h * fr[t]
            ix = (x1 - x0) * random.uniform(0.07, 0.15)
            iy = (y1 - y0) * random.uniform(0.07, 0.15)
            x0 += ix
            x1 -= ix
            y0 += iy
            y1 -= iy
        if random.random() < 0.45:
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            bbox(cx - 4, cx + 4, cy - 3, cy + 3, z, z + random.uniform(4, 9), shade * 0.85)


for k in range(K0, K1):
    for j in range(J0, J1):
        bx0 = k * AVE_P + AVE_W / 2
        bx1 = (k + 1) * AVE_P - AVE_W / 2
        by0 = j * ST_P + ST_W / 2
        by1 = (j + 1) * ST_P - ST_W / 2
        add_box(bmp, bx0, bx1, by0, by1, 0.0, 0.3)
        cxm, cym = (bx0 + bx1) / 2, (by0 + by1) / 2
        hero = k in (-1, 0)
        finale = hero and 18 <= j <= 20
        lx0, lx1, ly0, ly1 = bx0 + 3, bx1 - 3, by0 + 3, by1 - 3
        sp = SPECIAL.get((k, j))
        if sp:
            building(lx0, lx1, ly0, ly1, sp[1], random.uniform(0.55, 0.75), sp[0])
            continue
        n = random.choice((1, 2, 2, 3))
        W = lx1 - lx0
        cuts = [lx0]
        if n == 2:
            cuts.append(lx0 + W * random.uniform(0.4, 0.6))
        elif n == 3:
            cuts += [lx0 + W * random.uniform(0.28, 0.38), lx0 + W * random.uniform(0.62, 0.72)]
        cuts.append(lx1)
        for i in range(n):
            x0 = cuts[i] + (1.0 if i > 0 else 0.0)
            x1 = cuts[i + 1] - (1.0 if i < n - 1 else 0.0)
            y0 = ly0 + random.uniform(0, 5)
            y1 = ly1 - random.uniform(0, 5)
            h = height_at(cxm, cym)
            if hero:
                h = max(h, random.uniform(150, 278))
            if finale:
                h = random.uniform(285, 375)
            building(x0, x1, y0, y1, h, random.uniform(0.42, 0.8))

bm_obj(bmb, "City_Buildings", M_BLD, C_CITY, recalc=False)
bm_obj(bmp, "City_Sidewalks", M_PAD, C_CITY, recalc=False)

bmg = bmesh.new()
bmg.faces.new([bmg.verts.new(p) for p in ((X_MIN, Y_MIN, 0), (X_MAX, Y_MIN, 0), (X_MAX, Y_MAX, 0), (X_MIN, Y_MAX, 0))])
bm_obj(bmg, "City_Streets", M_GROUND, C_CITY, recalc=False)
bmw = bmesh.new()
bmw.faces.new([bmw.verts.new(p) for p in ((-12000, -12000, -2), (12000, -12000, -2), (12000, 12000, -2), (-12000, 12000, -2))])
bm_obj(bmw, "River", M_WATER, C_CITY, recalc=False)
bml = bmesh.new()
for sx in (1, -1):
    xs = sorted((sx * 1700, sx * 12000))
    bml.faces.new([bml.verts.new(p) for p in ((xs[0], -12000, -1), (xs[1], -12000, -1), (xs[1], 12000, -1), (xs[0], 12000, -1))])
bm_obj(bml, "Far_Shores", M_LAND, C_CITY, recalc=False)

# cars along the hero avenue and the cross street used in shot E
bmc = bmesh.new()
LC = bmc.loops.layers.float_color.new("shade")


def car(x, y, along_y=True, bus=False):
    Lg, Wd, Hh = (11.0, 2.6, 3.0) if bus else (4.6, 1.9, 1.25)
    c = (0.85, 0.6, 0.06, 1.0) if (not bus and random.random() < 0.4) else col(random.uniform(0.25, 0.75))
    hx, hy = (Wd / 2, Lg / 2) if along_y else (Lg / 2, Wd / 2)
    add_box(bmc, x - hx, x + hx, y - hy, y + hy, 0.3, 0.3 + Hh, c, LC)
    if not bus:
        add_box(bmc, x - hx * 0.85, x + hx * 0.85, y - hy * 0.5, y + hy * 0.5, 0.3 + Hh, 0.3 + Hh + 0.55, c, LC) if along_y else \
            add_box(bmc, x - hx * 0.5, x + hx * 0.5, y - hy * 0.85, y + hy * 0.85, 0.3 + Hh, 0.3 + Hh + 0.55, c, LC)


for lane in (-14, -10, -6, 6, 10, 14):
    y = Y_MIN + 60
    while y < Y_MAX - 60:
        y += random.uniform(8, 26)
        if lane == -14 and abs(y - 1400) < 9:
            continue
        car(lane, y, True, bus=random.random() < 0.06)
        if random.random() < 0.06:
            y += 8
for lane in (1495.5, 1504.5):
    x = -125.0
    while x < 430:
        x += random.uniform(8, 22)
        if abs(x) < 23:
            continue
        car(x, lane, False, bus=random.random() < 0.06)
bm_obj(bmc, "Cars", M_CAR, C_CITY, recalc=False)

# ------------------------------------------------------------------ jet (local: +Y forward, +Z up)
FUSE = [(8.0, 0.03, 0.03, 0.0), (7.0, 0.22, 0.20, 0.0), (5.5, 0.48, 0.42, 0.02), (4.2, 0.68, 0.60, 0.05),
        (2.5, 0.85, 0.75, 0.05), (0.5, 1.15, 0.80, 0.0), (-3.0, 1.35, 0.78, 0.0), (-6.5, 1.25, 0.70, 0.0),
        (-8.0, 1.05, 0.55, 0.0)]
bmj = bmesh.new()
loft(bmj, FUSE)
tz = math.tan(radians(18))
for sx in (1, -1):
    prism(bmj, [(sx * 1.1, 1.8, -0.13), (sx * 5.25, -2.6, -0.10), (sx * 5.25, -4.0, -0.10), (sx * 1.1, -4.6, -0.13)], (0, 0, 0.16))
    prism(bmj, [(sx * 0.7, 4.3, -0.05), (sx * 1.15, 1.8, -0.05), (sx * 0.7, 1.8, -0.05)], (0, 0, 0.1))
    prism(bmj, [(sx * 1.0, -5.6, -0.06), (sx * 3.3, -7.3, -0.05), (sx * 3.3, -8.2, -0.05), (sx * 1.0, -7.9, -0.06)], (0, 0, 0.12))
    prism(bmj, [(sx * (1.05 + (z - 0.55) * tz), y, z) for (y, z) in ((-4.6, 0.55), (-6.5, 3.3), (-7.6, 3.3), (-7.75, 0.55))], (sx * 0.14, 0, 0))
    limb(bmj, (sx * 0.62, -7.9, 0.0), (sx * 0.62, -8.8, 0.0), 0.47, 12)
    cbox(bmj, (sx * 1.02, 2.3, -0.42), (0.72, 2.6, 0.62))
    cbox(bmj, (sx * 5.32, -3.0, -0.05), (0.15, 2.7, 0.15))
cbox(bmj, (0, 3.82, 0.98), (0.92, 0.22, 0.34))          # glare shield / instrument panel
arch(bmj, 3.95, 0.6, 0.82, 0.93, 0.035)                 # windscreen bow
arch(bmj, 2.32, 0.58, 0.82, 0.90, 0.035)                # rear canopy hoop
cbox(bmj, (0, 2.52, 1.05), (0.5, 0.16, 1.0))            # ejection seat back / headrest
limb(bmj, (0.08, 3.42, 0.62), (0.08, 3.42, 0.94), 0.022, 6)   # stick
jet = bm_obj(bmj, "Jet", M_JET, C_JET)
jet.rotation_mode = 'QUATERNION'

bmk = bmesh.new()
ellipsoid(bmk, (0, 2.95, 0.95), (0.62, 1.95, 0.82), 16, 8)
bm_obj(bmk, "Jet_Canopy", M_GLASS, C_JET, parent=jet)

bmpi = bmesh.new()
cbox(bmpi, (0, 2.9, 0.98), (0.44, 0.26, 0.56))
cbox(bmpi, (0, 2.9, 1.24), (0.56, 0.24, 0.12))
limb(bmpi, (0, 2.93, 1.24), (0, 2.93, 1.36), 0.055)
limb(bmpi, (0.27, 2.92, 1.22), (0.33, 3.15, 0.95), 0.055)
limb(bmpi, (0.33, 3.15, 0.95), (0.08, 3.42, 0.94), 0.045)
limb(bmpi, (-0.27, 2.92, 1.22), (-0.36, 3.12, 0.95), 0.055)
limb(bmpi, (-0.36, 3.12, 0.95), (-0.34, 3.42, 0.95), 0.045)
bm_obj(bmpi, "Pilot_Body", M_PILOT, C_JET, parent=jet)

bmh = bmesh.new()
ellipsoid(bmh, (0, 0.01, 0.13), (0.095, 0.115, 0.125), 14, 10)
cbox(bmh, (0, 0.125, 0.11), (0.03, 0.05, 0.05))         # nose: shows where he is looking
head = bm_obj(bmh, "Pilot_Head", M_SKIN, C_JET, parent=jet)
head.location = (0, 2.93, 1.34)
head.rotation_mode = 'XYZ'
bmhs = bmesh.new()
for sx in (1, -1):
    limb(bmhs, (sx * 0.085, 0.0, 0.13), (sx * 0.135, 0.0, 0.13), 0.052, 10)
hp = [(0.11 * cos(pi * i / 8), 0.0, 0.13 + 0.145 * sin(pi * i / 8)) for i in range(9)]
for p0, p1 in zip(hp, hp[1:]):
    limb(bmhs, p0, p1, 0.014, 6)
limb(bmhs, (-0.11, 0.02, 0.09), (-0.035, 0.125, 0.045), 0.008, 6)
bm_obj(bmhs, "Pilot_Headset", M_DARK, C_JET, parent=head)


# ------------------------------------------------------------------ police helicopters (local: +Y forward)
def build_heli(idx):
    bm = bmesh.new()
    ellipsoid(bm, (0, 0.4, 0), (1.0, 2.3, 1.05), 12, 8)
    cbox(bm, (0, -4.2, 0.35), (0.3, 5.6, 0.35))
    cbox(bm, (0, -6.9, 0.95), (0.12, 0.8, 1.5))
    limb(bm, (0.18, -6.9, 1.1), (0.24, -6.9, 1.1), 0.75, 12)
    limb(bm, (0, 0, 0.9), (0, 0, 1.75), 0.12)
    for sx in (1, -1):
        cbox(bm, (sx * 0.95, 0.3, -1.35), (0.1, 3.4, 0.1))
        limb(bm, (sx * 0.6, 1.0, -0.7), (sx * 0.95, 1.0, -1.35), 0.05, 6)
        limb(bm, (sx * 0.6, -0.5, -0.7), (sx * 0.95, -0.5, -1.35), 0.05, 6)
    body = bm_obj(bm, "Heli_%d" % idx, M_HELI, C_HELI)
    body.rotation_mode = 'QUATERNION'
    br = bmesh.new()
    cbox(br, (0, 0, 0), (11.0, 0.34, 0.06))
    cbox(br, (0, 0, 0), (0.34, 11.0, 0.06))
    rot = bm_obj(br, "Heli_%d_Rotor" % idx, M_ROTOR, C_HELI, parent=body)
    rot.location = (0, 0, 1.78)
    rot.rotation_mode = 'XYZ'
    return body, rot


HELIS = [build_heli(i + 1) for i in range(3)]


# ------------------------------------------------------------------ animation math
def clamp01(t):
    return max(0.0, min(1.0, t))


def smooth(t):
    t = clamp01(t)
    return t * t * (3 - 2 * t)


def skey(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * smooth((t - t0) / (t1 - t0))
    return keys[-1][1]


class Path:
    """Catmull-Rom/Hermite spline through timed points, linear extrapolation outside."""

    def __init__(self, keys):
        self.k = [(t, Vector(p)) for t, p in keys]
        n = len(self.k)
        self.m = []
        for i in range(n):
            a = self.k[max(i - 1, 0)]
            b = self.k[min(i + 1, n - 1)]
            self.m.append((b[1] - a[1]) / (b[0] - a[0]))

    def __call__(self, t):
        k = self.k
        if t <= k[0][0]:
            return k[0][1] + self.m[0] * (t - k[0][0])
        if t >= k[-1][0]:
            return k[-1][1] + self.m[-1] * (t - k[-1][0])
        for i in range(len(k) - 1):
            t0, p0 = k[i]
            t1, p1 = k[i + 1]
            if t <= t1:
                h = t1 - t0
                u = (t - t0) / h
                h00 = 2 * u ** 3 - 3 * u ** 2 + 1
                h10 = u ** 3 - 2 * u ** 2 + u
                h01 = -2 * u ** 3 + 3 * u ** 2
                h11 = u ** 3 - u ** 2
                return p0 * h00 + self.m[i] * (h10 * h) + p1 * h01 + self.m[i + 1] * (h11 * h)


def fwd(fn, t, e=0.02):
    return (fn(t + e) - fn(t - e)).normalized()


def autobank(fn, t, gain=0.55, lim=radians(65)):
    e = 0.06
    f0 = fwd(fn, t - e)
    f1 = fwd(fn, t + e)
    d = (atan2(f1.y, f1.x) - atan2(f0.y, f0.x) + pi) % (2 * pi) - pi
    v = (fn(t + 0.02) - fn(t - 0.02)).length / 0.04
    b = -atan(v * (d / (2 * e)) / 9.81) * gain
    return max(-lim, min(lim, b))


def orient(f, up=Z, roll=0.0):
    """Jet/heli orientation: local +Y along f, local +Z towards up; roll > 0 = right wing down."""
    f = f.normalized()
    r = f.cross(up)
    if r.length < 1e-5:
        r = Vector((1, 0, 0))
    r.normalize()
    u = r.cross(f).normalized()
    q = Matrix((r, f, u)).transposed().to_quaternion()
    if roll:
        q = Quaternion(f, roll) @ q
    return q


def cam_orient(d, up=Z, roll=0.0):
    """Camera orientation: looks along d (local -Z), local +Y towards up."""
    d = d.normalized()
    r = d.cross(up)
    if r.length < 1e-5:
        r = Vector((1, 0, 0))
    r.normalize()
    u = r.cross(d).normalized()
    q = Matrix((r, u, -d)).transposed().to_quaternion()
    if roll:
        q = Quaternion(d, roll) @ q
    return q


def heli_q(yaw, pitch=0.0, roll=0.0):
    f = Vector((-sin(yaw) * cos(pitch), cos(yaw) * cos(pitch), sin(pitch)))
    return orient(f, Z, roll)


HIDE = [(Vector((0, 1500 + 30 * i, -300)), heli_q(0)) for i in range(3)]
BLOCKADE = [Vector((-10, -120, 84)), Vector((10, -120, 84)), Vector((0, -117, 98.5))]


# ---------------- Shot A: establishing, jet thunders over camera, rolls inverted, dives into the canyon
pA = Path([(0, (-18, -1560, 470)), (0.9, (-12, -1455, 468)), (1.6, (-8, -1372, 455)), (2.4, (-4, -1285, 400)),
           (3.2, (0, -1200, 315)), (4.0, (0, -1105, 215)), (4.6, (0, -1040, 163)), (5.0, (0, -992, 140)),
           (5.5, (0, -935, 125))])
camA = Path([(0, (30, -1500, 430)), (2, (26, -1425, 420)), (3.5, (16, -1265, 345)), (5, (8, -1095, 212))])


def shotA(t):
    jp = pA(t)
    roll = skey([(0, 0), (1.2, 0), (2.0, pi), (2.7, pi), (3.6, 2 * pi), (9, 2 * pi)], t)
    jq = orient(fwd(pA, t), Z, roll)
    cp = camA(t)
    tgt = Vector((0, -1150, 260)).lerp(jp, smooth((t - 0.35) / 1.1))
    cq = cam_orient(tgt - cp, Z)
    lens = skey([(0, 26), (1.2, 28), (5, 50)], t)
    hel = [(BLOCKADE[i] + Vector((0, 0, 0.5 * sin(1.5 * t + i))), heli_q(pi)) for i in range(3)]
    return jp, jq, cp, cq, lens, hel, (0, 0)


# ---------------- Shot B: chase cam down the avenue, knife-edge through the helicopter blockade
pB = Path([(-0.5, (6, -735, 98)), (0, (6, -680, 96)), (1, (-7, -570, 88)), (2, (6, -460, 81)), (3, (-5, -350, 85)),
           (4, (0, -242, 84)), (4.6, (0, -179, 84)), (5.15, (0, -120, 84)), (6, (3, -27, 90)), (6.5, (4, 28, 93))])


def shotB(t):
    jp = pB(t)
    man = skey([(0, 0), (4.3, 0), (4.8, pi / 2), (5.4, pi / 2), (5.9, 0)], t)
    roll = autobank(pB, t) * (1 - smooth((t - 3.5) / 0.5)) + man
    f = fwd(pB, t)
    jq = orient(f, Z, roll)
    dl = skey([(0, 0.42), (4, 0.38), (5.2, 0.30), (6, 0.26)], t)
    c0 = pB(t - dl)
    cp = Vector((c0.x * 0.45, c0.y, c0.z + 3.2))
    cq = cam_orient(jp + f * 6 + Z * 0.5 - cp, Z, roll * 0.3)
    hel = []
    turn = smooth((t - 5.3) / 0.9)
    for i in range(3):
        bob = Vector((0.3 * sin(1.3 * t + i), 0.3 * sin(0.9 * t + 2 * i), 0.6 * sin(1.7 * t + i * 2.1)))
        hel.append((BLOCKADE[i] + bob, heli_q(pi - 0.9 * turn * (1 if i != 1 else -1), 0.0, 0.05 * sin(2 * t + i))))
    return jp, jq, cp, cq, 28.0, hel, (0, 0)


# ---------------- Shot C: cockpit close-up, camera on the glare shield looking back at the pilot
pC = Path([(-0.5, (2, -15, 91)), (0, (2, 40, 92)), (1, (0, 150, 95)), (2, (-8, 260, 100)), (3, (7, 370, 104)),
           (4, (0, 480, 101)), (4.5, (0, 535, 100))])
CAM_C_LOCAL = Vector((0.12, 3.74, 1.47))
HEAD_LOCAL = Vector((0.0, 2.95, 1.42))


def shotC(t):
    jp = pC(t)
    roll = skey([(0, 0), (0.8, 0), (1.4, radians(-62)), (2.1, radians(-62)), (2.8, radians(68)), (3.4, radians(68)),
                 (4.0, radians(15))], t)
    f = fwd(pC, t)
    jq = orient(f, Z, roll)
    cl = CAM_C_LOCAL + Vector((0.006 * sin(31 * t), 0, 0.006 * sin(27 * t + 1)))
    cp = jp + jq @ cl
    cq = jq @ cam_orient(HEAD_LOCAL - CAM_C_LOCAL, Z)
    hel = []
    for i, (dx, dy, dz, s) in enumerate(((-14, -75, 10, 12), (16, -95, 16, 14), (2, -125, 24, 15))):
        hp_ = Vector((dx, jp.y + dy - s * t, jp.z + dz + 0.8 * sin(2 * t + i)))
        hel.append((hp_, heli_q(0.0, -0.2, 0.06 * sin(1.7 * t + i))))
    yaw = skey([(0, 0), (0.7, 0), (1.3, radians(38)), (2.0, radians(38)), (2.7, radians(-42)), (3.3, radians(-30)),
                (3.9, 0)], t)
    pitch = skey([(0, 0), (1.3, radians(6)), (2.7, radians(8)), (3.9, 0)], t)
    return jp, jq, cp, cq, 24.0, hel, (yaw, pitch)


# ---------------- Shot D: leading shot from the front, barrel roll and jink, helicopters chasing behind
def baseD(t):
    return Vector((0, 540 + 108 * t, 88))


def posD(t):
    b = baseD(t)
    s = clamp01((t - 0.9) / 2.0)
    phi = 2 * pi * (s - sin(2 * pi * s) / (2 * pi))
    R = 7.0
    off = Vector((-R * sin(phi), 0, R * (1 - cos(phi))))
    u = clamp01((t - 3.3) / 1.6)
    jx = -11.0 * sin(2 * pi * u) * sin(pi * u) ** 2
    up = 7.0 * smooth((t - 5.0) / 0.7)
    return b + off + Vector((jx, 0, up))


def shotD(t):
    jp = posD(t)
    s = clamp01((t - 0.9) / 2.0)
    phi = 2 * pi * (s - sin(2 * pi * s) / (2 * pi))
    roll = phi + autobank(posD, t, 0.6, radians(75)) * smooth((t - 3.1) / 0.25)
    jq = orient(fwd(posD, t), Z, roll)
    b = baseD(t)
    lead = skey([(0, 46), (3, 36), (5.0, 26), (5.5, 10), (6.0, -12)], t)
    cp = Vector((skey([(0, 7.5), (4.5, 6), (6, 3)], t), b.y + lead, skey([(0, 83), (5, 82), (6, 80)], t)))
    soft = b + (jp - b) * 0.6
    tgt = soft.lerp(Vector((0, b.y - 70, 98)), smooth((t - 5.25) / 0.45))
    cq = cam_orient(tgt - cp, Z)
    lens = skey([(0, 48), (3, 40), (5, 30), (6, 28)], t)
    hel = []
    for i, (dx, d0, s_, z_) in enumerate(((-15, 34, 16, 104), (14, 46, 18, 110), (0, 64, 20, 120))):
        hp_ = Vector((dx + 0.6 * sin(1.1 * t + i), b.y - (d0 + s_ * t), z_ + 1.0 * sin(1.6 * t + i)))
        hel.append((hp_, heli_q(0.0, -0.21, 0.08 * sin(1.3 * t + i))))
    return jp, jq, cp, cq, lens, hel, (0, 0)


# ---------------- Shot E: street level, jet screams overhead and knife-edge turns into a cross street
pE = Path([(-0.4, (5, 1219, 34)), (0, (5, 1255, 32)), (1.0, (5, 1345, 26)), (1.6, (5, 1400, 25)), (2.3, (6, 1462, 27)),
           (2.65, (17.7, 1490.3, 28)), (3.0, (46, 1502, 29)), (3.5, (95, 1502, 31)), (4.0, (148, 1501, 33)),
           (4.4, (190, 1501, 34))])
CAM_E = Vector((-15.5, 1400, 1.8))


def shotE(t):
    jp = pE(t)
    roll = skey([(0, 0), (1.9, 0), (2.35, radians(85)), (2.95, radians(85)), (3.4, 0)], t)
    jq = orient(fwd(pE, t), Z, roll)
    tgt = pE(t - 0.03).lerp(Vector((30, 1500, 62)), smooth((t - 3.0) / 0.6))
    cq = cam_orient(tgt - CAM_E, Z)
    lens = skey([(0, 40), (1.1, 22), (1.7, 18), (2.2, 28), (2.8, 44), (3.3, 44), (4, 34)], t)
    hel = []
    for i, (hx, tk, hz) in enumerate(((-6, 2.4, 62), (7, 2.7, 70), (0, 3.0, 78))):
        hel.append((Vector((hx, 1400 + 70 * (t - tk), hz)), heli_q(0.0, -0.22, 0.05 * sin(2 * t + i))))
    return jp, jq, CAM_E.copy(), cq, lens, hel, (0, 0)


# ---------------- Shot F: pull up and vertical climb out of the canyon, victory roll into the sky
F_V, F_R, F_YP, F_Z0, F_T1 = 100.0, 90.0, 1900.0, 62.0, 0.5
F_T2 = F_T1 + (pi / 2 * F_R) / F_V


def jetF(t):
    if t < F_T1:
        return Vector((0, F_YP - F_V * (F_T1 - t), F_Z0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    if t < F_T2:
        a = (t - F_T1) * F_V / F_R
        return (Vector((0, F_YP + F_R * sin(a), F_Z0 + F_R * (1 - cos(a)))), Vector((0, cos(a), sin(a))),
                Vector((0, -sin(a), cos(a))))
    return Vector((0, F_YP + F_R, F_Z0 + F_R + F_V * (t - F_T2))), Vector((0, 0, 1)), Vector((0, -1, 0))


def shotF(t):
    jp, f, up = jetF(t)
    roll = skey([(0, 0), (3.3, 0), (4.9, 2 * pi)], t)
    jq = orient(f, up, roll)
    cp = Vector((5, 1935, skey([(0, 200), (2.2, 225), (5, 325)], t)))
    lp = jetF(t - 0.04)[0]
    th = atan2(lp.z - cp.z, lp.y - cp.y)
    d = Vector((0, cos(th), sin(th)))
    u = Vector((0, -sin(th), cos(th)))
    cq = Matrix((Vector((1, 0, 0)), u, -d)).transposed().to_quaternion()
    lens = skey([(0, 55), (1.7, 34), (3.3, 30), (5, 75)], t)
    return jp, jq, cp, cq, lens, HIDE, (0, 0)


SHOTS = [("A", 1, 120, shotA, 0.5), ("B", 121, 264, shotB, 0.5), ("C", 265, 360, shotC, 0.03),
         ("D", 361, 504, shotD, 0.5), ("E", 505, 600, shotE, 0.3), ("F", 601, 720, shotF, 0.5)]


def inside_building(p, pad=0.0):
    for (x0, x1, y0, y1, z0, z1) in BOXES:
        if x0 - pad < p.x < x1 + pad and y0 - pad < p.y < y1 + pad and z0 < p.z < z1 + pad:
            return True
    return False


# ------------------------------------------------------------------ bake
prefs_edit = bpy.context.preferences.edit
old_interp = prefs_edit.keyframe_new_interpolation_type
prefs_edit.keyframe_new_interpolation_type = 'LINEAR'
report = {}
try:
    for name, f0, f1, fn, clip in SHOTS:
        cd = bpy.data.cameras.new(PX + "Cam_" + name)
        cd.clip_start = clip
        cd.clip_end = 20000
        cd.sensor_width = 36
        cam = bpy.data.objects.new(PX + "Cam_" + name, cd)
        C_CAM.objects.link(cam)
        cam.rotation_mode = 'QUATERNION'
        mk = scn.timeline_markers.new("Shot_" + name, frame=f0)
        mk.camera = cam
        if name == "A":
            scn.camera = cam
        stats = {"frames": [f0, f1], "in_frame": 0, "dist_min": 1e9, "dist_max": 0.0, "jet_hits": [], "cam_hits": []}
        for fr in range(f0, f1 + 1):
            t = (fr - f0) / FPS
            jp, jq, cp, cq, lens, hel, (yaw, pitch) = fn(t)
            jet.location = jp
            jet.rotation_quaternion = jq
            jet.keyframe_insert("location", frame=fr)
            jet.keyframe_insert("rotation_quaternion", frame=fr)
            cam.location = cp
            cam.rotation_quaternion = cq
            cam.keyframe_insert("location", frame=fr)
            cam.keyframe_insert("rotation_quaternion", frame=fr)
            cd.lens = lens
            cd.keyframe_insert("lens", frame=fr)
            for (hb, hr), (hp_, hq) in zip(HELIS, hel):
                hb.location = hp_
                hb.rotation_quaternion = hq
                hb.keyframe_insert("location", frame=fr)
                hb.keyframe_insert("rotation_quaternion", frame=fr)
            head.rotation_euler = (pitch, 0.0, yaw)
            head.keyframe_insert("rotation_euler", frame=fr)
            # sanity stats
            v = cq.inverted() @ (jp - cp)
            dist = (jp - cp).length
            stats["dist_min"] = min(stats["dist_min"], dist)
            stats["dist_max"] = max(stats["dist_max"], dist)
            if v.z < 0:
                tn = 18.0 / lens
                if abs(v.x / -v.z) < tn and abs(v.y / -v.z) < tn:
                    stats["in_frame"] += 1
            if inside_building(jp, 2.0):
                stats["jet_hits"].append(fr)
            if inside_building(cp, 0.5):
                stats["cam_hits"].append(fr)
        stats["in_frame"] = "%d/%d" % (stats["in_frame"], f1 - f0 + 1)
        stats["dist_min"] = round(stats["dist_min"], 1)
        stats["dist_max"] = round(stats["dist_max"], 1)
        stats["jet_hits"] = stats["jet_hits"][:12]
        stats["cam_hits"] = stats["cam_hits"][:12]
        report[name] = stats
    for i, (hb, hr) in enumerate(HELIS):
        hr.rotation_euler = (0, 0, 0)
        hr.keyframe_insert("rotation_euler", frame=1)
        hr.rotation_euler = (0, 0, radians(37.0) * 719)
        hr.keyframe_insert("rotation_euler", frame=720)
finally:
    prefs_edit.keyframe_new_interpolation_type = old_interp

scn.frame_set(1)
result = {"scene": scn.name, "objects": len(scn.objects), "building_boxes": len(BOXES),
          "markers": [(m.name, m.frame, m.camera.name if m.camera else None) for m in scn.timeline_markers],
          "shots": report}
