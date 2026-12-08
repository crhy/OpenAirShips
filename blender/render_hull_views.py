import bpy
import os
from mathutils import Vector


OUTPUT_DIR = "/media/rhy/data/OpenAirShipsBlender/recovery_review/hull_views"
os.makedirs(OUTPUT_DIR, exist_ok=True)

target = bpy.data.objects["Airship - Complete Exterior"]
for obj in bpy.context.scene.objects:
    obj.hide_render = obj != target

center = Vector((0.925, 0.901, -0.92))


def render(name, direction, ortho_scale):
    camera_data = bpy.data.cameras.new(name)
    camera = bpy.data.objects.new(name, camera_data)
    bpy.context.scene.collection.objects.link(camera)
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = ortho_scale
    direction = Vector(direction).normalized()
    camera.location = center + direction * 150.0
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = camera

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.studio_light = "paint.sl"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.curvature_ridge_factor = 2.0
    scene.display.shading.curvature_valley_factor = 2.0
    scene.display.shading.color_type = "SINGLE"
    scene.display.shading.single_color = (0.55, 0.62, 0.7)
    scene.render.resolution_x = 1100
    scene.render.resolution_y = 800
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(OUTPUT_DIR, name + ".png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(camera, do_unlink=True)
    bpy.data.cameras.remove(camera_data)


render("side_x", (1, 0, 0), 112)
render("side_y", (0, 1, 0), 112)
render("top", (0, 0, 1), 112)
render("oblique_low", (1, -1, 0.18), 112)
render("oblique_high", (1, -1, 0.65), 112)
print("HULL_VIEWS", OUTPUT_DIR)
