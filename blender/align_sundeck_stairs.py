import bpy, json, math, bisect
from mathutils import Vector
from collections import Counter
ROOT='/media/rhy/data/OpenAirShipsBlender'
o=bpy.data.objects['Central Staircase - Main Spiral']
assert not o.get('sundeck_alignment_v1'), 'Alignment already applied'
# Work from a saved, reversible version of the current scene.
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/AirShip - Before Stair Alignment.blend',copy=True)
c=Vector((.923723,.925320))
wood_ids={i for p in o.data.polygons if p.material_index==1 for i in p.vertices}
def polar(p):
    d=Vector(p[:2])-c
    return math.atan2(d.y,d.x),d.length
samples=[polar(o.matrix_world@o.data.vertices[i].co) for i in wood_ids if (o.matrix_world@o.data.vertices[i].co).z>13.5]
def profile(points):
    groups={}
    for a,r in points: groups.setdefault(round(a,7),[]).append(r)
    return sorted((a,sum(rs)/len(rs)) for a,rs in groups.items())
inner=profile([(a,r) for a,r in samples if r<8.8])
outer=profile([(a,r) for a,r in samples if r>8.8])
def interp(points,a):
    j=bisect.bisect_left([p[0] for p in points],a)
    if j==0:return points[0][1]
    if j==len(points):return points[-1][1]
    x,y=points[j-1];xx,yy=points[j]
    return y+(yy-y)*(a-x)/(xx-x)
# Actual opening boundary, not an idealized circular approximation.
h=bpy.data.objects['Airship - Complete Exterior']
edges=Counter()
for p in h.data.polygons:
    if p.material_index!=0:continue
    pts=[tuple(round(t,5) for t in h.matrix_world@h.data.vertices[i].co) for i in p.vertices]
    for a,b in zip(pts,pts[1:]+pts[:1]):edges[tuple(sorted((a,b)))]+=1
boundary=[]
for (a,b),count in edges.items():
    if count==1 and all(9.4<polar(p)[1]<9.6 for p in (a,b)):
        boundary.extend([polar(a),polar(b)])
target_outer=profile(boundary)
src_i=Vector((6.39137125015,-5.14025449753));src_o=Vector((7.21233081818,-6.00158596039))
dst_i=Vector((6.59153,-5.25880));dst_o=Vector((7.30542,-6.04647))
ai,ri=polar(src_i);ao,ro=polar(src_o)
bi,si=polar(dst_i);bo,so=polar(dst_o)
dz=18.0170498-17.80244446-.14250946
before=[list(v.co) for v in o.data.vertices]
inv=o.matrix_world.inverted()
count=0
for v in o.data.vertices:
    p=o.matrix_world@v.co
    t=max(0.,min(1.,(p.z-10.)/4.))
    t=t*t*(3-2*t)
    if t==0:continue
    a,r=polar(p)
    lo,hi=interp(inner,a),interp(outer,a)
    u=(r-lo)/(hi-lo)
    aa=a+(bi-ai)*(1-u)+(bo-ao)*u
    rr=si+(interp(target_outer,aa)-si)*u
    q=Vector((c.x+rr*math.cos(aa),c.y+rr*math.sin(aa),p.z+dz))
    v.co=inv@(p.lerp(q,t));count+=1
o.data.update()
o['sundeck_alignment_v1']=True
o['alignment_note']='Upper flight fitted to actual tiled opening; unchanged below z=10m; final riser 142.509mm.'
with open(ROOT+'/recovery_review/stair_alignment_backup.json','w') as f:json.dump({'object':o.name,'vertices_before':before,'changed_vertices':count,'lift':dz},f)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/AirShip - Aligned Sun Deck Stairs.blend')
