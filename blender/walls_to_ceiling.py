"""Close the wall/ceiling joint on the lower deck: core wall and pipe partition tops raised
3.4 cm into the ceiling (hidden inside the hull plate where it exists, and just above the
gloss-white infill where it does not)."""
import bpy, bmesh
ROOT='/media/rhy/data/OpenAirShipsBlender/'
n=0
for o in bpy.data.objects:
    if o.type=='MESH' and (o.name.startswith('Lower Deck - Pipe Partition') or o.name=='Lower Deck - Circular Interior Wall'):
        mw=o.matrix_world; inv=mw.inverted(); bm=bmesh.new(); bm.from_mesh(o.data)
        for v in bm.verts:
            w=mw@v.co
            if abs(w.z+12.334)<0.003: w.z=-12.300; v.co=inv@w; n+=1
        bm.to_mesh(o.data); bm.free(); o.data.update()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('WALLTOPS raised verts',n)
