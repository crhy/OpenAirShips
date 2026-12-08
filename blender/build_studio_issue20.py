"""Issue #20 - music studio bay on the upper floor, all white.

Cream carpets, white grand piano and white drum kit both facing the central
bore, white guitars hung on a panel in front of one thrust pipe and bass/cello/
violin in front of the other, a white desk with computer and sound board facing
the window, and four white speakers on subwoofers in the corners facing inward.
"""
import bpy, bmesh, math, json, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
import openplan_lib as O
CX,CY=0.923723,0.925320
Z=O.FIN
C=337.5
R={}
white = L.solid_mat('Studio - White', (0.95,0.95,0.94,1), roughness=0.18, coat=0.6)
gloss = L.solid_mat('Studio - White Gloss', (0.96,0.96,0.95,1), roughness=0.05, coat=1.0)
cream = L.solid_mat('Studio - Cream Carpet', (0.90,0.86,0.76,1), roughness=0.92, sheen=0.35)
chrome= L.solid_mat('Studio - Chrome', (0.90,0.91,0.93,1), roughness=0.10, metallic=1.0)
screen= L.solid_mat('Studio - Screen', (0.04,0.04,0.05,1), roughness=0.18, coat=0.7)
grille= L.solid_mat('Studio - Speaker Grille', (0.88,0.88,0.87,1), roughness=0.75)

col=None
for c in bpy.data.collections:
    if c.name.endswith('Quiet Lounge'): col=c; break
if col is None: col=bpy.context.scene.collection
for nm in list(bpy.data.objects.keys()):
    o=bpy.data.objects.get(nm)
    if o is None or o.parent is not None: continue
    if nm.startswith('Quiet - ') or nm=='Quiet Lounge':
        if o.get('polyhaven_asset'): L.remove_hierarchy(nm)
        else: bpy.data.objects.remove(o, do_unlink=True)
col.name='09 - Music Studio'

def P(a,r,z=Z): return L.P(a,r,z)
m=L.Mesh('Studio - Room')
m.sector(C-14.0, C+14.0, 21.6, 28.9, Z, Z+0.022, cream, step_deg=0.5)

# ---- white grand piano, facing the central bore ---------------------------
pa, pr = C-6.5, 24.6
p=P(pa,pr); ya=math.radians(pa)+math.pi        # keyboard toward the bore
def lp(u,v,dz,base=p,yy=None):
    yy=ya if yy is None else yy
    return (base[0]+u*math.cos(yy)-v*math.sin(yy), base[1]+u*math.sin(yy)+v*math.cos(yy), Z+dz)
m.box((1.45,1.52,0.26), lp(0.30,0,0.76), gloss, yaw=ya, bevel=0.05)
m.cylinder(0.76,0.26, lp(0.95,0,0.76), gloss, segments=36)
m.box((0.28,1.48,0.12), lp(-0.58,0,0.70), gloss, yaw=ya, bevel=0.02)      # keybed
m.box((0.22,1.36,0.03), lp(-0.60,0,0.775), white, yaw=ya)                 # keys
m.box((1.70,1.50,0.05), lp(0.42,0.30,1.06), gloss, yaw=ya, pitch=0.42, bevel=0.02)  # lid up
m.box((0.04,0.04,0.42), lp(1.20,0.42,0.92), chrome, yaw=ya)
for u,v in ((-0.52,0.62),(-0.52,-0.62),(1.30,0.0)):
    m.cylinder(0.055,0.64, lp(u,v,0.32), gloss, segments=16)
m.box((0.34,0.62,0.10), lp(-1.20,0,0.52), gloss, yaw=ya, bevel=0.03)      # bench
for u,v in ((-1.06,0.24),(-1.06,-0.24),(-1.34,0.24),(-1.34,-0.24)):
    m.cylinder(0.025,0.46, lp(u,v,0.23), chrome, segments=12)

# ---- white drum kit, facing the bore --------------------------------------
da, dr = C+6.5, 24.6
d=P(da,dr); yb=math.radians(da)+math.pi
def dp(u,v,dz): return lp(u,v,dz,base=d,yy=yb)
m.cylinder(0.28,0.46, dp(0,0,0.28), white, segments=28, axis=(math.cos(yb),math.sin(yb),0))
m.cylinder(0.175,0.14, dp(-0.34,0.40,0.62), white, segments=24)
for u,v,rr in ((0.16,0.22,0.15),(0.16,-0.10,0.17)):
    m.cylinder(rr,0.26, dp(u,v,0.76), white, segments=22)
