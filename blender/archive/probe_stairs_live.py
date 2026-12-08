import bpy, bmesh, math, json
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
OUT={}

# --- every object that looks like stair / railing geometry -------------------
objs=[]
for o in bpy.data.objects:
    if o.type!='MESH' or not o.data.vertices: continue
    nm=o.name.lower()
    if 'stair' in nm or 'banister' in nm or 'railing' in nm or 'spiral' in nm or 'helix' in nm:
        pts=[o.matrix_world@v.co for v in o.data.vertices]
        rs=[math.hypot(p.x-CX,p.y-CY) for p in pts]
        bs=[math.degrees(math.atan2(p.y-CY,p.x-CX))%360 for p in pts]
        objs.append({'name':o.name,'verts':len(pts),
            'z':[round(min(p.z for p in pts),3),round(max(p.z for p in pts),3)],
            'r':[round(min(rs),2),round(max(rs),2)],
            'bearing_spread':[round(min(bs),1),round(max(bs),1)],
            'collections':[c.name for c in o.users_collection],
            'parent':o.parent.name if o.parent else None,
            'mesh_users':o.data.users,
            'mats':[m.name for m in o.data.materials if m]})
OUT['stair_objects']=sorted(objs,key=lambda d:d['z'][0])

# --- vertical reveal faces in the core annulus = the stair openings ----------
h=bpy.data.objects['Airship - Complete Exterior']
mw=h.matrix_world
bm=bmesh.new(); bm.from_mesh(h.data)
bm.faces.ensure_lookup_table()
rev=[]
for f in bm.faces:
    n=(mw.to_3x3()@f.normal).normalized()
    if abs(n.z)>0.20: continue
    c=mw@f.calc_center_median()
    r=math.hypot(c.x-CX,c.y-CY)
    if not (8.0<r<14.6): continue
    if not (-16.2<c.z<19.2): continue
    rev.append((f.index,round(r,2),
                round(math.degrees(math.atan2(c.y-CY,c.x-CX))%360,2),
                round(c.z,3)))
OUT['reveal_face_count']=len(rev)

# group reveal faces by z band to see which slabs are pierced
from collections import defaultdict
band=defaultdict(lambda:[0,1e9,-1e9,[]])
for fi,r,b,z in rev:
    k=round(z*2)/2
    e=band[k]; e[0]+=1; e[1]=min(e[1],r); e[2]=max(e[2],r); e[3].append(b)
OUT['reveal_by_z']={str(k):{'faces':v[0],'r':[v[1],v[2]],
                            'bearing_min':round(min(v[3]),1),'bearing_max':round(max(v[3]),1)}
                    for k,v in sorted(band.items()) if v[0]>8}
bm.free()
with open(ROOT+'recovery_review/stair_probe.json','w') as f: json.dump(OUT,f,indent=1)
print('STAIR PROBE OK')
