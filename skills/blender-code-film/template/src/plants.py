"""Plants grown from rules: coconut palms, broad-leaved trees, shrubs, grass."""
from lib import *


def leaf_mat(name, a, b, trans=.45, rough=.45):
    m, t = material(name)
    if t:
        r = t.rand
        c = t.mix(t.attr('c'), a, b)
        c = t.mix(t.m('MULTIPLY', r, .35), c, [q * .6 for q in a])
        p = t.principled(c, rough, Specular_IOR_Level=.3)
        q = t.n('ShaderNodeBsdfTranslucent', {0: t.mix(.5, c, [min(1, k * 1.9) for k in b])})
        t.out(t.n('ShaderNodeMixShader', {0: trans, 1: p, 2: q}))
    return m


def bark_mat(name='bark', a=(.10, .075, .055), b=(.26, .21, .165)):
    m, t = material(name)
    if t:
        z = t.xyz(t.local)[2]
        ring = t.m('MULTIPLY_ADD', t.m('SINE', t.m('ADD', t.m('MULTIPLY', z, 42.), t.m('MULTIPLY', t.noise(t.local, 3, 2), 4.))), .5, .5)
        n = t.noise(t.vm('MULTIPLY', t.local, (9, 9, 2.5)), 2., 6, .65)
        c = t.mix(t.m('MULTIPLY', t.m('ADD', ring, n), .5), a, b)
        t.out(t.principled(c, .85, t.bump(t.m('ADD', ring, n), .02, .7)))
    return m


def palm(seed, height=9., fronds=24, leaflets=44, tilt=None):
    """Coconut palm: leaning ringed trunk, arching fronds whose leaflets hang from the rib, a few coconuts."""
    g = np.random.default_rng(seed)
    B = Build()
    t = np.linspace(0, 1, 26)
    a, lean = g.uniform(0, 6.28), (g.uniform(.05, .28) if tilt is None else tilt) * height
    P = np.stack([np.cos(a) * lean * t ** 1.8, np.sin(a) * lean * t ** 1.8, height * t], 1)
    r = .125 + .10 * np.exp(-t * 14) - .03 * t + .02 * np.exp(-((t - .985) / .03) ** 2)
    B.tube(P, r, 12, 0)
    top = P[-1]
    C = [np.zeros(len(B.v[0]))]
    for i in range(fronds):
        q = i / (fronds - 1)
        az = i * 2.39996 + g.uniform(-.2, .2)
        el = 1.25 - 1.75 * q ** 1.1 + g.uniform(-.1, .1)
        L = g.uniform(3.3, 4.2) * (.75 + .25 * np.sin(np.pi * min(1, q + .25)))
        s = np.linspace(0, 1, 26)
        droop = g.uniform(1.0, 1.5) * (.7 + .5 * q)
        e = el - droop * s ** 1.6
        ds = L / 25
        x = np.concatenate([[0], np.cumsum(np.cos(e[:-1]) * ds)])
        z = np.concatenate([[0], np.cumsum(np.sin(e[:-1]) * ds)])
        d = np.array([np.cos(az), np.sin(az), 0])
        R = top + d * x[:, None] + np.array([0, 0, 1.]) * z[:, None]
        B.tube(R, .022 * (1 - .85 * s) + .002, 4, 1)
        C.append(np.full(26 * 4, .8))
        sd = np.array([-np.sin(az), np.cos(az), 0])
        k = np.linspace(.10, .995, leaflets)
        for side in (1, -1):
            p = np.stack([np.interp(k, s, R[:, j]) for j in range(3)], 1)
            tg = unit(np.stack([np.interp(k, s, np.gradient(R[:, j])) for j in range(3)], 1))
            up = np.cross(tg, sd)
            up *= np.sign(up[:, 2:3] + 1e-9)
            l = 1.02 * np.sin(np.pi * np.clip(k * .82 + .13, 0, 1)) ** .7 * g.uniform(.85, 1.1, leaflets)
            o = unit(sd * side * .85 + tg * (.35 + .5 * k[:, None]) + up * .28 + g.normal(0, .06, (leaflets, 3)))
            hang = np.array([0, 0, -1.]) * (l * g.uniform(.25, .55, leaflets))[:, None]
            w = unit(np.cross(o, up)) * .024
            m1 = p + o * (l * .45)[:, None] + hang * .18
            m2 = p + o * l[:, None] + hang
            V = np.stack([p - w * .5, p + w * .5, m1 - w, m1 + w, m2 - w * .12, m2 + w * .12], 1).reshape(-1, 3)
            b = 6 * np.arange(leaflets)[:, None]
            B.add(V, np.concatenate([b + [0, 1, 3, 2], b + [2, 3, 5, 4]]), 2)
            C.append(np.repeat(np.clip(q * .8 + g.uniform(-.2, .3, leaflets), 0, 1), 6))
    for i in range(g.integers(4, 9)):
        a = g.uniform(0, 6.28)
        c = top + [np.cos(a) * .26, np.sin(a) * .26, -.22 - g.uniform(0, .15)]
        u = np.linspace(0, np.pi, 7)
        n0 = len(B.v)
        B.lathe(np.stack([.12 * np.sin(u) + .001, c[2] - .15 * np.cos(u)], 1), 8, 3, c[:2])
        C.append(np.zeros(len(B.v[n0])))
    v, f, mi = B.arrays()
    M = [bark_mat(), leaf_mat('rib', (.20, .19, .05), (.32, .28, .08), .1), leaf_mat('palmleaf', (.030, .085, .010), (.150, .200, .020), .58, .30), plain('coconut', (.16, .13, .03))]
    return mesh(f'palm{seed}', v, f, M, dict(c=np.concatenate(C)), mat_index=mi)


