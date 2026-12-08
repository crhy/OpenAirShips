"""Survivable GUI session starting at the lower-deck bar (issue #16)."""
import bpy, math, sys, json
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)

# 1. drop the addon that runs a background server thread
try:
    import addon_utils
    addon_utils.disable('blendermcp', default_set=False)
except Exception as e:
    print('addon disable:', e)

# 2. hide the heavy scenery so the viewport has room to breathe
HEAVY = ['90 - Environment (Wailau Valley)', '07 - Edible Wedding Garden',
         '09 - Meadow Garden and Water Feature', '08 - Wedding Garden']
def walk(lc):
    yield lc
    for c in lc.children:
        yield from walk(c)
hidden=[]
for vl in bpy.context.scene.view_layers:
    for lc in walk(vl.layer_collection):
        if lc.name in HEAVY:
            lc.exclude = True; hidden.append(lc.name)

# 3. viewport: solid shading, wide clip, standing in the library
import interior_lib as L
# standing in the lower-deck lounge, facing the new bar on the thrust pipe
FIN = -15.3934 + 0.020
EYE = FIN + 1.70
eye    = Vector(L.P(117.0, 20.6, EYE))
target = Vector(L.P(131.0, 18.4, EYE - 0.20))
d = target - eye
quat = d.to_track_quat('-Z','Y')
n=0
for win in bpy.context.window_manager.windows:
    for area in win.screen.areas:
        if area.type != 'VIEW_3D': continue
        sp = area.spaces.active
        sp.shading.type = 'SOLID'
        sp.shading.color_type = 'TEXTURE'
        sp.shading.light = 'STUDIO'
        sp.shading.show_cavity = True
        sp.clip_start = 0.05
        sp.clip_end = 8000.0
        sp.lens = 28.0
        r3d = sp.region_3d
        r3d.view_perspective = 'PERSP'
        r3d.view_rotation = quat
        r3d.view_distance = 0.60
        r3d.view_location = eye + d.normalized()*0.60
        area.tag_redraw(); n+=1

# 4. FPS walk settings
wn = bpy.context.preferences.inputs.walk_navigation
wn.use_gravity = True
wn.view_height = 1.70
wn.jump_height = 0.6
wn.walk_speed = 2.4
wn.walk_speed_factor = 4.0

with open(ROOT+'recovery_review/gui_start.json','w') as f:
    json.dump({'hidden':hidden,'views':n,'eye':[round(v,3) for v in eye]}, f, indent=1)
print('GUI START OK views=%d hidden=%s' % (n, hidden))

# 5. finally, the live command bridge
exec(compile(open(ROOT+'live_session_bridge.py').read(), 'live_session_bridge.py', 'exec'))
