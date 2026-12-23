"""python audio.py BUILD_DIR OUT.wav     Every sound computed with numpy, driven by the same track as the picture. No samples."""
import sys, wave
import numpy as np
from scipy.signal import fftconvolve
from scipy.ndimage import gaussian_filter1d
SR, DUR = 48000, 30.
N = int(SR * DUR)
t = np.arange(N) / SR
T = dict(np.load(sys.argv[1] + '/track.npz'))
FPS = int(T['fps'])
FT = np.arange(30 * FPS) / FPS


def tk(k, s=0):
    x = np.asarray(k, float)
    return np.interp(t, FT, gaussian_filter1d(x, s) if s else x)


def ss(a, b, x):
    q = np.clip((x - a) / (b - a), 0, 1)
    return q * q * (3 - 2 * q)


def filt(x, lo, hi, o=2):
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(np.fft.rfft(x) / np.sqrt((1 + (lo / np.maximum(f, 1)) ** (2 * o)) * (1 + (f / hi) ** (2 * o))), len(x))


def noise(n, seed, lo, hi, o=2):
    y = filt(np.random.default_rng(seed).normal(size=n), lo, hi, o)
    return y / y.std()


def slow(seed, f):
    m = int(DUR * f * 8) + 16
    y = gaussian_filter1d(np.random.default_rng(seed).normal(size=m), 3.)
    return np.interp(t * f * 8, np.arange(m), y / y.std())


def win(a, b, fi=.25, fo=.25):
    return ss(a - fi, a + fi, t) * (1 - ss(b - fo, b + fo, t))


mix = np.zeros((N, 2))
wet = np.zeros((N, 2))                               # what goes through the reverberation


def put(at, x, g=1., pan=0., send=.2):
    i = int(at * SR)
    n = min(len(x), N - i)
    if n <= 0 or i < 0:
        return
    s = np.stack([x[:n] * np.sqrt(.5 * (1 - pan)), x[:n] * np.sqrt(.5 * (1 + pan))], 1) * g
    mix[i:i + n] += s
    wet[i:i + n] += s * send


def bed(x, g, pan=0.):
    mix[:, 0] += x * g * np.sqrt(.5 * (1 - pan))
    mix[:, 1] += x * g * np.sqrt(.5 * (1 + pan))


