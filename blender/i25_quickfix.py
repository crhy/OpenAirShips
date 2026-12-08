"""Issue #25 quick fixes (placement). Re-runnable where noted; run once after i25_floor_banister_jacuzzi."""
import bpy, math, sys
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import glb_lib as G
CX,CY=0.923723,0.925320; LD=-15.3734
R={}
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
def P(a,r,z=0): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
def ang(v): return math.degrees(math.atan2(v.y-CY,v.x-CX))%360
def rr(v): return math.hypot(v.x-CX,v.y-CY)
def hide(o,flag):
    for m in G.hier(o):
        if m.type=='MESH': m.hide_viewport=flag
def settle(o, extra=()):
    """drop o onto whatever is directly under its footprint (ignoring itself and `extra`)"""
    hide(o,True); [hide(e,True) for e in extra]
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
    V=pts(o); lo=min(v.z for v in V); c=sum(V,Vector())/len(V)
    xs=[v.x for v in V]; ys=[v.y for v in V]
    best=None
    for fx in (0.3,0.5,0.7):
        for fy in (0.3,0.5,0.7):
            x=min(xs)+(max(xs)-min(xs))*fx; y=min(ys)+(max(ys)-min(ys))*fy
            h,l,n,i,ob,_=sc.ray_cast(dg,Vector((x,y,lo+0.25)),Vector((0,0,-1)),distance=3)
            if h: best=l.z if best is None else max(best,l.z)
    hide(o,False); [hide(e,False) for e in extra]
    if best is not None: o.location.z+=best+0.001-lo
    bpy.context.view_layer.update()
    return None if best is None else round(best+0.001-lo,3)
def rotate_about(o, deg):
    V=pts(o); c=sum(V,Vector())/len(V)
    o.matrix_world=Matrix.Translation((c.x,c.y,0))@Matrix.Rotation(math.radians(deg),4,'Z')@Matrix.Translation((-c.x,-c.y,0))@o.matrix_world
    bpy.context.view_layer.update()
def move(objs, d):
    for o in objs: o.location+=d
    bpy.context.view_layer.update()
# hull BVH (for clearance)
ex=bpy.data.objects['Airship - Complete Exterior']; ew=ex.matrix_world
HV=[ew@v.co for v in ex.data.vertices]
hull=BVHTree.FromPolygons(HV,[list(p.vertices) for p in ex.data.polygons])
def clear_of_hull(objs, margin=0.03, zmin=None):
    for o in objs:
        for v in pts(o)[::5]:
            if zmin is not None and v.z<zmin: continue
            if hull.find_nearest(v)[3]<margin: return False
    return True
# 1 game controllers
g=[o.name for o in bpy.data.objects if o.parent is None and 'Gamepad' in o.name]
for n in g: G.remove_tree(n)
R['gamepads removed']=g
# 2 kitchen / shop / dining settles
kb=bpy.data.objects.get('Kitchen - Prop Knife Block')
if kb and not kb.get('i25_turned'): rotate_about(kb,180); kb['i25_turned']=True
for n in ('Kitchen - Prop Cutting Board','Kitchen - Prop Knife Block','Kitchen - Prop Kettle','Kitchen - Prop Enamel Pot','Workshop - Extra Crowbar','Dining - Wine','Dining - Goblets'):
    o=bpy.data.objects.get(n)
    if o: R['settle '+n]=settle(o)
sp=bpy.data.objects.get('Kitchen - Prop Spoon')
if sp: R['settle spoon']=settle(sp)
# 3 lounge drinks table beside the side sofa, bottles + goblets on it
tb=bpy.data.objects['Lounge - Drinks Table']; ss=bpy.data.objects['Lounge - Side Sofa']
items=[bpy.data.objects[n] for n in ('Lounge - Bottles','Lounge - Goblets')]
if not tb.get('i25_moved'):
    SV=pts(ss); sc_=sum(SV,Vector())/len(SV)
    a_s=ang(sc_); tan=Vector((-math.sin(math.radians(a_s)),math.cos(math.radians(a_s)),0))
    half=max((v-sc_).dot(tan) for v in SV)
    TV=pts(tb); tc=sum(TV,Vector())/len(TV)
    side=-1 if (tc-sc_).dot(tan)<0 else 1
    tgt=sc_+tan*side*(half+0.35)
    d=Vector((tgt.x-tc.x,tgt.y-tc.y,0)); move([tb]+items,d); tb['i25_moved']=True
settle(tb)
for o in items: R['settle '+o.name]=settle(o,extra=[x for x in items if x is not o])
# 4 theater: undo the screen shrink
for n,(sx,sz) in (('Lower Deck - Library Giant Television',(0.375,0.75)),('Lower Deck - Library Soundbar',(0.6,1.0))):
    o=bpy.data.objects[n]
    if o.get('issue24_scaled'):
        a=math.radians(292.5); M=Matrix.Translation(P(292.5,24.0,LD))@Matrix.Rotation(a,4,'Z')
        o.matrix_world=M@Matrix.Diagonal((1.0,1/sx,1/sz,1.0))@M.inverted()@o.matrix_world
        del o['issue24_scaled']; R['restored '+n]=True
