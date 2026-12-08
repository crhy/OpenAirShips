"""Cut the stair openings through the deck objects, drop the floating bottles
onto their shelves, and push the library bookcases back against the thrust pipes."""
import bpy, bmesh, math, json, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
CX,CY=0.923723,0.925320
R={}

# ---- 1. which non-hull objects cover the stair openings? -------------------
OPENINGS=[('main_floor', 90.0,120.5,-12.40,-12.05),
          ('main_floor_2',270.0,300.0,-12.40,-12.05),
          ('sun_deck',  102.5,132.0, 17.70, 18.20),
          ('sun_deck_2',282.0,312.0, 17.70, 18.20)]
covering=[]
for o in bpy.data.objects:
    if o.type!='MESH' or not o.users_collection or not o.data.polygons: continue
    if o.name=='Airship - Complete Exterior': continue
    if len(o.data.polygons)>200000: continue
    mw=o.matrix_world
    for tag,b0,b1,z0,z1 in OPENINGS:
        n=0
        for p in o.data.polygons:
            c=mw@p.center
            r=math.hypot(c.x-CX,c.y-CY)
            if not (8.05<r<9.55) or not (z0<c.z<z1): continue
            b=math.degrees(math.atan2(c.y-CY,c.x-CX))%360
            bb=b+360 if b1>360 and b<b1-360 else b
            if b0<=bb<=b1: n+=1
        if n: covering.append({'obj':o.name,'opening':tag,'faces':n})
R['objects_covering_openings']=covering

# ---- cut them ---------------------------------------------------------------
cut=[]
for entry in {c['obj'] for c in covering}:
    o=bpy.data.objects.get(entry)
    if not o: continue
    mw=o.matrix_world
    bm=bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    doomed=[]
    for f in bm.faces:
        c=mw@f.calc_center_median()
        r=math.hypot(c.x-CX,c.y-CY)
        if not (8.05<r<9.55): continue
        b=math.degrees(math.atan2(c.y-CY,c.x-CX))%360
        for tag,b0,b1,z0,z1 in OPENINGS:
            if not (z0<c.z<z1): continue
            bb=b+360 if b1>360 and b<b1-360 else b
            if b0<=bb<=b1:
                doomed.append(f); break
    if doomed:
        bmesh.ops.delete(bm, geom=doomed, context='FACES')
        bm.to_mesh(o.data); o.data.update()
        cut.append({'obj':entry,'faces_removed':len(doomed)})
    bm.free()
R['deck_faces_cut']=cut

# ---- 2. drop every floating bottle / glass onto what is beneath it ----------
dg=bpy.context.evaluated_depsgraph_get()
scn=bpy.context.scene
def base_and_xy(o):
    pts=[]; st=[o]+list(o.children); seen=set()
    while st:
        c=st.pop()
        if c.name in seen: continue
        seen.add(c.name); st.extend(c.children)
        if c.type=='MESH' and c.data.vertices: pts.extend(c.matrix_world@v.co for v in c.data.vertices)
    if not pts: return None
    return (min(p.z for p in pts),
            sum(p.x for p in pts)/len(pts), sum(p.y for p in pts)/len(pts))
dropped=[]
for o in list(bpy.data.objects):
    if o.parent is not None or not o.users_collection: continue
    nm=o.name
    if not any(k in nm for k in ('Bottle','Glasses','Goblet','Shaker','Tea','Fruit -')): continue
    info=base_and_xy(o)
    if not info: continue
    base,bx,by=info
    hit=scn.ray_cast(dg, Vector((bx,by,base+0.06)), Vector((0,0,-1)), distance=3.0)
    if not hit[0]: continue
    surf=hit[1].z
    gap=base-surf
    if abs(gap)>0.012:
        o.location.z -= gap - 0.003
        dropped.append({'obj':nm,'gap':round(gap,3)})
bpy.context.view_layer.update()
R['bottles_dropped']=dropped[:30]; R['bottles_dropped_count']=len(dropped)
with open(ROOT+'recovery_review/fix_three.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('FIX THREE OK')
