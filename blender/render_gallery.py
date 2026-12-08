"""High quality ray-traced gallery render of every room on the AirShip."""
import bpy, os, sys, math, json, time
ROOT='/media/rhy/data/OpenAirShipsBlender'
sys.path.insert(0, ROOT)
import interior_lib as L
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
idx=int(argv[0])
OUT=ROOT+'/renders/'
os.makedirs(OUT, exist_ok=True)
LD  = -15.3934+0.020        # lower deck finished floor
MF  = -12.209               # main floor finished floor
SD  = 18.05                 # sun deck

def lower(C, name):
    # stand near the core, off the doorway line, and look out across the room
    # to the curved glass - the view is what these rooms are built around
    return (name, L.P(C-10.5,15.2,LD+1.62), L.P(C+4.0,25.6,LD+1.30), 20.0)
def main(C, name):
    return (name, L.P(C+9.5,16.0,MF+1.62), L.P(C-4.0,27.5,MF+1.05), 24.0)

SHOTS=[
  lower(22.5,'lower_01_bathroom_forward'),
  ('lower_01b_bathroom_tub', L.P(22.5-12.0,16.4,LD+1.58), L.P(22.5+1.0,23.4,LD+0.95), 22.0),
  lower(67.5,'lower_02_bedroom_one'),
  lower(112.5,'lower_03_lounge'),
  lower(157.5,'lower_04_kitchen'),
  lower(202.5,'lower_05_bathroom_aft'),
  lower(247.5,'lower_06_bedroom_two'),
  lower(292.5,'lower_07_library_media'),
  lower(337.5,'lower_08_laundry_utility'),
  ('lower_07b_library_bookwall', L.P(281.5,21.6,LD+1.58), L.P(279.6,15.4,LD+1.20), 24.0),
  ('lower_07c_library_from_door', L.P(292.4,14.4,LD+1.62), L.P(293.5,24.6,LD+1.40), 20.0),
  main(22.5,'main_01_master_suite'),
  main(67.5,'main_02_dressing'),
  main(112.5,'main_03_arrival_stair'),
  main(157.5,'main_04_kitchen'),
  main(202.5,'main_05_dining'),
  main(247.5,'main_06_bar_lounge'),
  main(292.5,'main_07_media_lounge'),
  main(337.5,'main_08_quiet_lounge'),
  ('main_09_long_sweep', L.P(0.0,13.0,MF+1.60), L.P(150.0,26.0,MF+1.20), 18.0),
  ('sun_deck_01', L.P(200.0,13.5,SD+1.65), L.P(30.0,12.0,SD+1.10), 20.0),
  ('exterior_01_three_quarter', Vector((141.0,-150.0,62.0)), Vector((0.92,0.92,-2.0)), 52.0),
  ('exterior_02_beauty', Vector((97.0,-109.0,-4.0)), Vector((0.92,0.92,-6.0)), 44.0),
  ('exterior_03_top', Vector((0.93,0.93,230.0)), Vector((0.92,0.92,-1.0)), 55.0),
  # issue #16 - the second bar, wrapping the lower-deck thrust pipe at pier 135
  ('lower_bar_01_front',  L.P(116.0,19.5,LD+1.62), L.P(132.0,18.6,LD+1.05), 24.0),
  ('lower_bar_02_wrap',   L.P(122.0,14.6,LD+1.95), L.P(134.5,17.6,LD+0.95), 22.0),
  ('lower_bar_03_seated', L.P(111.0,24.0,LD+2.20), L.P(132.0,18.0,LD+0.90), 18.0),
  ('lower_station_01', L.P(100.6,23.9,LD+1.68), L.P(94.6,23.6,LD+1.32), 30.0),
  ('lower_08b_laundry_wall', L.P(327.3,18.2,LD+1.62), L.P(327.3,13.8,LD+1.00), 22.0),
  ('lower_08c_workshop_wall', L.P(350.5,18.0,LD+1.62), L.P(350.5,13.8,LD+0.90), 22.0),
  ('lower_03b_lounge_tvs', L.P(112.5,22.5,LD+1.60), L.P(112.5,13.6,LD+1.25), 22.0),
  ('main_03b_observation_salon', L.P(112.5,19.5,MF+1.70), L.P(112.5,27.0,MF+0.70), 22.0),
  ('main_08b_music_studio', L.P(337.5,19.0,MF+1.70), L.P(337.5,26.0,MF+0.60), 22.0),
  ('main_04b_kitchen_islands', L.P(150.0,21.5,MF+1.70), L.P(160.0,28.0,MF+0.70), 20.0),
  ('main_10_family_photo_wall', L.P(318.0,12.6,MF+1.60), L.P(312.0,8.0,MF+1.45), 24.0),
  ('main_11_stairwell_balustrade', L.P(100.0,12.5,MF+1.70), L.P(85.0,9.0,MF+0.20), 20.0),
  ('pipe_art_lower_01', L.P(337.5,13.9,LD+1.62), L.P(353.0,17.2,-13.10), 26.0),
  ('pipe_art_lower_02', L.P(112.5,14.2,LD+1.62), L.P(128.0,17.4,-13.10), 26.0),
]
name, eye, tgt, lens = SHOTS[idx]
scn=bpy.context.scene
scn.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'; prefs.get_devices()
for d in prefs.devices: d.use=(d.type=='OPTIX')
import os as _os
_cpu = _os.environ.get('RENDER_CPU') == '1'
scn.cycles.device = 'CPU' if _cpu else 'GPU'
if _cpu:
    scn.cycles.samples = 96
scn.cycles.samples=160
scn.cycles.use_denoising=True
scn.cycles.use_adaptive_sampling=True
scn.cycles.adaptive_threshold=0.01
scn.cycles.max_bounces=12
scn.cycles.transmission_bounces=12
scn.cycles.transparent_max_bounces=16
scn.render.use_simplify=True
scn.cycles.texture_limit_render='1024'
scn.cycles.use_auto_tile=True
scn.render.resolution_x=1600
scn.render.resolution_y=900
scn.render.resolution_percentage=100
scn.render.image_settings.file_format='PNG'
scn.render.image_settings.compression=15
col=L.zone('Lower Deck','Cameras')
cam=L.camera('Gallery Cam', Vector(eye), Vector(tgt), col, lens=lens)
scn.camera=cam
scn.render.filepath=OUT+name+'.png'
t=time.time()
bpy.ops.render.render(write_still=True)
print('>>> OK %s %.1fs'%(name, time.time()-t)); sys.stdout.flush()
