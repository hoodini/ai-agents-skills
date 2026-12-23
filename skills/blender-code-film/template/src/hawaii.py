"""Honolulu at true scale. x runs along the coast from Diamond Head towards Waikiki, y points out to sea, z up. Metres."""
from lib import *
import plants as PL
SUN_AZ, SUN_EL = math.radians(154), math.radians(25)     # afternoon sun over his left shoulder of the sea
CR, RIM = np.array([880., -640.]), 500.          # crater centre and rim radius


def coast(x):
    """y of the waterline."""
    x = np.asarray(x, float)
    return 215 - 330 * np.exp(-((x - 2700) / 1050) ** 2) + 26 * vnoise(x / 260, 0 * x, 3) + 120 * ss(500, -200, x) - 30 * ss(3600, 5000, x)


def height(x, y, fine=True):
    x, y = np.asarray(x, float), np.asarray(y, float)
    sd = coast(x) - y                              # > 0 on land
    sea = -.35 - .0165 * np.maximum(-sd, 0) - 22 * ss(420, 1500, -sd)
    beach = np.minimum(.055 * np.maximum(sd, 0), 3.2)
    z = np.where(sd > 0, beach, np.minimum(sea, .02 * sd))
    d, a = np.hypot(x - CR[0], y - CR[1]), np.arctan2(y - CR[1], x - CR[0])
    crest = 128 + 100 * np.exp(-((a - 1.02) / .42) ** 2) + 16 * vnoise(a * 4, a * 0, 5)
    gully = fbm(a * 9.5, d / 420, 7, 5, True)
    out = np.exp(-np.maximum(d - RIM, 0) / 165) - .02
    inn = .20 + .80 * np.exp(-np.maximum(RIM - d, 0) ** 1.3 / 900)
    cone = crest * np.where(d > RIM, out, inn)
    cone = cone * (1 + .26 * (gully - .35) * ss(20, 150, np.abs(d - RIM)))
    if fine:
        cone = cone + (3.2 * fbm(x / 26, y / 26, 11, 5, True) + .9 * fbm(x / 4.2, y / 4.2, 13, 4)) * ss(3, 30, cone)
    z = np.maximum(z, np.where(sd > -20, cone - 4 * ss(60, -20, sd), -99))
    dk, ak = np.hypot(x + 1750, (y - 60) * 1.12), np.arctan2(y - 60, x + 1750)      # Koko Crater and Koko Head, down the coast
    kk = 372 * np.exp(-(np.maximum(dk - 150, 0) / 430) ** 1.25) * (1 + .30 * (fbm(ak * 7., dk / 500, 27, 5, True) - .4)) - 90 * np.exp(-(dk / 150) ** 2)
    kh = 196 * np.exp(-((x + 2500) / 620) ** 2 - ((y - 250) / 300) ** 2) * (1 + .2 * fbm(x / 260, y / 260, 28, 4, True))
    z = np.maximum(z, np.where(sd > -260, np.maximum(kk, kh) - 14, -99))
    r = -y - 5200                                  # Koolau range
    ko = ss(-1900, 1500, r) * (560 + 330 * fbm(x / 1500, 0 * x + 3, 21, 3)) * (.62 + .52 * fbm(x / 520, y / 2600, 23, 5, True))
    return z + ko


PERCH_TOP = .115                                   # height of the perch stone above the soil
SUMMIT = np.array([CR[0] + RIM * math.cos(1.0), CR[1] + RIM * math.sin(1.0)])


def ground_mat():
    m, t = material('oahu')
    if not t:
        return m
    p = t.pos
    x, y, z = t.xyz(p)
    sd, nz = t.attr('sd'), t.xyz(t.n('ShaderNodeNewGeometry').outputs['Normal'])[2]
    n1, n2, n3 = t.noise(p, .012, 6, .6), t.noise(p, .16, 6, .65), t.noise(p, 2.4, 6, .7)
    sand = t.mix(n3, (.56, .43, .27), (.74, .61, .42))
    sand = t.mix(t.rng(sd, 7., .5), sand, (.30, .225, .140))
    dry = t.mix(n2, (.19, .135, .060), (.36, .275, .125))
    scrub = t.mix(n2, (.030, .060, .014), (.085, .115, .030))
    rock = t.mix(n3, (.085, .055, .038), (.23, .160, .112))
    c = t.mix(t.rng(t.m('ADD', n1, t.m('MULTIPLY', n2, .45)), .60, .82), dry, scrub)
    c = t.mix(t.rng(nz, .80, .55), c, rock)
    c = t.mix(t.rng(y, -2600., -3800.), c, t.mix(n2, (.018, .050, .012), (.050, .095, .022)))
    town = t.mix(t.rng(t.noise(p, .05, 4, .7), .4, .62), (.040, .088, .016), (.085, .120, .034))
    c = t.mix(t.m('MULTIPLY', t.rng(z, 9., 4.), t.rng(sd, 45., 80.)), c, town)
    c = t.mix(t.rng(sd, 55., 38.), c, sand)
    h = t.m('ADD', n3, t.m('MULTIPLY', t.noise(p, 11., 5, .7), .22))
    t.out(t.principled(c, .92, t.bump(h, .16, .8), Specular_IOR_Level=.15))
    return m


PERCH_AT = (2560., -56., 31.)                      # roof edge he starts from: x, metres from the waterline, height


def perch():
    return [PERCH_AT[0], float(coast(PERCH_AT[0])) + PERCH_AT[1], PERCH_AT[2]]


