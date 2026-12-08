import bpy, bmesh, json, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
data=json.load(open(ROOT+'recovery_review/exact_window_loops.json'))
hull=bpy.data.objects['Airship - Complete Exterior'];report={}
for key,label in [('upper','Upper Deck Glass'),('lower','Lower Deck Glass')]:
    source=[Vector(p) for p in data[key]['points']];perimeter=[]
    for a,b in zip(source,source[1:]+source[:1]):
        count=max(1,math.ceil((b-a).length/.06))
        perimeter.extend(a.lerp(b,j/count) for j in range(count))
    uv=[(math.atan2(p.z,p.x),p.y) for p in perimeter]
    ct=sum(t for t,y in uv)/len(uv);cy=sum(y for t,y in uv)/len(uv)
    def radius(y):return 13.976*math.sqrt(max(0,1-((y+1.4885)/8.6585)**2))
    residual=[radius(p.y)-math.hypot(p.x,p.z) for p in perimeter]
    mean=sum(residual)/len(residual)
    verts=[tuple(p) for p in perimeter];faces=[];N=len(perimeter);rings=32
    for ring in range(1,rings):
        s=1-ring/rings
        for i,(t,y) in enumerate(uv):
            tt=ct+(t-ct)*s;yy=cy+(y-cy)*s
            rr=radius(yy)-(mean+(residual[i]-mean)*s*s)
            verts.append((rr*math.cos(tt),yy,rr*math.sin(tt)))
    for ring in range(rings-1):
        for i in range(N):
            j=(i+1)%N;a=ring*N;b=(ring+1)*N
            faces.append((a+i,a+j,b+j,b+i))
    center=len(verts);rr=radius(cy)-mean
    verts.append((rr*math.cos(ct),cy,rr*math.sin(ct)))
    for i in range(N):faces.append(((rings-1)*N+i,(rings-1)*N+(i+1)%N,center))
    mesh=bpy.data.meshes.new(label+' - Copied Exterior Boundary')
    mesh.from_pydata(verts,[],faces);mesh.update()
    bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
    if sum(p.normal.x*p.center.x+p.normal.z*p.center.z for p in mesh.polygons)<0:
        bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.reverse_faces(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
    for p in mesh.polygons:p.use_smooth=True
    first=bpy.data.objects[label+' Window 01']
    for mat in first.data.materials:mesh.materials.append(mat)
    for index in range(1,9):
        obj=bpy.data.objects[f'{label} Window {index:02d}'];obj.data=mesh
        axis=Vector((-0.000347,0,-0.009674))
        obj.matrix_world=hull.matrix_world @ Matrix.Translation(axis) @ Matrix.Rotation(math.radians(45*(index-1)),4,'Y') @ Matrix.Translation(-axis)
        obj['construction']='Copied exterior boundary; curved interior patch'
    mesh['boundary_vertex_count']=N
    report[key]={'source_vertices':len(source),'boundary_vertices':N,'max_master_boundary_error':max((mesh.vertices[i].co-perimeter[i]).length for i in range(N))}
bvh=BVHTree.FromObject(hull,bpy.context.evaluated_depsgraph_get())
for key,label in [('upper','Upper Deck Glass'),('lower','Lower Deck Glass')]:
    errors=[]
    for i in range(1,9):
        obj=bpy.data.objects[f'{label} Window {i:02d}'];mat=hull.matrix_world.inverted()@obj.matrix_world
        errors.append(max(bvh.find_nearest(mat@v.co)[3] for v in list(obj.data.vertices)[:obj.data['boundary_vertex_count']]))
    report[key]['per_pane_max_hull_distance_local']=errors
with open(ROOT+'recovery_review/mesh_contour_result.json','w') as f:json.dump(report,f,indent=2)
for area in bpy.context.screen.areas:area.tag_redraw()
print('MESH CONTOUR REBUILD COMPLETE',report)
