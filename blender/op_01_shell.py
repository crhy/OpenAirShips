"""Open Plan pass 1 - the shell.

The main floor is one continuous room: no walls, no zone borders, no floor inlays.
Zones will be read later from furniture grouping and level changes alone.

The ceiling height is fixed. The slab above this deck is the floor of the hydrogen
ballonet space that gives the airship its lift, so it is never cut, moved or built
into; this pass only hangs a 30 mm plaster finish under it. All the generosity here
is horizontal - a 2,590 m2 ring of uninterrupted floor and a 360-degree window band.
"""
import bpy
import importlib
import json
import math
import os
import sys

ROOT = '/media/rhy/data/OpenAirShipsBlender'
sys.path.insert(0, ROOT)
import interior_lib as L          # noqa: E402
import openplan_lib as O          # noqa: E402
importlib.reload(L)
importlib.reload(O)
from mathutils import Vector      # noqa: E402

BLEND_OUT = ROOT + '/AirShip - Open Plan.blend'
REPORT = {'ceiling': 'unchanged - ballonet deck above is structural'}
scene = bpy.context.scene
M = O.palette(rebuild=bool(scene.pop('rebuild_palette', False)))

hull = bpy.data.objects['Airship - Complete Exterior']
me, mw = hull.data, hull.matrix_world
nmat = mw.to_3x3().inverted().transposed()
BINS = 720


def abin(ang):
    return int(ang % 360 * BINS / 360) % BINS


# --------------------------------------------------------------------------- 1. read the window band (read-only)
solid = [0] * BINS
for poly in me.polygons:
    c = mw @ poly.center
    if not (-11.6 < c.z < -10.2):
        continue
    rel = c - O.C
    if math.hypot(rel.x, rel.y) < 26.0:
        continue
    solid[abin(math.degrees(math.atan2(rel.y, rel.x)))] += 1
raw_open = [s == 0 for s in solid]
open_bin = [all(raw_open[(i + d) % BINS] for d in range(-3, 4)) for i in range(BINS)]

spans, i = [], 0
while i < BINS:
    if open_bin[i]:
        j = i
        while j + 1 < BINS and open_bin[j + 1]:
            j += 1
        spans.append((i * 360.0 / BINS, (j + 1) * 360.0 / BINS))
        i = j + 1
    else:
        i += 1
if len(spans) > 1 and open_bin[0] and open_bin[BINS - 1]:
    spans[0] = (spans[-1][0] - 360.0, spans[0][1])
    spans.pop()
REPORT['window_spans'] = [[round(a, 2), round(b, 2)] for a, b in spans]

# --------------------------------------------------------------------------- 2. hull finishes (materials only)
def slot(mat):
    for k, m in enumerate(me.materials):
        if m == mat:
            return k
    me.materials.append(mat)
    return len(me.materials) - 1


s_plaster = slot(M['plaster'])
n_refinished = 0
for poly in me.polygons:
    c = mw @ poly.center
    if not (O.FLOOR + 0.02 < c.z < O.CEIL - 0.02):
        continue
    n = (nmat @ poly.normal).normalized()
    if abs(n.z) > 0.85:
        continue
    rel = c - O.C
    r = math.hypot(rel.x, rel.y)
    radial = Vector((rel.x, rel.y, 0.0)).normalized()
    facing_in = n.dot(radial) < 0          # surface the room sees, not the exterior skin
    if (r < 8.7 and not facing_in) or (r > 20.5 and facing_in):
        poly.material_index = s_plaster
        n_refinished += 1
me.update()
REPORT['hull_faces_refinished'] = n_refinished

# --------------------------------------------------------------------------- 3. glazing (left alone)
# The eight curved upper-deck panes are finished work and are deliberately untouched.
for o in [o for o in bpy.data.objects if o.type == 'CAMERA' and o.name.startswith('Tour -')]:
    L.remove_object(o.name)
REPORT['glazing'] = 'original Upper Deck Glass Window 01-08 preserved unchanged'

# --------------------------------------------------------------------------- 4. floor (one object, one material)
shell = O.zone('Shell', 'Floor and Ceiling')
L.clear_collection(shell)
fa0, fa1, fr0 = O.STAIR_UP_OPENING
flr = L.Mesh('Main Floor - Bleached Oak Deck')
flr.sector(fa1, fa0 + 360.0, O.CORE_R, O.R_OUT, O.FLOOR, O.FIN, M['oak'], step_deg=1.0)
flr.sector(fa0, fa1, fr0, O.R_OUT, O.FLOOR, O.FIN, M['oak'], step_deg=1.0)
flr.build(shell, uv_scale=1.0)

