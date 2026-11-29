# Apple Store previz, cut C: cut B with the opening Yuval asked for on 2026-11-29, as ONE continuous drone shot
# of 15 seconds with no visible cut:
#   from high over Fifth Avenue it dives to the plaza while he walks into the glass cube under the glowing logo,
#   flies in through the door after him, follows him down the spiral staircase and out into the store, then
#   overtakes him, races ahead between the two crowds, turns 180 degrees and settles behind the comparison table,
#   facing him as he walks up weighing the two phones; it rocks with the phones and pushes in to his face.
# The rest of the film is cut B, tightened to fit 30 seconds.
#
# Run in one namespace, in this order:
#   ns = {"DEFER_BAKE": True, "OPEN_STAIRWELL": True,
#         "STAIR_SPEC": dict(y=2.8, phase=3.24, n=14, rise=0.40, step=0.40, glass=False)}
#   exec(build_previz_apple_store.py, ns)        # the scene, with a real stairwell in the cube
#   exec(cameras_apple_store_alt.py, ns)         # cut B's cameras (PB3 and camB4 ... camB7b are reused here)
#   exec(this file, ns)
#   ns["bake_all"](); result = ns["finish"](); ns["after_finish_c"]()
#
# How the one-shot works. The plaza and the store are two sets, 600 m apart. The cube has a real well with the
# store's own staircase built down it, tread for tread, and the store's staircase stands at the same angles.
# One camera path and one walking path are written in plaza coordinates; in the store they are the same paths
# moved by EXT2INT. The picture switches from the plaza camera to the store camera on the frame the drone drops
# below the store's ceiling (TX): the treads, the glass core and the man are in the same place in both sets,
# so the join does not show.
# The two phones come into his hands while the drone has passed him and has not yet turned round (T_SWAP).
# The coffee cup is not carried in this cut: it stands on the comparison table from the start.
#
#   C1   0.0 -  7.6  drone: sky, dive, door, into the stairwell (plaza set)
#   C2   7.6 - 15.0  the same shot: down the stairs, into the store, overtake, 180-degree turn, the dilemma
#   C4  15.0 - 18.6  cut B shot 4, "Logan" macro into his lens (10% faster)
#   C56 18.6 - 25.0  cut B shot 5, his point of view, whip and crash zoom on the sign (taps 17% faster)
#   C7a 25.0 - 27.9  cut B shot 6, the raised Duo in the skylight, the frame capsizes
#   C7b 27.9 - 30.0  cut B shot 7, dolly zoom, SOLD OUT (the zoom completes in the shorter time)

