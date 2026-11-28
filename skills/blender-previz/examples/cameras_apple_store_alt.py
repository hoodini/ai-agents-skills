# Apple Store previz, cut B: the same scene and the same action, filmed from other angles.
# It only replaces the camera plan of build_previz_apple_store.py. Run it in the same namespace, between a
# deferred build and the bake:
#   ns = {"DEFER_BAKE": True}
#   exec(compile(open(build, encoding="utf-8").read(), build, "exec"), ns)      # the scene, nothing baked yet
#   exec(compile(open(this, encoding="utf-8").read(), this, "exec"), ns)        # swaps SHOTS for the cut-B cameras
#   ns["bake_all"](); result = ns["finish"](); ns["after_finish"]()
#
# The idea of cut B: the first cut moves the camera sideways (crane, pull-back, orbit); this one works on the
# vertical axis and on roll. The camera falls out of the sky into the store, the frame tips like a pair of
# scales while he weighs the phones, and the last shot is a dolly zoom that lets the SOLD OUT signs close in.
#
#   B1   0.0- 4.5  top shot, corkscrewing down over Fifth Avenue onto the glass cube
#   B2   4.5- 8.5  still falling, through the ceiling: a plan view of the two crowds, then down behind his heels
#   B3   8.5-13.5  frontal push-in over the table; the horizon rocks with the two phones
#   B4  13.5-17.5  macro on "Logan", then up into the lens of his phone and on to his eyes
#   B56 17.5-24.5  his point of view: the three photos, a whip to the sign, a crash zoom
#   B7a 24.5-27.4  low across the table: the raised Duo sits in a skylight, then the frame capsizes (half roll)
#   B7b 27.4-30.0  dolly zoom away from him: he stays the same size, the SOLD OUT signs swell

TB7 = 27.4                                   # the extra cut inside the last beat, just before he drops to his knees


def rolled(d, up, roll):
    """`up` tipped by `roll` radians around the view direction d (roll > 0 tips the camera clockwise)."""
    d = d.normalized()
    r = d.cross(up).normalized()
    u = r.cross(d)
    return u * cos(roll) + r * sin(roll)


# ---- B1: a top shot from 82 m, unwinding 200 degrees as it falls, ends 12 m over the door with north up
def camB1(t):
    e = trap(t / 4.5, 0.30, 0.0)                              # eases in, still falling at the cut
    g = Vector((0.4, -14.0, 0.0)).lerp(Vector((0.25, -5.4, 0.0)), smooth(t / 4.5))
    h = 82.0 - 70.0 * e
    roll = radians(-200) * (1 - smooth(t / 4.1))
    return Vector((g.x, g.y, h)), g, 22.0, Vector((sin(roll), cos(roll), 0.0))


# ---- B2: keeps falling, through the ceiling: a plan view of the two crowds, then down behind his heels
PB2 = Path([(0.0, (0.0, 9.0, 11.0)), (1.0, (0.0, 8.6, 7.4)), (1.6, (0.0, 8.0, 5.3)), (2.4, (0.0, 6.4, 3.1)),
            (3.3, (0.0, 4.9, 1.0)), (4.0, (0.0, 4.3, 0.30))])
UP_B2 = Vector((0.0, 1.0, 1.0)).normalized()                  # north stays up while the view tips from down to north


def camB2(t):
    u = t - T2
    cp = PB2(u)
    below = Vector((cp.x, cp.y, 0.0))                         # straight down for as long as it is above the ceiling
    hero = Vector((0.0, hero_y2(u), 1.0))
    far = Vector((0.0, 11.0, 2.05))
    tg = below.lerp(hero, ramp(u, 1.6, 2.4)).lerp(far, ramp(u, 2.3, 3.8))
    return cp, tg, 20.0 - 6.0 * ramp(u, 0.8, 2.2) + 2.0 * ramp(u, 2.6, 4.0), UP_B2


# ---- B3: from behind the comparison table (the cup stands on it) to his eyes; the frame rocks like a balance
PB3 = Path([(0.0, (0.0, 15.95, 1.30)), (1.4, (-0.12, 15.8, 1.32)), (2.9, (-0.30, 14.7, 1.50)), (4.2, (0.0, 12.85, 1.62)),
            (5.0, (0.0, 12.72, 1.63))])


def camB3(t):
    u = t - T3
    k = sin(SCALE_PHASE(u)) * (1 - ramp(u, 4.1, 4.5))         # the same swing as his hands
    s = ramp(u, 0.6, 4.3)
    tg = Vector((0.0, HS.y, 1.42)).lerp(Vector((0.0, HS.y + 0.05, 1.64)), s)
    cp = PB3(u)
    roll = -radians(13) * k * (1 - 0.3 * s)
    return cp, tg, 20.0 + 22.0 * s, rolled(tg - cp, Z, roll)


# ---- B4: the name on the cup, his hand at his pocket behind it; then up over the lid into his lens, then his eyes
N4 = Vector((sin(CUP_PHI), cos(CUP_PHI), 0.0))                # the side of the cup the name is written on
L4 = Vector((N4.y, -N4.x, 0.0))                               # screen-left for a camera that faces the name
CUP0 = Vector((CUP_AT.x, CUP_AT.y, 0.0))
PHONE4 = Vector((0.19, 14.69, 1.33))                          # where his phone is while he takes the photo (measured)
PB4 = Path([(0.0, CUP0 + N4 * 0.27 + Vector((0, 0, 0.985))), (1.0, CUP0 + N4 * 0.25 + Vector((0, 0, 1.0))),
            (1.9, (0.24, 15.02, 1.30)), (2.9, (0.245, 15.0, 1.31)), (4.0, (0.27, 14.96, 1.40))])


