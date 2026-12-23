"""python grade.py BUILD_DIR EXR_DIR OUT_DIR FRAMES [PROCS]    linear layers -> finished PNG.
Each world is hazed and exposed on its own; inside a cloud the two are cross-faded. The cloud is a density field in the flight frame,
marched along every view ray, so it has parallax, hides things by distance and is the same cloud on both sides of a seam."""
import sys, os
import numpy as np, cv2, OpenEXR, numba as nb
B = sys.argv[1] if len(sys.argv) > 1 else '../build'
T = dict(np.load(B + '/track.npz'))
L = np.load(B + '/agx.npz')
WLD = dict(np.load(B + '/world.npz'))
FPS = int(T['fps'])
LENS = 18.5


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def sun(az, el):
    az, el = np.radians(az), np.radians(el)
    return np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])


AIR = [dict(b=2.6e-5, h=900, amb=(.38, .60, .95), sunc=(2.0, 1.62, 1.10), s=sun(154, 25), disc=1500., rays=.42),
       None,
       dict(b=4.2e-4, h=170, amb=(.17, .21, .29), sunc=(2.3, 1.45, .80), s=sun(.9, 6.5), disc=170., rays=.08)]


def read(p):
    c = m = a = None
    for part in OpenEXR.File(p).parts:
        for name, ch in part.channels.items():
            full = part.name() + '.' + name
            x = np.asarray(ch.pixels, np.float32)
            if 'Combined' in full:
                c = x[..., :3]
                a = x[..., 3] if x.shape[-1] > 3 else a
            elif 'Mist' in full:
                m = x if x.ndim == 2 else x[..., 0]
    return np.nan_to_num(c, posinf=2000).clip(0, 5000), m, a


def rays(w, h, R):
    k = 2 * LENS / 36 * w
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    X, Y = x + .5 - w / 2, h / 2 - y - .5
    r = np.hypot(X, Y) + 1e-6
    s = r / k
    c = np.sqrt(np.maximum(1 - s * s, 0))
    f, side = 1 - 2 * s * s, 2 * s * c
    return (f[..., None] * R[:, 0] - (side * X / r)[..., None] * R[:, 1] + (side * Y / r)[..., None] * R[:, 2]).astype(np.float32)


def hg(c, g):
    return (1 - g * g) / (1 + g * g - 2 * g * c) ** 1.5


def haze(c, m, d, eye, air):
    dist = m * 20000.
    sky = m > .9995
    z0, dz, H = max(eye[2], 0), d[..., 2], air['h']
    q = np.where(np.abs(dz) < 1e-4, 1e-4, dz) * dist / H
    tau = air['b'] * np.exp(-z0 / H) * dist * np.where(np.abs(q) < 1e-3, 1, (1 - np.exp(-np.clip(q, -30, 30))) / np.where(q == 0, 1, q))
    tau = np.where(sky, air['b'] * np.exp(-z0 / H) * H * 1.5 * np.exp(-np.maximum(dz, 0) * 9), np.minimum(tau, 8))
    tr = np.exp(-tau)[..., None].astype(np.float32)
    cs = d @ air['s'].astype(np.float32)
    lit = np.array(air['amb'], np.float32) + np.array(air['sunc'], np.float32) * (.050 * hg(cs, .72) + .02 * hg(cs, .2))[..., None]
    ang = np.arccos(np.clip(cs, -1, 1))
    disc = np.where(sky, 1 - ss(np.radians(.27), np.radians(.42), ang), 0)[..., None]
    return c * tr + lit * (1 - tr) + disc * np.array(air['sunc'], np.float32) * air['disc']