def perch_house():
    """The low beach hotel under his feet: coral-stone parapet with a chipped, weathered top."""
    x, y, z = perch()
    m, t = material('coral')
    p = t.pos
    n, f = t.noise(p, 1.3, 8, .68), t.noise(p, 26., 6, .72)
    pit = t.n('ShaderNodeTexVoronoi', {'Vector': p, 'Scale': 55.}).outputs[0]
    pit = t.m('MULTIPLY', t.rng(pit, .30, .12), t.rng(t.noise(p, 9., 3), .48, .62))
    c = t.mix(n, (.50, .44, .35), (.72, .66, .55))
    c = t.mix(t.rng(f, .5, .75), c, (.36, .31, .25))
    c = t.mix(t.m('MULTIPLY', pit, .75), c, (.16, .13, .10))
    c = t.mix(t.m('MULTIPLY', t.rng(t.noise(p, 3.4, 6, .7), .56, .70), .6), c, (.20, .21, .13))
    t.out(t.principled(c, .92, t.bump(t.m('SUBTRACT', t.m('ADD', t.m('MULTIPLY', f, .5), n), pit), .012, .9), Specular_IOR_Level=.2))
    B = Build()
    B.box((x + .55, y - 11, 0), (x + 34, y + 11, z - .95), 1)
    B.box((x + .05, y - 11.2, z - .95), (x + .40, y + 11.2, z - .12), 0)
    o = obj(B.mesh('perchhouse', [m, wall_mat('perchwall', (.78, .70, .60))]))
    u, v = np.meshgrid(np.linspace(-.10, .55, 40), np.linspace(-11.3, 11.3, 1400), indexing='ij')      # the coping stone, joints every 1.1 m
    j = np.minimum(np.abs((v + .3) % 1.1 - .55 - .0), 9)
    edge = np.minimum(u + .10, .55 - u)
    top = z - .035 * np.exp(-edge / .018) - .012 * (np.abs(((v + .55) % 1.1) - .55) > .541) + .0035 * fbm(u * 16, v * 16, 71, 4) - .006 * np.maximum(fbm(u * 6 + 9, v * 6, 72, 3) - .3, 0) * 3
    obj(mesh('coping', np.stack([x + u, y + v, top], -1).reshape(-1, 3), grid_faces(*u.shape), [m], smooth=True))
    B = Build()
    B.box((x - .10, y - 11.3, z - .16), (x + .55, y + 11.3, z - .034), 0)
    obj(B.mesh('copingside', [m]))


def patch(name, x0, x1, y0, y1, step, hole=None, zoff=0.):
    X, Y = np.meshgrid(np.arange(x0, x1 + step, step), np.arange(y0, y1 + step, step), indexing='ij')
    Z = height(X, Y, step < 30) + zoff
    F = grid_faces(*X.shape)
    if hole:
        c = np.stack([X.ravel(), Y.ravel()], 1)[F].mean(1)
        F = F[~((c[:, 0] > hole[0]) & (c[:, 0] < hole[1]) & (c[:, 1] > hole[2]) & (c[:, 1] < hole[3]))]
    o = obj(mesh(name, np.stack([X, Y, Z], -1).reshape(-1, 3), F, [ground_mat()], dict(sd=(coast(X) - Y).ravel()), smooth=True))
    return o


# ---------------------------------------------------------------- sea
def water_mat():
    m, t = material('sea')
    if not t:
        return m
    p = t.pos
    dep, foam = t.attr('depth'), t.attr('foam')
    tm = t.n('ShaderNodeValue')
    tm.name = 'time'
    reef = t.rng(t.noise(p, .030, 5, .6, .4), .50, .62)
    reef = t.m('MULTIPLY', reef, t.m('MULTIPLY', t.rng(dep, .9, 2.4), t.rng(dep, 16., 7.)))
    floor = t.mix(reef, (.58, .52, .38), (.055, .062, .034))
    k = lambda a: t.m('EXPONENT', t.m('MULTIPLY', dep, -a))
    thru = t.n('ShaderNodeCombineColor', {0: k(.60), 1: k(.105), 2: k(.075)}).outputs[0]
    body = t.mix(t.rng(dep, 1., 16.), (.012, .235, .240), (.003, .040, .100))
    c = t.mix(1., floor, thru, 'MULTIPLY')
    c = t.mix(t.rng(dep, .0, 7., 0, 1., False), c, body)
    q = t.n('ShaderNodeCombineXYZ', {0: 0., 1: 0., 2: tm.outputs[0]}).outputs[0]
    P = t.vm('ADD', p, q)
    h = t.m('ADD', t.m('MULTIPLY', t.noise(P, .55, 6, .62), .30), t.m('MULTIPLY', t.noise(t.vm('MULTIPLY', P, (1., 1.7, 1.)), 3.1, 5, .6), .045))
    lace = t.n('ShaderNodeTexVoronoi', {'Vector': t.vm('ADD', p, t.vm('MULTIPLY', t.n('ShaderNodeTexNoise', {'Vector': p, 'Scale': .8, 'Detail': 4.}).outputs[1], (3.2, 3.2, 0))), 'Scale': .62}, feature='DISTANCE_TO_EDGE').outputs[0]
    lace = t.m('ADD', t.rng(lace, .16, .0), t.m('MULTIPLY', t.noise(p, 5., 5, .75), .8))
    f = t.rng(t.m('ADD', foam, t.m('MULTIPLY', t.m('SUBTRACT', lace, .8), .62)), .34, .62)
    f = t.m('MULTIPLY', f, t.rng(foam, .02, .14))
    f = t.m('MULTIPLY', f, t.m('MAXIMUM', t.rng(t.noise(p, .11, 5, .7, .8), .44, .60), t.rng(foam, .45, .75)))
    s = t.principled(c, .10, t.bump(h, 1., .75), IOR=1.333, Specular_IOR_Level=.5)
    w = t.principled((.86, .89, .90), .8, t.bump(t.noise(p, 9., 5, .7), .08, .8))
    t.out(t.n('ShaderNodeMixShader', {0: f, 1: s, 2: w}))
    return m


def swell(x, y, tm):
    """Surface height and foam. Trains of swell feel the bottom, steepen and break on the bar, then run up the sand."""
    off = y - coast(x)                             # metres from the waterline, seaward
    z = np.zeros_like(x)
    g = np.random.default_rng(4)
    for _ in range(14):
        L = g.uniform(5, 26)
        a = g.normal(-1.4, .55)
        k = 2 * np.pi / L
        z += .0065 * L ** .9 * np.sin(k * (x * np.cos(a) + y * np.sin(a)) - np.sqrt(9.81 * k) * tm + g.uniform(0, 6.28))
    z *= ss(2, 60, off) * .8 + .15
    wob = 16 * vnoise(x / 70, 0 * x + .3, 41) + 5 * vnoise(x / 19, 0 * x, 42)
    ph = (off + wob) / 38. + tm / 7.5
    u = ph - np.floor(ph)                          # 0 at the crest; the shoreward face is just below 1
    n = np.floor(ph)
    amp = 1.15 * np.exp(-((off - 88) / 42) ** 2) * (.55 + .45 * vnoise(x / 55 + n * 7.7, n * 3.1, 43))
    crest = np.where(u < .5, np.exp(-(u / .16) ** 1.4), np.exp(-((1 - u) / .055) ** 1.5))
    z += amp * crest
    brk = ss(.30, .62, amp) * ss(112, 82, off)
    foam = brk * np.maximum(np.where(u < .5, np.exp(-u / .22), 0), np.exp(-((1 - u) / .06) ** 2)) * 1.15
    foam = np.maximum(foam, .34 * ss(80, 40, off) * np.exp(-u / .30) * ss(-3, 6, off))
    run = off - 2.6 * np.sin(tm * .8 + x / 31)
    foam = np.maximum(foam, .95 * np.exp(-((run - 1.4) / 1.5) ** 2))
    for k in range(len(POD)):                      # where a dolphin has just cut the surface
        for back in (0., .12, .25, .42, .62):
            p, _ = pod_at(k, tm - back)
            if abs(p[2]) < .55:
                foam = np.maximum(foam, (1.1 - back) * np.exp(-((x - p[0]) ** 2 + (y - p[1]) ** 2) / (.22 + 1.1 * back)))
    return z, np.clip(foam, 0, 1.2)


