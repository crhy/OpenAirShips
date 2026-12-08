"""Open Plan pass 5 - a family of four actually lives here.

This replaces the all-white furniture pass. The plan geometry is unchanged: eight
islands on the rim, one per structural bay, with the whole inner ring left clear.
What changes is that the furniture is now separately chosen rather than one system,
every island has its own rug colour and pattern, and there is evidence of people -
a working kitchen with a stainless fridge, hob and sink, a bowl of fruit, books and
games left out, plants, and a wall of family photographs on the central column.
"""
import bpy
import importlib
import json
import math
import sys

ROOT = '/media/rhy/data/OpenAirShipsBlender'
sys.path.insert(0, ROOT)
import interior_lib as L       # noqa: E402
import openplan_lib as O       # noqa: E402
import op_furniture as F1      # noqa: E402
import op_furniture2 as F2     # noqa: E402
importlib.reload(L)
importlib.reload(O)
importlib.reload(F1)
importlib.reload(F2)
from mathutils import Vector   # noqa: E402

scene = bpy.context.scene
rebuild = bool(scene.pop('rebuild_palette', False))
M = O.palette(rebuild=rebuild)
K = O.palette_colour(rebuild=rebuild)
Z = O.FIN
REPORT = {'islands': {}}

P = F1.P
out = L.yaw_out          # front faces the windows
inn = L.yaw_center       # front faces the craft axis


def island(name):
    col = O.zone('Furnishings', name)
    L.clear_collection(col)
    return col


def rug(m, mat, a0, a1, r0, r1, z=None):
    m.sector(a0, a1, r0, r1, z or Z, (z or Z) + 0.014, mat, step_deg=1.0)


# --------------------------------------------------------------------------- kitchen appliance builders

def fridge(m, center, yaw, width=0.92, depth=0.74, height=1.92):
    """Freestanding stainless fridge-freezer with a full-height door split and bar handles."""
    cx, cy, cz = center
    m.box((width, depth, height), (cx, cy, cz + height * 0.5), K['steel'], yaw=yaw, bevel=0.012)
    split = cz + height * 0.62
    x, y = F2._local(center, yaw, 0.0, -depth * 0.5 - 0.002)
    m.box((width - 0.03, 0.01, 0.012), (x, y, split), K['black'], yaw=yaw)
    for dz, hgt in ((cz + height * 0.80, 0.52), (cz + height * 0.30, 0.46)):
        hx, hy = F2._local(center, yaw, width * 0.5 - 0.09, -depth * 0.5 - 0.035)
        m.cylinder(0.016, hgt, (hx, hy, dz), K['steel_dark'], segments=12)
        for sgn in (-1, 1):
            bx, by = F2._local(center, yaw, width * 0.5 - 0.09, -depth * 0.5 - 0.018)
            m.box((0.03, 0.035, 0.03), (bx, by, dz + sgn * hgt * 0.5), K['steel_dark'], yaw=yaw)


def hob(m, center, yaw, width=0.78, depth=0.52):
    """Flush ceramic induction hob with four burner rings."""
    cx, cy, cz = center
    m.box((width, depth, 0.016), (cx, cy, cz + 0.008), K['hob_glass'], yaw=yaw, bevel=0.004)
    for dx in (-width * 0.24, width * 0.24):
        for dy in (-depth * 0.22, depth * 0.22):
            bx, by = F2._local(center, yaw, dx, dy)
            m.cylinder(0.092, 0.002, (bx, by, cz + 0.017), K['steel_dark'], segments=24)


def sink(m, center, yaw, width=0.62, depth=0.44, deep=0.17):
    """Undermount stainless basin with a gooseneck tap."""
    cx, cy, cz = center
    m.box((width, depth, deep), (cx, cy, cz - deep * 0.5), K['steel'], yaw=yaw, bevel=0.02)
    m.box((width - 0.05, depth - 0.05, 0.01), (cx, cy, cz - deep + 0.006), K['steel_dark'], yaw=yaw)
    tx, ty = F2._local(center, yaw, 0.0, depth * 0.5 + 0.10)
    m.cylinder(0.022, 0.30, (tx, ty, cz + 0.15), K['steel'], segments=16)
    m.cylinder(0.018, 0.20, (tx, ty + 0.0, cz + 0.30), K['steel'], segments=16, axis=(0, 1, 0))
    sx, sy = F2._local(center, yaw, 0.0, depth * 0.5 - 0.02)
    m.cylinder(0.014, 0.06, (sx, sy, cz + 0.27), K['steel'], segments=12)


