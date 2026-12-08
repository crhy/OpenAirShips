import bpy, math, json
ROOT='/media/rhy/data/OpenAirShipsBlender/'
bad=[]; huge=[]
for o in bpy.data.objects:
    if o.type!='MESH' or not o.data.vertices: continue
    n=0; mx=0.0
    for v in o.data.vertices:
        c=v.co
        if not (math.isfinite(c.x) and math.isfinite(c.y) and math.isfinite(c.z)):
            n+=1
        else:
            mx=max(mx,abs(c.x),abs(c.y),abs(c.z))
    if n: bad.append({'obj':o.name,'nan_verts':n,'total':len(o.data.vertices)})
    if mx>1e5: huge.append({'obj':o.name,'max_coord':mx})
mats=[]
for m in bpy.data.materials:
    if not m.use_nodes: continue
    for nd in m.node_tree.nodes:
        if nd.type=='BSDF_PRINCIPLED':
            for k in ('Alpha','Roughness','IOR','Metallic'):
                s=nd.inputs.get(k)
                if s is not None and not s.is_linked:
                    val=s.default_value
                    if not math.isfinite(val): mats.append({'mat':m.name,'input':k,'val':str(val)})
OUT={'nan_objects':bad,'huge_objects':huge,'bad_material_inputs':mats,
     'lower_deck_collections':[c.name for c in bpy.data.collections if 'Lower Deck' in c.name or
                               any('Lower Deck' in p.name for p in [c])]}
with open(ROOT+'recovery_review/nan_diag.json','w') as f: json.dump(OUT,f,indent=1)
print('NAN DIAG OK', len(bad), len(huge), len(mats))