class Sea:
    def __init__(s, box, step=.45):
        s.X, s.Y = np.meshgrid(np.arange(box[0], box[1] + step, step), np.arange(box[2], box[3] + step, step), indexing='ij')
        s.edge = np.minimum(np.minimum(ss(box[0], box[0] + 12, s.X), ss(box[1], box[1] - 12, s.X)), np.minimum(1, ss(box[3], box[3] - 12, s.Y)))
        me = mesh('sea_near', np.stack([s.X, s.Y, 0 * s.X], -1).reshape(-1, 3), grid_faces(*s.X.shape), [water_mat()], dict(depth=-height(s.X, s.Y, False).ravel(), foam=0 * s.X.ravel()), smooth=True)
        s.o = obj(me)
        for nm, x0, x1, y0, y1, st, h in (('sea_mid', -1500, 6500, -400, 3000, 7., box), ('sea_far', -60000, 60000, -9000, 60000, 500., (-1500, 6500, -500, 3000))):
            X, Y = np.meshgrid(np.arange(x0, x1 + st, st), np.arange(y0, y1 + st, st), indexing='ij')
            F = grid_faces(*X.shape)
            c = np.stack([X.ravel(), Y.ravel()], 1)[F].mean(1)
            F = F[~((c[:, 0] > h[0] + st) & (c[:, 0] < h[1] - st) & (c[:, 1] > h[2] + st) & (c[:, 1] < h[3] - st))]
            z = swell(X, Y, 0.)
            obj(mesh(nm, np.stack([X, Y, 0 * X - .12 * (st < 10) - 1. * (st > 10)], -1).reshape(-1, 3), F, [water_mat()], dict(depth=np.maximum(-height(X, Y, False), .2).ravel() if st < 10 else np.full(X.size, 40.), foam=(z[1] * .9).ravel() if st < 10 else 0 * X.ravel()), smooth=True))

    def set(s, tm):
        z, f = swell(s.X, s.Y, tm)
        me = s.o.data
        me.vertices.foreach_set('co', np.stack([s.X, s.Y, z * s.edge], -1).astype(np.float32).ravel())
        me.attributes['foam'].data.foreach_set('value', f.astype(np.float32).ravel())
        me.update()
        water_mat().node_tree.nodes['time'].outputs[0].default_value = tm * .55


# ---------------------------------------------------------------- town
def wall_mat(name, tint):
    m, t = material(name)
    if t:
        n = t.noise(t.local, .6, 5, .7)
        c = t.mix(t.m('MULTIPLY', t.rand, .7), tint, (.55, .52, .47))
        t.out(t.principled(t.mix(t.rng(n, .3, .8), c, [q * .74 for q in tint]), .7))
    return m


