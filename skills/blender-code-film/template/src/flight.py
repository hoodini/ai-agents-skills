"""One unbroken take: 30 seconds along a single flight line. python film.py BUILD_DIR -> track.npz

The line lives in its own "flight frame": x is always ahead. Each world (0 Honolulu, 1 above the clouds, 2 New York) only knows how to
place that frame in itself (a turn and an offset). So position, speed, bank, gaze and wing beat are continuous everywhere by construction,
and the passage from one world to the next happens inside a cloud that is also defined in the flight frame, identical on both sides."""
import os, sys
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
FPS = int(os.environ.get('FPS', 30))                # 30 or 60; the exposure time stays the same
NF, SHUT, DT = 30 * FPS, .30 / 30, 1 / 480
SEAM = (11.2, 17.4)                                # the two moments deep inside cloud
OVER = 8 * FPS // 30                                           # frames rendered in both worlds round a seam and cross-faded
D = np.radians


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def keys(T, K, smooth=0.):
    t, v = np.array([k[0] for k in K], float), np.array([k[1] for k in K], float)
    o = PchipInterpolator(t, v, axis=0)(np.clip(T, t[0], t[-1]))
    return gaussian_filter1d(o, smooth / DT, axis=0, mode='nearest') if smooth else o


def wob(T, f, seed):
    g = np.random.default_rng(seed)
    return sum(np.sin(2 * np.pi * f * g.uniform(.6, 1.6) * T + g.uniform(0, 6.28)) for _ in range(5)) / 2.2


def frames(fwd, roll):
    f = unit(fwd)
    l = unit(np.cross([0, 0, 1.], f))
    u = np.cross(f, l)
    c, s = np.cos(roll)[:, None], np.sin(roll)[:, None]
    return np.stack([f, l * c + u * s, u * c - l * s], -1)


def direction(yaw, pitch):
    return np.stack([np.cos(pitch) * np.cos(yaw), np.cos(pitch) * np.sin(yaw), np.sin(pitch)], -1)


def rz(a):
    return np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1.]])


