import bpy, math, json, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
CX,CY=0.923723,0.925320
OUT={}

# --- fridge: where are the handles relative to the body? --------------------
kit=bpy.data.objects.get('Kitchen')
if kit:
    mats=[m.name if m else '' for m in kit.data.materials]
    dark=[i for i,n in enumerate(mats) if 'Dark Stainless' in n]
    steel=[i for i,n in enumerate(mats) if n=='OP - Brushed Stainless Steel']
    def bucket(idxs, lo, hi):
        pts=[]
        for p in kit.data.polygons:
            if p.material_index in idxs:
                c=kit.matrix_world@p.center
                r=math.hypot(c.x-CX,c.y-CY)
                b=math.degrees(math.atan2(c.y-CY,c.x-CX))%360
                if lo<b<hi: pts.append((r,b,c.z))
        return pts
    h=bucket(dark, 145.0, 157.0)     # fridge is near bearing 150.8
    s=bucket(steel, 145.0, 157.0)
    if h and s:
        OUT['fridge']={'handle_r_mean':round(sum(p[0] for p in h)/len(h),3),
                       'body_r_mean':round(sum(p[0] for p in s)/len(s),3),
                       'handle_faces':len(h),'body_faces':len(s)}
        OUT['fridge']['handles_on_room_side'] = OUT['fridge']['handle_r_mean'] < OUT['fridge']['body_r_mean']

# --- everything standing in front of the theatre screen ---------------------
C=292.5; FIN=-15.3934+0.020
front=[]
for o in bpy.data.objects:
    if o.type!='MESH' or not o.users_collection or not o.data.vertices: continue
    if len(o.data.vertices)>60000: continue
    pts=[o.matrix_world@v.co for v in o.data.vertices]
    rs=[math.hypot(p.x-CX,p.y-CY) for p in pts]
    if max(rs)<22.3: continue
    bs=[math.degrees(math.atan2(p.y-CY,p.x-CX))%360 for p in pts]
    if not any(279.0<b<306.0 for b in bs): continue
    zs=[p.z for p in pts]
    if max(zs)<FIN+0.28: continue
    inside=[(r,z) for r,b,z in zip(rs,bs,zs) if 22.3<r<24.35 and 279.0<b<306.0 and z>FIN+0.28]
    if inside:
        front.append({'obj':o.name,'n':len(inside),
                      'r':[round(min(x[0] for x in inside),2),round(max(x[0] for x in inside),2)],
                      'z':[round(min(x[1] for x in inside),2),round(max(x[1] for x in inside),2)]})
front.sort(key=lambda d:-d['n'])
OUT['in_front_of_screen']=front[:15]
with open(ROOT+'recovery_review/fridge_screen.json','w') as f: json.dump(OUT,f,indent=1)
print('DIAG OK')
