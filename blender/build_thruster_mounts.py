"""Fixed streamlined pylons carrying the eight Air Multiplier thrusters.

The duct was a bare torus sitting tangent to the hull with nothing holding it.
Each pylon runs from a filleted root on the hull out to the trunnion point on the
duct casing - the point where the duct's own rotation axis (local Y) exits the
casing - so the duct can spin a full 360 degrees on a mount that never moves.
"""
import bpy, bmesh, math, json
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
PIV=Vector((CX,CY,0.0))
R={}

hull=bpy.data.objects['Airship - Complete Exterior']
hull_mat=None
for m in hull.data.materials:
    if m and 'Original Neutral' in m.name: hull_mat=m; break
if hull_mat is None: hull_mat=hull.data.materials[0]

# --- measure the duct ring: its radial mid-plane is the rotation axis --------
d1=bpy.data.objects['Airship - Propulsion Duct 01']
bm=bmesh.new(); bm.from_mesh(d1.data); bm.faces.ensure_lookup_table()
wco=[d1.matrix_world@v.co for v in bm.verts]
seen=set(); comps=[]
for f in bm.faces:
    if f.index in seen: continue
    st=[f.index]; seen.add(f.index); c=[]
    while st:
        i=st.pop(); c.append(i)
        for e in bm.faces[i].edges:
            for nf in e.link_faces:
                if nf.index not in seen: seen.add(nf.index); st.append(nf.index)
    comps.append(c)
ring=max(comps,key=len)
vs=set()
for fi in ring: vs.update(v.index for v in bm.faces[fi].verts)
rs=[math.hypot(wco[i].x-CX,wco[i].y-CY) for i in vs]
zs=[wco[i].z for i in vs]
R_RING=(min(rs)+max(rs))/2.0
Z_RING=(min(zs)+max(zs))/2.0
TUBE=(max(rs)-min(rs))/2.0
bm.free()
R['ring']={'r_centre':round(R_RING,3),'z_centre':round(Z_RING,3),'half_span':round(TUBE,3)}

# --- pylon geometry, built once at bearing 0 and instanced eight times -------
TRUNNION=Vector((R_RING, TUBE*0.92, Z_RING))          # on the casing, on the Y axis
dirv=Vector((TRUNNION.x, TRUNNION.y, 0.0)).normalized()
r_trunnion=math.hypot(TRUNNION.x, TRUNNION.y)
R_ROOT=33.9                                            # start inside the hull skin
start=Vector((dirv.x*R_ROOT, dirv.y*R_ROOT, Z_RING))
end=Vector((dirv.x*r_trunnion, dirv.y*r_trunnion, TRUNNION.z))

CHORD, THICK = 2.30, 0.86                              # streamwise chord, thickness
N, M = 28, 28
verts=[]; faces=[]
up=Vector((0,0,1))
side=dirv.cross(up).normalized()                       # tangential, the flow direction
for i in range(N+1):
    t=i/N
    p=start.lerp(end, t)
    flare=1.0 + 1.05*max(0.0,(0.30-t)/0.30)**2         # fillet where it meets the hull
    taper=1.0 - 0.18*max(0.0,(t-0.72)/0.28)**2
    c=CHORD*flare*taper; th=THICK*flare*taper
    for j in range(M):
        a=2*math.pi*j/M
        # teardrop: fuller nose, drawn-out tail along the flow axis
        u=math.cos(a); w=math.sin(a)
        u=u*(1.0+0.16*u)
        verts.append(tuple(p + side*(u*c*0.5) + up*(w*th*0.5)))
for i in range(N):
    for j in range(M):
        a=i*M+j; b=i*M+(j+1)%M
        faces.append([a, b, b+M, a+M])
# cap both ends
verts.append(tuple(start)); verts.append(tuple(end))
ci, co = len(verts)-2, len(verts)-1
for j in range(M):
    faces.append([ci, (j+1)%M, j])
    faces.append([co, N*M+j, N*M+(j+1)%M])

me=bpy.data.meshes.new('Airship - Thruster Mount Mesh')
me.from_pydata(verts, [], faces)
me.materials.append(hull_mat)
for p in me.polygons: p.use_smooth=True
me.update()
bm=bmesh.new(); bm.from_mesh(me)
bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
bm.to_mesh(me); bm.free(); me.update()
try: me.set_sharp_from_angle(angle=math.radians(40.0))
except Exception: pass

coll=bpy.data.collections.get('01 - Exterior Assembly') or bpy.context.scene.collection
made=[]
for k in range(1,9):
    piv=bpy.data.objects['Airship - Thruster Pivot %02d'%k]
    bearing=piv.rotation_euler.z
    nm='Airship - Thruster Mount %02d'%k
    old=bpy.data.objects.get(nm)
    if old: bpy.data.objects.remove(old, do_unlink=True)
    ob=bpy.data.objects.new(nm, me)
    ob.location=PIV
    ob.rotation_euler=(0.0,0.0,bearing)
    coll.objects.link(ob); made.append(nm)
    # put the rotation axis exactly on the ring mid-plane
    piv.location=Vector((CX+R_RING*math.cos(bearing), CY+R_RING*math.sin(bearing), Z_RING))
R['mounts_created']=made
R['mount_faces']=len(me.polygons)
R['trunnion_r']=round(r_trunnion,3)
bpy.context.view_layer.update()

# re-hang the ducts on the corrected pivots without moving them
for k in range(1,9):
    duct=bpy.data.objects['Airship - Propulsion Duct %02d'%k]
    piv=bpy.data.objects['Airship - Thruster Pivot %02d'%k]
    world=duct.matrix_world.copy()
    duct.parent=None; duct.matrix_parent_inverse.identity()
    duct.matrix_world=world
    bpy.context.view_layer.update()
    duct.parent=piv
    duct.matrix_parent_inverse=piv.matrix_world.inverted()
    duct.matrix_world=world
    bpy.context.view_layer.update()
chk=[]
for k in range(1,9):
    duct=bpy.data.objects['Airship - Propulsion Duct %02d'%k]
    pts=[duct.matrix_world@v.co for v in duct.data.vertices]
    rr=[math.hypot(p.x-CX,p.y-CY) for p in pts]
    chk.append([round(min(rr),2), round(max(rr),2)])
R['duct_check']=chk
with open(ROOT+'recovery_review/thruster_mounts.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('MOUNTS OK', R['ring'], R['mount_faces'])
