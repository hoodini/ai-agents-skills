# Apple Store previz, cut C: cut B with a new opening that Yuval asked for on 2026-11-29.
# One continuous drone shot: from high over Fifth Avenue it dives to the plaza while he walks into the glass
# cube under the glowing logo, flies in through the door after him, follows him down the spiral staircase and
# out into the store between the two crowds. The rest of the film is cut B, tightened to fit 30 seconds.
#
# Run in one namespace, in this order:
#   ns = {"DEFER_BAKE": True, "OPEN_STAIRWELL": True,
#         "STAIR_SPEC": dict(y=2.8, phase=3.24, n=14, rise=0.40, step=0.40, glass=False)}
#   exec(build_previz_apple_store.py, ns)        # the scene, with a real stairwell in the cube
#   exec(cameras_apple_store_alt.py, ns)         # cut B's cameras (camB3 ... camB7b are reused here)
#   exec(this file, ns)
#   ns["bake_all"](); result = ns["finish"](); ns["after_finish_c"]()
#
# How the one-shot works. The plaza and the store are two sets, 600 m apart. The cube now has a real well with
# the store's own staircase built down it, tread for tread, and the store's staircase stands at the same angles.
# One camera path and one walking path are written in plaza coordinates; in the store they are the same paths
# moved by EXT2INT. The picture switches from the plaza camera to the store camera on the frame the drone drops
# below the store's ceiling (TX): the treads, the glass core and the man are in the same place in both sets,
# so the cut does not show.
#
#   C1   0.0 -  7.9  drone: sky, dive, door, into the stairwell (plaza set)
#   C2   7.9 - 11.0  the same shot continues: down the stairs and out into the store (store set)
#   C3  11.0 - 15.0  cut B shot 3, the frame rocking with the phones (played 25% faster)
#   C4  15.0 - 18.6  cut B shot 4, "Logan" macro into his lens (10% faster)
#   C56 18.6 - 25.0  cut B shot 5, his point of view, whip and crash zoom on the sign (taps 17% faster)
#   C7a 25.0 - 27.9  cut B shot 6, the raised Duo in the skylight, the frame capsizes
#   C7b 27.9 - 30.0  cut B shot 7, dolly zoom, SOLD OUT (the zoom completes in the shorter time)

T3N, T4N, T5N, T6N, T7N = 11.0, 15.0, 18.625, 21.625, 25.0     # new times of the old cuts T3 ... T7
TB7N = 27.875                                    # the cut before the dolly zoom
SEGS = [(0.0, T3N, 0.0, T3), (T3N, T4N, T3, T4), (T4N, T5N, T4, T5), (T5N, T6N, T5, T6), (T6N, T7N, T6, T7),
        (T7N, T7N + 6.0, T7, T7 + 6.0)]


def TW(t):
    """Film time -> the time of the original action (cuts A and B), piecewise linear."""
    t = t + 1e-9                                 # frame times that fall a hair short of a cut still land on it
    for a, b, c, d in SEGS:
        if t < b:
            return c + (t - a) * (d - c) / (b - a)
    return SEGS[-1][3]


# ---------------------------------------------------------------- the staircase, as numbers
R_ST = 1.62                                      # radius of the walking line on the treads
K_TOP = int(round((WELL_DROP - 0.3) / ST['rise']))
A_BOT = ST['phase']                              # angle of the bottom tread
TURN = ST['step'] * K_TOP                        # how far the stair winds from the plaza to the store floor
A_TOP = A_BOT + TURN
Z_TOP = 0.3 + ST['rise'] * K_TOP - WELL_DROP + 0.03          # his feet on the top tread (plaza coordinates)
Z_LOW = 0.3 - WELL_DROP + 0.03                               # on the bottom tread
EXT_AX = Vector((WELL_C[0], WELL_C[1], 0.0))
EXT2INT = Vector((STAIR.x - WELL_C[0], STAIR.y - WELL_C[1], WELL_DROP))     # plaza coordinates -> store coordinates

# ---------------------------------------------------------------- the hero: door, stairs, into the store
TD, TS, TB = 2.6, 5.3, 8.9                       # through the door, onto the top tread, off the bottom tread
V_OUT = 1.6


def on_stair(s):
    a = A_TOP - TURN * s
    return Vector((EXT_AX.x + R_ST * cos(a), EXT_AX.y + R_ST * sin(a), Z_TOP + (Z_LOW - Z_TOP) * s))


