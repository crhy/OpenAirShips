"""Stairwell openings for both lower->main spiral stairs: every tread with less than 2.10 m of
headroom gets a clean sector opening through the between-decks slabs (hull deck plate and the
main floor marble deck), sliced along the stair outline, with the opening lined."""
import bpy, bmesh, math, sys, json
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT); import interior_lib as L
CX,CY=0.923723,0.925320
def ang(v): return math.degrees(math.atan2(v.y-CY,v.x-CX))%360
def rr(v): return math.hypot(v.x-CX,v.y-CY)
SLAB_TOP,SLAB_BOT=-12.195,-12.37
R0,R1=8.12,9.60
R={}
sectors=[]
for n in ('Central Staircase - Curved Segment B','Central Staircase 02 - Curved Segment B'):
    o=bpy.data.objects[n]; W=[o.matrix_world@v.co for v in o.data.vertices]
    need=[ang(w) for w in W if SLAB_BOT-2.10<w.z<SLAB_TOP+0.05 and R0<rr(w)<R1+0.1]
    ref=need[0]; un=[ref+((a-ref+180)%360-180) for a in need]
    sectors.append((min(un)-1.5,max(un)+1.5))
R['sectors']=[(round(a,1),round(b,1)) for a,b in sectors]
def in_sector(p):
    r=rr(p)
    if not (R0<r<R1): return False
    a=ang(p)
    for a0,a1 in sectors:
        if 0<=(a-a0)%360<=(a1-a0): return True
    return False
def cut(obj):
    ew=obj.matrix_world; inv=ew.inverted(); R3=ew.to_3x3()
    bm=bmesh.new(); bm.from_mesh(obj.data)
    def band():
        return [f for f in bm.faces if SLAB_BOT<=(ew@f.calc_center_median()).z<=SLAB_TOP]
    planes=[]
    for a0,a1 in sectors:
        for a in (a0,a1):
            t=Vector((-math.sin(math.radians(a)),math.cos(math.radians(a)),0))
            planes.append((Vector((CX,CY,0)),t))
        n=max(4,int((a1-a0)/3))
        for rad_ in (R0,R1):
            for k in range(n+1):
                a=math.radians(a0+(a1-a0)*k/n); d=Vector((math.cos(a),math.sin(a),0))
                planes.append((Vector((CX,CY,0))+d*rad_*math.cos(math.radians((a1-a0)/n/2)),d))
    for co,no in planes:
        fs=band()
        if not fs: break
        geom=list({e for f in fs for e in f.edges})+fs+list({v for f in fs for v in f.verts})
        pl_co=inv@co; pl_no=(inv.to_3x3()@no).normalized()
        bmesh.ops.bisect_plane(bm,geom=geom,plane_co=pl_co,plane_no=pl_no,dist=1e-5)
    dead=[f for f in band() if in_sector(ew@f.calc_center_median())]
    bmesh.ops.delete(bm,geom=dead,context='FACES'); bm.to_mesh(obj.data); bm.free(); obj.data.update()
    return len(dead)
for n in ('Airship - Complete Exterior','Main Floor - Marble Deck'):
    o=bpy.data.objects[n]
    if o.get('stairwell_cut'): continue
    R[n]=cut(o); o['stairwell_cut']=True
# line the openings: outer arc, inner arc, two ends
lin=L.solid_mat('Stairwell - White Lining',(0.93,0.93,0.92,1),roughness=0.5)
nm='Central Stairwell Openings - Lining'
old=bpy.data.objects.get(nm)
if old: bpy.data.objects.remove(old,do_unlink=True)
m=L.Mesh(nm)
for a0,a1 in sectors:
    m.sector(a0,a1,R1,R1+0.02,SLAB_BOT,SLAB_TOP,lin)
    m.sector(a0,a1,R0-0.02,R0,SLAB_BOT,SLAB_TOP,lin)
    for a in (a0,a1-0.12): m.sector(a,a+0.12,R0,R1,SLAB_BOT,SLAB_TOP,lin)
m.build(bpy.data.collections['02 - Interior Architecture'],uv_scale=1.0,smooth_angle=30)
# headroom check
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); low=[]
for n in ('Central Staircase - Curved Segment B','Central Staircase 02 - Curved Segment B'):
    o=bpy.data.objects[n]
    for v in list(o.data.vertices)[::20]:
        w=o.matrix_world@v.co
        if w.z<SLAB_BOT-2.1 or rr(w)>R1-0.1 or rr(w)<R0+0.1: continue
        h,l,nn,i,ob,_=bpy.context.scene.ray_cast(dg,w+Vector((0,0,0.05)),Vector((0,0,1)),distance=2.05)
        if h and 'Staircase' not in ob.name: low.append((round(w.z,2),ob.name[:26],round(l.z-w.z,2)))
R['still_blocked']=low[:10]; R['still_blocked_n']=len(low)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('EGRESS',json.dumps(R))