def main(B):
    w = np.load(B + '/world.npz')
    coast = lambda x: float(np.interp(x, w['cx'], w['cy']))
    T = np.arange(-.1, 30.1, DT)
    up = np.array([0, 0, .335])
    home, goal = w['perch'] + up, w['ledge'] + up
    # ---- Honolulu, in its own coordinates (he flies towards -x, Diamond Head ahead): time, metres ahead of the perch, metres from the waterline, height
    c0 = coast(home[0])
    off0 = home[1] - c0
    H = [(2.62, .15, 0, .06), (2.85, 1.5, .1, .62), (3.2, 5.2, .7, .55), (3.7, 13.5, 3.5, -2.6), (4.4, 29, 13, -11.)]
    P = [(t, home + [-a, o, z]) for t, a, o, z in H]
    for t, a, o, z in ((5.2, 50, -20, 10.5), (6.0, 73, 4, 5.4), (6.8, 97, 30, 3.0), (7.6, 122, 52, 2.3), (8.3, 146, 67, 3.0), (9.0, 171, 76, 7.5), (9.7, 198, 82, 20), (10.4, 226, 86, 42), (11.2, 258, 88, 75)):
        P.append((t, np.array([home[0] - a, coast(home[0] - a) + o, z])))
    R0, O0 = rz(np.pi), home
    F = [(t, R0.T @ (p - O0)) for t, p in P]
    # ---- above the clouds: steps from the first seam
    s1 = F[-1][1]
    for t, a, l, z in ((11.9, 36, 1, 26), (12.6, 76, 5, 36), (13.6, 134, 8, 35), (14.8, 204, -5, 37), (16.0, 272, -4, 34), (16.8, 316, 0, 15), (17.4, 346, 0, -10)):
        F.append((t, s1 + [a, l, z]))
    s2 = F[-1][1]
    # ---- New York, in its own coordinates (east along 34th Street)
    N = [(17.4, (-275, 5, 166)), (18.2, (-240, 3, 125)), (19.0, (-201, 0, 84)), (19.8, (-161, -2.2, 49)), (20.6, (-121, -3.2, 24.5)), (21.4, (-81, -2.4, 11.5)), (22.2, (-42, 1.4, 7.8)), (23.0, (-3, 2.9, 8.2)),
         (23.7, (32, 1.4, 11.2)), (24.3, (62, 5.0, 17)), (24.8, (87, 11.0, 25)), (25.2, (106, 14.55, 33)), (25.6, (123, 14.85, 42)), (26.0, (140, 14.75, 53)), (26.6, (164, 11.5, 74)), (27.2, (187, 10.2, 98)), (27.7, (204, 11.5, 117)),
         (28.1, (216.5, 14.6, 129.6))]
    N = [(t, np.array(p, float)) for t, p in N] + [(28.45, goal + [-5.6, -5.4, 2.6]), (28.75, goal + [-1.5, -1.1, .75]), (28.95, goal + [-.18, -.06, .07]), (29.08, goal + [.02, 0, -.05]), (29.3, goal), (30.1, goal + [.004, 0, .004])]
    O2 = N[0][1] - s2
    F += [(t, p - O2) for t, p in N[1:]]
    # before the leap: small living movements round the perch
    pre = [(-.1, (0, 0, 0)), (.5, (.004, .002, .003)), (1.0, (.05, 0, -.012)), (1.5, (.085, 0, -.03)), (1.9, (.02, 0, .006)), (2.25, (-.03, 0, -.07)), (2.45, (-.02, 0, -.085))]
    F = [(t, np.array(p, float)) for t, p in pre] + F
    t, p = np.array([k[0] for k in F]), np.array([k[1] for k in F])
    V = PchipInterpolator(t, p, axis=0)(T)
    air = ss(3.2, 4.4, T) * (1 - ss(27.9, 28.5, T))
    V = gaussian_filter1d(V, .03 / DT, axis=0, mode='nearest') * (1 - air[:, None]) + gaussian_filter1d(V, .22 / DT, axis=0, mode='nearest') * air[:, None]
    V = V + np.stack([0 * T, .10 * wob(T, .45, 21) * air, .08 * wob(T, .6, 22) * air], 1)       # living air: he never flies on rails
    v = np.gradient(V, DT, axis=0)
    sp = np.linalg.norm(v, axis=1)
    go = ss(.8, 4., sp) * ss(2.6, 3.1, T)
    land = ss(28.25, 28.85, T)
    yaw = np.arctan2(v[:, 1], np.maximum(v[:, 0], 1e-3)) * go * (1 - land)
    yaw = gaussian_filter1d(yaw, .16 / DT, mode='nearest')
    pit = gaussian_filter1d(np.arctan2(v[:, 2], np.hypot(v[:, 0], v[:, 1])) * go * (1 - land), .16 / DT, mode='nearest')
    bank = -np.arctan(np.clip(gaussian_filter1d(np.gradient(yaw, DT), .16 / DT) * np.minimum(sp, 24) / 12., -1.5, 1.5)) * air
    bank += D(4) * np.sin((T - 12) * 1.1) * ss(12, 13, T) * (1 - ss(16, 17, T))
    # ---- where he looks: relative to the flight line, degrees. No whips: every turn takes at least a third of a second
    ly = keys(T, [(-.1, -15), (.50, -14), (.98, -2), (1.55, 2), (2.0, -9), (2.5, -5), (3.2, 0), (4.5, -4), (6.0, -8), (7.2, -14), (8.1, -22), (8.7, -10), (9.6, 0), (11.2, 0), (12.6, -6), (13.6, -14), (14.6, -10), (15.8, 0), (17.4, 0), (19, 0), (20.6, 2),
                   (22.5, -2), (22.9, -12), (23.4, -22), (23.8, -20), (24.1, -8), (24.5, 14), (25.0, 80), (25.35, 97), (25.95, 98), (26.5, 24), (26.9, -16), (27.5, -20), (28.1, -10), (28.6, 0), (29.1, 0), (29.5, -9), (30.1, -10)], .09)
    lp = keys(T, [(-.1, 5), (.50, 4), (.98, -40), (1.15, -72), (1.45, -72), (1.8, -14), (2.1, 3), (2.5, -3), (3.2, -10), (4.2, -8), (5.2, 0), (6.5, 2), (8.2, 3), (9.4, -14), (10.4, -20), (11.2, -14), (12.2, -8), (13.5, 3), (15., 2), (16.4, 2), (17.4, 14), (18.6, 20),
                   (20, 14), (21.6, 4), (23.0, 3), (23.7, -5), (24.1, -6), (24.5, -8), (25.0, -20), (25.4, -25), (25.95, -26), (26.5, -30), (27.2, -36), (27.8, -20), (28.4, -16), (28.8, -30), (29.1, -22), (29.5, 2), (30.1, 3)], .09)
    alive = .45 * wob(T, .5, 1), .40 * wob(T, .6, 2)
    body = frames(direction(yaw, pit * .6), bank)
    head = frames(direction(yaw + D(ly + alive[0]), pit + D(lp + alive[1])), bank * .35 + D(.5) * wob(T, .35, 3))
    # ---- wings
    amp = keys(T, [(-.1, 1), (4.2, 1), (4.6, .22), (6.6, .16), (7.0, .8), (8.0, .75), (8.4, .3), (8.8, 1), (11.6, 1), (12.4, .7), (12.9, .10), (14.6, .10), (15.0, .65), (16.2, .6), (16.7, .12), (20.4, .14), (21.0, .7), (22.6, .75), (23.0, .15), (23.6, .2), (24.1, 1), (24.85, .95), (25.1, .85), (25.95, .85), (26.2, 1), (30.1, 1)])
    fr = keys(T, [(-.1, 3.9), (4.2, 3.7), (4.7, 1.2), (6.6, 1.2), (7.0, 3.1), (8.0, 3.0), (8.8, 3.8), (11.4, 3.7), (12.4, 2.8), (12.9, .8), (14.6, .8), (15.0, 2.7), (16.2, 2.6), (16.7, .9), (20.4, 1.0), (21.0, 3.1), (22.6, 3.0), (23.0, 1.2), (23.6, 1.5), (24.1, 3.7), (24.85, 3.4), (25.05, .22), (25.9, .22), (26.15, 3.8), (28.2, 4.2), (30.1, 4.6)]) * (T > 2.52)
    ph = np.cumsum(fr) * DT
    for at, to in ((25.15, -.05), (29.06, 0.)):    # high wings at the mirror; the last stroke folds away above his head
        i = np.searchsorted(T, at)
        d = np.ceil(ph[i]) + to - ph[i]
        ph = ph + d * ss(at - 1.4, at - .2, T)
    fo = np.exp(keys(T, [(-.1, 4.5), (.7, 4.5), (1.1, np.log(.33)), (1.5, np.log(.33)), (1.95, 4.5), (6., 3.7), (8., 3.4), (10, 4.5), (17.5, 5), (21, 3.7), (24, 3.4), (25, .8), (25.9, .8), (26.5, 4), (28.2, 2.), (28.7, .4), (28.95, .2), (29.4, 4.8), (30.1, 5)]))
    S = dict(eye=V, body=body, head=head, phase=ph, amp=amp, focus=fo, planted=np.maximum((T < 2.60) * 1., (T > 29.0) * 1.), wings=((T > 2.50) & (T < 29.05)) * 1., bank=bank,
             ev0=keys(T, [(-.1, -.70), (2.5, -.80), (5.5, -1.40), (9.5, -1.50), (11.6, -1.2)]), ev1=keys(T, [(10.9, -.3), (12.4, -.15), (13.4, .9), (14.3, 1.5), (15.2, 1.2), (16.4, .15), (17.7, -.1)]),
             ev2=keys(T, [(17., .10), (19.0, .75), (21.5, 1.0), (24.4, .95), (25.1, 1.35), (25.9, 1.35), (26.6, .60), (30.1, .45)]))
    tt = np.arange(NF)[:, None] / FPS + np.array([-.5, 0, .5]) * SHUT
    x = np.clip((tt - T[0]) / DT, 0, len(T) - 1.001)
    i = x.astype(int)
    f = x - i
    O = {}
    for k, a in S.items():
        g = f[(...,) + (None,) * (a.ndim - 1)]
        O[k] = a[i] * (1 - g) + a[i + 1] * g
    for k in ('body', 'head'):
        a, l = unit(O[k][..., 0]), O[k][..., 1]
        l = unit(l - a * (a * l).sum(-1, keepdims=True))
        O[k] = np.stack([a, l, np.cross(a, l)], -1)
    O['speed'] = np.interp(np.arange(NF) / FPS, T, sp)
    # flight frame -> world: p_world = turn @ p + move
    O['turn'] = np.stack([R0, np.eye(3), np.eye(3)])
    O['move'] = np.stack([O0, [0, 0, 128. - (s1[2] + 36)] - s1 * [1, 1, 0] + [-170, 0, 0], O2])
    O['fps'] = FPS
    O['seam'] = np.array(SEAM)
    O['cloud'] = np.stack([V[np.searchsorted(T, a)] for a in SEAM])
    O['range'] = np.array([[0, round(SEAM[0] * FPS) + OVER], [round(SEAM[0] * FPS) - OVER, round(SEAM[1] * FPS) + OVER], [round(SEAM[1] * FPS) - OVER, NF]])
    np.savez(B + '/track.npz', **O)
    e = O['eye'][:, 1]
    turn = np.degrees(np.arccos(np.clip((np.einsum('nij,nij->n', O['head'][1:, 1], O['head'][:-1, 1]) - 1) / 2, -1, 1)))
    acc = np.linalg.norm(np.diff(e, 2, axis=0), axis=1) * FPS ** 2
    print('speed: ' + ' '.join('%d:%.0f' % (s, O['speed'][s * FPS]) for s in range(0, 30, 2)), 'max %.0f m/s' % O['speed'].max())
    print('fastest head turn %.1f deg/frame at %d; strongest pull %.0f m/s2 at %d; bank max %.0f deg' % (turn.max(), turn.argmax(), acc.max(), acc.argmax(), np.degrees(np.abs(O['bank']).max())))
    for s in range(3):
        a, b = O['range'][s]
        q = e[a:b] @ O['turn'][s].T + O['move'][s]
        print('world', s, 'frames', a, b, 'from', q[0].round(1), 'to', q[-1].round(1), 'lowest %.1f m' % q[:, 2].min())


if __name__ == '__main__':
    main(sys.argv[1])
