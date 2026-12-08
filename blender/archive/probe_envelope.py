import bpy, math
from mathutils import Vector
CX,CY=0.923723,0.925320
def rr(v): return math.hypot(v.x-CX,v.y-CY)
dg=bpy.context.evaluated_depsgraph_get(); scn=bpy.context.scene
print('ENV objects above z -9.3:')
for o in bpy.data.objects:
    if o.type!='MESH' or not o.users_collection: continue
    cs=[c.name for c in o.users_collection]
    if any(c.startswith(('_Asset','PH Template')) for c in cs): continue
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]; z0=min(p.z for p in bb); z1=max(p.z for p in bb)
    if z1>-8.8 and (z1-z0)>0.5 and o.name!='Airship - Complete Exterior':
        print('ENV  %-46s z %.2f..%.2f  r %.2f..%.2f  %s'%(o.name[:46],z0,z1,min(map(rr,bb)),max(map(rr,bb)),cs[0][:24]))
# per height: first hit outward from r=0.3 (column inner/outer walls), hull inner surface
for z in (-9.0,-6,-3,0,3,6,9,12,15,17.5):
    hits=[]
    for a in (22.5,):
        d=Vector((math.cos(math.radians(a)),math.sin(math.radians(a)),0)); o=Vector((CX,CY,z))+d*0.3
        for _ in range(8):
            h,l,n,i,ob,mw=scn.ray_cast(dg,o,d,distance=60)
            if not h: break
            hits.append((round(rr(l),2),ob.name[:18])); o=l+d*0.003
    print('ENV z %5.1f'%z,hits)
for n in ('Central Staircase - Main Spiral','Central Staircase 02 - Main Spiral'):
    o=bpy.data.objects.get(n); V=[o.matrix_world@v.co for v in o.data.vertices]
    for z0 in (-9,-3,3,9,15):
        band=[v for v in V if z0-1.5<v.z<z0+1.5]
        if band: print('ENV %s z~%d r %.2f..%.2f'%(n[-14:],z0,min(map(rr,band)),max(map(rr,band))))
    print('ENV',n,'z %.2f..%.2f'%(min(v.z for v in V),max(v.z for v in V)))