# ------------------------------------------------------------ air over the head: level and brightness follow the airspeed
v = tk(T['speed'], 2)
k = np.clip(v / 62, 0, 1.1)
k = np.interp(np.arange(0, N, 480), np.arange(N), k)
k = np.interp(np.arange(N), np.arange(0, N, 480), gaussian_filter1d(k, 6))
for ch, sd in ((-1, 11), (1, 12)):
    low, mid, hi = noise(N, sd, 60, 300), noise(N, sd + 10, 300, 1400), noise(N, sd + 20, 1800, 6500)
    g = (.75 + .25 * slow(sd, 1.4))
    w = (low * .10 * k ** 1.2 + mid * .055 * k ** 1.6 * np.maximum(g, .1) + hi * .018 * k ** 2.4 * np.maximum(g, .1))
    mix[:, (ch + 1) // 2] += w

# ------------------------------------------------------------ wing beats: a soft thud of air on every downstroke, a flutter on the way up
ph, amp, on = T['phase'][:, 1], T['amp'][:, 1], T['wings'][:, 1] > .5
W_ = lambda x: float(np.interp(x, [0, 6, 12, 14.6, 17, 20.5, 26.2, 30], [0, 5, 11.2, 14.2, 17.4, 20.8, 27.2, 30.3]))     # old scene times -> the one take
for i in range(1, 30 * FPS):
    if not on[i] or amp[i] < .2:
        continue
    for at, kind in ((.12, 0), (.62, 1)):
        if np.floor(ph[i] - at) > np.floor(ph[i - 1] - at):
            f = (np.ceil(ph[i - 1] - at) - (ph[i - 1] - at)) / (ph[i] - ph[i - 1] + 1e-9)
            tm = (i - 1 + f) / FPS
            n = int((.20 if kind == 0 else .13) * SR)
            q = np.arange(n) / n
            env = np.sin(np.pi * q ** .55) ** 2
            for pan, s in ((-.7, 0), (.7, 1)):
                if kind == 0:
                    x = noise(n, i * 4 + s, 70, 520) * env + .35 * noise(n, i * 4 + s + 2, 900, 4200) * env * (.6 + .4 * np.sin(2 * np.pi * 95 * np.arange(n) / SR))
                    put(tm, x, .17 * amp[i], pan)
                else:
                    x = noise(n, i * 4 + s + 1, 1200, 5200) * env * (.5 + .5 * np.sin(2 * np.pi * 120 * np.arange(n) / SR))
                    put(tm, x, .038 * amp[i], pan)


# ------------------------------------------------------------ voices
def squawk(f0, f1, d, seed, rough=.6):
    """A macaw's scream: a rich, torn harmonic tone with a wide mouth resonance."""
    n = int(d * SR)
    q = np.arange(n) / n
    g = np.random.default_rng(seed)
    f = f0 * (1 - q) + f1 * q + f0 * .16 * np.sin(np.pi * q) + 18 * np.interp(q * 40, np.arange(41), g.normal(size=41))
    p = 2 * np.pi * np.cumsum(f) / SR
    x = sum(np.sin(h * p + g.uniform(0, 6)) / h ** .55 for h in range(1, 14))
    x = x * (1 - rough * .5 * (1 + np.sin(2 * np.pi * 74 * q * d + 2 * np.sin(2 * np.pi * 31 * q * d)))) + .9 * noise(n, seed, 1200, 6500)
    x = filt(x, 750, 3600, 1) + .6 * filt(x, 1500, 2600, 3)
    return x / np.abs(x).max() * np.clip(q / .06, 0, 1) * (1 - q) ** .45


def chirp(f0, f1, d, h2=.1):
    n = int(d * SR)
    q = np.arange(n) / n
    p = 2 * np.pi * np.cumsum(f0 + (f1 - f0) * q) / SR
    return (np.sin(p) + h2 * np.sin(2 * p)) * np.sin(np.pi * q) ** .7


put(2.66, squawk(620, 520, .42, 1), .20, .05, .5)
put(3.35, squawk(700, 560, .30, 2), .13, .0, .6)
put(20.6, squawk(640, 540, .34, 3), .15, .0, 1.4)
put(25.42, squawk(760, 900, .16, 4, .3), .09, -.4, 1.0)
put(25.70, squawk(780, 640, .20, 5, .4), .08, -.5, 1.2)
put(29.42, squawk(560, 470, .22, 6, .4), .055, .0, .9)

# ------------------------------------------------------------ Honolulu
g = np.random.default_rng(2)
hi = win(-1, 4.6, .3, .5)
bed(noise(N, 31, 900, 5200) * np.maximum(.4 + .5 * slow(31, .5), .05), .013 * 1, .5)
mix *= 1.
bed(noise(N, 32, 2500, 7500) * np.maximum(.3 + .6 * slow(32, .7), 0) * hi, .020, .45)      # dry grass at the rim
for a in np.arange(.1, 4.6, .5):                                                          # doves and mynahs down the slope
    p = g.uniform(-.8, .8)
    if g.random() < .5:
        for j in range(g.integers(2, 5)):
            put(a + j * .13, chirp(g.uniform(1900, 3400), g.uniform(1700, 3900), .09), .016, p, 1.)
    else:
        for j in range(3):
            put(a + j * .19, chirp(620, 560, .15, .25), .018, p, 1.)
surf = np.zeros(N)
for a in np.arange(-3, 13, 2.6):                                                           # waves breaking and running up the sand
    q = t - a - g.uniform(0, .6)
    surf += np.where(q > 0, (1 - np.exp(-np.maximum(q, 0) / .5)) * np.exp(-np.maximum(q, 0) / 1.5), 0)
sea = win(-1, 10.6, .4, .5) * (.22 + .78 * win(4.9, 9.6, .5, .7))
for c, sd in ((-.6, 41), (.6, 42)):
    bed((noise(N, sd, 90, 900) * .7 + noise(N, sd + 5, 900, 6500) * .5) * (surf + .25) * sea, .060, c)
rust = np.exp(-((t - 3.75) / .38) ** 2)
bed(noise(N, 51, 1800, 9000) * rust * (.6 + .4 * np.sin(2 * np.pi * 23 * t)), .11, .3)     # through the palms

# ------------------------------------------------------------ the crossing: inside the cloud, then stars
cl = np.maximum(win(10.4, 12.0, .3, .3), win(16.5, 17.9, .3, .3))
for c, sd in ((-1, 61), (1, 62)):
    bed(noise(N, sd, 120, 1500, 1) * cl, .055, c * .8)


def pad(f, a, b, g_, pan, seed, bright=5, fi=.9, fo=1.1):
    r = np.random.default_rng(seed)
    e = win(W_(a) if a > .7 else -1., W_(b), fi, fo)
    x = np.zeros(N)
    for d in (-.0035, 0, .0041):
        for h in range(1, bright + 1):
            x += np.sin(2 * np.pi * f * h * (1 + d) * t + r.uniform(0, 6.28) + .6 * np.sin(2 * np.pi * .23 * t + r.uniform(0, 6))) / h ** 1.7
    s = np.stack([x * e * np.sqrt(.5 * (1 - pan)), x * e * np.sqrt(.5 * (1 + pan))], 1) * g_
    mix[:] += s
    wet[:] += s * .8


nt = lambda m: 440 * 2 ** ((m - 69) / 12)
# a slow harmony that carries the journey: warm open fifths at home, suspended over the ocean at night, opening out at sunrise
for m, a, b, l, p in ((38, .6, 5.8, .8, 0), (45, .9, 5.8, .6, -.3), (54, 2.6, 5.8, .30, .3), (57, 3.4, 5.8, .26, -.2),
                      (43, 6., 11.8, .8, 0), (50, 6., 11.8, .55, .3), (59, 6.3, 11.8, .30, -.3), (62, 6.6, 11.8, .24, .2), (66, 9., 11.8, .15, -.4),
                      (35, 12., 14.6, .9, 0), (47, 12.1, 14.6, .5, .2), (54, 12.3, 14.6, .36, -.3), (61, 12.9, 14.8, .22, .4), (66, 13.2, 14.8, .16, -.4),
                      (40, 14.6, 17., .9, 0), (47, 14.7, 17., .5, -.2), (56, 14.9, 17., .34, .3), (59, 15.1, 17., .26, -.3), (68, 15.4, 17., .16, .3),
                      (38, 17., 20.4, 1., 0), (45, 17., 20.4, .6, .2), (54, 17., 20.4, .42, -.3), (57, 17.1, 20.4, .34, .3), (66, 17.4, 20.4, .22, -.2), (69, 18., 20.4, .16, .4),
                      (43, 20.6, 26., .7, 0), (50, 20.6, 26., .45, .2), (57, 20.8, 26., .26, -.3), (62, 21.5, 26., .22, .3), (66, 24.8, 26.1, .30, -.2),
                      (38, 26.4, 29.6, 1., 0), (45, 26.4, 29.6, .6, -.2), (57, 26.7, 29.6, .34, .3), (62, 27.4, 29.6, .28, -.3), (66, 28.3, 29.6, .26, .2), (74, 28.6, 29.6, .12, .4)):
    pad(nt(m), a, b, .0135 * l, p, m * 3 + int(a), 6 if m < 55 else 3, .5, .45)


def bell(m, at, g_, pan):
    n = int(3.2 * SR)
    q = np.arange(n) / SR
    f = nt(m)
    put(at, sum(np.sin(2 * np.pi * f * h * q) * a * np.exp(-q / d) for h, a, d in ((1, 1, 1.1), (2.01, .35, .6), (3.02, .16, .35), (5.4, .05, .12))) * (1 - np.exp(-q / .004)), g_, pan, 1.6)


for i, (m, a) in enumerate(((78, 12.9), (73, 13.25), (85, 13.6), (80, 13.95), (78, 14.3), (75, 14.65), (80, 15.0), (83, 15.35), (87, 15.8), (81, 17.35), (78, 18.4), (81, 19.4), (81, 28.55), (86, 28.95), (90, 29.35))):
    bell(m, W_(a), .016, -.6 if i % 2 else .6)


# ------------------------------------------------------------ New York
def horn(f, d, seed):
    n = int(d * SR)
    q = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * h * q + h) / h ** .8 for h in range(1, 9))
    return filt(x, 100, 1500) * (1 - np.exp(-q / .08)) * ss(d, d - .25, q)


