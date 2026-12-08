"""Remove the column-mounted television and report how each stair meets its deck."""
import bpy, math, json, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
CX,CY=0.923723,0.925320
R={}
# ---- remove the television that wrapped the column ------------------------
gone=[]
for nm in list(bpy.data.objects.keys()):
    if 'Enormous Television' in nm:
        o=bpy.data.objects[nm]
        me=o.data.name if o.data else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me:
            m=bpy.data.meshes.get(me)
            if m and m.users==0: bpy.data.meshes.remove(m)
        gone.append(nm)
R['removed']=gone

# ---- where does each stair start and finish, and is there a deck there? ----
DECKS={'lower deck':-15.3934,'main floor':-12.2289,'main ceiling':-9.06,'sun deck':18.049}
hull=bpy.data.objects['Airship - Complete Exterior']
co=[hull.matrix_world@v.co for v in hull.data.vertices]
bvh=BVHTree.FromPolygons(co,[list(p.vertices) for p in hull.data.polygons])
def floor_at(deg, r, z):
    a=math.radians(deg)
    o=Vector((CX+r*math.cos(a), CY+r*math.sin(a), z+0.35))
    hit=bvh.ray_cast(o, Vector((0,0,-1)), 0.8)
    return None if hit[0] is None else round(hit[0].z,3)
info=[]
for nm in ('Central Staircase - Curved Segment B','Central Staircase 02 - Curved Segment B',
           'Central Staircase - Curved Segment A','Central Staircase 02 - Curved Segment A',
           'Central Staircase - Main Spiral','Central Staircase 02 - Main Spiral'):
    o=bpy.data.objects.get(nm)
    if not o: continue
    pts=[o.matrix_world@v.co for v in o.data.vertices]
    zs=[p.z for p in pts]
    lo,hi=min(zs),max(zs)
    def bearing_at(target, tol=0.12):
        sel=[p for p in pts if abs(p.z-target)<tol]
        if not sel: return None
        bs=[math.degrees(math.atan2(p.y-CY,p.x-CX))%360 for p in sel]
        ref=bs[0]
        un=[ref+math.degrees(math.atan2(math.sin(math.radians(b-ref)),math.cos(math.radians(b-ref)))) for b in bs]
        rr=[math.hypot(p.x-CX,p.y-CY) for p in sel]
        return {'deg':round(((min(un)+max(un))/2)%360,1),'r':[round(min(rr),2),round(max(rr),2)]}
    ends={}
    for dname,dz in DECKS.items():
        if lo-0.35 <= dz <= hi+0.35:
            b=bearing_at(dz, 0.30)
            if b:
                b['floor_below']=floor_at(b['deg'], (b['r'][0]+b['r'][1])/2, dz)
                b['deck_z']=dz
                ends[dname]=b
    info.append({'stair':nm,'z':[round(lo,2),round(hi,2)],'meets':ends})
R['stairs']=info
with open(ROOT+'recovery_review/stair_landings.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('TV REMOVED', gone)
