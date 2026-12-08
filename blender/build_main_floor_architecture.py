"""Main floor architecture pass: sky, floors, inlays, coffered ceiling, lighting grid, hull finishes.

Imperial Sky Palace concept: Calacatta / Nero Marquina marble, gold fillets,
Versailles and herringbone parquet, ivory stucco coffers with gold-edged beams.
Re-runnable: rebuilds its own collections; hull finishes are re-assigned by region.
"""
import bpy
import importlib
import json
import math
import os
import sys

ROOT = '/media/rhy/data/OpenAirShipsBlender'
sys.path.insert(0, ROOT)
import interior_lib as L  # noqa: E402
importlib.reload(L)
from mathutils import Vector  # noqa: E402

CHECKPOINT = ROOT + '/AirShip - Before Main Floor Interior.blend'
BLEND_PATH = ROOT + '/AirShip - Meadow Wedding Garden.blend'
if not os.path.exists(CHECKPOINT):
    bpy.ops.wm.save_as_mainfile(filepath=CHECKPOINT, copy=True)

ZONES = {
    'Family & Observation Lounge': (0, 45, 'parquet_honey'),
    'Bar Lounge': (45, 90, 'parquet_dark'),
    'Grand Arrival Salon': (90, 135, 'marble'),
    'Chef Kitchen': (135, 180, 'marble'),
    'Formal Dining Room': (180, 225, 'marble'),
    'Media Great Room': (225, 270, 'parquet_versailles'),
    'Master Suite - Bedroom': (270, 315, 'parquet_versailles'),
    'Master Suite - Dressing & Vanity': (315, 360, 'marble'),
}
R_OUT = 29.85
STAIR_B_OPENING = (85.0, 125.0, 9.5)     # floor opening where the stair arrives from the lower deck
STAIR_A_CEILING = (168.0, 222.0, 9.6)    # ceiling opening where the stair rises to the sun deck

scene = bpy.context.scene

# ----------------------------------------------------------------------------- sky
WORLD_NAME = 'Sky - Kloofendal Partly Cloudy (Poly Haven)'
world = bpy.data.worlds.get(WORLD_NAME)
if world is None:
    if scene.world is not None:
        scene.world.use_fake_user = True
    world = bpy.data.worlds.new(WORLD_NAME)
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(L.PH + '/hdri/kloofendal_48d_partly_cloudy_puresky_4k.exr', check_existing=True)
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = 1.0
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(env.outputs['Color'], bg.inputs['Color'])
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])
scene.world = world

M = L.palette(rebuild=bool(scene.pop('rebuild_palette', False)))
arch = L.zone('00 - Architecture')
floors_col = L.zone('00 - Architecture', 'Floors & Inlays')
ceiling_col = L.zone('00 - Architecture', 'Coffered Ceiling')
lights_col = L.zone('00 - Architecture', 'Recessed Downlights')
for col in (floors_col, ceiling_col, lights_col):
    L.clear_collection(col)


def perp_offset(angle_deg, r, d):
    """Point at radius r along angle, pushed d metres perpendicular (towards increasing angle)."""
    a = math.radians(angle_deg)
    p = L.P(angle_deg, r)
    return p + Vector((-math.sin(a), math.cos(a), 0)) * d


