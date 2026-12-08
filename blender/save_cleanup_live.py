import bpy, os, json
ROOT='/media/rhy/data/OpenAirShipsBlender/'
dst=ROOT+'AirShip - Structural Cleanup.blend'
bpy.ops.wm.save_as_mainfile(filepath=dst)
with open(ROOT+'recovery_review/save_done.txt','w') as f:
    f.write('%s %d\n' % (dst, os.path.getsize(dst)))
print('SAVE OK')
