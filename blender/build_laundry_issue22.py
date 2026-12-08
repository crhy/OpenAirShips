"""Issue #22 - laundry / utility bay.

Two washers and two dryers one side of the door, a folding table wrapped round
the thrust pipe with stools, laundry baskets, a workshop the other side with
pegboard, bench, vise, 3D printer, CNC and drawers - and a metallic teal 1963
Dodge Dart convertible with the hood up in the middle of the room.
"""
import bpy, bmesh, math, json, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
CX,CY=0.923723,0.925320
FIN=-15.3934+0.020
C=337.5
R={}

white = L.solid_mat('Util - White', (0.94,0.94,0.93,1), roughness=0.22, coat=0.4)
steel = L.solid_mat('Util - Stainless', (0.76,0.77,0.79,1), roughness=0.24, metallic=1.0)
dark  = L.solid_mat('Util - Dark Grey', (0.16,0.17,0.18,1), roughness=0.5)
peg   = L.solid_mat('Util - Pegboard', (0.86,0.85,0.82,1), roughness=0.7)
teal  = L.solid_mat('Dart - Metallic Teal', (0.05,0.34,0.36,1), roughness=0.18, metallic=0.85, coat=0.9)
cream = L.solid_mat('Dart - Cream Canvas', (0.86,0.82,0.70,1), roughness=0.62)
chrome= L.solid_mat('Dart - Chrome', (0.92,0.93,0.95,1), roughness=0.06, metallic=1.0)
tyre  = L.solid_mat('Dart - Tyre', (0.07,0.07,0.08,1), roughness=0.85)
glassm= L.solid_mat('Dart - Glass', (0.80,0.86,0.88,1), roughness=0.05, coat=1.0)

col=bpy.data.collections.get('Laundry and Utility')
if col is None: col=bpy.context.scene.collection
for nm in list(bpy.data.objects.keys()):
    o=bpy.data.objects.get(nm)
    if o is None or o.parent is not None: continue
    if 'Laundry and Utility' in nm or nm.startswith('Laundry'):
        if o.get('polyhaven_asset'): L.remove_hierarchy(nm)
        elif 'Floor' not in nm: bpy.data.objects.remove(o, do_unlink=True)

hull=bpy.data.objects['Airship - Complete Exterior']
co=[hull.matrix_world@v.co for v in hull.data.vertices]
bvh=BVHTree.FromPolygons(co,[list(p.vertices) for p in hull.data.polygons])
def face_r(b,z):
    a=math.radians(b); d=Vector((math.cos(a),math.sin(a),0.0))
    hit=bvh.ray_cast(Vector((CX,CY,z))+d*10.0, d, 20.0)
    return None if hit[0] is None else 10.0+hit[3]

m=L.Mesh('Laundry - Appliances and Workshop')
# ---- washers and dryers, one side of the door ------------------------------
for i,da in enumerate((3.4, 5.6, 7.8, 10.0)):
    a=C+da; p=L.P(a, 14.35, FIN); ya=math.radians(a)
    m.box((0.66,0.64,0.88),(p[0],p[1],FIN+0.44), white, yaw=ya, bevel=0.02)
    dp=L.P(a, 14.02, FIN)
    m.cylinder(0.24,0.05,(dp[0],dp[1],FIN+0.50), steel, segments=26, axis=(math.cos(ya),math.sin(ya),0))
    m.cylinder(0.20,0.03,(dp[0],dp[1],FIN+0.50), glassm, segments=26, axis=(math.cos(ya),math.sin(ya),0))
    m.box((0.60,0.10,0.05),(p[0],p[1],FIN+0.90), steel, yaw=ya)
# ---- workshop, other side of the door --------------------------------------
m.sector(C-11.0, C-3.2, 13.72, 14.40, FIN, FIN+0.86, white, step_deg=0.5)     # bench base
m.sector(C-11.0, C-3.2, 13.70, 14.46, FIN+0.86, FIN+0.92, dark, step_deg=0.5) # bench top
for k in range(4):
    m.sector(C-10.6, C-3.6, 13.74, 14.36, FIN+0.16+k*0.17, FIN+0.29+k*0.17, steel, step_deg=0.5)
