"""Library (rhY round 3): bookcases parallel to and hard against their duct flanks (east one was
buried in the duct, west one stood 1.5 m off it); plants to the glass-side bookcase ends; bust on
the reading table in front of the west bookcase; vase removed. Re-runnable."""
import bpy, math, sys, json
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT); import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320; LD=-15.3734
def P(a,r,z=0.0): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
def ang(v): return math.degrees(math.atan2(v.y-CY,v.x-CX))%360
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
scn=bpy.context.scene; R={}
def D(): bpy.context.view_layer.update(); return bpy.context.evaluated_depsgraph_get()
def duct_line(pier, side_bay):
    """Fit the duct flank (seen from the room) at mid-height as a 2D line: point + direction."""
    d=D(); hits=[]
    for r in [15.0+0.5*k for k in range(15)]:
        for z in (LD+0.9,LD+1.3):
            o=P(side_bay,r,z); t=P(pier,r,z); dirv=(t-o).normalized()
            h,l,n,i,ob,_=scn.ray_cast(d,o,dirv,distance=10)
            if h and ('Exterior' in ob.name or 'Partition' in ob.name): hits.append(Vector((l.x,l.y)))
    c=sum(hits,Vector((0,0)))/len(hits)
    sxx=sum((p.x-c.x)**2 for p in hits); syy=sum((p.y-c.y)**2 for p in hits); sxy=sum((p.x-c.x)*(p.y-c.y) for p in hits)
    a=0.5*math.atan2(2*sxy,sxx-syy); return c,Vector((math.cos(a),math.sin(a)))
def long_axis(o):
    V=[Vector((p.x,p.y)) for p in pts(o)]; c=sum(V,Vector((0,0)))/len(V)
    sxx=sum((p.x-c.x)**2 for p in V); syy=sum((p.y-c.y)**2 for p in V); sxy=sum((p.x-c.x)*(p.y-c.y) for p in V)
    a=0.5*math.atan2(2*sxy,sxx-syy); return c,Vector((math.cos(a),math.sin(a)))
BAY=292.5
u=Vector((math.cos(math.radians(BAY)),math.sin(math.radians(BAY)),0)); t=Vector((-u.y,u.x,0))
for name,sgn in (('Lower Deck - Library Bookcase West',-1.0),('Lower Deck - Library Bookcase East',1.0)):
    o=bpy.data.objects[name]
    bc,bd=long_axis(o)
    turn=math.atan2(u.y,u.x)-math.atan2(bd.y,bd.x)
    turn=(turn+math.pi/2)%math.pi-math.pi/2
    T=Matrix.Translation((bc.x,bc.y,0)); o.matrix_world=T@Matrix.Rotation(turn,4,'Z')@T.inverted()@o.matrix_world
    bpy.context.view_layer.update()
    # start on the bay centreline at r 18.9, then slide sideways toward its duct
    V=pts(o); c=sum(V,Vector())/len(V); tgt=P(BAY,18.9)
    o.location+=Vector((tgt.x-c.x,tgt.y-c.y,0))
    n3=t*sgn
    for it in range(4):
        d=D(); V=pts(o); ext=max(v.dot(n3) for v in V)
        back=[v for v in V if v.dot(n3)>ext-0.03]
        own={m.name for m in G.hier(o)}; gaps=[]
        for v in back[::max(1,len(back)//150)]:
            s_=v+n3*0.002
            for _ in range(10):
                h,l,nn,i,ob,_=scn.ray_cast(d,s_,n3,distance=8.0)
                if not h: break
                if not ('Exterior' in ob.name or 'Partition' in ob.name): s_=l+n3*0.002; continue
                gaps.append((l-v).length); break
        if not gaps: break
        g=min(gaps)-0.02
        if abs(g)<0.005: break
        o.location+=n3*g
    R[name]={'turn_deg':round(math.degrees(turn),1)}
# plants to the glass-side ends of the bookcases
bpy.context.view_layer.update()
for plant,case in (('Library - Plant West','Lower Deck - Library Bookcase West'),('Library - Plant East','Lower Deck - Library Bookcase East')):
    p=bpy.data.objects.get(plant); c=bpy.data.objects[case]
    if not p: continue
    V=pts(c); cc=sum(V,Vector())/len(V); rdir=Vector((cc.x-CX,cc.y-CY,0)).normalized()
    outer=max(V,key=lambda v:v.dot(rdir))
    toward_room=Vector((P(292.5,19.5).x-cc.x,P(292.5,19.5).y-cc.y,0)).normalized()
    tgt=Vector((outer.x,outer.y,0))+rdir*0.55+toward_room*0.35
    PV=pts(p); pc=sum(PV,Vector())/len(PV)
    p.location+=Vector((tgt.x-pc.x,tgt.y-pc.y,LD-min(q.z for q in PV)))
# bust on the reading table in front of the west bookcase; vase out
G.remove_tree('Library - Reading Vase West')
tab=bpy.data.objects.get('Library - Reading Table West'); bust=bpy.data.objects.get('Library - Bust')
case=bpy.data.objects['Lower Deck - Library Bookcase West']
if tab and bust:
    V=pts(case); cc=sum(V,Vector())/len(V)
    toward_room=Vector((P(292.5,19.5).x-cc.x,P(292.5,19.5).y-cc.y,0)).normalized()
    tgt=Vector((cc.x,cc.y,0))+toward_room*0.95
    TV=pts(tab); tc=sum(TV,Vector())/len(TV); tab.location+=Vector((tgt.x-tc.x,tgt.y-tc.y,LD-min(q.z for q in TV)))
    bpy.context.view_layer.update(); TV=pts(tab); top=max(q.z for q in TV); tc=sum(TV,Vector())/len(TV)
    BV=pts(bust); bc_=sum(BV,Vector())/len(BV); bust.location+=Vector((tc.x-bc_.x,tc.y-bc_.y,top+0.002-min(q.z for q in BV)))
json.dump(R,open(ROOT+'recovery_review/library_fix.json','w'),indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('LIBFIX',R)