put(18.6, horn(116, 1.7, 1), .006, .5, 1.8)                                               # the ferry
bed(noise(N, 71, 100, 1100) * (.6 + .3 * np.sin(2 * np.pi * .31 * t)) * win(-9, -8, .3, .1), .020, 0)
for i in range(5):
    put(4.9 + i * .52 + g.uniform(0, .2), chirp(g.uniform(1500, 1900), g.uniform(900, 1200), .22, .5), .010, g.uniform(-.7, .7), 1.)      # gulls
city = ss(17.6, 21.2, t) * (1 - .62 * ss(24.8, 28.4, t))
for c, sd in ((-.7, 81), (.7, 82)):
    bed((noise(N, sd, 45, 190) * .8 + noise(N, sd + 4, 200, 1300) * .22 * (.8 + .3 * slow(sd, .6))) * city, .055, c)
for i in range(26):                                                                        # cars passing just below
    a = 21.0 + i * .145 + g.uniform(-.04, .04)
    n = int(.36 * SR)
    q = np.linspace(-1, 1, n)
    put(a - .18, noise(n, 900 + i, 180, 2600) * np.exp(-(q / .28) ** 2), .060 * float(np.interp(a, [21, 21.8, 24, 24.8], [.4, 1, 1, .2])), g.uniform(-.9, .9), .5)