def glass_mat(name='glass', tint=(.02, .035, .045), lit=0., fh=3.05, z0=6., bay=1.4, room=4.2, share=.12, day=.05):
    """Window glass over a room worked out in the shader: the view ray is followed to the back wall, side walls, ceiling and floor.
    Every pane sits a hair out of true, so reflections break from pane to pane; blinds hang at different heights."""
    m, t = material(name)
    if not t:
        return m
    tc = t.n('ShaderNodeTexCoord')
    x, y, z = t.xyz(tc.outputs['Object'])
    nx, ny, _ = t.xyz(tc.outputs['Normal'])
    ax, ay = t.m('ABSOLUTE', nx), t.m('ABSOLUTE', ny)
    vt = t.n('ShaderNodeVectorTransform', {0: t.n('ShaderNodeNewGeometry').outputs['Incoming']}, vector_type='VECTOR', convert_from='WORLD', convert_to='OBJECT').outputs[0]
    ix, iy, iz = t.xyz(t.vm('NORMALIZE', vt))
    neg = lambda q: t.m('MULTIPLY', q, -1.)
    u = t.m('ADD', t.m('MULTIPLY', x, ay), t.m('MULTIPLY', y, ax))
    du = neg(t.m('ADD', t.m('MULTIPLY', ix, ay), t.m('MULTIPLY', iy, ax)))
    dn = t.m('MAXIMUM', t.m('ADD', t.m('MULTIPLY', t.m('ABSOLUTE', ix), ax), t.m('MULTIPLY', t.m('ABSOLUTE', iy), ay)), .05)
    dv = neg(iz)
    face = t.m('ADD', t.m('MULTIPLY', nx, 3.), t.m('MULTIPLY', ny, 7.))
    U, V = t.m('DIVIDE', u, room), t.m('DIVIDE', t.m('SUBTRACT', z, z0), fh)
    ru, rv, fu, fv = t.m('FLOOR', U), t.m('FLOOR', V), t.m('FRACT', U), t.m('FRACT', V)
    rid = t.vec(ru, rv, face)
    r1, r2, r3 = t.white(rid), t.white(t.vm('ADD', rid, (13.1, 5.7, 2.3))), t.white(t.vm('ADD', rid, (3.7, 19.3, 8.1)))
    depth = 4.5
    k = t.m('DIVIDE', depth, dn)
    bu, bv = t.m('ADD', fu, t.m('DIVIDE', t.m('MULTIPLY', du, k), room)), t.m('ADD', fv, t.m('DIVIDE', t.m('MULTIPLY', dv, k), fh))
    side = t.m('MAXIMUM', t.m('LESS_THAN', bu, 0.), t.m('GREATER_THAN', bu, 1.))
    top, bot = t.m('GREATER_THAN', bv, 1.), t.m('LESS_THAN', bv, 0.)
    walls = t.mix(r2, (.62, .56, .48), (.42, .44, .46))
    stuff = t.noise(t.vec(t.m('MULTIPLY', bu, room), t.m('MULTIPLY', bv, fh), t.m('ADD', t.m('MULTIPLY', ru, 7.), t.m('MULTIPLY', rv, 3.))), 1.1, 3, .7)
    low = t.rng(bv, .52, .30)
    back = t.mix(t.m('MULTIPLY', t.rng(stuff, .45, .56), t.m('ADD', .25, t.m('MULTIPLY', low, .7))), walls, (.10, .075, .055))
    c = t.mix(t.m('MULTIPLY', side, .45), back, (.20, .19, .18))
    c = t.mix(top, c, (.78, .76, .72))
    c = t.mix(bot, c, (.16, .12, .09))
    lamp = t.m('MULTIPLY', top, t.m('LESS_THAN', t.m('ABSOLUTE', t.m('SUBTRACT', t.m('FRACT', t.m('MULTIPLY', bu, 2.)), .5)), .13))
    on = t.m('GREATER_THAN', r1, 1. - share)
    warm = t.mix(r3, (1., .62, .34), (1., .88, .72))
    fall = t.rng(k, 4., 22., 1., .35)
    e_on = t.m('MULTIPLY', t.m('MULTIPLY', on, lit), t.m('ADD', .35, t.m('MULTIPLY', r2, .65)))
    glow = t.mix(1., c, warm, 'MULTIPLY')
    glow = t.mix(1., glow, t.vec(e_on, e_on, e_on), 'MULTIPLY')
    glow = t.mix(1., glow, t.mix(t.m('MULTIPLY', lamp, on), (0, 0, 0), (2.4 * lit, 2.1 * lit, 1.7 * lit)), 'ADD')
    amb = t.m('MULTIPLY', fall, day)
    glow = t.mix(1., glow, t.mix(1., c, t.vec(amb, t.m('MULTIPLY', amb, 1.06), t.m('MULTIPLY', amb, 1.16)), 'MULTIPLY'), 'ADD')
    # panes, frames, blinds
    P = t.m('DIVIDE', u, bay)
    pu = t.m('FRACT', P)
    pid = t.vec(t.m('FLOOR', P), rv, face)
    w1 = t.n('ShaderNodeTexWhiteNoise', {0: pid}, noise_dimensions='3D').outputs[1]
    drop = t.m('MULTIPLY', t.m('POWER', t.white(t.vm('ADD', pid, (4.4, 9.2, 1.7))), 2.2), .85)
    blind = t.m('MULTIPLY', t.m('GREATER_THAN', fv, t.m('SUBTRACT', 1., drop)), t.m('GREATER_THAN', r3, .30))
    slat = t.m('MULTIPLY_ADD', t.m('SINE', t.m('MULTIPLY', z, 120.)), .12, .88)
    frame = t.m('MAXIMUM', t.m('GREATER_THAN', t.m('ABSOLUTE', t.m('SUBTRACT', pu, .5)), .5 - .035 / bay * 1.2), t.m('LESS_THAN', t.m('ABSOLUTE', t.m('SUBTRACT', fv, .62)), .008))
    bcol = t.mix(r2, (.62, .58, .50), (.44, .44, .43))
    bcol = t.mix(1., bcol, t.vec(slat, slat, slat), 'MULTIPLY')
    nrm = t.vm('NORMALIZE', t.vm('ADD', t.n('ShaderNodeNewGeometry').outputs['Normal'], t.vm('MULTIPLY', t.vm('SUBTRACT', w1, (.5, .5, .5)), (.030, .030, .030))))
    nrm = t.bump(t.noise(tc.outputs['Object'], .7, 2), .012, .35, nrm)
    em = t.mix(blind, glow, t.mix(1., bcol, t.vec(t.m('ADD', .02, t.m('MULTIPLY', e_on, .30)), t.m('ADD', .02, t.m('MULTIPLY', e_on, .22)), t.m('ADD', .02, t.m('MULTIPLY', e_on, .13))), 'MULTIPLY'))
    pane = t.principled(t.mix(blind, tint, bcol), .035, nrm, Specular_IOR_Level=.62, Emission_Color=em, Emission_Strength=1.)
    bar = t.principled((.13, .13, .13), .5)
    t.out(t.n('ShaderNodeMixShader', {0: frame, 1: pane, 2: bar}))
    return m


def rail_mat():
    m, t = material('railglass')
    if t:
        t.out(t.n('ShaderNodeMixShader', {0: .30, 1: t.n('ShaderNodeBsdfTransparent', {0: (.82, .90, .88, 1)}), 2: t.principled((.20, .27, .27), .03, Specular_IOR_Level=.8)}))
    return m


def hotel(seed, w=46., d=18., floors=24, tint=(.80, .76, .69)):
    """Slab hotel: every room has a recessed glass wall, a lanai slab, dividers and a rail."""
    g = np.random.default_rng(seed)
    B = Build()
    fh, bay = 3.05, 4.2
    H = floors * fh + 6
    n = int(w / bay)
    B.box((-w / 2, -d / 2 + 1.5, 0), (w / 2, d / 2 - 1.5, H), 1)
    z = 6 + fh * np.arange(floors + 1)
    o = 0 * z
    B.boxes(np.stack([o - w / 2, o - d / 2, z - .22], 1), np.stack([o + w / 2, o + d / 2, z], 1), 0)
    x = -w / 2 + bay * np.arange(n + 1)
    x = np.clip(x, -w / 2, w / 2 - .25)
    for a, b in ((-d / 2, -d / 2 + 1.7), (d / 2 - 1.7, d / 2)):
        B.boxes(np.stack([x, 0 * x + a, 0 * x + 4], 1), np.stack([x + .25, 0 * x + b, 0 * x + H], 1), 0)
    for y in (-d / 2, d / 2 - .08):
        B.boxes(np.stack([o - w / 2, o + y, z], 1)[:-1], np.stack([o + w / 2, o + y + .08, z + 1.0], 1)[:-1], 2)
    B.box((-w / 2 - .3, -d / 2 + 1.2, 0), (-w / 2, d / 2 - 1.2, H + 1.2), 0)
    B.box((w / 2, -d / 2 + 1.2, 0), (w / 2 + .3, d / 2 - 1.2, H + 1.2), 0)
    B.box((-w * .22, -d * .3, H), (w * .12, d * .3, H + 5), 0)
    B.box((-w / 2 - 3, -d / 2 - 6, 0), (w / 2 + 3, d / 2 + 6, 5.2), 0)
    return B.mesh(f'hotel{seed}', [wall_mat(f'wall{seed}', tint), glass_mat('hotelglass', (.012, .020, .024), 1., share=.05, day=.16), rail_mat()])


