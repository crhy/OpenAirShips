"""Classic Persian carpet textures: border bands, lobed central medallion,
corner spandrels and an all-over field lattice. Pure numpy + PIL."""
import os
import numpy as np
from PIL import Image

OUT = '/media/rhy/data/OpenAirShipsBlender/textures/persian'
W, H, SS = 2048, 1365, 2

SCHEMES = {
    'persian_madder': dict(field=(138, 30, 28), border=(26, 38, 82), guard=(222, 206, 168),
                           light=(230, 212, 170), dark=(18, 26, 60), accent=(196, 146, 44)),
    'persian_indigo': dict(field=(26, 38, 82), border=(138, 30, 28), guard=(222, 206, 168),
                           light=(230, 212, 170), dark=(104, 20, 20), accent=(196, 146, 44)),
    'persian_ivory': dict(field=(206, 186, 146), border=(138, 30, 28), guard=(26, 38, 82),
                          light=(244, 232, 202), dark=(26, 38, 82), accent=(168, 120, 36)),
}


def cover(signed, soft):
    return np.clip(0.5 - signed / soft, 0.0, 1.0)


def paint(img, c, rgb):
    a = c[..., None]
    img *= (1.0 - a)
    img += a * np.array(rgb, dtype=np.float32)


def petal(dx, dy, n, base, amp):
    return np.hypot(dx, dy) - (base + amp * np.cos(n * np.arctan2(dy, dx)))


def build(sc):
    s = SS
    w, h = W * s, H * s
    img = np.zeros((h, w, 3), dtype=np.float32)
    img[:] = sc['border']
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)

    def frame(inset, rgb):
        i = inset * s
        d = np.minimum.reduce([x - i, y - i, (w - 1 - i) - x, (h - 1 - i) - y])
        paint(img, cover(-d, 1.2 * s), rgb)

    frame(14, sc['guard'])
    frame(30, sc['border'])
    frame(150, sc['guard'])
    frame(166, sc['field'])

    inset = 166 * s
    infield = cover(-np.minimum.reduce([x - inset, y - inset,
                                        (w - 1 - inset) - x, (h - 1 - inset) - y]), 1.2 * s)

    # field lattice, under everything else
    gx, gy = 118.0 * s, 102.0 * s
    ox = np.where(np.floor(y / gy) % 2 == 0, 0.0, gx / 2.0)
    fx = ((x - ox) % gx) - gx / 2.0
    fy = (y % gy) - gy / 2.0
    lat = cover(petal(fx, fy, 6, 11 * s, 4 * s), 1.4 * s) * infield * 0.35
    paint(img, lat, sc['light'])

    # border rosettes
    band, step = 90 * s, 130 * s
    spots = []
    for px in np.arange(band, w - band + 1, step):
        spots += [(px, band), (px, h - band)]
    for py in np.arange(band, h - band + 1, step):
        spots += [(band, py), (w - band, py)]
    for cx0, cy0 in spots:
        sl = (slice(max(0, int(cy0 - 42 * s)), min(h, int(cy0 + 42 * s))),
              slice(max(0, int(cx0 - 42 * s)), min(w, int(cx0 + 42 * s))))
        dx, dy = x[sl] - cx0, y[sl] - cy0
        sub = img[sl]
        paint(sub, cover(petal(dx, dy, 8, 26 * s, 10 * s), 1.4 * s), sc['guard'])
        paint(sub, cover(np.hypot(dx, dy) - 11 * s, 1.4 * s), sc['accent'])
        img[sl] = sub

    # central lobed medallion
    cx0, cy0 = w / 2.0, h / 2.0
    dx, dy = x - cx0, y - cy0
    lobe = 1.0 + 0.09 * np.cos(16 * np.arctan2(dy, dx))
    d = np.abs(dx) / (430.0 * s) + np.abs(dy) / (300.0 * s)
    for t, key in ((1.00, 'dark'), (0.90, 'guard'), (0.78, 'field'),
                   (0.34, 'light'), (0.24, 'dark')):
        paint(img, cover((d - lobe * t) * 300 * s, 1.8 * s), sc[key])
    paint(img, cover(petal(dx, dy, 8, 44 * s, 14 * s), 1.6 * s), sc['accent'])

    # corner spandrels
    for sx, sy in ((166, 166), (W - 166, 166), (166, H - 166), (W - 166, H - 166)):
        qx, qy = x - sx * s, y - sy * s
        dq = np.abs(qx) / (300.0 * s) + np.abs(qy) / (210.0 * s)
        lq = 1.0 + 0.08 * np.cos(12 * np.arctan2(qy, qx))
        for t, key in ((1.00, 'dark'), (0.86, 'guard'), (0.70, 'field')):
            paint(img, cover((dq - lq * t) * 280 * s, 1.8 * s) * infield, sc[key])

    rng = np.random.default_rng(7)
    ab = np.convolve(rng.uniform(0.97, 1.03, size=h), np.ones(40 * s) / (40 * s), mode='same')
    img *= ab[:, None, None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)


os.makedirs(OUT, exist_ok=True)
for nm, sc in SCHEMES.items():
    p = os.path.join(OUT, nm + '.png')
    build(sc).save(p)
    print('wrote', p)