def camB4(t):
    u = t - T4
    name = CUP0 + N4 * 0.035 + L4 * 0.05 + Vector((0, 0, 0.985))
    aim = PHONE4.lerp(Vector((0.0, 14.48, 1.60)), 0.38)       # between the phone and his eye
    eyes = Vector((0.08, 14.47, 1.55))
    tg = name.lerp(aim, ramp(u, 1.0, 1.9)).lerp(eyes, ramp(u, 2.9, 3.7))
    lens = 40.0 - 14.0 * ramp(u, 1.0, 1.9) + 4.0 * ramp(u, 2.9, 3.8)
    return PB4(u), tg, lens


# ---- B56: first person. He checks the three photos, looks up, whips to the sign and the lens crashes in on it
UP_DOWN = Vector((0.0, 1.0, 0.6)).normalized()                # keeps the far side of the table at the top of the frame


def camB56(t):
    u = t - T5
    v = t - T6
    lean = LEAN5 * (1 - ramp(v, 0.15, 0.9))
    eye = Vector((HT.x, HT.y + 0.62 * sin(lean) + 0.04, 1.05 + 0.60 * cos(lean) + 0.02))
    gx = skey([(0.0, PH_X['14']), (0.85, PH_X['14']), (1.2, PH_X['pro']), (1.95, PH_X['pro']), (2.3, PH_X['duo']),
               (2.62, PH_X['duo']), (2.80, PH_X['14']), (2.98, PH_X['14']), (3.14, PH_X['duo']), (3.30, PH_X['duo']),
               (3.5, PH_X['pro'])], u)                        # follows the finger, then a double take
    photos = Vector((0.5 * gx, PH_Y + 0.03, 0.93))
    w = ramp(v, 0.45, 0.95)
    tg = photos.lerp(SIGN_C + Vector((0, -0.07, 0)), w)
    d = (tg - eye).normalized()
    lens = 24.0 + 16.0 * ramp(v, 1.05, 1.5) + 2.0 * ramp(v, 1.5, 3.5)
    return eye + d * 0.17, tg, lens, UP_DOWN.lerp(Z, w)


# ---- B7a: low across the table. The raised Duo sits in a skylight, the SOLD OUT signs hang behind him unseen
# by him, and when the staff member shakes his head the frame capsizes: a slow half roll, his world upside down
SKY7 = Vector((0.0, 10.5, 5.6))
DUO_UP = Vector((-0.377, 14.364, 2.132))                      # the Duo at the top of his arm (measured)


def camB7a(t):
    u = t - T7
    cp = DUO_UP - (SKY7 - DUO_UP) * ((DUO_UP.z - 1.0) / (SKY7.z - DUO_UP.z))      # camera, Duo and skylight in one line
    tg = Vector((-0.60, HT.y + 0.1, 1.50)).lerp(Vector((-0.62, HT.y + 0.1, 1.74)), ramp(u, 0.1, 0.75))
    roll = pi * smooth((u - 1.2) / 1.7)
    return cp, tg, 16.0, rolled(tg - cp, Z, roll)


# ---- B7b: dolly zoom. The camera backs away and the lens tightens, so he stays put while the signs grow
def camB7b(t):
    x = clamp01((t - TB7) / (30.0 - TB7))
    D = 1.9 + 3.6 * trap(x, 0.30, 0.25)
    cp = Vector((0.0, HT.y + D, 1.65 + 0.03 * (D - 1.9)))
    return cp, Vector((0.0, HT.y, 1.35 + 0.20 * (D - 1.9))), 18.0 * D / 3.37


SHOTS = [("B1", 1, fr(T2) - 1, camB1, 0.1, EXT_ROOT, hero_ext), ("B2", fr(T2), fr(T3) - 1, camB2, 0.05, INT_ROOT, hero_int),
         ("B3", fr(T3), fr(T4) - 1, camB3, 0.05, INT_ROOT, hero_int), ("B4", fr(T4), fr(T5) - 1, camB4, 0.02, INT_ROOT, hero_int),
         ("B56", fr(T5), fr(T7) - 1, camB56, 0.05, INT_ROOT, hero_int),
         ("B7a", fr(T7), fr(TB7) - 1, camB7a, 0.05, INT_ROOT, hero_int), ("B7b", fr(TB7), NF, camB7b, 0.1, INT_ROOT, hero_int)]


def after_finish():
    """Cut B extras, after finish(): the B2 camera starts above the ceiling, so its near clip hides the ceiling
    slab and the skylight discs until it has dropped below them."""
    cd = bpy.data.cameras[PX + "Cam_B2"]
    f0, f1 = fr(T2), fr(T3) - 1
    frames = [float(f) for f in range(f0, f1 + 1)]
    set_curve(cd, "clip_start", 0, frames, [max(0.05, PB2((f - 1) / FPS - T2).z - 5.56) for f in range(f0, f1 + 1)])
    scn.camera = bpy.data.objects[PX + "Cam_B1"]
    scn.frame_set(1)
