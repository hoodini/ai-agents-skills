"""Logan, a blue-and-gold macaw (Ara ararauna), as he sees himself: two feathered wings, the black beak, the feet.
Pure numpy pose -> vertices. Body frame: x forward, y left, z up, origin at the eye. Metres."""
import numpy as np


def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


NU, NV = 22, 9                                # stations along the shaft, across the vane


def feather(length, width, tip, seed, lead):
    """One feather along +x, vane in y, camber in z. lead: the narrow leading vane is on +y (1) or -y (-1)."""
    g = np.random.default_rng(seed)
    u = np.linspace(0, 1, NU)
    v = np.linspace(-1, 1, NV)
    body = ss(-.02, .22, u) * (1 - ss(1 - tip, 1.0, u)) ** .55
    narrow, wide = .42, 1.0
    side = np.where(v * lead > 0, narrow, wide)
    split = np.zeros(NU)                      # barbs that have come unzipped leave small notches
    for k in g.integers(6, NU - 2, g.integers(0, 3)):
        split[k] = g.uniform(.12, .3)
    w = width * .5 * body[:, None] * side[None] * (1 - split[:, None] * (np.abs(v)[None] > .7))
    x = np.repeat(u[:, None], NV, 1) * length + np.abs(v)[None] * w * .55
    y = v[None] * w - lead * .05 * length * u[:, None] ** 2
    z = -.10 * width * v[None] ** 2 * body[:, None] - .035 * length * u[:, None] ** 2
    return np.stack([x, y, z], -1).reshape(-1, 3), np.stack([np.repeat(u, NV), np.tile(v, NU)], 1)


