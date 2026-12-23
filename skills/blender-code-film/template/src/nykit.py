"""Parts of New York: masonry and glass towers, street walls, landmarks, cabs, people, steam."""
from lib import *
from hawaii import glass_mat


def stone(name, tint, scale=.35):
    m, t = material(name)
    if t:
        p = t.local
        z = t.xyz(p)[2]
        n = t.noise(t.vm('MULTIPLY', p, (1, 1, .16)), scale, 7, .68)
        f = t.noise(p, 3., 5, .7)
        c = t.mix(t.rand, tint, [q * .62 + .05 for q in tint])
        c = t.mix(t.rng(n, .38, .75), c, [q * .52 for q in tint])
        c = t.mix(t.m('MULTIPLY', f, .35), c, [q * .5 for q in tint])
        course = t.m('GREATER_THAN', t.m('FRACT', t.m('MULTIPLY', z, 1.6)), .955)
        t.out(t.principled(c, .86, t.bump(t.m('SUBTRACT', t.m('MULTIPLY', f, .5), course), .02, .7), Specular_IOR_Level=.25))
    return m


def brick(name, tint):
    m, t = material(name)
    if t:
        x, y, z = t.xyz(t.local)
        b = t.n('ShaderNodeTexBrick', {'Vector': t.vec(t.m('ADD', x, y), z, 0), 'Color1': (*tint, 1), 'Color2': (*[k * .62 for k in tint], 1), 'Mortar': (.22, .20, .18, 1), 'Scale': 1., 'Mortar Size': .008, 'Brick Width': .22, 'Row Height': .075})
        n = t.noise(t.local, .5, 6, .7)
        c = t.mix(t.rng(n, .35, .8), b.outputs[0], [k * .45 for k in tint])
        t.out(t.principled(c, .9, t.bump(t.m('SUBTRACT', 1., b.outputs[1]), .008, .6), Specular_IOR_Level=.2))
    return m


TINT = [(.44, .37, .28), (.50, .44, .36), (.33, .29, .25), (.42, .40, .38), (.52, .47, .38), (.27, .22, .19)]
BRK = [(.25, .085, .050), (.33, .15, .085), (.19, .072, .048), (.40, .27, .17)]


def ny_glass():
    return glass_mat('nyglass', (.010, .013, .016), 1.5, fh=3.7, z0=5.2, bay=1.25, room=3.6, share=.10, day=.045)


def roofing():
    return plain('roofing', (.10, .095, .09), .9)


def tier(B, w, d, z0, z1, bay=3.1, fh=3.7, pier=.75, deep=.45, sp=1.25, wall=0, glass=1):
    """One block of a building: a glass core behind piers and spandrels, so every window has a real reveal.
    The number of boxes grows with floors + bays, not with their product."""
    B.box((-w / 2 + deep, -d / 2 + deep, z0), (w / 2 - deep, d / 2 - deep, z1 - .4), glass)
    x = np.linspace(-w / 2, w / 2 - pier, max(2, int(w / bay)) + 1)
    y = np.linspace(-d / 2, d / 2 - pier, max(2, int(d / bay)) + 1)
    for s in (-d / 2, d / 2 - deep):
        B.boxes(np.stack([x, 0 * x + s, 0 * x + z0], 1), np.stack([x + pier, 0 * x + s + deep, 0 * x + z1], 1), wall)
    for s in (-w / 2, w / 2 - deep):
        B.boxes(np.stack([0 * y + s, y, 0 * y + z0], 1), np.stack([0 * y + s + deep, y + pier, 0 * y + z1], 1), wall)
    z = np.arange(z0, z1 - 1, fh)
    i, o = deep * .35, 0 * z
    if sp > 0:
        B.boxes(np.stack([o - w / 2 + i, o - d / 2 + i, z], 1), np.stack([o + w / 2 - i, o + d / 2 - i, z + sp], 1), wall)
    B.box((-w / 2 - .25, -d / 2 - .25, z1 - .4), (w / 2 + .25, d / 2 + .25, z1 + .9), wall)
    B.box((-w / 2 + .3, -d / 2 + .3, z1 + .2), (w / 2 - .3, d / 2 - .3, z1 + .95), 2)


def tank(B, x, y, z, m=3):
    """Rooftop water tank."""
    for a, b in ((-1.3, -1.3), (1.3, -1.3), (1.3, 1.3), (-1.3, 1.3)):
        B.box((x + a - .1, y + b - .1, z), (x + a + .1, y + b + .1, z + 3.4), 2)
    B.lathe([(1.95, z + 3.4), (1.95, z + 7.2), (2.1, z + 7.2), (.05, z + 8.7)], 18, m, (x, y))
    for q in (4.1, 5.2, 6.3):
        B.lathe([(1.98, z + q), (1.98, z + q + .08)], 18, 2, (x, y))


def roof_stuff(B, g, w, d, z):
    for _ in range(g.integers(2, 6)):
        a, b = g.uniform(-w * .36, w * .30), g.uniform(-d * .36, d * .30)
        B.box((a, b, z), (a + g.uniform(1.5, w * .22 + 1.6), b + g.uniform(1.5, d * .22 + 1.6), z + g.uniform(1.2, 4.2)), 2)


