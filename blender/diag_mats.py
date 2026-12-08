import bpy, json
ROOT='/media/rhy/data/OpenAirShipsBlender/'
OUT={}
def describe(mat):
    if mat is None: return None
    d={'name':mat.name,'blend':getattr(mat,'blend_method',None),
       'backface_cull':getattr(mat,'use_backface_culling',None),'nodes':[]}
    if mat.use_nodes:
        for n in mat.node_tree.nodes:
            e={'type':n.type,'name':n.name}
            if n.type=='BSDF_PRINCIPLED':
                for k in ('Base Color','Alpha','Transmission Weight','Roughness','Metallic','IOR'):
                    s=n.inputs.get(k)
                    if s is not None:
                        e[k]=list(s.default_value) if hasattr(s.default_value,'__len__') else s.default_value
                        e[k+'_linked']=s.is_linked
            d['nodes'].append(e)
    return d
for nm in ['OP - Low-Iron Clear Glass']:
    OUT[nm]=describe(bpy.data.materials.get(nm))
objs={}
for nm in ['Lower Deck - Library Seating Platform','Lower Deck - Library Rug',
           'Lower Deck - Library Bookcase West','Lower Deck - Library Floor',
           'Lower Deck Glass Window 01']:
    o=bpy.data.objects.get(nm)
    if o: objs[nm]={'slots':[m.name if m else None for m in o.data.materials],
                    'polys':len(o.data.polygons),
                    'mat_indices':sorted({p.material_index for p in o.data.polygons})}
OUT['objects']=objs
OUT['world']= bpy.context.scene.world.name if bpy.context.scene.world else None
OUT['film_transparent']=bpy.context.scene.render.film_transparent
with open(ROOT+'recovery_review/mat_diag.json','w') as f: json.dump(OUT,f,indent=1)
print('MAT DIAG OK')
