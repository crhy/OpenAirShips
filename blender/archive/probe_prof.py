import sys, math, bpy
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0,ROOT)
exec(open(ROOT+'build_bar_lower.py').read().split("TOPZ=Z+1.06")[0].replace(
    "bpy.ops.wm.save_as_mainfile","pass#"))
TOPZ=Z+1.06
p=profile(TOPZ); n=normals(p)
print("N=",len(p))
for i,(q,m2) in enumerate(zip(p,n)):
    r=math.hypot(q.x-CX,q.y-CY); b=math.degrees(math.atan2(q.y-CY,q.x-CX))%360
    o=q+m2*2.45
    ro=math.hypot(o.x-CX,o.y-CY); bo=math.degrees(math.atan2(o.y-CY,o.x-CX))%360
    print("%3d  r=%6.2f b=%7.2f   n=(%5.2f,%5.2f)  off-> r=%6.2f b=%7.2f"%(i,r,b,m2.x,m2.y,ro,bo))
