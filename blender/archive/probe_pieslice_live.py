import bpy, json, math
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
o = bpy.data.objects['PieSlice224-Full Airship']
OUT = {'name': o.name, 'loc': [round(v,4) for v in o.location],
       'rot_euler_deg': [round(math.degrees(v),3) for v in o.rotation_euler],
       'scale': [round(v,6) for v in o.scale],
       'dimensions': [round(v,3) for v in o.dimensions],
       'hide_viewport': o.hide_viewport, 'hide_render': o.hide_render,
       'visible': o.visible_get(), 'collections':[c.name for c in o.users_collection],
       'verts': len(o.data.vertices), 'polys': len(o.data.polygons),
       'mesh_name': o.data.name, 'users': o.data.users}

mods=[]
for m in o.modifiers:
    d={'name':m.name,'type':m.type,'show_viewport':m.show_viewport}
    if m.type=='NODES':
        ng=m.node_group
        d['node_group']= ng.name if ng else None
        if ng:
            d['nodes']=[(n.name,n.type, getattr(n,'node_tree',None).name if hasattr(n,'node_tree') and n.node_tree else None) for n in ng.nodes]
            try:
                d['inputs']={str(it.identifier): str(getattr(m, '["%s"]' % it.identifier, ''))
                             for it in ng.interface.items_tree if it.item_type=='SOCKET'}
            except Exception as e:
                d['inputs']='n/a: %s' % e
    mods.append(d)
OUT['modifiers']=mods

# evaluated (post-modifier) bounds in world space
dg = bpy.context.evaluated_depsgraph_get()
ev = o.evaluated_get(dg)
me = ev.to_mesh()
CX,CY = 0.923723,0.925320
pts=[o.matrix_world @ v.co for v in me.vertices]
if pts:
    rs=[math.hypot(p.x-CX,p.y-CY) for p in pts]
    OUT['evaluated'] = {'verts':len(pts),
        'z':[round(min(p.z for p in pts),3), round(max(p.z for p in pts),3)],
        'r_max': round(max(rs),3)}
    # radius profile of the evaluated result, for comparison with the hull
    prof={}
    for p in pts:
        zb=round(p.z,0)
        r=math.hypot(p.x-CX,p.y-CY)
        if r>prof.get(zb,0): prof[zb]=r
    OUT['evaluated']['radius_by_z']={str(int(k)):round(v,2) for k,v in sorted(prof.items())}
ev.to_mesh_clear()

# raw mesh (pre-modifier) in world space
raw=[o.matrix_world @ v.co for v in o.data.vertices]
rs=[math.hypot(p.x-CX,p.y-CY) for p in raw]
bear=[math.degrees(math.atan2(p.y-CY,p.x-CX))%360 for p in raw]
OUT['raw_world']={'z':[round(min(p.z for p in raw),3),round(max(p.z for p in raw),3)],
                  'r':[round(min(rs),3),round(max(rs),3)],
                  'bearing_span': [round(min(bear),1), round(max(bear),1)]}

# hull radius profile for comparison
h = bpy.data.objects['Airship - Complete Exterior']
hp={}
for v in h.data.vertices:
    p=h.matrix_world@v.co
    zb=round(p.z,0)
    r=math.hypot(p.x-CX,p.y-CY)
    if r>hp.get(zb,0): hp[zb]=r
OUT['hull_radius_by_z']={str(int(k)):round(v,2) for k,v in sorted(hp.items())}

with open(ROOT+'recovery_review/pieslice_probe.json','w') as f: json.dump(OUT,f,indent=1)
print('PIESLICE OK')