# ----------------------------------------------------------------------------- floors
Z0, Z1 = L.FLOOR, L.FIN
for zname, (a0, a1, key) in ZONES.items():
    m = L.Mesh(f'Floor - {zname} - {M[key].name[5:]}')
    # Split the sector where the stair opening needs a larger inner radius.
    cuts = sorted({a0, a1, *(c for c in STAIR_B_OPENING[:2] if a0 < c < a1)})
    for s0, s1 in zip(cuts, cuts[1:]):
        mid = (s0 + s1) / 2
        r0 = STAIR_B_OPENING[2] if STAIR_B_OPENING[0] <= mid <= STAIR_B_OPENING[1] else L.CORE_R
        m.sector(s0, s1, r0, R_OUT, Z0, Z1, M[key])
    m.build(floors_col, uv_scale=1.0, props={'zone': zname})

    # Border: dark band framing the room, with gold (marble rooms) or brass (wood rooms) fillets.
    band_mat = M['nero'] if key == 'marble' else M['ebony']
    fillet = M['gold'] if key == 'marble' else M['brass']
    b = L.Mesh(f'Floor Inlay - {zname} - Border')
    inner = max(L.CORE_R, STAIR_B_OPENING[2] if a0 < STAIR_B_OPENING[1] and a1 > STAIR_B_OPENING[0] else L.CORE_R) + 1.6
    zt = Z1 + 0.002
    for r_in, r_out in ((inner, inner + 0.45), (27.9, 28.35)):
        b.sector(a0 + 0.8, a1 - 0.8, r_in, r_out, Z0, zt, band_mat)
        b.sector(a0 + 0.8, a1 - 0.8, r_in - 0.07, r_in - 0.035, Z0, zt + 0.001, fillet)
        b.sector(a0 + 0.8, a1 - 0.8, r_out + 0.035, r_out + 0.07, Z0, zt + 0.001, fillet)
    for edge, sign in ((a0, 1), (a1, -1)):
        length = 28.35 - inner
        rm = (inner + 28.35) / 2
        a = math.radians(edge)
        for off, w, mat, h in ((0.9, 0.45, band_mat, zt), (0.9 - 0.26, 0.035, fillet, zt + 0.001),
                               (0.9 + 0.26, 0.035, fillet, zt + 0.001)):
            c = perp_offset(edge, rm, sign * off)
            b.box((w, length, h - Z0), (c.x, c.y, (h + Z0) / 2), mat, yaw=a - math.pi / 2)
    b.build(floors_col, props={'zone': zname})

# Compass-rose medallion at the heart of the Grand Arrival Salon.
mc = L.P(112.5, 17.2)
med = L.Mesh('Floor Inlay - Grand Arrival Salon - Imperial Compass Medallion')


def star(points, r_outer, r_inner, rot_deg):
    pts = []
    for i in range(points * 2):
        r = r_outer if i % 2 == 0 else r_inner
        a = math.radians(rot_deg + 180.0 * i / points)
        pts.append((mc.x + r * math.cos(a), mc.y + r * math.sin(a)))
    return pts


def disc(r, segs=96):
    return [(mc.x + r * math.cos(2 * math.pi * i / segs), mc.y + r * math.sin(2 * math.pi * i / segs)) for i in range(segs)]


med.prism(disc(3.25), Z0, Z1 + 0.002, M['nero'])
med.prism(disc(3.12), Z0, Z1 + 0.003, M['gold'])
med.prism(disc(3.02), Z0, Z1 + 0.004, M['marble'])
med.prism(disc(2.55), Z0, Z1 + 0.0045, M['verde'])
med.prism(disc(2.47), Z0, Z1 + 0.005, M['marble'])
med.prism(star(8, 2.95, 0.72, 112.5), Z0, Z1 + 0.006, M['nero'])
med.prism(star(8, 2.05, 0.62, 112.5 + 22.5), Z0, Z1 + 0.007, M['gold'])
med.prism(disc(0.62), Z0, Z1 + 0.008, M['rosso'])
med.prism(disc(0.52), Z0, Z1 + 0.009, M['gold'])
med.prism(disc(0.44), Z0, Z1 + 0.010, M['nero'])
med.build(floors_col, props={'zone': 'Grand Arrival Salon'})

# Nero Marquina cabochon diamonds across the kitchen floor.
dia = L.Mesh('Floor Inlay - Chef Kitchen - Nero Cabochon Diamonds')
ka, kb = ZONES['Chef Kitchen'][:2]
kc = math.radians((ka + kb) / 2)
origin = L.P((ka + kb) / 2, 19.0)
tx, ty = Vector((-math.sin(kc), math.cos(kc), 0)), Vector((math.cos(kc), math.sin(kc), 0))
count = 0
for i in range(-20, 21):
    for j in range(-14, 14):
        p = origin + tx * (i * 0.9) + ty * (j * 0.9)
        rel = p - L.C
        r = math.hypot(rel.x, rel.y)
        ang = math.degrees(math.atan2(rel.y, rel.x)) % 360
        if not (ka + 1.5 <= ang <= kb - 1.5 and L.CORE_R + 2.3 <= r <= 27.6):
            continue
        dia.box((0.16, 0.16, 0.0025 + 0.02), (p.x, p.y, Z0 + 0.0112), M['nero'], yaw=kc + math.pi / 4)
        count += 1
