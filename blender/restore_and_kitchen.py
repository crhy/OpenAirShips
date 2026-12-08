"""Restore the stair meshes, then fix the upstairs kitchen: fridge against the
run, no window-blocking splashback, a dishwasher, and no z-fighting on the sink.
Finally settle every loose prop onto whatever it stands on."""
import bpy, bmesh, math, json, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
import openplan_lib as O
CX,CY=0.923723,0.925320
Z=O.FIN
R={}

# ---------------------------------------------------------- 1. restore stairs
SRC=ROOT+'AirShip - Metric Scale.blend'
WANT=['Central Staircase - Curved Segment B Mesh','Central Staircase - Main Spiral Mesh']
R['before']={n:len(bpy.data.objects[n].data.polygons)
             for n in ('Central Staircase - Curved Segment B','Central Staircase - Main Spiral')
             if bpy.data.objects.get(n)}
with bpy.data.libraries.load(SRC, link=False) as (src, dst):
    dst.meshes=[m for m in src.meshes if m in WANT]
def newest(base):
    c=[m for m in bpy.data.meshes if m.name==base or m.name.startswith(base+'.')]
    return sorted(c, key=lambda m: m.name)[-1] if c else None
for obj_name, base in (('Central Staircase - Curved Segment B','Central Staircase - Curved Segment B Mesh'),
                       ('Central Staircase 02 - Curved Segment B','Central Staircase - Curved Segment B Mesh'),
                       ('Central Staircase - Main Spiral','Central Staircase - Main Spiral Mesh'),
                       ('Central Staircase 02 - Main Spiral','Central Staircase - Main Spiral Mesh')):
    o=bpy.data.objects.get(obj_name); m=newest(base)
    if o and m: o.data=m
bpy.context.view_layer.update()
R['after']={n:len(bpy.data.objects[n].data.polygons)
            for n in ('Central Staircase - Curved Segment B','Central Staircase - Main Spiral')
            if bpy.data.objects.get(n)}

# ---------------------------------------------------------- 2. upstairs kitchen
kit=bpy.data.objects.get('Kitchen')
if kit:
    mats=[m.name if m else '' for m in kit.data.materials]
    splash=[i for i,n in enumerate(mats) if 'Splashback' in n]
    steel=[i for i,n in enumerate(mats) if n=='OP - Brushed Stainless Steel']
    bm=bmesh.new(); bm.from_mesh(kit.data); bm.faces.ensure_lookup_table()
    mw=kit.matrix_world; mi=mw.inverted()
    # (a) drop the splashback that stood across the window
    doomed=[f for f in bm.faces if f.material_index in splash]
    R['splashback_faces_removed']=len(doomed)
    if doomed: bmesh.ops.delete(bm, geom=doomed, context='FACES')
    bm.faces.ensure_lookup_table()
    # (b) sink: its rim sat exactly on the worktop plane, so nudge it down 4 mm
    SINK=L.P(156.2, 24.9, Z+0.92)
    moved=set()
    for f in bm.faces:
        if f.material_index not in steel: continue
        c=mw@f.calc_center_median()
        if Vector((c.x-SINK[0], c.y-SINK[1],0)).length < 0.75 and abs(c.z-(Z+0.92))<0.02:
            moved.update(f.verts)
    for v in moved:
        w=mw@v.co; w.z-=0.004; v.co=mi@w
    R['sink_verts_nudged']=len(moved)
    # (c) fridge: slide it along to butt against the run
    FR_OLD=L.P(150.8, 27.3, Z); FR_NEW=L.P(152.4, 27.5, Z)
    sel=set()
    for f in bm.faces:
        c=mw@f.calc_center_median()
        if Vector((c.x-FR_OLD[0], c.y-FR_OLD[1],0)).length < 0.95 and Z-0.05<c.z<Z+2.05:
            sel.update(f.verts)
    d=Vector((FR_NEW[0]-FR_OLD[0], FR_NEW[1]-FR_OLD[1], 0.0))
    for v in sel:
        w=mw@v.co; w+=d; v.co=mi@w
    R['fridge_verts_moved']=len(sel)
    bm.to_mesh(kit.data); bm.free(); kit.data.update()
    # (d) a dishwasher beside the sink, under the run
    dw=L.Mesh('Kitchen - Dishwasher')
    steel_mat=bpy.data.materials.get('OP - Brushed Stainless Steel')
    dark=bpy.data.materials.get('OP - Dark Stainless') or steel_mat
    a=158.6
    p=L.P(a, 27.62, Z)
    yaw=math.radians(a)
    dw.box((0.60,0.04,0.80), (p[0],p[1],Z+0.44), steel_mat, yaw=yaw, bevel=0.01)
    hp=L.P(a, 27.58, Z)
    dw.box((0.52,0.03,0.035), (hp[0],hp[1],Z+0.80), dark, yaw=yaw, bevel=0.008)
    cp=L.P(a, 27.57, Z)
    dw.box((0.16,0.02,0.02), (cp[0],cp[1],Z+0.86), dark, yaw=yaw)
    col=kit.users_collection[0] if kit.users_collection else bpy.context.scene.collection
    dw.build(col, smooth_angle=40)
    R['dishwasher']=True

# ---------------------------------------------------------- 3. settle all props
dg=bpy.context.evaluated_depsgraph_get(); scn=bpy.context.scene
KEYS=('Plant','Herb','Bowl','Cake','Books','Book','Vase','Tea','Clock','Photo','Frame',
      'Shelves','Goblet','Bottle','Glasses','Shaker','Fruit','Console','Gamepad','Chess',
      'Pillows','Calathea','Lamp','Stool','Set')
settled=[]
for o in list(bpy.data.objects):
    if o.parent is not None or not o.users_collection: continue
    if not any(k in o.name for k in KEYS): continue
    pts=[]; st=[o]+list(o.children); seen=set()
    while st:
        c=st.pop()
        if c.name in seen: continue
        seen.add(c.name); st.extend(c.children)
        if c.type=='MESH' and c.data.vertices: pts.extend(c.matrix_world@v.co for v in c.data.vertices)
    if not pts: continue
    base=min(p.z for p in pts)
    bx=sum(p.x for p in pts)/len(pts); by=sum(p.y for p in pts)/len(pts)
    hit=scn.ray_cast(dg, Vector((bx,by,base+0.05)), Vector((0,0,-1)), distance=1.4)
    if not hit[0]: continue
    gap=base-hit[1].z
    if abs(gap)>0.012:
        o.location.z -= gap-0.003
        settled.append({'obj':o.name,'gap':round(gap,3)})
bpy.context.view_layer.update()
R['props_settled']=len(settled); R['settled_sample']=settled[:14]
with open(ROOT+'recovery_review/restore_kitchen.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('RESTORE+KITCHEN OK')
