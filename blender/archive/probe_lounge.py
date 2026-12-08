import bpy, math
CX,CY=0.923723,0.925320
for cn in ('Lounge','Library and Media','Kitchen','Bedroom One','Bedroom Two','Bathroom Forward','Bathroom Aft','Laundry and Utility'):
    c=bpy.data.collections.get(cn)
    if not c: continue
    bs=[]
    for o in c.objects:
        if o.parent: continue
        x,y,z=o.matrix_world.translation
        b=math.degrees(math.atan2(y-CY,x-CX))%360.0
        r=math.hypot(x-CX,y-CY)
        bs.append((b,r,z))
    if not bs: continue
    # circular mean
    sx=sum(math.cos(math.radians(b)) for b,_,_ in bs); sy=sum(math.sin(math.radians(b)) for b,_,_ in bs)
    print("%-24s n=%3d  meanBearing=%6.1f  rRange=%.1f..%.1f  zMean=%.2f"%(
        cn,len(bs),math.degrees(math.atan2(sy,sx))%360.0,
        min(r for _,r,_ in bs),max(r for _,r,_ in bs),sum(z for _,_,z in bs)/len(bs)))