def _stair_t(t):
    return on_stair((t - TS) / (TB - TS))


P_TOP = on_stair(0.0)
P_IN = Path([(TD - 1.0, (0.3, -5.0 - V_OUT, 0.15)), (TD, (0.3, -5.0, 0.15)), (TD + 1.35, (-1.2, -2.6, 0.15)),
             (TS, (P_TOP.x, P_TOP.y, 0.15)), (TS + 0.4, tuple(_stair_t(TS + 0.4)))])
P_OUT = Path([(TB - 0.4, tuple(_stair_t(TB - 0.4))), (TB, tuple(_stair_t(TB))),
              (TB + 0.7, (-1.55, 4.0 - EXT2INT.y, -WELL_DROP)), (TB + 1.4, (-0.75, 5.3 - EXT2INT.y, -WELL_DROP)),
              (T3N, (-0.15, 6.5 - EXT2INT.y, -WELL_DROP)), (T3N + 1.0, (0.0, 8.5 - EXT2INT.y, -WELL_DROP))])


def hero_xyz(t):
    """His feet during the opening, in plaza coordinates."""
    if t < TD:
        return Vector((0.3, -5.0 - V_OUT * (TD - t), 0.15))
    if t < TS:
        p = P_IN(t)
        return Vector((p.x, p.y, 0.15 + (Z_TOP - 0.15) * ramp(t, TS - 0.25, TS)))
    if t < TB:
        return _stair_t(t)
    p = P_OUT(t)
    return Vector((p.x, p.y, Z_LOW + (-WELL_DROP - Z_LOW) * ramp(t, TB, TB + 0.25)))


def hero_open(t):                                # the man on the plaza and in the well
    p = hero_xyz(t)
    return {'pos': (p.x, p.y, p.z), 'armL': CUP_CARRY, 'head_pitch': -radians(10) * bump(t, TS - 0.2, TS + 0.3, TB - 0.3, TB + 0.3)}


def hero_open_int(t):                            # the same man in the store set
    P = hero_open(t)
    p = P['pos']
    P['pos'] = (p[0] + EXT2INT.x, p[1] + EXT2INT.y, p[2] + EXT2INT.z)
    return P


def hero_new(t):
    return hero_open_int(t) if t < T3N - 1e-9 else hero_int(TW(t))


# ---------------------------------------------------------------- the drone
LAG = 0.7                                        # the drone is this far behind him on the stairs, in seconds
CAM_R, CAM_UP = 1.40, 2.10                       # its radius on the spiral and its height above the tread below


def _cam_stair(t):
    s = clamp01((t - LAG - TS) / (TB - TS))
    a = A_TOP - TURN * s
    return (EXT_AX.x + CAM_R * cos(a), EXT_AX.y + CAM_R * sin(a), Z_TOP + (Z_LOW - Z_TOP) * s + CAM_UP)


_keys = [(0.0, (4.0, -62.0, 44.0)), (1.0, (2.8, -38.0, 22.0)), (1.9, (1.4, -20.0, 8.5)), (2.7, (0.5, -10.4, 3.7)),
         (3.5, (0.2, -5.7, 2.3)), (4.4, (-0.7, -3.4, 2.35)), (5.2, (-1.15, -1.6, 2.4))]
_t = TS + LAG
while _t < TB + LAG + 0.01:                      # the spiral, sampled every 0.3 s
    _keys.append((_t, _cam_stair(_t)))
    _t += 0.3
_keys += [(TB + 1.25, (-1.78, 2.55 - EXT2INT.y, 2.25 - WELL_DROP)), (T3N, (-0.7, 3.0 - EXT2INT.y, 2.6 - WELL_DROP)),
          (T3N + 1.0, (-0.4, 3.8 - EXT2INT.y, 2.8 - WELL_DROP))]
PC = Path(_keys)
PT = Path([(0.0, (0.0, -3.0, 6.6)), (1.9, (0.0, -4.0, 5.6)), (2.7, (0.1, -4.6, 3.4)), (3.5, (-0.4, -3.0, 2.0))])
AHEAD = Vector((0.0, 9.5 - EXT2INT.y, 2.3 - WELL_DROP))       # the two crowds and their signs, seen from the stair

