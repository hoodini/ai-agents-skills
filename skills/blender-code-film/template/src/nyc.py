"""New York at sunrise. City: x runs east along 34th Street, y north. Harbour: the Statue stands at the origin, Manhattan lies to +x."""
from nykit import *
import plants as PL
import hawaii as H
SUN = (math.radians(.9), math.radians(6.5))   # straight down the street: Manhattanhenge
AVE, ROW = 280., 80.                               # spacing of avenues and of streets
EMP = (355., -46.)                                 # Empire State, long side on the street
PERCH = (212., 34.)                                # tower Logan lands on, across the street and a little west
GLASS = (131., 112., 76.)                          # centre x, length and height of the wall of glass on the north side
LEDGE = (231.0, 27.0, 128.0)                       # a stone parapet high on that tower, facing the sun
Q4 = np.array([[0, 1, 2, 3]])


def flat(name, x0, x1, y0, y1, z, mat, **attrs):
    return obj(mesh(name, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], Q4, [mat], attrs or None))


def lots(g, x0, x1):
    """Cut a block front into lots: (centre x, width, height)."""
    o, x = [], x0
    while x < x1 - 7:
        w = float(min(g.choice([9, 12, 15, 19, 24, 32], p=[.18, .24, .22, .16, .12, .08]), x1 - x))
        if x1 - x - w < 7:
            w = x1 - x
        o.append((x + w / 2, w, g.uniform(16, 30) if w < 14 else g.uniform(26, 72) if w < 22 else g.uniform(55, 120)))
        x += w
    return o


def off_avenue(x, r):
    """True where x is more than r metres from every avenue."""
    x = np.asarray(x, float)
    return np.abs((x + AVE / 2) % AVE - AVE / 2) > r


