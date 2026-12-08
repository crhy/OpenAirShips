import bpy, math, json
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
OUT={}
ZONES=['01 - Master Suite','02 - Dressing and Vanity','03 - Arrival','04 - Kitchen',
       '05 - Dining','06 - Bar Lounge','07 - Media Lounge','08 - Quiet Lounge']
for z in ZONES:
    col=None
    for c in bpy.data.collections:
        if c.name==z or c.name.endswith(z.split(' - ')[-1]): col=c; break
    if not col: OUT[z]='missing'; continue
    items=[]
    def g(c):
        for o in c.objects:
            if o.parent: continue
            pts=[]
            st=[o]+list(o.children); seen=set()
            while st:
                q=st.pop()
                if q.name in seen: continue
                seen.add(q.name); st.extend(q.children)
                if q.type=='MESH' and q.data.vertices: pts.extend(q.matrix_world@v.co for v in q.data.vertices)
            if not pts: continue
            rs=[math.hypot(p.x-CX,p.y-CY) for p in pts]
            bs=[math.degrees(math.atan2(p.y-CY,p.x-CX))%360 for p in pts]
            items.append({'n':o.name,'r':[round(min(rs),1),round(max(rs),1)],
                          'b':[round(min(bs),1),round(max(bs),1)],
                          'h':round(max(p.z for p in pts)-min(p.z for p in pts),2)})
        for ch in c.children: g(ch)
    g(col)
    OUT[z]=items
with open(ROOT+'recovery_review/mainfloor.json','w') as f: json.dump(OUT,f,indent=1)
print('MF OK')
