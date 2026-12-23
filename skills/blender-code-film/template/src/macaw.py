"""The rest of Logan: head, face, eye, body plumage, tail. Hidden from his own eye, but it throws his shadow and stands in every mirror."""
from logan import *

# centre line of the bird in flight, eye at the origin: x, z, half-width, half-height
SPINE = np.array([
    [.030, -.012, .013, .016], [.022, -.006, .021, .025], [.004, .000, .0275, .032], [-.022, .000, .030, .034], [-.050, -.010, .031, .035],
    [-.085, -.028, .042, .044], [-.130, -.044, .056, .056], [-.190, -.054, .061, .060], [-.250, -.055, .056, .053], [-.310, -.050, .043, .040],
    [-.360, -.044, .029, .027], [-.400, -.040, .018, .016]])
EYE_Y = np.array([.006, .0265, .004])
GOLD, BLUE, GREEN, WHITE, BLACK = (.76, .37, .020), (.008, .110, .330), (.045, .24, .09), (.80, .76, .68), (.010, .010, .013)


def body_at(s, a):
    """Surface point and normal; s along the spine 0..1, a round it (0 = left, pi/2 = top)."""
    q = s * (len(SPINE) - 1)
    k = [np.interp(q, np.arange(len(SPINE)), SPINE[:, j]) for j in range(4)]
    P = np.stack([k[0], k[2] * np.cos(a), k[1] + k[3] * np.sin(a)], -1)
    return P, unit(np.stack([0 * a, np.cos(a) / (k[2] + 1e-6), np.sin(a) / (k[3] + 1e-6)], -1))


def plumage_mat():
    m, t = material('plumage')
    if t:
        uv = t.attr('fuv', True)
        x, y, _ = t.xyz(uv)
        ay = t.m('ABSOLUTE', y)
        c = t.n('ShaderNodeAttribute', attribute_name='tint').outputs['Color']
        b = t.m('MULTIPLY_ADD', t.m('SINE', t.m('MULTIPLY', t.m('SUBTRACT', x, t.m('MULTIPLY', ay, .4)), 150.)), .5, .5)
        col = t.mix(t.m('MULTIPLY', b, .20), c, (0, 0, 0))
        col = t.mix(t.rng(x, .55, .05, 0, .45), col, (.01, .012, .015))
        n = t.bump(b, .0003, .6)
        t.out(t.n('ShaderNodeMixShader', {0: .22, 1: t.principled(col, .6, n, Specular_IOR_Level=.2), 2: t.n('ShaderNodeBsdfTranslucent', {0: col})}))
    return m


def eye_mat():
    m, t = material('eye')
    if t:
        r = t.attr('r')
        n = t.noise(t.vm('MULTIPLY', t.local, (900, 900, 900)), 1., 3)
        c = t.mix(n, (.62, .46, .10), (.86, .74, .32))
        c = t.mix(t.rng(r, .52, .46), c, (.002, .002, .002))
        c = t.mix(t.rng(r, .90, .97), c, (.03, .025, .02))
        t.out(t.principled(c, .05, Coat_Weight=1., Coat_Roughness=.02))
    return m