# the frame on which the drone drops below the store's ceiling: the hidden cut
TX = TS + LAG + (TB - TS) * (Z_TOP + CAM_UP - (5.6 - WELL_DROP) + 0.05) / (Z_TOP - Z_LOW)
TX = round(TX * FPS) / FPS


def camC(t):
    cp = PC(t)
    chest = hero_xyz(t) + Vector((0, 0, 1.2))
    tg = PT(t).lerp(chest, ramp(t, 2.7, 3.5)).lerp(AHEAD, 0.8 * ramp(t, TB + 0.8, T3N))
    lens = skey([(0.0, 24.0), (2.7, 20.0), (3.6, 17.0), (TB + 0.7, 16.0), (T3N, 18.0)], t)
    bank = -radians(10) * bump(t, TS + 0.4, TS + 1.1, TB + 0.1, TB + 0.9)   # leans into the turn of the stair
    return cp, tg, lens, rolled(tg - cp, Z, bank)


def camC_int(t):
    cp, tg, lens, up = camC(t)
    return cp + EXT2INT, tg + EXT2INT, lens, up


def camC7b(t):                                   # the dolly zoom, finished in the 2.1 s that are left
    return camB7b(TB7 + (t - TB7N) * (30.0 - TB7) / (30.0 - TB7N))


SHOTS = [("C1", 1, fr(TX) - 1, camC, 0.08, EXT_ROOT, hero_open),
         ("C2", fr(TX), fr(T3N) - 1, camC_int, 0.08, INT_ROOT, hero_open_int),
         ("C3", fr(T3N), fr(T4N) - 1, lambda t: camB3(TW(t)), 0.05, INT_ROOT, hero_new),
         ("C4", fr(T4N), fr(T5N) - 1, lambda t: camB4(TW(t)), 0.02, INT_ROOT, hero_new),
         ("C56", fr(T5N), fr(T7N) - 1, lambda t: camB56(TW(t)), 0.05, INT_ROOT, hero_new),
         ("C7a", fr(T7N), fr(TB7N) - 1, lambda t: camB7a(TW(t)), 0.05, INT_ROOT, hero_new),
         ("C7b", fr(TB7N), NF, camC7b, 0.1, INT_ROOT, hero_new)]

# ---------------------------------------------------------------- everyone else follows the re-timed film
for _ch in CHARS:
    if _ch is HERO_E:
        _ch['fn'] = hero_open
    elif _ch is HERO:
        _ch['fn'] = hero_new
    elif _ch['name'].startswith(("Passerby", "Tourist")):
        pass                                     # the plaza keeps real time
    else:
        _ch['fn'] = (lambda t, f=_ch['fn']: f(TW(t)))


def after_finish_c():
    """After finish(): the prop schedule, the flash and the sun again, on the re-timed film."""
    show(CUP_H_INT, lambda t: TW(t) < T3)
    show(cup_root, lambda t: TW(t) >= T3)
    show(PRO_HAND, lambda t: T3 <= TW(t) < T4)
    show(DUO_HAND, lambda t: T3 <= TW(t) < T4 or TW(t) >= T7)
    show(OWN_HAND, lambda t: T4 + 0.55 <= TW(t) < T5)
    show(PH_TABLE['pro'], lambda t: TW(t) >= T4)
    show(PH_TABLE['duo'], lambda t: T4 <= TW(t) < T7)
    show(PH_TABLE['14'], lambda t: TW(t) >= T5)
    for tag in ("Pro", "Duo"):
        show(DEMO[tag], lambda t: TW(t) < T5)
        show(SOLD[tag], lambda t: TW(t) >= T7)
    for ob, tl in BAGS:
        if tl < 0:
            show(ob, lambda t, a=-1.0 - tl: TW(t) < a)
        else:
            show(ob, lambda t, a=tl: TW(t) >= a)
    set_curve(flash_d, "energy", 0, ALLF, [6.0 if abs(TW(i * H) - T_FLASH) < 0.07 else 0.0 for i in range(NF)])
    for idx in range(4):                                      # plaza sun until the hidden cut, store light after it
        set_curve(sun, "rotation_quaternion", idx, ALLF, [SUN_Q[0 if i * H < TX - 1e-6 else 1][idx] for i in range(NF)])
    scn.camera = bpy.data.objects[PX + "Cam_C1"]
    scn.frame_set(1)
    return {"TX": TX, "TX_frame": fr(TX), "cuts": [TX, T3N, T4N, T5N, T7N, TB7N]}
