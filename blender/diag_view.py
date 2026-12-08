import bpy, math, json, sys
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
from mathutils import Vector
C=292.5; FIN=-15.3734
dg=bpy.context.evaluated_depsgraph_get()
scn=bpy.context.scene
origin=L.P(C,23.2,FIN+1.60)
OUT={'origin':list(origin),'hits':[]}
a=math.radians(C)
d=Vector((math.cos(a),math.sin(a),0.0))
p=Vector(origin)
for i in range(12):
    ok,loc,nrm,idx,obj,mat = scn.ray_cast(dg, p, d, distance=400.0)
    if not ok: OUT['hits'].append('no more hits'); break
    r=math.hypot(loc.x-0.923723, loc.y-0.925320)
    ms=None
    try:
        me=obj.data
        if me.materials and idx < len(me.polygons):
            ms=me.materials[me.polygons[idx].material_index]
            ms=ms.name if ms else None
    except Exception as e: ms='err %s'%e
    OUT['hits'].append({'obj':obj.name,'r':round(r,3),'z':round(loc.z,3),
                        'dist':round((loc-Vector(origin)).length,3),'mat':ms,
                        'hide_render':obj.hide_render,'visible':obj.visible_get()})
    p = loc + d*0.005
with open(ROOT+'recovery_review/view_diag.json','w') as f: json.dump(OUT,f,indent=1)
print('VIEW DIAG OK')