class Wing:
    """side +1 left, -1 right. Every feather is stored in its own frame and carried by the arm bones."""

    def __init__(s, side):
        s.side = side
        F = []                                # kind, index 0..1 along its row, length, width, tip, row
        for i in range(10):
            q = i / 9
            F.append(('P', q, .25 + .115 * np.sin(np.pi * min(1, .28 + .62 * q)) - .02 * q, (.082 - .018 * q), .34, 0))
        for i in range(12):
            F.append(('S', i / 11, (.205 - .02 * i / 11), .070, .22, 0))
        for row, (n, L, W) in enumerate(((20, .120, .040), (24, .078, .032), (30, .052, .026), (34, .036, .021))):
            for i in range(n):
                F.append(('C', i / (n - 1), L * (1.0 if row else 1.12), W, .30, row + 1))
        for row, (n, L, W) in enumerate(((20, .110, .040), (26, .066, .031), (32, .042, .024))):
            for i in range(n):
                F.append(('U', i / (n - 1), L, W, .30, row + 1))
        s.F = F
        V, UV, C, S = [], [], [], []
        g = np.random.default_rng(5 if side > 0 else 6)
        for k, f in enumerate(F):
            v, uv = feather(f[2] * g.uniform(.97, 1.03), f[3], f[4], 100 + k, side)
            V.append(v)
            UV.append(uv)
            C.append(np.full(len(v), dict(P=0., S=.33, C=.66, U=1.)[f[0]]))
            S.append(np.full(len(v), g.random()))
        s.V = np.stack(V)
        s.uv, s.kind, s.seed = np.concatenate(UV), np.concatenate(C), np.concatenate(S)
        i, j = np.meshgrid(np.arange(NU - 1), np.arange(NV - 1), indexing='ij')
        q = np.stack([i * NV + j, (i + 1) * NV + j, (i + 1) * NV + j + 1, i * NV + j + 1], -1).reshape(-1, 4)
        q = q[:, ::-1]                        # normals up: the blue side is the front face
        s.faces = (q[None] + (NU * NV * np.arange(len(F)))[:, None, None]).reshape(-1, 4)
        s.jit = g.normal(0, 1, (len(F), 3))

    def pose(s, lift, sweep, fold, twist, bendtip):
        """lift: wing raised (rad), sweep: forward reach (rad), fold 0..1 at the wrist, twist: leading edge down (rad),
        bendtip: how far air load bends the primaries up (rad)."""
        sd = s.side
        # planform in the wing plane: a = outward, b = forward
        def d(ang):
            return np.array([np.cos(ang), np.sin(ang)])
        S = np.array([.045, -.045])
        a1 = sweep * .6 - .30 - .5 * fold
        a2 = sweep + .30 + .35 * fold
        a3 = sweep - .06 - 1.15 * fold
        E = S + .105 * d(a1)
        W = E + .135 * d(a2)
        H = W + .085 * d(a3)
        n = len(s.F)
        root, ang, lay, bend = np.zeros((n, 2)), np.zeros(n), np.zeros(n), np.zeros(n)
        back = -np.pi / 2
        for k, (kind, q, L, wd, _, row) in enumerate(s.F):
            if kind == 'P':
                root[k] = W + (H - W) * q
                ang[k] = (back + .55) * (1 - q) + (a3 + .04) * q - .18 * np.sin(np.pi * q) * (1 - fold)
                lay[k] = -.0012 * k
                bend[k] = bendtip * (.4 + .6 * q)
            elif kind == 'S':
                root[k] = E + (W - E) * (1 - q) + (S - E) * .75 * max(0, q - .75) * 4 * .5
                ang[k] = (back + .50) * (1 - q) + (back - .10) * q
                lay[k] = .0006 * k * .4
            else:
                arc = q * 3                    # shoulder -> elbow -> wrist -> hand tip
                P = [S, E, W, H]
                i = min(2, int(arc))
                f = arc - i
                p = P[i] * (1 - f) + P[i + 1] * f
                along = back + .15 + (.42 * q + .35 * max(0, q - .66) * 3 * (1 - .4 * fold))
                back_off = (0, .050, .026, .008, -.006)[row]
                root[k] = p + d(along) * back_off * (1 - .5 * max(0, q - .8) * 5 * .6)
                ang[k] = along + .05 * s.jit[k, 0]
                up = 1 if kind == 'C' else -1
                lay[k] = up * (.0026 + .0021 * row) * (1 if kind == 'C' else .9)
        ca, sa = np.cos(ang), np.sin(ang)
        v = s.V.copy()
        x, y, z = v[..., 0], v[..., 1] * sd, v[..., 2]
        u = x / (np.array([f[2] for f in s.F])[:, None] + 1e-9)
        z = z + (bend[:, None] * x * u * .5)
        # small per-feather roll so neighbours do not lie in one plane
        roll = (.045 + .025 * s.jit[:, 1])[:, None]
        z = z + y * sd * roll
        A = root[:, 0:1] + ca[:, None] * x - sa[:, None] * y
        B = root[:, 1:2] + sa[:, None] * x + ca[:, None] * y
        Z = z + lay[:, None]
        # twist about the span axis, growing towards the tip; then lift about the shoulder, more at the hand
        span = np.clip((A - .03) / .5, 0, 1.2)
        tw = -twist * span
        bb = B + .10
        B2, Z2 = bb * np.cos(tw) - Z * np.sin(tw) - .10, bb * np.sin(tw) + Z * np.cos(tw)
        lf = lift * (.80 + .45 * span)
        A0 = .035
        r = A - A0
        A2, Z3 = A0 + r * np.cos(lf) - Z2 * np.sin(lf), r * np.sin(lf) + Z2 * np.cos(lf)
        return np.stack([B2, sd * A2, Z3 - .050], -1).reshape(-1, 3)


def arm(phase, amp, glide_lift=.16, sweep0=.98):
    """Wing angles over one beat. phase in turns: 0 top of the stroke, 0..0.55 downstroke, the rest upstroke with the wrist folded."""
    p = np.mod(phase, 1.)
    q = p / .55 * .5 if p < .55 else .5 + (p - .55) / .45 * .5        # downstroke is slower than the recovery
    c, sn = np.cos(2 * np.pi * q), np.sin(2 * np.pi * q)
    lift = glide_lift * (1 - .5 * amp) + amp * (.72 * c + .02)
    sweep = sweep0 + amp * .30 * -c * .8 + amp * .10 * sn
    fold = amp * .62 * max(0., -sn) ** 1.2 + .05
    twist = amp * (.34 * max(0., sn) - .30 * max(0., -sn)) + .04
    bend = .20 + amp * (.75 * max(0., sn) - .25 * max(0., -sn))
    return lift, sweep, fold, twist, bend