def fruit_bowl(m, center, radius=0.19):
    """Shallow ceramic fruit bowl."""
    cx, cy, cz = center
    m.cylinder(radius * 0.55, 0.03, (cx, cy, cz + 0.015), M['bone_lacquer'], segments=28)
    m.cylinder(radius * 0.62, 0.085, (cx, cy, cz + 0.072), M['bone_lacquer'],
               segments=28, radius_top=radius)


# --------------------------------------------------------------------------- 22.5  master suite
col = island('01 - Master Suite')
m = L.Mesh('Master Suite')
F1.plinth(m, {'plinth_side': M['plaster'], 'plinth_top': K['oak_honey']},
          8.0, 37.0, 21.2, 28.9, Z, height=0.30)
PL = Z + 0.30
rug(m, K['rug_sage'], 12.0, 33.0, 22.2, 27.6, PL)
F1.platform_bed(m, {'bed_base': K['walnut'], 'bed_mattress': M['linen'], 'bed_linen': K['fab_cream']},
                P(22.5, 25.2, PL), out(22.5), width=2.05, length=2.15)
m.box((2.05, 0.9, 0.06), P(22.5, 24.35, PL + 0.55), K['fab_terracotta'],
      yaw=out(22.5), bevel=0.03)                      # folded throw at the foot
m.build(col, smooth_angle=45)
for da, mid in ((-4.8, 'side_table_01'), (4.8, 'ClassicNightstand_01')):
    a = 22.5 + da
    p = P(a, 26.3, PL)
    L.place(mid, f'Suite - Nightstand {"L" if da < 0 else "R"}', p, yaw=out(a), col=col)
L.place('throw_pillows_01', 'Suite - Throw Pillows', P(22.5, 26.05, PL + 0.52), yaw=out(22.5), col=col)
L.place('ceramic_vase_02', 'Suite - Vase', P(17.7, 26.3, PL + 0.55), col=col)
L.place('standing_picture_frame_01', 'Suite - Photo', P(27.3, 26.3, PL + 0.95), yaw=out(27.3), col=col)
L.place('modern_arm_chair_01', 'Suite - Reading Chair', P(13.0, 24.6, PL), yaw=inn(13.0) + 0.6, col=col)
L.place('potted_plant_01', 'Suite - Plant', P(33.5, 27.2, PL), col=col)
REPORT['islands']['Master Suite'] = 22.5

# --------------------------------------------------------------------------- 67.5  dressing
col = island('02 - Dressing and Vanity')
m = L.Mesh('Dressing and Vanity')
rug(m, K['rug_ochre'], 58.0, 78.0, 22.4, 28.2)
rail_mats = {'rail_metal': M['pale_metal']}
GARMENT = [K['fab_indigo'], K['fab_olive'], K['fab_clay'], K['fab_cream'], K['velvet_teal'],
           K['fab_terracotta'], K['fab_sage'], K['velvet_plum'], K['fab_ochre']]
for da in (-6.5, 6.5):
    a = 67.5 + da
    yaw = out(a) + math.pi / 2
    F1.clothes_rail(m, rail_mats, P(a, 27.6, Z), yaw, length=2.6, height=1.85)
    for i in range(9):                                # hanging clothes, none of them matching
        t = -1.15 + i * 0.29
        gx, gy = F2._local(P(a, 27.6, Z), yaw, t, 0.0)
        h = 0.80 + (i % 4) * 0.13
        m.box((0.16, 0.42, h), (gx, gy, Z + 1.78 - h * 0.5), GARMENT[(i + int(da)) % len(GARMENT)],
              yaw=yaw, bevel=0.02)
F2.vanity(m, {'table_top': K['oak_honey'], 'table_base': M['pale_metal'], 'mirror': M['mirror']},
          P(67.5, 23.6, Z), inn(67.5), width=1.8, depth=0.55, height=0.78)
m.build(col, smooth_angle=45)
L.place('Ottoman_01', 'Dressing - Stool', P(67.5, 24.6, Z), yaw=out(67.5), col=col)
L.place('side_table_tall_01', 'Dressing - Tall Table', P(75.5, 26.4, Z), col=col)
L.place('ceramic_vase_02', 'Dressing - Vase', P(75.5, 26.4, Z + 0.76), col=col)
L.place('potted_plant_02', 'Dressing - Plant', P(59.5, 26.8, Z), col=col)
REPORT['islands']['Dressing'] = 67.5