m.sector(C-11.0, C-3.2, 13.66, 13.70, FIN+1.05, FIN+2.25, peg, step_deg=0.5)  # pegboard
rng=[('spanner',0.30),('hammer',0.36),('saw',0.44),('drill',0.30),('pliers',0.26),
     ('chisel',0.28),('level',0.50),('mallet',0.32)]
for i,(nm_,ln) in enumerate(rng):
    a=C-10.4+i*0.95; p=L.P(a, 13.78, FIN)
    m.box((0.05,0.05,ln),(p[0],p[1],FIN+1.95-ln/2), steel, yaw=math.radians(a))
vp=L.P(C-4.2, 14.20, FIN)
m.box((0.22,0.30,0.20),(vp[0],vp[1],FIN+1.02), steel, yaw=math.radians(C-4.2), bevel=0.02)
m.cylinder(0.02,0.30,(vp[0],vp[1],FIN+1.02), steel, segments=12,
           axis=(math.cos(math.radians(C-4.2)),math.sin(math.radians(C-4.2)),0))
pp=L.P(C-9.4, 14.10, FIN)                                     # Creality K1 style printer
m.box((0.36,0.36,0.44),(pp[0],pp[1],FIN+1.14), dark, yaw=math.radians(C-9.4), bevel=0.01)
m.box((0.33,0.02,0.40),(pp[0]-0.19*math.sin(math.radians(C-9.4)),
                        pp[1]+0.19*math.cos(math.radians(C-9.4)),FIN+1.14), glassm,
      yaw=math.radians(C-9.4))
cp=L.P(C-6.6, 14.12, FIN)                                     # CNC machine
m.box((0.62,0.48,0.40),(cp[0],cp[1],FIN+1.12), steel, yaw=math.radians(C-6.6), bevel=0.01)
m.box((0.10,0.10,0.26),(cp[0],cp[1],FIN+1.42), dark, yaw=math.radians(C-6.6))
m.build(col, uv_scale=1.0, smooth_angle=35)

# ---- folding table wrapped round the thrust pipe, bench height -------------
prof=[]
for i in range(0,33):
    b=314.87+i*0.25
    rf=face_r(b, FIN+0.92)
    if rf and rf<25.0: prof.append((b,rf))
def band(mesh, pr, off_far, off_near, z0, z1, mat):
    before=mesh._begin(); rings=[]
    for b, rf in pr:
        a=math.radians(b); ca,sa=math.cos(a),math.sin(a)
        rings.append([mesh.bm.verts.new((CX+r*ca, CY+r*sa, z))
                      for r,z in ((rf-off_far,z0),(rf-off_near,z0),(rf-off_near,z1),(rf-off_far,z1))])
    for i in range(len(rings)-1):
        a2,b2=rings[i],rings[i+1]
        for k in range(4):
            j=(k+1)%4
            try: mesh.bm.faces.new((a2[k],b2[k],b2[j],a2[j]))
            except ValueError: pass
    for cap,rev in ((rings[0],True),(rings[-1],False)):
        try: mesh.bm.faces.new(tuple(reversed(cap)) if rev else tuple(cap))
        except ValueError: pass
    return mesh._finish(before, mat)