def beak():
    """Upper mandible as a swept, hooked cone just below the line of sight, with the pale bare face behind it."""
    n, m = 40, 28
    t = np.linspace(0, 1, n)
    cx = .020 + .055 * np.sin(t * 1.75) / np.sin(1.571)
    cz = -.0405 - .046 * (1 - np.cos(t * 1.62)) - .003 * t
    w = .0150 * (1 - t ** 1.7) ** .62 + .0006
    h = .0175 * (1 - t ** 1.5) ** .75 + .0006
    tx, tz = np.gradient(cx), np.gradient(cz)
    l = np.hypot(tx, tz)
    nx, nz = -tz / l, tx / l
    a = np.linspace(0, 2 * np.pi, m, endpoint=False)
    ca, sa = np.cos(a), np.sin(a)
    keel = 1 + .10 * np.maximum(sa, 0) ** 6                           # the ridge along the top of the beak
    V = np.stack([cx[:, None] + nx[:, None] * h[:, None] * sa * keel, w[:, None] * np.sign(ca) * np.abs(ca) ** .85, cz[:, None] + nz[:, None] * h[:, None] * sa * keel], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing='ij')
    k = (j + 1) % m
    F = np.stack([i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j], -1).reshape(-1, 4)
    return V, F, np.repeat(t, m)


def _capsules(P, R, sides=14):
    """Scaly toe: a tube through P with radii R, swollen between the joints."""
    P, R = np.asarray(P, float), np.asarray(R, float)
    s = np.linspace(0, len(P) - 1, (len(P) - 1) * 9 + 1)
    p = np.stack([np.interp(s, np.arange(len(P)), P[:, k]) for k in range(3)], 1)
    for _ in range(3):
        p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
    r = np.interp(s, np.arange(len(R)), R) * (1 + .07 * np.cos(2 * np.pi * s * 4))
    t = unit(np.gradient(p, axis=0))
    x = unit(np.cross(t, [0.02, 1, .03]))
    y = np.cross(t, x)
    a = np.arange(sides) / sides * 2 * np.pi
    V = p[:, None] + r[:, None, None] * (x[:, None] * np.cos(a)[None, :, None] + y[:, None] * np.sin(a)[None, :, None])
    i, j = np.meshgrid(np.arange(len(p) - 1), np.arange(sides), indexing='ij')
    k = (j + 1) % sides
    return V.reshape(-1, 3), np.stack([i * sides + j, (i + 1) * sides + j, (i + 1) * sides + k, i * sides + k], -1).reshape(-1, 4), np.repeat(s / s[-1], sides)


def foot(side):
    """Zygodactyl foot standing at the origin, toes 2 and 3 forward, 1 and 4 back. Returns skin and claws."""
    V, F, C, K, n = [], [], [], [], 0

    def add(P, R, claw):
        nonlocal n
        v, f, c = _capsules(P, R)
        V.append(v), F.append(f + n), C.append(c), K.append(np.full(len(v), float(claw)))
        n += len(v)
    add([(-.085, 0, .125), (-.045, 0, .085), (-.010, 0, .040), (0, 0, .011)], [.013, .0095, .0068, .0072], 0)
    for ang, L in ((.16, .050), (-.34, .044), (2.72, .034), (-2.62, .046)):
        ang *= side
        d = np.array([np.cos(ang), np.sin(ang), 0])
        P = [np.array([0, 0, .010]), d * L * .42 + [0, 0, .0125], d * L * .78 + [0, 0, .0085], d * L + [0, 0, .0062]]
        add(P, [.0068, .0058, .0050, .0040], 0)
        c = d * L
        add([c + [0, 0, .0066], c + d * .009 + [0, 0, .0078], c + d * .016 + [0, 0, .0035], c + d * .0185 + [0, 0, -.004]], [.0034, .0028, .0016, .0003], 1)
    return np.concatenate(V), np.concatenate(F), np.concatenate(C), np.concatenate(K)
