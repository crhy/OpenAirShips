import bpy, math, sys, json
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT); import glb_lib as G
CX,CY=0.923723,0.925320; LD=-15.3734
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
def ob(n): return bpy.data.objects.get(n)
def upd(): bpy.context.view_layer.update()
def P(a,r,z=0.0): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
R={}
# orphaned vice copies at the origin
dead=[o for o in bpy.data.objects if o.name.startswith('Workshop - Bench Vice |') and o.parent is None]
for o in dead: bpy.data.objects.remove(o,do_unlink=True)
R['vice orphans removed']=len(dead)
# chess group back from the TV, chairs either side of the table
tab=ob('Library - Chess Table'); st=ob('Library - Chess Set'); cw=ob('Library - Chess Chair West'); ce=ob('Library - Chess Chair East')
upd(); TV=pts(tab); tc=sum(TV,Vector())/len(TV); ta=math.degrees(math.atan2(tc.y-CY,tc.x-CX)); tr=math.hypot(tc.x-CX,tc.y-CY)
nr=tr-0.9; tgt=P(ta,nr); d=Vector((tgt.x-tc.x,tgt.y-tc.y,0))
tab.location+=d; st.location+=d
def front_dir(root):
    P_=pts(root); zs=sorted(p.z for p in P_); zhi=zs[int(len(zs)*0.92)]
    top=[p for p in P_ if p.z>=zhi]; c=sum(P_,Vector())/len(P_); t=sum(top,Vector())/len(top)
    dd=Vector((c.x-t.x,c.y-t.y)); return (dd.normalized() if dd.length>0.02 else None), Vector((c.x,c.y))
for ch,s in ((cw,-1),(ce,1)):
    a=ta+s*math.degrees(0.62/nr); spot=P(a,nr); V=pts(ch); c=sum(V,Vector())/len(V)
    ch.location+=Vector((spot.x-c.x,spot.y-c.y,0)); upd()
    f,cc=front_dir(ch)
    if f:
        want=(Vector((tgt.x,tgt.y))-cc).normalized(); an=math.atan2(want.y,want.x)-math.atan2(f.y,f.x)
        T=Matrix.Translation((cc.x,cc.y,0)); ch.matrix_world=T@Matrix.Rotation(an,4,'Z')@T.inverted()@ch.matrix_world
R['chess']='table r %.2f -> %.2f, chairs either side'%(tr,nr)
# pachira to the core end of the east bookcase
pl=ob('Library - Plant East'); bc=ob('Lower Deck - Library Bookcase East')
if pl and bc:
    upd(); V=pts(bc); c=sum(V,Vector())/len(V); rd=Vector((c.x-CX,c.y-CY,0)).normalized()
    inner=min(V,key=lambda v:v.dot(rd)); room=(P(292.5,19.0)-c); room.z=0; room.normalize()
    t=Vector((inner.x,inner.y,0))-rd*0.55+room*0.35; PV=pts(pl); pc=sum(PV,Vector())/len(PV)
    pl.location+=Vector((t.x-pc.x,t.y-pc.y,0)); R['pachira']='core end of east bookcase'
# workshop long tools apart on the bench shelf
bench=ob('Workshop - Workbench'); b=math.radians(bench.get('wall_bearing',337.5)); tan=Vector((-math.sin(b),math.cos(b),0))
for n,s in (('Workshop - Extra Sledgehammer',-0.42),('Workshop - Extra Crowbar',0.42)):
    o=ob(n)
    if o: o.location+=tan*s
# shelving 2 off the pipe (toward the door), bathroom plants in from the hull, console off the soundbar
s2=ob('Workshop - Steel Shelving 2')
if s2:
    b2=math.radians(s2.get('wall_bearing',337.5)); s2.location+=Vector((math.sin(b2),-math.cos(b2),0))*0.06
    for o in [o for o in bpy.data.objects if o.parent is None and o.name.startswith('Workshop - Extra Shelf 2-')]: o.location+=Vector((math.sin(b2),-math.cos(b2),0))*0.06
for n in ('Bathroom Aft - Plant','Bathroom Forward - Plant','Lounge - Plant'):
    o=ob(n)
    if o:
        V=pts(o); c=sum(V,Vector())/len(V); o.location-=Vector((c.x-CX,c.y-CY,0)).normalized()*0.07
co=ob('Library - Console')
if co: co.location.z+=0.03
upd()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('R4FIX2',json.dumps(R))
