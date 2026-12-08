import bpy, json, math
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
R={'rugs':[], 'counts':{}, 'top_level':0}
def bb(o):
    ps=[o.matrix_world@Vector(c) for c in o.bound_box]
    return [round(min(p[i] for p in ps),3) for i in range(3)]+[round(max(p[i] for p in ps),3) for i in range(3)]
for o in bpy.data.objects:
    n=o.name.lower()
    if o.type=='MESH' and any(k in n for k in ('rug','carpet','runner','persian')):
        b=bb(o); c=((b[0]+b[3])/2,(b[1]+b[4])/2)
        R['rugs'].append({'name':o.name,'verts':len(o.data.vertices),'faces':len(o.data.polygons),
          'mats':[s.material.name if s.material else None for s in o.material_slots],
          'bbox':b,'r':round(math.hypot(c[0]-CX,c[1]-CY),2),'ang':round(math.degrees(math.atan2(c[1]-CY,c[0]-CX))%360,1),
          'cols':[c.name for c in o.users_collection],'mods':[m.type for m in o.modifiers],
          'uv':len(o.data.uv_layers)})
R['counts']={t:sum(1 for o in bpy.data.objects if o.type==t) for t in ('MESH','EMPTY','LIGHT','CAMERA','ARMATURE')}
R['top_level']=sum(1 for o in bpy.data.objects if o.parent is None)
R['collections']=sorted((c.name,len(c.all_objects)) for c in bpy.data.collections)
R['persian_mats']=[m.name for m in bpy.data.materials if 'ersian' in m.name or 'Rug' in m.name or 'Carpet' in m.name]
R['people']=[o.name for o in bpy.data.objects if any(k in o.name.lower() for k in ('aya','person','human','figure','me ','rhy','avatar','man','woman'))][:40]
json.dump(R,open(ROOT+'recovery_review/inv_rugs.json','w'),indent=1)
print('INV OK',len(R['rugs']))
