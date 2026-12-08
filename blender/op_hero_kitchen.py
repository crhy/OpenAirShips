"""Hero render of the kitchen bay (157.5 deg), plus the task lighting it lacks.

The kitchen currently has no light of its own - only the shell's perimeter wash and
ambient fill - so every surface in it reads at the same flat level. This adds a
kitchen lighting layer and renders three high-quality stills to judge it by.

The lighting deliberately stays off the ceiling plane: the main floor has 3.01 m of
clear height and the standing direction is a plain ceiling with the drama horizontal,
so there are no hanging pendants. Instead it uses flush ceiling discs over the island
and a surface light channel at the top of the splashback washing down the back run.

Everything new lands in '04 - Kitchen Lighting' so it can be dropped in one line if
the call goes the other way.
"""
import bpy
import importlib
import json
import math
import os
import sys

ROOT = '/media/rhy/data/OpenAirShipsBlender'
sys.path.insert(0, ROOT)
import interior_lib as L       # noqa: E402
import openplan_lib as O       # noqa: E402
import op_furniture as F1      # noqa: E402
importlib.reload(L)
importlib.reload(O)
importlib.reload(F1)

M = O.palette()
K = O.palette_colour()
Z = O.FIN
P = F1.P
OUT = ROOT + '/recovery_review/main_floor/hero'
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene
REPORT = {}

KIT = 157.5                    # kitchen bay centre
R_ISLAND = 24.9
R_RUN = 27.5
R_SPLASH = 27.86

# --------------------------------------------------------------------------- kitchen lighting
col = O.zone('Furnishings', '04 - Kitchen Lighting')
L.clear_collection(col)
m = L.Mesh('Kitchen Light Fittings')

# Flush ceiling discs over the island - barely proud of the plaster, no hanging mass.
for da in (-2.4, 0.0, 2.4):
    a = KIT + da
    p = P(a, R_ISLAND, O.CEIL_FIN)
    m.cylinder(0.105, 0.022, (p.x, p.y, p.z - 0.011), M['pale_metal'], segments=24)
    m.cylinder(0.082, 0.006, (p.x, p.y, p.z - 0.024), M['led'], segments=24)

# Surface light channel along the top of the splashback, washing down the back run.
m.sector(153.5, 161.5, R_SPLASH - 0.075, R_SPLASH, Z + 1.50, Z + 1.56, M['pale_metal'], step_deg=0.5)
m.sector(153.5, 161.5, R_SPLASH - 0.070, R_SPLASH - 0.010, Z + 1.494, Z + 1.502, M['led'], step_deg=0.5)
m.build(col, smooth_angle=30)

# Emitters. specular kept low so the stainless and worktop pick up tone, not hotspots.
for i, da in enumerate((-2.4, 0.0, 2.4)):
    a = KIT + da
    L.light(f'Kitchen Island Downlight {i + 1}', 'SPOT', P(a, R_ISLAND, O.CEIL_FIN - 0.04), 420.0, col,
            color=(1.0, 0.90, 0.80), size=0.10, spot_deg=78, specular=0.35)
for i, da in enumerate((-3.0, -1.0, 1.0, 3.0)):
    a = KIT + da
    L.light(f'Kitchen Worktop Wash {i + 1}', 'AREA', P(a, R_RUN - 0.05, Z + 1.47), 46.0, col,
            color=(1.0, 0.91, 0.82), size=0.55, specular=0.2,
            rotation=(math.radians(18), 0, math.radians(a + 90)))
L.light('Kitchen Shelf Glow', 'AREA', P(164.0, R_RUN - 0.30, Z + 1.60), 22.0, col,
        color=(1.0, 0.89, 0.78), size=0.5, specular=0.1,
        rotation=(math.radians(35), 0, math.radians(164.0 + 90)))
REPORT['lighting_objects'] = len(col.objects)

# --------------------------------------------------------------------------- hero cameras
cams = L.collection('Hero Cameras')
HERO = {
    # wide: stools -> island -> back run -> splashback -> window band -> sky
    'Hero - Kitchen Wide': (P(155.0, 20.4, Z + 1.58), P(158.2, 26.9, Z + 1.02), 22.0, None),
    # detail: the island end - sink, fruit bowl, worktop - with the run falling away behind
    'Hero - Kitchen Detail': (P(156.5, 22.6, Z + 1.35), P(158.0, 25.4, Z + 1.00), 50.0, 2.86),
}
for name, (loc, tgt, lens, focus) in HERO.items():
    cam = L.camera(name, loc, tgt, cams, lens=lens)
    if focus:
        cam.data.dof.use_dof = True
        cam.data.dof.focus_distance = focus
        cam.data.dof.aperture_fstop = 2.8

# --------------------------------------------------------------------------- render
r = scene.render
ee = scene.eevee
saved = dict(engine=r.engine, camera=scene.camera, path=r.filepath, rx=r.resolution_x,
             ry=r.resolution_y, pct=r.resolution_percentage, rt=ee.use_raytracing,
             samples=ee.taa_render_samples, view=scene.view_settings.view_transform,
             look=scene.view_settings.look, exposure=scene.view_settings.exposure)
lights = [o for o in col.objects]
done = []
try:
    r.engine = 'BLENDER_EEVEE'
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100
    ee.use_raytracing = True
    ee.taa_render_samples = 160
    try:
        ee.ray_tracing_options.resolution_scale = '1'
    except (AttributeError, TypeError):
        pass
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = 0.30

    def shoot(cam_name, filename):
        scene.camera = bpy.data.objects[cam_name]
        r.filepath = os.path.join(OUT, filename)
        bpy.ops.render.render(write_still=True)
        done.append(filename)

    shoot('Hero - Kitchen Wide', 'kitchen_wide_lit.png')
    shoot('Hero - Kitchen Detail', 'kitchen_detail_lit.png')

    for ob in lights:                       # same frame, existing shell lighting only
        ob.hide_render = True
    shoot('Hero - Kitchen Wide', 'kitchen_wide_unlit.png')
finally:
    for ob in lights:
        ob.hide_render = False
    r.engine, scene.camera, r.filepath = saved['engine'], saved['camera'], saved['path']
    r.resolution_x, r.resolution_y, r.resolution_percentage = saved['rx'], saved['ry'], saved['pct']
    ee.use_raytracing, ee.taa_render_samples = saved['rt'], saved['samples']
    scene.view_settings.view_transform, scene.view_settings.look = saved['view'], saved['look']
    scene.view_settings.exposure = saved['exposure']

REPORT['renders'] = done
json.dump(REPORT, open(ROOT + '/recovery_review/open_plan/hero_kitchen_report.json', 'w'), indent=2)
bpy.ops.wm.save_mainfile()
print('HERO KITCHEN OK', REPORT)
