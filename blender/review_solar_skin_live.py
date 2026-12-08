"""Render review images of the solar collector skin without altering the saved scene state."""
import bpy
import os
from mathutils import Vector

OUTPUT_DIR = "/media/rhy/data/OpenAirShipsBlender/recovery_review/solar_views"
os.makedirs(OUTPUT_DIR, exist_ok=True)
SOLAR = "Exterior - Bucky Nanotube Solar Collectors"

scene = bpy.context.scene
target = bpy.data.objects["Airship - Complete Exterior"]
saved_hide = {o.name: o.hide_render for o in scene.objects}
saved = dict(engine=scene.render.engine, camera=scene.camera, path=scene.render.filepath,
             rx=scene.render.resolution_x, ry=scene.render.resolution_y, pct=scene.render.resolution_percentage,
             color_type=scene.display.shading.color_type, light=scene.display.shading.light)
# Workbench material colours: make collectors plainly distinguishable from the neutral hull.
solar = bpy.data.materials[SOLAR]
saved_diffuse = tuple(solar.diffuse_color)
solar.diffuse_color = (0.02, 0.02, 0.08, 1.0)

center = Vector((0.925, 0.925, 0.0))
try:
    for obj in scene.objects:
        obj.hide_render = obj != target and obj.type != "LIGHT"
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    views = (("top", (0, 0, 1), 80), ("oblique_high", (1, -1, 0.9), 90), ("side", (1, 0, 0.05), 90))
    if os.environ.get("SOLAR_REVIEW_EEVEE") or scene.get("solar_review_eevee"):
        scene.render.engine = "BLENDER_EEVEE"
        scene.render.resolution_percentage = 60
        views = (("eevee_side", (1, 0, 0.05), 90), ("eevee_oblique", (1, -1, 0.9), 90))
    for name, direction, scale in views:
        cam_data = bpy.data.cameras.new("SolarReviewCam")
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = scale
        cam_data.clip_end = 1000
        cam = bpy.data.objects.new("SolarReviewCam", cam_data)
        scene.collection.objects.link(cam)
        d = Vector(direction).normalized()
        cam.location = center + d * 200.0
        cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.camera = cam
        scene.render.filepath = os.path.join(OUTPUT_DIR, name + ".png")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam, do_unlink=True)
        bpy.data.cameras.remove(cam_data)
finally:
    for n, h in saved_hide.items():
        if n in scene.objects:
            scene.objects[n].hide_render = h
    solar.diffuse_color = saved_diffuse
    scene.render.engine = saved["engine"]
    scene.camera = saved["camera"]
    scene.render.filepath = saved["path"]
    scene.render.resolution_x, scene.render.resolution_y = saved["rx"], saved["ry"]
    scene.render.resolution_percentage = saved["pct"]
    scene.display.shading.color_type = saved["color_type"]
    scene.display.shading.light = saved["light"]
