"""xa19: finish the lower-deck floor at the eight doorway bearings (the circulation
gaps the ring floor's hull-deck copy cannot reach): a flat passage sector from the
circular wall out to r 22, +-10 deg around each doorway bearing, same pale marble as
the ring floor, 2 mm under the room floors so they win where both exist. The thrust
pipe partitions stand on it and the pipe rises just beyond its outer edge."""
import bpy, bmesh, math
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
NAME='Lower Deck - Doorway Passage Floor'
TOP=-15.3734-0.002
R0,R1=13.60,22.0
HALF_DEG=12.0
NR,NA=12,24
old=bpy.data.objects.get(NAME)
if old:
    me=old.data
    bpy.data.objects.remove(old, do_unlink=True)
    if me and me.users==0: bpy.data.meshes.remove(me)
bm=bmesh.new()
for b in range(0,360,45):
    g={}
    for ia in range(NA+1):
        a=math.radians(b-HALF_DEG+2*HALF_DEG*ia/NA)
        for ir in range(NR+1):
            r=R0+(R1-R0)*ir/NR
            g[(ia,ir)]=bm.verts.new((CX+r*math.cos(a),CY+r*math.sin(a),TOP))
    for ia in range(NA):
        for ir in range(NR):
            bm.faces.new([g[(ia,ir)],g[(ia+1,ir)],g[(ia+1,ir+1)],g[(ia,ir+1)]])
for f in bm.faces:
    if f.normal.z<0: f.normal_flip()
uv=bm.loops.layers.uv.new('UVMap')
for f in bm.faces:
    for l in f.loops: l[uv].uv=(l.vert.co.x,l.vert.co.y)
me=bpy.data.meshes.new(NAME); bm.to_mesh(me); bm.free()
me.materials.append(bpy.data.materials['LD - Pale Marble'])
ob=bpy.data.objects.new(NAME,me)
(bpy.data.collections.get('Lower Deck') or bpy.context.scene.collection).objects.link(ob)
area=sum(p.area for p in me.polygons)
print('DOORWAY FLOOR OK sectors 8 faces',len(me.polygons),'area',round(area,1))