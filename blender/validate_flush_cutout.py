import bpy,json,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
h=bpy.data.objects['Airship - Complete Exterior']
# Test points inside the former lip at floor height along the entire opening.
vs=[h.matrix_world@v.co for v in h.data.vertices]
polys=[list(p.vertices) for p in h.data.polygons if all(17.79<vs[i].z<18.049 for i in p.vertices)]
bvh=BVHTree.FromPolygons(vs,polys)
hits=[]
for k in range(31):
 a=math.radians(-77.8+30*k/30)
 p=Vector((.923723+8.375*math.cos(a),.925320+8.375*math.sin(a),18.04))
 hit=bvh.ray_cast(p,Vector((0,0,-1)),.14)[0]
 if hit is not None:hits.append(list(hit))
r={'file':bpy.data.filepath,'former_lip_samples':31,'remaining_lip_hits':hits,'temporary_cutters':[o.name for o in bpy.data.objects if o.name.startswith('Temporary cutout')],'tile_faces':sum(p.material_index==0 for p in h.data.polygons),'uv_layers':[u.name for u in h.data.uv_layers]}
with open('/media/rhy/data/OpenAirShipsBlender/recovery_review/flush_cutout_validation.json','w') as f:json.dump(r,f,indent=2)
