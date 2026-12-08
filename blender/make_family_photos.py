"""Stylised family photographs for the frames on the central column."""
import os
import numpy as np
from PIL import Image

OUT = '/media/rhy/data/OpenAirShipsBlender/textures/photos'
W, H = 768, 1024
rng = np.random.default_rng(11)

SKIES = [(196, 214, 232), (232, 212, 186), (186, 206, 190), (214, 196, 206),
         (206, 216, 226), (226, 206, 176), (196, 200, 214), (220, 214, 194)]
GROUND = [(150, 156, 122), (168, 148, 116), (128, 146, 118), (156, 140, 120),
          (140, 152, 130), (172, 154, 122), (134, 142, 126), (160, 150, 128)]
SKIN = [(226, 190, 160), (198, 154, 120), (168, 122, 92), (236, 202, 176)]
CLOTH = [(72, 96, 138), (140, 70, 66), (96, 110, 82), (168, 140, 92),
         (78, 78, 96), (150, 108, 120), (60, 92, 96), (118, 92, 140)]


def figure(img, cx, scale, skin, cloth):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    base = H * 0.90
    head_r = 34 * scale
    head_y = base - 250 * scale
    head = np.hypot(x - cx, y - head_y) < head_r
    bw = 46 * scale
    body = (np.abs(x - cx) < bw * (1.0 - 0.35 * np.clip((head_y + 40 * scale - y) / (200 * scale), 0, 1))) \
        & (y > head_y + head_r * 0.75) & (y < base)
    img[body] = cloth
    img[head] = skin


def make(i):
    img = np.zeros((H, W, 3), dtype=np.float32)
    sky = np.array(SKIES[i % len(SKIES)], dtype=np.float32)
    gnd = np.array(GROUND[i % len(GROUND)], dtype=np.float32)
    y = np.linspace(0, 1, H)[:, None, None]
    horizon = 0.62
    img[:] = sky
    img[int(H * horizon):] = gnd
    img *= (0.88 + 0.22 * (1.0 - y))
    n = [2, 3, 4, 2, 3, 4, 3, 2][i % 8]
    spread = W / (n + 1.0)
    for k in range(n):
        sc = 1.0 if k < 2 else 0.72
        figure(img, spread * (k + 1), sc,
               np.array(SKIN[(i + k) % len(SKIN)], dtype=np.float32),
               np.array(CLOTH[(i * 3 + k) % len(CLOTH)], dtype=np.float32))
    img += rng.normal(0, 3.0, img.shape)
    v = 1.0 - 0.35 * ((np.linspace(-1, 1, W)[None, :, None] ** 2)
                      + (np.linspace(-1, 1, H)[:, None, None] ** 2)) / 2.0
    img *= v
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


os.makedirs(OUT, exist_ok=True)
for i in range(8):
    p = os.path.join(OUT, 'family_%02d.png' % (i + 1))
    make(i).save(p)
    print('wrote', p)