def honk(f, d):
    n = int(d * SR)
    q = np.arange(n) / SR
    x = sum(np.sign(np.sin(2 * np.pi * r * q)) * .5 + np.sin(2 * np.pi * r * 2 * q) * .4 for r in (f, f * 1.26))
    return filt(x, 350, 2800) * (1 - np.exp(-q / .006)) * ss(d, d - .03, q)


for a, f, d, p, l in ((20.9, 392, .16, -.6, .5), (21.12, 392, .30, -.6, .5), (22.05, 440, .42, .7, .9), (22.9, 370, .14, -.8, 1.), (23.08, 370, .14, -.8, 1.), (24.1, 415, .5, .5, .5), (24.9, 349, .3, -.3, .25), (27.0, 392, .3, .5, .09), (28.4, 415, .5, -.5, .06)):
    put(a, honk(f, d), .040 * l, p, 1.3)
q = np.clip(t - 23.4, 0, None)
si = np.sin(2 * np.pi * np.cumsum(900 + 420 * np.sin(2 * np.pi * .33 * t)) / SR)
bed(filt(si, 500, 2500) * win(23.2, 29.3, 1.2, .8), .0045, -.5)
for j, a in enumerate((21.1, 24.3)):
    bed(noise(N, 95 + j, 1500, 8000) * np.exp(-((t - a) / .13) ** 2), .055, 0)            # steam

# ------------------------------------------------------------ claws on stone
def claws(at, g_, seed):
    r = np.random.default_rng(seed)
    for _ in range(7):
        n = int(.05 * SR)
        q = np.arange(n) / SR
        f = r.uniform(1800, 5200)
        put(at + r.exponential(.012), (np.sin(2 * np.pi * f * q) * np.exp(-q / .004) + .6 * np.sin(2 * np.pi * f * 1.6 * q) * np.exp(-q / .002)), g_ * r.uniform(.4, 1), r.uniform(-.3, .3), .5)
    n = int(.16 * SR)
    q = np.arange(n) / SR
    put(at, np.sin(2 * np.pi * 120 * q) * np.exp(-q / .03) + .3 * noise(n, seed, 300, 2500) * np.exp(-q / .025), g_ * 1.3, 0, .3)


claws(.92, .022, 1), claws(1.72, .016, 2), claws(2.55, .07, 3), claws(29.02, .10, 4), claws(29.10, .06, 5), claws(29.5, .02, 6)
n = int(.16 * SR)
for k, a in enumerate(np.arange(6.5, 9.0, .31)):                                            # the pod: whistles, a breath, the splash as they go under
    put(a, chirp(g.uniform(5200, 8200), g.uniform(7000, 11500), g.uniform(.12, .3), .05), .012, .5, .9)
    m_ = int(.34 * SR)
    q_ = np.arange(m_) / SR
    put(a + .1, noise(m_, 700 + k, 700, 7000) * (1 - np.exp(-q_ / .01)) * np.exp(-q_ / .09), .045, .45, .5)
for a in (.8, 1.65, 2.2, 29.35):                                                       # feathers settling as the head turns
    put(a, noise(n, int(a * 10), 1500, 6000) * np.sin(np.pi * np.arange(n) / n) ** 2, .016, 0, .2)

# ------------------------------------------------------------ space, level
r = np.random.default_rng(7)
m = int(2.6 * SR)
q = np.arange(m) / SR
ir = np.stack([filt(r.normal(size=m), 250, 5200, 1) * np.exp(-q / .55) * (1 - np.exp(-q / .012)) for _ in range(2)], 1)
ir /= np.sqrt((ir ** 2).sum(0))
mix += np.stack([fftconvolve(wet[:, c], ir[:, c])[:N] for c in (0, 1)], 1) * .30
mix *= (ss(-.02, .10, t) * (1 - ss(29.55, 30.0, t)))[:, None]
for c in (0, 1):
    mix[:, c] = filt(mix[:, c], 28, 17000)
rms = np.sqrt(np.convolve((mix ** 2).mean(1), np.ones(SR * 3) / (SR * 3), 'same'))
mix *= .135 / np.percentile(rms, 90)
mix = np.tanh(mix * 1.15) / 1.15
mix *= .89 / np.abs(mix).max()
y = (np.clip(mix + r.triangular(-1, 0, 1, mix.shape) / 32767, -1, 1) * 32767).astype('<i2')
W = wave.open(sys.argv[2], 'wb')
W.setnchannels(2), W.setsampwidth(2), W.setframerate(SR)
W.writeframes(y.tobytes())
W.close()
for j in range(5):
    a, b = [0, 5, 11.2, 17.4, 24.8, 30][j:j + 2]
    s = mix[int(a * SR):int(b * SR)]
    print('shot', j, 'rms %.1f dB  peak %.1f dB' % (20 * np.log10(np.sqrt((s ** 2).mean())), 20 * np.log10(np.abs(s).max())))