def beach_props(x0, x1):
    """Umbrellas, loungers, surfboards, outriggers."""
    g = np.random.default_rng(12)
    cols = [(.85, .05, .03), (.95, .62, .03), (.02, .25, .60), (.88, .86, .80), (.02, .45, .38), (.90, .25, .05)]
    U = []
    for i, c in enumerate(cols):
        B = Build()
        B.lathe([(.025, 0), (.025, 2.3)], 6, 0)
        a = np.arange(9) / 8 * 2 * np.pi
        r = np.array([0, .5, 1., 1.32])
        z = 2.35 - .42 * (r / 1.32) ** 2
        V = np.stack([r[:, None] * np.cos(a), r[:, None] * np.sin(a), z[:, None] - .05 * (np.arange(9) % 2)[None] * r[:, None]], -1)
        F = grid_faces(4, 9)
        B.add(V.reshape(-1, 3), F, 1 + (i % 2))
        B.boxes([(.3, -.9, .22), (-.95, -.9, .22)], [(.9, .9, .30), (-.35, .9, .30)], 2)
        U.append(B.mesh(f'umb{i}', [plain('pole', (.7, .7, .68), .4), plain(f'cloth{i}', c, .85), plain('lounger', (.86, .85, .80), .8)]))
    n = 170
    x = g.uniform(x0, x1, n)
    y = coast(x) - g.uniform(10, 34, n)
    scatter('umbrellas', U, np.stack([x, y, height(x, y, False)], 1), g.uniform(0, 6.28, n), 1., g.integers(0, len(U), n))
    S = []
    for i, c in enumerate(cols):
        t = np.linspace(-1, 1, 21)
        w = .29 * (1 - np.abs(t) ** 2.6) ** .6 + .004
        V = np.concatenate([np.stack([1.45 * t, s * w, .10 * np.abs(t) ** 3 + 0 * t], 1) for s in (-1, 0, 1)])
        V[21:42, 2] += .035
        S.append(mesh(f'board{i}', V, grid_faces(3, 21), [plain(f'board{i}', c, .2)], smooth=True))
    return S


