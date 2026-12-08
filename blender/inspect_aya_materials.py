import bpy,json
o=bpy.data.objects['Scale Reference - Aya (Seated, Sun Deck)']
r={'object':o.name,'properties':str(dict(o.items())),'uvs':[u.name for u in o.data.uv_layers],'materials':[]}
for m in o.data.materials:
    if not m:continue
    nodes=[]
    for n in m.node_tree.nodes if m.use_nodes else []:
        d={'name':n.name,'type':n.type}
        if n.type=='TEX_IMAGE':d.update(image=n.image.name if n.image else None,path=n.image.filepath if n.image else None,packed=bool(n.image.packed_file) if n.image else None)
        nodes.append(d)
    r['materials'].append({'name':m.name,'nodes':nodes})
with open('/media/rhy/data/OpenAirShipsBlender/recovery_review/aya_materials.json','w') as f:json.dump(r,f,indent=2)
