import bpy, bmesh, sys
from mathutils import Vector
from mathutils.kdtree import KDTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
p=bpy.data.objects['Sun Deck Path']; PV=[p.matrix_world@v.co for v in p.data.vertices]
kd=KDTree(len(PV))
for i,v in enumerate(PV): kd.insert(Vector((v.x,v.y,0)),i)
kd.balance()
out={}
for o in bpy.data.objects:
    if o.type!='MESH' or not o.visible_get() or o.name=='Sun Deck Path': continue
    if not any(c.name.startswith(('09','07')) for c in o.users_collection): continue
    mw=o.matrix_world; R3=mw.to_3x3()
    bm=bmesh.new(); bm.from_mesh(o.data)
    dead=[]
    for f in bm.faces:
        c=mw@f.calc_center_median()
        if c.z<17.9 or c.z>18.6: continue
        nz=abs((R3@f.normal).normalized().z)
        # thin, steep faces = grass blades / spikes standing on the path
        if nz<0.5 and f.calc_area()<0.01 and kd.find(Vector((c.x,c.y,0)))[2]<0.85: dead.append(f)
    if dead:
        bmesh.ops.delete(bm,geom=dead,context='FACES'); bm.to_mesh(o.data); o.data.update(); out[o.name]=len(dead)
    bm.free()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend'); print('BLADES',out)
