import bpy, os
ROOT='/media/rhy/data/OpenAirShipsBlender/'
dst=ROOT+'AirShip - Symmetric Ducts.blend'
bpy.ops.wm.save_as_mainfile(filepath=dst)
with open(ROOT+'recovery_review/save2_done.txt','w') as f: f.write('%s %d'%(dst,os.path.getsize(dst)))
print('SAVE2 OK')
