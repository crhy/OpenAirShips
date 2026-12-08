"""Custom premium architecture and furniture builders for the Imperial Sky Palace interiors.

Everything is authored in a local 2D frame (u along a wall/axis, v perpendicular,
z up from the finished floor) and written through interior_lib.Mesh, so pieces
get world-scale UVs and export as clean static meshes.
"""
import math
import random

from mathutils import Vector

import interior_lib as L


class Frame:
    """Local frame: origin (world XY), u = along axis, v = left normal, z measured from finished floor."""

    def __init__(self, origin, u_angle_rad, z0=None):
        self.o = Vector((origin[0], origin[1], 0.0))
        self.u = Vector((math.cos(u_angle_rad), math.sin(u_angle_rad), 0.0))
        self.v = Vector((-math.sin(u_angle_rad), math.cos(u_angle_rad), 0.0))
        self.yaw = u_angle_rad
        self.z0 = L.FIN if z0 is None else z0

    def p(self, u, v, z=0.0):
        return self.o + self.u * u + self.v * v + Vector((0, 0, self.z0 + z))

    def box(self, m, u0, u1, v0, v1, z0, z1, mat, bevel=0.0, segments=2):
        c = self.p((u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2)
        m.box((abs(u1 - u0), abs(v1 - v0), abs(z1 - z0)), c, mat, yaw=self.yaw, bevel=bevel, segments=segments)

    def cyl(self, m, u, v, z0, z1, radius, mat, segments=24, radius_top=None):
        m.cylinder(radius, z1 - z0, self.p(u, v, (z0 + z1) / 2), mat, segments=segments, radius_top=radius_top)

    def tube(self, m, a, b, radius, mat, segments=12):
        m.tube(self.p(*a), self.p(*b), radius, mat, segments=segments)

    def slab(self, m, poly_uz, v0, v1, mat):
        """Polygon in the (u, z) plane extruded between v0 and v1."""
        bm = m.bm
        before = m._begin()
        front = [bm.verts.new(self.p(u, v0, z)) for u, z in poly_uz]
        back = [bm.verts.new(self.p(u, v1, z)) for u, z in poly_uz]
        faces = [bm.faces.new(list(reversed(front))), bm.faces.new(back)]
        n = len(poly_uz)
        for i in range(n):
            j = (i + 1) % n
            faces.append(bm.faces.new((front[i], front[j], back[j], back[i])))
        for f in faces:
            f.tag = False
        m._finish(before, mat)


def clipped_rect(u0, u1, z0, z1, umax, samples=6):
    """Rectangle in (u, z) clipped on the far side by u <= umax(z). Returns polygon or None."""
    zs = [z0 + (z1 - z0) * i / samples for i in range(samples + 1)]
    right = [(min(u1, umax(z)), z) for z in zs]
    if all(r[0] <= u0 + 0.01 for r in right):
        return None
    right = [(max(u0 + 0.01, u), z) for u, z in right]
    return [(u0, z0)] + right + [(u0, z1)]


# ----------------------------------------------------------------------------- walls

def duct_face_radius(z_world):
    """Inner face radius of a Dyson duct measured along its centre line (ray-cast samples)."""
    table = [(-12.23, 21.50), (-12.0, 21.89), (-11.0, 23.52), (-9.6, 25.44), (-9.0, 26.25)]
    for (za, ra), (zb, rb) in zip(table, table[1:]):
        if z_world <= zb:
            t = (z_world - za) / (zb - za)
            return ra + (rb - ra) * t
    return table[-1][1]


def palace_wall(M, name, col, angle_deg, r_start, r_end=None, openings=(), thickness=0.16, sides=(1, -1),
                side_finish=None, into_duct=True):
    """Full-height radial palace wall from r_start outwards to the Dyson duct (or r_end).

    openings: list of (u0, u1, height) door openings measured from r_start.
    Both faces: walnut base + wainscot, gold chair rail, silk panels with gilded boiserie frames, crown moulding.
    side_finish: optional dict {side: 'silk'|'plain'} to simplify a face.
    """
    fr = Frame(L.P(angle_deg, r_start), math.radians(angle_deg))
    H = L.CEIL - L.FIN
    zw = lambda z: L.FIN + z  # noqa: E731

    def umax(z):
        if r_end is not None:
            return r_end - r_start
        return duct_face_radius(zw(z)) + (0.15 if into_duct else -0.02) - r_start

    m = L.Mesh(name)
    t2 = thickness / 2
    # Solid segments between openings
    cuts = [0.0]
    for u0, u1, h in sorted(openings):
        cuts += [u0, u1]
    cuts.append(1e6)
    segments = [(cuts[i], cuts[i + 1]) for i in range(0, len(cuts), 2)]
    for s0, s1 in segments:
        poly = clipped_rect(s0, s1, 0.0, H, umax)
        if poly:
            fr.slab(m, poly, -t2, t2, M['plaster'])
    for u0, u1, h in openings:
        fr.slab(m, [(u0, h), (u1, h), (u1, H), (u0, H)], -t2, t2, M['plaster'])

    finish = side_finish or {}
    for side in sides:
        s = side
        kind = finish.get(side, 'silk')

        def layer(z0, z1, depth, mat, inset=0.0, skip_openings=True):
            spans = segments if skip_openings else [(0.0, 1e6)]
            for s0, s1 in spans:
                poly = clipped_rect(s0 + inset, s1 - inset, z0, z1, lambda z: umax(z) - 0.02)
                if poly:
                    fr.slab(m, poly, s * t2, s * (t2 + depth), mat)

        layer(0.0, 0.16, 0.022, M['ebony'])
        layer(0.16, 0.19, 0.03, M['gold'])
        if kind == 'silk':
            layer(0.19, 0.92, 0.014, M['walnut'])
            layer(0.92, 0.98, 0.035, M['gold'])
            layer(0.98, H - 0.34, 0.006, M['silk'])
            layer(H - 0.34, H - 0.30, 0.03, M['gold'])
            layer(H - 0.30, H, 0.07, M['plaster'])
            # Gilded boiserie frames on the silk
            for s0, s1 in segments:
                u = s0 + 0.35
                while True:
                    w = 1.25
                    top = H - 0.55
                    if u + w > min(s1 - 0.25, umax(top) - 0.35):
                        break
                    for a, b, c, d in ((u, u + w, 1.18, 1.21), (u, u + w, top - 0.03, top),
                                       (u, u + 0.03, 1.18, top), (u + w - 0.03, u + w, 1.18, top)):
                        fr.box(m, a, b, s * (t2 + 0.006), s * (t2 + 0.022), c, d, M['gold'])
                    u += w + 0.3
        else:
            layer(0.19, H - 0.30, 0.006, M['plaster'])
            layer(H - 0.30, H, 0.07, M['plaster'])
    # Door casings (gold architrave) around each opening, both faces
    for u0, u1, h in openings:
        for side in sides:
            for a, b, c, d in ((u0 - 0.12, u0, 0, h + 0.12), (u1, u1 + 0.12, 0, h + 0.12), (u0 - 0.12, u1 + 0.12, h, h + 0.12)):
                fr.box(m, a, b, side * t2, side * (t2 + 0.04), c, d, M['gold'])
        fr.box(m, u0, u1, -t2, t2, 0, 0.012, M['nero'])  # marble threshold
    ob = m.build(col, props={'element': 'palace wall'})
    return ob, fr


def double_door(M, name, col, fr, u0, u1, height, open_deg=0.0):
    """Two walnut leaves with gilded raised-panel mouldings and long pulls; each leaf pivots at its hinge."""
    leaves = []
    width = (u1 - u0) / 2
    for i, (hinge_u, direction) in enumerate(((u0, 1), (u1, -1))):
        m = L.Mesh(f'{name} - Leaf {"L" if i == 0 else "R"}')
        # Authored around the hinge at local origin, leaf extends along +x (or -x)
        lf = Frame((0, 0), 0.0, z0=0.0)
        a, b = (0.004, width - 0.004) if direction == 1 else (-width + 0.004, -0.004)
        lf.box(m, a, b, -0.025, 0.025, 0.005, height - 0.005, M['walnut'], bevel=0.004)
        inset_a, inset_b = (a + 0.12, b - 0.12)
        for v in (-0.027, 0.027):
            for z0, z1 in ((0.25, height * 0.45), (height * 0.52, height - 0.22)):
                for pa, pb, pc, pd in ((inset_a, inset_b, z0, z0 + 0.03), (inset_a, inset_b, z1 - 0.03, z1),
                                       (inset_a, inset_a + 0.03, z0, z1), (inset_b - 0.03, inset_b, z0, z1)):
                    lf.box(m, pa, pb, v - 0.004, v + 0.004, pc, pd, M['gold'])
        pull_u = b - 0.1 if direction == 1 else a + 0.1
        for v in (-0.06, 0.06):
            lf.cyl(m, pull_u, v, 0.8, 1.55, 0.014, M['gold'], segments=12)
            for zz in (0.85, 1.5):
                lf.box(m, pull_u - 0.008, pull_u + 0.008, math.copysign(0.025, v), v, zz - 0.01, zz + 0.01, M['gold'])
        hinge = fr.p(hinge_u, 0.0, 0.0)
        ob = m.build(col, location=hinge, rotation_z=fr.yaw + math.radians(open_deg) * direction,
                     props={'element': 'door leaf', 'pivot': 'hinge'})
        leaves.append(ob)
    return leaves


# ----------------------------------------------------------------------------- soft furnishings

def rug(M, name, col, fr, u0, u1, v0, v1, mat, border_mat=None):
    m = L.Mesh(name)
    fr.box(m, u0, u1, v0, v1, 0.0, 0.012, mat, bevel=0.004)
    if border_mat is not None:
        for a, b, c, d in ((u0, u1, v0, v0 + 0.22), (u0, u1, v1 - 0.22, v1), (u0, u0 + 0.22, v0, v1), (u1 - 0.22, u1, v0, v1)):
            fr.box(m, a, b, c, d, 0.0, 0.014, border_mat, bevel=0.003)
    return m.build(col, props={'element': 'rug'})


def drapes(M, name, col, angle_center_deg, half_span_deg, mat, lining=None, r=None, pairs=True):
    """Floor-to-ceiling pleated velvet drapes with gold tiebacks and a gilded curtain rod, at the glazing line."""
    m = L.Mesh(name)
    H = L.CEIL - L.FIN
    r = r if r is not None else 29.35
    for sign in ((-1, 1) if pairs else (1,)):
        a_mid = angle_center_deg + sign * half_span_deg
        width = 1.35
        folds = 9
        base = L.P(a_mid, r)
        tang = Vector((-math.sin(math.radians(a_mid)), math.cos(math.radians(a_mid)), 0))
        radial = Vector((math.cos(math.radians(a_mid)), math.sin(math.radians(a_mid)), 0))
        path = [base + tang * (-width / 2 + width * i / 48) for i in range(49)]
        # Pleated ribbon: a sine offset toward the room makes the folds; the tieback pinches it at 1.05 m.
        bm = m.bm
        before = m._begin()
        verts_rows = []
        for i, p in enumerate(path):
            t = i / 48
            pleat = 0.075 * math.sin(t * folds * 2 * math.pi)
            row = []
            for z in (0.02, 0.9, 1.05, 1.2, H - 0.18):
                pinch = 0.55 if abs(z - 1.05) < 0.2 else 1.0
                off = tang * ((t - 0.5) * width * (pinch - 1.0))
                row.append(bm.verts.new(p + off - radial * (0.06 + pleat) + Vector((0, 0, z))))
            verts_rows.append(row)
        for i in range(48):
            for k in range(4):
                bm.faces.new((verts_rows[i][k], verts_rows[i + 1][k], verts_rows[i + 1][k + 1], verts_rows[i][k + 1]))
        m._finish(before, mat)
        # Gold tieback
        tie = base - radial * 0.1 + Vector((0, 0, 1.05))
        m.cylinder(0.05, 0.08, tie, M['gold'], segments=16, axis=radial)
    # Rod spanning the pair
    a0 = angle_center_deg - half_span_deg - 1.6
    a1 = angle_center_deg + half_span_deg + 1.6
    steps = 12
    pts = [L.P(a0 + (a1 - a0) * i / steps, r - 0.14, L.CEIL - 0.1) for i in range(steps + 1)]
    for p0, p1 in zip(pts, pts[1:]):
        m.tube(p0, p1, 0.022, M['gold'], segments=10)
    for p in (pts[0], pts[-1]):
        m.sphere(0.05, p, M['gold'], segments=12, rings=6)
    return m.build(col, smooth_angle=60, props={'element': 'drapes'})


# ----------------------------------------------------------------------------- electronics

def tv(M, name, col, fr, u_center, v_face, z_center, diagonal_in, facing=1, backlight=True):
    """Ultra-thin OLED panel. facing=+1 means the screen looks toward +v."""
    w = diagonal_in * 0.0254 * 16 / math.hypot(16, 9)
    h = w * 9 / 16
    m = L.Mesh(name)
    s = facing
    fr.box(m, u_center - w / 2, u_center + w / 2, v_face, v_face + s * 0.035, z_center - h / 2, z_center + h / 2,
           M['lacquer_black'], bevel=0.004)
    fr.box(m, u_center - w / 2 + 0.006, u_center + w / 2 - 0.006, v_face + s * 0.035, v_face + s * 0.037,
           z_center - h / 2 + 0.006, z_center + h / 2 - 0.006, M['screen'])
    if backlight:
        fr.box(m, u_center - w / 2 + 0.1, u_center + w / 2 - 0.1, v_face + s * 0.004, v_face + s * 0.01,
               z_center - h / 2 + 0.1, z_center + h / 2 - 0.1, M['led_warm'])
    ob = m.build(col, props={'element': 'television', 'diagonal_inches': diagonal_in})
    return ob, w, h


# ----------------------------------------------------------------------------- bedroom

def king_bed(M, name, col, fr, u_center, v_head, headboard_mat, bedding_mat, accent_mat):
    """Bed head at v_head, extending toward +v. US Eastern King mattress 1.93 x 2.03 m."""
    m = L.Mesh(name)
    W, Lb = 2.25, 2.35
    u0, u1 = u_center - W / 2, u_center + W / 2
    v0, v1 = v_head + 0.18, v_head + 0.18 + Lb
    fr.box(m, u0 + 0.05, u1 - 0.05, v0 + 0.05, v1 - 0.05, 0.0, 0.06, M['gold'])                 # gilded plinth
    fr.box(m, u0, u1, v0, v1, 0.06, 0.38, headboard_mat, bevel=0.045, segments=3)             # upholstered base
    fr.box(m, u_center - 0.965, u_center + 0.965, v0 + 0.1, v0 + 0.1 + 2.03, 0.38, 0.66, bedding_mat, bevel=0.07,
           segments=3)
    fr.box(m, u_center - 1.06, u_center + 1.06, v0 + 0.85, v1 - 0.02, 0.44, 0.73, bedding_mat, bevel=0.06, segments=3)
    fr.box(m, u_center - 1.08, u_center + 1.08, v1 - 0.75, v1 - 0.25, 0.70, 0.745, accent_mat, bevel=0.015)
    # Headboard: channel tufting in a gilded frame
    hb_w, hb_z0, hb_z1 = 3.4, 0.3, 2.35
    fr.box(m, u_center - hb_w / 2 - 0.08, u_center + hb_w / 2 + 0.08, v_head, v_head + 0.1, hb_z0 - 0.05, hb_z1 + 0.08,
           M['gold'], bevel=0.01)
    channels = 11
    cw = hb_w / channels
    for i in range(channels):
        cu = u_center - hb_w / 2 + cw * (i + 0.5)
        fr.box(m, cu - cw / 2 + 0.006, cu + cw / 2 - 0.006, v_head + 0.08, v_head + 0.2, hb_z0, hb_z1,
               headboard_mat, bevel=0.05, segments=4)
    # Pillows: two euro shams, two kings, one bolster
    for du, mat in ((-0.5, accent_mat), (0.5, accent_mat)):
        fr.box(m, u_center + du - 0.33, u_center + du + 0.33, v0 + 0.14, v0 + 0.32, 0.62, 1.25, mat, bevel=0.08,
               segments=3)
    for du in (-0.48, 0.48):
        fr.box(m, u_center + du - 0.45, u_center + du + 0.45, v0 + 0.33, v0 + 0.55, 0.64, 1.06, bedding_mat, bevel=0.09,
               segments=3)
    m.cylinder(0.12, 1.5, fr.p(u_center, v0 + 0.66, 0.78), accent_mat, segments=20, axis=tuple(fr.u))
    return m.build(col, smooth_angle=50, props={'element': 'bed', 'size': 'Eastern King'})


def bench(M, name, col, fr, u_center, v_center, length, depth, seat_mat):
    m = L.Mesh(name)
    fr.box(m, u_center - length / 2, u_center + length / 2, v_center - depth / 2, v_center + depth / 2, 0.34, 0.49,
           seat_mat, bevel=0.05, segments=3)
    for du in (-length / 2 + 0.07, length / 2 - 0.07):
        for dv in (-depth / 2 + 0.06, depth / 2 - 0.06):
            fr.cyl(m, u_center + du, v_center + dv, 0.0, 0.35, 0.022, M['gold'], segments=12, radius_top=0.03)
    return m.build(col, smooth_angle=50, props={'element': 'bench'})


# ----------------------------------------------------------------------------- dressing room

def garment_materials(M):
    return [M['silk_sheet'], M['velvet_emerald'], M['velvet_oxblood'], M['velvet_sapphire'], M['velvet_blush'],
            M['damask_gold'], M['boucle'], M['velvet_ivory'], M['leather_cognac'], M['lacquer_black']]


def wardrobe_run(M, name, col, fr, u0, u1, v_wall, facing, seed=7, gowns=(0.0, 0.0)):
    """Open boutique wardrobe along a wall: walnut back, gilded posts and rails, hanging garments, hat boxes, shoes.

    facing: +1 garments hang toward +v from v_wall. gowns: (u_a, u_b) sub-range with single long-gown rail.
    """
    rnd = random.Random(seed)
    m = L.Mesh(name)
    s = facing
    fr.box(m, u0, u1, v_wall, v_wall + s * 0.03, 0.0, 2.62, M['walnut'])
    fr.box(m, u0 - 0.03, u1 + 0.03, v_wall, v_wall + s * 0.62, 2.48, 2.54, M['walnut'], bevel=0.006)
    fr.box(m, u0 - 0.03, u1 + 0.03, v_wall + s * 0.6, v_wall + s * 0.64, 2.46, 2.56, M['gold'])
    fr.box(m, u0 - 0.03, u1 + 0.03, v_wall, v_wall + s * 0.62, 0.0, 0.1, M['ebony'])
    n_posts = max(2, int((u1 - u0) / 1.2) + 1)
    for i in range(n_posts):
        pu = u0 + (u1 - u0) * i / (n_posts - 1)
        fr.box(m, pu - 0.02, pu + 0.02, v_wall + s * 0.03, v_wall + s * 0.6, 0.1, 2.48, M['gold'])
    mats = garment_materials(M)

    def hang(rail_z, length, ua, ub, spacing=(0.075, 0.12)):
        fr.tube(m, (ua, v_wall + s * 0.33, rail_z), (ub, v_wall + s * 0.33, rail_z), 0.014, M['gold'], segments=10)
        u = ua + 0.08
        while u < ub - 0.08:
            mat = rnd.choice(mats)
            thick = rnd.uniform(0.025, 0.05)
            ln = length * rnd.uniform(0.82, 1.0)
            fr.box(m, u - thick / 2, u + thick / 2, v_wall + s * 0.12, v_wall + s * 0.54, rail_z - 0.06 - ln,
                   rail_z - 0.06, mat, bevel=0.01)
            fr.tube(m, (u, v_wall + s * 0.14, rail_z - 0.07), (u, v_wall + s * 0.52, rail_z - 0.07), 0.006, M['gold'],
                    segments=6)
            u += rnd.uniform(*spacing)

    ga, gb = gowns
    if gb > ga:
        hang(1.95, 1.62, max(u0, ga), min(u1, gb), spacing=(0.1, 0.16))
        spans = [(u0, ga), (gb, u1)]
    else:
        spans = [(u0, u1)]
    for a, b in spans:
        if b - a < 0.4:
            continue
        hang(2.2, 0.95, a, b)
        hang(1.1, 0.9, a, b)
    # Hat boxes on the top shelf
    u = u0 + 0.25
    while u < u1 - 0.3:
        mat = rnd.choice([M['velvet_ivory'], M['velvet_blush'], M['lacquer_black'], M['damask_gold']])
        rad = rnd.uniform(0.14, 0.2)
        fr.cyl(m, u, v_wall + s * 0.3, 2.54, 2.54 + rnd.uniform(0.14, 0.22), rad, mat, segments=24)
        u += rad * 2 + rnd.uniform(0.12, 0.3)
    return m.build(col, smooth_angle=45, props={'element': 'wardrobe'})


def shoe_wall(M, name, col, fr, u0, u1, v_wall, facing, seed=3):
    rnd = random.Random(seed)
    m = L.Mesh(name)
    s = facing
    fr.box(m, u0, u1, v_wall, v_wall + s * 0.03, 0.0, 2.62, M['walnut'])
    for k in range(7):
        z = 0.25 + k * 0.33
        fr.box(m, u0, u1, v_wall + s * 0.03, v_wall + s * 0.4, z, z + 0.025, M['glass'])
        fr.box(m, u0, u1, v_wall + s * 0.03, v_wall + s * 0.05, z + 0.025, z + 0.035, M['led_warm'])
        u = u0 + 0.08
        while u < u1 - 0.3:
            mat = rnd.choice([M['lacquer_black'], M['velvet_oxblood'], M['gold'], M['leather_ivory'], M['velvet_blush'],
                              M['leather_cognac']])
            for pair in (0, 0.105):
                fr.box(m, u + pair, u + pair + 0.085, v_wall + s * 0.08, v_wall + s * 0.34, z + 0.025,
                       z + 0.025 + rnd.uniform(0.06, 0.12), mat, bevel=0.02)
            u += 0.3
    for uu in (u0, u1):
        fr.box(m, uu - 0.02, uu + 0.02, v_wall, v_wall + s * 0.42, 0.0, 2.62, M['gold'])
    return m.build(col, smooth_angle=45, props={'element': 'shoe display'})


def jewelry_island(M, name, col, fr, u_center, v_center, length=2.6, depth=1.1):
    m = L.Mesh(name)
    u0, u1 = u_center - length / 2, u_center + length / 2
    v0, v1 = v_center - depth / 2, v_center + depth / 2
    fr.box(m, u0 + 0.06, u1 - 0.06, v0 + 0.06, v1 - 0.06, 0.0, 0.08, M['gold'])
    fr.box(m, u0, u1, v0, v1, 0.08, 0.82, M['walnut'], bevel=0.01)
    for k in range(4):
        du = u0 + 0.1 + k * (length - 0.2) / 4
        for side_v in (v0 - 0.004, v1 + 0.004):
            fr.box(m, du + 0.03, du + (length - 0.2) / 4 - 0.03, side_v - 0.002, side_v + 0.002, 0.2, 0.74, M['gold'])
            fr.box(m, du + (length - 0.2) / 8 - 0.12, du + (length - 0.2) / 8 + 0.12, side_v - 0.012, side_v + 0.012,
                   0.46, 0.48, M['gold'])
    fr.box(m, u0 - 0.03, u1 + 0.03, v0 - 0.03, v1 + 0.03, 0.82, 0.86, M['marble'], bevel=0.006)
    fr.box(m, u0 + 0.1, u1 - 0.1, v0 + 0.1, v1 - 0.1, 0.86, 0.87, M['velvet_oxblood'])
    fr.box(m, u0 + 0.08, u1 - 0.08, v0 + 0.08, v1 - 0.08, 0.99, 1.0, M['glass'])
    for uu in (u0 + 0.08, u1 - 0.08):
        for vv in (v0 + 0.08, v1 - 0.08):
            fr.cyl(m, uu, vv, 0.86, 0.99, 0.012, M['gold'], segments=8)
    rnd = random.Random(11)
    for _ in range(18):
        fr.cyl(m, rnd.uniform(u0 + 0.2, u1 - 0.2), rnd.uniform(v0 + 0.2, v1 - 0.2), 0.87, 0.88,
               rnd.uniform(0.02, 0.045), rnd.choice([M['gold'], M['chrome'], M['glass']]), segments=16)
    return m.build(col, smooth_angle=45, props={'element': 'jewelry island'})


def vanity(M, name, col, fr, u_center, v_wall, facing=1, width=1.9):
    """Hollywood vanity: marble-topped walnut desk on gilded legs, bulb-framed mirror, makeup and perfume set."""
    rnd = random.Random(5)
    m = L.Mesh(name)
    s = facing
    u0, u1 = u_center - width / 2, u_center + width / 2
    d0, d1 = v_wall + s * 0.02, v_wall + s * 0.6
    fr.box(m, u0, u1, d0, d1, 0.72, 0.77, M['marble'], bevel=0.006)
    fr.box(m, u0 + 0.03, u1 - 0.03, d0, d1 - s * 0.03, 0.56, 0.72, M['lacquer_ivory'], bevel=0.006)
    for k in range(3):
        a = u0 + 0.06 + k * (width - 0.12) / 3
        b = a + (width - 0.12) / 3 - 0.02
        fr.box(m, a, b, d1 - s * 0.035, d1 - s * 0.025, 0.58, 0.7, M['lacquer_ivory'], bevel=0.003)
        fr.box(m, (a + b) / 2 - 0.08, (a + b) / 2 + 0.08, d1 - s * 0.025, d1 - s * 0.012, 0.635, 0.645, M['gold'])
    for uu in (u0 + 0.06, u1 - 0.06):
        for vv in (d0 + s * 0.06, d1 - s * 0.06):
            fr.cyl(m, uu, vv, 0.0, 0.56, 0.018, M['gold'], segments=12, radius_top=0.03)
    # Mirror with bulbs
    mw, mz0, mz1 = width - 0.3, 0.95, 2.05
    fr.box(m, u_center - mw / 2 - 0.08, u_center + mw / 2 + 0.08, v_wall, v_wall + s * 0.05, mz0 - 0.08, mz1 + 0.08,
           M['gold'], bevel=0.01)
    fr.box(m, u_center - mw / 2, u_center + mw / 2, v_wall + s * 0.05, v_wall + s * 0.055, mz0, mz1, M['mirror'])
    bulbs = []
    for i in range(7):
        bulbs.append((u_center - mw / 2 + mw * i / 6, mz1 + 0.04))
    for i in range(1, 5):
        z = mz0 + (mz1 - mz0) * i / 5
        bulbs += [(u_center - mw / 2 - 0.04, z), (u_center + mw / 2 + 0.04, z)]
    for bu, bz in bulbs:
        m.sphere(0.032, fr.p(bu, v_wall + s * 0.08, bz), M['bulb'], segments=12, rings=6)
    # Makeup, brushes, perfume on a brass tray
    fr.box(m, u0 + 0.15, u0 + 0.65, d0 + s * 0.12, d0 + s * 0.4, 0.77, 0.782, M['brass'], bevel=0.004)
    for i in range(6):
        fr.cyl(m, u0 + 0.22 + i * 0.075, d0 + s * 0.2, 0.782, 0.782 + rnd.uniform(0.07, 0.1), 0.012,
               rnd.choice([M['gold'], M['lacquer_black']]), segments=10)
    for i, (pu, h, r) in enumerate(((u1 - 0.55, 0.16, 0.045), (u1 - 0.42, 0.12, 0.038), (u1 - 0.3, 0.2, 0.035))):
        fr.cyl(m, pu, d0 + s * 0.28, 0.77, 0.77 + h, r, M['glass'], segments=18)
        fr.cyl(m, pu, d0 + s * 0.28, 0.77 + h, 0.77 + h + 0.03, r * 0.45, M['gold'], segments=12)
    fr.cyl(m, u_center + 0.1, d0 + s * 0.2, 0.77, 0.89, 0.04, M['lacquer_ivory'], segments=16)
    for i in range(7):
        ang = i / 7 * math.tau
        base = fr.p(u_center + 0.1 + 0.02 * math.cos(ang), d0 + s * 0.2 + 0.02 * math.sin(ang), 0.8)
        tip = base + Vector((0.03 * math.cos(ang), 0.03 * math.sin(ang), 0.18))
        m.tube(base, tip, 0.005, M['ebony'], segments=6)
    for i in range(3):
        fr.cyl(m, u0 + 0.85 + i * 0.12, d0 + s * 0.42, 0.77, 0.785, 0.045, M['gold'], segments=20)
    return m.build(col, smooth_angle=45, props={'element': 'vanity'})


def media_console(M, name, col, fr, u_center, v_back, facing, length, depth=0.5, height=0.5, lift=0.18):
    m = L.Mesh(name)
    s = facing
    u0, u1 = u_center - length / 2, u_center + length / 2
    fr.box(m, u0, u1, v_back, v_back + s * depth, lift, lift + height, M['ebony'], bevel=0.008)
    fr.box(m, u0 - 0.01, u1 + 0.01, v_back, v_back + s * (depth + 0.01), lift + height, lift + height + 0.035,
           M['nero'], bevel=0.004)
    fr.box(m, u0 + 0.05, u1 - 0.05, v_back + s * 0.05, v_back + s * (depth - 0.05), lift - 0.012, lift, M['led_warm'])
    n = max(2, int(length / 0.9))
    for i in range(n):
        a = u0 + 0.03 + i * (length - 0.06) / n
        b = a + (length - 0.06) / n - 0.02
        fr.box(m, a, b, v_back + s * depth, v_back + s * (depth + 0.008), lift + 0.04, lift + height - 0.04, M['ebony'],
               bevel=0.003)
        fr.box(m, (a + b) / 2 - 0.15, (a + b) / 2 + 0.15, v_back + s * (depth + 0.008), v_back + s * (depth + 0.016),
               lift + height - 0.1, lift + height - 0.09, M['gold'])
    return m.build(col, props={'element': 'media console'})


def fluted_panel(M, name, col, fr, u0, u1, v_face, facing, z0, z1, mat, flute=0.06, trim=True):
    m = L.Mesh(name)
    s = facing
    fr.box(m, u0, u1, v_face, v_face + s * 0.02, z0, z1, mat)
    u = u0
    while u < u1 - flute * 0.5:
        fr.box(m, u + 0.004, u + flute - 0.004, v_face + s * 0.02, v_face + s * 0.045, z0, z1, mat, bevel=0.012,
               segments=3)
        u += flute
    if trim:
        for z in (z0, z1 - 0.03):
            fr.box(m, u0 - 0.02, u1 + 0.02, v_face, v_face + s * 0.06, z, z + 0.03, M['gold'])
        for uu in (u0 - 0.03, u1):
            fr.box(m, uu, uu + 0.03, v_face, v_face + s * 0.06, z0, z1, M['gold'])
    return m.build(col, smooth_angle=40, props={'element': 'fluted panel'})


# ============================================================================= kitchen

def kitchen_wall(M, name, col, fr, u_center, facing=-1, length=7.0):
    """Full-height chef's wall: fridge & freezer columns, range with gilded hood, marble backsplash, ovens, wine column.

    Front face at v=0; the kitchen is on the `facing` side.
    """
    s = facing
    H = L.CEIL - L.FIN
    m = L.Mesh(name)
    D = 0.66
    u0, u1 = u_center - length / 2, u_center + length / 2
    back = -s * D

    def door(a, b, z0, z1, mat, handle='vertical'):
        fr.box(m, a + 0.004, b - 0.004, 0, s * 0.022, z0 + 0.004, z1 - 0.004, mat, bevel=0.004)
        if handle == 'vertical':
            hu = b - 0.06 if (a + b) / 2 < u_center else a + 0.06
            fr.box(m, hu - 0.009, hu + 0.009, s * 0.022, s * 0.06, z0 + 0.25, min(z1 - 0.2, z0 + 1.3), M['gold'])
        elif handle == 'bar':
            fr.box(m, (a + b) / 2 - 0.16, (a + b) / 2 + 0.16, s * 0.022, s * 0.05, z1 - 0.08, z1 - 0.06, M['gold'])

    fr.box(m, u0, u1, 0, back, 0.0, 0.1, M['ebony'])                                  # recessed plinth
    fr.box(m, u0 - 0.02, u1 + 0.02, s * 0.03, back, H - 0.14, H, M['lacquer_ivory'])  # crown
    fr.box(m, u0 - 0.03, u1 + 0.03, s * 0.035, s * 0.05, H - 0.15, H - 0.12, M['gold'])
    cols = [(u0, u0 + 0.92, 'Refrigerator'), (u0 + 0.92, u0 + 1.84, 'Freezer'), (u1 - 1.84, u1 - 0.92, 'Ovens'),
            (u1 - 0.92, u1, 'Wine')]
    for a, b, kind in cols:
        fr.box(m, a, b, 0, back, 0.1, H - 0.14, M['lacquer_ivory'])
        if kind in ('Refrigerator', 'Freezer'):
            door(a, b, 0.1, H - 0.14, M['steel'])
        elif kind == 'Ovens':
            door(a, b, 0.1, 0.75, M['lacquer_ivory'], 'bar')
            for z0 in (0.8, 1.45):
                fr.box(m, a + 0.05, b - 0.05, 0, s * 0.02, z0, z0 + 0.6, M['lacquer_black'], bevel=0.004)
                fr.box(m, a + 0.12, b - 0.12, s * 0.02, s * 0.024, z0 + 0.12, z0 + 0.45, M['screen'])
                fr.box(m, a + 0.15, b - 0.15, s * 0.02, s * 0.06, z0 + 0.52, z0 + 0.54, M['gold'])
            door(a, b, 2.1, H - 0.14, M['lacquer_ivory'], 'bar')
        else:
            door(a, b, 0.1, 0.75, M['lacquer_ivory'], 'bar')
            fr.box(m, a + 0.04, b - 0.04, 0, s * 0.015, 0.8, 2.3, M['gold'])
            fr.box(m, a + 0.07, b - 0.07, s * 0.015, s * 0.02, 0.83, 2.27, M['glass'])
            fr.box(m, a + 0.07, b - 0.07, -s * 0.5, -s * 0.52, 0.83, 2.27, M['onyx_glow'])
            for k in range(8):
                z = 0.88 + k * 0.175
                fr.box(m, a + 0.07, b - 0.07, -s * 0.02, -s * 0.5, z, z + 0.012, M['walnut'])
                for i in range(6):
                    fr.tube(m, (a + 0.14 + i * 0.12, -s * 0.06, z + 0.045), (a + 0.14 + i * 0.12, -s * 0.42, z + 0.045),
                            0.036, [M['lacquer_black'], M['velvet_oxblood'], M['glass']][(i + k) % 3], segments=10)
            door(a, b, 2.35, H - 0.14, M['lacquer_ivory'], 'bar')
    # Central cooking wall
    ca, cb = u0 + 1.84, u1 - 1.84
    for a, b in ((ca, u_center - 0.65), (u_center + 0.65, cb)):
        fr.box(m, a, b, 0, back, 0.1, 0.88, M['lacquer_ivory'])
        n = max(1, round((b - a) / 0.6))
        for i in range(n):
            da = a + (b - a) * i / n
            db = a + (b - a) * (i + 1) / n
            door(da, db, 0.1, 0.62, M['lacquer_ivory'], 'bar')
            door(da, db, 0.62, 0.88, M['lacquer_ivory'], 'bar')
    fr.box(m, ca - 0.01, cb + 0.01, s * 0.04, back, 0.88, 0.93, M['marble'], bevel=0.004)
    fr.box(m, ca, cb, -s * (D - 0.02), back, 0.93, H - 0.14, M['marble'])
    # Range
    fr.box(m, u_center - 0.65, u_center + 0.65, s * 0.02, back, 0.1, 0.9, M['lacquer_black'], bevel=0.006)
    fr.box(m, u_center - 0.58, u_center + 0.58, s * 0.022, s * 0.03, 0.18, 0.62, M['screen'])
    fr.box(m, u_center - 0.45, u_center + 0.45, s * 0.03, s * 0.07, 0.66, 0.68, M['gold'])
    for i in range(6):
        fr.cyl(m, u_center - 0.5 + i * 0.2, s * 0.035, 0.74, 0.76, 0.028, M['gold'], segments=14)
    fr.box(m, u_center - 0.65, u_center + 0.65, s * 0.02, back, 0.9, 0.93, M['lacquer_black'])
    for i in range(3):
        for j in range(2):
            fr.cyl(m, u_center - 0.42 + i * 0.42, -s * (0.18 + j * 0.28), 0.93, 0.95, 0.1, M['steel'], segments=20)
    # Gilded hood canopy
    hz0, hz1 = 2.05, H - 0.14
    hood = [(u_center - 0.82, hz0), (u_center + 0.82, hz0), (u_center + 0.45, hz1), (u_center - 0.45, hz1)]
    fr.slab(m, hood, s * 0.12, back, M['gold'])
    fr.box(m, u_center - 0.86, u_center + 0.86, s * 0.14, back, hz0 - 0.06, hz0, M['ebony'])
    # Floating walnut shelves with ceramics either side of the hood
    for a, b in ((ca + 0.1, u_center - 1.0), (u_center + 1.0, cb - 0.1)):
        for z in (1.55, 2.05):
            fr.box(m, a, b, 0, -s * (D - 0.34), z, z + 0.05, M['walnut'], bevel=0.004)
            fr.box(m, a, b, -s * (D - 0.34), -s * (D - 0.33), z - 0.006, z, M['led_warm'])
            k = a + 0.12
            while k < b - 0.1:
                fr.cyl(m, k, -s * (D - 0.5), z + 0.05, z + 0.05 + 0.18, 0.06, M['porcelain'], segments=16)
                k += 0.22
    return m.build(col, smooth_angle=40, props={'element': 'kitchen wall'})


def waterfall_island(M, name, col, fr, u_center, v_center, length=5.0, depth=1.4, sink_side=1):
    m = L.Mesh(name)
    u0, u1 = u_center - length / 2, u_center + length / 2
    v0, v1 = v_center - depth / 2, v_center + depth / 2
    H = 0.93
    fr.box(m, u0 + 0.06, u1 - 0.06, v0 + 0.15, v1 - 0.15, 0.0, 0.1, M['gold'])
    fr.box(m, u0 + 0.06, u1 - 0.06, v0 + 0.05, v1 - 0.28, 0.1, H - 0.05, M['ebony'], bevel=0.006)
    n = 6
    for i in range(n):
        a = u0 + 0.1 + (length - 0.2) * i / n
        b = a + (length - 0.2) / n - 0.02
        fr.box(m, a, b, v0 + 0.035, v0 + 0.05, 0.14, H - 0.1, M['ebony'], bevel=0.003)
        fr.box(m, (a + b) / 2 - 0.18, (a + b) / 2 + 0.18, v0 + 0.02, v0 + 0.035, H - 0.2, H - 0.185, M['gold'])
    fr.box(m, u0, u1, v0, v1, H - 0.05, H, M['marble'], bevel=0.004)
    for a, b in ((u0, u0 + 0.05), (u1 - 0.05, u1)):
        fr.box(m, a, b, v0, v1, 0.0, H, M['marble'], bevel=0.004)
    # Undermount sink + gold bridge faucet on the cook side
    sv = v1 - 0.4 if sink_side > 0 else v0 + 0.4
    su = u_center - 1.1
    fr.box(m, su - 0.45, su + 0.45, sv - 0.22, sv + 0.22, H - 0.051, H + 0.001, M['steel'])
    fv = sv + (0.3 if sink_side > 0 else -0.3)
    fr.cyl(m, su, fv, H, H + 0.36, 0.02, M['gold'], segments=12)
    m.tube(fr.p(su, fv, H + 0.36), fr.p(su, sv + 0.02 * sink_side, H + 0.32), 0.016, M['gold'], segments=10)
    m.tube(fr.p(su, fv, H + 0.36), fr.p(su, fv, H + 0.4), 0.02, M['gold'], segments=10)
    return m.build(col, smooth_angle=40, props={'element': 'kitchen island'})


# ============================================================================= dining

def banquet_table(M, name, col, fr, length, width, pedestals=3):
    """Table centred on the frame origin, long axis along u."""
    m = L.Mesh(name)
    u0, u1, v0, v1 = -length / 2, length / 2, -width / 2, width / 2
    fr.box(m, u0, u1, v0, v1, 0.72, 0.765, M['walnut'], bevel=0.008)
    fr.box(m, u0 + 0.22, u1 - 0.22, v0 + 0.22, v1 - 0.22, 0.765, 0.767, M['nero'])
    fr.box(m, u0 + 0.26, u1 - 0.26, v0 + 0.26, v1 - 0.26, 0.767, 0.769, M['marble'])
    for a, b, c, d in ((u0 - 0.004, u1 + 0.004, v0 - 0.004, v0 + 0.01), (u0 - 0.004, u1 + 0.004, v1 - 0.01, v1 + 0.004),
                       (u0 - 0.004, u0 + 0.01, v0, v1), (u1 - 0.01, u1 + 0.004, v0, v1)):
        fr.box(m, a, b, c, d, 0.735, 0.75, M['gold'])
    fr.box(m, u0 + 0.3, u1 - 0.3, -0.08, 0.08, 0.3, 0.36, M['ebony'], bevel=0.01)
    for i in range(pedestals):
        u = u0 + 0.9 + (length - 1.8) * i / max(1, pedestals - 1)
        fr.cyl(m, u, 0, 0.0, 0.05, 0.55, M['nero'], segments=40)
        fr.cyl(m, u, 0, 0.05, 0.1, 0.46, M['gold'], segments=40)
        fr.cyl(m, u, 0, 0.1, 0.62, 0.2, M['ebony'], segments=32, radius_top=0.13)
        fr.cyl(m, u, 0, 0.62, 0.72, 0.2, M['gold'], segments=32, radius_top=0.34)
        for z in (0.28, 0.46):
            fr.cyl(m, u, 0, z, z + 0.02, 0.18, M['gold'], segments=32)
    return m.build(col, smooth_angle=45, props={'element': 'banquet table'})


def place_setting(M, m, fr, u, v, facing_v):
    s = facing_v
    fr.cyl(m, u, v, 0.769, 0.775, 0.165, M['gold'], segments=36)
    fr.cyl(m, u, v, 0.775, 0.79, 0.135, M['porcelain'], segments=36, radius_top=0.14)
    fr.cyl(m, u, v, 0.79, 0.8, 0.095, M['porcelain'], segments=32, radius_top=0.1)
    fr.box(m, u - 0.05, u + 0.05, v - s * 0.02, v + s * 0.07, 0.8, 0.83, M['velvet_ivory'], bevel=0.01)
    for du in (-0.21, -0.24):
        fr.box(m, u + du - 0.006, u + du + 0.006, v - 0.1, v + 0.1, 0.769, 0.773, M['gold'])
    for du in (0.21, 0.24):
        fr.box(m, u + du - 0.006, u + du + 0.006, v - 0.1, v + 0.1, 0.769, 0.773, M['gold'])
    gu, gv = u + 0.22, v + s * -0.2
    fr.cyl(m, gu, gv, 0.769, 0.775, 0.035, M['glass'], segments=16)
    fr.cyl(m, gu, gv, 0.775, 0.88, 0.005, M['glass'], segments=8)
    fr.cyl(m, gu, gv, 0.88, 0.99, 0.02, M['glass'], segments=16, radius_top=0.042)


# ============================================================================= salon & lounges

def pedestal(M, name, col, pos, height=1.1, shaft_mat=None):
    m = L.Mesh(name)
    fr = Frame(pos, 0.0)
    fr.box(m, -0.26, 0.26, -0.26, 0.26, 0.0, 0.12, M['nero'], bevel=0.01)
    fr.box(m, -0.22, 0.22, -0.22, 0.22, 0.12, 0.16, M['gold'])
    fr.cyl(m, 0, 0, 0.16, height - 0.16, 0.16, shaft_mat or M['verde'], segments=32, radius_top=0.14)
    for z in (0.22, height - 0.22):
        fr.cyl(m, 0, 0, z, z + 0.03, 0.175, M['gold'], segments=32)
    fr.box(m, -0.22, 0.22, -0.22, 0.22, height - 0.16, height - 0.1, M['gold'], bevel=0.008)
    fr.box(m, -0.25, 0.25, -0.25, 0.25, height - 0.1, height, M['nero'], bevel=0.01)
    ob = m.build(col, smooth_angle=45, props={'element': 'pedestal'})
    return ob, pos.z + height if hasattr(pos, 'z') else L.FIN + height


def round_table(M, name, col, pos, radius=0.8, height=0.76, top_mat=None, base_mat=None, felt=False):
    m = L.Mesh(name)
    fr = Frame(pos, 0.0)
    fr.cyl(m, 0, 0, 0.0, 0.04, 0.42, base_mat or M['gold'], segments=48)
    fr.cyl(m, 0, 0, 0.04, height - 0.06, 0.34, base_mat or M['gold'], segments=48, radius_top=0.09)
    fr.cyl(m, 0, 0, height - 0.06, height - 0.035, 0.12, M['gold'], segments=32, radius_top=radius * 0.6)
    fr.cyl(m, 0, 0, height - 0.035, height, radius, top_mat or M['marble'], segments=64)
    if felt:
        fr.cyl(m, 0, 0, height, height + 0.004, radius - 0.12, M['felt'], segments=64)
        fr.cyl(m, 0, 0, height - 0.035, height + 0.03, radius + 0.02, M['walnut'], segments=64)
        fr.cyl(m, 0, 0, height + 0.03, height + 0.034, radius + 0.022, M['gold'], segments=64)
    return m.build(col, smooth_angle=40, props={'element': 'round table'})


def sectional(M, name, col, fr, pieces, fabric, base_mat=None, pillow_mat=None):
    """Deep modular sofa. pieces: (u0, u1, v0, v1, back_edge) with back_edge in {'v0','v1','u0','u1', None}."""
    m = L.Mesh(name)
    for u0, u1, v0, v1, back in pieces:
        fr.box(m, u0 + 0.04, u1 - 0.04, v0 + 0.04, v1 - 0.04, 0.0, 0.1, base_mat or M['ebony'])
        fr.box(m, u0, u1, v0, v1, 0.1, 0.3, fabric, bevel=0.04, segments=3)
        su, sv = (u0, u1), (v0, v1)
        bd = 0.26
        if back == 'v0':
            sv = (v0 + bd, v1)
        elif back == 'v1':
            sv = (v0, v1 - bd)
        elif back == 'u0':
            su = (u0 + bd, u1)
        elif back == 'u1':
            su = (u0, u1 - bd)
        along_u = back in ('v0', 'v1', None)
        span = (su[1] - su[0]) if along_u else (sv[1] - sv[0])
        n = max(1, round(span / 1.0))
        for i in range(n):
            if along_u:
                a = su[0] + span * i / n
                fr.box(m, a + 0.01, a + span / n - 0.01, sv[0] + 0.01, sv[1] - 0.01, 0.3, 0.46, fabric, bevel=0.06, segments=3)
            else:
                a = sv[0] + span * i / n
                fr.box(m, su[0] + 0.01, su[1] - 0.01, a + 0.01, a + span / n - 0.01, 0.3, 0.46, fabric, bevel=0.06, segments=3)
        if back == 'v0':
            fr.box(m, u0, u1, v0, v0 + bd, 0.3, 0.82, fabric, bevel=0.07, segments=3)
        elif back == 'v1':
            fr.box(m, u0, u1, v1 - bd, v1, 0.3, 0.82, fabric, bevel=0.07, segments=3)
        elif back == 'u0':
            fr.box(m, u0, u0 + bd, v0, v1, 0.3, 0.82, fabric, bevel=0.07, segments=3)
        elif back == 'u1':
            fr.box(m, u1 - bd, u1, v0, v1, 0.3, 0.82, fabric, bevel=0.07, segments=3)
    return m.build(col, smooth_angle=50, props={'element': 'sectional'})


def platform(M, name, col, fr, u0, u1, v0, v1, height, mat):
    m = L.Mesh(name)
    fr.box(m, u0, u1, v0, v1, 0.0, height, mat, bevel=0.006)
    fr.box(m, u0 - 0.004, u1 + 0.004, v0 - 0.004, v1 + 0.004, height - 0.03, height - 0.02, M['led_warm'])
    fr.box(m, u0 - 0.006, u1 + 0.006, v0 - 0.006, v1 + 0.006, height - 0.012, height, M['gold'])
    return m.build(col, props={'element': 'platform'})


def speaker_tower(M, m, fr, u, v_face, facing, height=2.2, width=0.42):
    s = facing
    fr.box(m, u - width / 2, u + width / 2, v_face, v_face - s * 0.4, 0.0, height, M['lacquer_black'], bevel=0.01)
    fr.box(m, u - width / 2 + 0.03, u + width / 2 - 0.03, v_face + s * 0.002, v_face + s * 0.006, 0.08, height - 0.08,
           M['damask_gold'])
    for z in (0.35, 0.9, 1.45, 1.95):
        fr.cyl(m, u, v_face + s * 0.007, z, z + 0.001, 0.1, M['gold'], segments=24)


def grand_media_wall(M, name, col, fr, width, facing, diag_in):
    """Freestanding full-height media wall centred on the frame origin (u) with the screen on the `facing` side."""
    s = facing
    H = L.CEIL - L.FIN
    m = L.Mesh(name)
    fr.box(m, -width / 2, width / 2, 0.0, -s * 0.35, 0.0, H, M['plaster'])
    fr.box(m, -width / 2 - 0.05, width / 2 + 0.05, s * 0.02, -s * 0.37, 0.0, 0.14, M['nero'])
    fr.box(m, -width / 2 - 0.06, width / 2 + 0.06, s * 0.05, -s * 0.4, H - 0.22, H, M['plaster'])
    fr.box(m, -width / 2 - 0.07, width / 2 + 0.07, s * 0.055, -s * 0.405, H - 0.25, H - 0.22, M['gold'])
    fr.box(m, -width / 2, width / 2, -s * 0.35, -s * 0.37, 0.14, H - 0.25, M['silk'])
    m.build(col, props={'element': 'media wall'})
    fluted_panel(M, name + ' - Fluted Ebony', col, fr, -width / 2 + 0.05, width / 2 - 0.05, 0.0, s, 0.14, H - 0.25,
                 M['ebony'], flute=0.08)
    ob, w, h = tv(M, name + f' - {diag_in}in MicroLED Display', col, fr, 0.0, s * 0.05, 1.58, diag_in, facing=s)
    frame = L.Mesh(name + ' - Gilded Display Surround')
    for a, b, c, d in ((-w / 2 - 0.08, w / 2 + 0.08, 1.58 - h / 2 - 0.08, 1.58 - h / 2),
                       (-w / 2 - 0.08, w / 2 + 0.08, 1.58 + h / 2, 1.58 + h / 2 + 0.08),
                       (-w / 2 - 0.08, -w / 2, 1.58 - h / 2, 1.58 + h / 2), (w / 2, w / 2 + 0.08, 1.58 - h / 2, 1.58 + h / 2)):
        fr.box(frame, a, b, s * 0.045, s * 0.09, c, d, M['gold'], bevel=0.006)
    for u in (-w / 2 - 0.55, w / 2 + 0.55):
        speaker_tower(M, frame, fr, u, s * 0.46, s, height=2.3)
    frame.build(col, smooth_angle=40)
    media_console(M, name + ' - Console', col, fr, 0.0, s * 0.05, s, min(w + 0.6, width - 1.8), depth=0.5, height=0.36,
                  lift=0.12)
    return w, h


# ============================================================================= bar

def curved_bar(M, name, col, a0, a1, r_front, height=1.08):
    """Curved bar centred on the craft axis: backlit onyx front, Nero top with gilded edge, brass foot rail, back counter."""
    m = L.Mesh(name)
    zf = L.FIN
    rb = r_front - 0.62
    m.sector(a0, a1, rb, r_front - 0.06, zf, zf + 0.1, M['ebony'], step_deg=0.5)
    m.sector(a0, a1, rb, r_front - 0.04, zf + 0.1, zf + height - 0.06, M['ebony'], step_deg=0.5)
    n = int((a1 - a0) / 3.2)
    for i in range(n):
        s0 = a0 + (a1 - a0) * i / n + 0.12
        s1 = a0 + (a1 - a0) * (i + 1) / n - 0.12
        m.sector(s0, s1, r_front - 0.04, r_front - 0.01, zf + 0.16, zf + height - 0.14, M['onyx_glow'], step_deg=0.5)
        m.sector(s0 - 0.1, s0, r_front - 0.04, r_front + 0.005, zf + 0.12, zf + height - 0.1, M['gold'], step_deg=0.1)
    m.sector(a0, a1, r_front - 0.04, r_front + 0.005, zf + 0.12, zf + 0.16, M['gold'], step_deg=0.5)
    m.sector(a0, a1, r_front - 0.04, r_front + 0.005, zf + height - 0.14, zf + height - 0.1, M['gold'], step_deg=0.5)
    m.sector(a0 - 0.6, a1 + 0.6, rb - 0.05, r_front + 0.22, zf + height - 0.06, zf + height, M['nero'], step_deg=0.5)
    m.sector(a0 - 0.6, a1 + 0.6, r_front + 0.22, r_front + 0.24, zf + height - 0.065, zf + height + 0.002, M['gold'],
             step_deg=0.5)
    steps = int((a1 - a0) / 1.0)
    pts = [L.P(a0 + (a1 - a0) * i / steps, r_front + 0.2, zf + 0.22) for i in range(steps + 1)]
    for p, q in zip(pts, pts[1:]):
        m.tube(p, q, 0.025, M['brass'], segments=12)
    for i in range(0, steps + 1, 6):
        p = pts[i]
        m.tube(p, L.P(a0 + (a1 - a0) * i / steps, r_front - 0.01, zf + 0.22), 0.015, M['brass'], segments=8)
    # Bartender's back counter
    m.sector(a0, a1, rb - 0.85, rb - 0.25, zf, zf + 0.88, M['ebony'], step_deg=0.5)
    m.sector(a0, a1, rb - 0.87, rb - 0.23, zf + 0.88, zf + 0.92, M['marble'], step_deg=0.5)
    return m.build(col, smooth_angle=35, props={'element': 'bar'})


def back_bar(M, name, col, a0, a1, r_face, seed=9):
    """Tall back bar on an arc: backlit onyx field, glass shelves with bottles and glassware, gilded frame, mirror."""
    rnd = random.Random(seed)
    m = L.Mesh(name)
    zf = L.FIN
    H = L.CEIL - L.FIN
    m.sector(a0, a1, r_face - 0.5, r_face - 0.44, zf, zf + H - 0.15, M['walnut'], step_deg=0.5)
    m.sector(a0 + 1, a1 - 1, r_face - 0.44, r_face - 0.42, zf + 0.95, zf + 2.55, M['onyx_glow'], step_deg=0.5)
    m.sector(a0, a1, r_face - 0.5, r_face, zf, zf + 0.9, M['ebony'], step_deg=0.5)
    m.sector(a0 - 0.3, a1 + 0.3, r_face - 0.52, r_face + 0.02, zf + 0.9, zf + 0.94, M['nero'], step_deg=0.5)
    m.sector(a0 - 0.3, a1 + 0.3, r_face - 0.52, r_face + 0.06, zf + H - 0.18, zf + H - 0.02, M['walnut'], step_deg=0.5)
    m.sector(a0 - 0.3, a1 + 0.3, r_face + 0.04, r_face + 0.07, zf + H - 0.2, zf + H - 0.16, M['gold'], step_deg=0.5)
    for a in (a0, (a0 + a1) / 2, a1):
        m.sector(a - 0.35, a + 0.35, r_face - 0.5, r_face + 0.04, zf + 0.9, zf + H - 0.18, M['gold'], step_deg=0.35)
    bottle_mats = [M['glass'], M['lacquer_black'], M['velvet_emerald'], M['velvet_oxblood'], M['gold']]
    for k, z in enumerate((1.25, 1.7, 2.15)):
        m.sector(a0 + 0.4, a1 - 0.4, r_face - 0.42, r_face - 0.1, zf + z, zf + z + 0.018, M['glass'], step_deg=0.5)
        m.sector(a0 + 0.4, a1 - 0.4, r_face - 0.42, r_face - 0.4, zf + z - 0.012, zf + z, M['led_warm'], step_deg=0.5)
        a = a0 + 0.9
        while a < a1 - 0.9:
            if abs(a - (a0 + a1) / 2) > 0.5:
                p = L.P(a, r_face - 0.26, zf + z + 0.018)
                h = rnd.uniform(0.24, 0.34)
                mat = rnd.choice(bottle_mats)
                m.cylinder(0.037, h * 0.7, p + Vector((0, 0, h * 0.35)), mat, segments=14)
                m.cylinder(0.037, h * 0.12, p + Vector((0, 0, h * 0.76)), mat, segments=14, radius_top=0.013)
                m.cylinder(0.014, h * 0.18, p + Vector((0, 0, h * 0.91)), M['gold'] if rnd.random() < 0.5 else mat,
                           segments=8)
            a += rnd.uniform(0.35, 0.55)
    return m.build(col, smooth_angle=40, props={'element': 'back bar'})


# ============================================================================= grand piano

def grand_piano(M, name, col, pos, yaw):
    """Concert grand (2.74 m) in black piano lacquer with the lid on its long prop; keyboard faces local -Y."""
    m = L.Mesh(name)
    fr = Frame(pos, yaw)
    W, Lp = 1.57, 2.74
    outline = [(0.0, 0.0), (W, 0.0), (W, 0.55)]
    for i in range(1, 13):
        t = i / 12
        x = W - (W - 0.62) * (1 - math.cos(t * math.pi / 2)) - 0.12 * math.sin(t * math.pi)
        y = 0.55 + (1.95 - 0.55) * t
        outline.append((x, y))
    for i in range(1, 9):
        t = i / 8
        ang = t * math.pi / 2
        outline.append((0.62 - 0.62 * math.sin(ang) * 0.55, 1.95 + (Lp - 1.95) * math.sin(ang)))
    outline.append((0.0, Lp - 0.12))
    to_world = lambda x, y: tuple(fr.p(x - W / 2, y)[:2])  # noqa: E731
    pts = [to_world(x, y) for x, y in outline]
    m.prism(pts, L.FIN + 0.62, L.FIN + 0.98, M['lacquer_black'])
    m.prism([to_world(x * 0.985 + 0.012, y * 0.99 + 0.02) for x, y in outline], L.FIN + 0.975, L.FIN + 0.985, M['gold'])
    before = m._begin()
    m.prism(pts, L.FIN + 0.985, L.FIN + 1.005, M['lacquer_black'])
    hinge = fr.p(-W / 2, 0, 1.005)
    m.rotate_new(before, math.radians(-38), hinge, fr.v)
    prop_base = fr.p(W / 2 - 0.2, 1.3, 0.985)
    m.tube(prop_base, prop_base + Vector((0, 0, 0.78)) - fr.u * 0.1, 0.012, M['lacquer_black'], segments=8)
    for x, y in ((0.12, 0.2), (W - 0.12, 0.2), (0.35, Lp - 0.35)):
        fr.cyl(m, x - W / 2, y, 0.05, 0.62, 0.05, M['lacquer_black'], segments=20, radius_top=0.07)
        fr.cyl(m, x - W / 2, y, 0.0, 0.05, 0.035, M['gold'], segments=16)
    fr.box(m, -W / 2 - 0.04, W / 2 + 0.04, -0.3, 0.02, 0.62, 0.74, M['lacquer_black'], bevel=0.01)
    fr.box(m, -W / 2 + 0.06, W / 2 - 0.06, -0.28, 0.0, 0.74, 0.745, M['lacquer_black'])
    kw = (W - 0.16) / 52
    for i in range(52):
        x = -W / 2 + 0.08 + i * kw
        fr.box(m, x + 0.0008, x + kw - 0.0008, -0.28, -0.13, 0.745, 0.768, M['piano_keys'])
    for i in range(51):
        if i % 7 in (2, 6):
            continue
        x = -W / 2 + 0.08 + (i + 1) * kw
        fr.box(m, x - kw * 0.3, x + kw * 0.3, -0.2, -0.13, 0.768, 0.782, M['lacquer_black'])
    fr.box(m, -0.4, 0.4, -0.06, -0.02, 0.8, 1.1, M['lacquer_black'], pitch=0.0)
    fr.box(m, -0.12, 0.12, -0.5, -0.44, 0.0, 0.1, M['lacquer_black'])
    for dx in (-0.06, 0.0, 0.06):
        fr.box(m, dx - 0.015, dx + 0.015, -0.56, -0.44, 0.03, 0.045, M['gold'])
    fr.box(m, -0.4, 0.4, -0.95, -0.6, 0.47, 0.52, M['velvet_oxblood'], bevel=0.02)
    fr.box(m, -0.42, 0.42, -0.97, -0.58, 0.4, 0.47, M['lacquer_black'], bevel=0.01)
    for x in (-0.36, 0.36):
        for y in (-0.92, -0.63):
            fr.cyl(m, x, y, 0.0, 0.4, 0.022, M['lacquer_black'], segments=10)
    return m.build(col, smooth_angle=35, props={'element': 'grand piano'})