class Whole:
    def __init__(s, wings):
        g = np.random.default_rng(3)
        V, UV, C, F, base = [], [], [], [], 0
        tpl = {k: B.feather(1., .8, .5, 900 + k, 1) for k in range(12)}
        fq = B.Wing(1).faces[:(B.NU - 1) * (B.NV - 1)]

        def lay(P, N, back, size, col, lift=.18):
            nonlocal base
            for i in range(len(P)):
                v, uv = tpl[i % 12]
                X = unit(back[i] - N[i] * (back[i] @ N[i]) + N[i] * lift)
                Y = unit(np.cross(N[i], X))
                V.append(P[i] + (v * size[i]) @ np.stack([X, Y, np.cross(X, Y)]))
                UV.append(uv)
                C.append(np.repeat(col[i][None], len(v), 0))
                F.append(fq + base)
                base += len(v)
        # body and head feathers: small on the crown, larger towards the rump
        n = 6800
        u = np.arange(n)
        k = np.interp((u + .5) / n, [0, .20, .46, .70, 1], [.10, .30, .46, .68, 1.])
        a = u * 2.39996
        P, N = body_at(k, a)
        size = np.interp(k, [.1, .3, .45, .7, 1], [.0125, .027, .036, .040, .046]) * g.uniform(.85, 1.15, n)
        up = np.sin(a)
        belly = 1. * (up + .05 * g.normal(size=n) < .05)
        col = np.array(BLUE)[None] * (1 - belly[:, None]) + np.array(GOLD)[None] * belly[:, None]
        x, y, z = P.T
        front = ss(-.004, .016, x) * ss(.0, .5, up)
        col = col * (1 - front[:, None]) + np.array(GREEN)[None] * front[:, None]
        neck = (belly > .3) & (x > -.040) & (x < .012)       # black throat band under the white cheek
        col[neck & (up < -.45)] = BLACK
        side = (belly > .25) & (x <= -.030) & (x > -.10)     # gold runs up the side of the neck
        col[side] = GOLD
        face = (np.hypot((x - .004) / .034, (z + .006) / .026) < 1) & (np.abs(up) < .80)
        keep = ~face & (x < .026)
        col = np.clip(col * g.uniform(.78, 1.2, n)[:, None], 0, 1)
        back = np.tile([[-1., 0, -.05]], (n, 1)) + g.normal(0, .06, (n, 3))
        lay(P[keep], N[keep], back[keep], size[keep], col[keep])
        # the lines of tiny dark feathers across the bare face
        for sd in (1, -1):
            for r, zz in enumerate((.0135, -.0085, -.0130, -.0175, -.0215)):
                xs = np.linspace(-.016, .022 - .003 * r, 15)
                al = np.arcsin(np.clip((zz - np.interp(-xs, -SPINE[:, 0], SPINE[:, 1]) + .12 * (xs - .004)) / np.interp(-xs, -SPINE[:, 0], SPINE[:, 3]), -.95, .95))
                kk = np.interp(-xs, -SPINE[:, 0], np.arange(len(SPINE))) / (len(SPINE) - 1)
                p, q = body_at(kk, al if sd > 0 else np.pi - al)
                lay(p + q * .0004, q, np.tile([[-1., 0, -.2]], (15, 1)), np.full(15, .0034), np.tile([BLACK], (15, 1)), .05)
        UV = np.concatenate(UV)
        s.o = [obj(mesh('plumage', np.concatenate(V), np.concatenate(F), [plumage_mat()], dict(fuv=np.column_stack([UV, 0 * UV[:, 0]]), tint=np.concatenate(C)), smooth=True), blur=True)]
        # skin under the feathers, white where the face is bare
        kk, aa = np.meshgrid(np.linspace(0, 1, 90), np.arange(48) / 48 * 2 * np.pi, indexing='ij')
        P, N = body_at(kk.ravel(), aa.ravel())
        w = np.hypot((P[:, 0] - .004) / .036, (P[:, 2] + .006) / .028) < 1.05
        m, t = material('skin')
        c = t.mix(t.attr('w'), (.03, .03, .035), WHITE)
        t.out(t.principled(c, .55, t.bump(t.noise(t.local, 700, 3), .0004, .4), Subsurface_Weight=.2, Subsurface_Scale=.003))
        s.o.append(obj(mesh('skin', P - N * .0010, grid_faces(90, 48, True), [m], dict(w=w * 1.), smooth=True), blur=True))
        # eyes
        th, ph = np.meshgrid(np.linspace(.001, np.pi, 26), np.arange(32) / 32 * 2 * np.pi, indexing='ij')
        E = np.stack([np.sin(th) * np.cos(ph), np.cos(th), np.sin(th) * np.sin(ph)], -1).reshape(-1, 3)
        r = np.clip(np.sin(th.ravel()) * np.where(np.cos(th.ravel()) > 0, 1.25, 9), 0, 1)
        for sd in (1, -1):
            v = E * .0064 * [1, sd, 1] + EYE_Y * [1, sd, 1]
            s.o.append(obj(mesh('eye', v, grid_faces(26, 32, True)[:, ::-sd], [eye_mat()], dict(r=r), smooth=True), blur=True))
        # lower mandible
        v, f, a = B.beak()
        top = (v - [.020, 0, -.0405]) * [1.0, 1.12, .98] + [.013, 0, -.0085]
        s.o.append(obj(mesh('beaktop', top, f, [beak_mat()], dict(t=a), smooth=True), blur=True))
        c = np.array([.020, 0, -.0405])
        v = (v - c) * [.50, .92, -.30] + [.010, 0, -.030]
        s.o.append(obj(mesh('beaklow', v, f[:, ::-1], [beak_mat()], dict(t=a), smooth=True), blur=True))
        # tail: twelve feathers, the middle pair longest
        V, UV, F = [], [], []
        for i in range(12):
            q = (i - 5.5) / 5.5
            L = .50 - .26 * abs(q) ** .9
            v, uv = B.feather(L, .046, .45, 950 + i, 1 if q < 0 else -1)
            an = np.pi + q * .16
            c_, s_ = np.cos(an), np.sin(an)
            w = np.stack([-.365 + c_ * v[:, 0] - s_ * v[:, 1], -.008 * q + s_ * v[:, 0] + c_ * v[:, 1], -.040 + .003 * (1 - abs(q)) * 2 + v[:, 2] - .04 * (v[:, 0] / .5) ** 2], 1)
            V.append(w)
            UV.append(uv)
            F.append(fq[:, ::-1] + i * len(v))
        UV = np.concatenate(UV)
        s.o.append(obj(mesh('tail', np.concatenate(V), np.concatenate(F), [feather_mat()], dict(fuv=np.column_stack([UV, 0 * UV[:, 0]]), kind=np.zeros(len(UV)), seed=np.repeat(g.random(12), len(UV) // 12)), smooth=True), blur=True))
        for o in s.o:
            o.visible_camera = False

    def set(s, i, eye, body):
        for o in s.o:
            o.rotation_mode = 'QUATERNION'
            o.animation_data_clear()
            q0 = None
            for j, u in enumerate((-.15, 0, .15)):
                q = Matrix(body[j]).to_quaternion()
                if q0 and q.dot(q0) < 0:
                    q.negate()
                q0 = q
                o.location, o.rotation_quaternion = eye[j], q
                o.keyframe_insert('location', frame=i + u)
                o.keyframe_insert('rotation_quaternion', frame=i + u)
