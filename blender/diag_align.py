import bpy, math, json, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
CX,CY=0.923723,0.925320
OUT={}

# --- what stands in front of the theatre screen? ---------------------------
C=292.5; FIN=-15.3934+0.020
scn=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get()
block=[]
for da in (-9,-6,-3,0,3,6,9):
    for h in (0.45,0.95,1.55,2.30):
        a=math.radians(C+da)
        o=Vector((CX,CY,FIN+h))+Vector((math.cos(a),math.sin(a),0))*17.5
        d=Vector((math.cos(a),math.sin(a),0))
        p=o.copy()
        for _ in range(5):
            ok,loc,n_,i_,ob,m_=scn.ray_cast(dg,p,d,distance=7.4)
            if not ok: break
            r=math.hypot(loc.x-CX,loc.y-CY)
            if 'Giant Television' in ob.name: break
            block.append({'deg':round(C+da,1),'h':h,'obj':ob.name,'r':round(r,2)})
            p=loc+d*0.01
OUT['screen_blockers']=sorted({(b['obj']) for b in block})
OUT['screen_blocker_detail']=block[:20]

# --- fridge orientation on the main floor -----------------------------------
fr=[]
for nm in ['Kitchen','Lower Deck - Kitchen Joinery']:
    o=bpy.data.objects.get(nm)
    if not o: continue
    for i,mat in enumerate(o.data.materials or []):
        pass
    # find the steel faces that form the fridge and report their radial normal
    steel_idx=[i for i,m in enumerate(o.data.materials) if m and ('Stainless' in m.name or 'Steel' in m.name)]
    pts=[]
    for p in o.data.polygons:
        if p.material_index in steel_idx:
            c=o.matrix_world@p.center
            n=(o.matrix_world.to_3x3()@p.normal).normalized()
            r=math.hypot(c.x-CX,c.y-CY)
            rad=Vector((c.x-CX,c.y-CY,0)).normalized()
            pts.append({'r':round(r,2),'z':round(c.z,2),'n_dot_radial':round(n.dot(rad),2)})
    if pts:
        inward=sum(1 for p in pts if p['n_dot_radial']<-0.5)
        outward=sum(1 for p in pts if p['n_dot_radial']>0.5)
        fr.append({'obj':nm,'steel_faces':len(pts),'facing_core':inward,'facing_glass':outward})
OUT['fridge_faces']=fr

# --- main floor flooring materials still in use ------------------------------
floors=[]
for o in bpy.data.objects:
    if o.type!='MESH' or not o.users_collection or not o.data.materials: continue
    pts=[o.matrix_world@v.co for v in o.data.vertices[:400]]
    if not pts: continue
    zs=[p.z for p in pts]
    if not (-12.40 < min(zs) < -12.05): continue
    for m in o.data.materials:
        if m and any(k in m.name for k in ('Oak','Plank','Parquet','Terrazzo','Rug','Persian','Marble')):
            floors.append({'obj':o.name,'mat':m.name})
OUT['main_floor_surfaces']=floors[:40]

# --- bar alignment -----------------------------------------------------------
bar={}
for nm in ['Bar Lounge','Bar - Back Bar Shelving']:
    o=bpy.data.objects.get(nm)
    if not o: continue
    pts=[o.matrix_world@v.co for v in o.data.vertices]
    bs=[math.degrees(math.atan2(p.y-CY,p.x-CX))%360 for p in pts]
    rs=[math.hypot(p.x-CX,p.y-CY) for p in pts]
    bar[nm]={'bearing':[round(min(bs),1),round(max(bs),1)],'r':[round(min(rs),2),round(max(rs),2)]}
OUT['bar']=bar
with open(ROOT+'recovery_review/align_diag.json','w') as f: json.dump(OUT,f,indent=1)
print('ALIGN DIAG OK')