def tree(seed, height=9., leaves=9000, size=.20, mat=None, spread=.42, bare=0.):
    """Broad-leaved tree: recursive branches, leaves as small folded blades round the twig ends."""
    g = np.random.default_rng(seed)
    B = Build()
    tips = []

    def grow(p, d, L, r, k):
        n = 6
        P = [p]
        for _ in range(n - 1):
            d = unit(d + g.normal(0, .13, 3) + [0, 0, .05])
            P.append(P[-1] + d * L / (n - 1))
        B.tube(P, np.linspace(r, r * .62, n), 7 if k < 2 else 4, 0)
        if k >= 3:
            tips.append(P[-1])
            tips.append(P[3])
            return
        for i in range(g.integers(3, 5)):
            q = unit(d + g.normal(0, .62, 3) + [0, 0, .1])
            grow(P[-1 - (i % 2)], q, L * g.uniform(.62, .82), r * .56, k + 1)
    grow(np.zeros(3), np.array([0, 0, 1.]), height * .34, height * .020, 0)
    T = np.array(tips)
    nb = sum(len(v) for v in B.v)
    c = T[g.integers(0, len(T), leaves)] + g.normal(0, 1, (leaves, 3)) * height * .080
    a = unit(g.normal(0, 1, (leaves, 3)) + [0, 0, -.2])
    b = unit(np.cross(a, g.normal(0, 1, (leaves, 3)) + [0, 0, 1.2]))
    s = size * g.uniform(.6, 1.2, leaves)[:, None]
    V = np.stack([c - a * s * .5, c - b * s * .28, c + a * s * .5, c + b * s * .28], 1).reshape(-1, 3)
    B.add(V, 4 * np.arange(leaves)[:, None] + [0, 1, 2, 3], 1)
    col = np.concatenate([np.zeros(nb), np.repeat(np.clip(.5 + .5 * vnoise(c[:, 0] * .9, c[:, 2] * .9, seed) + g.normal(0, .18, leaves), 0, 1), 4)])
    v, f, mi = B.arrays()
    return mesh(f'tree{seed}_{mat.name if mat else ""}', v, f, [bark_mat('treebark', (.045, .035, .028), (.13, .105, .085)), mat or leaf_mat('green', (.030, .085, .010), (.120, .200, .022))], dict(c=col), mat_index=mi)


def grass(seed, n=90, h=.35, r=.16, mat=None):
    """A tuft of bent blades."""
    g = np.random.default_rng(seed)
    a, q = g.uniform(0, 6.28, n), r * np.sqrt(g.random(n))
    p = np.stack([q * np.cos(a), q * np.sin(a), 0 * q], 1)
    az = a + g.normal(0, .9, n)
    d = np.stack([np.cos(az), np.sin(az), 0 * az], 1)
    w = np.stack([-np.sin(az), np.cos(az), 0 * az], 1) * .0028
    H = h * g.uniform(.45, 1.15, n)
    B = g.uniform(.2, 1., n)
    V = []
    for s in (0, .35, .7, 1):
        c = p + d * (H * B * s ** 2 * .7)[:, None] + np.array([0, 0, 1.]) * (H * s * (1 - .3 * B * s))[:, None]
        k = (1 - s) ** .6 + .05
        V += [c - w * k, c + w * k]
    V = np.stack(V, 1).reshape(-1, 3)
    b = 8 * np.arange(n)[:, None]
    F = np.concatenate([b + [2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(3)])
    return mesh(f'grass{seed}', V, F, [mat or leaf_mat('drygrass', (.20, .155, .055), (.42, .34, .15), .35, .6)], dict(c=np.repeat(g.random(n), 8)))
