import bpy, math
from mathutils import Vector
CX,CY=0.923723,0.925320; MF=-12.209
dg=bpy.context.evaluated_depsgraph_get(); scn=bpy.context.scene
def P(a,r,z): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
eye=P(345,23.5,MF+1.3)
for tz in (MF+0.4,MF+0.9,MF+1.5,MF+2.2):
    for ta in (357,358.5,0.5):
        tgt=P(ta,24.5,tz); d=(tgt-eye).normalized(); o=eye.copy(); hits=[]
        for _ in range(5):
            h,l,n,i,ob,mw=scn.ray_cast(dg,o,d,distance=30)
            if not h: break
            me=ob.evaluated_get(dg).data; p=me.polygons[i]
            mat=ob.material_slots[p.material_index].material.name if ob.material_slots else None
            hits.append((ob.name[:22],mat[:24] if mat else None,round((l-eye).length,3),round(n.dot(d),2)))
            o=l+d*0.0005
        print('JAG',round(tz,2),ta,hits[:4])
