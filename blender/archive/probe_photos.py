import bpy, bmesh, math
CX,CY=0.923723,0.925320
o=bpy.data.objects['Family Photograph Wall']
mats=[s.material.name if s.material else '-' for s in o.material_slots]
print('PHW mats',mats)
for m in [s.material for s in o.material_slots if s.material]:
    imgs=[n.image.name for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image] if m.use_nodes else []
    print('PHW',m.name,imgs)
bm=bmesh.new(); bm.from_mesh(o.data)
cnt={}
for f in bm.faces: cnt[mats[f.material_index]]=cnt.get(mats[f.material_index],0)+1
print('PHW faces per mat',cnt)
# per photo-material face: size
for mi,mn in enumerate(mats):
    fs=[f for f in bm.faces if f.material_index==mi]
    if not fs or len(fs)>8: continue
    big=max(fs,key=lambda f:f.calc_area())
    vs=[o.matrix_world@v.co for v in big.verts]
    w=max((vs[i]-vs[j]).length for i in range(len(vs)) for j in range(len(vs)))
    zs=[v.z for v in vs]
    print('PHW face',mn,'area',round(big.calc_area(),3),'h',round(max(zs)-min(zs),3),'uvlayers',len(o.data.uv_layers))