# 5 beds out of the doorway (lower bedrooms): slide bed + nightstands away from the bay centre line
for tag,bay in (('Bedroom One',67.5),):
    bed=bpy.data.objects.get(tag+' - Bed'); ns=[bpy.data.objects.get('%s - Nightstand %d'%(tag,k)) for k in (1,2)]
    grp=[o for o in [bed]+ns if o]
    if not grp or bed.get('i25_shift'): continue
    tan=Vector((-math.sin(math.radians(bay)),math.cos(math.radians(bay)),0))
    step=0; moved=0.0
    while step<30:
        move(grp,tan*0.05); moved+=0.05; step+=1
        if not clear_of_hull(grp,0.04,zmin=LD+0.1): move(grp,-tan*0.05); moved-=0.05; break
    bed['i25_shift']=round(moved,2); R['bed shift '+tag]=round(moved,2)
# 6 bunk bed: long side against the core wall, ladder side facing the window
bk=bpy.data.objects.get('Bedroom Two - Bunk') or bpy.data.objects.get('Bedroom Two - Bed')
if bk and not bk.get('i25_bunk'):
    bay=247.5; out=Vector((math.cos(math.radians(bay)),math.sin(math.radians(bay)),0)); tan=Vector((-out.y,out.x,0))
    V=pts(bk); c=sum(V,Vector())/len(V)
    def long_axis():
        V=pts(bk); c=sum(V,Vector())/len(V)
        e_out=max((v-c).dot(out) for v in V)-min((v-c).dot(out) for v in V); e_tan=max((v-c).dot(tan) for v in V)-min((v-c).dot(tan) for v in V)
        return e_out,e_tan
    e_out,e_tan=long_axis()
    if e_out>e_tan: rotate_about(bk,90)
    # ladder side = side with more geometry in the middle heights, away from the frame centre
    V=pts(bk); c=sum(V,Vector())/len(V); lo=min(v.z for v in V)
    mid=[v for v in V if lo+0.4<v.z<lo+1.3]
    plus=sum(1 for v in mid if (v-c).dot(out)>0.25); minus=sum(1 for v in mid if (v-c).dot(out)<-0.25)
    if minus>plus: rotate_about(bk,180)
    V=pts(bk); hb=min(rr(v) for v in V)
    move([bk],out*(13.72-hb))
    ns=[bpy.data.objects.get('Bedroom Two - Nightstand %d'%k) for k in (1,2)]
    V=pts(bk); c=sum(V,Vector())/len(V); half=max((v-c).dot(tan) for v in V)
    for k,sd in enumerate((-1,1)):
        o=ns[k]
        if not o: continue
        NV=pts(o); nc=sum(NV,Vector())/len(NV); tgt=c+tan*sd*(half+0.32); tgt=Vector((tgt.x,tgt.y,0))
        tgt=P(ang(tgt),13.95)
        move([o],Vector((tgt.x-nc.x,tgt.y-nc.y,0)))
    bk['i25_bunk']=True; R['bunk']='long side on the core wall'
# 7 car toward the window
car=bpy.data.objects.get('Laundry - 1953 Buick Skylark Convertible')
if car and not car.get('i25_car'):
    V=pts(car); c=sum(V,Vector())/len(V); out=Vector(((c.x-CX),(c.y-CY),0)).normalized(); moved=0
    while moved<3.0:
        move([car],out*0.1); moved+=0.1
        if max(rr(v) for v in pts(car))>25.35 or not clear_of_hull([car],0.08,zmin=LD+0.15): move([car],-out*0.1); moved-=0.1; break
    car['i25_car']=round(moved,2); R['car moved out']=round(moved,2)
# 8 bookcases up to their thrust pipe (books and anything on top travel with them)
for n,pipe in (('Lower Deck - Library Bookcase West',270.0),('Lower Deck - Library Bookcase East',315.0)):
    bc=bpy.data.objects[n]
    if bc.get('i25_pipe'): continue
    V=pts(bc); c=sum(V,Vector())/len(V); top=max(v.z for v in V)
    xs=(min(v.x for v in V),max(v.x for v in V)); ys=(min(v.y for v in V),max(v.y for v in V))
    riders=[bpy.data.objects.get(n+' Books')]
    for o in bpy.data.objects:
        if o.parent is not None or o in riders or o is bc: continue
        W=pts(o)
        if not W: continue
        oc=sum(W,Vector())/len(W)
        if xs[0]<oc.x<xs[1] and ys[0]<oc.y<ys[1] and min(w.z for w in W)>top-0.06 and min(w.z for w in W)<top+0.3: riders.append(o)
    riders=[o for o in riders if o]
    a_c=ang(c); dirn=-1 if pipe<a_c else 1
    tan=Vector((-math.sin(math.radians(a_c)),math.cos(math.radians(a_c)),0))*dirn
    moved=0.0
    while moved<3.0:
        move([bc]+riders,tan*0.02); moved+=0.02
        if not clear_of_hull([bc],0.02,zmin=LD+0.1): move([bc]+riders,-tan*0.02); moved-=0.02; break
    bc['i25_pipe']=round(moved,2); R['bookcase to pipe '+n]=(round(moved,2),[o.name for o in riders])
# 9 chess to the window
grp=[bpy.data.objects[n] for n in ('Library - Chess Table','Library - Chess Set','Library - Chess Chair East','Library - Chess Chair West')]
if not grp[0].get('i25_chess'):
    V=pts(grp[0]); c=sum(V,Vector())/len(V); out=Vector(((c.x-CX),(c.y-CY),0)).normalized()
    maxr=max(rr(v) for o in grp for v in pts(o))
    move(grp,out*(25.0-maxr)); grp[0]['i25_chess']=True; R['chess moved out']=round(25.0-maxr,2)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('I25Q',R)