dia.build(floors_col, props={'zone': 'Chef Kitchen'})

# ----------------------------------------------------------------------------- ceiling
ZC = L.CEIL
ceil = L.Mesh('Ceiling - Ivory Stucco Coffers')
beams = L.Mesh('Ceiling - Gilded Coffer Beams')
cove = L.Mesh('Ceiling - Warm LED Cove Ring')
ring_radii = [10.2, 13.6, 17.0, 20.4, 23.8, 27.2]
radial_step = 11.25
for k in range(8):
    a0 = k * 45.0
    a1 = a0 + 45.0
    cuts = sorted({a0, a1, *(c for c in STAIR_A_CEILING[:2] if a0 < c < a1)})
    for s0, s1 in zip(cuts, cuts[1:]):
        mid = (s0 + s1) / 2
        r0 = STAIR_A_CEILING[2] if STAIR_A_CEILING[0] <= mid <= STAIR_A_CEILING[1] else L.CORE_R
        ceil.sector(s0, s1, r0, 32.0, ZC - 0.015, ZC, M['ceiling'])
depth = 0.16
for r in ring_radii:
    beams.sector(0, 360, r - 0.13, r + 0.13, ZC - depth, ZC - 0.015, M['plaster'], step_deg=1.5)
    beams.sector(0, 360, r - 0.145, r - 0.125, ZC - depth - 0.012, ZC - 0.015, M['gold'], step_deg=1.5)
    beams.sector(0, 360, r + 0.125, r + 0.145, ZC - depth - 0.012, ZC - 0.015, M['gold'], step_deg=1.5)
    beams.sector(0, 360, r - 0.125, r + 0.125, ZC - depth - 0.006, ZC - depth + 0.001, M['gold'], step_deg=1.5)
for k in range(int(360 / radial_step)):
    a = k * radial_step
    if k % 4 == 0:
        continue  # duct lines: ducts already articulate the bay edges
    r0, r1 = ring_radii[0], ring_radii[-1]
    rm = (r0 + r1) / 2
    c = L.P(a, rm, ZC - depth / 2 - 0.0075)
    yaw = math.radians(a) - math.pi / 2
    beams.box((0.26, r1 - r0, depth - 0.015), c, M['plaster'], yaw=yaw)
    gb = L.P(a, rm, ZC - depth - 0.0025)
    beams.box((0.25, r1 - r0, 0.007), gb, M['gold'], yaw=yaw)
    for side in (-0.135, 0.135):
        g = perp_offset(a, rm, side)
        beams.box((0.02, r1 - r0, depth + 0.012 - 0.015), (g.x, g.y, ZC - (depth + 0.012 + 0.015) / 2), M['gold'],
                  yaw=yaw)
cove.sector(0, 360, 9.62, 9.7, ZC - 0.1, ZC - 0.015, M['led_warm'], step_deg=2)
cove.sector(0, 360, 9.5, 9.62, ZC - 0.12, ZC - 0.015, M['gold'], step_deg=2)
ceil.build(ceiling_col)
beams.build(ceiling_col)
cove.build(ceiling_col)

# Recessed downlight trims + spot lights in each coffer centre.
trims = L.Mesh('Ceiling - Recessed Downlight Trims')
n_lights = 0
for ri in range(len(ring_radii) - 1):
    r = (ring_radii[ri] + ring_radii[ri + 1]) / 2
    for k in range(int(360 / radial_step)):
        a = (k + 0.5) * radial_step
        if STAIR_A_CEILING[0] <= a <= STAIR_A_CEILING[1] and r < 12:
            continue
        p = L.P(a, r, ZC - 0.02)
        trims.cylinder(0.075, 0.012, p, M['gold'], segments=20)
        trims.cylinder(0.052, 0.014, p + Vector((0, 0, -0.001)), M['led_warm'], segments=20)
        L.light(f'Downlight {ri + 1}-{k + 1:02d}', 'SPOT', p + Vector((0, 0, -0.03)), 30.0, lights_col,
                size=0.05, spot_deg=100)
        n_lights += 1
