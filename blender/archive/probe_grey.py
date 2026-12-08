import bpy, math
from mathutils import Vector
CX,CY=0.923723,0.925320; LD=-15.3734
dg=bpy.context.evaluated_depsgraph_get()
for bay in (337.5,112.5,22.5):
    for da in (-9,-5,5,9):
        a=math.radians(bay+da); o=Vector((CX+17*math.cos(a),CY+17*math.sin(a),LD+1.5)); d=(Vector((CX,CY,LD+1.5))-o).normalized()
        h,l,n,i,ob,mw=bpy.context.scene.ray_cast(dg,o,d,distance=6)
        if not h: continue
        me=ob.evaluated_get(dg).data; p=me.polygons[i]
        m=ob.material_slots[p.material_index].material if ob.material_slots else None
        print('GREY bay',bay,da,ob.name,'|',m.name if m else None,'r',round(math.hypot(l.x-CX,l.y-CY),3))
for o in bpy.data.objects:
    if 'Wall Treatment' in o.name or 'Acoustic' in o.name or 'Panel' in o.name: print('GREYOBJ',o.name,[s.material.name for s in o.material_slots if s.material][:4])
