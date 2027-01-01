"""xa21 render: the workout bay from the room side, looking out across the charcoal pad to the
lap pool and the glass. CPU Cycles (GPU 0 is the Strata server), 1280x720, 48 samples +
denoise - same recipe as blender/render_one_room.py, main-floor frame (Z = -12.209)."""
import bpy, os, sys
ROOT = '/media/rhy/data/OpenAirShipsBlender'
sys.path.insert(0, ROOT)
import interior_lib as L
Z = -12.209; C = 67.5
scn = bpy.context.scene
scn.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'NONE'
scn.cycles.device = 'CPU'; scn.cycles.samples = 48; scn.cycles.use_denoising = True
scn.render.use_simplify = True
scn.cycles.texture_limit_render = '1024'
scn.render.resolution_x = 1280; scn.render.resolution_y = 720
col = bpy.data.collections['10 - Work Out Bay']
cam = L.camera('MF Gym Cam xa21', L.P(C - 10.5, 19.5, Z + 1.66), L.P(C + 3.0, 27.6, Z + 0.7), col, lens=21.0)
scn.camera = cam
out = ROOT + '/recovery_review/main_floor'
os.makedirs(out, exist_ok=True)
scn.render.filepath = out + '/067_gym_xa21.png'
print('>>> rendering gym xa21'); sys.stdout.flush()
bpy.ops.render.render(write_still=True)
print('>>> RENDER OK'); sys.stdout.flush()