def mats(k, g):
    wall = brick(f'brick{k % 4}', BRK[k % 4]) if g.random() < .42 else stone(f'stone{k % 6}', TINT[k % 6])
    return [wall, ny_glass(), roofing(), plain('tankwood', (.20, .125, .075), .85, .2, 1.)]


def shop_mat():
    return glass_mat('shopglass', (.010, .012, .013), 1.7, fh=4.2, z0=.1, bay=1.9, room=5.4, share=.72, day=.05)


def midrise(seed, w, d, h):
    """Street wall building: shop fronts and awnings, masonry front with a cornice or setbacks, fire escapes, tanks on the roof."""
    g = np.random.default_rng(seed)
    B = Build()
    fh, b0 = 3.7, 5.2
    h = b0 + fh * round((h - b0) / fh)
    B.box((-w / 2 + .5, -d / 2 + .5, 0), (w / 2 - .5, d / 2 - .5, b0), 4)
    n = max(2, int(w / 5.5))
    x = np.linspace(-w / 2, w / 2 - .7, n + 1)
    for s in (-d / 2, d / 2 - .6):
        B.boxes(np.stack([x, 0 * x + s, 0 * x], 1), np.stack([x + .7, 0 * x + s + .6, 0 * x + b0], 1), 0)
    B.box((-w / 2 - .2, -d / 2 - .2, b0 - .9), (w / 2 + .2, d / 2 + .2, b0), 0)
    for k in range(n):
        if g.random() < .6:
            c = 5 + int(g.integers(0, 4))
            a, q = x[k] + .8, min(x[k] + 5.2, w / 2)
            for s in (-1, 1):
                y0 = s * d / 2
                v = np.array([(a, y0, 3.9), (q, y0, 3.9), (q, y0 + s * 1.5, 3.1), (a, y0 + s * 1.5, 3.1), (a, y0 + s * 1.5, 2.8), (q, y0 + s * 1.5, 2.8)])
                B.add(v, [[0, 1, 2, 3], [3, 2, 5, 4]], c)
    z, k, bay = b0, 1., g.uniform(2.7, 3.6)
    for t in ([h] if h < 50 else [b0 + fh * round((h * q - b0) / fh) for q in (.62, .82, 1.)]):
        ww, dd = w * k, d * k
        tier(B, ww, dd, z, t, bay, fh, g.uniform(.6, 1.1), .42, g.uniform(1.1, 1.6))
        z, k = t, k * .80
    if h < 60:                                     # bracketed cornice
        q = np.arange(-w / 2, w / 2 - .3, .8)
        for s in (-1, 1):
            B.box((-w / 2 - .4, s * d / 2 - .7, h - 1.0), (w / 2 + .4, s * d / 2 + .7, h - .2), 0)
            B.boxes(np.stack([q, 0 * q + s * d / 2 - .55, 0 * q + h - 1.7], 1), np.stack([q + .3, 0 * q + s * d / 2 + .55, 0 * q + h - 1.], 1), 0)
    if h < 34:                                     # fire escapes
        for s in (-1, 1):
            xx, y0 = g.uniform(-w * .25, w * .2), s * d / 2
            for f in np.arange(b0 + fh, h - 2, fh):
                B.box((xx - 2.2, min(y0, y0 + s * 1.1), f), (xx + 2.2, max(y0, y0 + s * 1.1), f + .06), 9)
                for r in (.45, .95):
                    B.box((xx - 2.2, y0 + s * 1.08 - .02, f + r), (xx + 2.2, y0 + s * 1.08 + .02, f + r + .04), 9)
                B.boxes([(xx - 2.2 + .55 * i, y0 + s * 1.08 - .015, f) for i in range(9)], [(xx - 2.17 + .55 * i, y0 + s * 1.08 + .015, f + .97) for i in range(9)], 9)
                B.tube([(xx - 1.7, y0 + s * .7, f), (xx + 1.3, y0 + s * .7, f + fh)], .06, 4, 9)
    roof_stuff(B, g, ww, dd, h + .9)
    if g.random() < .75:
        tank(B, g.uniform(-ww * .25, ww * .25), g.uniform(-dd * .2, dd * .2), h + .9)
    aw = [plain(f'awn{i}', c, .8) for i, c in enumerate([(.42, .03, .025), (.02, .12, .07), (.03, .06, .20), (.05, .05, .05)])]
    return B.mesh(f'mid{seed}', mats(seed, g) + [shop_mat()] + aw + [plain('iron', (.035, .033, .032), .6)])


def tower(seed, w, d, h, style):
    g = np.random.default_rng(seed)
    B = Build()
    if style == 'glass':
        tier(B, w, d, 0, h, 1.6, 4.0, .16, .14, .5)
        B.box((-w * .3, -d * .3, h), (w * .3, d * .3, h + 7), 2)
    elif style == 'slab':
        tier(B, w, d, 0, h, 2.4, 3.8, .55, .5, 1.3)
        roof_stuff(B, g, w, d, h + .9)
    else:
        z, k = 0, 1.
        for t in (.30, .52, .72, .88, 1.):
            q = k
            tier(B, w * k, d * k, z, h * t, 3., 3.8, 1.0, .5, 1.2)
            z = h * t
            k *= g.uniform(.76, .88)
        B.lathe([(d * q * .42, h), (d * q * .38, h + 7), (.5, h + 7 + d * q)], 4, 2, square=True)
    m = mats(seed, g)
    if style == 'glass':
        m[0] = plain('mullion', (.30, .31, .32), .35, .05, 1., Metallic=.6)
        m[1] = glass_mat(f'curtain{seed % 3}', [(.012, .030, .040), (.018, .024, .028), (.010, .025, .026)][seed % 3], 1.3, fh=4.0, z0=0., bay=1.6, room=6., share=.14, day=.05)
    return B.mesh(f'tower{seed}', m)


