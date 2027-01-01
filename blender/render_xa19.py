"""xa19 review renders: the hung pipe-wall art in the Lounge bay, and the finished
circulation / pipe-flank ring floor. CPU (GPU 0 is the Strata server)."""
import bpy, math, sys
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
CX,CY=0.923723,0.925320
FIN=-15.3734
scn=bpy.context.scene
scn.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='NONE'
scn.cycles.device='CPU'; scn.cycles.samples=32; scn.cycles.use_denoising=True
scn.render.use_simplify=True; scn.cycles.texture_limit_render='1024'
scn.render.resolution_x=1280; scn.render.resolution_y=720
col=L.zone('Lower Deck','Cameras')
OUTD=ROOT+'recovery_review/xa19/'; import os; os.makedirs(OUTD,exist_ok=True)

# 1: Lounge bay (C=112.5), looking at the partition wall that carries the art
cam=L.camera('XA19 Art Lounge', L.P(112.5,18.5,FIN+1.7), L.P(130.0,13.8,-13.5), col, lens=24.0)
scn.camera=cam
scn.render.filepath=OUTD+'art_lounge.png'
bpy.ops.render.render(write_still=True)
print('>>> OK art_lounge'); sys.stdout.flush()

# 2: circulation ring and pipe flanks, looking outward along the deck
cam=L.camera('XA19 Ring Floor', L.P(0.0,9.0,-13.2), L.P(25.0,17.0,-15.3), col, lens=20.0)
scn.camera=cam
scn.render.filepath=OUTD+'ring_floor.png'
bpy.ops.render.render(write_still=True)
print('>>> OK ring_floor'); sys.stdout.flush()