def shafts(c, m, d, air, R):
    """Light shafts: open sky near the sun, smeared away from it. Leaves, masts and towers cut them into beams."""
    v = air['s'] @ R                               # sun in the head frame: forward, left, up
    if v[0] < .12:
        return c
    h, w = c.shape[:2]
    q = 4
    hh, ww = h // q, w // q
    sky = cv2.resize((m > .9995).astype(np.float32), (ww, hh), interpolation=cv2.INTER_AREA)
    ang = np.arccos(np.clip(cv2.resize(d, (ww, hh), interpolation=cv2.INTER_AREA) @ air['s'].astype(np.float32), -1, 1))
    src = sky * (np.exp(-(ang / .075) ** 2) * 1.0 + .16 * np.exp(-(ang / .24) ** 2))
    r = 2 * LENS / 36 * ww * np.sqrt((1 - v[0]) / 2)
    s = np.hypot(v[1], v[2]) + 1e-9
    X, Y = ww / 2 - r * v[1] / s, hh / 2 - r * v[2] / s
    a = src
    for step in (.012, .05, .19):                  # three passes of eight taps reach most of the way across the frame
        acc = np.zeros_like(a)
        for k in range(8):
            z = 1 - step * k
            acc += cv2.warpAffine(a, np.float32([[z, 0, X * (1 - z)], [0, z, Y * (1 - z)]]), (ww, hh), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP) * .93 ** k
        a = acc / 6.2
    a = cv2.resize(a, (w, h), interpolation=cv2.INTER_CUBIC).clip(0)
    return c + a[..., None] * np.array(air['sunc'], np.float32) * air['rays'] * float(ss(.12, .5, v[0]))


def _h(a, b, c):
    n = (a.astype(np.int64) * 374761393 + b.astype(np.int64) * 668265263 + c.astype(np.int64) * 2147483647) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFF) / 16777215.


def glitter(c, m, d, eye, air, t):
    """Sun on water: every small facet that happens to mirror the sun flashes. The odds come from the slope it would need."""
    P = eye + d.astype(np.float64) * (m * 20000.)[..., None]
    wet = (np.abs(P[..., 2]) < 1.3) & (m < .9995) & (P[..., 1] > np.interp(P[..., 0], WLD['cx'], WLD['cy']) + 1.5)
    if not wet.any():
        return c
    y, x = np.nonzero(wet)
    p, v, dist = P[y, x], d[y, x], m[y, x] * 20000.
    h = air['s'] - v
    sl = np.hypot(h[:, 0], h[:, 1]) / np.maximum(h[:, 2], 1e-3)
    size = 2. ** np.round(np.log2(np.maximum(dist * .0019, .010)))
    a, b, l = np.floor(p[:, 0] / size), np.floor(p[:, 1] / size), np.round(np.log2(size)) + 64
    ph = _h(a, b, l)
    tick = np.floor(t * 11 + ph * 7)
    r = _h(a + 17 * tick, b - 5 * tick, l)
    odds = .085 * np.exp(-sl ** 2 / (2 * .19 ** 2)) + .010 * np.exp(-sl ** 2 / (2 * .42 ** 2))
    on = r < odds
    f = np.sin(np.pi * ((t * 11 + ph * 7) % 1.)) ** 2
    amp = (4. + 60. * _h(b, a, l + tick) ** 5) * f * np.minimum(1, 26 / dist) ** .35
    lay = np.zeros(c.shape[:2], np.float32)
    lay[y[on], x[on]] = amp[on]
    lay = cv2.GaussianBlur(lay, (0, 0), .55 * c.shape[1] / 1920 + .15)
    return c + lay[..., None] * np.array([1., .90, .74], np.float32) * 2.2


# ------------------------------------------------------------ the cloud he flies through
def _tile(n=96, seed=4):
    g = np.random.default_rng(seed)
    f = np.fft.fftfreq(n) * n
    r = np.sqrt(f[:, None, None] ** 2 + f[None, :, None] ** 2 + f[None, None, :] ** 2)
    x = np.real(np.fft.ifftn(np.fft.fftn(g.normal(size=(n, n, n))) * np.where(r > 0, np.maximum(r, 1.) ** -1.75, 0)))
    return (x / x.std()).astype(np.float32)


NOI = None