def empire():
    B = Build()
    for w, d, a, b in ((129, 57, 0, 22), (104, 50, 22, 78), (86, 46, 78, 92), (72, 42, 92, 108), (57, 41, 108, 258), (50, 35, 258, 292), (43, 30, 292, 320)):
        tier(B, w, d, a, b, 3.0, 3.75, 1.15, .7, 1.35)
        if b - a > 60:                             # projecting centre bays of the shaft
            tier(B, w * .62, d + 3, a, b - 9, 3.0, 3.75, 1.15, .7, 1.35)
            tier(B, w + 3, d * .55, a, b - 9, 3.0, 3.75, 1.15, .7, 1.35)
    B.box((-13, -11, 320), (13, 11, 331), 0)
    B.lathe([(8.5, 331), (8.0, 338), (6.0, 340), (5.4, 366), (6.2, 367), (6.0, 371), (4.4, 374), (3.0, 380), (1.6, 383), (1.3, 400), (.8, 401), (.55, 425), (.15, 443)], 24, 4)
    for a in range(4):
        c, s = np.cos(a * np.pi / 2 + np.pi / 4), np.sin(a * np.pi / 2 + np.pi / 4)
        B.tube([(c * 9.5, s * 9.5, 331), (c * 7.6, s * 7.6, 344), (c * 6.2, s * 6.2, 366)], [1.2, 1., .6], 6, 4)
    return B.mesh('empire', [stone('limestone', (.52, .47, .39), .2), ny_glass(), roofing(), roofing(), plain('mast', (.42, .42, .42), .35, .05, 1., Metallic=.7)])


def chrysler():
    B = Build()
    for w, a, b in ((60, 0, 62), (48, 62, 100), (34, 100, 205), (30, 205, 236)):
        tier(B, w, w, a, b, 2.9, 3.7, 1.1, .6, 1.2)
    z, r = 236., 15.
    for k in range(7):                             # the sunburst crown: shrinking arches on four sides
        h = 11.5 - k * .5
        u = np.linspace(0, np.pi, 17)
        P = np.stack([np.cos(u) * r * .93, np.sin(u) ** .8 * h * 1.55 + z - 2], 1)
        for ax in (0, 1):
            def put(a, y, b):
                return np.stack([a, 0 * a + y, b] if ax == 0 else [0 * a + y, a, b], 1)
            for s in (-1, 1):
                front = put(P[:, 0], s * (r + .4), P[:, 1])
                B.add(np.concatenate([front, put(P[:, 0], s * r * .2, P[:, 1])]), grid_faces(2, 17), 4)
                B.add(np.concatenate([front, put(np.zeros(1), s * (r + .4), np.array([z - 2]))]), [[i, i + 1, 17] for i in range(16)], 4)
                for a in np.linspace(.35, np.pi - .35, 7):
                    cx, cz = np.cos(a) * r * .72, np.sin(a) * h * 1.12 + z - 1.5
                    B.add(put(np.array([cx - .8, cx + .8, cx * 1.1]), s * (r + .46), np.array([cz - 1.1, cz - 1.1, cz + 1.7])), [[0, 1, 2]], 5)
        z += 5.6
        r *= .80
    B.lathe([(4.2, z - 4), (2.0, z + 8), (.9, z + 22), (.1, 319)], 8, 4)
    return B.mesh('chrysler', [stone('chrystone', (.52, .50, .47), .2), ny_glass(), roofing(), roofing(), plain('steel', (.60, .60, .61), .22, .04, 1., Metallic=1.), plain('crownlight', (.9, .8, .6), .5, Emission_Color=(1., .78, .45), Emission_Strength=4.)])


def one_wtc():
    B = Build()
    q = 31.
    tier(B, 2 * q, 2 * q, 0, 57, 3., 4., .4, .3, .6)
    r = q * 1.02
    V = np.array([[-q, -q, 57], [q, -q, 57], [q, q, 57], [-q, q, 57], [0, -r, 417], [r, 0, 417], [0, r, 417], [-r, 0, 417]], float)
    B.add(V, [t for i in range(4) for t in ([i, (i + 1) % 4, 4 + i], [(i + 1) % 4, 4 + (i + 1) % 4, 4 + i])], 1)
    B.add(V[4:], [[0, 1, 2, 3]], 2)
    B.lathe([(18, 417), (18, 421)], 24, 0)
    B.lathe([(2.4, 420), (1.5, 470), (.8, 510), (.1, 541)], 10, 0)
    return B.mesh('wtc', [plain('mullion', (.30, .31, .32), .35, .05, 1., Metallic=.6), glass_mat('wtcglass', (.05, .085, .11), 1.), roofing()])


