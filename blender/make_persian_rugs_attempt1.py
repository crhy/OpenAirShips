#!/usr/bin/env python3
"""
Procedurally generate classic Persian / Turkish carpet textures as PNG images.

Generates three 2048x1365 RGB PNG files with deterministic output:
- persian_madder.png: madder red field, indigo border, ivory/saffron motifs
- persian_indigo.png: indigo field, madder border, ivory/saffron motifs
- persian_ivory.png: ivory field, madder border, indigo/saffron motifs
"""

import os
import numpy as np
from PIL import Image


# Color palette (RGB, 0-255)
MADDER = (150, 30, 35)
INDIGO = (25, 35, 85)
IVORY = (235, 225, 205)
SAFFRON = (210, 155, 45)
GUARD_DARK = (15, 20, 40)
GUARD_LIGHT = (190, 175, 150)

# Rug configurations: (name, field_color, border_color, motif_color1, motif_color2)
RUG_CONFIGS = [
    ("persian_madder", MADDER, INDIGO, IVORY, SAFFRON),
    ("persian_indigo", INDIGO, MADDER, IVORY, SAFFRON),
    ("persian_ivory", IVORY, MADDER, INDIGO, SAFFRON),
]

WIDTH = 2048
HEIGHT = 1365

# Proportional dimensions
SELVEDGE_FRAC = 0.015
GUARD_FRAC = 0.02
MAIN_BORDER_FRAC = 0.09
MEDALLION_HEIGHT_FRAC = 0.38
SPANDREL_FRAC = 0.18


def smoothstep(edge0, edge1, x):
    """Smooth Hermite interpolation between 0 and 1."""
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def make_coordinate_grids(w, h):
    """Return normalized coordinate grids (-1 to 1) and pixel coordinates."""
    xs = np.linspace(-1, 1, w, dtype=np.float32)
    ys = np.linspace(-1, 1, h, dtype=np.float32)
    X, Y = np.meshgrid(xs, ys)
    px = np.arange(w, dtype=np.float32)
    py = np.arange(h, dtype=np.float32)
    PX, PY = np.meshgrid(px, py)
    return X, Y, PX, PY


def diamond_distance(X, Y, cx=0, cy=0, aspect=1.0):
    """L1/diamond distance from center, with aspect ratio."""
    return np.abs(X - cx) + np.abs((Y - cy) * aspect)


def rosette_mask(X, Y, cx, cy, radius, petals=8, phase=0):
    """Create a rosette/flower mask using polar coordinates."""
    dx = X - cx
    dy = Y - cy
    r = np.sqrt(dx * dx + dy * dy)
    theta = np.arctan2(dy, dx)
    # Petal modulation
    petal = np.cos(petals * theta + phase)
    mask = 1.0 - smoothstep(radius * 0.7, radius, r) * (0.5 + 0.5 * petal)
    return np.clip(mask, 0, 1)


def vine_mask(X, Y, cx, cy, wavelength, amplitude, thickness):
    """Running vine/wave mask along a path."""
    dy = Y - cy
    wave = np.sin((X - cx) * 2 * np.pi / wavelength + phase)
    dist = np.abs(dy - amplitude * wave)
    return smoothstep(thickness, thickness * 0.5, dist)


def create_medallion(X, Y, center_x, center_y, height, colors):
    """
    Create a lobed/stepped diamond medallion with concentric outlines.
    Returns RGBA layers for compositing.
    """
    h, w = X.shape
    aspect = w / h
    med_h = height
    med_w = med_h * aspect * 0.85

    # Main diamond shape (L1 distance)
    d = diamond_distance(X, Y, center_x, center_y, aspect=h/w)
    max_d = diamond_distance(med_w/2 * 2/WIDTH, med_h/2 * 2/HEIGHT, 0, 0, aspect=h/w)
    max_d = max(med_w/WIDTH, med_h/HEIGHT)

    # Concentric rings
    rings = []
    ring_colors = [
        colors[1],  # outer outline - border color
        colors[0],  # field color
        colors[2],  # motif color 1
        colors[3],  # motif color 2
        colors[2],  # motif color 1
    ]
    ring_widths = [0.025, 0.035, 0.045, 0.035, 0.025]
    cum = 0
    for i, (col, wd) in enumerate(zip(ring_colors, ring_widths)):
        inner = cum / max_d
        outer = (cum + wd) / max_d
        cum += wd
        ring = smoothstep(inner - 0.005, inner, d/max_d) - smoothstep(outer, outer + 0.005, d/max_d)
        rings.append((ring, col))

    # Central rosette
    rosette_r = 0.025 * max_d
    center_rosette = rosette_mask(X, Y, center_x, center_y, rosette_r, petals=12)
    rings.append((center_rosette, colors[2]))

    return rings


