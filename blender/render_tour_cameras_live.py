"""Render EEVEE review stills from 'Tour -' cameras (optionally filtered) without changing saved render settings.

Set scene['tour_filter'] to a substring to render only matching cameras, and
scene['tour_prefix'] to a filename prefix.
"""
import bpy
import os

OUT = '/media/rhy/data/OpenAirShipsBlender/recovery_review/main_floor/tour'
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene
flt = scene.get('tour_filter', '')
prefix = scene.get('tour_prefix', '')
r = scene.render
ee = scene.eevee
saved = dict(engine=r.engine, camera=scene.camera, path=r.filepath, rx=r.resolution_x, ry=r.resolution_y,
             pct=r.resolution_percentage, rt=ee.use_raytracing, samples=ee.taa_render_samples,
             view=scene.view_settings.view_transform, look=scene.view_settings.look,
             exposure=scene.view_settings.exposure)
done = []
try:
    r.engine = 'BLENDER_EEVEE'
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1600, 900, 75
    ee.use_raytracing = True
    ee.taa_render_samples = 32
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = float(scene.get('tour_exposure', 0.0))
    for cam in sorted((o for o in scene.objects if o.type == 'CAMERA' and o.name.startswith('Tour -')),
                      key=lambda o: o.name):
        if flt and flt not in cam.name:
            continue
        scene.camera = cam
        fn = prefix + cam.name.replace('Tour - ', '').replace(' ', '_').replace('&', 'and') + '.png'
        r.filepath = os.path.join(OUT, fn)
        bpy.ops.render.render(write_still=True)
        done.append(fn)
finally:
    r.engine, scene.camera, r.filepath = saved['engine'], saved['camera'], saved['path']
    r.resolution_x, r.resolution_y, r.resolution_percentage = saved['rx'], saved['ry'], saved['pct']
    ee.use_raytracing, ee.taa_render_samples = saved['rt'], saved['samples']
    scene.view_settings.view_transform, scene.view_settings.look = saved['view'], saved['look']
    scene.view_settings.exposure = saved['exposure']
with open(os.path.join(OUT, 'last_batch.txt'), 'w') as f:
    f.write('\n'.join(done))
