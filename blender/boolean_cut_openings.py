"""Boolean the stair openings out of the oak deck. A face-centre test misses
large faces that span the hole, so cut with a real solid."""
import bpy, bmesh, math, json, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
R={}

def sector_solid(name, b0, b1, r0, r1, z0, z1, N=72):
    angs=[math.radians(b0+(b1-b0)*i/N) for i in range(N+1)]
    verts=[]
    for z in (z0,z1):
        for r in (r0,r1):
            for a in angs:
                verts.append((CX+r*math.cos(a), CY+r*math.sin(a), z))
    def I(l,s,i): return l*2*(N+1)+s*(N+1)+i
    faces=[]
    for i in range(N):
        faces.append([I(0,0,i),I(0,0,i+1),I(0,1,i+1),I(0,1,i)])
        faces.append([I(1,0,i),I(1,1,i),I(1,1,i+1),I(1,0,i+1)])
        faces.append([I(0,0,i),I(1,0,i),I(1,0,i+1),I(0,0,i+1)])
        faces.append([I(0,1,i),I(0,1,i+1),I(1,1,i+1),I(1,1,i)])
    faces.append([I(0,0,0),I(0,1,0),I(1,1,0),I(1,0,0)])
    faces.append([I(0,0,N),I(1,0,N),I(1,1,N),I(0,1,N)])
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(me); bm.free()
    ob=bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob

deck=bpy.data.objects.get('Main Floor - Bleached Oak Deck')
R['before']=len(deck.data.polygons) if deck else None
for tag,b0,b1 in (('A',89.0,121.5),('B',269.0,301.0)):
    cut=sector_solid('TMP cut '+tag, b0, b1, 8.02, 9.58, -12.40, -12.05)
    bpy.ops.object.select_all(action='DESELECT')
    deck.select_set(True); bpy.context.view_layer.objects.active=deck
    mod=deck.modifiers.new('open '+tag,'BOOLEAN')
    mod.operation='DIFFERENCE'; mod.solver='EXACT'; mod.object=cut
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cut, do_unlink=True)
R['after']=len(deck.data.polygons)
bpy.context.view_layer.update()

dg=bpy.context.evaluated_depsgraph_get(); scn=bpy.context.scene
blocked={}
for tag,b0,b1 in (('A',90.0,120.5),('B',270.0,300.0)):
    hits={}
    for i in range(0,24):
        b=b0+(b1-b0)*i/23.0
        for r in (8.4,8.8,9.2):
            a=math.radians(b)
            o=Vector((CX+r*math.cos(a), CY+r*math.sin(a), -11.60))
            ok,loc,n_,i_,ob,m_=scn.ray_cast(dg,o,Vector((0,0,-1)),distance=1.6)
            if ok: hits[ob.name]=hits.get(ob.name,0)+1
    blocked[tag]=hits
R['downward_hits']=blocked
R['clear']=all(all('Staircase' in k for k in v) for v in blocked.values())
with open(ROOT+'recovery_review/boolean_openings.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('BOOL OK', R['before'],'->',R['after'],'clear',R['clear'])
