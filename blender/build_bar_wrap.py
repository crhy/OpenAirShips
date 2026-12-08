"""Issue #16 - the bar genuinely wraps the structural thrust pipe.

The pipe's inboard face is measured by raycast at counter height, then every
element (shelving, counter, LED, foot rail, stools) is swept along that measured
curve at a fixed offset, so the whole bar hugs the pipe round its nose.
"""
import bpy, bmesh, math, json, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
import openplan_lib as O
CX,CY=0.923723,0.925320
Z=O.FIN
PIER=270.0
R={}

white = L.solid_mat('Bar - Solid White', (0.93,0.93,0.92,1), roughness=0.22, coat=0.6)
top   = L.solid_mat('Bar - Counter Top', (0.95,0.95,0.94,1), roughness=0.08, coat=0.9)
brass = L.solid_mat('Bar - Brass Rail', (0.76,0.60,0.34,1), roughness=0.22, metallic=1.0)
led   = L.solid_mat('Bar - LED Cool White', (0.86,0.92,1.0,1), roughness=0.4,
                    emission=(0.72,0.84,1.0,1), strength=9.0)

col=None
for c in bpy.data.collections:
    if c.name.endswith('Bar Lounge'): col=c; break
if col is None: col=bpy.context.scene.collection

# ---- clear the previous attempt --------------------------------------------
for nm in list(bpy.data.objects.keys()):
    o=bpy.data.objects.get(nm)
    if o is None or o.parent is not None: continue
    if nm.startswith('Bar - ') and any(k in nm for k in
        ('Floating Counter','Wrapped Shelving','Brass Foot Rail','Stools','Shelf','Counter Glasses','LED Wash')):
        if o.get('polyhaven_asset'): L.remove_hierarchy(nm)
        else: bpy.data.objects.remove(o, do_unlink=True)

# ---- measure the pipe face at counter height -------------------------------
hull=bpy.data.objects['Airship - Complete Exterior']
co=[hull.matrix_world@v.co for v in hull.data.vertices]
bvh=BVHTree.FromPolygons(co,[list(p.vertices) for p in hull.data.polygons])
def face_r(b, z):
    a=math.radians(b); d=Vector((math.cos(a),math.sin(a),0.0))
    hit=bvh.ray_cast(Vector((CX,CY,z))+d*12.0, d, 20.0)
    return None if hit[0] is None else 12.0+hit[3]
prof=[]
for i in range(0,97):
    b=PIER-12.0+i*0.25
    r=face_r(b, Z+0.60)
    if r and r<27.0: prof.append((b, r))
R['pipe_profile_stations']=len(prof)
R['pipe_nose_r']=round(min(p[1] for p in prof),3)
R['pipe_arc']=[round(prof[0][0],2), round(prof[-1][0],2)]

def band(mesh, profile, off_far, off_near, z0, z1, mat):
    """Solid slab swept along the pipe face: off_far/off_near are inboard offsets."""
    before=mesh._begin()
    rings=[]
    for b, rf in profile:
        a=math.radians(b); ca,sa=math.cos(a),math.sin(a)
        r_o, r_i = rf-off_far, rf-off_near
        rings.append([mesh.bm.verts.new((CX+r*ca, CY+r*sa, z))
                      for r,z in ((r_o,z0),(r_i,z0),(r_i,z1),(r_o,z1))])
    for i in range(len(rings)-1):
        a,b2=rings[i],rings[i+1]
        for k in range(4):
            j=(k+1)%4
            try: mesh.bm.faces.new((a[k],b2[k],b2[j],a[j]))
            except ValueError: pass
    for cap,rev in ((rings[0],True),(rings[-1],False)):
        try: mesh.bm.faces.new(tuple(reversed(cap)) if rev else tuple(cap))
        except ValueError: pass
    return mesh._finish(before, mat)

TOPZ=Z+1.06
# ---- shelving hugging the pipe ---------------------------------------------
m=L.Mesh('Bar - Wrapped Shelving')
for k in range(4):
    z0=Z+0.62+k*0.44
    band(m, prof, 0.10, 0.56, z0, z0+0.04, white)
    band(m, prof, 0.52, 0.60, z0-0.035, z0-0.005, led)
