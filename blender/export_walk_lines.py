import bpy, math, json
CX,CY=0.923723,0.925320
out={}
for k,names in ((1,['Central Staircase - Curved Segment B','Central Staircase - Curved Segment A','Central Staircase - Main Spiral']),
                (2,['Central Staircase 02 - Curved Segment B','Central Staircase 02 - Curved Segment A','Central Staircase 02 - Main Spiral'])):
    tp=[]
    for n in names:
        o=bpy.data.objects[n]; mw=o.matrix_world; mats=[s.material.name if s.material else '' for s in o.material_slots]
        for p in o.data.polygons:
            if 'Tread' in mats[p.material_index] and (mw.to_3x3()@p.normal).z>0.9:
                c=mw@p.center; tp.append((math.degrees(math.atan2(c.y-CY,c.x-CX)),c.z))
    tp.sort(key=lambda t:t[1]); un=[];prev=None
    for a,z in tp:
        if prev is not None:
            while a-prev>180: a-=360
            while a-prev<-180: a+=360
        un.append((a,z)); prev=a
    bins={}
    for a,z in un: b=round(a); bins[b]=max(bins.get(b,-1e9),z)
    seq=sorted(bins.items())
    if seq[-1][1]<seq[0][1]: seq=seq[::-1]
    step=1 if seq[-1][0]>seq[0][0] else -1
    # extend 20 deg past the top onto the deck at deck height
    ext=[(seq[-1][0]+step*d, 18.03) for d in range(2,22,2)]
    lines=[]
    for lane in (8.65,8.9,9.15):
        pts=[(round(CX+lane*math.cos(math.radians(a)),3),round(CY+lane*math.sin(math.radians(a)),3),round(z,3)) for a,z in seq+ext]
        lines.append(pts)
    out['helix%d'%k]=lines
json.dump(out,open('/media/rhy/data/OpenAirShipsUE/Scripts/walk_lines.json','w'))
print('LINES',{k:len(v[0]) for k,v in out.items()})