def car(kind):
    """Sedan or cab, 4.9 m long, facing +x. The body is lofted from smooth cross-sections; glass, pillars, lamps, plates and wheels are separate."""
    B = Build()
    n = 41
    x = np.linspace(-2.45, 2.45, n)
    s = np.abs(x) / 2.45
    half = .93 * (1 - .22 * s ** 5) * (1 - .06 * (x > 0) * s ** 2)
    belt = np.interp(x, [-2.45, -2.3, -1.6, -.9, .9, 1.7, 2.25, 2.45], [.80, .93, .99, .98, .95, .90, .80, .66])
    low = np.interp(x, [-2.45, -2.1, 2.1, 2.45], [.42, .24, .22, .36])
    prof = np.array([(-.80, 0.), (-.97, .06), (-1., .30), (-.985, .62), (-.94, .90), (-.84, 1.), (-.5, 1.035), (0, 1.05), (.5, 1.035), (.84, 1.), (.94, .90), (.985, .62), (1., .30), (.97, .06), (.80, 0.)])
    V = np.stack([np.repeat(x[:, None], 15, 1), half[:, None] * prof[None, :, 0], low[:, None] + (belt - low)[:, None] * prof[None, :, 1]], -1)
    for wx in (-1.48, 1.46):                       # wheel arches
        d = np.hypot(V[..., 0] - wx, V[..., 2] - .34)
        k = (d < .42) & (np.abs(V[..., 1]) > .6)
        V[..., 1] = np.where(k, np.sign(V[..., 1]) * .70, V[..., 1])
    B.add(V.reshape(-1, 3), grid_faces(n, 15), 0)
    for e in (0, n - 1):
        c = V[e].mean(0)
        B.add(np.concatenate([V[e], [c]]), [[i, i + 1, 15] if e else [i + 1, i, 15] for i in range(14)], 0)
    gx = np.array([-1.72, -1.30, -.95, -.40, .20, .55, 1.02])          # greenhouse
    gz = np.array([.0, .30, .46, .52, .50, .44, .0]) + np.interp(gx, x, belt)
    gw = np.array([.80, .74, .69, .67, .68, .70, .80])
    q = np.array([(-1., 0.), (-.97, .35), (-.93, .72), (-.86, .93), (-.6, 1.), (0, 1.03), (.6, 1.), (.86, .93), (.93, .72), (.97, .35), (1., 0.)])
    b0 = np.interp(gx, x, belt) - .02
    G = np.stack([np.repeat(gx[:, None], 11, 1), gw[:, None] * q[None, :, 0] * (1.13 - .13 * q[None, :, 1]), b0[:, None] + (gz - b0)[:, None] * q[None, :, 1]], -1)
    F = grid_faces(7, 11)
    c = G.reshape(-1, 3)[F].mean(1)
    roof = (c[:, 2] > 1.40) | ((np.abs(c[:, 1]) > .60) & (np.abs(c[:, 0] + .10) < .0))
    B.add(G.reshape(-1, 3), F[roof], 0)
    B.add(G.reshape(-1, 3), F[~roof], 1)
    for sd in (-1, 1):
        for a, bq in (((-.42, .93), (-.40, .70)), ((.98, .93), (.56, .72)), ((-1.62, .93), (-1.02, .71))):       # pillars
            B.tube([(a[0], sd * a[1] * .985, float(np.interp(a[0], x, belt)) - .01), (bq[0], sd * bq[1] * 1.0, 1.43)], .032, 6, 0)
        B.box((.62, sd * 1.0 - .09, .98), (.74, sd * 1.0 + .09, 1.12), 0)                                      # mirrors
        B.box((-2.462, sd * .62 - .19, .70), (-2.40, sd * .62 + .19, .80), 3)
        B.box((2.36, sd * .66 - .17, .58), (2.462, sd * .66 + .17, .68), 4)
        for wx in (-1.48, 1.46):
            a = np.arange(28) / 28 * 2 * np.pi
            for r0, r1, y0, y1, mm in ((.335, .335, .70, .92, 2), (.335, .23, .92, .925, 2), (.23, .20, .925, .89, 5), (.20, .001, .89, .905, 5)):
                P = np.concatenate([np.stack([wx + r * np.cos(a), 0 * a + sd * yy, .335 + r * np.sin(a)], 1) for r, yy in ((r0, y0), (r1, y1))])
                B.add(P, grid_faces(2, 28, True), mm)
    B.box((-2.47, -.26, .52), (-2.44, .26, .64), 5)
    B.box((-2.46, -.80, .34), (-2.38, .80, .46), 2)
    B.box((2.40, -.62, .36), (2.47, .62, .50), 2)
    if kind == 0:
        B.box((-.30, -.20, 1.47), (-.14, .20, 1.63), 6)
    col = [(.80, .36, .010), (.022, .023, .026), (.46, .46, .47), (.055, .075, .11), (.24, .020, .016), (.70, .70, .68)][kind]
    return B.mesh(f'car{kind}', [plain(f'paint{kind}', col, .28, .03, 1., Coat_Weight=1., Coat_Roughness=.04), plain('carglass', (.010, .012, .013), .04, .0, 1., Specular_IOR_Level=.8), plain('tyre', (.016, .016, .017), .8),
                                 plain('tail', (.30, .010, .008), .25, Emission_Color=(1., .035, .02), Emission_Strength=1.6), plain('head', (.75, .75, .72), .12, Emission_Color=(1., .92, .80), Emission_Strength=1.5), plain('chrome', (.55, .55, .56), .22, .02, 1., Metallic=1.),
                                 plain('sign', (.85, .82, .70), .4, Emission_Color=(1., .90, .68), Emission_Strength=.7)], True)