T4N, T5N, T6N, T7N = 15.0, 18.625, 21.625, 25.0  # new times of the old cuts T4 ... T7
TB7N = 27.875                                    # the cut before the dolly zoom
SEGS = [(0.0, T4N, 0.0, T4), (T4N, T5N, T4, T5), (T5N, T6N, T5, T6), (T6N, T7N, T6, T7),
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


def E(x, y, z=0.0):
    """A point given in store coordinates, as plaza coordinates (the paths below are written in those)."""
    return (x - EXT2INT.x, y - EXT2INT.y, z - EXT2INT.z)


# ---------------------------------------------------------------- the hero: door, stairs, store, the dilemma
TD, TS, TB = 2.4, 5.1, 8.6                       # through the door, onto the top tread, off the bottom tread
T_HS = 13.1                                      # he stops between the two crowds
T_W0 = 10.0                                      # the weighing of the two phones starts (he is out of frame)
T_SWAP = round(10.2 * FPS) / FPS                 # the phones are in his hands from here
V_OUT = 1.6


def on_stair(s):
    a = A_TOP - TURN * s
    return Vector((EXT_AX.x + R_ST * cos(a), EXT_AX.y + R_ST * sin(a), Z_TOP + (Z_LOW - Z_TOP) * s))


def _stair_t(t):
    return on_stair((t - TS) / (TB - TS))


P_TOP = on_stair(0.0)
P_IN = Path([(TD - 1.0, (0.3, -5.0 - V_OUT, 0.15)), (TD, (0.3, -5.0, 0.15)), (TD + 1.35, (-1.2, -2.6, 0.15)),
             (TS, (P_TOP.x, P_TOP.y, 0.15)), (TS + 0.4, tuple(_stair_t(TS + 0.4)))])
P_OUT = Path([(TB - 0.4, tuple(_stair_t(TB - 0.4))), (TB, tuple(_stair_t(TB))), (TB + 0.65, E(-1.55, 4.0)),
              (TB + 1.35, E(-0.75, 5.3)), (TB + 2.0, E(-0.15, 6.6)), (T_HS, E(HS.x, HS.y))])


def hero_xyz(t):
    """His feet during the continuous shot, in plaza coordinates."""
    if t < TD:
        return Vector((0.3, -5.0 - V_OUT * (TD - t), 0.15))
    if t < TS:
        p = P_IN(t)
        return Vector((p.x, p.y, 0.15 + (Z_TOP - 0.15) * ramp(t, TS - 0.25, TS)))
    if t < TB:
        return _stair_t(t)
    p = P_OUT(t)
    return Vector((p.x, p.y, Z_LOW + (-WELL_DROP - Z_LOW) * ramp(t, TB, TB + 0.25)))


def scale_k(t):
    u = t - T_W0
    return sin(SCALE_PHASE(u)) * (1 - ramp(u, 4.1, 4.5)) if u > 0 else 0.0


def hero_pose(t, off):
    p = hero_xyz(t) + off
    P = {'pos': (p.x, p.y, p.z)}
    if t < T_SWAP - 1e-9:
        P['head_pitch'] = -radians(10) * bump(t, TS - 0.2, TS + 0.3, TB - 0.3, TB + 0.3)
    else:                                        # a phone in each hand, weighed like a pair of scales, also while walking
        u = t - T_W0
        k = scale_k(t)
        w = ramp(t, T_SWAP, T_SWAP + 0.25)
        idea = ramp(u, 4.1, 4.6)
        P['handR'] = (Vector((p.x + 0.27, p.y + 0.32, p.z + 1.27 + 0.16 * k)), w)
        P['handL'] = (Vector((p.x - 0.27, p.y + 0.32, p.z + 1.27 - 0.16 * k)), w)
        P['head_yaw'] = -radians(38) * k
        P['head_pitch'] = -radians(20) * (1 - idea) + radians(6) * idea
        P['tor_rz'] = -radians(9) * k
        if t > T_HS - 0.6:
            P['psi'] = 0.0
    return P


def hero_open(t):                                # the man on the plaza and in the well
    return hero_pose(t, Vector((0, 0, 0)))


def hero_open_int(t):                            # the same man in the store set
    return hero_pose(t, EXT2INT)


def hero_new(t):
    return hero_open_int(t) if t < T4N - 1e-9 else hero_int(TW(t))


# ---------------------------------------------------------------- the drone
LAG = 0.7                                        # the drone is this far behind him on the stairs, in seconds
CAM_R, CAM_UP = 1.40, 2.10                       # its radius on the spiral and its height above the tread below
T_S0, T_S1 = 9.8, 10.95                          # it turns round between these times
T_B3 = 11.1                                      # from here it is on the path of cut B's rocking push-in


def _cam_stair(t):
    s = clamp01((t - LAG - TS) / (TB - TS))
    a = A_TOP - TURN * s
    return (EXT_AX.x + CAM_R * cos(a), EXT_AX.y + CAM_R * sin(a), Z_TOP + (Z_LOW - Z_TOP) * s + CAM_UP)


def _b3(u):                                      # cut B's push-in path, in plaza coordinates
    q = PB3(u)
    return E(q.x, q.y, q.z)


_keys = [(0.0, (4.0, -62.0, 44.0)), (0.9, (2.8, -38.0, 22.0)), (1.7, (1.4, -20.0, 8.5)), (2.5, (0.5, -10.4, 3.7)),
         (3.3, (0.2, -5.7, 2.3)), (4.2, (-0.7, -3.4, 2.35)), (5.0, (-1.15, -1.6, 2.4))]
_t = TS + LAG
while _t < TB + LAG + 0.01:                      # the spiral, sampled every 0.3 s
    _keys.append((_t, _cam_stair(_t)))
    _t += 0.3
_keys += [(TB + LAG + 0.45, E(-1.05, 5.0, 2.5)),         # over his head
          (TB + LAG + 0.9, E(-0.5, 9.5, 2.6)),           # racing up the aisle between the two crowds
          (TB + LAG + 1.4, E(-0.15, 13.6, 2.0)),         # sinking toward the comparison table while it turns
          (T_B3, _b3(T_B3 - T_W0)), (T_W0 + 1.4, _b3(1.4)), (T_W0 + 2.9, _b3(2.9)), (T_W0 + 4.2, _b3(4.2)),
          (T_W0 + 5.0, _b3(5.0)), (T_W0 + 6.0, _b3(5.0))]
PC = Path(_keys)
PT = Path([(0.0, (0.0, -3.0, 6.6)), (1.7, (0.0, -4.0, 5.6)), (2.5, (0.1, -4.6, 3.4)), (3.3, (-0.4, -3.0, 2.0))])
AHEAD = Vector(E(0.0, 11.0, 2.2))                # up the aisle, between the two crowds

# the frame on which the drone drops below the store's ceiling: the hidden join
TX = TS + LAG + (TB - TS) * (Z_TOP + CAM_UP - (5.6 - WELL_DROP) + 0.05) / (Z_TOP - Z_LOW)
TX = round(TX * FPS) / FPS


def _b3_s(t):
    return ramp(t - T_W0, 0.6, 4.3)


def _tg_before(t):                               # what it looks at until it starts to turn
    chest = hero_xyz(t) + Vector((0, 0, 1.2))
    return PT(t).lerp(chest, ramp(t, 2.5, 3.3)).lerp(AHEAD, ramp(t, TB + 0.6, TB + LAG + 0.5))


def _tg_after(t):                                # what it looks at once it has turned: him, from the front
    p = hero_xyz(t)
    return Vector((p.x, p.y, p.z + 1.42 + 0.22 * _b3_s(t)))


_d0 = (_tg_before(T_S0) - PC(T_S0)).normalized()
_d1 = (_tg_after(T_S1) - PC(T_S1)).normalized()
_a0, _a1 = atan2(_d0.y, _d0.x), atan2(_d1.y, _d1.x)
while _a1 < _a0:                                 # turn by the west, past the Duo crowd: the sign on the east pier
    _a1 += 2 * pi                                # stays unseen until he notices it later in the film


def camC(t):
    cp = PC(t)
    if t < T_S0:
        tg = _tg_before(t)
    elif t < T_S1:                               # the 180-degree turn, by heading, so it sweeps the room
        w = smooth((t - T_S0) / (T_S1 - T_S0))
        a = _a0 + (_a1 - _a0) * w
        zc = _d0.z + (_d1.z - _d0.z) * w
        h = (1.0 - zc * zc) ** 0.5
        tg = cp + Vector((h * cos(a), h * sin(a), zc)) * 6.0
    else:
        tg = _tg_after(t)
    lens_b3 = 20.0 + 22.0 * _b3_s(t)
    lens = skey([(0.0, 24.0), (2.5, 20.0), (3.4, 17.0), (TB + 0.7, 16.0), (T_S1, 20.0 + 22.0 * _b3_s(T_S1))], t) \
        if t < T_S1 else lens_b3
    bank = -radians(10) * bump(t, TS + 0.4, TS + 1.1, TB + 0.1, TB + 0.9)       # leans into the turn of the stair
    bank += radians(9) * bump(t, T_S0, T_S0 + 0.3, T_S1 - 0.25, T_S1 + 0.15)    # and into the turn-around
    bank += -radians(13) * scale_k(t) * (1 - 0.3 * _b3_s(t)) * ramp(t, T_B3 - 0.1, T_B3 + 0.7)   # rocks with the phones
    return cp, tg, lens, rolled(tg - cp, Z, bank)


def camC_int(t):
    cp, tg, lens, up = camC(t)
    return cp + EXT2INT, tg + EXT2INT, lens, up


def camC7b(t):                                   # the dolly zoom, finished in the 2.1 s that are left
    return camB7b(TB7 + (t - TB7N) * (30.0 - TB7) / (30.0 - TB7N))


SHOTS = [("C1", 1, fr(TX) - 1, camC, 0.08, EXT_ROOT, hero_open),
         ("C2", fr(TX), fr(T4N) - 1, camC_int, 0.08, INT_ROOT, hero_open_int),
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
    never = lambda t: False
    show(CUP_H_EXT, never)                                    # no cup in his hand in this cut:
    show(CUP_H_INT, never)
    show(cup_root, lambda t: True)                            # it stands on the comparison table all along
    show(PRO_HAND, lambda t: T_SWAP - 1e-6 <= t < T4N - 1e-6)
    show(DUO_HAND, lambda t: T_SWAP - 1e-6 <= t < T4N - 1e-6 or TW(t) >= T7)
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
    for idx in range(4):                                      # plaza sun until the hidden join, store light after it
        set_curve(sun, "rotation_quaternion", idx, ALLF, [SUN_Q[0 if i * H < TX - 1e-6 else 1][idx] for i in range(NF)])
    scn.camera = bpy.data.objects[PX + "Cam_C1"]
    scn.frame_set(1)
    return {"TX": TX, "TX_frame": fr(TX), "cuts": [TX, T4N, T5N, T7N, TB7N]}
