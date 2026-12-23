"""Logan in Blender: feather, beak and foot materials, and per-frame posing with vertex velocities for motion blur."""
from lib import *
import bird as B
import os
BUILD = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/build'


def feather_mat():
    m, t = material('feather')
    if not t:
        return m
    uv = t.attr('fuv', True)
    x, y, _ = t.xyz(uv)
    kind, seed = t.attr('kind'), t.attr('seed')
    back = t.n('ShaderNodeNewGeometry').outputs['Backfacing']
    ay = t.m('ABSOLUTE', y)
    # barbs: fine slanted lines leaving the shaft
    b = t.m('SINE', t.m('MULTIPLY', t.m('SUBTRACT', x, t.m('MULTIPLY', ay, .16)), 620.))
    barb = t.m('MULTIPLY_ADD', b, .5, .5)
    coarse = t.noise(t.vec(t.m('MULTIPLY', t.m('SUBTRACT', x, t.m('MULTIPLY', ay, .16)), 26.), t.m('MULTIPLY', y, .8), t.m('MULTIPLY', seed, 90.)), 1., 4, .65)
    shaft = t.rng(ay, .075, .03)
    tip = t.rng(x, .45, 1.)
    # upper side: turquoise blue, violet blue towards the tip and the trailing web, blackish inner web on flight feathers
    top = t.mix(coarse, (.005, .062, .205), (.012, .150, .400))
    top = t.mix(t.m('MULTIPLY', tip, .75), top, (.012, .036, .170))
    lesser = t.rng(kind, .5, .6)
    top = t.mix(t.m('MULTIPLY', lesser, t.rng(seed, .2, 1., 0, .45)), top, (.014, .215, .335))
    # under side: gold, olive where the light is lost near the root
    gold = t.mix(coarse, (.560, .245, .012), (.860, .450, .030))
    gold = t.mix(t.m('MULTIPLY', t.rng(x, .35, .0), .5), gold, (.300, .170, .012))
    under = t.rng(kind, .9, .95)
    col = t.mix(back, top, gold)
    col = t.mix(under, col, gold)
    fine = t.noise(t.vec(t.m('MULTIPLY', t.m('SUBTRACT', x, t.m('MULTIPLY', ay, .16)), 210.), t.m('MULTIPLY', y, 2.2), t.m('MULTIPLY', seed, 40.)), 1., 3, .7)
    col = t.mix(t.m('MULTIPLY', t.m('ADD', t.m('MULTIPLY', barb, .5), t.rng(fine, .35, .7)), .34), col, (.0, .004, .008))
    col = t.mix(t.m('MULTIPLY', t.rng(ay, .72, 1.), .35), col, (.002, .006, .012))
    col = t.mix(t.m('MULTIPLY', t.rng(seed, 0, 1), .16), col, (.0, .01, .02))
    col = t.mix(shaft, col, (.030, .020, .014))
    h = t.m('ADD', t.m('MULTIPLY', barb, .25), t.m('ADD', t.m('MULTIPLY', coarse, .5), t.m('MULTIPLY', shaft, 1.3)))
    nrm = t.bump(t.m('ADD', h, t.m('MULTIPLY', fine, .7)), .00060, .9)
    p = t.principled(col, .62, nrm, Specular_IOR_Level=.16)
    glow = t.mix(under, t.mix(.88, gold, (.020, .150, .440)), gold)
    tr = t.n('ShaderNodeBsdfTranslucent', {0: glow, 'Normal': nrm})
    mx = t.n('ShaderNodeMixShader', {0: .30, 1: p, 2: tr})
    # frayed outer edge
    fr = t.m('GREATER_THAN', ay, t.m('SUBTRACT', 1.02, t.m('MULTIPLY', t.white(t.vec(t.m('FLOOR', t.m('MULTIPLY', t.m('SUBTRACT', x, t.m('MULTIPLY', ay, .16)), 150.)), t.m('SIGN', y), seed)), .16)))
    t.out(t.n('ShaderNodeMixShader', {0: fr, 1: mx, 2: t.n('ShaderNodeBsdfTransparent')}))
    return m


def beak_mat():
    m, t = material('beak')
    if t:
        a = t.attr('t')
        n = t.noise(t.vm('MULTIPLY', t.local, (60, 420, 60)), 1., 5, .6)
        c = t.mix(n, (.018, .018, .021), (.060, .058, .064))
        c = t.mix(t.rng(a, .10, .0), c, (.09, .085, .08))
        t.out(t.principled(c, t.rng(n, 0, 1, .60, .78), t.bump(n, .0004, .5), Specular_IOR_Level=.07))
    return m


def foot_mat():
    m, t = material('foot')
    if t:
        k = t.attr('claw')
        v = t.n('ShaderNodeTexVoronoi', {'Vector': t.vm('MULTIPLY', t.local, (1, 1, 1)), 'Scale': 520.}, feature='DISTANCE_TO_EDGE').outputs[0]
        crack = t.rng(v, .02, .16)
        c = t.mix(crack, (.018, .016, .017), (.115, .108, .108))
        c = t.mix(k, c, (.010, .009, .010))
        t.out(t.principled(c, t.mix(k, (.6,) * 3, (.22,) * 3), t.bump(crack, .0007, t.m('SUBTRACT', 1., k))))
    return m


