"""Bake object scale into mesh data, preserving every object's world transform.

Baking a parent's scale changes where its children sit, so all world matrices are
captured first and restored afterwards; objects whose mesh was baked then have
their scale forced to 1 (the mesh already carries it).
"""
import bpy, json
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
R={'baked': [], 'skipped': []}

def world_bbox(o):
    pts=[o.matrix_world@Vector(c) for c in o.bound_box]
    return (min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts),
            max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts))

bpy.context.view_layer.update()
IN_SCENE={o.name for o in bpy.data.objects if o.users_collection}
before_bbox={o.name: world_bbox(o) for o in bpy.data.objects
             if o.type=='MESH' and o.data.vertices and o.name in IN_SCENE}
before_world={o.name: o.matrix_world.copy() for o in bpy.data.objects}

users={}
for o in bpy.data.objects:
    if o.type=='MESH' and o.data:
        users.setdefault(o.data.name, []).append(o)

baked_objs=set()
for mesh_name, objs in users.items():
    scales={tuple(round(v,6) for v in o.scale) for o in objs}
    if len(scales)!=1:
        R['skipped'].append({'mesh':mesh_name,'reason':'differing user scales'}); continue
    s=list(scales)[0]
    if all(abs(v-1.0)<1e-9 for v in s): continue
    me=bpy.data.meshes[mesh_name]
    me.transform(Matrix.Diagonal((s[0],s[1],s[2],1.0)))
    if s[0]*s[1]*s[2] < 0: me.flip_normals()
    me.update()
    for o in objs: baked_objs.add(o.name)
    R['baked'].append({'mesh':mesh_name,'scale':list(s),'objects':[o.name for o in objs]})

# restore world transforms parent-first: setting a parent after its child would
# drag the child along a second time
def depth(o):
    d=0; p=o.parent
    while p is not None and d<64: d+=1; p=p.parent
    return d
for o in sorted(bpy.data.objects, key=depth):
    if o.name not in before_world: continue
    if o.name in baked_objs:
        loc, rot, _ = before_world[o.name].decompose()
        o.matrix_world = Matrix.Translation(loc) @ rot.to_matrix().to_4x4()
    else:
        o.matrix_world = before_world[o.name]
    bpy.context.view_layer.update()

after_bbox={o.name: world_bbox(o) for o in bpy.data.objects
            if o.type=='MESH' and o.data.vertices and o.name in IN_SCENE}
worst=0.0; worst_name=None
for k in before_bbox:
    if k in after_bbox:
        d=max(abs(a-b) for a,b in zip(before_bbox[k], after_bbox[k]))
        if d>worst: worst, worst_name = d, k
R['baked_count']=len(R['baked'])
R['max_world_bbox_drift_m']=round(worst,6)
R['worst_object']=worst_name
t=bpy.data.objects.get('Torus')
if t: R['torus']={'parent':t.parent.name if t.parent else None,'scale':list(t.scale),
                  'mesh':t.data.name,'mesh_users':t.data.users,
                  'collections':[c.name for c in t.users_collection]}
R['orphans_not_in_any_collection']=[o.name for o in bpy.data.objects if not o.users_collection][:30]
R['nonunit_mesh_objects_left']=sum(1 for o in bpy.data.objects
                                   if o.type=='MESH' and any(abs(v-1.0)>1e-6 for v in o.scale))
with open(ROOT+'recovery_review/scale_apply.json','w') as f: json.dump(R,f,indent=1)
if worst < 0.002:
    bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Metric Scale.blend')
    print('SCALE OK baked',R['baked_count'],'drift',R['max_world_bbox_drift_m'],'SAVED')
else:
    print('SCALE ABORT drift too large',R['max_world_bbox_drift_m'],worst_name)