trims.build(ceiling_col)

# Warm fill: two broad ceiling panels per bay stand in for chandeliers and cove bounce.
fill_col = L.zone('00 - Architecture', 'Warm Ambient Fill')
L.clear_collection(fill_col)
for k in range(8):
    for r, a_off in ((14.5, 22.5), (23.0, 22.5)):
        a = k * 45 + a_off
        L.light(f'Ambient Fill {k + 1}-{int(r)}', 'AREA', L.P(a, r, ZC - 0.25), 300.0, fill_col,
                color=(1.0, 0.80, 0.58), size=5.0, specular=0.0)

# Window glass: blended transparency renders cleanly from inside (dithered alpha was grainy).
glass = bpy.data.materials.get('Airship Glass - Structural Blue')
if glass is not None:
    glass.surface_render_method = 'BLENDED'
    glass.use_transparency_overlap = False

# ----------------------------------------------------------------------------- hull finishes
hull = bpy.data.objects['Airship - Complete Exterior']
me = hull.data
mw = hull.matrix_world
nm = mw.to_3x3().inverted().transposed()


def slot(mat):
    for i, m in enumerate(me.materials):
        if m == mat:
            return i
    me.materials.append(mat)
    return len(me.materials) - 1


duct_mat = L.solid_mat('IS - Duct Column Venetian Plaster', (0.9, 0.86, 0.78, 1), roughness=0.3, coat=0.4)
core_mat = M['nero']
frame_mat = M['bronze']
s_duct, s_core, s_frame = slot(duct_mat), slot(core_mat), slot(frame_mat)
counts = {'duct': 0, 'core': 0, 'frame': 0}
for poly in me.polygons:
    c = mw @ poly.center
    if not (L.FLOOR + 0.03 < c.z < L.CEIL - 0.03):
        continue
    n = (nm @ poly.normal).normalized()
    if abs(n.z) > 0.85:
        continue
    rel = c - L.C
    r = math.hypot(rel.x, rel.y)
    ang = math.degrees(math.atan2(rel.y, rel.x)) % 360
    dth = abs((ang + 22.5) % 45 - 22.5)
    if r < 8.6:
        poly.material_index = s_core; counts['core'] += 1
    elif r > 20.5 and r * math.sin(math.radians(dth)) < 4.2:
        poly.material_index = s_duct; counts['duct'] += 1
    elif r > L.glass_radius(c.z) - 0.6:
        poly.material_index = s_frame; counts['frame'] += 1
me.update()

# ----------------------------------------------------------------------------- tour cameras
cams = L.zone('Tour Cameras')
EYE = L.FIN + 1.6
tour = {
    'Tour - Arrival Salon from Stairs': (L.P(128, 11.2, EYE), L.P(105, 22, EYE - 0.4)),
    'Tour - Across the Ring (Kitchen to Dining)': (L.P(150, 26.5, EYE), L.P(200, 14, EYE - 0.2)),
    'Tour - Ceiling and Windows': (L.P(250, 13, EYE), L.P(240, 27, EYE + 0.6)),
}
for name, (loc, tgt) in tour.items():
    L.camera(name, loc, tgt, cams, lens=16)

report = {'zones': {k: list(v) for k, v in ZONES.items()}, 'kitchen_diamonds': count, 'downlights': n_lights,
          'hull_faces_refinished': counts, 'world': WORLD_NAME, 'checkpoint': CHECKPOINT}
json.dump(report, open(ROOT + '/recovery_review/main_floor/architecture_report.json', 'w'), indent=2)
scene['main_floor_architecture_v1'] = True
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