@nb.njit(fastmath=True)
def _n(t, x, y, z):
    n = t.shape[0]
    fx, fy, fz = np.floor(x), np.floor(y), np.floor(z)
    a, b, c = x - fx, y - fy, z - fz
    i, j, k = int(fx) % n, int(fy) % n, int(fz) % n
    i1, j1, k1 = (i + 1) % n, (j + 1) % n, (k + 1) % n
    p = (t[i, j, k] * (1 - a) + t[i1, j, k] * a) * (1 - b) + (t[i, j1, k] * (1 - a) + t[i1, j1, k] * a) * b
    q = (t[i, j, k1] * (1 - a) + t[i1, j, k1] * a) * (1 - b) + (t[i, j1, k1] * (1 - a) + t[i1, j1, k1] * a) * b
    return p * (1 - c) + q * c


@nb.njit(fastmath=True)
def _dens(t, C, x, y, z):
    """Density per metre. C: the two cloud centres."""
    best = 0.
    for s in range(C.shape[0]):
        a, b, c = (x - C[s, 0]) / 34., (y - C[s, 1]) / 52., (z - C[s, 2]) / 27.
        r = np.sqrt(a * a + b * b + c * c)
        if r < 1.9:
            e = 1.18 - r + .36 * _n(t, x * .8 + 40 * s, y * .8, z * .9) + .13 * _n(t, x * 3.1, y * 3.1, z * 3.1)
            if e > best:
                best = e
    return min(best, 1.) ** 1.6 * .32


@nb.njit(fastmath=True, parallel=False)
def march(d, dist, e, C, t, sun, seed):
    """Per pixel: light gathered (share of full sun, share of sky) and what is left of the view."""
    h, w = dist.shape
    out = np.zeros((h, w, 4), np.float32)
    np.random.seed(seed)
    for y in range(h):
        for x in range(w):
            dx, dy, dz = d[y, x, 0], d[y, x, 1], d[y, x, 2]
            t0, t1 = 1e9, 0.
            for s in range(C.shape[0]):            # only where the ray meets a cloud's bounding ellipsoid
                ax, ay, az = dx / 34., dy / 52., dz / 27.
                bx, by, bz = (e[0] - C[s, 0]) / 34., (e[1] - C[s, 1]) / 52., (e[2] - C[s, 2]) / 27.
                A = ax * ax + ay * ay + az * az
                Bq = ax * bx + ay * by + az * bz
                D = Bq * Bq - A * (bx * bx + by * by + bz * bz - 3.6)
                if D > 0:
                    q = np.sqrt(D)
                    if (-Bq + q) / A > 0:
                        t0, t1 = min(t0, max((-Bq - q) / A, 0.)), max(t1, (-Bq + q) / A)
            t1 = min(t1, dist[y, x])
            tr, S, Q = 1., 0., 0.
            if t1 > t0:
                p = t0 + .0
                st = .9
                p += np.random.random() * st
                while p < t1 and tr > .012:
                    X, Y, Z = e[0] + dx * p, e[1] + dy * p, e[2] + dz * p
                    r = _dens(t, C, X, Y, Z)
                    if r > 0:
                        o = 0.
                        for k in range(3):
                            u = 4. + 9. * k
                            o += _dens(t, C, X + sun[0] * u, Y + sun[1] * u, Z + sun[2] * u) * 9.
                        a = 1 - np.exp(-r * st)
                        S += tr * a * (np.exp(-o) * .75 + .25 * np.exp(-o * .22))
                        Q += tr * a
                        tr *= 1 - a
                    p += st
                    st = min(st * 1.035, 5.)
            out[y, x, 0], out[y, x, 1], out[y, x, 2], out[y, x, 3] = S, Q, tr, min(t0, 1e4)
    return out


