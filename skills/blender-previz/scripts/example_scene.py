# The smallest complete previz made with previz_kit.py: 8 seconds, three shots, 1:1.
# A man walks across a small plaza to a coffee kiosk, a cup appears on the counter, he reaches for it and
# the barista waves. Copy this file as the starting point of a new scene script.
#
# Run in Blender through the MCP:
#   p = r"...\example_scene.py"; ns = {}; exec(compile(open(p, encoding="utf-8").read(), p, "exec"), ns); result = ns["result"]
# Set DEFER_FINISH = True in the namespace to stop before the bake (to swap the shot list for another cut).
KIT = globals().get("KIT") or r"C:\Users\User\.claude\skills\blender-previz\scripts\previz_kit.py"
exec(compile(open(KIT, encoding="utf-8").read(), KIT, "exec"), globals())

setup("KitDemo_Previz", "KD_", seconds=8, fps=24, size=(1080, 1080))
sky(0.70)
sun_light((0.33, 0.46, -0.82), 2.2)

T2, T3 = snap(3.2), snap(5.6)                       # cut points, seconds, on frame boundaries
KIOSK_Y = 2.0                                       # the open front of the kiosk; the counter stands just south of it
CUP = Vector((0.35, 1.42, 1.05))                    # where the cup stands on the counter

# ---- the set: one painted mesh for the solid shapes, one for the glowing ones
S = PB()
G = PB(M_GLOW)
S.poly([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], (0.24, 0.24, 0.26))      # ground far around
S.box(-12, 12, -12, 8, 0, 0.05, (0.62, 0.61, 0.59))                                       # the plaza
for g in range(-12, 13, 4):                                                               # paving joints give scale
    S.box(g - 0.02, g + 0.02, -12, 8, 0.05, 0.055, (0.53, 0.52, 0.50))
KIOSK = (0.20, 0.36, 0.30)
S.box(-2.2, 2.2, 4.4, 4.6, 0, 3.0, KIOSK)                                                 # the kiosk: back wall,
S.box(-2.2, -2.0, KIOSK_Y, 4.6, 0, 3.0, KIOSK)                                            # two side walls,
S.box(2.0, 2.2, KIOSK_Y, 4.6, 0, 3.0, KIOSK)
S.box(-2.4, 2.4, KIOSK_Y - 0.2, 4.8, 3.0, 3.15, (0.93, 0.92, 0.88))                       # a roof; the front is open
G.box(-1.7, 1.7, 4.36, 4.4, 1.2, 2.5, (0.98, 0.95, 0.82))                                 # a lit menu wall inside
table(S, 0.0, 1.6, 3.6, 0.6, h=1.05)                                                      # the counter
tower(S, -40, -16, 10, 30, 42, (0.74, 0.70, 0.63))
tower(S, 16, 40, 10, 30, 60, (0.36, 0.46, 0.56), glass=True)
tree(S, -8, -4)
tree(S, 8, -6)
street_lamp(S, -5.0, -9.5)
S.obj("Plaza", C_SET)
G.obj("Kiosk_Window", C_SET, shadow=False)
sign_board("Kiosk_Sign", [("COFFEE", 2.0), "open all night"], (0, KIOSK_Y - 0.23, 3.55), 3.2, 0.8, face='S')

cup = PB()
cup.limb((0, 0, 0), (0, 0, 0.14), 0.035, (0.97, 0.97, 0.95), 16, r2=0.045)
cup_ob = cup.obj("Cup", C_PROPS)
cup_ob.location = CUP
show(cup_ob, lambda t: t >= 4.6)                    # the barista puts it down out of sight: it simply appears


# ---- who does what, and when: one function per character, time in seconds -> pose
def hero(t):
    y = -9.0 + 10.0 * trap(t / 4.2, 0.10, 0.25)     # walks north, eases to a stop at the counter
    P = {'pos': (0.3, y), 'psi': 0.0}
    reach = ramp(t, 5.0, 5.9)
    if reach > 0:
        P['handR'] = (CUP + Vector((0, -0.03, 0.08)), reach)       # hand to the cup, by inverse kinematics
        P['look'] = (CUP, reach)
        P['lean'] = radians(8) * reach
    return P


def barista(t):
    wave = bump(t, 5.6, 6.1, 7.4, 7.9)
    return {'pos': (-0.4, 2.9), 'psi': pi,                          # stands behind the counter, faces south
            'armR': (0.0, -radians(150) - radians(14) * sin(9 * t), radians(20), wave),
            'look': (Vector((0.3, 1.0, 1.6)), 1.0)}


def passer(t):
    return {'pos': (-11.0 + 1.35 * t, -6.5)}        # no psi: the body turns to face where it walks


HERO = add_char("Hero", LOOK_HERO, hero)
add_char("Barista", look("barista", top=(0.55, 0.25, 0.12), low=(0.10, 0.10, 0.12), short=True), barista)
add_char("Passerby", random_look(), passer, phase0=1.3)


# ---- cameras: each returns (position, target, lens[, up]) for a time in seconds
P1 = Path([(0.0, (6.0, -20.0, 11.0)), (1.6, (4.0, -15.5, 6.0)), (3.2, (1.6, -12.0, 2.2))])


def cam1(t):                                        # crane down behind him as he crosses the plaza
    return P1(t), Vector((0.2, hero(t)['pos'][1] + 3.0, 1.5)), 24.0


def cam2(t):                                        # low from the side, travelling with him to the counter
    y = hero(t)['pos'][1]
    return Vector((4.2, y - 0.6, 0.55)), Vector((0.3, y + 0.4, 1.25)), 28.0


def cam3(t):                                        # straight down on the counter, sinking and turning a quarter
    u = t - T3
    c = Vector((0.3, 1.2, 5.6 - 2.4 * smooth(u / 2.4)))
    a = radians(90) * (1 - smooth(u / 2.0))
    return c, Vector((c.x, c.y, 0.0)), 28.0, Vector((sin(a), cos(a), 0.0))


shot("1", 0.0, cam1)
shot("2", T2, cam2)
shot("3", T3, cam3)

if globals().get("DEFER_FINISH"):
    result = {"scene": scn.name, "deferred": True}
else:
    bake_all()
    result = finish()
