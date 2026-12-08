"""rhY: 'StairWayTunnelNeeded', '8GiantBallonetsNeeded'.
 - Stairway tunnel: sealed composite tube r 9.75-9.85 round the double-helix stair, from the lift-gas
   floor slab to the sun-deck underside; the central column is its inner wall. Keeps the stairs
   separate from the hydrogen space (physical constraint: gas volume sealed from living space).
 - Eight lift-gas ballonets, one per 45-degree bay, filling the envelope between the tunnel and the
   hull with ~0.25 m clearance, indented round the eight internal thrust ducts on the pier lines.
Nothing is cut into the hull; new objects only. Re-runnable."""
import bpy, bmesh, math, sys, json
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT); import interior_lib as L
CX,CY=0.923723,0.925320
scn=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get()
def rr(v): return math.hypot(v.x-CX,v.y-CY)
def P(a,r,z): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
ex=bpy.data.objects['Airship - Complete Exterior']
R={}
# ---- measure: slab top, deck underside, hull radius per height ---------------------------
h,l,*_=scn.ray_cast(dg,P(22.5,12.0,-8.0),Vector((0,0,-1)),distance=3); ZB=l.z
h,l,n,i,ob,_=scn.ray_cast(dg,P(22.5,12.0,15.0),Vector((0,0,1)),distance=6); ZT=l.z
R['slab_top']=round(ZB,3); R['deck_underside']=round(ZT,3)
def hull_r_at(z):
    o=P(22.5,10.5,z); d=Vector((math.cos(math.radians(22.5)),math.sin(math.radians(22.5)),0))
    for _ in range(6):
        h,l,*rest=scn.ray_cast(dg,o,d,distance=40)
        if not h: return None
        if rest[2].name==ex.name and rr(l)>15: return rr(l)
        o=l+d*0.003
    return None
HZ=[]; z=ZB
while z<ZT-0.05:
    hr=hull_r_at(z)
    if hr: HZ.append((z,hr))
    z+=0.25
def hull_r(z):
    if z<=HZ[0][0]: return HZ[0][1]
    for (z0,r0),(z1,r1) in zip(HZ,HZ[1:]):
        if z0<=z<=z1: return r0+(r1-r0)*(z-z0)/(z1-z0)
    return HZ[-1][1]
# ---- duct half-width (degrees) round a pier, per (z, r), from both sides ----------------
ZS=[ZB+0.4+0.6*k for k in range(int((6.0-ZB)/0.6))]; RS=[10.0+1.0*k for k in range(26)]
DW={}
for z in ZS:
    for r in RS:
        best=0.0
        if r<hull_r(z)-0.2:
            for side in (-1,1):
                a0=0.0+side*22.0; o=P(a0,r,z); t=P(0.0,r,z); d=(t-o).normalized()
                h,l,n,i,ob,_=scn.ray_cast(dg,o,d,distance=(t-o).length+0.01)
                if h and ob.name==ex.name:
                    off=abs(((math.degrees(math.atan2(l.y-CY,l.x-CX))+180)%360)-180)
                    best=max(best,off)
        DW[(round(z,3),r)]=best
def dw(z,r):
    """Bilinear duct half-width in degrees (0 above the ducts)."""
    if z<ZS[0]: z=ZS[0]
    if z>ZS[-1]: return 0.0
    iz=min(int((z-ZS[0])/0.6),len(ZS)-2); fz=(z-ZS[iz])/0.6
    r=min(max(r,RS[0]),RS[-1]); ir=min(int(r-RS[0]),len(RS)-2); fr=(r-RS[ir])
    g=lambda a,b: DW[(round(ZS[a],3),RS[b])]
    return (g(iz,ir)*(1-fz)*(1-fr)+g(iz+1,ir)*fz*(1-fr)+g(iz,ir+1)*(1-fz)*fr+g(iz+1,ir+1)*fz*fr)