def create_spandrel(X, Y, corner, height, colors):
    """Create quarter-medallion spandrel in a corner."""
    h, w = X.shape
    aspect = w / h
    sp_h = height
    sp_w = sp_h * aspect * 0.85

    if corner == 'tl':
        cx, cy = -1, -1
        flip_x, flip_y = 1, 1
    elif corner == 'tr':
        cx, cy = 1, -1
        flip_x, flip_y = -1, 1
    elif corner == 'bl':
        cx, cy = -1, 1
        flip_x, flip_y = 1, -1
    else:  # br
        cx, cy = 1, 1
        flip_x, flip_y = -1, -1

    d = diamond_distance(flip_x * X, flip_y * Y, cx, cy, aspect=h/w)
    max_d = max(sp_w/WIDTH, sp_h/HEIGHT)

    rings = []
    ring_colors = [colors[1], colors[2], colors[3], colors[2]]
    ring_widths = [0.02, 0.03, 0.025, 0.02]
    cum = 0
    for col, wd in zip(ring_colors, ring_widths):
        inner = cum / max_d
        outer = (cum + wd) / max_d
        cum += wd
        ring = smoothstep(inner - 0.004, inner, d/max_d) - smoothstep(outer, outer + 0.004, d/max_d)
        rings.append((ring, col))

    # Inner rosette
    rosette_r = 0.018 * max_d
    center_rosette = rosette_mask(flip_x * X, flip_y * Y, cx, cy, rosette_r, petals=8)
    rings.append((center_rosette, colors[3]))

    return rings


def create_border_motifs(X, Y, w, h, border_x, border_y, main_w, guard_w, colors):
    """Create repeating border motifs (rosettes/vines) on all four sides."""
    motif_mask = np.zeros((h, w), dtype=np.float32)
    motif_color = np.zeros((h, w, 3), dtype=np.float32)

    # Spacing for motifs along border
    spacing = max(w, h) * 0.06
    n_motifs_w = int(w / spacing) + 2
    n_motifs_h = int(h / spacing) + 2

    # Top and bottom borders (horizontal vine with rosettes)
    for i in range(n_motifs_w):
        x = -1 + (i + 0.5) * 2 / n_motifs_w
        # Top
        y_top = -1 + border_y + guard_w + main_w * 0.5
        r = rosette_mask(X, Y, x, y_top, main_w * 0.35, petals=6)
        motif_mask = np.maximum(motif_mask, r)
        for c in range(3):
            motif_color[:, :, c] = np.maximum(motif_color[:, :, c], r * colors[2][c] / 255)
        # Bottom
        y_bot = 1 - border_y - guard_w - main_w * 0.5
        r = rosette_mask(X, Y, x, y_bot, main_w * 0.35, petals=6)
        motif_mask = np.maximum(motif_mask, r)
        for c in range(3):
            motif_color[:, :, c] = np.maximum(motif_color[:, :, c], r * colors[3][c] / 255)

    # Left and right borders (vertical vine with rosettes)
    for i in range(n_motifs_h):
        y = -1 + (i + 0.5) * 2 / n_motifs_h
        # Left
        x_left = -1 + border_x + guard_w + main_w * 0.5
        r = rosette_mask(X, Y, x_left, y, main_w * 0.35, petals=6)
        motif_mask = np.maximum(motif_mask, r)
        for c in range(3):
            motif_color[:, :, c] = np.maximum(motif_color[:, :, c], r * colors[3][c] / 255)
        # Right
        x_right = 1 - border_x - guard_w - main_w * 0.5
        r = rosette_mask(X, Y, x_right, y, main_w * 0.35, petals=6)
        motif_mask = np.maximum(motif_mask, r)
        for c in range(3):
            motif_color[:, :, c] = np.maximum(motif_color[:, :, c], r * colors[2][c] / 255)

    # Corner resolution - blend overlapping motifs
    corner_r = main_w * 0.5
    for cx, cy in [(-1+border_x, -1+border_y), (1-border_x, -1+border_y),
                    (-1+border_x, 1-border_y), (1-border_x, 1-border_y)]:
        r = rosette_mask(X, Y, cx, cy, corner_r, petals=8)
        motif_mask = np.maximum(motif_mask, r)
        for c in range(3):
            motif_color[:, :, c] = np.maximum(motif_color[:, :, c], r * colors[2][c] / 255)

    return motif_mask, motif_color


