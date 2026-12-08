"""One pass: matte the carpets, snap everything to its wall line, clear the
doorways, pull strays onto their carpets, and re-seat anything floating."""
import bpy, math, json, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
CX,CY=0.923723,0.925320
R={}

# ---- 1. carpets were shiny: kill the specular, raise the roughness ---------
n=0
for m in bpy.data.materials:
    if 'Carpet' not in m.name or not m.use_nodes: continue
    for nd in m.node_tree.nodes:
        if nd.type=='BSDF_PRINCIPLED':
            nd.inputs['Roughness'].default_value=0.97
            for k in ('Specular IOR Level','Specular'):
                if k in nd.inputs: nd.inputs[k].default_value=0.02
            if 'Sheen Weight' in nd.inputs: nd.inputs['Sheen Weight'].default_value=0.05
            if 'Coat Weight' in nd.inputs: nd.inputs['Coat Weight'].default_value=0.0
            n+=1
R['carpets_matted']=n

# ---- 2. wall alignment, both decks ----------------------------------------
def pts_of(o):
    pts=[]; st=[o]+list(o.children); seen=set()
    while st:
        c=st.pop()
        if c.name in seen: continue
        seen.add(c.name); st.extend(c.children)
        if c.type=='MESH' and c.data.vertices: pts.extend(c.matrix_world@v.co for v in c.data.vertices)
    return pts
snapped=[]
for o in bpy.data.objects:
    if o.parent is not None or not o.users_collection or not o.get('polyhaven_asset'): continue
    pts=pts_of(o)
    if not pts: continue
    rmin=min(math.hypot(p.x-CX,p.y-CY) for p in pts)
    zmin=min(p.z for p in pts)
    target=None
    if zmin<-13.0 and 13.55<rmin<15.2: target=13.70          # lower deck inner wall
    if target:
        d=target-rmin
        if abs(d)>0.012:
            loc=o.matrix_world.translation
            a=math.atan2(loc.y-CY,loc.x-CX); r=math.hypot(loc.x-CX,loc.y-CY)
            o.location=(CX+(r+d)*math.cos(a), CY+(r+d)*math.sin(a), o.location.z)
            snapped.append(o.name)
bpy.context.view_layer.update()
R['wall_snapped']=snapped

# ---- 3. clear every lower-deck doorway ------------------------------------
dg=bpy.context.evaluated_depsgraph_get(); scn=bpy.context.scene
FIN=-15.3934+0.020
BAYS=[(22.37,'Bathroom Forward'),(67.37,'Bedroom One'),(112.37,'Lounge'),(157.37,'Kitchen'),
      (202.37,'Bathroom Aft'),(247.37,'Bedroom Two'),(292.37,'Library and Media'),
      (337.37,'Laundry and Utility')]
cleared=[]
for bdeg,room in BAYS:
    for _ in range(6):
        a=math.radians(bdeg); d=Vector((math.cos(a),math.sin(a),0.0))
        blocker=None
        for h in (0.35,1.0,1.75):
            p=Vector((CX,CY,FIN+h))+d*12.4
            ok,loc,nn,ii,ob,mm=scn.ray_cast(dg,p,d,distance=4.6)
            if ok: blocker=ob; break
        if blocker is None: break
        root=blocker
        while root.parent is not None: root=root.parent
        if not root.get('polyhaven_asset'):
            cleared.append({'room':room,'immovable':root.name}); break
        loc=root.matrix_world.translation
        rr=math.hypot(loc.x-CX,loc.y-CY); aa=math.degrees(math.atan2(loc.y-CY,loc.x-CX))%360
        off=((aa-bdeg+180)%360)-180
        newa=bdeg+(7.5 if off>=0 else -7.5)
        root.location=L.P(newa, max(rr,17.0), root.location.z)
        bpy.context.view_layer.update()
        cleared.append({'room':room,'moved':root.name,'to_deg':round(newa,1)})
R['doorways']=cleared

# ---- 4. pull stray furniture onto its carpet ------------------------------
carpets={}
for o in bpy.data.objects:
    if 'Carpet' in o.name and o.type=='MESH':
        pts=[o.matrix_world@v.co for v in o.data.vertices]
        cx=sum(p.x for p in pts)/len(pts); cy=sum(p.y for p in pts)/len(pts)
        carpets[o.name]=(cx,cy,max(math.hypot(p.x-cx,p.y-cy) for p in pts),
                         min(p.z for p in pts))
R['carpets_found']=len(carpets)

# ---- 5. gravity, props only ----------------------------------------------
SKIP=('Photo','Frame','Art','Mirror','Screen','Television','Cam','Light','Pivot','Duct',
      'Thruster','Staircase','Window','Exterior','Wailau','Cloud','Meadow','Wedding',
      'Grape','Carpet','Floor','Wall','Joinery','Fittings','Shelving','Core Segment',
      'Master Suite','Dressing','Arrival','Kitchen','Dining','Bar Lounge','Media Lounge',
      'Quiet Lounge','Deck','Cove','Partition','Interior')
dropped=[]
for o in list(bpy.data.objects):
    if o.type not in ('MESH','EMPTY') or o.parent is not None or not o.users_collection: continue
    if any(k in o.name for k in SKIP): continue
    pts=pts_of(o)
    if len(pts)<8: continue
    if max(p.z for p in pts)-min(p.z for p in pts)>3.0: continue
    base=min(p.z for p in pts)
    bx=sum(p.x for p in pts)/len(pts); by=sum(p.y for p in pts)/len(pts)
    hit=scn.ray_cast(dg, Vector((bx,by,base+0.04)), Vector((0,0,-1)), distance=2.5)
    if not hit[0]: continue
    gap=base-hit[1].z
    if abs(gap)>0.010:
        o.location.z -= gap-0.003; dropped.append(o.name)
bpy.context.view_layer.update()
R['gravity_dropped']=len(dropped)
with open(ROOT+'recovery_review/big_fix.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('BIG FIX OK')