def text_mesh(s, size):
    """Letters as triangles from Blender's own built-in font, centred, in the xy plane."""
    cu = bpy.data.curves.new('txt', 'FONT')
    cu.body, cu.size, cu.align_x, cu.align_y = s, size, 'CENTER', 'CENTER'
    o = bpy.data.objects.new('txt', cu)
    me = o.to_mesh()
    v = np.array([p.co[:] for p in me.vertices])
    me.calc_loop_triangles()
    T = np.array([t.vertices[:] for t in me.loop_triangles])
    o.to_mesh_clear()
    return v, T


def fat(v, T, k):
    """The same letters doubled a few times with a small shift: a bold weight without a font file."""
    n = len(v)
    q = [(-k, 0), (k, 0), (0, -k), (0, k), (0, 0)]
    return np.concatenate([v + [a, b, 0] for a, b in q]), np.concatenate([T + n * i for i in range(5)])


def starbucks():
    """Shop front in the chain's green with its name in plain lettering (no siren), awnings, a blade sign, pavement tables. Faces +y."""
    B = Build()
    B.box((-7, -.30, 3.75), (7, .10, 4.95), 0)
    v, T = fat(*text_mesh('STARBUCKS COFFEE', .98), .018)
    v[:, 0] *= 12.2 / np.ptp(v[:, 0])
    B.add(np.stack([-v[:, 0], 0 * v[:, 0] + .13, v[:, 1] + 4.35], 1), T, 1)
    a = np.arange(40) / 40 * 2 * np.pi             # round blade sign seen along the street
    for s, x in ((1, -7.45), (-1, -7.25)):
        for r, m, d in ((.95, 0, 0.), (.83, 1, .012), (.76, 0, .02)):
            B.add(np.concatenate([np.stack([0 * a + x - s * d, 1.35 + r * np.cos(a), 5.6 + r * np.sin(a)], 1), [[x - s * d, 1.35, 5.6]]]), [[i, (i + 1) % 40, 40] if s < 0 else [(i + 1) % 40, i, 40] for i in range(40)], m)
        w, U = fat(*text_mesh('COFFEE', .36), .008)
        B.add(np.stack([0 * w[:, 0] + x - s * .03, 1.35 - s * w[:, 0], 5.6 + w[:, 1]], 1), U if s > 0 else U[:, ::-1], 1)
    B.box((-7.40, .0, 5.55), (-7.30, .42, 5.65), 3)
    for x in (-4.6, 0, 4.6):
        q = np.array([(x - 2.1, .1, 3.7), (x + 2.1, .1, 3.7), (x + 2.1, 1.5, 2.95), (x - 2.1, 1.5, 2.95), (x - 2.1, 1.5, 2.72), (x + 2.1, 1.5, 2.72)])
        B.add(q, [[0, 1, 2, 3], [3, 2, 5, 4]], 0)
    for x in (-5.2, -2.6, 2.2, 5.):
        B.lathe([(.33, .72), (.34, .74), (.02, .75)], 18, 3, (x, 2.5))
        B.lathe([(.18, .0), (.02, .04), (.02, .72)], 10, 3, (x, 2.5))
        B.lathe([(.03, .75), (.045, .87)], 10, 1, (x + .1, 2.45))
    return B.mesh('starbucks', [plain('coffeegreen', (.004, .130, .070), .45, .05, 3., 0., Emission_Color=(.0, .42, .22), Emission_Strength=.42), plain('coffeewhite', (.86, .86, .82), .5, .02, 1., Emission_Color=(1., .96, .88), Emission_Strength=1.4), plain('x', (0, 0, 0)), plain('iron', (.035, .033, .032), .6)])


def coffee_blade():
    """Hanging sign across the pavement, read head-on by anyone coming down the street (faces -x)."""
    B = Build()
    B.box((0, -3.5, -.85), (.22, 3.5, .85), 0)
    B.box((-.03, -3.4, -.75), (.0, 3.4, -.70), 1)
    B.box((-.03, -3.4, .70), (.0, 3.4, .75), 1)
    v, T = fat(*text_mesh('STARBUCKS', 1.15), .024)
    v[:, 0] *= 6.2 / np.ptp(v[:, 0])
    B.add(np.stack([0 * v[:, 0] - .04, -v[:, 0], v[:, 1]], 1), T, 1)
    for y in (-3.0, 3.0):
        B.box((.08, y - .04, .85), (.14, y + .04, 1.6), 2)
    B.box((.08, -4.4, 1.55), (.14, 3.2, 1.63), 2)
    return B.mesh('coffeeblade', [plain('coffeegreen', (.004, .130, .070), .45), plain('coffeewhite', (.86, .86, .82), .5), plain('iron', (.035, .033, .032), .6)])