def city(shot):
    """The street (shot 4) and the view from the ledge (shot 5) are one city."""
    sky(*SUN, 5.4, .20, (1., .74, .50), 1.5, .7, (4.2, 3.6, 3.2))
    g = np.random.default_rng(77)
    floor = plain('cityfloor', (.07, .068, .066), .9)
    flat('road', -1400, 1700, -15, 15, 0, road_mat())
    flat('land', -9000, 1700, -9000, 9000, -.06, floor)
    flat('queens', 2600, 30000, -12000, 12000, -1, floor)
    flat('river', 1700, 2600, -9000, 9000, -3, H.water_mat(), depth=np.full(4, 30.), foam=np.zeros(4))
    P = Build()
    for i in range(-5, 6):
        for s in (-1, 1):
            P.box((i * AVE + 15, min(s * 10.5, s * 15.5), 0), ((i + 1) * AVE - 15, max(s * 10.5, s * 15.5), .16))
    obj(P.mesh('pavements', [plain('pavement', (.29, .275, .25), .85, .16, .7, .01)]))
    for i in range(-3, 6):                         # the street wall
        for s in (-1, 1):
            for k, (cx, w, h) in enumerate(lots(g, i * AVE + 15, (i + 1) * AVE - 15)):
                if (s < 0 and abs(cx - EMP[0]) < 66 + w / 2) or (s > 0 and abs(cx - PERCH[0]) < 18 + w / 2) or (s > 0 and abs(cx - GLASS[0]) < GLASS[1] / 2 + w / 2 - 6):
                    continue
                if s > 0 and 238 < cx < 460:       # low houses, so that the sun and the street stay open from the ledge
                    h = min(h, 30. + (cx % 7))
                if False:
                    continue
                obj(midrise(1000 + (i + 5) * 100 + k * 2 + (s > 0), w - .05, 30, h), None, Matrix.Translation((cx, s * 30.5, .1)))
    obj(empire(), None, Matrix.Translation((*EMP, 0)))
    obj(tower(9, 34, 34, 196, 'deco'), None, Matrix.Translation((*PERCH, 0)))
    B = Build()                                    # the wall of glass: flush panes, hairline joints, a true mirror at a shallow angle
    gx, gl, gh = GLASS
    B.box((gx - gl / 2, 15.62, 0), (gx + gl / 2, 45, gh), 0)
    q = np.arange(gx - gl / 2, gx + gl / 2 + .1, 4.4)
    B.boxes(np.stack([q - .02, 0 * q + 15.60, 0 * q], 1), np.stack([q + .02, 0 * q + 15.63, 0 * q + gh], 1), 1)
    q = np.arange(0, gh + .1, 3.9)
    B.boxes(np.stack([0 * q + gx - gl / 2, 0 * q + 15.60, q - .02], 1), np.stack([0 * q + gx + gl / 2, 0 * q + 15.63, q + .02], 1), 1)
    m, t = material('mirror')
    room = t.rng(t.noise(t.vm('MULTIPLY', t.local, (.23, .23, .26)), 1., 3), .5, .7)
    t.out(t.n('ShaderNodeMixShader', {0: .80, 1: t.principled((.02, .03, .04), .1, Emission_Color=(1., .6, .3), Emission_Strength=t.m('MULTIPLY', room, .18)), 2: t.n('ShaderNodeBsdfGlossy', {0: (.80, .88, .93), 'Roughness': .0})}))
    obj(B.mesh('glasswall', [m, plain('joint', (.05, .055, .06), .4)]))
    obj(chrysler(), None, Matrix.Translation((905, 690, 0)))
    T = [tower(i, *q) for i, q in enumerate([(34, 28, 90, 'slab'), (42, 30, 130, 'deco'), (38, 38, 170, 'glass'), (30, 44, 110, 'slab'), (46, 32, 205, 'glass'), (40, 36, 150, 'deco'), (30, 28, 64, 'slab'), (52, 34, 95, 'deco'), (28, 28, 48, 'slab')])]
    M = [midrise(3000 + i, w, 28, h) for i, (w, h) in enumerate([(24, 24), (30, 34), (20, 20), (34, 46), (26, 28)])]
    pt, ix, sc = [], [], []
    for r in range(-34, 38):
        for i in range(-6, 6):
            for x in np.arange(i * AVE + 34, (i + 1) * AVE - 30, 40.):
                for q in (22, 50):
                    y = r * ROW + q
                    if -48 < y < 48 or (abs(x - 905) < 50 and abs(y - 690) < 50) or (abs(x - EMP[0]) < 75 and -85 < y < 0):
                        continue
                    mid = math.exp(-((y - 900) / 900) ** 2) * math.exp(-((x - 350) / 900) ** 2)
                    t = g.random() < .10 + .58 * mid and not (PERCH[0] < x < PERCH[0] + 500 and abs(y) < 130)
                    pt.append((x + g.uniform(-3, 3), y, 0))
                    ix.append(int(g.integers(0, 9)) if t else 9 + int(g.integers(0, 5)))
                    sc.append((g.uniform(.85, 1.05), g.uniform(.8, .95), g.uniform(.8, 1.15 + .35 * mid) if t else g.uniform(.7, 1.5)))
    scatter('blocks', T + M, pt, np.where(g.random(len(pt)) < .5, 0, math.pi), np.array(sc), ix)
    n = 7000
    t = g.random(n) < .05
    scatter('far', T + M, np.stack([2650 + 9000 * g.random(n) ** 1.5, g.uniform(-7000, 7000, n), np.zeros(n)], 1), g.uniform(0, 6.28, n), np.stack([g.uniform(.6, 1.2, n), g.uniform(.6, 1.2, n), np.where(t, g.uniform(.4, .8, n), g.uniform(.3, .8, n))], 1), np.where(t, g.integers(0, 9, n), g.integers(9, 14, n)))
    B = Build()                                    # terrace with a moulded parapet and two carved corner blocks
    x, y, z = LEDGE
    B.box((x - 14, y - 7, z - 3.2), (x - .16, y + 7, z - 1.05), 0)
    B.box((x - .34, y - 7, z - 1.05), (x - .10, y + 7, z - .16), 0)
    B.box((x - .46, y - 7.1, z - .16), (x + .10, y + 7.1, z), 0)
    B.box((x - .40, y - 7.05, z - .24), (x + .02, y + 7.05, z - .16), 0)
    for q in (-4.6, 4.6):
        B.box((x - .62, y + q - .5, z - 1.05), (x + .16, y + q + .5, z + .55), 0)
        B.lathe([(.38, z + .55), (.46, z + .62), (.20, z + .75), (.42, z + 1.05), (.38, z + 1.3), (.05, z + 1.5)], 20, 0, (x - .23, y + q))
    obj(B.mesh('terrace', [stone('limestone', (.52, .47, .39), .2)]))
    return street_life(g) if shot == 4 else []


