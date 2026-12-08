"""Drop the viewport into the middle of the library at standing eye height and
set Blender up for FPS-style walking."""
import bpy, math, json, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L

C   = 292.5                       # library bay centre
FIN = -15.3934 + 0.020
EYE = FIN + 1.70

eye    = Vector(L.P(C, 19.4, EYE))          # middle of the room
target = Vector(L.P(C, 25.4, EYE - 0.25))   # looking out at the television / glass

report = {'eye':[round(v,3) for v in eye], 'target':[round(v,3) for v in target], 'views':0}

# --- walk navigation preferences -------------------------------------------
wn = bpy.context.preferences.inputs.walk_navigation
wn.use_gravity   = True
wn.view_height   = 1.70
wn.jump_height   = 0.6
wn.walk_speed    = 2.4
wn.walk_speed_factor = 4.0
bpy.context.preferences.inputs.use_mouse_continuous = True
report['walk'] = {'gravity':wn.use_gravity,'eye_height':wn.view_height,'speed':wn.walk_speed}

# --- aim every 3D viewport at that spot -------------------------------------
d = (target - eye)
quat = d.to_track_quat('-Z', 'Y')
for win in bpy.context.window_manager.windows:
    for area in win.screen.areas:
        if area.type != 'VIEW_3D':
            continue
        space = area.spaces.active
        r3d = space.region_3d
        r3d.view_perspective = 'PERSP'
        r3d.view_rotation = quat
        r3d.view_distance = 0.60
        r3d.view_location = eye + d.normalized() * 0.60
        space.lens = 28.0                      # a natural, room-reading field of view
        space.clip_start = 0.05
        space.clip_end   = 8000.0
        space.shading.type = 'MATERIAL'
        space.shading.use_scene_lights = True
        space.shading.use_scene_world  = True
        space.overlay.show_overlays = True
        area.tag_redraw()
        report['views'] += 1

with open(ROOT+'recovery_review/viewport_library.json','w') as f:
    json.dump(report, f, indent=1)
print('VIEWPORT OK', report)