# --------------------------------------------------------------------------- 112.5  arrival
col = island('03 - Arrival')
m = L.Mesh('Arrival')
rug(m, K['rug_denim'], 105.0, 120.0, 23.4, 27.8)
F2.bench(m, {'bench_top': K['oak_honey'], 'bench_base': M['pale_metal']},
         P(112.5, 27.3, Z), out(112.5), length=3.2, depth=0.44, height=0.45)
for i in range(5):                                    # coat hooks and a couple of coats
    a = 108.0 + i * 2.2
    p = P(a, 28.5, Z + 1.62)
    m.cylinder(0.014, 0.16, p, M['pale_metal'], segments=10,
               axis=(math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
    if i in (1, 3):
        m.box((0.30, 0.16, 0.86), P(a, 28.32, Z + 1.18),
              (K['fab_olive'] if i == 1 else K['fab_terracotta']), yaw=out(a), bevel=0.03)
m.build(col, smooth_angle=45)
L.place('ClassicConsole_01', 'Arrival - Console', P(118.5, 27.2, Z), yaw=out(118.5), col=col)
L.place('mantel_clock_01', 'Arrival - Clock', P(118.5, 27.2, Z + 0.95), yaw=out(118.5), col=col)
L.place('potted_plant_01', 'Arrival - Plant', P(105.0, 27.6, Z), col=col)
REPORT['islands']['Arrival'] = 112.5

# --------------------------------------------------------------------------- 157.5  kitchen
col = island('04 - Kitchen')
m = L.Mesh('Kitchen')
kit = {'cabinet': K['walnut'], 'stone': K['worktop'], 'shadow': M['shadow'],
       'rail_metal': M['pale_metal']}
ISL = P(157.5, 24.9, Z)
F2.kitchen_island(m, kit, ISL, inn(157.5), length=4.4, depth=1.2, height=0.92)
sink(m, P(156.2, 24.9, Z + 0.92), inn(157.5))
fruit_bowl(m, P(159.6, 24.9, Z + 0.92))
RUN = P(157.5, 27.5, Z)
F2.kitchen_island(m, {**kit, 'cabinet': M['bone_lacquer']}, RUN, inn(157.5),
                  length=4.0, depth=0.70, height=0.92)
hob(m, P(158.6, 27.5, Z + 0.92), inn(157.5))
m.sector(153.5, 161.5, 27.86, 27.90, Z + 0.92, Z + 1.52, K['splash'], step_deg=0.5)
fridge(m, P(150.8, 27.3, Z), inn(150.8))
m.build(col, smooth_angle=45)
for i, da in enumerate((-2.6, 0.0, 2.6)):
    a = 157.5 + da
    L.place('bar_chair_round_01', f'Kitchen - Stool {i + 1}', P(a, 23.7, Z), yaw=inn(a), col=col)
for mid, da, dr in (('lemon', -0.35, 0.0), ('lemon', 0.2, 0.18), ('food_pomegranate_01', 0.0, -0.1)):
    p = P(159.6, 24.9 + dr, Z + 0.98)
    L.place(mid, f'Kitchen - Fruit {mid} {da}', (p.x + da * 0.12, p.y, p.z), col=col)
L.place('tea_set_01', 'Kitchen - Tea Set', P(155.4, 27.5, Z + 0.94), yaw=inn(157.5), col=col)
L.place('wooden_display_shelves_01', 'Kitchen - Shelves', P(164.0, 27.5, Z), yaw=inn(164.0), col=col)
L.place('potted_plant_02', 'Kitchen - Herb Plant', P(161.3, 27.5, Z + 0.94), col=col)
REPORT['islands']['Kitchen'] = 157.5

# --------------------------------------------------------------------------- 202.5  dining
col = island('05 - Dining')
m = L.Mesh('Dining')
rug(m, K['rug_terracotta'], 193.0, 212.0, 22.4, 28.0)
F2.dining_table(m, {'table_top': K['walnut'], 'table_base': K['walnut']},
                P(202.5, 25.2, Z), out(202.5), length=4.8, width=1.25, height=0.74)
m.build(col, smooth_angle=45)
for i, t in enumerate((-1.75, -0.6, 0.6, 1.75)):
    for side, dr in (('W', -1.0), ('E', 1.0)):
        base = P(202.5, 25.2, Z)
        yaw = out(202.5)
        cx, cy = F2._local(base, yaw, t, dr * 0.92)
        L.place('dining_chair_02', f'Dining - Chair {side}{i + 1}', (cx, cy, Z),
                yaw=yaw + (0 if dr > 0 else math.pi), col=col)
L.place('ceramic_vase_02', 'Dining - Centre Vase', P(202.5, 25.2, Z + 0.74), col=col)
L.place('strawberry_chocolate_cake', 'Dining - Cake', P(201.2, 25.2, Z + 0.74), col=col)
L.place('potted_plant_01', 'Dining - Plant', P(210.5, 27.3, Z), col=col)
REPORT['islands']['Dining'] = 202.5

# --------------------------------------------------------------------------- 247.5  bar lounge
col = island('06 - Bar Lounge')
m = L.Mesh('Bar Lounge')
rug(m, K['rug_rust'], 238.0, 258.0, 21.8, 28.0)
F2.bar_counter(m, {'cabinet': K['walnut'], 'stone': K['worktop'], 'shadow': M['shadow'],
                   'rail_metal': M['pale_metal']},
               P(247.5, 27.1, Z), out(247.5), length=3.6, depth=0.70, height=1.06)
m.build(col, smooth_angle=45)
for i, da in enumerate((-2.4, 0.0, 2.4)):
    a = 247.5 + da
    L.place('bar_chair_round_01', f'Bar - Stool {i + 1}', P(a, 26.0, Z), yaw=out(a), col=col)
L.place('wine_bottles_01', 'Bar - Bottles', P(249.6, 27.1, Z + 1.06), yaw=out(249.6), col=col)
L.place('brass_goblets', 'Bar - Glasses', P(246.0, 27.1, Z + 1.06), col=col)
L.place('sofa_02', 'Bar - Sofa', P(247.5, 23.4, Z), yaw=out(247.5), col=col)
L.place('coffee_table_round_01', 'Bar - Coffee Table', P(247.5, 22.2, Z), col=col)
L.place('Ottoman_01', 'Bar - Ottoman', P(251.0, 22.6, Z), yaw=inn(251.0), col=col)
L.place('GreenChair_01', 'Bar - Green Chair', P(243.6, 22.8, Z), yaw=inn(243.6) - 0.5, col=col)
REPORT['islands']['Bar Lounge'] = 247.5

# --------------------------------------------------------------------------- 292.5  media lounge
col = island('07 - Media Lounge')
m = L.Mesh('Media Lounge')
rug(m, K['rug_indigo'], 282.0, 303.0, 21.5, 28.2)
F2.media_slab(m, {'cabinet': K['walnut'], 'screen': M['screen'], 'rail_metal': K['black']},
              P(292.5, 27.9, Z), out(292.5) + math.pi, width=3.4, screen_diag_in=110, lift=0.55)
m.build(col, smooth_angle=45)
L.place('sofa_03', 'Media - Main Sofa', P(292.5, 23.2, Z), yaw=out(292.5), col=col)
L.place('sofa_02', 'Media - Side Sofa', P(287.0, 25.2, Z), yaw=inn(287.0) - math.pi / 2, col=col)
L.place('mid_century_lounge_chair', 'Media - Lounge Chair', P(298.4, 24.9, Z),
        yaw=inn(298.4) + 2.2, col=col)
L.place('modern_coffee_table_01', 'Media - Coffee Table', P(292.5, 25.0, Z), yaw=out(292.5), col=col)
L.place('gaming_console', 'Media - Console', P(291.6, 25.0, Z + 0.39), yaw=out(291.6), col=col)
L.place('gamepad', 'Media - Gamepad', P(293.4, 24.8, Z + 0.39), yaw=out(293.4) + 0.7, col=col)
L.place('throw_pillows_01', 'Media - Pillows', P(291.0, 23.4, Z + 0.42), yaw=out(291.0), col=col)
L.place('potted_plant_01', 'Media - Plant', P(302.0, 27.0, Z), col=col)
REPORT['islands']['Media Lounge'] = 292.5

# --------------------------------------------------------------------------- 337.5  quiet lounge
col = island('08 - Quiet Lounge')
m = L.Mesh('Quiet Lounge')
rug(m, K['rug_sage'], 329.0, 347.0, 22.4, 28.0)
m.build(col, smooth_angle=45)
for i, da in enumerate((-4.2, -2.6)):
    a = 337.5 + da
    L.place('wooden_display_shelves_01', f'Quiet - Shelves {i + 1}', P(a, 27.8, Z),
            yaw=inn(a), col=col)
L.place('decorative_book_set_01', 'Quiet - Books', P(336.0, 27.75, Z + 0.78), yaw=inn(336.0),
        col=col, scale=0.5)
L.place('mid_century_lounge_chair', 'Quiet - Lounge Chair', P(340.0, 25.2, Z),
        yaw=inn(340.0) + 2.6, col=col)
L.place('Ottoman_01', 'Quiet - Footstool', P(340.6, 24.1, Z), yaw=inn(340.6), col=col)
L.place('ArmChair_01', 'Quiet - Armchair', P(335.0, 24.6, Z), yaw=inn(335.0) - 2.4, col=col)
L.place('side_table_01', 'Quiet - Side Table', P(337.6, 24.4, Z), yaw=out(337.6), col=col)
L.place('chess_set', 'Quiet - Chess', P(337.6, 24.4, Z + 0.55), col=col)
L.place('calathea_orbifolia_01', 'Quiet - Calathea', P(345.0, 26.9, Z), scale=0.55, col=col)
REPORT['islands']['Quiet Lounge'] = 337.5

# --------------------------------------------------------------------------- family photographs on the core
col = island('09 - Family Photographs')
m = L.Mesh('Family Photograph Wall')
R_CORE = O.CORE_R + 0.015
PHOTOS = [K['photo_a'], K['photo_b'], K['photo_c'], K['photo_d'], K['photo_e'], K['photo_f']]
FRAMES = [K['walnut'], K['oak_honey'], K['black'], K['cherry']]
layout = [
    (-19.0, 1.95, 0.42, 0.32), (-15.2, 2.02, 0.30, 0.38), (-12.0, 1.88, 0.50, 0.36),
    (-8.4, 2.06, 0.34, 0.26), (-5.0, 1.92, 0.44, 0.34), (-1.6, 2.10, 0.28, 0.36),
    (1.8, 1.90, 0.46, 0.34), (5.2, 2.04, 0.32, 0.40), (8.6, 1.86, 0.52, 0.34),
    (12.0, 2.00, 0.30, 0.30), (15.4, 1.94, 0.40, 0.32), (18.8, 2.06, 0.34, 0.26),
    (-17.0, 1.42, 0.36, 0.28), (-10.2, 1.36, 0.44, 0.34), (-3.4, 1.44, 0.30, 0.36),
    (3.4, 1.38, 0.42, 0.30), (10.2, 1.45, 0.32, 0.34), (17.0, 1.40, 0.38, 0.28),
]
CENTRE = 315.0
n_photos = 0
for i, (da, z, w, h) in enumerate(layout):
    a = CENTRE + da
    yaw = math.radians(a)
    pos = P(a, R_CORE, Z + z)
    m.box((0.035, w, h), (pos.x, pos.y, pos.z), FRAMES[i % len(FRAMES)], yaw=yaw, bevel=0.006)
    ph = P(a, R_CORE + 0.021, Z + z)
    m.box((0.004, w - 0.07, h - 0.07), (ph.x, ph.y, ph.z), PHOTOS[i % len(PHOTOS)], yaw=yaw)
    n_photos += 1
m.build(col, smooth_angle=30)
for i in range(4):                                    # discreet wash over the photo wall
    a = CENTRE - 15.0 + i * 10.0
    L.light(f'Photo Wall Wash {i + 1}', 'AREA', P(a, O.CORE_R + 1.25, O.CEIL_FIN - 0.16), 90.0,
            col, color=(1.0, 0.92, 0.84), size=1.4, specular=0.1,
            rotation=(math.radians(58), 0, math.radians(a + 90)))
REPORT['photographs'] = n_photos

json.dump(REPORT, open(ROOT + '/recovery_review/open_plan/life_report.json', 'w'), indent=2)
scene['tour_filter'] = 'OP '
scene['tour_prefix'] = 'life_'
bpy.ops.wm.save_mainfile()
exec(compile(open(ROOT + '/render_tour_cameras_live.py').read(), 'render_tour_cameras_live.py', 'exec'))
print('LIFE OK', REPORT)