# --------------------------------------------------------------------------- 5. ceiling finish, hung under the slab
spiral = bpy.data.objects.get('Central Staircase - Main Spiral')
sa0, sa1 = 168.0, 222.0
if spiral is not None:
    smw = spiral.matrix_world
    angs = sorted(math.degrees(math.atan2((smw @ v.co - O.C).y, (smw @ v.co - O.C).x)) % 360
                  for v in spiral.data.vertices if O.CEIL - 0.7 < (smw @ v.co).z < O.CEIL + 0.7)
    if angs:
        gaps = [(angs[(k + 1) % len(angs)] - angs[k]) % 360 for k in range(len(angs))]
        k = gaps.index(max(gaps))
        sa0, sa1 = angs[(k + 1) % len(angs)] - 8.0, angs[k] + 8.0
        if sa1 < sa0:
            sa1 += 360.0
        if not (6.0 < sa1 - sa0 < 140.0):
            sa0, sa1 = 168.0, 222.0
REPORT['ceiling_stair_opening'] = [round(sa0, 1), round(sa1, 1)]

R_CEIL = 32.2
ceil = L.Mesh('Main Ceiling - Chalk Plaster')
ceil.sector(sa1, sa0 + 360.0, O.CORE_R, R_CEIL, O.CEIL_FIN, O.CEIL, M['ceiling'], step_deg=1.0)
ceil.sector(sa0, sa1, 9.85, R_CEIL, O.CEIL_FIN, O.CEIL, M['ceiling'], step_deg=1.0)
ceil.build(shell)

# Surface-mounted perimeter light channel: washes the window head without stealing height.
cove = L.Mesh('Main Ceiling - Perimeter Light Channel')
cove.sector(0, 360, 31.55, 32.2, O.CEIL_FIN - 0.09, O.CEIL_FIN, M['ceiling'], step_deg=1.0)
cove.sector(0, 360, 31.5, 31.56, O.CEIL_FIN - 0.085, O.CEIL_FIN - 0.01, M['led'], step_deg=1.5)
cove.build(shell)

core_cove = L.Mesh('Core Cove - Ceiling Reveal')
core_cove.sector(0, 360, O.CORE_R - 0.14, O.CORE_R - 0.02, O.CEIL_FIN - 0.06, O.CEIL_FIN, M['led'], step_deg=1.5)
core_cove.build(shell)

# --------------------------------------------------------------------------- 6. lighting
lights = O.zone('Shell', 'Lighting')
L.clear_collection(lights)
for k in range(16):
    L.light(f'Perimeter Wash {k + 1:02d}', 'AREA', L.P(k * 22.5 + 11.25, 30.2, O.CEIL_FIN - 0.16), 620.0, lights,
            color=(1.0, 0.93, 0.85), size=5.0, specular=0.0)
for k in range(16):
    L.light(f'Ambient Fill {k + 1:02d}', 'AREA', L.P(k * 22.5, 18.5, O.CEIL_FIN - 0.25), 700.0, lights,
            color=(1.0, 0.95, 0.90), size=7.5, specular=0.0)
for k in range(8):
    L.light(f'Core Wash {k + 1:02d}', 'AREA', L.P(k * 45.0, 9.6, O.CEIL_FIN - 0.30), 180.0, lights,
            color=(1.0, 0.94, 0.88), size=3.0, specular=0.0)

# --------------------------------------------------------------------------- 7. sky
WORLD = 'Sky - Kloofendal Partly Cloudy (Poly Haven)'
world = bpy.data.worlds.get(WORLD)
if world is None:
    world = bpy.data.worlds.new(WORLD)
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
if scene.world is not None and scene.world is not world:
    scene.world.use_fake_user = True
scene.world = world
# The original curved panes need blended transparency to read correctly from inside;
# dithered alpha renders them as an opaque speckled wall.
for gname in ('Airship Glass - Structural Blue',):
    gm = bpy.data.materials.get(gname)
    if gm is not None:
        gm.surface_render_method = 'BLENDED'
        gm.use_transparency_overlap = False
        REPORT['glass_material_fixed'] = gname
M['glass'].surface_render_method = 'BLENDED'
M['glass'].use_transparency_overlap = False

# --------------------------------------------------------------------------- 8. cameras
cams = L.collection('Tour Cameras')
EYE = O.FIN + 1.6
tour = {
    'Tour - OP Arrival from Stairs': (L.P(105, 12.0, EYE), L.P(70, 27.0, EYE - 0.25)),
    'Tour - OP Across the Ring': (L.P(150, 26.5, EYE), L.P(230, 14.0, EYE - 0.15)),
    'Tour - OP Window Wall': (L.P(250, 13.0, EYE), L.P(245, 28.5, EYE + 0.35)),
    'Tour - OP Long Sweep': (L.P(20, 28.0, EYE), L.P(120, 22.0, EYE - 0.1)),
}
for name, (loc, tgt) in tour.items():
    L.camera(name, loc, tgt, cams, lens=16)

scene['tour_exposure'] = 0.30
scene['open_plan_shell_v1'] = True
os.makedirs(ROOT + '/recovery_review/open_plan', exist_ok=True)
json.dump(REPORT, open(ROOT + '/recovery_review/open_plan/shell_report.json', 'w'), indent=2)
bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
print('SHELL OK')