for i in range(0, len(prof), max(1,len(prof)//5)):
    b,rf=prof[i]
    a=math.radians(b); p=(CX+(rf-0.32)*math.cos(a), CY+(rf-0.32)*math.sin(a))
    m.box((0.05,0.42,2.36), (p[0],p[1], Z+1.40), white, yaw=a)
m.build(col, uv_scale=1.0, smooth_angle=30)

# ---- the floating counter, cantilevered off the pipe -----------------------
m=L.Mesh('Bar - Floating Counter')
band(m, prof, 1.15, 2.20, TOPZ-0.085, TOPZ, top)
band(m, prof, 2.17, 2.26, TOPZ-0.135, TOPZ, top)
band(m, prof, 0.62, 1.18, TOPZ-0.080, TOPZ-0.052, white)     # concealed web into the pipe
band(m, prof, 2.12, 2.24, TOPZ-0.125, TOPZ-0.095, led)       # LED under the lip
m.build(col, uv_scale=1.0, smooth_angle=30)

# ---- brass foot rail wrapping the pipe -------------------------------------
m=L.Mesh('Bar - Brass Foot Rail')
band(m, prof, 1.70, 1.76, Z+0.20, Z+0.26, brass)
for i in range(0, len(prof), max(1,len(prof)//4)):
    b,rf=prof[i]
    a=math.radians(b); p=(CX+(rf-1.73)*math.cos(a), CY+(rf-1.73)*math.sin(a))
    m.box((0.05,0.05,0.23), (p[0],p[1], Z+0.115), brass, yaw=a)
m.build(col, uv_scale=1.0, smooth_angle=30)

# ---- stools following the same curve ---------------------------------------
def arc_shell(mm,cx,cy,yaw,r_in,r_out,z_base,half_deg,segs,mat,prof_fn):
    before=mm._begin(); ring=[]
    for i in range(segs+1):
        t=-half_deg+i*(2.0*half_deg/segs)
        a=yaw+math.radians(180.0+t); h=prof_fn(t)
        ca,sa=math.cos(a),math.sin(a)
        ring.append([mm.bm.verts.new((cx+r_in*ca, cy+r_in*sa, z_base)),
                     mm.bm.verts.new((cx+r_out*ca,cy+r_out*sa,z_base)),
                     mm.bm.verts.new((cx+r_out*ca,cy+r_out*sa,z_base+h)),
                     mm.bm.verts.new((cx+r_in*ca, cy+r_in*sa, z_base+h))])
    for i in range(segs):
        a,b2=ring[i],ring[i+1]
        for k in range(4):
            j=(k+1)%4
            try: mm.bm.faces.new((a[k],b2[k],b2[j],a[j]))
            except ValueError: pass
    for cap,rev in ((ring[0],True),(ring[-1],False)):
        try: mm.bm.faces.new(tuple(reversed(cap)) if rev else tuple(cap))
        except ValueError: pass
    return mm._finish(before, mat)

m=L.Mesh('Bar - Stools')
picks=[int(len(prof)*f) for f in (0.10,0.26,0.42,0.58,0.74,0.90)]
seatz=0.70
for idx in picks:
    b,rf=prof[min(idx,len(prof)-1)]
    r=rf-2.70
    a=math.radians(b); cx=CX+r*math.cos(a); cy=CY+r*math.sin(a)
    m.cylinder(0.235,0.085,(cx,cy,Z+seatz), white, segments=32)
    arc_shell(m,cx,cy,a,0.198,0.244,Z+seatz+0.035,104.0,40,white,
              lambda t: 0.20+0.20*math.cos(math.radians(t)*0.82))
    for s1 in (-1,1):
        for s2 in (-1,1):
            lx=cx+0.17*math.cos(a)*s1-0.17*math.sin(a)*s2
            ly=cy+0.17*math.sin(a)*s1+0.17*math.cos(a)*s2
            fx=cx+0.26*math.cos(a)*s1-0.26*math.sin(a)*s2
            fy=cy+0.26*math.sin(a)*s1+0.26*math.cos(a)*s2
            m.tube((lx,ly,Z+seatz-0.02),(fx,fy,Z),0.018,white,segments=12)
    for s2 in (-1,1):
        ax=cx+0.20*math.cos(a)-0.20*math.sin(a)*s2; ay=cy+0.20*math.sin(a)+0.20*math.cos(a)*s2
        bx=cx-0.20*math.cos(a)-0.20*math.sin(a)*s2; by=cy-0.20*math.sin(a)+0.20*math.cos(a)*s2
        m.tube((ax,ay,Z+0.24),(bx,by,Z+0.24),0.014,white,segments=10)
m.build(col, uv_scale=1.0, smooth_angle=52)
R['stools']=len(picks)

# ---- stock the shelves along the curve -------------------------------------
placed=0
for k in range(4):
    z0=Z+0.62+k*0.44+0.04
    for i in range(9):
        idx=int(len(prof)*(0.06+0.11*i))
        b,rf=prof[min(idx,len(prof)-1)]
        loc=(CX+(rf-0.33)*math.cos(math.radians(b)), CY+(rf-0.33)*math.sin(math.radians(b)), z0)
        if (k+i)%4==3:
            L.place('brass_goblets','Bar - Shelf Glass %d-%d'%(k+1,i+1), loc, col=col)
        else:
            inc=['alsace'] if i%3==0 else (['bordeaux'] if i%3==1 else ['burgundy'])
            L.place('wine_bottles_01','Bar - Shelf Bottles %d-%d'%(k+1,i+1), loc,
                    yaw=L.yaw_center(b)+0.6*i, col=col, include=inc)
        placed+=1
R['shelf_items']=placed
for f in (0.2,0.5,0.8):
    b,rf=prof[int(len(prof)*f)]
    L.light('Bar - LED Wash %.2f'%f,'AREA',
            (CX+(rf-1.4)*math.cos(math.radians(b)), CY+(rf-1.4)*math.sin(math.radians(b)), Z+1.28),
            22, col, color=(0.80,0.88,1.0), size=0.9)
bpy.context.view_layer.update()
with open(ROOT+'recovery_review/bar_wrap.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('WRAP BAR OK', R)
