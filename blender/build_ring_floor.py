"""Finish the exposed lower-deck subfloor (circulation ring round the core and the
flanks of every thrust pipe) in the same polished marble as the rooms. Copies the
hull's own horizontal deck faces, so it follows the pipes and walls exactly and
never enters a duct. Sits 2 mm under the room floors so they win where both exist."""
import bpy, bmesh, math, json
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
NAME='Lower Deck - Circulation and Pipe-Flank Floor'
TOP=-15.3734-0.002
old=bpy.data.objects.get(NAME)
if old: bpy.data.objects.remove(old, do_unlink=True)
ex=bpy.data.objects['Airship - Complete Exterior']; em=ex.data; ew=ex.matrix_world; R3=ew.to_3x3()
bm=bmesh.new(); vmap={}
def V(i):
    if i not in vmap:
        c=ew@em.vertices[i].co; vmap[i]=bm.verts.new((c.x,c.y,TOP))
    return vmap[i]
n=0
for p in em.polygons:
    c=ew@p.center; nz=(R3@p.normal).normalized().z
    if nz>0.98 and -15.40<c.z<-15.385 and 7.5<math.hypot(c.x-CX,c.y-CY)<26.5:
        try: bm.faces.new([V(i) for i in p.vertices]); n+=1
        except ValueError: pass
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
for f in bm.faces:
    if f.normal.z<0: f.normal_flip()
uv=bm.loops.layers.uv.new('UVMap')
for f in bm.faces:
    for l in f.loops: l[uv].uv=(l.vert.co.x,l.vert.co.y)
me=bpy.data.meshes.new(NAME); bm.to_mesh(me); bm.free()
me.materials.append(bpy.data.materials['OP - Polished White Marble'])
ob=bpy.data.objects.new(NAME,me)
(bpy.data.collections.get('Lower Deck') or bpy.context.scene.collection).objects.link(ob)
area=sum(p.area for p in me.polygons)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('RINGFLOOR OK faces',n,'area',round(area,1))
