"""Generate Pack Breaker's sound effects and textures (all original, synthesised from code).

    python tools/make_assets.py        # writes into godot/assets/audio and godot/assets/textures
"""
import os
import wave
import numpy as np
from scipy.signal import butter, lfilter
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, '..', 'godot', 'assets', 'audio')
TEX = os.path.join(HERE, '..', 'godot', 'assets', 'textures')
SR = 22050
rng = np.random.default_rng(7)


# ------------------------------------------------------------------ audio helpers

def t_axis(dur):
    return np.arange(int(SR * dur)) / SR


def env(n, a=0.01, d=0.2, s=0.0, r=0.1, dur=None):
    """Attack/decay/sustain/release envelope over n samples (times in seconds)."""
    e = np.zeros(n)
    ia, idd, ir = int(a * SR), int(d * SR), int(r * SR)
    e[:ia] = np.linspace(0, 1, ia, endpoint=False) if ia else 0
    e[ia:ia + idd] = np.linspace(1, s, len(e[ia:ia + idd]), endpoint=False)
    e[ia + idd:n - ir] = s
    if ir:
        e[n - ir:] = np.linspace(e[n - ir - 1] if n - ir - 1 >= 0 else s, 0, ir)
    return e


def bp(x, lo, hi, order=2):
    b, a = butter(order, [lo / (SR / 2), hi / (SR / 2)], btype='band')
    return lfilter(b, a, x)


def lp(x, f, order=2):
    b, a = butter(order, f / (SR / 2), btype='low')
    return lfilter(b, a, x)


def hp(x, f, order=2):
    b, a = butter(order, f / (SR / 2), btype='high')
    return lfilter(b, a, x)


def saw(phase):
    return 2 * (phase % 1.0) - 1


def osc(freq, dur):
    f = np.broadcast_to(freq, (int(SR * dur),)).astype(float)
    return np.cumsum(f) / SR


def noise(dur):
    return rng.standard_normal(int(SR * dur))


def write(name, x, peak=0.85):
    x = np.asarray(x, dtype=float)
    x = x / (np.max(np.abs(x)) + 1e-9) * peak
    pcm = (x * 32767).astype(np.int16)
    os.makedirs(AUDIO, exist_ok=True)
    with wave.open(os.path.join(AUDIO, name + '.wav'), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def whoosh():
    d = 0.5
    t = t_axis(d)
    n = noise(d)
    out = np.zeros_like(n)
    # sweep a band-pass through the noise in short blocks
    blk = 256
    for i in range(0, len(n), blk):
        c = 500 + 1400 * np.sin(np.pi * min(1, i / len(n)))
        out[i:i + blk] = bp(n[max(0, i - 512):i + blk], c * 0.7, c * 1.3)[-len(n[i:i + blk]):]
    return out * np.sin(np.pi * t / d) ** 2


def thud(dur=0.35, f0=95, f1=48):
    t = t_axis(dur)
    f = f0 * (f1 / f0) ** (t / dur)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 14)
    click = lp(noise(dur), 2500) * np.exp(-t * 60) * 0.6
    return body + click


def vital():
    d = 0.9
    t = t_axis(d)
    x = np.zeros(len(t))
    th = thud(0.35, 120, 50)
    x[:len(th)] += th * 1.1
    crunch = bp(noise(d), 900, 4000) * np.exp(-t * 30) * 0.7
    chime = (np.sin(2 * np.pi * 880 * t) + 0.6 * np.sin(2 * np.pi * 1318 * t) + 0.3 * np.sin(2 * np.pi * 1760 * t))
    chime *= np.exp(-t * 4.5) * np.clip(t * 40, 0, 1) * 0.45
    return x + crunch + chime


def ground():
    d = 0.3
    t = t_axis(d)
    return lp(noise(d), 900) * np.exp(-t * 18) + thud(0.3, 70, 40)[:len(t)] * 0.5


def bleat():
    d = 0.9
    t = t_axis(d)
    vib = 1 + 0.05 * np.sin(2 * np.pi * 7 * t) + 0.04 * np.sin(2 * np.pi * 13 * t)
    f = (420 - 90 * t / d) * vib
    v = saw(osc(f, d))
    v = bp(v, 600, 1400) + 0.5 * bp(v, 1800, 3000)
    trem = 0.75 + 0.25 * np.sin(2 * np.pi * 9 * t)
    return v * trem * env(len(t), 0.05, 0.3, 0.6, 0.35)


def roar():
    d = 1.5
    t = t_axis(d)
    f = 85 + 40 * np.sin(np.pi * t / d)
    v = saw(osc(f, d)) + 0.6 * noise(d) * 0.5
    v = bp(v, 150, 900) + 0.4 * bp(v, 900, 2200)
    growl = 0.6 + 0.4 * np.sin(2 * np.pi * 28 * t + 3 * np.sin(2 * np.pi * 3 * t))
    return v * growl * env(len(t), 0.15, 0.6, 0.55, 0.6)