def catamaran(color=((.90, .12, .03), (.96, .60, .04))):
    """Beach catamaran with a striped sail."""
    B = Build()
    t = np.linspace(0, 1, 24)
    for y in (-2.1, 2.1):
        B.tube(np.stack([-6 + 12.5 * t, 0 * t + y, .35 + .75 * t ** 5], 1), .52 * np.sin(np.pi * np.clip(t * .93 + .05, 0, 1)) ** .5 + .01, 10, 0)
    B.box((-3.5, -2.1, .85), (2.2, 2.1, 1.02), 1)
    B.tube([(1.2, 0, 1), (1.0, 0, 15.5)], .09, 8, 1)
    B.tube([(1.2, 0, 2.3), (-5.6, .9, 2.5)], .07, 6, 1)
    u, v = np.meshgrid(np.linspace(0, 1, 26), np.linspace(0, 1, 15), indexing='ij')
    foot = 6.8 * (1 - u) ** .85 + .15
    X = 1.0 - foot * v
    Y = .9 * v * (1 - u) + .95 * np.sin(np.pi * v) * np.sin(np.pi * np.clip(u + .1, 0, 1)) * .8
    Z = 2.5 + 12.7 * u
    F = grid_faces(26, 15)
    s = (F[:, 0] // 15) // 5 % 2
    B.add(np.stack([X, Y, Z], -1).reshape(-1, 3), F[s == 0], 2)
    B.add(np.stack([X, Y, Z], -1).reshape(-1, 3), F[s == 1], 3)
    for x, y in ((-1, .8), (0, -1), (-2, -.4), (-2.6, 1.2)):
        B.lathe([(.16, 1), (.20, 1.5), (.13, 1.62), (.12, 1.85), (.02, 1.95)], 8, 4, (x, y))
    import nykit as K                              # his name on the sail, both sides
    v, T = K.fat(*K.text_mesh('YUV.AI', 1.40), .05)
    v[:, 0] *= 2.95 / np.ptp(v[:, 0])

    def cloth(xx, zz):                             # the sail's own surface at (x, height)
        uu = np.clip((zz - 2.5) / 12.7, 0, 1)
        vv = np.clip((1.0 - xx) / (6.8 * (1 - uu) ** .85 + .15), 0, 1)
        return .9 * vv * (1 - uu) + .95 * np.sin(np.pi * vv) * np.sin(np.pi * np.clip(uu + .1, 0, 1)) * .8
    for side, flip in ((1, -1), (-1, 1)):          # each side reads left to right for whoever looks at it
        xx, zz = -2.15 + flip * v[:, 0], v[:, 1] * 1.15 + 6.25
        B.add(np.stack([xx, cloth(xx, zz) + side * .13, zz], 1), T, 5)
    return B.mesh('cat', [plain('hull', (.86, .84, .78), .3), plain('deck', (.35, .24, .14), .6), leaf_like('sailA', color[0]), leaf_like('sailB', color[1]), plain('crew', (.35, .18, .11), .7), plain('sailink', (.012, .016, .05), .7)], True)


def leaf_like(name, c):
    m, t = material(name)
    if t:
        t.out(t.n('ShaderNodeMixShader', {0: .45, 1: t.principled(c, .7), 2: t.n('ShaderNodeBsdfTranslucent', {0: c})}))
    return m


def town(near=None):
    g = np.random.default_rng(31)
    tints = [(.80, .77, .71), (.74, .66, .55), (.66, .68, .69), (.82, .80, .77), (.62, .46, .34), (.70, .73, .74)]
    H = [hotel(i, g.uniform(34, 62), g.uniform(16, 22), int(f), tints[i % 6]) for i, f in enumerate((12, 18, 22, 27, 31, 36, 40, 24))]
    pink = hotel(20, 78, 20, 6, (.80, .72, .61))
    P = []
    tries = 0
    while len(P) < 230 and tries < 30000:
        tries += 1
        x = g.uniform(1350, 5600)
        q = g.random() ** 1.6
        y = float(coast(x)) - 95 - 1300 * q
        if x < 1750 or (x < 2500 and y > coast(x) - 330 - .42 * (2500 - x)):      # the park: open view of the crater
            continue
        if any((x - a) ** 2 + (y - b) ** 2 < 58 ** 2 for a, b in P) or (abs(x - 2440) < 62 and q < .1) or (abs(x - 2578) < 62 and q < .1):
            continue
        P.append((x, y))
    P = np.array(P)
    q = (coast(P[:, 0]) - P[:, 1] - 95) / 1300
    ix = np.clip((g.normal(4.6 - 3 * q, 1.7, len(P))).astype(int), 0, 7)
    ang = np.where(g.random(len(P)) < .55, math.pi / 2, 0) + g.normal(0, .10, len(P))
    scatter('hotels', H, np.column_stack([P, 0 * q + 1.5]), ang, np.stack([g.uniform(.9, 1.15, len(P)), g.uniform(.9, 1.15, len(P)), g.uniform(.85, 1.2, len(P))], 1), ix)
    scatter('royal', [pink], [(2440, float(coast(2440)) - 108, 2.)], [math.pi / 2 + .05])
    # low houses climbing the valleys behind
    n = 3000
    x, y = g.uniform(-800, 7600, n), -g.uniform(900, 4300, n)
    B = Build(); B.box((-6, -5, -3), (6, 5, 4), 0); B.lathe([(6.6, 4), (.4, 6.6)], 4, 1, square=True)
    h1 = B.mesh('house', [wall_mat('hw', (.70, .67, .61)), plain('roof', (.24, .15, .11))])
    k = (np.hypot(x - CR[0], y - CR[1]) > 1000)
    x, y = x[k], y[k]
    scatter('houses', [h1], np.stack([x, y, height(x, y, False)], 1), g.uniform(0, 6.28, len(x)), g.uniform(.8, 1.9, len(x)))


def greenery(cx=None):
    g = np.random.default_rng(17)
    palms = [PL.palm(40 + i, h) for i, h in enumerate((7.5, 9.5, 11.5, 13., 10.))]
    x = np.concatenate([np.arange(1450, 4200, 7.5), np.arange(1450, 4200, 11.)])
    x = x + g.uniform(-3, 3, len(x))
    r = np.where(np.arange(len(x)) < len(np.arange(1450, 4200, 7.5)), 36, 47)
    y = coast(x) - r + g.uniform(-6, 5, len(x))
    ob = scatter('palms', palms, np.stack([x, y, height(x, y, False) - .1], 1), g.uniform(0, 6.28, len(x)), g.uniform(.85, 1.2, len(x)), g.integers(0, 5, len(x)))
    trees = [PL.tree(60 + i, h, 13000, .30) for i, h in enumerate((8, 10, 12))]
    n = 42000
    x, y = g.uniform(300, 6500, n), 0
    y = coast(x) - 60 - 3600 * g.random(n) ** 1.3
    k = (np.hypot(x - CR[0], y - CR[1]) > 900) & ~((np.abs(x - 2440) < 24) & (np.abs(y - coast(x) + 108) < 54)) & ~((np.abs(x - 2497) < 17) & (np.abs(y - coast(x) + 92) < 24)) & (np.hypot(x - 2560, y - coast(x) + 56) > 14)
    x, y = x[k], y[k]
    scatter('trees', trees, np.stack([x, y, height(x, y, False) - .2], 1), g.uniform(0, 6.28, len(x)), np.stack([g.uniform(1.0, 1.9, len(x)), g.uniform(1.0, 1.9, len(x)), g.uniform(.7, 1.25, len(x))], 1), g.integers(0, 3, len(x)))
    n = 5200                                       # hedges, ti plants and young palms between the trees near him
    x = g.uniform(2180, 2620, n)
    y = coast(x) - 52 - 210 * g.random(n) ** 1.2
    k = ~((np.abs(x - 2440) < 15) & (np.abs(y - coast(x) + 108) < 46)) & ~((np.abs(x - 2497) < 15) & (np.abs(y - coast(x) + 92) < 22)) & (fbm(x / 14, y / 14, 91, 4) > -.02) & (np.hypot(x - 2562, y - coast(x) + 56) > 7)
    x, y = x[k], y[k]
    bush = [PL.tree(80 + i, 2.6, 2600, .22, PL.leaf_mat(f'bush{i}', *c, .5, .35)) for i, c in enumerate((((.030, .080, .012), (.110, .190, .024)), ((.060, .090, .014), (.190, .220, .035)), ((.110, .030, .022), (.260, .070, .040))))]
    scatter('bushes', bush, np.stack([x, y, height(x, y, False) - .35], 1), g.uniform(0, 6.28, len(x)), np.stack([g.uniform(.6, 1.3, len(x)), g.uniform(.6, 1.3, len(x)), g.uniform(.4, .9, len(x))], 1), g.choice(3, len(x), p=[.6, .3, .1]))
    n = 260
    x = g.uniform(2180, 2545, n)
    y = coast(x) - g.uniform(48, 170, n)
    k = ~((np.abs(x - 2440) < 18) & (np.abs(y - coast(x) + 108) < 46)) & ~((np.abs(x - 2497) < 14) & (np.abs(y - coast(x) + 92) < 21))
    scatter('innerpalms', palms, np.stack([x, y, height(x, y, False) - .1], 1)[k], g.uniform(0, 6.28, n)[k], g.uniform(.7, 1.25, n)[k], g.integers(0, 5, n)[k])
    # thorn scrub on the slopes of the crater
    kia = [PL.tree(70 + i, 3.4, 2600, .16, PL.leaf_mat('kiawe', (.040, .070, .018), (.120, .145, .045))) for i in range(3)]
    n = 26000
    a, d = g.uniform(-.6, 2.4, n), g.uniform(330, 1000, n)
    x, y = CR[0] + d * np.cos(a), CR[1] + d * np.sin(a)
    k = (fbm(x / 60, y / 60, 51, 4) > -.05) & (coast(x) - y > 25) & (np.hypot(x - SUMMIT[0], y - SUMMIT[1]) > 9)
    x, y = x[k], y[k]
    scatter('scrub', kia, np.stack([x, y, height(x, y) - .3], 1), g.uniform(0, 6.28, len(x)), g.uniform(.45, 1.15, len(x)), g.integers(0, 3, len(x)))


def summit_dressing():
    """Close to the perch: tufts and stones."""
    g = np.random.default_rng(18)
    T = [PL.grass(i) for i in range(5)]
    n = 9000
    r, a = 24 * g.random(n) ** .62, g.uniform(0, 6.28, n)
    x, y = SUMMIT[0] + r * np.cos(a), SUMMIT[1] + r * np.sin(a)
    k = (fbm(x / 1.6, y / 1.6, 61, 3) > -.12) & (r > .30)
    x, y = x[k], y[k]
    scatter('tufts', T, np.stack([x, y, height(x, y) - .02], 1), g.uniform(0, 6.28, len(x)), g.uniform(.5, 1.25, len(x)), g.integers(0, 5, len(x)))
    S = []
    for i in range(5):
        u, v = np.meshgrid(np.linspace(.001, np.pi - .001, 28), np.arange(36) / 36 * 2 * np.pi, indexing='ij')
        q = np.stack([np.sin(u) * np.cos(v), np.sin(u) * np.sin(v), np.cos(u) * .62], -1)
        w = 1 + .32 * fbm(q[..., 0] * 1.7 + i * 5 + q[..., 2], q[..., 1] * 1.7 + q[..., 2] * 1.3, 80 + i, 5)
        S.append(mesh(f'stone{i}', (q * w[..., None]).reshape(-1, 3), grid_faces(28, 36, True), [plain('basalt', (.13, .095, .072), .9, .22, 6., .03)], smooth=True))
    n = 420
    r, a = 22 * g.random(n) ** .6 + .5, g.uniform(0, 6.28, n)
    x, y = SUMMIT[0] + r * np.cos(a), SUMMIT[1] + r * np.sin(a)
    scatter('stones', S, np.stack([x, y, height(x, y)], 1), g.uniform(0, 6.28, n), .035 + .22 * g.random(n) ** 4, g.integers(0, 5, n))
    pz = float(height(*SUMMIT))
    o = obj(S[1], 'perch', Matrix.Translation((*SUMMIT, pz)) @ Matrix.Rotation(.4, 4, 'Z') @ Matrix.Diagonal((.30, .27, .24, 1)))
    M = np.array(o.matrix_world)
    v = np.array([q.co[:] for q in S[1].vertices]) @ M[:3, :3].T
    o.location.z += PERCH_TOP - v[np.hypot(v[:, 0], v[:, 1]) < .05][:, 2].max()


SWAY = []


def dolphin():
    B = Build()
    n = 34
    s = np.linspace(0, 1, n)
    r = .245 * np.sin(np.pi * np.clip(s * .93 + .035, 0, 1) ** .72) ** .85 * (1 - .35 * s ** 3) + .004
    r = np.where(s < .10, np.interp(s, [0, .03, .10], [.022, .045, .115]), r)
    x = 1.05 - 2.1 * s
    a = np.arange(20) / 20 * 2 * np.pi
    V = np.stack([np.repeat(x[:, None], 20, 1), r[:, None] * .86 * np.cos(a), r[:, None] * np.sin(a) + (.05 * np.sin(np.pi * s) - .10 * np.exp(-((s - .02) / .05) ** 2))[:, None]], -1)
    B.add(V.reshape(-1, 3), grid_faces(n, 20, True), 0)
    q = np.linspace(0, 1, 9)
    def fin(p0, d, back, L, w):
        c = p0 + np.outer(q, d) * L + np.outer(q ** 1.8, back) * L * .55
        ww = w * (1 - q ** 1.6) + .004
        th = np.cross(d, back)
        v = np.concatenate([c + np.array(back) * (ww * k)[:, None] + np.outer(np.full(9, m * .018), th) * (1 - q)[:, None] for k, m in ((-.5, 0), (0, 1), (.5, 0), (0, -1))])
        B.add(v, grid_faces(4, 9), 0)
        B.add(v, [[27 + i, 28 + i, 1 + i, i] for i in range(8)], 0)
    fin(np.array([-.05, 0, .25]), [-.35, 0, .94], [-.94, 0, -.35], .27, .30)
    for k in (-1, 1):
        fin(np.array([.45, k * .16, -.08]), [-.30, k * .75, -.58], [-.93, 0, .2], .34, .17)
        fin(np.array([-1.00, 0, .0]), [-.35, k * .93, 0], [-.93, 0, 0], .30, .17)
    m, t = material('dolphin')
    if t:
        z = t.xyz(t.n('ShaderNodeTexCoord').outputs['Normal'])[2]
        c = t.mix(t.rng(z, -.35, .35), (.42, .42, .41), (.060, .072, .085))
        t.out(t.principled(c, .12, Coat_Weight=.8, Coat_Roughness=.03))
    return B.mesh('dolphin', [m], True)


POD = [(0, 0, 0.), (-2.6, 1.9, .35), (1.9, 2.9, .62), (-5.2, .6, .80), (-.8, 4.4, .18)]


def pod_at(k, t):
    """Position and pitch of dolphin k: long shallow leaps alongside him."""
    a, b, p = POD[k]
    x = 2441 + a - 11.5 * (t - 7.2)
    u = (t / 1.45 + p) % 1.
    z = -1.15 + 2.35 * np.sin(np.pi * np.clip(u / .70, 0, 1)) if u < .7 else -1.15
    dz = 2.35 * np.pi / .70 * np.cos(np.pi * u / .70) / 1.45 if u < .7 else 0.
    return np.array([x, float(coast(x)) + 60 + b, z]), math.atan2(dz, 11.5)


def near_life():
    """Palms leaning over the roof, a planter in flower, the pool, the pod."""
    x, y, z = perch()
    for k, (a, b, h, s) in enumerate(((-6.6, 2.15, 31.6, 5), (-11.5, -7.5, 28.0, 6), (-12.5, 9.0, 29.5, 7), (-3.2, 6.6, 32.4, 8))):
        o = obj(PL.palm(200 + s, h, 26, 60, .02), f'roofpalm{k}', Matrix.Translation((x + a, y + b, height(x + a, y + b, False) - .2)))
        SWAY.append((o, .0045, k * 1.7))
    B = Build()
    B.box((x + .05, y + .95, z - .1), (x + .60, y + 2.9, z + .34), 0)
    obj(B.mesh('planter', [plain('terracotta', (.36, .17, .10), .85, .2, 5., .01)]))
    lm = PL.leaf_mat('plumeria', (.045, .120, .014), (.170, .260, .030), .62, .30)
    for k, (b, h) in enumerate(((1.35, 1.25), (2.1, 1.7), (2.7, 1.3))):
        o = obj(PL.tree(230 + k, h, 420, .17, lm), f'plumeria{k}', Matrix.Translation((x + .32, y + b, z + .28)) @ Matrix.Rotation(k * 2., 4, 'Z'))
        SWAY.append((o, .022, k * 2.3))
    g = np.random.default_rng(5)
    fl = []
    for c in ((.86, .84, .76), (.80, .30, .05)):
        B = Build()
        for i in range(5):
            a = i / 5 * 2 * np.pi
            u, v = np.meshgrid(np.linspace(0, 1, 5), np.linspace(-1, 1, 5), indexing='ij')
            w = .017 * np.sin(np.pi * np.clip(u * .9 + .08, 0, 1)) ** .7
            p = np.stack([.040 * u, w * v, .012 * u ** 2 + .004 * v ** 2], -1).reshape(-1, 3)
            B.add(p @ np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]]), grid_faces(5, 5), 0)
        fl.append(B.mesh('flower', [PL.leaf_mat(f'petal{c[0]}', c, [min(1, q * 1.1) for q in c], .45, .5)], dict() if False else True))
    n = 70
    P = np.stack([x + g.uniform(-.1, .75, n), y + g.uniform(1.0, 3.0, n), z + g.uniform(.75, 1.9, n)], 1)
    scatter('flowers', fl, P, None, 1., g.integers(0, 2, n), euler=g.uniform(-1.2, 1.2, (n, 3)))
    cx, cy = 2497., float(coast(2497)) - 92
    a = np.arange(80) / 80 * 2 * np.pi
    rr = 1 / (np.abs(np.cos(a) / 9.) ** 5 + np.abs(np.sin(a) / 16.) ** 5) ** .2
    rim = np.stack([cx + rr * np.cos(a), cy + rr * np.sin(a)], 1)
    out = np.stack([cx + (rr + 4.5) * np.cos(a), cy + (rr + 4.5) * np.sin(a)], 1)
    V = np.concatenate([np.column_stack([out, 0 * a + 3.1]), np.column_stack([out, 0 * a + 3.42]), np.column_stack([rim, 0 * a + 3.42]), np.column_stack([rim, 0 * a + 2.0])])
    obj(mesh('pooldeck', V, grid_faces(4, 80, True)[:, ::-1], [plain('deckstone', (.56, .50, .41), .8, .12, 1.5)]))
    obj(mesh('pool', np.concatenate([np.column_stack([rim, 0 * a + 3.30]), [[cx, cy, 3.30]]]), np.array([[i, (i + 1) % 80, 80] for i in range(80)]), [water_mat()], dict(depth=np.full(81, 1.9), foam=np.zeros(81))))
    d = dolphin()
    return [obj(d, f'dolphin{k}', blur=True) for k in range(len(POD))]