def create_field_pattern(X, Y, field_x0, field_y0, field_x1, field_y1, colors, rng):
    """Create dense all-over floral/boteh pattern on staggered lattice."""
    h, w = X.shape
    pattern = np.zeros((h, w), dtype=np.float32)
    pattern_color = np.zeros((h, w, 3), dtype=np.float32)

    # Staggered lattice parameters
    cell_w = (field_x1 - field_x0) / 12
    cell_h = (field_y1 - field_y0) / 8

    for row in range(9):
        for col in range(13):
            cx = field_x0 + (col + 0.5 * (row % 2)) * cell_w
            cy = field_y0 + row * cell_h

            # Small boteh/floral motif
            dx = (X - cx) / cell_w
            dy = (Y - cy) / cell_h
            d = np.sqrt(dx*dx + dy*dy)

            # Boteh shape (teardrop)
            boteh = np.exp(-d * 8) * (1 + 0.3 * np.sin(6 * np.arctan2(dy, dx)))
            boteh = smoothstep(0.3, 0.15, d) * boteh

            # Alternate colors
            col_idx = colors[2] if (row + col) % 2 == 0 else colors[3]
            pattern = np.maximum(pattern, boteh * 0.15)  # Low contrast
            for c in range(3):
                pattern_color[:, :, c] = np.maximum(
                    pattern_color[:, :, c], boteh * 0.15 * col_idx[c] / 255
                )

    return pattern, pattern_color


