import bpy, json, os
ROOT='/media/rhy/data/OpenAirShipsBlender/'
scn=bpy.context.scene
w=scn.world
OUT={'world':w.name if w else None,'use_nodes':bool(w and w.use_nodes),
     'view_layer_use_sky': scn.view_layers[0].use_sky if scn.view_layers else None,
     'film_transparent':scn.render.film_transparent,
     'cycles_film_transparent':getattr(scn.cycles,'film_transparent',None),
     'nodes':[]}
if w and w.use_nodes:
    for n in w.node_tree.nodes:
        e={'type':n.type,'name':n.name}
        if n.type=='TEX_ENVIRONMENT':
            e['image']=n.image.name if n.image else None
            e['filepath']=n.image.filepath if n.image else None
            e['has_data']=n.image.has_data if n.image else None
            e['exists']=os.path.exists(bpy.path.abspath(n.image.filepath)) if n.image else None
        if n.type=='BACKGROUND':
            e['strength']=n.inputs['Strength'].default_value
            e['color']=list(n.inputs['Color'].default_value)
            e['color_linked']=n.inputs['Color'].is_linked
        OUT['nodes'].append(e)
    OUT['links']=[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name)
                  for l in w.node_tree.links]
# sun / key lights in the scene
OUT['lights']=[{'name':o.name,'type':o.data.type,'energy':o.data.energy,
                'visible':o.visible_get(),'hide_render':o.hide_render}
               for o in bpy.data.objects if o.type=='LIGHT' and o.users_collection][:20]
OUT['hdri_dirs']={p:(os.listdir(ROOT+p)[:6] if os.path.isdir(ROOT+p) else 'missing')
                  for p in ['assets/polyhaven/hdri','recovery_review/hdri']}
with open(ROOT+'recovery_review/world_diag.json','w') as f: json.dump(OUT,f,indent=1)
print('WORLD DIAG OK')
