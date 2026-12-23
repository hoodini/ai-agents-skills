"""blender -b -P render.py -- BUILD_DIR WORLD FRAMES [SPP] [SCALE] [OUTDIR]
WORLD 0 Honolulu, 1 above the clouds, 2 New York. FRAMES: 'all', 'a-b/step' or a comma list. Each frame becomes layers: w (world),
b (the bird over an alpha), d (distance without steam). Finished frames are skipped. 'world' instead of a number writes world.npz."""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
A = sys.argv[sys.argv.index('--') + 1:]
B_ = A[0]
SPP = [96, 30, 112]


def write_world():
    import hawaii as H, nyc as N
    x = np.linspace(-500, 6000, 6501)
    np.savez(B_ + '/world.npz', perch=np.array(H.perch()), cx=x, cy=H.coast(x), ledge=np.array(N.LEDGE))
    print('@@ world written', flush=True)


class Film:
    def __init__(s, world, spp, scale):
        import logan, macaw
        s.world, s.T = world, dict(np.load(B_ + '/track.npz'))
        T = s.T
        M, m = T['turn'][world], T['move'][world]
        s.eye = T['eye'] @ M.T + m
        s.head, s.body = np.einsum('ij,nkjl->nkil', M, T['head']), np.einsum('ij,nkjl->nkil', M, T['body'])
        s.sc = reset(spp, int(1920 * scale), int(1080 * scale))
        s.cars = []
        if world == 0:
            import hawaii as H
            s.H, s.sea = H, H.build(1)
        elif world == 1:
            import crossing as C
            s.C, s.clouds = C, C.build()
        else:
            import nyc as N
            s.N, s.cars = N, N.city(4)
        s.cam = camera()
        s.L = logan.Logan()
        s.W = macaw.Whole(s.L.wo)
        s.mine = [*s.L.wo.values(), s.L.bk, s.L.breast, *s.L.feet.values()]
        s.own = {o.name for o in [*s.mine, *s.W.o]}
        s.rest = [o for o in s.sc.objects if o.name not in s.own and o.type == 'MESH']
        s.smoke = [o for o in s.rest if o.name.startswith('steam')]
        if world == 2:                             # sunlight thrown back by the glass, falling on him alone
            L = bpy.data.lights.new('bounce', 'SUN')
            L.angle, L.color, L.specular_factor = .25, (1., .80, .60), 0.
            s.bounce = obj(L, 'bounce')
            s.bounce.rotation_mode = 'QUATERNION'
            s.bounce.rotation_quaternion = Vector((.42, .80, .42)).to_track_quat('Z', 'Y')
            col = bpy.data.collections.new('him')
            for n in s.own:
                col.objects.link(bpy.data.objects[n])
            s.bounce.light_linking.receiver_collection = s.bounce.light_linking.blocker_collection = col
        s.R0 = Matrix(((0, 0, -1), (-1, 0, 0), (0, 1, 0)))        # camera axes in the head frame
        s.sc.view_layers[0].use_pass_mist = True
        f = s.sc.render.image_settings
        if hasattr(f, 'media_type'):
            f.media_type = 'MULTI_LAYER_IMAGE'
        f.file_format, f.color_depth, f.exr_codec = 'OPEN_EXR_MULTILAYER', '16', 'DWAA'
        s.sc.render.use_file_extension = False

    def set(s, i):
        import bird as B
        T, t = s.T, i / float(s.T['fps'])
        s.cam.animation_data_clear()
        q0 = None
        for j, u in enumerate((-.15, 0, .15)):
            q = (Matrix(s.head[i, j]) @ s.R0).to_quaternion()
            if q0 and q.dot(q0) < 0:
                q.negate()
            q0 = q
            s.cam.location, s.cam.rotation_quaternion = s.eye[i, j], q
            s.cam.keyframe_insert('location', frame=i + u)
            s.cam.keyframe_insert('rotation_quaternion', frame=i + u)
        fo = float(T['focus'][i, 1])
        s.cam.data.dof.focus_distance, s.cam.data.dof.aperture_fstop = fo, 14.
        arms = [{k: B.arm(float(T['phase'][i, j]), float(T['amp'][i, j])) for k in (1, -1)} for j in range(3)]
        s.L.set(s.eye[i], s.head[i], s.body[i], arms, .30 / 30 / 2)
        s.on = bool(T['wings'][i, 1] > .5)
        s.standing = bool(T['planted'][i, 1] > .5)
        s.L.stand(t, s.eye[i, 1], s.body[i, 1], s.world, s.standing)
        s.W.set(i, s.eye[i], s.body[i])
        if s.world == 0:
            s.sea.set(t)
            s.H.animate(t, s.sea.pod)
        elif s.world == 1:
            s.C.set_time(s.clouds, (t - T['seam'][0]) / (T['seam'][1] - T['seam'][0]))
        else:
            s.N.set_steam(t - 18)
            s.bounce.data.energy = 3. * float(ss(24.7, 25.1, t) * (1 - ss(26.0, 26.4, t)))
            for o, v in s.cars:
                o.location.x = v * (t - 22)
        s.sc.cycles.seed = i * 7 + 1
        s.sc.frame_set(i)

    def layer(s, q, path, spp):
        """q: 'w' the world without him, 'b' only him, 'd' distance."""
        r = s.sc.render
        for o in s.mine:
            o.visible_camera = q == 'b'
        for o in s.L.wo.values():
            o.hide_render = not s.on
        for o in s.W.o:                            # his own unseen head must not shade the beak and wings he sees
            o.hide_render = bool(q == 'b' or s.standing)
        for o in s.rest:
            o.visible_camera = q != 'b'
        for o in s.smoke:
            o.hide_render = q != 'w'
        r.film_transparent = q == 'b'
        r.image_settings.color_mode = 'RGBA' if q == 'b' else 'RGB'
        half = s.world == 1 and q == 'w'           # clouds are soft: half size is enough
        r.resolution_percentage = 50 if half else 100
        if s.world == 1:
            bpy.data.objects['deck'].hide_render = q == 'b'
        s.sc.cycles.samples = {'w': spp, 'b': max(16, int(spp * (2.2 if s.world == 1 else .75))), 'd': 12}[q]
        r.filepath = path + '.part.exr'
        bpy.ops.render.render(write_still=True)
        os.replace(path + '.part.exr', path)


