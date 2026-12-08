"""Arrival bay (main deck 112.5) redone (rhY: 'ReDoThisWholeBayAsSomethingNewAndElegant'):
an Observation Salon facing the glass. Keeps the antique Kashan rug; everything else replaced by
two pairs of leather lounge chairs in an arc facing the view, each pair sharing a side table (tea
service / wine and goblets), with two tall palms framing the window end. Re-runnable."""
import bpy, math, sys, json
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT); import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320; MF=-12.209; BAY=112.5
col=bpy.data.collections['03 - Arrival']
def P(a,r,z=0.0): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
R={'removed':[]}
for o in [o for o in list(col.objects) if o.parent is None and o.name!='Main Floor - Arrival Carpet']:
    R['removed'].append(o.name); G.remove_tree(o.name)
rug=bpy.data.objects['Main Floor - Arrival Carpet']; RV=pts(rug); rc=sum(RV,Vector())/len(RV)
rr_=math.hypot(rc.x-CX,rc.y-CY); ra=math.degrees(math.atan2(rc.y-CY,rc.x-CX))
out=Vector((math.cos(math.radians(ra)),math.sin(math.radians(ra)),0)); tan=Vector((-out.y,out.x,0))
ztop=max(p.z for p in RV)
def front_dir(root):
    P_=pts(root); zs=sorted(p.z for p in P_); zhi=zs[int(len(zs)*0.92)]
    top=[p for p in P_ if p.z>=zhi]; c=sum(P_,Vector())/len(P_); t=sum(top,Vector())/len(top)
    d=Vector((c.x-t.x,c.y-t.y)); return (d.normalized() if d.length>0.02 else None), Vector((c.x,c.y))
def face(root,want):
    bpy.context.view_layer.update(); f,c=front_dir(root)
    if f is None: return
    a=math.atan2(want.y,want.x)-math.atan2(f.y,f.x)
    T=Matrix.Translation((c.x,c.y,0)); root.matrix_world=T@Matrix.Rotation(a,4,'Z')@T.inverted()@root.matrix_world
def drop(root,z):
    bpy.context.view_layer.update(); root.location.z+=z-min(p.z for p in pts(root))
# chairs: arc facing the glass, gently toed in toward the salon centre
focus=Vector((rc.x,rc.y,0))+out*6.0
for k,dt in enumerate((-2.05,-0.75,0.75,2.05)):
    p=Vector((rc.x,rc.y,0))+out*0.85+tan*dt
    root=L.place('mid_century_lounge_chair','Salon - Lounge Chair %d'%(k+1),(p.x,p.y,ztop),col=col)
    face(root,(focus-p).xy.normalized()); drop(root,ztop-0.004)
for k,(dt,label) in enumerate(((-1.40,'Tea'),(1.40,'Wine'))):
    p=Vector((rc.x,rc.y,0))+out*1.05+tan*dt
    tb=L.place('side_table_01','Salon - Side Table %s'%label,(p.x,p.y,ztop),col=col); drop(tb,ztop-0.004)
    bpy.context.view_layer.update(); top=max(q.z for q in pts(tb))
    if label=='Tea':
        it=L.place('tea_set_01','Salon - Tea Service',(p.x,p.y,top),col=col); drop(it,top+0.001)
    else:
        w=L.place('wine_bottles_01','Salon - Wine',(p.x-tan.x*0.08,p.y-tan.y*0.08,top),col=col,include=['wine_bottle_01'] if False else None); drop(w,top+0.001)
        g=L.place('brass_goblets','Salon - Goblets',(p.x+tan.x*0.12,p.y+tan.y*0.12,top),col=col); drop(g,top+0.001)
for k,s in enumerate((-1,1)):
    p=Vector((rc.x,rc.y,0))+out*3.3+tan*s*2.9
    pl=L.place('pachira_aquatica_01','Salon - Palm %d'%(k+1),(p.x,p.y,MF),col=col); drop(pl,MF)
# centre: round marble table with flowers, a sofa behind it facing the view
p=Vector((rc.x,rc.y,0))-out*0.55
ct=L.place('coffee_table_round_01','Salon - Centre Table',(p.x,p.y,ztop),col=col); drop(ct,ztop-0.004)
bpy.context.view_layer.update(); top=max(q.z for q in pts(ct))
vs=L.place('brass_vase_01','Salon - Flowers Vase',(p.x,p.y,top),col=col); drop(vs,top+0.001)
bpy.context.view_layer.update(); vtop=max(q.z for q in pts(vs))
fl=L.place('anthurium_botany_01','Salon - Flowers',(p.x,p.y,vtop-0.12),col=col)
p=Vector((rc.x,rc.y,0))-out*2.35
sf=L.place('Sofa_01','Salon - Sofa',(p.x,p.y,ztop),col=col); face(sf,out.xy); drop(sf,ztop-0.004)
bpy.context.view_layer.update()
json.dump(R,open(ROOT+'recovery_review/arrival_salon.json','w'),indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('SALON OK removed',len(R['removed']),'rug r %.2f'%rr_)