def create_abrash(h, w, field_y0, field_y1, strength=0.03):
    """Subtle horizontal banding to imitate hand-dyed wool."""
    y_norm = np.linspace(0, 1, h, dtype=np.float32)
    # Low-frequency sine waves
    banding = (
        0.5 * np.sin(y_norm * 4 * np.pi) +
        0.3 * np.sin(y_norm * 7 * np.pi + 0.7) +
        0.2 * np.sin(y_norm * 13 * np.pi + 1.3)
    )
    banding = banding[:, np.newaxis] * strength
    # Only apply in field region
    mask = np.zeros(h, dtype=np.float32)
    y0_idx = int((field_y0 + 1) * h / 2)
    y1_idx = int((field_y1 + 1) * h / 2)
    mask[y0_idx:y1_idx] = 1
    # Smooth edges of mask
    trans = max(5, h // 100)
    if y0_idx > trans:
        mask[y0_idx-trans:y0_idx] = np.linspace(0, 1, trans)
    if y1_idx + trans < h:
        mask[y1_idx:y1_idx+trans] = np.linspace(1, 0, trans)
    return banding * mask[:, np.newaxis]


def generate_rug(name, field_col, border_col, motif_col1, motif_col2):
    """Generate a single Persian rug texture."""
    rng = np.random.default_rng(42)  # Deterministic seed

    # Coordinate grids
    X, Y, PX, PY = make_coordinate_grids(WIDTH, HEIGHT)
    h, w = X.shape

    # Border dimensions in normalized coords
    border_x = SELVEDGE_FRAC + GUARD_FRAC + MAIN_BORDER_FRAC
    border_y = SELVEDGE_FRAC + GUARD_FRAC + MAIN_BORDER_FRAC
    guard_w = GUARD_FRAC
    main_w = MAIN_BORDER_FRAC

    # Field bounds in normalized coords
    field_x0 = -1 + border_x
    field_x1 = 1 - border_x
    field_y0 = -1 + border_y
    field_y1 = 1 - border_y

    # Initialize canvas with field color
    canvas = np.full((h, w, 3), field_col, dtype=np.float32) / 255.0

    # Selvedge edge (outermost)
    selvedge_mask = (
        smoothstep(1 - SELVEDGE_FRAC, 1 - SELVEDGE_FRAC * 0.5, np.abs(X)) +
        smoothstep(1 - SELVEDGE_FRAC, 1 - SELVEDGE_FRAC * 0.5, np.abs(Y))
    )
    selvedge_mask = np.clip(selvedge_mask, 0, 1)
    for c in range(3):
        canvas[:, :, c] = canvas[:, :, c] * (1 - selvedge_mask) + \
                          selvedge_mask * border_col[c] / 255.0

    # Guard stripes
    guard_mask = (
        smoothstep(SELVEDGE_FRAC, SELVEDGE_FRAC + guard_w * 0.5, np.abs(X) - (1 - border_x)) +
        smoothstep(SELVEDGE_FRAC, SELVEDGE_FRAC + guard_w * 0.5, np.abs(Y) - (1 - border_y))
    )
    guard_mask = np.clip(guard_mask, 0, 1)
    for c in range(3):
        canvas[:, :, c] = canvas[:, :, c] * (1 - guard_mask) + \
                          guard_mask * GUARD_DARK[c] / 255.0

    # Main border
    main_mask = (
        smoothstep(SELVEDGE_FRAC + guard_w, SELVEDGE_FRAC + guard_w + main_w * 0.5,
                   np.abs(X) - (1 - border_x)) +
        smoothstep(SELVEDGE_FRAC + guard_w, SELVEDGE_FRAC + guard_w + main_w * 0.5,
                   np.abs(Y) - (1 - border_y))
    )
    main_mask = np.clip(main_mask, 0, 1)
    for c in range(3):
        canvas[:, :, c] = canvas[:, :, c] * (1 - main_mask) + \
                          main_mask * border_col[c] / 255.0

    # Inner guard stripe
    inner_guard_mask = (
        smoothstep(SELVEDGE_FRAC + guard_w + main_w,
                   SELVEDGE_FRAC + guard_w + main_w + guard_w * 0.5,
                   np.abs(X) - (1 - border_x)) +
        smoothstep(SELVEDGE_FRAC + guard_w + main_w,
                   SELVEDGE_FRAC + guard_w + main_w + guard_w * 0.5,
                   np.abs(Y) - (1 - border_y))
    )
    inner_guard_mask = np.clip(inner_guard_mask, 0, 1)
    for c in range(3):
        canvas[:, :, c] = canvas[:, :, c] * (1 - inner_guard_mask) + \
                          inner_guard_mask * GUARD_LIGHT[c] / 255.0

    colors = (field_col, border_col, motif_col1, motif_col2)

    # Border motifs
    motif_mask, motif_color = create_border_motifs(
        X, Y, w, h, border_x, border_y, main_w, guard_w, colors
    )
    for c in range(3):
        canvas[:, :, c] = canvas[:, :, c] * (1 - motif_mask) + motif_color[:, :, c]

    # Central medallion
    med_h = MEDALLION_HEIGHT_FRAC * 2  # normalized
    med_rings = create_medallion(X, Y, 0, 0, med_h, colors)
    for ring_mask, col in med_rings:
        ring_mask = np.clip(ring_mask, 0, 1)
        for c in range(3):
            canvas[:, :, c] = canvas[:, :, c] * (1 - ring_mask) + ring_mask * col[c] / 255.0

    # Corner spandrels
    sp_h = SPANDREL_FRAC * 2
    for corner in ['tl', 'tr', 'bl', 'br']:
        sp_rings = create_spandrel(X, Y, corner, sp_h, colors)
        for ring_mask, col in sp_rings:
            ring_mask = np.clip(ring_mask, 0, 1)
            for c in range(3):
                canvas[:, :, c] = canvas[:, :, c] * (1 - ring_mask) + ring_mask * col[c] / 255.0

    # Field all-over pattern
    field_pattern, field_pattern_color = create_field_pattern(
        X, Y, field_x0, field_y0, field_x1, field_y1, colors, rng
    )
    for c in range(3):
        canvas[:, :, c] = canvas[:, :, c] * (1 - field_pattern) + field_pattern_color[:, :, c]

    # Abrash (subtle horizontal banding in field)
    abrash = create_abrash(h, w, field_y0, field_y1)  # shape (h, 1)
    # Only apply to field region
    field_mask = ((X > field_x0) & (X < field_x1) & (Y > field_y0) & (Y < field_y1)).astype(np.float32)
    # Soften field mask edges
    field_mask = smoothstep(field_x0 - 0.01, field_x0, X) * smoothstep(field_x1, field_x1 + 0.01, -X) * \
                 smoothstep(field_y0 - 0.01, field_y0, Y) * smoothstep(field_y1, field_y1 + 0.01, -Y)
    # abrash is (h, 1), field_mask is (h, w), canvas is (h, w, 3)
    # Broadcast: abrash[:, :, np.newaxis] * field_mask[:, :, np.newaxis] -> (h, w, 1)
    abrash = abrash[:, :, np.newaxis] * field_mask[:, :, np.newaxis]
    # Apply abrash as lightness variation
    canvas = canvas * (1 - abrash * 0.5) + canvas * abrash * 0.5

    # Convert to uint8
    canvas = np.clip(canvas * 255, 0, 255).astype(np.uint8)
    return canvas


def main():
    output_dir = "/media/rhy/data/OpenAirShipsBlender/textures/persian"
    os.makedirs(output_dir, exist_ok=True)

    for name, field, border, motif1, motif2 in RUG_CONFIGS:
        print(f"Generating {name}...")
        img_array = generate_rug(name, field, border, motif1, motif2)
        img = Image.fromarray(img_array, 'RGB')
        path = os.path.join(output_dir, f"{name}.png")
        img.save(path, 'PNG')
        print(f"Saved: {path}")


if __name__ == "__main__":
    main()