def led_sign():
    """YUV.AI in lights on a sign hung across his way, facing -x. The colours are the brand's cyan and violet-blue."""
    B = Build()
    B.box((0, -4.6, -2.0), (.5, 4.6, 2.0), 0)
    u = np.linspace(-4.4, 4.4, 30)
    V = np.concatenate([np.stack([0 * u - .02, u, 0 * u + z], 1) for z in (-1.82, 1.82)])
    B.add(V, grid_faces(2, 30)[:, ::-1], 1)
    v, T = fat(*text_mesh('YUV.AI', 2.45), .05)
    v[:, 0] *= 7.6 / np.ptp(v[:, 0])
    B.add(np.stack([0 * v[:, 0] - .06, -v[:, 0], v[:, 1]], 1), T, 2)
    m, t = material('led')
    y = t.xyz(t.local)[1]
    c = t.mix(t.rng(y, 4.2, -4.2), (.015, .42, .62), (.13, .085, .70))
    dots = t.m('MULTIPLY', t.m('GREATER_THAN', t.m('SINE', t.m('MULTIPLY', y, 78.)), -.55), t.m('GREATER_THAN', t.m('SINE', t.m('MULTIPLY', t.xyz(t.local)[2], 78.)), -.55))
    t.out(t.principled((.01, .01, .012), .2, Emission_Color=c, Emission_Strength=t.m('MULTIPLY_ADD', dots, 1.0, .35)))
    return B.mesh('ledsign', [plain('iron', (.035, .033, .032), .6), m, plain('ledwhite', (.9, .9, .9), .4, .0, 1., Emission_Color=(1., 1., 1.), Emission_Strength=5.)])


SHOPS = ['PIZZA', 'DELI', 'COFFEE', 'NAILS', 'BAGELS', 'PHARMACY', 'BOOKS', 'FLOWERS', 'DINER', 'SHOES', 'OPTICAL', 'HARDWARE', 'RAMEN', 'BARBER', 'JEWELRY', 'WINE']


def shop_sign(k):
    """Fascia board with raised lettering, 3.6 m wide, facing -y."""
    cu = bpy.data.curves.new(f'txt{k}', 'FONT')
    cu.body, cu.size, cu.extrude, cu.align_x, cu.align_y = SHOPS[k], .62, .03, 'CENTER', 'CENTER'
    o = bpy.data.objects.new('txt', cu)
    me = o.to_mesh()
    v = np.array([p.co[:] for p in me.vertices])
    v[:, 0] *= min(1., 3.2 / np.ptp(v[:, 0]))
    T = np.array([t.vertices[:] for t in me.loop_triangles])
    o.to_mesh_clear()
    B = Build()
    B.box((-1.8, -.10, -.42), (1.8, .02, .42), 0)
    B.add(np.stack([v[:, 0], -.12 - v[:, 2], v[:, 1]], 1), T, 1)
    g = np.random.default_rng(k + 5)
    bg = [(.03, .05, .04), (.30, .03, .025), (.02, .05, .14), (.05, .045, .04), (.38, .30, .18), (.03, .12, .08)][k % 6]
    lit = k % 3 == 0
    return B.mesh(f'sign{k}', [plain(f'fascia{k % 6}', bg, .5), plain('letterlit' if lit else 'letter', (.85, .82, .74), .5, **(dict(Emission_Color=(1., .85, .62), Emission_Strength=2.2) if lit else {}))])


def hydrant():
    B = Build()
    B.lathe([(.17, 0), (.17, .05), (.11, .06), (.11, .52), (.15, .53), (.15, .58), (.11, .62), (.06, .72), (.03, .76)], 16, 0)
    B.tube([(-.19, 0, .42), (.19, 0, .42)], .055, 10, 0, True)
    return B.mesh('hydrant', [plain('hydrantred', (.38, .035, .025), .5)], True)


def clutter():
    """What stands on a New York pavement: bins, mailbox, scaffold posts, bags of rubbish."""
    B = Build()
    B.lathe([(.27, 0), (.31, .95), (.33, .95), (.33, 1.0), (.26, 1.0)], 14, 0)
    b = B.mesh('bin', [plain('binmetal', (.05, .055, .05), .5)])
    B = Build()
    B.box((-.32, -.28, .12), (.32, .28, 1.05), 0)
    B.tube([(-.32, 0, 1.05), (.32, 0, 1.05)], .28, 16, 0, True)
    mb = B.mesh('mailbox', [plain('usps', (.012, .035, .13), .4)])
    B = Build()
    g = np.random.default_rng(3)
    for i in range(6):
        u = np.linspace(0, np.pi, 8)
        c = g.uniform(-.55, .55, 2)
        B.lathe(np.stack([.30 * np.sin(u) + .004, .26 - .26 * np.cos(u)], 1), 10, 0, c)
    bg = B.mesh('bags', [plain('bag', (.012, .012, .013), .28)], True)
    return [b, mb, bg, hydrant()]


def person(seed, beach=False):
    g = np.random.default_rng(seed)
    B = Build()
    s = g.uniform(.18, .38)
    for k in (-1, 1):
        B.tube([(0, k * .09, .92), (k * s * .5, k * .09, .5), (k * s - .06, k * .09, .06), (k * s + .12, k * .09, .04)], [.10, .075, .055, .05], 7, 1)
        B.tube([(0, k * .20, 1.44), (-k * s * .5, k * .25, 1.16), (-k * s * .5 + .16, k * .23, .95)], [.065, .055, .04], 6, 0)
    B.lathe([(.17, .80), (.19, .95), (.17, 1.15), (.215, 1.40), (.10, 1.50), (.055, 1.54)], 10, 0)
    B.lathe([(.04, 1.52), (.095, 1.62), (.10, 1.70), (.065, 1.79), (.01, 1.81)], 9, 2)
    skin = plain(f'skin{seed % 4}', [(.46, .27, .19), (.16, .085, .055), (.58, .38, .29), (.30, .17, .11)][seed % 4], .55)
    if beach:
        c = [(.75, .06, .05), (.03, .15, .42), (.80, .55, .05), (.02, .02, .03), (.05, .40, .35), (.80, .78, .74)][seed % 6]
        return B.mesh(f'bather{seed}', [skin, plain(f'swim{seed % 6}', c, .8), plain(f'hair{seed % 3}', [(.03, .02, .015), (.16, .09, .04), (.34, .24, .12)][seed % 3], .7)], True)
    c = [(.05, .05, .06), (.20, .07, .05), (.10, .13, .20), (.35, .30, .24), (.03, .10, .07), (.45, .42, .40)][seed % 6]
    return B.mesh(f'person{seed}', [plain(f'coat{seed % 6}', c, .9), plain('trousers', (.045, .05, .07), .9), skin], True)


