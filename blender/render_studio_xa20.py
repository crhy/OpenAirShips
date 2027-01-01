"""xa20 render: the music studio bay. View 1 from the inboard end near the 315 pipe looking
across the cream carpet past the desk to the piano, drums and the 360 pipe; view 2 from the
window side looking back in at the guitar panels and the engineer's desk. CPU Cycles (GPU 0 is
the Strata server), 1280x720, 48 samples + denoise - same recipe as blender/render_one_room.py,
main-floor frame (Z = -12.209)."""
import bpy, os, sys
ROOT = '/media/rhy/data/OpenAirShipsBlender'
sys.path.insert(0, ROOT)
import interior_lib as L
Z = -12.209; C = 337.5
scn = bpy.context.scene
scn.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'NONE'
scn.cycles.device = 'CPU'; scn.cycles.samples = 48; scn.cycles.use_denoising = True
scn.render.use_simplify = True
scn.cycles.texture_limit_render = '1024'
scn.render.resolution_x = 1280; scn.render.resolution_y = 720
col = bpy.data.collections['09 - Music Studio']
out = ROOT + '/recovery_review/main_floor'
os.makedirs(out, exist_ok=True)
# view 1: from inside the bay near the 315 guitar panel, across the carpet to the
# drums, the desk and the 360 string panel (kept clear of the inner corner speaker)
cam1 = L.camera('MF Studio Cam xa20a', L.P(C - 21.0, 15.5, Z + 1.6), L.P(C + 14.5, 24.5, Z + 0.9), col, lens=21.0)
scn.camera = cam1
scn.render.filepath = out + '/337_studio_xa20.png'
print('>>> rendering studio xa20 view 1'); sys.stdout.flush()
bpy.ops.render.render(write_still=True)
# view 2: from the window side near the 360 pipe looking back in at the piano, the desk
# and the 315 guitar panel
cam2 = L.camera('MF Studio Cam xa20b', L.P(C + 15.5, 24.5, Z + 1.6), L.P(C - 7.5, 15.5, Z + 0.9), col, lens=21.0)
scn.camera = cam2
scn.render.filepath = out + '/337_studio_xa20_inboard.png'
print('>>> rendering studio xa20 view 2'); sys.stdout.flush()
bpy.ops.render.render(write_still=True)
print('>>> RENDER OK'); sys.stdout.flush()