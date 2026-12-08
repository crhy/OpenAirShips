"""Issue #24: 'Kitchen needs work.' Lower kitchen: the unsupported bar floating ~1.1 m above the worktop
(part of the counter-run mesh) is removed; the kitchen is dressed so it reads as a lived-in kitchen:
kettle, cutting board + knife block (Sketchfab CC-BY), enamel pot on the hob, wooden bowl with bananas
and apples on island 1, salt & pepper shakers (Sketchfab Standard licence) on island 2. Poly Haven props
CC0. Re-runnable."""
import bpy, bmesh, math, sys
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320
col=bpy.data.collections['Kitchen']
def P(a,r,z=0): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
for o in [o for o in bpy.data.objects if o.parent is None and o.name.startswith('Kitchen - Prop ')]: G.remove_tree(o.name)
run=bpy.data.objects['Lower Kitchen - Counter Run']; mw=run.matrix_world
mats=[s.material.name if s.material else '' for s in run.material_slots]
top_idx={i for i,m in enumerate(mats) if 'Worktop' in m}
WT=max((mw@run.data.vertices[v].co).z for p in run.data.polygons if p.material_index in top_idx for v in p.vertices)
# remove floating parts well above the worktop
bm=bmesh.new(); bm.from_mesh(run.data); seen=set(); dead=[]
for f0 in bm.faces:
    if f0.index in seen: continue
    q=[f0]; seen.add(f0.index); fs=[]
    while q:
        f=q.pop(); fs.append(f)
        for e in f.edges:
            for g in e.link_faces:
                if g.index not in seen: seen.add(g.index); q.append(g)
    if min((mw@v.co).z for f in fs for v in f.verts)>WT+0.30: dead+=fs
bmesh.ops.delete(bm,geom=dead,context='FACES'); bm.to_mesh(run.data); bm.free(); run.data.update()
hob=[mw@p.center for p in run.data.polygons if 'Hob' in mats[p.material_index]]
hob_c=sum(hob,Vector())/len(hob) if hob else None
bpy.context.view_layer.update()
def put(model,name,a,r,z,yaw_deg=0.0,scale=1.0,include=None):
    p=P(a,r)
    o=L.place(model,'Kitchen - Prop '+name,(p.x,p.y,z),col=col,include=include)
    if scale!=1.0: o.scale=(scale,scale,scale)
    o.rotation_euler.z=math.radians(a+yaw_deg)
    bpy.context.view_layer.update()
    V=pts(o); c=sum(V,Vector())/len(V)
    o.location+=Vector((p.x-c.x,p.y-c.y,z-min(v.z for v in V)+0.001))
    return o
def put_glb(path,name,credit,a,r,z,height,yaw_deg=0.0):
    root,ext=G.import_parts(ROOT+'assets/sketchfab/incoming/'+path,None,'Kitchen - Prop '+name,col,credit)
    s=height/ext.z; p=P(a,r)
    root.matrix_world=Matrix.Translation((p.x,p.y,z+0.001))@Matrix.Rotation(math.radians(a+yaw_deg),4,'Z')@Matrix.Scale(s,4)
    return root
RM=25.35                                          # mid-depth of the counter run
put('vintage_electric_kettle','Kettle',146.2,RM,WT,yaw_deg=90)
put('wooden_cutting_board','Cutting Board',163.0,RM,WT,yaw_deg=90)
put('wooden_spoon','Spoon',163.0,RM-0.05,WT+0.02,yaw_deg=60)
put_glb('kitchen_knives_block.glb','Knife Block','Kitchen Knives Block by Will Adams (Sketchfab), CC-BY-4.0',165.3,RM+0.15,WT,0.30,90)
if hob_c:
    ha=math.degrees(math.atan2(hob_c.y-CY,hob_c.x-CX))%360; hr=math.hypot(hob_c.x-CX,hob_c.y-CY)
    put('pot_enamel_01','Enamel Pot',ha,hr,hob_c.z)
# islands
isl1=bpy.data.objects['Lower Kitchen - Island 1']; IT=max(v.z for v in pts(isl1))
put('wooden_bowl_01','Fruit Bowl',152.8,23.23,IT)
bowl=bpy.data.objects['Kitchen - Prop Fruit Bowl']; BT=min(v.z for v in pts(bowl))+0.03
put('bananas','Bananas',152.8,23.23,BT,yaw_deg=30)
put('food_apple_01','Apple',152.5,23.20,BT+0.05)
put('food_apple_01','Apple 2',153.1,23.28,BT+0.04)
isl2=bpy.data.objects['Lower Kitchen - Island 2']; IT2=max(v.z for v in pts(isl2))
# (salt & pepper shakers removed at rhY's request)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('KITCHEN floating parts removed',len(dead),'worktop %.3f'%WT,'hob',bool(hob_c))
