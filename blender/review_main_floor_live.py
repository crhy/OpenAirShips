"""Plan and eye-level review renders of the upper (main) interior floor, then put the viewport there."""
import bpy, os, math
from mathutils import Vector
OUT = '/media/rhy/data/OpenAirShipsBlender/recovery_review/main_floor'
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene
C = Vector((.923723, .925320))
FLOOR = -12.25
EYE = FLOOR + 1.62
sh = scene.display.shading
saved = dict(engine=scene.render.engine, camera=scene.camera, path=scene.render.filepath, rx=scene.render.resolution_x,
             ry=scene.render.resolution_y, pct=scene.render.resolution_percentage, light=sh.light, color=sh.color_type,
             cavity=sh.show_cavity, shadows=sh.show_shadows)

def shoot(name, loc, target, ortho=None, lens=18, clip=(0.05, 400)):
    cd = bpy.data.cameras.new('MainFloorCam')
    if ortho:
        cd.type = 'ORTHO'; cd.ortho_scale = ortho
    else:
        cd.lens = lens
    cd.clip_start, cd.clip_end = clip
    cam = bpy.data.objects.new('MainFloorCam', cd)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam
    scene.render.filepath = os.path.join(OUT, name + '.png')
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True); bpy.data.cameras.remove(cd)

try:
    scene.render.engine = 'BLENDER_WORKBENCH'
    sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.show_shadows = False
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1200, 1200, 100
    # Floor plan: camera just under the ceiling slab looking straight down.
    shoot('plan', (C.x, C.y, FLOOR + 2.6), (C.x, C.y, FLOOR - 5), ortho=64, clip=(0.01, 4.0))
    scene.render.resolution_y = 800
    a = math.radians(-100)
    eye = Vector((C.x + 20 * math.cos(a), C.y + 20 * math.sin(a), EYE))
    shoot('eye_along_ring', eye, eye + Vector((-math.sin(a), math.cos(a), -0.05)) * 10)
    shoot('eye_to_windows', eye, eye + Vector((math.cos(a), math.sin(a), 0.02)) * 10)
    shoot('eye_to_core', eye, (C.x, C.y, EYE))
finally:
    scene.render.engine = saved['engine']; scene.camera = saved['camera']; scene.render.filepath = saved['path']
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = saved['rx'], saved['ry'], saved['pct']
    sh.light, sh.color_type, sh.show_cavity, sh.show_shadows = saved['light'], saved['color'], saved['cavity'], saved['shadows']

# Stand the user on the main floor: first-person eye height, looking along the ring.
for window in bpy.context.window_manager.windows:
    for area in window.screen.areas:
        if area.type != 'VIEW_3D':
            continue
        space = area.spaces.active
        rv = space.region_3d
        forward = Vector((-math.sin(a), math.cos(a), -0.04)).normalized()
        rv.view_perspective = 'PERSP'
        rv.view_rotation = forward.to_track_quat('-Z', 'Y')
        rv.view_distance = 0.6
        rv.view_location = eye + forward * rv.view_distance
        space.lens = 20
        space.clip_start = 0.02
        space.clip_end = 500
        space.shading.type = 'MATERIAL'
        area.tag_redraw()
open(os.path.join(OUT, 'done.txt'), 'w').write(str(list(eye)))
