import bpy, json, os
ROOT='/media/rhy/data/OpenAirShipsBlender/'
OUT={'image_count':len(bpy.data.images),'images':[],'broken_mats':[],'ok_mats':[]}
for im in bpy.data.images:
    OUT['images'].append({'name':im.name,'filepath':im.filepath,
                          'has_data':im.has_data,'size':list(im.size),'users':im.users})
for m in bpy.data.materials:
    if not m.use_nodes: continue
    tex=[n for n in m.node_tree.nodes if n.type=='TEX_IMAGE']
    if not tex: continue
    missing=[n.name for n in tex if n.image is None or not n.image.has_data]
    rec={'mat':m.name,'tex_nodes':len(tex),'missing':missing}
    (OUT['broken_mats'] if missing else OUT['ok_mats']).append(rec)
OUT['broken_count']=len(OUT['broken_mats']); OUT['ok_count']=len(OUT['ok_mats'])
for nm in ['OP - Walnut','OP - Rug (indigo & cream)','LD - Herringbone Oak (library)','OP - Cherry']:
    m=bpy.data.materials.get(nm)
    if m and m.use_nodes:
        OUT.setdefault('focus',{})[nm]=[{'node':n.name,'image':(n.image.name if n.image else None),
                                         'has_data':(n.image.has_data if n.image else None),
                                         'path':(n.image.filepath if n.image else None)}
                                        for n in m.node_tree.nodes if n.type=='TEX_IMAGE']
with open(ROOT+'recovery_review/image_diag.json','w') as f: json.dump(OUT,f,indent=1)
print('IMG DIAG OK', OUT['image_count'], 'broken', OUT['broken_count'], 'ok', OUT['ok_count'])
