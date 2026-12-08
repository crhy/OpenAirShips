import bpy,bmesh,json,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT='/media/rhy/data/OpenAirShipsBlender/'
wall=bpy.data.objects['Lower Deck - Circular Interior Wall']
cx,cy=.923723,.925320
floor=min(v.co.z for v in wall.data.vertices)
ceiling=max(v.co.z for v in wall.data.vertices)
radius=wall['outer_radius_m'];thickness=wall['wall_thickness_m']
hull=bpy.data.objects['Airship - Complete Exterior']
coords=[hull.matrix_world@v.co for v in hull.data.vertices]
# Ray tests against the original hull only, so the new walls cannot mask pipes.
bvh=BVHTree.FromPolygons(coords,[list(p.vertices) for p in hull.data.polygons])
report=json.load(open(ROOT+'recovery_review/lower_wall_result.json'))
bearings=[math.radians(a+22.5) for a in report['doorway_bearings_deg']]
N=256;W=4
results=[];objects=[]
for k,a in enumerate(bearings,1):
    name=f'Lower Deck - Pipe Partition {k:02d}'
    if bpy.data.objects.get(name):raise RuntimeError('Partition already exists: '+name)
    direction=Vector((math.cos(a),math.sin(a),0))
    tangent=Vector((-math.sin(a),math.cos(a),0))
    verts=[];distances=[]
    for j in range(N+1):
        z=floor+(ceiling-floor)*j/N
        # Stay just inside the room for ray tests at the horizontal deck surfaces.
        query_z=min(ceiling-.0001,max(floor+.0001,z))
        for w in range(W+1):
            t=thickness*(w/W-.5)
            origin=Vector((cx,cy,query_z))+direction*12+tangent*t
            hit,normal,index,distance=bvh.ray_cast(origin,direction,15)
            if hit is None:raise RuntimeError(f'No pipe intersection {k} {j} {w}')
            r=12+distance
            if not 13.5<r<23:raise RuntimeError(f'Unexpected pipe radius {r}')
            distances.append(r)
            # Small concealed overlaps avoid hairline gaps at the two joins.
            for rr in [math.sqrt(radius*radius-t*t)-.003,r+.002]:
                p=Vector((cx,cy,z))+direction*rr+tangent*t
                verts.append(tuple(p))
    def ix(j,w,s):return (j*(W+1)+w)*2+s
    faces=[]
    for j in range(N):
        for w in range(W):
            for s in [0,1]:
                q=[ix(j,w,s),ix(j+1,w,s),ix(j+1,w+1,s),ix(j,w+1,s)]
                faces.extend([q[:3],[q[0],q[2],q[3]]])
        for w in [0,W]:faces.append([ix(j,w,0),ix(j,w,1),ix(j+1,w,1),ix(j+1,w,0)])
    for j in [0,N]:
        for w in range(W):faces.append([ix(j,w,0),ix(j,w+1,0),ix(j,w+1,1),ix(j,w,1)])
    mesh=bpy.data.meshes.new(name+' Mesh');mesh.from_pydata(verts,[],faces);mesh.update()
    bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges)
    bm.to_mesh(mesh);bm.free()
    obj=bpy.data.objects.new(name,mesh)
    bpy.data.collections['02 - Interior Architecture'].objects.link(obj)
    mesh.materials.append(bpy.data.materials['Interior Walls - Warm Ivory'])
    obj['construction']='Straight radial partition; outer edge sampled from original thrust pipe surface'
    obj['wall_thickness_m']=thickness;obj['pipe_overlap_m']=.002
    obj['deck']='Lower only'
    objects.append(obj)
    results.append({'name':name,'bearing_deg':math.degrees(a)%360,'bottom_pipe_radius':distances[W//2],'top_pipe_radius':distances[-(W+1)+W//2],'height':ceiling-floor,'manifold':True})
for o in bpy.context.selected_objects:o.select_set(False)
for o in objects:o.select_set(True)
bpy.context.view_layer.objects.active=objects[0]
with open(ROOT+'recovery_review/pipe_partitions_result.json','w') as f:json.dump(results,f,indent=2)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Lower Deck Pipe Partitions.blend')
