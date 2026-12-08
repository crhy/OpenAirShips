import bpy, math
from mathutils import Vector
o=bpy.data.objects['Lower Deck - Lounge Floor']; me=o.data; uv=me.uv_layers.active
mw=o.matrix_world
for p in me.polygons:
    if p.normal.z>0.99 and (mw@p.center).z>-15.38:
        ls=list(p.loop_indices)[:3]
        W=[mw@me.vertices[me.loops[l].vertex_index].co for l in ls]; U=[uv.data[l].uv.copy() for l in ls]
        print('UVP', [tuple(round(c,3) for c in w[:2]) for w in W], [tuple(round(c,4) for c in u) for u in U]); break
m=o.material_slots[0].material
print('MAT', [s.material.name for s in o.material_slots])
for n in m.node_tree.nodes: print('N',n.type,n.name, getattr(n,'image',None) and n.image.name)
ex=bpy.data.objects['Airship - Complete Exterior']; em=ex.data; ew=ex.matrix_world
CX,CY=0.923723,0.925320
cnt=0; area=0; mats={}
for p in em.polygons:
    c=ew@p.center
    if p.normal.z>0.99 and -15.40<c.z<-15.385 and 7.9<math.hypot(c.x-CX,c.y-CY)<26.3:
        cnt+=1; area+=p.area; mn=ex.material_slots[p.material_index].material.name; mats[mn]=mats.get(mn,0)+1
print('HULLDECK',cnt,round(area,1),mats, 'scale',ex.scale[:], 'rot',ex.rotation_euler[:])
