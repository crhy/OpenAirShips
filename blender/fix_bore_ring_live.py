import bpy, math, json
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
COLUMN_OUTER=8.09
CLEAR=8.12
o=bpy.data.objects['Core Cove - Ceiling Reveal']
m=o.matrix_world; mi=m.inverted()
pts=[m@v.co for v in o.data.vertices]
rs=[math.hypot(p.x-CX,p.y-CY) for p in pts]
R={'before':{'r':[round(min(rs),3),round(max(rs),3)],
             'z':[round(min(p.z for p in pts),3),round(max(p.z for p in pts),3)],
             'verts':len(pts),'below_clear':sum(1 for r in rs if r<CLEAR)}}
moved=0
for v in o.data.vertices:
    p=m@v.co
    r=math.hypot(p.x-CX,p.y-CY)
    if r<CLEAR and r>1e-6:
        s=CLEAR/r
        p.x=CX+(p.x-CX)*s; p.y=CY+(p.y-CY)*s
        v.co=mi@p; moved+=1
o.data.update()
pts=[m@v.co for v in o.data.vertices]
rs=[math.hypot(p.x-CX,p.y-CY) for p in pts]
R['after']={'r':[round(min(rs),3),round(max(rs),3)],'moved':moved}

# re-check the whole bore for any remaining intrusion above the impeller deck
worst=[]
for ob in bpy.data.objects:
    if ob.type!='MESH' or not ob.data.vertices: continue
    if not ob.users_collection: continue
    mm=ob.matrix_world
    bad=0; rmin=1e9
    for v in ob.data.vertices:
        p=mm@v.co
        if p.z<-21.0 or p.z>19.5: continue
        r=math.hypot(p.x-CX,p.y-CY)
        if r<7.963-0.002:
            bad+=1; rmin=min(rmin,r)
    if bad: worst.append({'object':ob.name,'verts_inside_bore':bad,'r_min':round(rmin,3)})
R['remaining_bore_intrusions']=sorted(worst,key=lambda d:-d['verts_inside_bore'])
with open(ROOT+'recovery_review/bore_fix.json','w') as f: json.dump(R,f,indent=1)
print('BORE FIX OK')