def animate(t, pod):
    for o, amp, ph in SWAY:
        o.rotation_euler = (amp * (math.sin(1.9 * t + ph) + .5 * math.sin(4.3 * t + 2 * ph)), amp * (math.sin(1.5 * t + ph + 1) + .4 * math.sin(5.1 * t + ph)), o.rotation_euler[2])
    for k, o in enumerate(pod):
        p, a = pod_at(k, t)
        o.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Rotation(-a, 4, 'Y')


def cumulus():
    """Trade-wind clouds over the mountains and out at sea: heaps of spheres roughened by noise, flat at the base."""
    g = np.random.default_rng(44)
    m, t = material('cumulus')
    n = t.noise(t.local, 5., 8, .68)
    t.out(t.n('ShaderNodeMixShader', {0: .40, 1: t.principled((.95, .95, .96), 1., t.bump(n, .12, .8), Specular_IOR_Level=0., Emission_Color=(.62, .74, 1.), Emission_Strength=.75), 2: t.n('ShaderNodeBsdfTranslucent', {0: (.95, .96, 1.)})}))
    th, ph = np.meshgrid(np.linspace(.001, np.pi - .001, 30), np.arange(44) / 44 * 2 * np.pi, indexing='ij')
    q = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)], -1)
    M = []
    for k in range(6):
        B = Build()
        for j in range(64):
            rr, aa = .95 * g.random() ** .6, g.uniform(0, 6.28)
            x, y = rr * np.cos(aa), rr * np.sin(aa)
            r = g.uniform(.20, .36) * (1 - .45 * rr)
            z = g.random() * .55 * (1 - rr) ** .8 + r * .25
            w = 1 + .30 * fbm(q[..., 0] * 2.1 + j, q[..., 1] * 2.1 + q[..., 2] * 1.7, 300 + j, 6)
            v = q * (r * w)[..., None] + [x, y, z + .10]
            v[..., 2] = np.where(v[..., 2] < 0, v[..., 2] * .12, v[..., 2])
            B.add(v.reshape(-1, 3), grid_faces(30, 44, True))
        M.append(B.mesh(f'cumulus{k}', [m], True))
    n = 80
    x = g.uniform(-7000, 26000, n)
    y = np.where(np.arange(n) < 52, -g.uniform(5600, 13000, n), g.uniform(5000, 24000, n))
    s = g.uniform(500, 1500, n) * np.where(np.arange(n) < 52, 1., 1.2)
    scatter('cumuli', M, np.stack([x, y, g.uniform(950, 1350, n)], 1), g.uniform(0, 6.28, n), np.stack([s * 1.5, s, s * .75], 1), g.integers(0, 6, n))