def trumpet():
    d = 1.7
    t = t_axis(d)
    f = 260 + 300 * np.clip(t / 0.35, 0, 1) - 60 * np.clip((t - 1.0) / 0.7, 0, 1)
    f = f * (1 + 0.025 * np.sin(2 * np.pi * 6.5 * t))
    p = osc(f, d)
    v = saw(p) + 0.5 * saw(p * 2.01) + 0.25 * np.sign(np.sin(2 * np.pi * p * 3))
    v = bp(v, 400, 2600) + 0.3 * hp(noise(d), 2500) * 0.3
    return v * env(len(t), 0.08, 0.3, 0.75, 0.5)


def drum(dur=0.45, f=70):
    t = t_axis(dur)
    return np.sin(2 * np.pi * np.cumsum(f * (1 + 0.6 * np.exp(-t * 25))) / SR) * np.exp(-t * 7) + \
        lp(noise(dur), 1200) * np.exp(-t * 40) * 0.4


def horn(notes, dur):
    t = t_axis(dur)
    out = np.zeros(len(t))
    for f, a in notes:
        p = osc(f * (1 + 0.006 * np.sin(2 * np.pi * 5 * t)), dur)
        out += a * (saw(p) * 0.6 + np.sin(2 * np.pi * p) * 0.4)
    return lp(out, 1800) * env(len(t), 0.12, 0.4, 0.7, 0.5)


def win():
    d = 2.4
    x = np.zeros(int(SR * d))
    for i, (tt, f) in enumerate([(0.0, 75), (0.25, 75), (0.5, 95), (0.62, 75), (0.88, 110)]):
        dr = drum(0.5, f)
        s = int(tt * SR)
        x[s:s + len(dr)] += dr[:len(x) - s]
    h = horn([(196, 1), (294, 0.6), (392, 0.4)], 1.3)
    s = int(1.05 * SR)
    x[s:s + len(h)] += h[:len(x) - s] * 0.7
    return x


def lose():
    d = 2.0
    t = t_axis(d)
    p = osc(180 * (1 - 0.3 * t / d), d)
    v = lp(saw(p) * 0.7 + np.sin(2 * np.pi * p) * 0.3, 1000) * env(len(t), 0.1, 0.5, 0.6, 0.8)
    return v + np.concatenate([drum(0.5, 55), np.zeros(len(t) - int(0.5 * SR))]) * 0.8


def click():
    d = 0.06
    t = t_axis(d)
    return bp(noise(d), 1500, 5000) * np.exp(-t * 120) + np.sin(2 * np.pi * 1100 * t) * np.exp(-t * 80) * 0.5


def wind_loop():
    d = 8.0
    n = lp(noise(d + 1), 500)
    t = t_axis(d + 1)
    am = 0.55 + 0.25 * np.sin(2 * np.pi * t / 4.0) + 0.2 * np.sin(2 * np.pi * t / 2.7 + 1)
    x = n * am
    # crossfade the extra second into the start so the loop is seamless
    m = int(SR * 1.0)
    fade = np.linspace(0, 1, m)
    body = x[:int(SR * d)].copy()
    body[:m] = body[:m] * fade + x[int(SR * d):int(SR * d) + m] * (1 - fade)
    return body


def horn_call():
    return horn([(147, 1), (220, 0.5)], 1.2)


# ------------------------------------------------------------------ textures

def tex_strands(size=256, cells=48):
    """R: tapered strand height (cones), G: per-strand shade variation."""
    img = np.zeros((size, size, 3), np.float32)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    cs = size / cells
    for cy in range(cells):
        for cx in range(cells):
            px, py = (cx + rng.uniform(0.15, 0.85)) * cs, (cy + rng.uniform(0.15, 0.85)) * cs
            h = rng.uniform(0.55, 1.0)
            shade = rng.uniform(0, 1)
            rad = cs * rng.uniform(0.45, 0.7)
            x0, x1 = int(px - rad - 1), int(px + rad + 2)
            y0, y1 = int(py - rad - 1), int(py + rad + 2)
            for ox in (-size, 0, size):
                for oy in (-size, 0, size):
                    xa, xb = max(0, x0 + ox), min(size, x1 + ox)
                    ya, yb = max(0, y0 + oy), min(size, y1 + oy)
                    if xa >= xb or ya >= yb:
                        continue
                    d = np.hypot(xx[ya:yb, xa:xb] - (px + ox), yy[ya:yb, xa:xb] - (py + oy)) / rad
                    v = np.clip(1 - d, 0, 1) * h
                    sl = img[ya:yb, xa:xb]
                    m = v > sl[..., 0]
                    sl[..., 0][m] = v[m]
                    sl[..., 1][m] = shade
    img[..., 2] = 0
    Image.fromarray((img * 255).astype(np.uint8)).save(os.path.join(TEX, 'fur_strands.png'))