def road_mat():
    """34th Street: worn lane lines, double yellow centre, zebra crossings at every avenue (x = multiples of 280 m)."""
    m, t = material('asphalt')
    if t:
        p = t.pos
        x, y, _ = t.xyz(p)
        n, f = t.noise(p, .35, 7, .7), t.noise(p, 40., 3, .7)
        c = t.mix(n, (.020, .020, .022), (.062, .060, .058))
        c = t.mix(t.m('MULTIPLY', f, .4), c, (.09, .088, .085))
        ay = t.m('ABSOLUTE', y)

        def near(v, a, w):
            return t.m('LESS_THAN', t.m('ABSOLUTE', t.m('SUBTRACT', v, a)), w)
        wear = t.rng(n, .30, .50)
        dash = t.m('LESS_THAN', t.m('FRACT', t.m('DIVIDE', x, 12.)), .3)
        line = t.m('MULTIPLY', t.m('MAXIMUM', near(ay, 3.3, .07), near(ay, 6.6, .07)), dash)
        ave = t.m('PINGPONG', x, 140.)              # distance from the nearest avenue
        zeb = t.m('MULTIPLY', t.m('MULTIPLY', near(ave, 17.5, 1.7), t.m('LESS_THAN', t.m('FRACT', t.m('DIVIDE', y, 1.3)), .5)), t.m('LESS_THAN', ay, 10.5))
        c = t.mix(t.m('MULTIPLY', t.m('MULTIPLY', t.m('MAXIMUM', line, zeb), wear), .85), c, (.62, .61, .57))
        yel = t.m('MULTIPLY', t.m('MULTIPLY', near(ay, .14, .07), wear), t.m('GREATER_THAN', ave, 20.))
        c = t.mix(yel, c, (.62, .36, .02))
        w = t.m('ADD', t.noise(p, .16, 5, .62), t.m('MULTIPLY', t.rng(ay, 6., 10.4), .10))      # the rain has just stopped
        pud = t.rng(w, .505, .565)
        damp = t.rng(w, .36, .52)
        c = t.mix(t.m('MULTIPLY', damp, .55), c, (.006, .006, .007))
        rip = t.noise(p, 3.2, 3, .5)
        dry = t.bump(f, .01, .5)
        s1 = t.principled(c, t.rng(damp, 0., 1., .55, .24), dry, Specular_IOR_Level=.5)
        s2 = t.principled(t.mix(.75, c, (.003, .003, .004)), .018, t.bump(rip, .0035, .35), Specular_IOR_Level=.55)
        t.out(t.n('ShaderNodeMixShader', {0: pud, 1: s1, 2: s2}))
    return m


def smoke_mat(name, dens, seed=0.):
    """Rising steam in a unit box, denser and narrower at the bottom."""
    m, t = material(name)
    if t:
        p = t.local
        x, y, z = t.xyz(p)
        r = t.m('SQRT', t.m('ADD', t.m('MULTIPLY', x, x), t.m('MULTIPLY', y, y)))
        env = t.m('MULTIPLY', t.rng(t.m('DIVIDE', r, t.m('ADD', .14, t.m('MULTIPLY', z, .32))), 1., .2), t.rng(z, 1., .15))
        tm = t.n('ShaderNodeValue')
        tm.name = 'time'
        n = t.noise(t.vm('ADD', p, t.vec(seed, 0., t.m('MULTIPLY', tm.outputs[0], -.35))), 3.2, 6, .62, .9)
        d = t.m('MULTIPLY', t.m('MULTIPLY', env, t.rng(n, .42, .70)), dens)
        t.n('ShaderNodeOutputMaterial', {1: t.n('ShaderNodeVolumePrincipled', {'Color': (1, 1, 1, 1), 'Density': d, 'Anisotropy': .55})})
    return m