if len(prof)>3:
    m=L.Mesh('Laundry - Folding Table')
    band(m, prof, 0.08, 0.90, FIN+0.86, FIN+0.92, white)
    for i in range(0,len(prof),max(1,len(prof)//4)):
        b,rf=prof[i]; a=math.radians(b)
        p=(CX+(rf-0.50)*math.cos(a), CY+(rf-0.50)*math.sin(a))
        m.cylinder(0.05,0.86,(p[0],p[1],FIN+0.43), white, segments=16)
    m.build(col, uv_scale=1.0, smooth_angle=35)
R['fold_table_stations']=len(prof)

# ---- stools, laundry baskets ----------------------------------------------
m=L.Mesh('Laundry - Stools and Baskets')
def stool(mm, deg, r):
    p=L.P(deg,r,FIN); a=math.radians(deg)
    mm.cylinder(0.17,0.05,(p[0],p[1],FIN+0.86), white, segments=22)
    for s1 in (-1,1):
        for s2 in (-1,1):
            lx=p[0]+0.12*math.cos(a)*s1-0.12*math.sin(a)*s2
            ly=p[1]+0.12*math.sin(a)*s1+0.12*math.cos(a)*s2
            fx=p[0]+0.18*math.cos(a)*s1-0.18*math.sin(a)*s2
            fy=p[1]+0.18*math.sin(a)*s1+0.18*math.cos(a)*s2
            mm.tube((lx,ly,FIN+0.84),(fx,fy,FIN),0.016,steel,segments=8)
for a in (C-5.0, C-7.6, 317.5, 319.6): stool(m, a, 16.6 if a>330 else 16.2)
for i,(a,r) in enumerate(((C+2.0,16.6),(C+4.2,16.9),(C+6.6,16.5))):
    p=L.P(a,r,FIN); ya=math.radians(a)
    m.box((0.52,0.40,0.34),(p[0],p[1],FIN+0.17), white, yaw=ya, bevel=0.03)
    m.box((0.46,0.34,0.14),(p[0],p[1],FIN+0.38), cream, yaw=ya, bevel=0.05)
m.build(col, uv_scale=1.0, smooth_angle=35)

# ---- 1963 Dodge Dart convertible, hood up ---------------------------------
m=L.Mesh('Laundry - 1963 Dodge Dart Convertible')
CAR_A, CAR_R = C-0.5, 20.4
cp=L.P(CAR_A, CAR_R, FIN)
ya=math.radians(CAR_A)+math.pi/2          # car lies along the bay
cx,cy=cp[0],cp[1]
def lp(u,v,dz):
    return (cx+u*math.cos(ya)-v*math.sin(ya), cy+u*math.sin(ya)+v*math.cos(ya), FIN+dz)
# body: lower rocker, main body, rear deck
m.box((4.90,1.82,0.42), lp(0,0,0.52), teal, yaw=ya, bevel=0.06)
m.box((4.60,1.74,0.26), lp(0,0,0.30), teal, yaw=ya, bevel=0.05)
m.box((1.70,1.66,0.34), lp(-1.35,0,0.92), teal, yaw=ya, bevel=0.06)   # rear deck
# cream interior tub, top down
m.box((2.10,1.52,0.20), lp(0.30,0,0.80), cream, yaw=ya, bevel=0.04)
for s in (-1,1):
    m.box((0.52,0.62,0.42), lp(-0.10,s*0.38,1.00), cream, yaw=ya, bevel=0.06)
m.box((0.10,1.44,0.34), lp(-0.72,0,0.98), cream, yaw=ya, bevel=0.05)
# windshield
m.box((0.05,1.52,0.46), lp(1.28,0,1.10), glassm, yaw=ya, pitch=0.30, bevel=0.01)
m.box((0.07,1.56,0.05), lp(1.30,0,1.33), chrome, yaw=ya)
# hood, propped up at the front
m.box((1.70,1.70,0.07), lp(1.55,0,1.36), teal, yaw=ya, pitch=0.62, bevel=0.03)
m.box((0.04,0.04,0.55), lp(1.10,0.60,1.10), chrome, yaw=ya)
m.box((1.62,1.58,0.22), lp(1.70,0,0.86), dark, yaw=ya, bevel=0.03)     # engine bay
m.box((0.70,0.86,0.36), lp(1.70,0,1.02), steel, yaw=ya, bevel=0.03)    # engine
# bumpers and grille
for u,mat in ((2.52, chrome), (-2.52, chrome)):
    m.box((0.14,1.86,0.22), lp(u,0,0.50), mat, yaw=ya, bevel=0.03)
m.box((0.08,1.62,0.26), lp(2.44,0,0.74), chrome, yaw=ya, bevel=0.02)
for s in (-1,1):
    m.cylinder(0.11,0.08, lp(2.46,s*0.62,0.80), chrome, segments=20,
               axis=(math.cos(ya),math.sin(ya),0))
# wheels
for u in (1.52,-1.52):
    for s in (-1,1):
        w=lp(u, s*0.86, 0.36)
        m.cylinder(0.355,0.20,w, tyre, segments=28, axis=(-math.sin(ya),math.cos(ya),0))
        m.cylinder(0.20,0.21,w, chrome, segments=24, axis=(-math.sin(ya),math.cos(ya),0))
m.build(col, uv_scale=1.0, smooth_angle=38)
R['car']={'bearing':CAR_A,'r':CAR_R}
bpy.context.view_layer.update()
with open(ROOT+'recovery_review/laundry.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('LAUNDRY OK', R)