def tex_mark(size=128):
    """Glowing hunter's mark painted on a vital spot: ring, inner dot and four ticks."""
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size / 2
    d.ellipse([c - 52, c - 52, c + 52, c + 52], outline=(255, 255, 255, 255), width=10)
    d.ellipse([c - 14, c - 14, c + 14, c + 14], fill=(255, 255, 255, 255))
    for ang in range(4):
        v = np.array([np.cos(ang * np.pi / 2 + np.pi / 4), np.sin(ang * np.pi / 2 + np.pi / 4)])
        a, b = c + v * 30, c + v * 42
        d.line([tuple(a), tuple(b)], fill=(255, 255, 255, 255), width=7)
    im = im.filter(ImageFilter.GaussianBlur(1.2))
    im.save(os.path.join(TEX, 'vital_mark.png'))


def tex_dot(size=64):
    yy, xx = np.mgrid[0:size, 0:size]
    r = np.hypot(xx - size / 2 + 0.5, yy - size / 2 + 0.5) / (size / 2)
    a = np.clip(1 - r, 0, 1) ** 1.5
    img = np.dstack([np.ones_like(a), np.ones_like(a), np.ones_like(a), a])
    Image.fromarray((img * 255).astype(np.uint8)).save(os.path.join(TEX, 'soft_dot.png'))


def tex_cave(w=1024, h=512):
    """Cave-wall rock for the trophy screen."""
    base = np.zeros((h, w), np.float32)
    for octave in range(6):
        s = 2 ** octave
        small = rng.random((h // (64 // s) + 2, w // (64 // s) + 2)).astype(np.float32)
        layer = np.array(Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
        base += layer / s
    base = (base - base.min()) / (base.max() - base.min())
    col = np.stack([0.30 + 0.22 * base, 0.22 + 0.17 * base, 0.16 + 0.12 * base], -1)
    yy, xx = np.mgrid[0:h, 0:w]
    vign = 1 - 0.55 * (((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    col *= np.clip(vign, 0.25, 1)[..., None]
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(os.path.join(TEX, 'cave_wall.png'))


def icon_emblem(size, bg=True, safe=1.0):
    """The game icon: a spear crossing a vital mark. Drawn 4x and downsampled for clean edges."""
    S = size * 4
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if bg:
        d.rounded_rectangle([0, 0, S - 1, S - 1], radius=int(S * 0.19), fill=(42, 29, 20, 255))
    c = S / 2
    r = S * 0.36 * safe
    d.ellipse([c - r, c - r, c + r, c + r], fill=(59, 42, 29, 255), outline=(216, 145, 61, 255), width=int(S * 0.04 * safe))
    k = S * safe
    a, b = (c - 0.27 * k, c + 0.27 * k), (c + 0.24 * k, c - 0.24 * k)
    d.line([a, b], fill=(201, 162, 107, 255), width=int(S * 0.045 * safe))
    tip = [(c + 0.24 * k, c - 0.24 * k), (c + 0.35 * k, c - 0.355 * k), (c + 0.31 * k, c - 0.2 * k)]
    d.polygon([tip[0], tip[1], (c + 0.19 * k, c - 0.31 * k)], fill=(232, 226, 210, 255))
    d.polygon([tip[1], tip[2], tip[0]], fill=(200, 190, 170, 255))
    rr = S * 0.1 * safe
    d.ellipse([c - rr, c - rr, c + rr, c + rr], outline=(242, 184, 75, 255), width=int(S * 0.03 * safe))
    rd = S * 0.028 * safe
    d.ellipse([c - rd, c - rd, c + rd, c + rd], fill=(242, 184, 75, 255))
    return im.resize((size, size), Image.LANCZOS)


def icons():
    out = os.path.join(HERE, '..', 'godot', 'assets', 'icons')
    os.makedirs(out, exist_ok=True)
    icon_emblem(192).save(os.path.join(out, 'icon_192.png'))
    icon_emblem(432, bg=False, safe=0.62).save(os.path.join(out, 'adaptive_fg_432.png'))
    Image.new('RGBA', (432, 432), (42, 29, 20, 255)).save(os.path.join(out, 'adaptive_bg_432.png'))
    store = os.path.join(HERE, '..', 'store')
    os.makedirs(store, exist_ok=True)
    icon_emblem(512).save(os.path.join(store, 'icon_512.png'))


if __name__ == '__main__':
    os.makedirs(TEX, exist_ok=True)
    sounds = dict(whoosh=whoosh(), thud=thud(), vital=vital(), ground=ground(), goat=bleat(), tiger=roar(),
                  mammoth=trumpet(), win=win(), lose=lose(), click=click(), wind=wind_loop(), horn=horn_call())
    for k, v in sounds.items():
        write(k, v, 0.6 if k == 'wind' else 0.85)
    tex_strands()
    tex_mark()
    tex_dot()
    tex_cave()
    icons()
    print('audio:', sorted(os.listdir(AUDIO)))
    print('textures:', sorted(os.listdir(TEX)))