def street_life(g):
    p, r, ix, dr = [], [], [], []
    for lane, d in ((-8.6, 0), (-5., 1), (-1.75, 1), (1.75, -1), (5., -1), (8.6, 0)):
        x = -500.
        while x < 1500:
            x += g.uniform(5.6, 7.5) if d == 0 else g.uniform(7, 26)
            if d == 0 and not off_avenue(x, 26):
                continue
            p.append((x, lane + g.uniform(-.2, .2), .02))
            dr.append(d)
            r.append(0. if lane < 0 else math.pi)
            ix.append(0 if g.random() < (.62 if d else .2) else int(g.integers(1, 6)))
    C = [car(i) for i in range(6)]
    p, r, ix, dr, cars = np.array(p), np.array(r), np.array(ix), np.array(dr), []
    for d in (-1, 0, 1):
        k = dr == d
        cars.append((scatter(f'cars{d}', C, p[k], r[k], 1., ix[k]), 9. * d))
    n = 520
    s = np.where(g.random(n) < .5, 1, -1)
    scatter('people', [person(i) for i in range(12)], np.stack([g.uniform(-420, 900, n), s * g.uniform(11.4, 15., n), np.full(n, .16)], 1), np.where(g.random(n) < .5, 0, math.pi) + g.normal(0, .2, n), g.uniform(.92, 1.06, n), g.integers(0, 12, n))
    k = np.arange(-420, 900, 4.6)                  # shop signs on both sides, pavement clutter
    k = k[off_avenue(k, 19)]
    for sd in (-1, 1):
        q = k + g.uniform(-.4, .4, len(k))
        keep = (g.random(len(k)) < .62) & ~((sd > 0) & (np.abs(q - GLASS[0]) < 46)) & ~((sd < 0) & (np.abs(q - EMP[0]) < 66)) & ~((sd < 0) & (np.abs(q - 45) < 10))
        scatter(f'signs{sd}', [shop_sign(j) for j in range(16)] if sd < 0 else [bpy.data.meshes[f'sign{j}'] for j in range(16)], np.stack([q, 0 * q + sd * 15.42, 0 * q + 4.42], 1)[keep], np.full(keep.sum(), 0. if sd > 0 else math.pi), 1., g.integers(0, 16, keep.sum()))
    obj(starbucks(), None, Matrix.Translation((45, -15.45, .1)))
    obj(coffee_blade(), None, Matrix.Translation((37.4, -11.6, 8.4)))
    obj(led_sign(), None, Matrix.Translation((68, -10.8, 20.5)))
    n = 210
    x = g.uniform(-420, 900, n)
    x = x[off_avenue(x, 18)]
    s = np.where(g.random(len(x)) < .5, 1, -1)
    scatter('clutter', clutter(), np.stack([x, s * g.uniform(11.0, 11.7, len(x)), 0 * x + .16], 1), g.uniform(0, 6.28, len(x)), 1., g.integers(0, 4, len(x)))
    L, S = Build(), Build()
    L.tube([(0, 0, 0), (0, 0, 7.6), (0, .5, 8.6), (0, 2.6, 9.)], [.11, .08, .07, .05], 8, 0)
    L.box((-.16, 2.3, 8.86), (.16, 3.2, 9.02), 1)
    S.tube([(0, 0, 0), (0, 0, 6.2), (0, 6.5, 6.6)], [.12, .10, .06], 8, 0)
    for y in (3.2, 6.3):
        S.box((-.18, y - .18, 5.5), (.18, y + .18, 6.6), 2)
        S.box((-.22, y - .1, 5.55), (-.17, y + .1, 5.77), 3)
    mm = [plain('iron', (.035, .033, .032), .6), plain('lamp', (.8, .8, .75), .4, Emission_Color=(1., .75, .45), Emission_Strength=6.), plain('signal', (.60, .36, .02), .5), plain('green', (.02, .5, .3), .4, Emission_Color=(.05, 1., .5), Emission_Strength=14.)]
    p, r, ix = [], [], []
    for x in np.arange(-400, 1200, 40.):
        if off_avenue(x, 24):
            for s in (-1, 1):
                p.append((x + 7 * s, s * 11, .1)), r.append(0 if s < 0 else math.pi), ix.append(0)
    for i in range(-2, 5):
        for s in (-1, 1):
            p.append((i * AVE + 17, s * 11, .1)), r.append(0 if s < 0 else math.pi), ix.append(1)
    scatter('posts', [L.mesh('lamp', mm), S.mesh('signalpost', mm)], p, r, 1., ix)
    fall = [PL.tree(90 + i, 6.5, 5200, .17, PL.leaf_mat('autumn', (.42, .14, .012), (.66, .36, .030), .5)) for i in range(3)]
    x = np.arange(-400, 1000, 13.)
    x = x[off_avenue(x, 24)]
    s = np.where(np.arange(len(x)) % 2, 1, -1)
    scatter('streettrees', fall, np.stack([x + g.uniform(-3, 3, len(x)), s * 12.2, 0 * x + .1], 1), g.uniform(0, 6.28, len(x)), g.uniform(.75, 1.15, len(x)), g.integers(0, 3, len(x)))
    for k, (x, y, h) in enumerate(((-95, 3.2, 11.), (62, -4.5, 13.), (150, 6., 10.))):
        B = Build()
        B.box((-.5, -.5, 0), (.5, .5, 1))
        obj(B.mesh(f'steam{k}', [smoke_mat(f'steam{k}', .16, k * 5.)]), None, Matrix.Translation((x, y, .1)) @ Matrix.Diagonal((h * .8, h * .8, h, 1)))
    return cars