def veil(c, m, i, ray, sd):
    """c is already exposed. Colours are display-referred so that the cloud never jumps where exposure does."""
    global NOI
    t = i / FPS
    e = T['eye'][i, 1]
    if min(np.linalg.norm(e - q) for q in T['cloud']) > 420:
        return c, None
    if NOI is None:
        NOI = _tile()
    h, w = c.shape[:2]
    k = 3
    d2 = cv2.resize(ray, (w // k, h // k), interpolation=cv2.INTER_AREA)
    z = np.full((h // k, w // k), 1e6, np.float32) if m is None else cv2.dilate(cv2.resize(np.where(m > .9995, 1e6, m * 20000.).astype(np.float32), (w // k, h // k), interpolation=cv2.INTER_NEAREST), np.ones((3, 3)))
    C = T['cloud'].astype(np.float64).copy()
    C[1, 2] -= 400. * float(1 - ss(14.6, 15.4, t))      # the second cloud has not formed yet
    a = march(d2.astype(np.float64), z.astype(np.float64), e.astype(np.float64), C, NOI, sd.astype(np.float64), i)
    t0 = cv2.resize(cv2.erode(a[..., 3], np.ones((3, 3))), (w, h), interpolation=cv2.INTER_LINEAR)
    a = cv2.resize(cv2.GaussianBlur(a[..., :3], (0, 0), 1.1), (w, h), interpolation=cv2.INTER_CUBIC)
    if m is not None:                              # leaves and masts nearer than the cloud stay in front of it, pixel by pixel
        dm = m * 20000.
        N, F = cv2.erode(dm, np.ones((5, 5))), cv2.dilate(dm, np.ones((5, 5)))
        part = (N < t0) & (F > t0 + 6)             # an edge between leaf and sky: use how much of the pixel is sky
        far = np.where(part, np.clip((dm - N) / np.maximum(F - N, 1e-3), 0, 1), np.clip((dm - t0) / 6., 0, 1))[..., None]
        a = a * far + np.array([0, 0, 1.], np.float32) * (1 - far)
    lerp = lambda K: np.array([np.interp(t, (9.5, 11.2, 12.2, 13.2, 15.2, 16.6, 17.4, 19.5), v) for v in zip(*K)], np.float32)
    sunc = lerp([(2.1, 2.0, 1.85), (1.7, 1.45, 1.2), (.8, .5, .34), (.05, .07, .13), (.05, .07, .13), (1.0, .62, .40), (1.5, 1.02, .68), (1.6, 1.05, .64)])
    skyc = lerp([(.52, .66, .86), (.44, .50, .60), (.16, .17, .24), (.030, .050, .110), (.030, .050, .110), (.17, .18, .25), (.30, .32, .40), (.24, .29, .39)])
    cs = ray @ sd.astype(np.float32)
    ph = (.75 + .16 * hg(cs, .55))[..., None]
    return c * ((a[..., 2:3] - .02) / .98).clip(0, 1) + a[..., 0:1] * sunc * ph + a[..., 1:2] * skyc * (.85 + .25 * ray[..., 2:3]), a[..., 2]


_psf = {}


def glare(c):
    h, w = c.shape[0] // 2, c.shape[1] // 2
    s = cv2.resize(c, (w, h), interpolation=cv2.INTER_AREA)
    k = w / 960
    out = .014 * cv2.GaussianBlur(np.minimum(s, 40), (0, 0), 1.8 * k) + .009 * cv2.GaussianBlur(np.minimum(s, 40), (0, 0), 8 * k)
    q = cv2.resize(np.minimum(s, 40), (w // 8, h // 8), interpolation=cv2.INTER_AREA)
    out += .009 * cv2.resize(cv2.GaussianBlur(q, (0, 0), 7 * k) + cv2.GaussianBlur(q, (0, 0), 26 * k), (w, h))
    hot = np.maximum(s - 14, 0)
    if hot.max() > 0:
        if (h, w) not in _psf:
            y, x = np.mgrid[0:2 * h, 0:2 * w].astype(np.float32)
            y -= h
            x -= w
            r2, a = (x * x + y * y) / k ** 2, np.arctan2(y, x)
            g = np.random.default_rng(8)
            ray = sum(np.cos(n * a + g.uniform(0, 6.28)) * g.uniform(.4, 1) for n in (9, 14, 23, 37, 58, 91))
            p = .013 / (r2 + 40) * np.exp(.42 * ray * np.clip(np.sqrt(r2) / 18, 0, 1)) * np.exp(-np.sqrt(r2) / 330) / k ** 2
            _psf[h, w] = np.fft.rfft2(np.fft.ifftshift(p))
        for j in range(3):
            out[..., j] += np.fft.irfft2(np.fft.rfft2(hot[..., j], (2 * h, 2 * w)) * _psf[h, w], (2 * h, 2 * w))[:h, :w].clip(0)
    return c * .97 + cv2.resize(out.astype(np.float32), (c.shape[1], c.shape[0]), interpolation=cv2.INTER_LINEAR)


def agx(c):
    lut, lo, hi = L['lut'], float(L['lo']), float(L['hi'])
    n = lut.shape[0]
    v = np.clip((np.log2(np.maximum(c, 2. ** lo)) - lo) / (hi - lo) * (n - 1), 0, n - 1.001)
    i = v.astype(np.int32)
    f = (v - i).astype(np.float32)
    out = np.zeros_like(c, np.float32)
    for a in (0, 1):
        for b in (0, 1):
            for g in (0, 1):
                w = (f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 2] if g else 1 - f[..., 2])
                out += w[..., None] * lut[i[..., 0] + a, i[..., 1] + b, i[..., 2] + g]
    return out


# ------------------------------------------------------------ stars, drawn after denoising so that they stay points
_g = np.random.default_rng(77)
_sd = _g.normal(size=(5200, 3))
_sd = _sd[_sd[:, 2] > 0]
_sd /= np.linalg.norm(_sd, axis=1, keepdims=True)
_sm = np.minimum(.040 * (1 - _g.random(len(_sd))) ** -.85, 3.)
_sc = np.array([1., .93, .85]) + _g.random((len(_sd), 1)) * np.array([-.25, 0, .35])


def _turn(d, k):
    a = -np.radians(50) * (ss(.10, .95, k) - .5)
    n = np.array([0., .80, .60])
    return d * np.cos(a) + np.cross(n, d) * np.sin(a) + np.outer(d @ n, n) * (1 - np.cos(a))


def stars(c, i, R):
    """Time-lapse: the shutter stays open, so every star draws an arc round the pole."""
    k0 = (i / FPS - T['seam'][0]) / (T['seam'][1] - T['seam'][0])
    vis = float(np.interp(k0, (.24, .40, .62, .78), (0, 1, 1, 0)))
    if vis <= 0:
        return c
    h, w = c.shape[:2]
    q = w / 1920
    K = 2 * LENS / 36 * w
    lay = np.zeros_like(c)
    n = 14
    pts = []
    for j in range(n):
        v = _turn(_sd, k0 - .085 * j / (n - 1))
        z = v[:, 2]
        v = v @ R
        r = K * np.sqrt(np.maximum((1 - v[:, 0]) / 2, 0))
        s = np.hypot(v[:, 1], v[:, 2]) + 1e-9
        pts.append(np.stack([w / 2 - r * v[:, 1] / s, h / 2 - r * v[:, 2] / s, z], 1))
    pts = np.array(pts)
    lum = vis * _sm * (.85 + .15 * np.sin(i * 33. / FPS + np.arange(len(_sd)) * 7.))
    for s in range(len(_sd)):
        p = pts[:, s]
        if lum[s] < .035 or p[0, 0] < -60 or p[0, 0] > w + 60 or p[0, 1] < -60 or p[0, 1] > h or p[0, 2] < .02:
            continue
        col = _sc[s] * float(min(lum[s], 1.6)) * float(ss(.02, .2, p[0, 2]))
        for j in range(n - 1):
            f = (1 - j / (n - 1)) ** 1.6 * .42
            cv2.line(lay, tuple(int(v * 16) for v in p[j, :2]), tuple(int(v * 16) for v in p[j + 1, :2]), tuple(float(v * f) for v in col), 1, cv2.LINE_AA, 4)
        x, y = p[0, :2]
        if 3 < x < w - 4 and 3 < y < h - 4:
            x0, y0 = int(x), int(y)
            yy, xx = np.mgrid[y0 - 3:y0 + 4, x0 - 3:x0 + 4]
            sg = (.60 + .12 * min(lum[s], 3)) * q + .22
            lay[y0 - 3:y0 + 4, x0 - 3:x0 + 4] += (np.exp(-((xx + .5 - x) ** 2 + (yy + .5 - y) ** 2) / (2 * sg * sg)))[..., None] * col
    return c + lay.astype(np.float32)


SUNS = [(9.5, sun(154 - 180, 25)), (11.2, sun(-60, 22)), (12.4, sun(-160, 8)), (16.4, sun(10, 6)), (17.4, sun(4, 9)), (19.5, sun(.9, 6.5))]


def world(d, i, w):
    """One world's picture, exposed, with the cloud in front of it and the bird on top."""
    c, m, _ = read(f'{d}/w{w}_{i:04d}.exr')
    if os.path.exists(f'{d}/d{w}_{i:04d}.exr'):    # steam scatters the distance channel: take it from a pass without steam
        m = read(f'{d}/d{w}_{i:04d}.exr')[1]
    b, _, a = read(f'{d}/b{w}_{i:04d}.exr')
    h, wd = b.shape[:2]
    if c.shape[:2] != (h, wd):
        c = cv2.resize(c, (wd, h), interpolation=cv2.INTER_LINEAR)
    M, mv = T['turn'][w], T['move'][w]
    Rv = T['head'][i, 1]
    if w == 1:
        c = stars(c, i, M @ Rv)
        m = None
    else:
        rw, ew = rays(wd, h, M @ Rv), T['eye'][i, 1] @ M.T + mv
        if w == 0:
            c = glitter(c, m, rw, ew, AIR[0], i / FPS)
        c = haze(c, m, rw, ew, AIR[w])
        c = shafts(c, m, rw, AIR[w], M @ Rv)
    e = 2. ** float(T[f'ev{w}'][i, 1])
    t = i / FPS
    sd = np.array([np.interp(t, [q[0] for q in SUNS], [q[1][k] for q in SUNS]) for k in range(3)])
    sd /= np.linalg.norm(sd)
    ray = rays(wd, h, Rv)
    c, left = veil(c * e, m, i, ray, sd)
    if left is not None:                           # deep in cloud his own wings go soft and pale too
        fog = float(np.clip(1 - np.median(left) * 1.4, 0, 1)) * .22
        b = b * (1 - fog) + a[..., None] * np.array([.42, .44, .48], np.float32) / e * fog
    return c * (1 - a[..., None]) + b * e


def finish(d, i):
    W = [w for w in range(3) if T['range'][w][0] <= i < T['range'][w][1] and os.path.exists(f'{d}/b{w}_{i:04d}.exr')]
    c = world(d, i, W[0])
    if len(W) == 2:
        k = float(ss(-6.5, 6.5, (i - T['seam'][W[0]] * FPS) * 30 / FPS))
        c = c * (1 - k) + world(d, i, W[1]) * k
    h, w = c.shape[:2]
    c = glare(c.astype(np.float32))
    x = agx(c.astype(np.float32))
    g = (x @ np.array([.2627, .678, .0593], np.float32))[..., None]
    x = g + (x - g) * 1.08
    x = x + .020 * np.sin(2 * np.pi * (np.clip(x, 0, 1) - .5))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.hypot((xx - w / 2) / w, (yy - h / 2) / h * .8) * 1.7
    x = x * (1 - .13 * ss(.5, 1.2, r))[..., None]
    n = cv2.GaussianBlur(np.random.default_rng(i).normal(size=(h, w, 1)).astype(np.float32), (0, 0), .6)
    x = x + (n / n.std())[..., None] * (.0018 + .0045 * np.sqrt(np.clip(g, 0, 1)) * (1 - .75 * np.clip(g, 0, 1)))
    return (np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)


def job(a):
    d, out, i = a
    cv2.setNumThreads(1)
    try:
        x = finish(d, i)
    except Exception as e:
        return i, repr(e)
    cv2.imwrite(f'{out}/p{i:04d}.png', x[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 2])
    return i, None


if __name__ == '__main__':
    from multiprocessing import get_context
    _, _, d, out, fr = sys.argv[:5]
    os.makedirs(out, exist_ok=True)
    ids = range(30 * FPS) if fr == 'all' else [int(v) for v in fr.split(',')]
    with get_context('spawn').Pool(int(sys.argv[5]) if len(sys.argv) > 5 else 6) as P:
        bad = [(i, e) for i, e in P.imap_unordered(job, [(d, out, i) for i in ids], chunksize=2) if e]
    print('finished', len(ids) - len(bad), 'failed', len(bad), bad[:4])
