import bpy, math, json
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
OUT={'ducts':[],'pivots':[],'orphans':[]}
for k in range(1,9):
    o=bpy.data.objects.get('Airship - Propulsion Duct %02d'%k)
    if not o: continue
    pts=[o.matrix_world@v.co for v in o.data.vertices]
    rs=[math.hypot(p.x-CX,p.y-CY) for p in pts]
    OUT['ducts'].append({'name':o.name,'r':[round(min(rs),2),round(max(rs),2)],
                         'z':[round(min(p.z for p in pts),2),round(max(p.z for p in pts),2)],
                         'scale':[round(v,4) for v in o.scale],
                         'loc':[round(v,2) for v in o.location],
                         'parent':o.parent.name if o.parent else None,
                         'in_collections':[c.name for c in o.users_collection]})
for k in range(1,9):
    p=bpy.data.objects.get('Airship - Thruster Pivot %02d'%k)
    if p: OUT['pivots'].append({'name':p.name,'loc':[round(v,2) for v in p.location],
                                'scale':[round(v,4) for v in p.scale],
                                'r':round(math.hypot(p.matrix_world.translation.x-CX,
                                                     p.matrix_world.translation.y-CY),2)})
for nm in ['Torus','Torus.001','Cylinder.001']:
    o=bpy.data.objects.get(nm)
    if o:
        pts=[o.matrix_world@v.co for v in o.data.vertices]
        rs=[math.hypot(p.x-CX,p.y-CY) for p in pts]
        OUT['orphans'].append({'name':nm,'r':[round(min(rs),2),round(max(rs),2)],
                               'scale':[round(v,3) for v in o.scale],
                               'collections':[c.name for c in o.users_collection],
                               'visible':o.visible_get()})
with open(ROOT+'recovery_review/duct_moved.json','w') as f: json.dump(OUT,f,indent=1)
print('DIAG OK')
