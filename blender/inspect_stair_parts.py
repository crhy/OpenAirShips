import bpy,json,collections
report={}
for o in bpy.context.scene.objects:
    if not o.name.startswith('Central Staircase'):continue
    mesh=o.data
    parent=list(range(len(mesh.vertices)))
    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]];i=parent[i]
        return i
    for e in mesh.edges:
        a,b=map(root,e.vertices);parent[a]=b
    groups=collections.defaultdict(list)
    for p in mesh.polygons:groups[root(p.vertices[0])].append(p)
    parts=[]
    for polys in groups.values():
        vs={v for p in polys for v in p.vertices};pts=[o.matrix_world@mesh.vertices[v].co for v in vs]
        parts.append({'faces':len(polys),'slots':dict(collections.Counter(p.material_index for p in polys)),'bounds':[[min(p[i] for p in pts),max(p[i] for p in pts)] for i in range(3)],'horizontal':dict(collections.Counter(p.material_index for p in polys if abs(p.normal.z)>.98))})
    report[o.name]=parts
with open('/media/rhy/data/OpenAirShipsBlender/recovery_review/stair_parts.json','w') as f:json.dump(report,f,indent=2)
