"""Render close review images of the meadow grass around the top of the stairs (non-destructive)."""
import bpy, os, math, json
from mathutils import Vector
OUT = "/media/rhy/data/OpenAirShipsBlender/recovery_review/stair_grass"
os.makedirs(OUT, exist_ok=True)
TAG = bpy.context.scene.get("stair_review_tag", "before")
scene = bpy.context.scene
C = Vector((.923723, .925320, 18.0170498))
a = math.radians(-62.9)
focus = C + Vector((math.cos(a), math.sin(a), 0)) * 9.2
hull = bpy.data.objects['Airship - Complete Exterior']
saved = dict(engine=scene.render.engine, camera=scene.camera, path=scene.render.filepath,
             rx=scene.render.resolution_x, ry=scene.render.resolution_y, pct=scene.render.resolution_percentage)
hull_hide = hull.hide_render
try:
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1200, 900, 70
    for name, cam_pos, ortho in (("top", focus + Vector((0, 0, 30)), 9.0),
                                 ("persp", focus + Vector((math.cos(a), math.sin(a), 0)) * 5.5 + Vector((0, 0, 3.2)), None)):
        cd = bpy.data.cameras.new("StairGrassCam")
        if ortho:
            cd.type = "ORTHO"; cd.ortho_scale = ortho
        else:
            cd.lens = 24
        cd.clip_end = 200
        cam = bpy.data.objects.new("StairGrassCam", cd)
        scene.collection.objects.link(cam)
        cam.location = cam_pos
        target = focus + Vector((0, 0, 0.3))
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.camera = cam
        # The hull shell hides the deck from the low perspective camera.
        hull.hide_render = name == "persp" and False
        scene.render.filepath = os.path.join(OUT, f"{TAG}_{name}.png")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam, do_unlink=True); bpy.data.cameras.remove(cd)
finally:
    hull.hide_render = hull_hide
    scene.render.engine = saved["engine"]; scene.camera = saved["camera"]; scene.render.filepath = saved["path"]
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = saved["rx"], saved["ry"], saved["pct"]

# Geometry facts near the stair top.
info = {}
for ob in bpy.context.scene.objects:
    if ob.type != 'MESH' or not ob.visible_get():
        continue
    if not any(k in ob.name for k in ("Stair", "Meadow", "Railing", "Knolls", "knolls")):
        continue
    ws = [ob.matrix_world @ Vector(b) for b in ob.bound_box]
    info[ob.name] = {'min': list(map(lambda v: round(v, 2), (min(w.x for w in ws), min(w.y for w in ws), min(w.z for w in ws)))),
                     'max': list(map(lambda v: round(v, 2), (max(w.x for w in ws), max(w.y for w in ws), max(w.z for w in ws)))),
                     'modifiers': [m.type for m in ob.modifiers]}
json.dump(info, open(os.path.join(OUT, "objects.json"), "w"), indent=1)
