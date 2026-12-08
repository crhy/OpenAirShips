import bpy, math, json, sys
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
from mathutils import Vector
C=292.5; FIN=-15.3734; CEIL=-12.3344
scn=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get()
OUT={}
for tag,z in [('green_band', CEIL-0.55), ('window', FIN+1.6), ('below_sill', FIN+0.10)]:
    o=Vector(L.P(C,20.0,z)); a=math.radians(C); d=Vector((math.cos(a),math.sin(a),0.0))
    hits=[];p=o.copy()
    for i in range(6):
        ok,loc,nrm,idx,ob,mw=scn.ray_cast(dg,p,d,distance=300.0)
        if not ok: hits.append('none'); break
        ms=None
        try:
            me=ob.data
            if me.materials and idx<len(me.polygons):
                mm=me.materials[me.polygons[idx].material_index]; ms=mm.name if mm else None
        except Exception as e: ms='err'
        hits.append({'obj':ob.name,'r':round(math.hypot(loc.x-0.923723,loc.y-0.925320),2),
                     'z':round(loc.z,2),'mat':ms})
        p=loc+d*0.01
    OUT[tag]=hits
# what does OP - Walnut actually look like?
for nm in ['OP - Walnut','OP - Rug (indigo & cream)']:
    m=bpy.data.materials.get(nm)
    if m and m.use_nodes:
        d2=[]
        for n in m.node_tree.nodes:
            if n.type=='HUE_SAT':
                d2.append({'node':'hsv','sat':n.inputs['Saturation'].default_value,
                           'val':n.inputs['Value'].default_value})
            if n.type=='MAPPING':
                d2.append({'node':'mapping','scale':list(n.inputs['Scale'].default_value)})
            if n.type=='MIX_RGB':
                d2.append({'node':'mix','blend':n.blend_type,
                           'c1':list(n.inputs['Color1'].default_value),
                           'c2':list(n.inputs['Color2'].default_value),
                           'fac_linked':n.inputs['Fac'].is_linked})
        OUT[nm]=d2
with open(ROOT+'recovery_review/band_diag.json','w') as f: json.dump(OUT,f,indent=1)
print('BAND OK')
