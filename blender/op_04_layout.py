"""Open Plan pass 4 - the furnished floor.

The organising idea: you live on the rim, and the middle is a boulevard. Every group
sits out at r 21-28.5 against the window band facing outward, and the whole inner ring
from the core out to r 20 - about 1,050 m2 - stays completely clear. Sparseness is
even and total: a thin necklace of islands around a vast open centre, roughly 20 m of
bare floor between neighbours.

Everything is low. Sofa backs 0.62 m, tables 0.32 m, the bed platform 0.52 m, nothing
above 1.9 m. The ceiling is fixed at 3.01 m by the ballonet deck overhead, so keeping
the furniture low is what buys the space back and lets you see 60 m clean across the
floor and out the far side.

One island per structural bay, centred in each window span so nothing ever fouls a
duct pier - the eight-fold symmetry is a safety feature of the craft, not a motif.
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

M = O.palette(rebuild=bool(bpy.context.scene.pop('rebuild_palette', False)))
Z = O.FIN
REPORT = {'islands': {}}

mats = {
    'plinth_top': M['oak'], 'plinth_side': M['plaster'],
    'rug': M['wool'],
    'sofa_base': M['bone_lacquer'], 'sofa_fabric': M['boucle'],
    'table_top': M['limestone'], 'table_base': M['bone_lacquer'],
    'bed_base': M['bone_lacquer'], 'bed_mattress': M['linen'], 'bed_linen': M['boucle'],
    'rail_metal': M['pale_metal'],
    'bench_top': M['oak'], 'bench_base': M['bone_lacquer'],
    'cabinet': M['bone_lacquer'], 'stone': M['limestone'], 'shadow': M['shadow'],
    'screen': M['screen'], 'mirror': M['mirror'],
}

root = O.zone('Furnishings')
for child in list(root.children):
    L.clear_collection(child)


def island(name):
    col = O.zone('Furnishings', name)
    L.clear_collection(col)
    return col


def out(a):
    """Yaw so a piece's front (-Y) faces the windows."""
    return L.yaw_out(a)


def inward(a):
    return L.yaw_center(a)


# --------------------------------------------------------------------------- 22.5  master suite
col = island('01 - Master Suite')
m = L.Mesh('Master Suite')
F1.plinth(m, mats, 8.0, 37.0, 21.2, 28.9, Z, height=0.30, step_deg=1.0)
PL = Z + 0.30
F1.rug(m, mats, 12.0, 33.0, 22.2, 27.6, PL)
F1.platform_bed(m, mats, F1.P(22.5, 25.2, PL), out(22.5), width=2.05, length=2.15)
for da in (-4.6, 4.6):
    F1.low_table(m, mats, F1.P(22.5 + da, 24.2, PL), size=(0.62, 0.48), height=0.42, yaw=out(22.5 + da))
F2.bench(m, mats, F1.P(22.5, 27.9, PL), out(22.5), length=2.4, depth=0.40, height=0.44)
F1.low_sofa(m, mats, F1.P(14.0, 24.6, PL), inward(14.0), length=2.6, depth=0.95)
F2.planter(m, mats, F1.P(33.0, 27.4, PL), radius=0.5, height=0.58)
m.build(col, smooth_angle=45)
REPORT['islands']['Master Suite'] = 22.5

# --------------------------------------------------------------------------- 67.5  dressing
col = island('02 - Dressing and Vanity')
m = L.Mesh('Dressing and Vanity')
F1.rug(m, mats, 58.0, 78.0, 22.4, 28.2, Z)
for r, da in ((27.6, -6.0), (27.6, 6.0)):
    F1.clothes_rail(m, mats, F1.P(67.5 + da, r, Z), out(67.5 + da) + math.pi / 2, length=2.6, height=1.85)
F2.vanity(m, mats, F1.P(67.5, 23.6, Z), inward(67.5), width=1.8, depth=0.55, height=0.78)
F2.bench(m, mats, F1.P(67.5, 24.7, Z), inward(67.5), length=1.1, depth=0.40, height=0.44)
F2.planter(m, mats, F1.P(76.0, 26.8, Z), radius=0.5, height=0.58)
m.build(col, smooth_angle=45)
REPORT['islands']['Dressing'] = 67.5

# --------------------------------------------------------------------------- 112.5  arrival
col = island('03 - Arrival')
m = L.Mesh('Arrival')
F2.bench(m, mats, F1.P(112.5, 27.4, Z), out(112.5), length=3.6, depth=0.44, height=0.45)
F2.planter(m, mats, F1.P(103.0, 27.0, Z), radius=0.55, height=0.62)
F2.planter(m, mats, F1.P(122.0, 27.0, Z), radius=0.55, height=0.62)
m.build(col, smooth_angle=45)
REPORT['islands']['Arrival'] = 112.5

