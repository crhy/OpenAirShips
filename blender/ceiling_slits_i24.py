"""Fill the remaining slits in both deck ceilings (rays from the room reach the slab above instead of the
ceiling). Fine polar sampling (0.1 deg x 0.05 m); each gap cell becomes a quad at ceiling height in
'Ceiling - Gloss White'. Cells over the stair openings are skipped. Re-runnable."""
import bpy, bmesh, math
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
cm=bpy.data.materials['Ceiling - Gloss White']
for nm in ('Lower Deck - Ceiling Slit Infill','Main Deck - Ceiling Slit Infill'):
    o=bpy.data.objects.get(nm)
    if o: bpy.data.objects.remove(o,do_unlink=True)
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
def P(a,r,z): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
R={}
for nm,z_from,ceil,above,r0,r1 in (('Lower Deck - Ceiling Slit Infill',-12.9,-12.332,-12.29,13.66,26.0),
                                   ('Main Deck - Ceiling Slit Infill',-9.8,-9.198,-9.15,9.9,29.5)):
    DA=0.1; DR=0.05
    cells=[]
    for k in range(int(360/DA)):
        a=k*DA
        r=r0
        while r<r1:
            h,l,n,i,ob,_=sc.ray_cast(dg,P(a+DA/2,r+DR/2,z_from),Vector((0,0,1)),distance=1.0)
            if h and l.z>above and l.z<ceil+0.6:
                cells.append((a,r))
            r+=DR
    me=bpy.data.meshes.new(nm); bm=bmesh.new()
    for a,r in cells:
        vs=[bm.verts.new(P(a,r,ceil)),bm.verts.new(P(a,r+DR,ceil)),bm.verts.new(P(a+DA,r+DR,ceil)),bm.verts.new(P(a+DA,r,ceil))]
        f=bm.faces.new(vs)
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-4)
    for f in bm.faces:
        if f.normal.z>0: f.normal_flip()          # face down into the room
    bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(nm,me); me.materials.append(cm)
    bpy.data.collections['02 - Interior Architecture'].objects.link(o)
    R[nm]=len(cells)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('SLITS',R)