def liberty():
    """Statue of Liberty: folds from an angular profile, arm, torch, tablet, crown; body fused by a voxel remesh. 93 m with its pedestal."""
    B, F = Build(), Build()
    z = np.linspace(47, 80, 60)
    a = np.arange(96) / 96 * 2 * np.pi
    t = (z - 47) / 33
    r = np.interp(t, [0, .06, .35, .62, .78, .90, .96, 1.], [6.0, 5.7, 4.9, 4.3, 4.1, 3.6, 2.1, 1.5])
    fold = .30 * np.sin(a * 13 + 1.6 * np.sin(a * 2)) + .16 * np.sin(a * 23 + 2)
    k = np.interp(t, [0, .5, .8, .95, 1], [1.2, 1.1, .7, .25, 0])
    diag = .24 * np.sin(6 * (z[:, None] / 7 + a * 1.2)) * ss(.45, .7, t)[:, None]
    R = r[:, None] + k[:, None] * (fold[None] + diag)
    V = np.stack([R * np.cos(a) * .86 + .5 * np.sin(t * 3)[:, None], R * np.sin(a), np.repeat(z[:, None], 96, 1)], -1)
    F.add(V.reshape(-1, 3), grid_faces(60, 96, True)[:, ::-1])
    F.add(np.concatenate([V[0], [[0, 0, 47.]]]), [[(i + 1) % 96, i, 96] for i in range(96)])
    F.add(np.concatenate([V[-1], [[0, 0, 80.3]]]), [[i, (i + 1) % 96, 96] for i in range(96)])
    F.lathe([(.05, 78.6), (1.75, 79.0), (1.55, 80.6), (1.85, 82.0), (2.15, 83.8), (2.0, 85.2), (1.3, 86.4), (.05, 86.8)], 24, 0, (.35, 0))
    F.tube([(2.35, 0, 84.6), (2.75, 0, 83.6), (2.45, 0, 83.2)], [.22, .34, .30], 10, 0, True)          # nose, brow, lips, chin
    F.tube([(2.1, -.95, 84.75), (2.45, 0, 84.85), (2.1, .95, 84.75)], [.22, .30, .22], 10, 0, True)
    F.tube([(1.95, -.45, 82.75), (2.14, 0, 82.72), (1.95, .45, 82.75)], [.16, .22, .16], 10, 0, True)
    F.tube([(1.25, -.6, 82.0), (1.62, 0, 81.85), (1.25, .6, 82.0)], [.50, .56, .50], 10, 0, True)
    for q in (-1, 1):                              # hair gathered at the sides
        F.tube([(1.4, q * 1.7, 85.0), (.4, q * 2.15, 84.0), (-.6, q * 1.9, 82.6), (-1.2, q * 1.2, 81.6)], [.55, .72, .70, .55], 12, 0, True)
    F.tube([(0, -3.2, 76.5), (.5, -4.9, 79.5), (.8, -5.5, 84), (.9, -5.4, 89), (1., -5.2, 91.2)], [1.9, 1.75, 1.35, .95, .85], 16, 0, True)
    F.tube([(0, 3.0, 76.5), (1.4, 4.6, 72), (3.6, 4.1, 69.5), (4.6, 2.6, 70.2)], [1.8, 1.6, 1.15, .8], 16, 0, True)
    v, f, _ = F.arrays()
    me = mesh('libertybody', v, f, smooth=True)
    o = obj(me)
    m = o.modifiers.new('r', 'REMESH')
    m.mode, m.voxel_size, m.use_smooth_shade = 'VOXEL', .11, True
    s = o.modifiers.new('s', 'SMOOTH')
    s.factor, s.iterations = .5, 3
    cu, t = material('verdigris')
    if t:
        n = t.noise(t.vm('MULTIPLY', t.local, (1, 1, .25)), .9, 7, .7)
        t.out(t.principled(t.mix(t.rng(n, .3, .7), (.13, .30, .25), (.27, .47, .39)), .72, t.bump(n, .08, .5)))
    me.materials.append(cu)
    B.lathe([(1.5, 91), (1.7, 91.5), (.5, 91.7), (.45, 92.6), (1.5, 93.2), (1.55, 94.0), (1.4, 94.0)], 16, 0, (1., -5.2))
    B.lathe([(.7, 93.4), (1.15, 94.8), (.95, 96), (.45, 97.4), (.05, 98.2)], 12, 1, (1., -5.2))
    for q in np.linspace(-1.35, 1.35, 7):
        d = np.array([.38, np.sin(q), np.cos(q) * .92])
        c = np.array([.5, 0, 85.])
        B.tube([c + d * 1.6, c + d * 4.6], [.24, .03], 5, 0)
    B.box((3.9, .9, 67.4), (4.6, 4.0, 73.2), 0)
    B.lathe([(8.2, 44), (9.6, 44.2), (9.6, 46), (7.6, 46.2), (7.6, 47.2)], 4, 2, square=True)
    B.lathe([(12.2, 20), (10.4, 21), (9.2, 30), (9.6, 31), (8.6, 32), (8.2, 44)], 4, 2, square=True)
    tier(B, 18.6, 18.6, 33, 41, 2.8, 8., 1.1, .8, 1., 2, 3)
    a = np.arange(22) / 22 * 2 * np.pi + np.pi / 22
    rr = np.where(np.arange(22) % 2, 46., 31.)      # the star fort
    P = np.concatenate([np.stack([rr * np.cos(a), rr * np.sin(a), 0 * a + q], 1) for q in (0, 10)])
    B.add(P, grid_faces(2, 22, True)[:, ::-1], 2)
    B.add(np.concatenate([P[22:], [[0, 0, 10]]]), [[i, (i + 1) % 22, 22] for i in range(22)], 2)
    B.lathe([(24, 9), (22, 20), (12, 20)], 4, 2, square=True)
    obj(B.mesh('libertyrest', [cu, plain('flame', (.95, .60, .12), .25, .02, 1., Metallic=1., Emission_Color=(1., .55, .12), Emission_Strength=3.5), stone('granite', (.46, .41, .34), .3), ny_glass()]))
