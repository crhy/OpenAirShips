"""Clear-area profile of each flank wall above the thrust pipes (16 walls)."""
import bpy, math, json
from mathutils import Vector
CX,CY=0.923723,0.925320
LD=-15.3734; CEIL=-12.334
dg=bpy.context.evaluated_depsgraph_get(); scn=bpy.context.scene
out={}
for pier in range(0,360,45):
    for side in (-1,1):
        # find the wall face: cast tangentially from the bay centre toward the pier
        prof=[]
        for k in range(0,77):
            r=13.7+k*0.1
            bay=pier+side*22.5
            a=math.radians(bay); o=Vector((CX+r*math.cos(a),CY+r*math.sin(a),-13.2))
            tgt=Vector((CX+r*math.cos(math.radians(pier)),CY+r*math.sin(math.radians(pier)),-13.2))
            d=(tgt-o).normalized()
            h,l,n,i,ob,mw=scn.ray_cast(dg,o,d,distance=12)
            if not h: prof.append(None); continue
            wall=l-d*0.06
            # what is below / above along the wall face
            hd,ld,_,_,obd,_=scn.ray_cast(dg,Vector((wall.x,wall.y,CEIL-0.02)),Vector((0,0,-1)),distance=3.2)
            hu,lu,_,_,obu,_=scn.ray_cast(dg,Vector((wall.x,wall.y,LD+0.3)),Vector((0,0,1)),distance=3.2)
            prof.append([round(r,2),ob.name[:28],round(math.degrees(math.atan2(l.y-CY,l.x-CX))%360,2),
                         round(ld.z,3) if hd else None, obd.name[:28] if hd else None,
                         round(lu.z,3) if hu else None])
        out['%d%+d'%(pier,side)]=prof
json.dump(out,open('/media/rhy/data/OpenAirShipsBlender/recovery_review/pipe_walls.json','w'),indent=0)
print('PW OK')
