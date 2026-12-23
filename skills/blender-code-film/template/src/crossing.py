"""Night over the Pacific and the continent, flown eastwards in five seconds: a scattering cloud deck, stars, a moon, then dawn ahead."""
from lib import *


def cloud_mat():
    m, t = material('clouds')
    if t:
        p = t.vm('MULTIPLY', t.pos, (3.3, 3.3, 3.3))      # everything below is written at 1 : 3.3
        z = t.xyz(p)[2]
        tm = t.n('ShaderNodeValue')
        tm.name = 'time'
        run = lambda a, b, c: t.vm('ADD', p, t.vec(t.m('MULTIPLY', tm.outputs[0], a), t.m('MULTIPLY', tm.outputs[0], b), t.m('MULTIPLY', tm.outputs[0], c)))
        big = t.noise(t.vm('MULTIPLY', run(-520., 260., 330.), (1, 1, .5)), .00125, 3, .55)
        bil = t.n('ShaderNodeTexVoronoi', {'Vector': t.vm('MULTIPLY', run(-260., 120., 210.), (.0042, .0042, .006)), 'Scale': 1., 'Smoothness': 1.}, feature='SMOOTH_F1').outputs[0]
        fine = t.noise(run(-120., 40., 70.), .020, 5, .62)
        top = t.m('ADD', t.m('MULTIPLY', t.rng(big, .34, .72), 330.), t.m('ADD', t.m('MULTIPLY', t.m('SUBTRACT', .55, bil), 170.), t.m('MULTIPLY', t.m('SUBTRACT', fine, .5), 95.)))
        d = t.m('MULTIPLY', t.rng(t.m('SUBTRACT', top, z), 0., 46.), .085)
        t.n('ShaderNodeOutputMaterial', {1: t.n('ShaderNodeVolumePrincipled', {'Color': (.99, .99, 1, 1), 'Density': d, 'Anisotropy': .45})})
    return m


MOON = (math.radians(-24), math.radians(19))


def build():
    lamp, tex = sky(math.pi, .05, 3., .2, clouds=.12, cloud_col=(.6, .6, .7), stars=1.)
    c = bpy.context.scene.cycles
    c.volume_bounces, c.max_bounces = 4, 8
    B = Build()
    B.box((-5000, -5000, -12), (5000, 5000, 121))
    obj(B.mesh('deck', [cloud_mat()]))
    B = Build()
    u = np.linspace(.01, np.pi - .01, 48)
    B.lathe(np.stack([np.sin(u), -np.cos(u)], 1), 96)
    m, t = material('moon')
    n = t.noise(t.local, 1.7, 6, .62)
    em = t.n('ShaderNodeEmission', {0: t.mix(t.rng(n, .40, .62), (.45, .46, .50), (1., .97, .90)), 1: 1.})
    t.n('ShaderNodeOutputMaterial', {0: t.n('ShaderNodeAddShader', {0: em, 1: t.n('ShaderNodeBsdfTransparent')})})
    disc = obj(B.mesh('moon', [m], True), None, Matrix.Translation(sun_vec(*MOON) * 26000) @ Matrix.Scale(420, 4))
    w = bpy.context.scene.world.node_tree.nodes
    star = [n for n in w if n.type == 'MATH' and n.operation == 'MULTIPLY' and not n.inputs[1].is_linked and abs(n.inputs[1].default_value - 1.) < 1e-6][0]
    return dict(disc=disc, lamp=lamp, sky=tex, moon=em, star=star, night=bpy.context.scene.world.node_tree.nodes['night'], bg=next(n for n in w if n.type == 'BACKGROUND'))


# share of the shot | sun height, lamp colour and power, sky strength, stars, moon. The sun is behind (west) before .52 and ahead (east) after.
K = np.array([
    [.00, 6.5, 1.0, .58, .30, 4.2, .16, .0, .0],
    [.18, 1.2, 1.0, .34, .14, 2.0, .20, .0, .3],
    [.30, -5., .40, .52, .95, .20, .30, .5, 1.],
    [.46, -12, .40, .54, 1.0, .75, .20, 1.6, .5],
    [.60, -9., .42, .54, 1.0, .62, .26, 1.4, .5],
    [.74, -3., .70, .50, .60, .22, .30, .5, 2.],
    [.86, 1.0, 1.0, .36, .15, 1.8, .20, .0, .4],
    [1.0, 5.5, 1.0, .56, .28, 4.4, .15, .0, .0]])


def turn_sky(d, k):
    """The sky wheels round the celestial pole (north is to his left): 50 degrees over the crossing, fastest at midnight."""
    a = -math.radians(50) * (float(ss(.10, .95, k)) - .5)
    n = np.array([0., .80, .60])
    d = np.asarray(d, float)
    return d * math.cos(a) + np.cross(n, d) * math.sin(a) + np.outer(d @ n, n).reshape(d.shape) * (1 - math.cos(a))


def set_time(h, k):
    v = [float(np.interp(k, K[:, 0], K[:, j])) for j in range(K.shape[1])]
    el = math.radians(v[1])
    material_time = bpy.data.materials['clouds'].node_tree.nodes['time']
    material_time.outputs[0].default_value = k * 2.2
    mv = turn_sky(sun_vec(*MOON), k)
    h['disc'].location = mv * 26000
    az = math.radians(4) if k > .52 else math.pi - .2
    h['sky'].sun_elevation, h['sky'].sun_rotation = el, math.pi / 2 - az
    d = (mv + [0, 0, .06]) if v[1] < -1.5 else sun_vec(az, max(el, .012))
    h['lamp'].rotation_quaternion = Vector(d).to_track_quat('Z', 'Y')
    h['lamp'].data.color, h['lamp'].data.energy = v[2:5], v[5]
    h['bg'].inputs[1].default_value = v[6]
    h['star'].inputs[1].default_value = 0.
    h['night'].outputs[0].default_value = .9 * float(np.clip(v[7], 0, 1))
    h['moon'].inputs[1].default_value = v[8]
