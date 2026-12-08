"""Polar scan of both decks for holes in the finished floor."""
import bpy, math, json
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
dg=bpy.context.evaluated_depsgraph_get(); scn=bpy.context.scene
SKIPK=('Carpet','Rug','Runner')
out={}
for deck,Z in (('lower',-15.3734),('main',-12.209)):
    grid={}
    for a10 in range(0,3600,5):
        a=math.radians(a10/10)
        for ri in range(16,124):          # r 4.0 .. 30.75
            r=ri*0.25
            p=Vector((CX+r*math.cos(a),CY+r*math.sin(a),Z+0.9))
            # is this point inside the room volume? need a ceiling above and hull outward
            up=scn.ray_cast(dg,p,Vector((0,0,1)),distance=3.5)
            if not up[0]: continue
            o=p.copy(); res=None
            for _ in range(12):
                h,l,n,i,ob,mw=scn.ray_cast(dg,o,Vector((0,0,-1)),distance=2.0)
                if not h: res=('none',None); break
                if any(k in ob.name for k in SKIPK) or l.z>Z+0.03:
                    o=l-Vector((0,0,0.0005)); continue
                res=(ob.name,round(l.z,4)); break
            grid['%d|%d'%(a10,ri)]=res
    out[deck]=grid
json.dump(out,open(ROOT+'recovery_review/floor_holes.json','w'))
print('HOLES OK')
