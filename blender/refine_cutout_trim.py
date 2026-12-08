import bpy
ROOT='/media/rhy/data/OpenAirShipsBlender'
h=bpy.data.objects['Airship - Complete Exterior']
assert h.get('flush_stair_cutout_v1')
with bpy.data.libraries.load(ROOT+'/AirShip - Before Flush Stair Cutout.blend',link=False) as (src,dst):
 dst.objects=['Airship - Complete Exterior']
original=dst.objects[0]
h.data=original.data
bpy.data.objects.remove(original,do_unlink=True)
del h['flush_stair_cutout_v1']
exec(compile(open(ROOT+'/flush_stair_cutout.py').read(),'flush_stair_cutout.py','exec'))