# --------------------------------------------------------------------------- 157.5  kitchen
col = island('04 - Kitchen')
m = L.Mesh('Kitchen')
F2.kitchen_island(m, mats, F1.P(157.5, 24.8, Z), inward(157.5), length=4.4, depth=1.2, height=0.92)
F2.kitchen_island(m, mats, F1.P(157.5, 27.6, Z), inward(157.5), length=3.8, depth=0.72, height=0.92)
F2.planter(m, mats, F1.P(148.0, 26.6, Z), radius=0.5, height=0.58)
m.build(col, smooth_angle=45)
REPORT['islands']['Kitchen'] = 157.5

# --------------------------------------------------------------------------- 202.5  dining
col = island('05 - Dining')
m = L.Mesh('Dining')
F1.rug(m, mats, 194.0, 211.0, 22.6, 27.8, Z)
F2.dining_table(m, mats, F1.P(202.5, 25.2, Z), out(202.5), length=4.8, width=1.25, height=0.74)
for dr in (-1.05, 1.05):
    F2.bench(m, mats, F1.P(202.5, 25.2 + dr, Z), out(202.5), length=4.2, depth=0.42, height=0.45)
F2.planter(m, mats, F1.P(210.0, 27.2, Z), radius=0.5, height=0.58)
m.build(col, smooth_angle=45)
REPORT['islands']['Dining'] = 202.5

# --------------------------------------------------------------------------- 247.5  bar lounge
col = island('06 - Bar Lounge')
m = L.Mesh('Bar Lounge')
F1.rug(m, mats, 239.0, 257.0, 22.4, 28.0, Z)
F2.bar_counter(m, mats, F1.P(247.5, 26.9, Z), out(247.5), length=3.6, depth=0.70, height=1.06)
for da in (-3.0, 0.0, 3.0):
    a = 247.5 + da
    m.cylinder(0.17, 0.72, F1.P(a, 25.6, Z + 0.36), M['bone_lacquer'], segments=20)
    m.cylinder(0.20, 0.06, F1.P(a, 25.6, Z + 0.75), M['boucle'], segments=20)
F1.low_sofa(m, mats, F1.P(247.5, 23.6, Z), out(247.5), length=3.0, depth=1.0)
F1.low_table(m, mats, F1.P(247.5, 22.4, Z), size=(1.2, 0.7), height=0.32, yaw=out(247.5))
m.build(col, smooth_angle=45)
REPORT['islands']['Bar Lounge'] = 247.5

# --------------------------------------------------------------------------- 292.5  media
col = island('07 - Media Lounge')
m = L.Mesh('Media Lounge')
F1.rug(m, mats, 283.0, 302.0, 21.8, 28.2, Z)
F2.media_slab(m, mats, F1.P(292.5, 27.9, Z), out(292.5) + math.pi, width=3.4, screen_diag_in=110, lift=0.55)
F1.low_sofa(m, mats, F1.P(292.5, 23.4, Z), out(292.5), length=4.0, depth=1.15)
for da in (-5.2, 5.2):
    F1.low_sofa(m, mats, F1.P(292.5 + da, 25.4, Z), inward(292.5 + da) + (math.pi / 2 if da < 0 else -math.pi / 2),
                length=2.2, depth=1.0)
F1.low_table(m, mats, F1.P(292.5, 25.3, Z), size=(1.6, 0.9), height=0.32, yaw=out(292.5))
m.build(col, smooth_angle=45)
REPORT['islands']['Media Lounge'] = 292.5

# --------------------------------------------------------------------------- 337.5  quiet lounge
col = island('08 - Quiet Lounge')
m = L.Mesh('Quiet Lounge')
F1.rug(m, mats, 329.0, 346.0, 22.6, 27.8, Z)
F1.low_sofa(m, mats, F1.P(337.5, 23.6, Z), out(337.5), length=3.0, depth=1.05)
F1.low_sofa(m, mats, F1.P(337.5, 26.6, Z), inward(337.5), length=3.0, depth=1.05)
F1.low_table(m, mats, F1.P(337.5, 25.1, Z), size=(1.3, 0.8), height=0.32, yaw=out(337.5))
F2.planter(m, mats, F1.P(345.0, 27.2, Z), radius=0.55, height=0.62)
m.build(col, smooth_angle=45)
REPORT['islands']['Quiet Lounge'] = 337.5

json.dump(REPORT, open(ROOT + '/recovery_review/open_plan/layout_report.json', 'w'), indent=2)
bpy.context.scene['tour_filter'] = 'OP '
bpy.context.scene['tour_prefix'] = 'lay_'
bpy.ops.wm.save_mainfile()
exec(compile(open(ROOT + '/render_tour_cameras_live.py').read(), 'render_tour_cameras_live.py', 'exec'))
print('LAYOUT OK', REPORT)
