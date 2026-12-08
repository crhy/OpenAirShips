"""Put the sun-deck palm 04 and pear 14 back in their sunken beds (moved in an earlier round), taking
their original transforms from the pre-stair-change backup. Then add the stair tunnel lights."""
import bpy
ROOT='/media/rhy/data/OpenAirShipsBlender/'
NAMES=['Date palm 04 - Potted edible Phoenix','Orchard 14 - Pear tree and planter']
with bpy.data.libraries.load(ROOT+'AirShip - Structural Complete.pre_stairup.blend') as (src,dst):
    dst.objects=[n for n in src.objects if n in NAMES]
for ob in dst.objects:
    cur=bpy.data.objects[ob.name.rsplit('.',1)[0]] if ob.name not in NAMES else None
for ob in list(dst.objects):
    base=ob.name.split('.0')[0]
    tgt=[o for o in bpy.data.objects if o.name==base and o is not ob][0]
    print('RESTORE',base,tuple(round(x,3) for x in tgt.location),'->',tuple(round(x,3) for x in ob.location))
    tgt.matrix_world=ob.matrix_world.copy()
    tgt.pop('stair_moved',None)
    bpy.data.objects.remove(ob,do_unlink=True)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