def set_verts(o, V, vel=None):
    me = o.data
    me.vertices.foreach_set('co', np.asarray(V, np.float32).ravel())
    if vel is not None:
        a = me.attributes.get('velocity') or me.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT')
        a.data.foreach_set('vector', np.asarray(vel, np.float32).ravel())
    me.update()


CAM2HEAD = np.array([[0, -1, 0], [0, 0, 1], [-1, 0, 0.]])      # columns of head axes (fwd, left, up) in camera space, transposed use below


class Logan:
    def __init__(s, feet=True):
        s.W = {k: B.Wing(k) for k in (1, -1)}
        s.wo = {}
        for k, w in s.W.items():
            V = w.pose(*B.arm(0, 0))
            me = mesh('wing' + 'LR'[k < 0], V, w.faces, [feather_mat()], dict(fuv=np.column_stack([w.uv, w.uv[:, 0] * 0]), kind=w.kind, seed=w.seed), smooth=True)
            s.wo[k] = obj(me, blur=True)
        V, F, a = B.beak()
        s.bV = V
        s.bk = obj(mesh('beak', V, F, [beak_mat()], dict(t=a), smooth=True), blur=True)
        s.bk.visible_glossy = s.bk.visible_shadow = False      # the mirror shows the whole head instead
        s.feet = {}
        if feet:
            for k in (1, -1):
                V, F, c, cl = B.foot(k)
                s.feet[k] = obj(mesh('foot' + 'LR'[k < 0], V, F, [foot_mat()], dict(t=c, claw=cl), smooth=True))

        g = np.random.default_rng(9)                # the golden breast, seen when he looks down at his feet
        n = 620
        u = np.arange(n) + .5
        th, ph = np.arccos(1 - 1.75 * u / n), u * 2.39996
        N = np.stack([np.cos(th) * .35 + np.sin(th) * np.cos(ph) * .94, np.sin(th) * np.sin(ph), -np.cos(th) * .94 + np.sin(th) * np.cos(ph) * .35], 1)
        N = unit(N)
        P = np.array([-.115, 0, -.150]) + N * [.066, .060, .095]
        down = unit(np.array([-.25, 0, -1.]) + g.normal(0, .12, (n, 3)))
        X = unit(down - N * (down * N).sum(1, keepdims=True) + N * .16)
        Y = np.cross(N, X)
        Z = np.cross(X, Y)
        V, UV = [], []
        for k in range(n):
            v, uv = B.feather(g.uniform(.026, .036), .024, .5, 700 + k % 40, 1)
            V.append(P[k] + v @ np.stack([X[k], Y[k], Z[k]]))
            UV.append(uv)
        q = (s.W[1].faces[:(B.NU - 1) * (B.NV - 1)][None] + B.NU * B.NV * np.arange(n)[:, None, None]).reshape(-1, 4)
        UV = np.concatenate(UV)
        s.breast = obj(mesh('breast', np.concatenate(V), q, [feather_mat()], dict(fuv=np.column_stack([UV, 0 * UV[:, 0]]), kind=np.ones(len(UV)), seed=np.repeat(g.random(n), B.NU * B.NV)), smooth=True))

    def stand(s, t, e, b, world, planted):
        """Feet: gripping the stone, reaching forward to land, or tucked away out of sight. The breast shows only while he stands."""
        W = np.load(BUILD + '/world.npz')
        land = world == 2 and t > 28.2
        s.breast.hide_render = not planted
        if planted:
            s.breast.matrix_world = Matrix(np.block([[b, e[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]]))
        d = np.array([-1. if world == 0 else 1., 0, 0])
        n = np.cross([0, 0, 1.], d)
        home = W['perch'] if world == 0 else W['ledge']
        for k, f in s.feet.items():
            f.hide_render = not (planted or land)
            if f.hide_render:
                continue
            g = home + d * .030 + n * .036 * k
            w = 1. if world == 0 else float(ss(28.84, 29.02, t))
            a = e + b @ np.array([.10 - .04 * ss(28.4, 28.9, t), .034 * k, -.20 - .11 * ss(28.4, 28.95, t)])
            y0, y1 = math.atan2(b[1, 0], b[0, 0]), math.atan2(d[1], d[0])
            yaw = y1 if world == 0 else y0 * (1 - w)
            f.matrix_world = Matrix.Translation(a * (1 - w) + g * w) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(-.75 * (1 - w), 4, 'Y')

    def set(s, eye, head, body, arms, dt):
        """eye (3,3), head (3,3,3), body (3,3,3) at shutter open / middle / close; head and body columns are forward, left, up.
        arms: three pairs of wing angles. dt: seconds between two of the moments."""
        for k, w in s.W.items():
            P = [w.pose(*arms[j][k]) @ body[j].T + eye[j] for j in range(3)]
            set_verts(s.wo[k], P[1], (P[2] - P[0]) / (2 * dt))
        P = [s.bV @ head[j].T + eye[j] for j in (0, 1, 2)]
        set_verts(s.bk, P[1], (P[2] - P[0]) / (2 * dt))
