import bpy, math, sys, json
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT); import glb_lib as G
CX,CY=0.923723,0.925320; LD=-15.3734
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
def ob(n): return bpy.data.objects.get(n)
def upd(): bpy.context.view_layer.update()
def P(a,r,z=0.0): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
def settle(o):
    upd(); dg=bpy.context.evaluated_depsgraph_get(); V=pts(o); z0=min(p.z for p in V)
    own={m.name for m in G.hier(o)}; gap=None
    for p in [p for p in V if p.z<z0+0.01][::10]:
        s=Vector((p.x,p.y,p.z+0.002))
        for _ in range(6):
            h,l,n,i,obj,_=bpy.context.scene.ray_cast(dg,s,Vector((0,0,-1)),distance=3)
            if not h: break
            if obj.name in own: s=l-Vector((0,0,0.0005)); continue
            g=p.z-l.z; gap=g if gap is None else min(gap,g); break
    if gap is not None: o.location.z-=gap-0.0005
R={}
bench=ob('Workshop - Workbench'); b=math.radians(bench.get('wall_bearing',337.5)); tan=Vector((-math.sin(b),math.cos(b),0))
cb=ob('Workshop - Extra Crowbar'); cb.location-=tan*0.17; settle(cb)
# chess: slide the group away from the east bookcase, swap chair sides
tab=ob('Library - Chess Table'); st=ob('Library - Chess Set'); cw=ob('Library - Chess Chair West'); ce=ob('Library - Chess Chair East')
upd(); TV=pts(tab); tc=sum(TV,Vector())/len(TV); ta=math.degrees(math.atan2(tc.y-CY,tc.x-CX)); tr=math.hypot(tc.x-CX,tc.y-CY)
bce=ob('Lower Deck - Library Bookcase East'); BV=pts(bce); bcc=sum(BV,Vector())/len(BV); ba=math.degrees(math.atan2(bcc.y-CY,bcc.x-CX))
away=-1 if ((ba-ta+180)%360-180)>0 else 1
na=ta+away*math.degrees(0.40/tr); tgt=P(na,tr); d=Vector((tgt.x-tc.x,tgt.y-tc.y,0)); tab.location+=d; st.location+=d
def front_dir(root):
    P_=pts(root); zs=sorted(p.z for p in P_); zhi=zs[int(len(zs)*0.92)]
    top=[p for p in P_ if p.z>=zhi]; c=sum(P_,Vector())/len(P_); t=sum(top,Vector())/len(top)
    dd=Vector((c.x-t.x,c.y-t.y)); return (dd.normalized() if dd.length>0.02 else None), Vector((c.x,c.y))
for ch,s in ((cw,away),(ce,-away)):
    a=na+s*math.degrees(0.62/tr); spot=P(a,tr); V=pts(ch); c=sum(V,Vector())/len(V)
    ch.location+=Vector((spot.x-c.x,spot.y-c.y,0)); upd(); f,cc=front_dir(ch)
    if f:
        want=(Vector((tgt.x,tgt.y))-cc).normalized(); an=math.atan2(want.y,want.x)-math.atan2(f.y,f.x)
        T=Matrix.Translation((cc.x,cc.y,0)); ch.matrix_world=T@Matrix.Rotation(an,4,'Z')@T.inverted()@ch.matrix_world
# console: back down onto what is really under it
co=ob('Library - Console'); co.location.z+=0.25; settle(co)
# lounge plant onto real floor
lp=ob('Lounge - Plant')
for k in range(8):
    upd(); dg=bpy.context.evaluated_depsgraph_get(); V=pts(lp); c=sum(V,Vector())/len(V)
    h,l,n,i,obj,_=bpy.context.scene.ray_cast(dg,Vector((c.x,c.y,LD+0.5)),Vector((0,0,-1)),distance=1)
    if h and obj.name!='Airship - Complete Exterior' and 'Plant' not in obj.name and abs(l.z-LD)<0.05: break
    lp.location-=Vector((c.x-CX,c.y-CY,0)).normalized()*0.15
upd(); lp.location.z+=LD-min(p.z for p in pts(lp))
# shelving 2 and bathroom plants a little further off the hull
s2=ob('Workshop - Steel Shelving 2'); b2=math.radians(s2.get('wall_bearing',337.5)); rd=Vector((math.cos(b2),math.sin(b2),0))
s2.location+=rd*0.05
for o in [o for o in bpy.data.objects if o.parent is None and o.name.startswith('Workshop - Extra Shelf 2-')]: o.location+=rd*0.05
for n in ('Bathroom Aft - Plant','Bathroom Forward - Plant'):
    o=ob(n); V=pts(o); c=sum(V,Vector())/len(V); o.location-=Vector((c.x-CX,c.y-CY,0)).normalized()*0.10
upd(); bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend'); print('R4FIX3 done')
