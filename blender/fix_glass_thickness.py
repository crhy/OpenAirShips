"""Give glazing an inward radial thickness without lifting its top rim."""
import bpy,math,json
ROOT='/media/rhy/data/OpenAirShipsBlender/'
AXIS_X=-0.000347; AXIS_Z=-0.009674
report={}
for label in ['Upper','Lower']:
    objects=[bpy.data.objects[f'{label} Deck Glass Window {i:02d}'] for i in range(1,9)]
    old=objects[0].data
    if old.get('level_radial_thickness'):
        raise RuntimeError('Thickness already corrected; refusing to apply twice')
    outer=[tuple(v.co) for v in old.vertices]
    n=len(outer); boundary=int(old['boundary_vertex_count'])
    back=[]
    for x,y,z in outer:
        dx=x-AXIS_X;dz=z-AXIS_Z;r=math.hypot(dx,dz)
        back.append((AXIS_X+dx*(r-.04)/r,y,AXIS_Z+dz*(r-.04)/r))
    faces=[tuple(p.vertices) for p in old.polygons]
    # Every outer boundary edge gets a vertical-height-preserving return.
    edge_counts={};edge_directions={}
    for face in faces:
        for a,b in zip(face,face[1:]+face[:1]):
            key=tuple(sorted((a,b)))
            edge_counts[key]=edge_counts.get(key,0)+1;edge_directions[key]=(a,b)
    rims=[]
    for key,count in edge_counts.items():
        if count==1:
            a,b=edge_directions[key];rims.append((b,a,a+n,b+n))
    all_faces=faces+[tuple(i+n for i in reversed(face)) for face in faces]+rims
    mesh=bpy.data.meshes.new(label+' Glass - Level Rims')
    mesh.from_pydata(outer+back,[],all_faces);mesh.update()
    for p in mesh.polygons:p.use_smooth=p.index<2*len(faces)
    for m in old.materials:mesh.materials.append(m)
    mesh['boundary_vertex_count']=boundary
    mesh['level_radial_thickness']=.04
    for obj in objects:
        obj.data=mesh
        for mod in list(obj.modifiers):
            if mod.type=='SOLIDIFY':obj.modifiers.remove(mod)
        obj['construction']='Copied hull perimeter; inward radial thickness with level horizontal rims'
    edge_top=max(y for x,y,z in outer)
    report[label]={'outer_surface_max_change':max((mesh.vertices[i].co-old.vertices[i].co).length for i in range(n)),
       'outer_top_local_y':edge_top,'finished_top_local_y':max(v.co.y for v in mesh.vertices),
       'inner_outer_height_difference':max(abs(mesh.vertices[i].co.y-mesh.vertices[i+n].co.y) for i in range(n)),
       'rim_faces':len(rims),'linked_panes':len(objects)}
json.dump(report,open(ROOT+'recovery_review/level_glass_result.json','w'),indent=2)
for area in bpy.context.screen.areas:area.tag_redraw()
print('LEVEL GLASS RIMS COMPLETE',report)