def main():
    w = int(A[1])
    T = np.load(B_ + '/track.npz')
    lo, hi = T['range'][w]
    if A[2] == 'all':
        ids = [i for q in ((0,), (2,), (1, 3)) for i in range(lo, hi) if (i - lo) % 4 in q]
    elif '-' in A[2]:
        a, st = (A[2].split('/') + ['1'])[:2]
        a, b = map(int, a.split('-'))
        ids = range(a, b + 1, int(st))
    else:
        ids = [int(v) for v in A[2].split(',')]
    spp = int(A[3]) if len(A) > 3 and int(A[3]) else SPP[w]
    scale = float(A[4]) if len(A) > 4 else 1.
    out = A[5] if len(A) > 5 else B_ + '/exr'
    os.makedirs(out, exist_ok=True)
    todo = [i for i in ids if lo <= i < hi and not os.path.exists(f'{out}/ok{w}_{i:04d}')]
    if not todo:
        return
    t0 = time.time()
    F = Film(w, spp, scale)
    print('@@ world %d built in %.0fs' % (w, time.time() - t0), flush=True)
    t0 = time.time()
    for n, i in enumerate(todo):
        F.set(i)
        for q in ('w', 'b', 'd') if F.smoke else ('w', 'b'):
            F.layer(q, f'{out}/{q}{w}_{i:04d}.exr', spp)
        open(f'{out}/ok{w}_{i:04d}', 'w').close()
        print(f'@@ {i} {n + 1}/{len(todo)} avg {(time.time() - t0) / (n + 1):.1f}s', flush=True)


if __name__ == '__main__':
    write_world() if A[1] == 'world' else main()