R['duct_max_halfwidth_deg']=round(max(DW.values()),1)
col=bpy.data.collections.get('12 - Lift Gas Ballonets')
if col is None:
    col=bpy.data.collections.new('12 - Lift Gas Ballonets'); scn.collection.children.link(col)
for o in list(col.objects): bpy.data.objects.remove(o,do_unlink=True)
old=bpy.data.objects.get('Central Stairway Tunnel')
if old: bpy.data.objects.remove(old,do_unlink=True)
# ---- tunnel ---------------------------------------------------------------------------
comp=L.solid_mat('Tunnel - White Composite',(0.94,0.94,0.93,1),roughness=0.35,coat=0.2)
m=L.Mesh('Central Stairway Tunnel'); m.sector(0,360,9.75,9.85,ZB,ZT,comp,step_deg=2.0)
m.build(bpy.data.collections['02 - Interior Architecture'],uv_scale=1.0,smooth_angle=40)
# ---- ballonets --------------------------------------------------------------------------
fab=bpy.data.materials.get('Ballonet - Gas Cell Fabric') or bpy.data.materials.new('Ballonet - Gas Cell Fabric')
fab.use_nodes=True; b=fab.node_tree.nodes.get('Principled BSDF')
b.inputs['Base Color'].default_value=(0.90,0.91,0.92,1); b.inputs['Roughness'].default_value=0.42
if 'Sheen Weight' in b.inputs: b.inputs['Sheen Weight'].default_value=0.35
if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value=0.25
fab.diffuse_color=(0.90,0.91,0.92,1)
CLR=0.25; N=28; M=6.0
def rounded_box_points():
    faces=[]
    for axis in range(3):
        for sgn in (-1,1):
            grid=[]
            for i in range(N+1):
                row=[]
                for j in range(N+1):
                    a=-1+2*i/N; c=-1+2*j/N; p=[0,0,0]; p[axis]=sgn
                    o1,o2=[k for k in range(3) if k!=axis]; p[o1]=a; p[o2]=c
                    s=(abs(p[0])**M+abs(p[1])**M+abs(p[2])**M)**(1/M)
                    row.append(tuple(x/s for x in p))
                grid.append(row)
            faces.append((axis,sgn,grid))
    return faces
BOX=rounded_box_points()
vol=0.0
for k in range(8):
    pa,pb=45.0*k,45.0*(k+1)
    bm=bmesh.new(); vmap={}
    def V(q):
        key=tuple(round(x,6) for x in q)
        if key in vmap: return vmap[key]
        x,y,zz=q
        z=ZB+CLR+(zz+1)/2*(ZT-ZB-2*CLR)
        rin=9.85+CLR; rout=hull_r(z)-CLR-0.10
        r=rin+(y+1)/2*(rout-rin)
        c=math.degrees(CLR/r)
        a0=pa+max(dw(z,r),math.degrees(0.10/r))+c; a1=pb-max(dw(z,r),math.degrees(0.10/r))-c
        a=a0+(x+1)/2*(a1-a0)
        vmap[key]=bm.verts.new(P(a,r,z)); return vmap[key]
    for axis,sgn,grid in BOX:
        for i in range(N):
            for j in range(N):
                vs=[V(grid[i][j]),V(grid[i+1][j]),V(grid[i+1][j+1]),V(grid[i][j+1])]
                if len(set(vs))==4:
                    try: bm.faces.new(vs)
                    except ValueError: pass
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-4)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    vol+=abs(bm.calc_volume(signed=False))
    me=bpy.data.meshes.new('Ballonet %02d'%(k+1)); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth=True
    me.materials.append(fab)
    o=bpy.data.objects.new('Ballonet %02d - Hydrogen Gas Cell'%(k+1),me); col.objects.link(o)
    o['bay_centre_deg']=pa+22.5; o['note']='lift-gas ballonet, sealed from living space'
R['ballonet_total_volume_m3']=round(vol,0)
json.dump(R,open(ROOT+'recovery_review/envelope.json','w'),indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('ENVELOPE',json.dumps(R))
