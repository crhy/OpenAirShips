import bpy, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender'
o=bpy.data.objects['Central Staircase - Main Spiral']
assert not o.get('deck_posts_anchored_v1'), 'Already anchored'
original=json.load(open(ROOT+'/recovery_review/stair_alignment_backup.json'))['vertices_before']
assert len(original)==len(o.data.vertices)
parent=list(range(len(original)))
def root(i):
    while parent[i]!=i:
        parent[i]=parent[parent[i]];i=parent[i]
    return i
for e in o.data.edges:
    a,b=map(root,e.vertices);parent[a]=b
groups={}
for i in range(len(original)):groups.setdefault(root(i),[]).append(i)
posts=[ids for ids in groups.values() if 17.98<min(original[i][2] for i in ids)<18.0 and len(ids)==24]
assert len(posts)==19, len(posts)
h=bpy.data.objects['Airship - Complete Exterior']
tile=[p for p in h.data.polygons if p.material_index==0]
tileids=sorted({i for p in tile for i in p.vertices});lookup={i:j for j,i in enumerate(tileids)}
bvh=BVHTree.FromPolygons([h.matrix_world@h.data.vertices[i].co for i in tileids],[[lookup[i] for i in p.vertices] for p in tile])
checks=[]
for ids in posts:
    points=[o.matrix_world@o.data.vertices[i].co for i in ids]
    center=sum(points,Vector())/len(points)
    hit,normal,idx,dist=bvh.ray_cast(Vector((center.x,center.y,20)),Vector((0,0,-1)),4)
    assert hit is not None, 'Post is not over tile'
    checks.append((ids,hit.z,min(p.z for p in points),max(p.z for p in points)))
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/AirShip - Before Railing Anchors.blend',copy=True)
inv=o.matrix_world.inverted();report=[]
for ids,deck,bottom,top in checks:
    target=deck-.005
    for i in ids:
        v=o.data.vertices[i];p=o.matrix_world@v.co
        p.z=target+(p.z-bottom)/(top-bottom)*(top-target)
        v.co=inv@p
    report.append({'vertices':ids,'old_bottom':bottom,'new_bottom':target,'tile_z':deck,'top_unchanged':top})
o.data.update();bpy.context.view_layer.update()
o['deck_posts_anchored_v1']=True
with open(ROOT+'/recovery_review/deck_railing_anchors.json','w') as f:json.dump(report,f,indent=2)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/AirShip - Anchored Sun Deck Railings.blend')