m.cylinder(0.20,0.34, dp(0.18,-0.66,0.40), white, segments=24)
for u,v,h,rr in ((0.30,0.62,1.30,0.30),(-0.10,-0.72,1.16,0.26),(0.44,-0.10,1.44,0.22)):
    m.cylinder(0.018,h, dp(u,v,h/2), chrome, segments=10)
    m.cylinder(rr,0.012, dp(u,v,h), chrome, segments=26)
m.cylinder(0.16,0.06, dp(-0.62,0.10,0.30), white, segments=20)            # stool

# ---- instrument walls in front of each thrust pipe ------------------------
def guitar(mm, a, r, z0, scale=1.0, kind='guitar'):
    q=P(a,r); yy=math.radians(a)
    body = 0.19*scale
    mm.cylinder(body,0.055,(q[0],q[1],Z+z0), gloss, segments=26,
                axis=(math.cos(yy),math.sin(yy),0))
    mm.cylinder(body*0.80,0.055,(q[0],q[1],Z+z0+body*1.05), gloss, segments=26,
                axis=(math.cos(yy),math.sin(yy),0))
    nk=0.62*scale
    mm.box((0.045,0.05,nk),(q[0],q[1],Z+z0+body*1.1+nk/2), gloss, yaw=yy)
    mm.box((0.075,0.03,0.14),(q[0],q[1],Z+z0+body*1.1+nk+0.07), gloss, yaw=yy)
for wa, items in ((C-12.0, [('acoustic',1.0),('classical',0.98),('hollowbody',1.02)]),
                  (C+12.0, [('bass',1.12),('cello',1.45),('violin',0.72)])):
    m.sector(wa-2.6, wa+2.6, 28.30, 28.40, Z+0.90, Z+3.05, white, step_deg=0.5)
    for i,(nm_,sc) in enumerate(items):
        guitar(m, wa-1.6+i*1.6, 28.22, 1.30, sc)
    for i in range(3):          # coiled white cables hung alongside
        ca=wa+2.1
        q=P(ca,28.22)
        m.cylinder(0.10,0.035,(q[0],q[1],Z+2.30-i*0.34), white, segments=20,
                   axis=(math.cos(math.radians(ca)),math.sin(math.radians(ca)),0))

# ---- desk with computer and sound board, facing the window ----------------
sa, sr = C, 27.9
s=P(sa,sr); ys=math.radians(sa)
m.sector(sa-3.2, sa+3.2, sr-0.42, sr+0.42, Z+0.70, Z+0.76, gloss, step_deg=0.5)
for b in (sa-2.8, sa, sa+2.8):
    q=P(b, sr, Z)
    m.box((0.70,0.06,0.70),(q[0],q[1],Z+0.35), white, yaw=math.radians(b))
mq=P(sa, sr-0.20, Z)
m.box((0.05,1.30,0.52),(mq[0],mq[1],Z+1.06), screen, yaw=ys, bevel=0.01)
m.box((0.12,0.30,0.03),(mq[0],mq[1],Z+0.78), white, yaw=ys)
kq=P(sa, sr+0.10, Z)
m.box((0.16,0.48,0.02),(kq[0],kq[1],Z+0.77), white, yaw=ys)
bq=P(sa+2.0, sr, Z)
m.box((0.46,0.92,0.09),(bq[0],bq[1],Z+0.80), white, yaw=math.radians(sa+2.0), pitch=0.12, bevel=0.01)
for i in range(10):
    fq=P(sa+1.2+i*0.18, sr-0.10, Z)
    m.box((0.02,0.02,0.07),(fq[0],fq[1],Z+0.88), chrome, yaw=ys)

# ---- four speakers on subwoofers, corners, facing inward ------------------
for a,r in ((C-12.5,22.6),(C+12.5,22.6),(C-12.5,28.2),(C+12.5,28.2)):
    q=P(a,r); yy=math.radians(a)
    m.box((0.70,0.66,0.52),(q[0],q[1],Z+0.26), white, yaw=yy, bevel=0.02)
    m.box((0.46,0.44,1.06),(q[0],q[1],Z+1.05), white, yaw=yy, bevel=0.02)
    gq=P(a, r-0.22, Z)
    m.box((0.02,0.38,0.92),(gq[0],gq[1],Z+1.05), grille, yaw=yy)
m.build(col, uv_scale=1.0, smooth_angle=38)

for i,dr in enumerate((23.4,27.2)):
    L.light('MF Studio Ambient %d'%(i+1),'AREA', P(C,dr,-9.17-0.30), 250, col,
            color=(1.0,0.92,0.82), size=3.2)
R['studio']={'bay':C,'piano':pa,'drums':da,'walls':[C-12.0,C+12.0]}
bpy.context.view_layer.update()
with open(ROOT+'recovery_review/studio.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('STUDIO OK', R['studio'])