def people():
    """Bathers on the sand and in the shallows, surfers sitting on their boards."""
    import nykit as K
    g = np.random.default_rng(61)
    M = [K.person(100 + i, True) for i in range(12)]
    n = 330
    x = g.uniform(2150, 2900, n)
    o = np.where(g.random(n) < .66, -g.uniform(3, 36, n), g.uniform(2, 26, n))
    y = coast(x) + o
    z = np.maximum(height(x, y, False), -1.05)
    scatter('bathers', M, np.stack([x, y, z], 1), g.uniform(0, 6.28, n), g.uniform(.9, 1.06, n), g.integers(0, 12, n))
    n = 26
    x = g.uniform(2200, 2560, n)
    y = coast(x) + g.uniform(70, 170, n)
    keep = np.hypot(x - 2432, y - coast(x) - 62) > 14
    scatter('surfers', M, np.stack([x, y, 0 * x - .62], 1)[keep], g.uniform(0, 6.28, n)[keep], 1., g.integers(0, 12, n)[keep])


def build(shot):
    """shot 0: the crater rim. shot 1: the beach."""
    sky(SUN_AZ, SUN_EL, 8.2, .17, (1., .88, .70), haze=1.1, clouds=.55)
    S = SUMMIT
    if shot == 0:
        near = (S[0] - 45, S[0] + 45, S[1] - 45, S[1] + 45)
        patch('t_near', *near, .22)
        mid = (S[0] - 45 - 495, S[0] + 45 + 495, S[1] - 45 - 495, S[1] + 45 + 495)
        patch('t_mid', *mid, 2.5, near, -.05)
        patch('t_town', -1500, 7000, -4500, 900, 14., mid, -.3)
        patch('t_far', -9000, 16000, -12000, -4480, 60.)
        summit_dressing()
        sea = Sea((1300, 1700, 0, 200), 3.)
    else:
        box = (2190, 2560, -130, 190)
        patch('t_near', 2150, 2640, -300, 200, .7)
        patch('t_town', -1500, 7000, -4500, 900, 9., (2150, 2640, -300, 200), -.3)
        patch('t_far', -9000, 16000, -12000, -4480, 60.)
        sea = Sea(box, .34)
        perch_house()
        sea.pod = near_life()
        patch('t_koko', -7000, -1440, -3500, 900, 20., None, -1.5)
    town()
    greenery()
    cumulus()
    people()
    sb = beach_props(1450, 4200)
    g = np.random.default_rng(23)
    n = 34
    x = g.uniform(1900, 3300, n)
    y = coast(x) + g.uniform(60, 190, n)
    scatter('boards', sb, np.stack([x, y, 0 * x + .25], 1), g.normal(-1.5, .5, n), 1., g.integers(0, 6, n))
    c = catamaran()
    for i, (dx, dy, a) in enumerate(((2404, 96, 2.75), (2700, 420, .4), (3150, 330, 2.9), (1700, 520, 1.2), (3600, 700, .2))):
        obj(c, f'cat{i}', Matrix.Translation((dx, float(coast(dx)) + dy, 0)) @ Matrix.Rotation(a, 4, 'Z'))
    return sea