def set_steam(tm):
    for k in range(3):
        m = bpy.data.materials.get(f'steam{k}')
        if m:
            m.node_tree.nodes['time'].outputs[0].default_value = tm


def harbour():
    sky(math.radians(24), math.radians(5.), 4.6, .13, (1., .58, .30), 2.6, .9, (3.8, 2.5, 1.9))
    g = np.random.default_rng(5)
    liberty()
    a = np.arange(60) / 60 * 2 * np.pi             # Liberty Island
    r = np.array([0, .9, 1., 1.01])[:, None] * (1 + .06 * np.sin(3 * a) + .04 * np.sin(5 * a))
    V = np.stack([r * 118 * np.cos(a) - 25, r * 78 * np.sin(a), np.array([1.2, 1.2, 1., -3])[:, None] + 0 * r], -1)
    obj(mesh('island', V.reshape(-1, 3), grid_faces(4, 60, True)[:, ::-1], [plain('lawn', (.055, .085, .022), .95, .25, .08)]))
    T = [PL.tree(110 + i, 10, 5200, .36, PL.leaf_mat('autumn2', (.30, .13, .015), (.42, .28, .035), .45)) for i in range(3)]
    n = 150
    q, u = g.uniform(0, 6.28, n), np.sqrt(g.uniform(.42, .85, n))
    scatter('islandtrees', T, np.stack([-25 + 118 * u * np.cos(q), 78 * u * np.sin(q), 0 * q + 1.1], 1), q, g.uniform(.6, 1.1, n), g.integers(0, 3, n))
    X, Y = np.meshgrid(np.arange(-420, 620, 1.6), np.arange(-420, 420, 1.6), indexing='ij')
    z = 0 * X
    for _ in range(18):
        L, b = g.uniform(5, 24), g.normal(.4, .7)
        z += .0045 * L * np.sin(2 * np.pi / L * (X * np.cos(b) + Y * np.sin(b)) + g.uniform(0, 6.28))
    e = np.minimum(np.minimum(ss(-420, -380, X), ss(620, 580, X)), np.minimum(ss(-420, -380, Y), ss(420, 380, Y)))
    obj(mesh('bay', np.stack([X, Y, z * e], -1).reshape(-1, 3), grid_faces(*X.shape), [H.water_mat()], dict(depth=0 * X.ravel() + 26, foam=0 * X.ravel()), smooth=True))
    flat('bayfar', -30000, 30000, -30000, 30000, -.5, H.water_mat(), depth=np.full(4, 30.), foam=np.zeros(4))
    # Lower Manhattan: its tip lies 2.2 km away and the island widens behind it
    O, ax = np.array([1500., 300.]), unit(np.array([.88, .47]))
    ay = np.array([-ax[1], ax[0]])

    def isl(s):
        return 260 + 640 * ss(0, 1300, s)
    s = np.linspace(0, 9000, 40)
    L = np.concatenate([O + ax * s[:, None] + ay * (k * isl(s))[:, None] for k in (-1, 1)])
    obj(mesh('manhattan', np.column_stack([L, np.full(80, 2.)]), grid_faces(2, 40)[:, ::-1], [plain('cityfloor', (.07, .068, .066), .9)]))
    B = [tower(20 + i, *q) for i, q in enumerate([(44, 38, 205, 'glass'), (40, 36, 230, 'deco'), (50, 40, 160, 'slab'), (36, 36, 180, 'deco'), (46, 42, 250, 'glass'), (54, 34, 130, 'slab'), (38, 30, 95, 'deco'), (30, 26, 60, 'slab')])]
    pt, ix, sc = [], [], []
    for _ in range(4200):
        u = 60 + 8500 * g.random() ** 1.25
        v = g.uniform(-.93, .93) * isl(u)
        if any((u - a) ** 2 + (v - b) ** 2 < 54 ** 2 for a, b in pt[-900:]):
            continue
        k = g.random() < .85 * math.exp(-((u - 620) / 560) ** 2) + .7 * math.exp(-((u - 6000) / 900) ** 2) + .04
        pt.append((u, v))
        ix.append(int(g.integers(0, 6)) if k else int(g.integers(5, 8)))
        h = .28 + .95 * g.random() ** 2.2 + .25 * math.exp(-((u - 600) / 350) ** 2)
        sc.append((g.uniform(.7, 1.1), g.uniform(.7, 1.1), h if k else g.uniform(.25, .6)))
    p = np.array(pt)
    q = O + ax * p[:, :1] + ay * p[:, 1:]
    scatter('downtown', B, np.column_stack([q, np.full(len(q), 1.5)]), math.atan2(ax[1], ax[0]) + np.where(g.random(len(q)) < .5, 0, math.pi / 2), np.array(sc), ix)
    for me, u, v in ((one_wtc(), 760, 230), (empire(), 5300, 60)):
        obj(me, None, Matrix.Translation((*(O + ax * u + ay * v), 2)) @ Matrix.Rotation(.5, 4, 'Z'))
    n = 5000                                       # Jersey and Brooklyn, low
    x = g.uniform(300, 12000, n)
    y = np.where(g.random(n) < .5, 1700 + .62 * x + 3000 * g.random(n), -900 - .05 * x - 4500 * g.random(n))
    scatter('shores', B, np.stack([x, y, 0 * x - 3], 1), g.uniform(0, 6.28, n), np.stack([g.uniform(.5, 1.3, n), g.uniform(.5, 1.3, n), .06 + .5 * g.random(n) ** 3], 1), g.integers(4, 8, n))
    F = Build()                                    # a Staten Island ferry
    t = np.linspace(-1, 1, 22)
    hw = 10.5 * (1 - np.abs(t) ** 5) ** .5 + .05
    for z0, z1, m, k in ((-1, 5.2, 0, 1.), (5.2, 5.9, 1, 1.02), (5.9, 9, 2, .93), (9, 9.5, 0, .96), (9.5, 12.5, 2, .86), (12.5, 13, 0, .9), (13, 15, 0, .3)):
        F.add(np.concatenate([np.stack([t * 46 * k, q * hw * k, 0 * t + z], 1) for q, z in ((-1, z0), (-1, z1), (1, z1), (1, z0))]), grid_faces(4, 22)[:, ::-1], m)
    for x in (-9, 9):
        F.lathe([(1.5, 13), (1.4, 20), (1.6, 20)], 14, 0, (x, 0))
    obj(F.mesh('ferry', [plain('ferryorange', (.80, .20, .02), .45), plain('ferrywhite', (.7, .68, .62), .5), plain('ferrywin', (.04, .05, .06), .1, Emission_Color=(1., .7, .4), Emission_Strength=1.2)]), None, Matrix.Translation((430, -190, 0)) @ Matrix.Rotation(.35, 4, 'Z'))
