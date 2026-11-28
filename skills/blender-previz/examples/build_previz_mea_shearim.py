# Mea Shearim walk previz for Higgsfield (MAGI-2 video reference)
# Run inside Blender through the Blender MCP:
#   ns = {}; exec(compile(open(path, encoding="utf-8").read(), path, "exec"), ns); result = ns["result"]
# Builds its own scene "MeaShearim_Previz": a block-out street and a small square, a falafel stand,
# a tefillin stand, a van with loudspeakers, jointed dummies with a procedural walk and dance,
# six cameras bound to timeline markers, 720 frames at 24 fps, 1:1.
import bpy, bmesh, math, random
from math import sin, cos, pi, radians, atan2
from mathutils import Vector, Matrix, Quaternion

FPS = 24
NF = 720
SCENE_NAME = "MeaShearim_Previz"
PX = "MS_"
BEAT = 2.2                      # dance bounces per second
random.seed(26)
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
for _ in range(3):
    for coll in (bpy.data.objects, bpy.data.collections, bpy.data.meshes, bpy.data.materials, bpy.data.cameras,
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


C_ENV, C_PROPS, C_PEOPLE, C_CAM = mkcoll("Street"), mkcoll("Props"), mkcoll("People"), mkcoll("Cameras")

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

# ------------------------------------------------------------------ one material, colour per face
M_PAINT = bpy.data.materials.new(PX + "Paint")
M_PAINT.use_nodes = True
_nt = M_PAINT.node_tree
_b = next((n for n in _nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
if _b is None:
    _nt.nodes.clear()
    _out = _nt.nodes.new("ShaderNodeOutputMaterial")
    _b = _nt.nodes.new("ShaderNodeBsdfPrincipled")
    _nt.links.new(_b.outputs[0], _out.inputs[0])
_at = _nt.nodes.new("ShaderNodeAttribute")
_at.attribute_name = "shade"
_nt.links.new(_at.outputs["Color"], _b.inputs["Base Color"])
_b.inputs["Roughness"].default_value = 0.85


class PB:
    """Painted bmesh: every primitive takes a colour, stored in the 'shade' colour attribute."""

    def __init__(self):
        self.bm = bmesh.new()
        self.L = self.bm.loops.layers.float_color.new("shade")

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
        me.materials.append(M_PAINT)
        return me

    def obj(self, name, coll, parent=None):
        ob = bpy.data.objects.new(PX + name, self.mesh(name))
        coll.objects.link(ob)
        if parent is not None:
            ob.parent = parent
        return ob


def tone(c, k):
    return (c[0] * k, c[1] * k, c[2] * k)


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
w_ramp.color_ramp.elements[0].color = (0.86, 0.85, 0.84, 1)
w_ramp.color_ramp.elements[1].position = 0.6
w_ramp.color_ramp.elements[1].color = (0.36, 0.52, 0.82, 1)
wnt.links.new(w_ramp.outputs[0], w_bg.inputs[0])
w_bg.inputs[1].default_value = 0.85
wnt.links.new(w_bg.outputs[0], w_out.inputs[0])
scn.world = wld

sun_d = bpy.data.lights.new(PX + "Sun", 'SUN')
sun_d.energy = 3.0
sun_d.angle = radians(2.0)
sun = bpy.data.objects.new(PX + "Sun", sun_d)
C_ENV.objects.link(sun)
L_dir = Vector((0.30, 0.50, -0.81)).normalized()      # light travels this way: high sun from the south-west
sun.rotation_mode = 'QUATERNION'
sun.rotation_quaternion = (-L_dir).to_track_quat('Z', 'Y')
sun.location = (0, 0, 60)

shop_ld = bpy.data.lights.new(PX + "ShopLight", 'POINT')
shop_ld.energy = 60
shop_ld.color = (1.0, 0.9, 0.75)
shop_l = bpy.data.objects.new(PX + "ShopLight", shop_ld)
C_ENV.objects.link(shop_l)
shop_l.location = (5.9, 16.5, 2.6)

# ------------------------------------------------------------------ street block-out
ENV = PB()
STONES = [(0.80, 0.74, 0.62), (0.76, 0.70, 0.58), (0.84, 0.78, 0.66), (0.72, 0.67, 0.57), (0.78, 0.73, 0.64)]
AWN = [(0.62, 0.30, 0.26), (0.30, 0.42, 0.36), (0.36, 0.42, 0.56), (0.78, 0.72, 0.60), (0.55, 0.50, 0.44)]
CLOTH = [(0.95, 0.95, 0.93), (0.88, 0.90, 0.95), (0.93, 0.88, 0.82), (0.60, 0.68, 0.80), (0.86, 0.86, 0.86),
         (0.25, 0.25, 0.28), (0.95, 0.95, 0.93)]
WIN = (0.10, 0.12, 0.16)
TRIM = (0.55, 0.52, 0.47)
RAIL = (0.16, 0.16, 0.17)
POSTER = (0.93, 0.92, 0.86)
ASPHALT = (0.30, 0.30, 0.31)
SIDEWALK = (0.52, 0.50, 0.47)
PAVE = (0.62, 0.58, 0.50)
BOXES = []                       # building volumes, for the camera sanity check
ROWS = {'L': [], 'R': []}        # (y0, y1, height) of the main-street rows


def facade(x0, x1, y0, y1, h, side, ground='mix', balconies=0.4):
    """Dress one wall of a building box: shops, doors, wall posters, windows, balconies with laundry."""
    if side == 'E':
        o, t, n, L = Vector((x1, y0, 0)), Vector((0, 1, 0)), Vector((1, 0, 0)), y1 - y0
    elif side == 'W':
        o, t, n, L = Vector((x0, y0, 0)), Vector((0, 1, 0)), Vector((-1, 0, 0)), y1 - y0
    elif side == 'N':
        o, t, n, L = Vector((x0, y1, 0)), Vector((1, 0, 0)), Vector((0, 1, 0)), x1 - x0
    else:
        o, t, n, L = Vector((x0, y0, 0)), Vector((1, 0, 0)), Vector((0, -1, 0)), x1 - x0

    def fb(u0, u1, z0, z1, out, col, inn=0.02):
        a = o + t * u0 - n * inn
        b = o + t * u1 + n * out
        ENV.box(min(a.x, b.x), max(a.x, b.x), min(a.y, b.y), max(a.y, b.y), z0, z1, col)

    def fq(pts, col):
        ENV.poly([o + t * u + n * d + Z * z for (u, z, d) in pts], col)

    nb = max(1, int(round(L / 3.0)))
    bw = L / nb
    floors = max(0, int(round((h - 3.6) / 3.0)))
    for i in range(nb):
        u0 = i * bw
        uc = u0 + bw / 2
        kind = ground if ground != 'mix' else random.choice(('shop', 'shop', 'door', 'wall'))
        if kind == 'shop':
            w = bw - 0.8
            fb(uc - w / 2, uc + w / 2, 0.15, 2.6, 0.03, (0.09, 0.09, 0.11))
            fb(uc - w / 2, uc + w / 2, 0.15, 0.85, 0.07, tone(TRIM, random.uniform(0.7, 1.1)))
            fq([(uc - w / 2 - 0.15, 2.98, 0.0), (uc + w / 2 + 0.15, 2.98, 0.0), (uc + w / 2 + 0.15, 2.58, 1.05),
                (uc - w / 2 - 0.15, 2.58, 1.05)], random.choice(AWN))
            fb(uc - w / 2, uc + w / 2, 3.05, 3.45, 0.05, tone(random.choice(AWN), 1.25))
        elif kind == 'door':
            fb(uc - 0.55, uc + 0.55, 0.15, 2.35, 0.03, (0.20, 0.27, 0.30))
            fb(uc - 0.75, uc + 0.75, 0.0, 0.15, 0.5, TRIM)
        if kind in ('door', 'wall'):
            for k in range(random.randint(2, 6)):
                pu = random.uniform(u0 + 0.15, u0 + bw - 0.6)
                if kind == 'door' and abs(pu + 0.21 - uc) < 0.85:
                    continue
                pz = random.uniform(1.0, 2.3)
                fb(pu, pu + 0.42, pz, pz + 0.6, 0.02, tone(POSTER, random.uniform(0.85, 1.0)))
                fb(pu + 0.05, pu + 0.37, pz + 0.44, pz + 0.53, 0.025, (0.12, 0.12, 0.12))
                fb(pu + 0.05, pu + 0.37, pz + 0.26, pz + 0.30, 0.025, (0.35, 0.35, 0.35))
                fb(pu + 0.05, pu + 0.37, pz + 0.14, pz + 0.18, 0.025, (0.35, 0.35, 0.35))
        for fl in range(floors):
            zb = 3.6 + fl * 3.0
            if zb + 2.3 > h:
                break
            ww = 1.05
            fb(uc - ww / 2, uc + ww / 2, zb + 0.55, zb + 1.95, 0.03, WIN)
            fb(uc - ww / 2 - 0.1, uc + ww / 2 + 0.1, zb + 0.45, zb + 0.55, 0.1, TRIM)
            r = random.random()
            if r < balconies:
                bwid = min(bw - 0.5, 2.5)
                ua, ub = uc - bwid / 2, uc + bwid / 2
                fb(ua, ub, zb, zb + 0.12, 1.0, TRIM)
                fb(uc - 0.45, uc + 0.45, zb + 0.12, zb + 2.1, 0.03, WIN)
                fb(ua, ub, zb + 1.02, zb + 1.07, 1.0, RAIL, inn=-0.95)
                fb(ua, ua + 0.04, zb + 1.02, zb + 1.07, 1.0, RAIL)
                fb(ub - 0.04, ub, zb + 1.02, zb + 1.07, 1.0, RAIL)
                k = ua
                while k < ub:
                    fb(k, k + 0.03, zb + 0.12, zb + 1.02, 1.0, RAIL, inn=-0.97)
                    k += 0.28
                for sd in (ua, ub - 0.03):
                    for d in (0.33, 0.66):
                        fb(sd, sd + 0.03, zb + 0.12, zb + 1.02, d + 0.03, RAIL, inn=-d)
                if random.random() < 0.7:
                    k = ua + 0.1
                    while k < ub - 0.6:
                        cw = random.uniform(0.35, 0.6)
                        fb(k, k + cw, zb + random.uniform(0.3, 0.6), zb + 1.05, 1.045, random.choice(CLOTH), inn=-1.02)
                        k += cw + random.uniform(0.05, 0.4)
            elif r < balconies + 0.3:
                sc = random.choice(((0.30, 0.42, 0.40), (0.36, 0.40, 0.50), (0.50, 0.44, 0.36)))
                fb(uc - ww / 2 - 0.5, uc - ww / 2, zb + 0.55, zb + 1.95, 0.06, sc)
                fb(uc + ww / 2, uc + ww / 2 + 0.5, zb + 0.55, zb + 1.95, 0.06, sc)
            elif r < balconies + 0.45:
                fb(uc + 0.6, uc + 1.25, zb + 0.0, zb + 0.42, 0.32, (0.82, 0.82, 0.80))


def roof_junk(x0, x1, y0, y1, z, n=None):
    for k in range(random.randint(1, 3) if n is None else n):
        cx = random.uniform(x0 + 1.4, x1 - 2.2)
        cy = random.uniform(y0 + 1.4, y1 - 1.4)
        ENV.box(cx - 0.45, cx + 0.45, cy - 0.45, cy + 0.45, z, z + 0.5, (0.40, 0.40, 0.42))
        ENV.limb((cx, cy, z + 0.5), (cx, cy, z + 1.6), 0.42, (0.93, 0.93, 0.93), 12)
        ENV.poly([(cx + 0.6, cy - 0.9, z + 0.25), (cx + 1.6, cy - 0.9, z + 0.25), (cx + 1.6, cy + 0.9, z + 1.05),
                  (cx + 0.6, cy + 0.9, z + 1.05)], (0.10, 0.14, 0.24))


def building(x0, x1, y0, y1, h, sides=(), ground='mix', balconies=0.4):
    st = tone(random.choice(STONES), random.uniform(0.92, 1.05))
    ENV.box(x0, x1, y0, y1, 0.0, h, st)
    ENV.box(x0 - 0.12, x1 + 0.12, y0 - 0.12, y1 + 0.12, h, h + 0.3, tone(st, 0.9))
    BOXES.append((x0, x1, y0, y1, 0.0, h + 0.3))
    for s in sides:
        facade(x0, x1, y0, y1, h, s, ground, balconies)
    roof_junk(x0, x1, y0, y1, h + 0.3)


def falafel_building(y0, y1):
    h = 10.0
    st = tone(STONES[2], 1.0)
    x0, x1 = 4.5, 14.0
    ra, rb, rd, rh = 14.3, 18.7, 7.6, 2.95                      # recess: y range, depth, height
    ENV.box(x0, x1, y0, y1, rh, h, st)
    ENV.box(x0, x1, y0, ra, 0, rh, st)
    ENV.box(x0, x1, rb, y1, 0, rh, st)
    ENV.box(rd, x1, ra, rb, 0, rh, st)
    ENV.box(x0 - 0.12, x1 + 0.12, y0 - 0.12, y1 + 0.12, h, h + 0.3, tone(st, 0.9))
    BOXES.append((x0, x1, y0, ra, 0.0, h + 0.3))
    BOXES.append((x0, x1, rb, y1, 0.0, h + 0.3))
    ENV.box(x0, rd, ra, rb, 0.0, 0.15, (0.5, 0.5, 0.5))
    ENV.poly([(x0, ra, rh), (rd, ra, rh), (rd, rb, rh), (x0, rb, rh)], (0.85, 0.85, 0.82))
    ENV.box(rd - 0.04, rd, ra, rb, 0.15, rh, (0.88, 0.88, 0.84))
    for k, c in enumerate(((0.85, 0.30, 0.20), (0.95, 0.80, 0.25), (0.30, 0.50, 0.30))):
        ENV.box(rd - 0.08, rd - 0.04, ra + 0.4 + k * 1.35, ra + 1.5 + k * 1.35, 1.9, 2.6, c)
    ENV.box(rd - 0.6, rd - 0.04, ra + 0.3, rb - 0.3, 0.15, 1.0, (0.70, 0.70, 0.72))
    ENV.box(rd - 0.55, rd - 0.1, ra + 0.6, ra + 1.3, 1.0, 1.35, (0.30, 0.30, 0.32))
    # street-front counter with salad trays, pitas and a shawarma spit
    ENV.box(3.95, 4.55, 14.6, 17.9, 0.15, 1.15, (0.86, 0.84, 0.78))
    ENV.box(3.90, 4.60, 14.55, 17.95, 1.15, 1.20, (0.35, 0.33, 0.32))
    cols = [(0.75, 0.15, 0.12), (0.25, 0.55, 0.20), (0.92, 0.90, 0.85), (0.85, 0.70, 0.20), (0.50, 0.20, 0.40),
            (0.90, 0.50, 0.15)]
    for k in range(6):
        ENV.box(4.0, 4.25, 15.55 + k * 0.30, 15.80 + k * 0.30, 1.2, 1.28, cols[k])
    for k in range(4):
        ENV.limb((4.4, 17.6, 1.2 + k * 0.03), (4.4, 17.6, 1.23 + k * 0.03), 0.12, (0.87, 0.75, 0.52), 10)
    ENV.limb((4.25, 15.05, 1.2), (4.25, 15.05, 2.10), 0.02, (0.6, 0.6, 0.6), 6)
    ENV.limb((4.25, 15.05, 1.3), (4.25, 15.05, 1.98), 0.13, (0.55, 0.32, 0.18), 10, r2=0.20)
    ENV.box(4.42, 4.5, 14.8, 15.3, 1.2, 2.05, (0.45, 0.45, 0.47))
    n = 10
    sw = (18.9 - 14.1) / n
    for k in range(n):
        ya = 14.1 + k * sw
        ac = (0.80, 0.16, 0.14) if k % 2 == 0 else (0.94, 0.93, 0.90)
        ENV.poly([(4.5, ya, 3.15), (4.5, ya + sw, 3.15), (3.2, ya + sw, 2.75), (3.2, ya, 2.75)], ac)
        ENV.poly([(3.2, ya, 2.75), (3.2, ya + sw, 2.75), (3.2, ya + sw, 2.42), (3.2, ya, 2.42)], ac)
    ENV.box(4.38, 4.5, 14.3, 18.7, 3.2, 4.0, (0.95, 0.78, 0.18))
    ENV.box(4.35, 4.38, 15.0, 18.0, 3.4, 3.8, (0.62, 0.10, 0.08))
    ENV.box(3.3, 4.5, 19.0, 19.08, 2.45, 3.15, (0.95, 0.78, 0.18))
    ENV.box(3.45, 4.35, 18.98, 19.10, 2.62, 2.98, (0.62, 0.10, 0.08))
    facade(x0, x1, y0, y1, h, 'W', ground='none', balconies=0.0)
    roof_junk(x0, x1, y0, y1, h + 0.3, 2)
    ROWS['R'].append((y0, y1, h))


def chabad_stand():
    Wt = (0.94, 0.94, 0.92)
    ENV.box(-2.9, -2.2, 29.0, 30.4, 0.72, 0.76, Wt)
    for (x, y) in ((-2.85, 29.05), (-2.25, 29.05), (-2.85, 30.35), (-2.25, 30.35)):
        ENV.box(x - 0.02, x + 0.02, y - 0.02, y + 0.02, 0, 0.72, (0.5, 0.5, 0.5))
    ENV.box(-2.21, -2.19, 29.0, 30.4, 0.30, 0.76, (0.16, 0.22, 0.50))
    for k in range(4):
        y = 29.2 + k * 0.22
        ENV.box(-2.50, -2.43, y, y + 0.07, 0.76, 0.83, (0.03, 0.03, 0.03))
        ENV.box(-2.62, -2.33, y + 0.025, y + 0.045, 0.76, 0.775, (0.03, 0.03, 0.03))
    for k, c in enumerate(((0.45, 0.10, 0.10), (0.10, 0.15, 0.40), (0.30, 0.20, 0.10))):
        ENV.box(-2.78, -2.56, 30.02 + k * 0.02, 30.3, 0.76 + k * 0.04, 0.80 + k * 0.04, c)
    ENV.box(-2.45, -2.30, 30.15, 30.30, 0.76, 0.95, (0.15, 0.30, 0.70))
    # roll-up banner, facing the street
    ENV.box(-3.00, -2.96, 27.0, 27.85, 0.12, 2.1, (0.96, 0.92, 0.72))
    ENV.box(-2.96, -2.94, 27.08, 27.77, 1.55, 1.95, (0.14, 0.20, 0.50))
    for k in range(4):
        ENV.box(-2.96, -2.945, 27.12, 27.73, 0.55 + k * 0.22, 0.63 + k * 0.22, (0.2, 0.2, 0.2))
    ENV.box(-3.10, -2.86, 27.1, 27.75, 0.0, 0.12, (0.3, 0.3, 0.3))
    # yellow flag on a pole
    ENV.limb((-2.55, 30.75, 0), (-2.55, 30.75, 2.72), 0.02, (0.7, 0.7, 0.7), 6)
    ENV.poly([(-2.55, 30.75, 2.66), (-1.85, 31.45, 2.66), (-1.85, 31.45, 1.96), (-2.55, 30.75, 1.96)], (0.98, 0.84, 0.10))
    ENV.cbox((0, 0, 0), (0.30, 0.03, 0.22), (0.15, 0.25, 0.70),
             M=Matrix.Translation((-2.2, 31.1, 2.31)) @ Matrix.Rotation(radians(45), 4, 'Z'))


def lamp(x, y, sx):
    c = (0.25, 0.27, 0.26)
    ENV.limb((x, y, 0), (x, y, 5.2), 0.06, c, 8)
    ENV.box(min(x, x + sx * 1.2), max(x, x + sx * 1.2), y - 0.04, y + 0.04, 5.1, 5.2, c)
    ENV.box(x + sx * 1.2 - 0.18, x + sx * 1.2 + 0.18, y - 0.1, y + 0.1, 5.0, 5.1, (0.9, 0.88, 0.7))


# main street, south of the square (the walk happens here)
LEFT_Y = [-34, -25, -16, -8, 0, 9, 17, 26, 35, 44]
RIGHT_Y = [-34, -26, -17, -9, -1, 5.5, 12.5, 20.5, 28, 36, 44]
HS = (7.0, 10.0, 10.0, 13.0)
for a, b in zip(LEFT_Y, LEFT_Y[1:]):
    h = 7.0 if a == 26 else random.choice(HS)
    building(-14.0, -4.5, a, b, h, ('E', 'N') if b == 44 else ('E',))
    ROWS['L'].append((a, b, h))
for a, b in zip(RIGHT_Y, RIGHT_Y[1:]):
    if a == 12.5:
        falafel_building(a, b)
        continue
    h = random.choice(HS)
    building(4.5, 14.0, a, b, h, ('W', 'N') if b == 44 else ('W',))
    ROWS['R'].append((a, b, h))

# the square (y 44..66, x -11..11) and the cross street the van arrives from
building(-20, -11, 44, 52, 10.0, ('E', 'N'))
building(11, 20, 44, 52, 10.0, ('W', 'N'))
building(-20, -11, 60, 68, 13.0, ('E', 'S'))
building(11, 20, 60, 68, 10.0, ('W', 'S'))
building(-11, -4.5, 66, 75, 10.0, ('S', 'E'))
building(4.5, 11, 66, 75, 13.0, ('S', 'W'))
NORTH_Y = [75, 84, 93, 102, 112, 122]
for a, b in zip(NORTH_Y, NORTH_Y[1:]):
    hl, hr = random.choice(HS), random.choice(HS)
    building(-14.0, -4.5, a, b, hl, ('E',))
    building(4.5, 14.0, a, b, hr, ('W',))
    ROWS['L'].append((a, b, hl))
    ROWS['R'].append((a, b, hr))
for sgn in (1, -1):
    for k in range(5):
        xa = 20 + k * 8
        xb = xa + 8
        bx0, bx1 = (xa, xb) if sgn > 0 else (-xb, -xa)
        building(bx0, bx1, 43, 52, random.choice(HS), ('N',), balconies=0.3)
        building(bx0, bx1, 60, 69, random.choice(HS), ('S',), balconies=0.3)

chabad_stand()

# ground, pavements, paving of the square
ENV.poly([(-400, -200, 0), (400, -200, 0), (400, 128, 0), (-400, 128, 0)], ASPHALT)
for (ya, yb) in ((-34, 44), (66, 122)):
    ENV.box(-4.5, -3.0, ya, yb, 0, 0.15, SIDEWALK)
    ENV.box(3.0, 4.5, ya, yb, 0, 0.15, SIDEWALK)
ENV.box(-11, 11, 44, 66, 0, 0.03, PAVE)

for y in (-20, 4, 24, 40):
    lamp(-3.2, y, 1)
for y in (-8, 10, 32):
    lamp(3.2, y, -1)
for (bx0, bx1, by0, by1) in ((-2.9, -2.0, -14.0, -12.7), (2.0, 2.9, 6.0, 7.3), (-10.5, -9.2, 62.0, 63.0)):
    ENV.box(bx0, bx1, by0, by1, 0, 1.15, (0.16, 0.42, 0.22))
    ENV.box(bx0 - 0.03, bx1 + 0.03, by0 - 0.03, by1 + 0.03, 1.15, 1.22, (0.12, 0.32, 0.17))
# one parked car on the left kerb
ENV.box(-3.0, -1.3, 35.0, 39.5, 0.28, 0.98, (0.55, 0.57, 0.60))
ENV.box(-2.92, -1.38, 35.9, 38.5, 0.98, 1.48, (0.20, 0.23, 0.27))
for wx in (-3.02, -1.45):
    for wy in (35.9, 38.6):
        ENV.limb((wx, wy, 0.32), (wx + 0.17, wy, 0.32), 0.32, (0.05, 0.05, 0.05), 12)


def row_h(row, y):
    for a, b, h in ROWS[row]:
        if a <= y < b:
            return h
    return 10.0


# laundry lines strung across the street
for y in (8.0, 15.5, 23.0, 31.5, 39.0, 79.0, 88.0, 97.0):
    z = max(5.6, min(9.0, min(row_h('L', y), row_h('R', y)) - random.uniform(0.8, 2.0)))
    ENV.box(-4.5, 4.5, y - 0.01, y + 0.01, z, z + 0.02, (0.15, 0.15, 0.15))
    k = -3.8
    while k < 3.3:
        cw = random.uniform(0.4, 0.7)
        ENV.box(k, k + cw, y - 0.012, y + 0.012, z - random.uniform(0.5, 0.9), z, random.choice(CLOTH))
        k += cw + random.uniform(0.1, 0.6)


# filler city around the modelled streets and a hillside skyline to the north
def occupied(x, y):
    return (abs(x) < 18 and -38 < y < 126) or (abs(x) < 64 and 39 < y < 73)


for gx in range(-13, 14):
    for gy in range(-7, 11):
        cx = gx * 12.5 + random.uniform(-2, 2)
        cy = gy * 12.5 + random.uniform(-2, 2)
        if any(occupied(cx + dx, cy + dy) for dx in (-5.5, 5.5) for dy in (-5.5, 5.5)):
            continue
        w, d = random.uniform(7, 10), random.uniform(7, 10)
        h = random.choice((7, 10, 10, 13, 16))
        ENV.box(cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, 0, h, tone(random.choice(STONES), random.uniform(0.85, 1.0)))
        if random.random() < 0.5:
            ENV.limb((cx, cy, h), (cx, cy, h + 1.5), 0.42, (0.93, 0.93, 0.93), 10)
for gx in range(-16, 17):
    for gy in range(0, 18):
        cx = gx * 17 + random.uniform(-4, 4)
        cy = 137 + gy * 17 + random.uniform(-4, 4)
        zb = 0.075 * (cy - 130)
        w, d = random.uniform(8, 14), random.uniform(8, 14)
        h = random.choice((7, 10, 13, 16, 20))
        ENV.box(cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, zb - 3, zb + h, tone(random.choice(STONES), random.uniform(0.85, 1.0)))
ENV.poly([(-400, 128, 0), (400, 128, 0), (400, 470, 25.5), (-400, 470, 25.5)], (0.45, 0.47, 0.40))

ENV.obj("Street_Blockout", C_ENV)


# ------------------------------------------------------------------ the van (local: +Y forward)
def build_van():
    v = PB()
    Wt = (0.93, 0.93, 0.91)
    Dk = (0.07, 0.08, 0.10)
    Gy = (0.25, 0.25, 0.27)
    v.box(-1.0, 1.0, -2.7, 1.75, 0.45, 2.5, Wt)
    v.box(-1.0, 1.0, 1.75, 2.7, 0.45, 1.45, Wt)
    v.poly([(-0.93, 1.76, 2.42), (0.93, 1.76, 2.42), (0.93, 2.38, 1.46), (-0.93, 2.38, 1.46)], Dk)
    for sx in (1, -1):
        v.poly([(sx * 1.0, 1.75, 2.5), (sx * 1.0, 1.75, 1.45), (sx * 1.0, 2.42, 1.45)], Wt)
        v.box(sx * 1.0 - 0.012, sx * 1.0 + 0.012, 0.95, 1.65, 1.55, 2.25, Dk)
        for wy in (-1.75, 1.85):
            v.limb((sx * 0.78, wy, 0.38), (sx * 1.03, wy, 0.38), 0.38, (0.05, 0.05, 0.05), 14)
    v.box(-0.8, 0.8, 2.69, 2.73, 0.75, 1.15, Dk)
    v.box(-1.02, 1.02, 2.6, 2.78, 0.40, 0.62, Gy)
    v.box(-1.02, 1.02, -2.78, -2.6, 0.40, 0.62, Gy)
    # hand-painted lettering: rows of colour blocks on both sides
    LC = [(0.85, 0.15, 0.15), (0.15, 0.35, 0.80), (0.10, 0.60, 0.30), (0.95, 0.55, 0.10), (0.55, 0.20, 0.65),
          (0.90, 0.80, 0.10)]
    y = -2.45
    k = 0
    while y < 0.55:
        w = random.uniform(0.22, 0.4)
        zt = 1.25 + random.uniform(0.45, 0.7)
        for sx in (1, -1):
            v.box(sx * 1.0 - 0.014, sx * 1.0 + 0.014, y, y + w, 1.25, zt, LC[k % 6])
        y += w + 0.09
        k += 1
    y = -2.3
    while y < 0.4:
        w = random.uniform(0.12, 0.22)
        for sx in (1, -1):
            v.box(sx * 1.0 - 0.014, sx * 1.0 + 0.014, y, y + w, 0.78, 1.0, LC[(k + 2) % 6])
        y += w + 0.06
        k += 1
    # roof rack, two giant loudspeaker cabinets at the back, two horn speakers at the front
    v.box(-0.98, 0.98, -2.65, 1.6, 2.5, 2.56, (0.2, 0.2, 0.22))
    Sp = (0.06, 0.06, 0.07)
    Cn = (0.38, 0.38, 0.42)
    for sx in (1, -1):
        sx0, sx1 = (0.06, 0.98) if sx > 0 else (-0.98, -0.06)
        v.box(sx0, sx1, -2.62, -1.60, 2.56, 3.96, Sp)
        for cz, r in ((3.52, 0.30), (2.95, 0.22)):
            v.limb((sx * 0.975, -2.11, cz), (sx * 1.0, -2.11, cz), r, Cn, 16)
        mx = (sx0 + sx1) / 2
        v.limb((mx, -2.615, 3.50), (mx, -2.645, 3.50), 0.32, Cn, 16)
        v.limb((mx, -2.615, 2.93), (mx, -2.645, 2.93), 0.22, Cn, 16)
        v.limb((sx * 0.55, 1.15, 2.86), (sx * 0.55, 1.62, 2.86), 0.10, (0.75, 0.75, 0.78), 14, r2=0.30)
        v.box(sx * 0.55 - 0.03, sx * 0.55 + 0.03, 1.12, 1.2, 2.56, 2.8, (0.3, 0.3, 0.3))
    return v.obj("Van", C_PROPS)


van = build_van()
van.rotation_mode = 'XYZ'

# ------------------------------------------------------------------ jointed dummies (local: +Y forward, +X right)
SKIN = (0.80, 0.62, 0.50)
BLACK = (0.035, 0.035, 0.04)
WHITE = (0.94, 0.94, 0.91)
BEARDS = [(0.20, 0.17, 0.15), (0.62, 0.62, 0.62), (0.35, 0.25, 0.18), (0.45, 0.25, 0.15)]
KINDS = {
    'hero': dict(top=(0.03, 0.03, 0.035), low=(0.13, 0.20, 0.36), shoe=(0.93, 0.93, 0.93), hair=(0.14, 0.13, 0.13),
                 short=True, hat='kippah'),
    'haredi': dict(top=BLACK, low=BLACK, shoe=BLACK, hair=(0.12, 0.11, 0.10), hat='wide', beard=True, coat=True),
    'chabad': dict(top=(0.06, 0.06, 0.08), low=(0.06, 0.06, 0.08), shoe=BLACK, hair=(0.12, 0.11, 0.10), hat='fedora',
                   beard=True),
    'nanach': dict(top=WHITE, low=(0.12, 0.12, 0.15), shoe=(0.32, 0.25, 0.18), hair=(0.14, 0.12, 0.10),
                   hat='bigwhite', beard=True, peyot=True, rolled=True),
    'vendor': dict(top=WHITE, low=(0.15, 0.15, 0.18), shoe=BLACK, hair=(0.10, 0.10, 0.10), short=True,
                   hat='smallblack'),
    'child': dict(top=WHITE, low=BLACK, shoe=BLACK, hair=(0.25, 0.18, 0.12), short=True, hat='smallblack', peyot=True),
}
NANACH_LOW = [(0.12, 0.12, 0.15), (0.20, 0.26, 0.42), (0.36, 0.30, 0.24)]
MESH_CACHE = {}


def dummy_meshes(kind, var):
    key = (kind, var)
    if key in MESH_CACHE:
        return MESH_CACHE[key]
    K = dict(KINDS[kind])
    if kind == 'nanach':
        K['low'] = NANACH_LOW[var % 3]
    beard = BEARDS[(var + (3 if kind == 'chabad' else 0)) % 4] if K.get('beard') else None
    sleeve = SKIN if K.get('short') else K['top']
    fore = SKIN if (K.get('short') or K.get('rolled')) else K['top']
    tag = "%s%d_" % (kind, var)
    M = {}

    p = PB()
    p.cbox((0, 0, 0), (0.34, 0.21, 0.20), K['low'])
    if K.get('coat'):
        p.frustum(-0.50, (0.52, 0.42), 0.06, (0.40, 0.26), K['top'])
    if kind == 'nanach':
        for sx in (1, -1):
            p.box(sx * 0.15 - 0.015, sx * 0.15 + 0.015, 0.09, 0.11, -0.36, 0.0, WHITE)
    if kind == 'vendor':
        p.box(-0.17, 0.17, 0.105, 0.12, -0.42, 0.1, (0.62, 0.12, 0.10))
    M['pelvis'] = p.mesh(tag + "pelvis")

    t = PB()
    t.frustum(0.02, (0.32, 0.20), 0.50, (0.44, 0.22), K['top'])
    t.limb((0, 0, 0.50), (0, 0, 0.60), 0.05, SKIN)
    for sx in (1, -1):
        t.ell((sx * 0.215, 0, 0.465), (0.06, 0.07, 0.06), K['top'], 10, 6)
    if kind == 'hero':                                       # the phoenix logo on the chest
        t.box(-0.075, -0.005, 0.10, 0.118, 0.27, 0.40, (0.20, 0.70, 0.90))
        t.box(0.005, 0.075, 0.10, 0.118, 0.27, 0.40, (0.95, 0.55, 0.10))
        t.box(-0.03, 0.03, 0.10, 0.122, 0.22, 0.31, (0.90, 0.20, 0.50))
    elif kind == 'chabad':
        t.box(-0.05, 0.05, 0.10, 0.116, 0.18, 0.50, WHITE)
    elif kind == 'haredi':
        t.box(-0.06, 0.06, 0.10, 0.116, 0.40, 0.50, WHITE)
    elif kind == 'vendor':
        t.box(-0.13, 0.13, 0.10, 0.118, 0.04, 0.40, (0.62, 0.12, 0.10))
    M['torso'] = t.mesh(tag + "torso")

    h = PB()
    h.ell((0, 0.01, 0.12), (0.095, 0.11, 0.125), SKIN)
    h.cbox((0, 0.125, 0.11), (0.03, 0.05, 0.05), SKIN)
    for sx in (1, -1):
        h.box(sx * 0.036 - 0.015, sx * 0.036 + 0.015, 0.098, 0.116, 0.135, 0.158, (0.08, 0.07, 0.07))
    h.ell((0, -0.018, 0.15), (0.10, 0.112, 0.11), K['hair'])
    if beard:
        h.ell((0, 0.06, 0.02), (0.082, 0.075, 0.085), beard, 10, 6)
        if kind in ('haredi', 'nanach'):
            h.ell((0, 0.075, -0.06), (0.06, 0.05, 0.09), beard, 10, 6)
    elif kind == 'hero':
        h.ell((0, 0.045, 0.045), (0.086, 0.086, 0.06), (0.52, 0.42, 0.36), 10, 6)      # stubble
    hat = K.get('hat')
    if hat == 'wide':
        h.limb((0, 0, 0.200), (0, 0, 0.215), 0.20, BLACK, 16)
        h.limb((0, 0, 0.215), (0, 0, 0.33), 0.105, BLACK, 14)
    elif hat == 'fedora':
        h.limb((0, 0.01, 0.200), (0, 0.01, 0.212), 0.17, BLACK, 16)
        h.limb((0, 0, 0.212), (0, 0, 0.32), 0.10, BLACK, 14, r2=0.085)
    elif hat == 'kippah':                                    # knitted kippah on the back of the crown
        h.ell((0, -0.06, 0.25), (0.066, 0.066, 0.022), (0.80, 0.70, 0.52), 12, 6)
        h.ell((0, -0.06, 0.252), (0.045, 0.045, 0.022), (0.50, 0.38, 0.26), 12, 6)
    elif hat == 'bigwhite':
        h.ell((0, -0.012, 0.165), (0.106, 0.118, 0.105), (0.97, 0.97, 0.95))
    elif hat == 'smallblack':
        h.ell((0, -0.05, 0.25), (0.062, 0.062, 0.02), BLACK, 12, 6)
    if K.get('peyot'):
        for sx in (1, -1):
            h.limb((sx * 0.093, 0.035, 0.13), (sx * 0.10, 0.05, -0.05), 0.014, (0.15, 0.12, 0.10), 6)
    M['head'] = h.mesh(tag + "head")

    a = PB()
    a.limb((0, 0, 0), (0, 0, -0.29), 0.048, sleeve)
    if K.get('short'):
        a.limb((0, 0, 0.03), (0, 0, -0.13), 0.058, K['top'])
    M['uarm'] = a.mesh(tag + "uarm")
    f = PB()
    f.limb((0, 0, 0), (0, 0, -0.26), 0.042, fore)
    f.ell((0, 0, -0.31), (0.04, 0.03, 0.06), SKIN, 8, 6)
    M['farm'] = f.mesh(tag + "farm")
    th = PB()
    th.limb((0, 0, 0), (0, 0, -0.44), 0.075, K['low'])
    M['thigh'] = th.mesh(tag + "thigh")
    sh = PB()
    sh.limb((0, 0, 0), (0, 0, -0.43), 0.058, K['low'])
    sh.cbox((0, 0.065, -0.465), (0.10, 0.27, 0.07), K['shoe'])
    M['shin'] = sh.mesh(tag + "shin")
    MESH_CACHE[key] = M
    return M


def make_dummy(name, kind, var=0, scale=1.0, parent=None):
    M = dummy_meshes(kind, var)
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
    return atan2(-d.x, d.y)


# ------------------------------------------------------------------ blocking: who is where, and when
RC = Vector((-2.6, 52.6, 0.0))            # centre of the dance circle
VAN_STOP = Vector((3.0, 57.0, 0.0))
U5 = (VAN_STOP - RC).normalized()
R_RING = 2.3


def van_state(t):
    if t < 16:
        x = 60.0
    else:
        x = 17.0 - 14.0 * (1 - (1 - min((t - 16) / 4.5, 1.0)) ** 1.7)
    return Vector((x, 57.0, 0.012 * sin(2 * pi * BEAT * t))), radians(0.5) * sin(pi * BEAT * t)


def hero_y3(u):
    td = 1.714
    if u < td:
        return 25.2 + 1.4 * u
    s = min((u - td) / 2.0, 1.0)
    return 27.6 + 2.8 * (s - s * s / 2)


H4A, H4B = Vector((0.2, 41.3, 0)), Vector((0.0, 47.6, 0))


def hero(t):
    P = {}
    if t < 5:                                                # shot 1: walks into the street
        P['pos'] = (0.3, -2 + 1.4 * t)
        P['psi'] = 0.0
    elif t < 10:                                             # shot 2: passes the falafel stand, waves
        u = t - 5
        P['pos'] = (2.6, 12.5 + 1.4 * u)
        P['psi'] = 0.0
        w = bump(u, 1.3, 2.1, 3.6, 4.4)
        P['head_yaw'] = -radians(45) * w
        P['tor_rz'] = -radians(14) * w
        wa = bump(u, 1.7, 2.3, 3.5, 4.1)
        P['armR'] = (radians(25), -radians(118), radians(55) + radians(24) * sin(2 * pi * 2.4 * u), wa)
    elif t < 16:                                             # shot 3: stopped at the tefillin stand
        u = t - 10
        P['pos'] = (0.1, hero_y3(u))
        P['psi'] = radians(16) * ramp(u, 3.0, 4.2)
        P['head_yaw'] = radians(14) * ramp(u, 1.8, 2.8)
        w1 = bump(u, 3.3, 3.8, 4.5, 5.0)
        P['armR'] = (radians(38), radians(12), radians(118), w1)          # hand on chest: "me?"
        w2 = ramp(u, 4.5, 5.2)
        P['armL'] = (radians(62), radians(8), radians(28), w2)            # holds out his left arm
        P['head_pitch'] = -radians(9) * w2
    elif t < 22:                                             # shot 4: walks into the square, arms go up
        u = t - 16
        p = H4A.lerp(H4B, trap(u / 4.8, 0.0, 0.3))
        P['pos'] = (p.x, p.y, 0.03 * ramp(p.y, 43.8, 44.2))
        P['psi'] = psi_of(H4B - H4A)
        w = ramp(u, 4.7, 5.4)
        b = sin(2 * pi * BEAT * t)
        P['armR'] = (0.0, -radians(145) - radians(8) * b, radians(20), w)
        P['armL'] = (0.0, radians(145) + radians(8) * b, radians(20), w)
        P['jump'] = 0.04 * w * max(0.0, b)
        P['crouch'] = 0.25 * w * max(0.0, -b)
        P['head_pitch'] = radians(12) * ramp(u, 3.0, 4.6)
    elif t < 26:                                             # shot 5: dancing, facing the camera
        u = t - 22
        b = sin(2 * pi * BEAT * t)
        sw = sin(pi * BEAT * t)
        P['pos'] = (RC.x, RC.y, 0.03)
        P['psi'] = psi_of(-U5) + radians(10) * sin(pi * u)
        P['jump'] = 0.05 * max(0.0, b)
        P['crouch'] = 0.35 * max(0.0, -b)
        P['armR'] = (radians(15), -radians(138) - radians(16) * sw, radians(35), 1.0)
        P['armL'] = (radians(15), radians(138) - radians(16) * sw, radians(35), 1.0)
        P['tor_rz'] = radians(14) * sw
    else:                                                    # shot 6: arms up in the middle of the circle
        u = t - 26
        b = sin(2 * pi * BEAT * t)
        P['pos'] = (RC.x, RC.y, 0.03)
        P['psi'] = psi_of(-U5) + 0.9 * u
        P['jump'] = 0.07 * max(0.0, b)
        P['crouch'] = 0.35 * max(0.0, -b)
        P['armR'] = (0.0, -radians(150) - radians(10) * b, radians(18), 1.0)
        P['armL'] = (0.0, radians(150) + radians(10) * b, radians(18), 1.0)
    return P


def vendor(t):
    P = {'pos': (4.95, 16.6, 0.15), 'psi': radians(90), 'lean': radians(16)}
    if 5 <= t < 10:
        u = t - 5
        d = Vector((2.6 - 4.95, 12.5 + 1.4 * u - 16.6, 0))
        ang = psi_of(d) - radians(90)
        ang = (ang + pi) % (2 * pi) - pi
        ang = max(-radians(60), min(radians(60), ang))
        P['head_yaw'] = 0.6 * ang
        P['tor_rz'] = 0.4 * ang
        w = ramp(u, 0.4, 1.1)
        P['armR'] = (radians(100) + radians(8) * sin(2 * pi * 1.6 * u), -radians(4), radians(14), w)   # holds out a pita
        P['armL'] = (radians(45), radians(22), radians(75) + radians(20) * sin(2 * pi * 2.0 * u),
                     0.9 * bump(u, 1.4, 1.9, 3.4, 4.0))                                                # beckons
    else:
        P['armR'] = (radians(35), 0.0, radians(70) + radians(10) * sin(2 * pi * 1.2 * t), 1.0)
        P['armL'] = (radians(35), 0.0, radians(75), 1.0)
    return P


C1_A, C1_B = Vector((-2.0, 30.9, 0)), Vector((-0.35, 30.25, 0))


def chabad1(t):
    if not (10 <= t < 16):
        return {'pos': (C1_A.x, C1_A.y), 'psi': pi, 'armR': (radians(20), 0.0, radians(60), 1.0)}
    u = t - 10
    p = C1_A.lerp(C1_B, trap((u - 0.5) / 2.1, 0.3, 0.3))
    P = {'pos': (p.x, p.y)}
    P['psi'] = skey([(0, pi), (0.5, pi), (1.1, radians(246)), (2.0, radians(246)), (2.9, radians(200))], u)
    wr = ramp(u, 1.4, 2.4)
    P['armR'] = (radians(20) * (1 - wr) + radians(74) * wr + radians(6) * sin(2 * pi * 1.3 * u) * ramp(u, 5.0, 5.4),
                 radians(4) * wr, radians(60) * (1 - wr) + radians(18) * wr, 1.0)     # offers the tefillin
    wl, wl2 = bump(u, 2.4, 3.0, 4.4, 4.9), ramp(u, 4.9, 5.5)
    P['armL'] = (radians(35) * wl + radians(62) * wl2, radians(25) * wl + radians(5) * wl2,
                 radians(65) * wl + radians(28) * wl2, max(wl, wl2))
    P['lean'] = radians(6) * wl2
    return P


def chabad2(t):
    P = {'pos': (-3.3, 29.7, 0.15), 'psi': -radians(90), 'lean': radians(6)}
    P['armR'] = (radians(50), 0.0, radians(45) + radians(8) * sin(1.7 * t), 1.0)
    P['armL'] = (radians(50), 0.0, radians(45) + radians(8) * sin(1.3 * t + 1), 1.0)
    if 10 <= t < 16:
        d = Vector((0.1 + 3.3, hero_y3(t - 10) - 29.7, 0))
        P['head_yaw'] = 0.8 * max(-1.0, min(1.0, psi_of(d) + radians(90)))
    return P


def walker(x, y0, v, z=0.0):
    return lambda t: {'pos': (x, y0 + v * t, z)}


W3_T1 = (44 - 26) / 1.1
W3_A, W3_B = Vector((3.75, 44, 0)), Vector((6.5, 49.3, 0))


def w3(t):
    if t < W3_T1:
        return {'pos': (3.75, 26 + 1.1 * t, 0.15)}
    p = W3_A.lerp(W3_B, trap((t - W3_T1) / 5.6, 0.0, 0.3))
    a0, a1 = psi_of(W3_B - W3_A), psi_of(VAN_STOP - W3_B)
    return {'pos': (p.x, p.y, 0.03), 'psi': a0 + (a1 - a0) * ramp(t, W3_T1 + 4.4, W3_T1 + 5.8)}


def w3_child(t):
    P = dict(w3(t))
    p = P['pos']
    P['pos'] = (p[0] - 0.5, p[1] - 0.2, p[2])
    if t > W3_T1 + 5.6:
        b = sin(2 * pi * BEAT * t)
        P['jump'] = 0.05 * max(0.0, b)
        P['armR'] = (0.0, -radians(140), radians(20), 1.0)
        P['armL'] = (0.0, radians(140), radians(20), 1.0)
    return P


def ringer(i):
    a0 = 2 * pi * i / 6

    def fn(t):
        a = a0 + 0.55 * t
        p = RC + R_RING * Vector((cos(a), sin(a), 0))
        d = (Vector((-cos(a), -sin(a), 0)) * 0.8 + Vector((-sin(a), cos(a), 0)) * 0.6).normalized()
        b = sin(2 * pi * BEAT * t + i * 1.3)
        return {'pos': (p.x, p.y, 0.03), 'psi': psi_of(d), 'jump': 0.05 * max(0.0, b),
                'armR': (0.0, -radians(82), radians(12), 1.0), 'armL': (0.0, radians(82), radians(12), 1.0)}
    return fn


def roofer(k, lx, ly):
    def fn(t):
        b = sin(2 * pi * BEAT * t + k * 2.1)
        P = {'pos': (lx, ly, 2.56), 'jump': 0.16 * max(0.0, b), 'crouch': 0.5 * max(0.0, -b)}
        P['psi'] = radians(90) + (1.4 * t if k == 1 else radians(28) * sin(0.9 * t + k))
        up = radians(150) + radians(12) * b
        if k == 2:
            P['armR'] = (radians(165), radians(6) + radians(8) * b, radians(18), 1.0)      # claps overhead
            P['armL'] = (radians(165), -radians(6) - radians(8) * b, radians(18), 1.0)
        else:
            P['armR'] = (0.0, -up, radians(25), 1.0)
            P['armL'] = (0.0, up, radians(25), 1.0)
        return P
    return fn


def bystander(x, y, k):
    ps = psi_of(Vector((RC.x - x, RC.y - y, 0)))

    def fn(t):
        c = sin(2 * pi * BEAT * t + k)
        return {'pos': (x, y, 0.03), 'psi': ps, 'crouch': 0.08 * max(0.0, c),
                'armR': (radians(55), radians(18) + radians(10) * c, radians(75), 1.0),
                'armL': (radians(55), -radians(18) - radians(10) * c, radians(75), 1.0)}
    return fn


CHARS = []


def add_char(name, kind, fn, var=0, scale=1.0, parent=None, phase0=0.0):
    D = make_dummy(name, kind, var, scale, parent)
    D.update(fn=fn, scale=scale, phase0=phase0, name=name)
    CHARS.append(D)
    return D


HERO = add_char("Hero", "hero", hero)
VENDOR = add_char("Falafel_Vendor", "vendor", vendor)
CH1 = add_char("Chabad_1", "chabad", chabad1, 0)
CH2 = add_char("Chabad_2", "chabad", chabad2, 1)
add_char("Walker_1", "haredi", walker(-3.75, 2.0, 1.2, 0.15), 0, phase0=0.5)
add_char("Walker_2", "haredi", walker(-1.5, 22.0, -1.3), 1, phase0=2.0)
add_char("Walker_3", "haredi", w3, 2, phase0=1.0)
add_char("Walker_3_Child", "child", w3_child, 0, scale=0.62, phase0=3.0)
add_char("Walker_4", "haredi", walker(3.8, 8.0, -1.25, 0.15), 1, phase0=4.0)
add_char("Walker_5", "haredi", walker(-3.95, 40.0, -1.2, 0.15), 2, phase0=1.5)
add_char("Walker_6", "haredi", walker(-3.95, 49.0, -1.25, 0.15), 0, phase0=2.5)
for i in range(6):
    add_char("Dancer_%d" % (i + 1), "nanach", ringer(i), i, phase0=i * 1.1)
for k, (lx, ly) in enumerate(((0.25, -1.0), (-0.3, 0.0), (0.2, 0.95))):
    add_char("Roof_Dancer_%d" % (k + 1), "nanach", roofer(k, lx, ly), k + 1, parent=van)
add_char("Bystander_1", "haredi", bystander(-7.6, 48.6, 0.0), 1)
add_char("Bystander_2", "haredi", bystander(-8.4, 49.9, 1.7), 2)

# hand props: tefillin for the Chabad man, a pita for the vendor
tp = PB()
tp.box(-0.035, 0.035, -0.01, 0.06, -0.04, 0.03, (0.02, 0.02, 0.02))
tp.box(-0.012, 0.012, 0.02, 0.03, -0.34, -0.04, (0.02, 0.02, 0.02))
tef = tp.obj("Tefillin", C_PROPS, parent=CH1['faR'])
tef.location = (0, 0.03, -0.35)
pp = PB()
pp.ell((0, 0, 0), (0.09, 0.035, 0.10), (0.87, 0.75, 0.52), 10, 6)
pp.box(-0.06, 0.06, -0.02, 0.02, 0.07, 0.12, (0.30, 0.55, 0.20))
pp.box(-0.03, 0.02, -0.02, 0.025, 0.09, 0.14, (0.75, 0.20, 0.15))
pita = pp.obj("Pita", C_PROPS, parent=VENDOR['faR'])
pita.location = (0, 0.02, -0.40)

# ------------------------------------------------------------------ cameras: six shots
P1 = Path([(0, (0.0, -12.0, 14.0)), (2.0, (0.2, -8.6, 9.0)), (3.7, (0.75, -2.0, 3.2)), (5.0, (0.9, 1.6, 1.9))])
P3 = Path([(0, (0.5, 28.6, 1.5)), (1.2, (0.55, 30.2, 1.5)), (2.3, (0.9, 31.3, 1.5)), (3.4, (2.2, 31.0, 1.52)),
           (4.4, (2.95, 30.0, 1.52)), (6.0, (3.0, 29.65, 1.5))])
P6 = Path([(0, (-4.9, 49.5, 2.3)), (1.3, (-3.2, 46.0, 5.2)), (2.8, (-1.5, 39.0, 12.5)), (4.0, (-1.0, 33.5, 17.5))])


def cam1(t):                                                 # crane down into a third-person follow
    hy = -2 + 1.4 * t
    tg = Vector((0.2, 16.0, 2.0)).lerp(Vector((0.3, hy + 6.0, 1.3)), smooth(t / 3.9))
    return P1(t), tg, skey([(0, 22), (5, 27)], t)


def cam2(t):                                                 # in the street ahead of him, falafel stand on the left
    u = t - 5
    cp = Vector((0.9, 22.4 + 0.2 * u, 1.5))
    hp = Vector((2.6, 12.5 + 1.4 * u, 1.45))
    tg = hp.lerp(Vector((4.0, 16.7, 1.5)), 0.40 - 0.25 * smooth(u / 5))
    return cp, tg, 32.0


def cam3(t):                                                 # leading track that swings into a side two-shot
    u = t - 10
    hp = Vector((0.1, hero_y3(u), 1.5))
    tg = hp.lerp(Vector((-0.15, 29.5, 1.40)), ramp(u, 2.3, 3.6))
    return P3(u), tg, skey([(0, 35), (3.4, 35), (6, 40)], u)


def cam4(t):                                                 # low wide shot: the van rolls into the square
    u = t - 16
    cp = Vector((1.8, 38.2, 1.0)).lerp(Vector((1.2, 42.6, 0.9)), smooth(u / 6))
    vx = van_state(t)[0].x
    tg = Vector((0.8, 54.0, 1.9)).lerp(Vector((max(vx, 2.5) - 0.5, 56.6, 2.5)), ramp(u, 0.5, 3.5))
    return cp, tg, 24.0


def cam5(t):                                                 # medium close-up of him dancing, van behind
    u = t - 22
    side = Vector((-U5.y, U5.x, 0))
    cp = RC - U5 * 1.7 + side * (0.22 * sin(0.9 * u)) + Z * (1.6 + 0.02 * sin(2.3 * u))
    return cp, Vector((RC.x, RC.y, 1.62)), 40.0


def cam6(t):                                                 # crane up and back over the whole square
    u = t - 26
    tg = Vector((RC.x, RC.y, 1.3)).lerp(Vector((0.6, 62.0, 3.0)), smooth(u / 3.6))
    return P6(u), tg, skey([(0, 28), (4, 22)], u)


SHOTS = [("1", 1, 120, cam1, 0.1), ("2", 121, 240, cam2, 0.1), ("3", 241, 384, cam3, 0.1),
         ("4", 385, 528, cam4, 0.1), ("5", 529, 624, cam5, 0.05), ("6", 625, 720, cam6, 0.1)]


# ------------------------------------------------------------------ bake
def set_curve(idb, path, index, frames, values):
    ad = idb.animation_data or idb.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new(PX + "A_" + idb.name[len(PX):])
    fc = ad.action.fcurve_ensure_for_datablock(idb, path, index=index)
    n = len(frames)
    kp = fc.keyframe_points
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


def bake_char(ch):
    fn = ch['fn']
    sc = ch['scale']
    cyc = 1.53 * sc                                           # metres travelled per full walk cycle
    names = ('rx', 'ry', 'rz', 'psi', 'pz', 'pel_rz', 'tor_rx', 'tor_rz', 'hd_rx', 'hd_rz', 'uaL_rx', 'uaL_ry',
             'uaR_rx', 'uaR_ry', 'faL', 'faR', 'thL', 'thR', 'shL', 'shR')
    A = {k: [0.0] * NF for k in names}
    s = ch['phase0'] * cyc / (2 * pi)
    psi_prev = None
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
        psi = P.get('psi')
        if psi is None:
            psi = atan2(-d.x, d.y) if v > 0.2 else (psi_prev if psi_prev is not None else 0.0)
        if psi_prev is not None:
            while psi - psi_prev > pi:
                psi -= 2 * pi
            while psi - psi_prev < -pi:
                psi += 2 * pi
        psi_prev = psi
        sp, cp = sin(ph), cos(ph)
        q = P.get('crouch', 0.0)
        thL = 0.42 * amp * sp + 0.5 * q
        thR = -0.42 * amp * sp + 0.5 * q
        shL = -(0.10 + 0.85 * amp * max(0.0, cp) ** 1.5) - q
        shR = -(0.10 + 0.85 * amp * max(0.0, -cp) ** 1.5) - q
        reach = max(0.44 * cos(thL) + 0.50 * cos(thL + shL), 0.44 * cos(thR) + 0.50 * cos(thR + shR))
        swing = 0.42 * amp * sp
        dL = (-swing, radians(5), 0.15 + 0.30 * amp * max(0.0, -sp) + 0.10 * amp)
        dR = (swing, -radians(5), 0.15 + 0.30 * amp * max(0.0, sp) + 0.10 * amp)

        def arm(default, key):
            o = P.get(key)
            if o is None:
                return default
            w = o[3]
            return tuple(default[j] * (1 - w) + o[j] * w for j in range(3))

        aL, aR = arm(dL, 'armL'), arm(dR, 'armR')
        A['rx'][i], A['ry'][i], A['rz'][i], A['psi'][i] = p.x, p.y, p.z, psi
        A['pz'][i] = 0.04 + reach + P.get('jump', 0.0)
        A['pel_rz'][i] = -0.07 * amp * sp
        A['tor_rx'][i] = -(P.get('lean', 0.0) + 0.03 * amp)
        A['tor_rz'][i] = 0.17 * amp * sp + P.get('tor_rz', 0.0)
        A['hd_rx'][i] = P.get('head_pitch', 0.0)
        A['hd_rz'][i] = P.get('head_yaw', 0.0) - 0.10 * amp * sp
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


for ch in CHARS:
    bake_char(ch)

# the van: rolls in from the cross street during shot 4, then rocks to the beat
vs = [van_state(i * H) for i in range(NF)]
for idx in range(3):
    set_curve(van, "location", idx, ALLF, [p[idx] for p, r in vs])
set_curve(van, "rotation_euler", 1, ALLF, [r for p, r in vs])
set_curve(van, "rotation_euler", 2, ALLF, [pi / 2] * NF)


def inside_building(p, pad=0.0):
    for (x0, x1, y0, y1, z0, z1) in BOXES:
        if x0 - pad < p.x < x1 + pad and y0 - pad < p.y < y1 + pad and z0 < p.z < z1 + pad:
            return True
    return False


report = {}
for name, f0, f1, fn, clip in SHOTS:
    cd = bpy.data.cameras.new(PX + "Cam_" + name)
    cd.clip_start = clip
    cd.clip_end = 2000
    cd.sensor_width = 36
    cam = bpy.data.objects.new(PX + "Cam_" + name, cd)
    C_CAM.objects.link(cam)
    cam.rotation_mode = 'QUATERNION'
    mk = scn.timeline_markers.new("Shot_" + name, frame=f0)
    mk.camera = cam
    if name == "1":
        scn.camera = cam
    frames, locs, quats, lenses = [], [], [], []
    st = {"frames": [f0, f1], "hero_in_frame": 0, "dist_min": 1e9, "dist_max": 0.0, "cam_hits": []}
    qp = None
    for fr in range(f0, f1 + 1):
        t = (fr - 1) / FPS
        cp, tg, lens = fn(t)
        q = cam_orient(tg - cp)
        if qp is not None and q.dot(qp) < 0:
            q.negate()
        qp = q
        frames.append(float(fr))
        locs.append(cp)
        quats.append(q.copy())
        lenses.append(lens)
        hp = pos3(hero(t)) + Vector((0, 0, 1.6))
        v = q.inverted() @ (hp - cp)
        dist = (hp - cp).length
        st["dist_min"] = min(st["dist_min"], dist)
        st["dist_max"] = max(st["dist_max"], dist)
        if v.z < 0 and abs(v.x / -v.z) < 18.0 / lens and abs(v.y / -v.z) < 18.0 / lens:
            st["hero_in_frame"] += 1
        if inside_building(cp, 0.2):
            st["cam_hits"].append(fr)
    for idx in range(3):
        set_curve(cam, "location", idx, frames, [p[idx] for p in locs])
    for idx in range(4):
        set_curve(cam, "rotation_quaternion", idx, frames, [q[idx] for q in quats])
    set_curve(cd, "lens", 0, frames, lenses)
    st["hero_in_frame"] = "%d/%d" % (st["hero_in_frame"], f1 - f0 + 1)
    st["dist_min"] = round(st["dist_min"], 2)
    st["dist_max"] = round(st["dist_max"], 2)
    st["cam_hits"] = st["cam_hits"][:10]
    report[name] = st

scn.frame_set(1)
result = {"scene": scn.name, "objects": len(scn.objects), "characters": len(CHARS), "buildings": len(BOXES),
          "markers": [(m.name, m.frame, m.camera.name if m.camera else None) for m in scn.timeline_markers],
          "shots": report}
