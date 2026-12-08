import bpy, bmesh, math, json, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
import openplan_lib as O
CX,CY=0.923723,0.925320
R={}

# ---- stair diagnosis: how do the two helices sit relative to each other? ----
def helix(o):
    pts=[o.matrix_world@v.co for v in o.data.vertices]
    band={}
    for p in pts:
        b=round(math.degrees(math.atan2(p.y-CY,p.x-CX))%360/10)*10
        band.setdefault(b,[1e9,-1e9])
        band[b][0]=min(band[b][0],p.z); band[b][1]=max(band[b][1],p.z)
    return {str(k):[round(v[0],2),round(v[1],2)] for k,v in sorted(band.items())}
a=bpy.data.objects['Central Staircase - Main Spiral']
b=bpy.data.objects['Central Staircase 02 - Main Spiral']
R['helix_A']=helix(a); R['helix_B']=helix(b)

# ---- duplicate shelves in the quiet lounge ---------------------------------
dup=bpy.data.objects.get('Quiet - Shelves 2')
if dup:
    L.remove_hierarchy('Quiet - Shelves 2'); R['removed_dup_shelves']=True

# ---- the kitchen already had fruit; remove it and keep the bowl's fruit -----
old=[o.name for o in bpy.data.objects
     if o.name.startswith('Kitchen - Fruit ') and not o.name.startswith('Kitchen - Fruit - ')
     and not o.name.startswith('Kitchen - Fruit Bowl')]
for n in old: L.remove_hierarchy(n)
R['removed_old_fruit']=old

# ---- a larger bowl so the fruit actually sits inside it ---------------------
Z=O.FIN
BOWL=L.P(159.6, 24.9, Z + 0.92)
S=1.5
PROF=[(0.001,0.000),(0.070,0.004),(0.140,0.040),(0.190,0.098),(0.206,0.128),
      (0.196,0.131),(0.182,0.100),(0.132,0.048),(0.062,0.016),(0.001,0.013)]
PROF=[(r*S, z*S) for r,z in PROF]
N=48; verts=[]; faces=[]
for i in range(N):
    ang=2*math.pi*i/N; ca,sa=math.cos(ang),math.sin(ang)
    for r,z in PROF: verts.append((BOWL[0]+r*ca, BOWL[1]+r*sa, BOWL[2]+z))
M=len(PROF)
for i in range(N):
    j=(i+1)%N
    for k in range(M):
        l=(k+1)%M
        faces.append([i*M+k, j*M+k, j*M+l, i*M+l])
old_ob=bpy.data.objects.get('Kitchen - Fruit Bowl')
R['old_bowl_type']= (old_ob.type if old_ob else None)
col = (old_ob.users_collection[0] if (old_ob and old_ob.users_collection)
       else bpy.context.scene.collection)
if old_ob:
    me_name = old_ob.data.name if old_ob.data else None
    bpy.data.objects.remove(old_ob, do_unlink=True)
    if me_name:
        me_old=bpy.data.meshes.get(me_name)
        if me_old is not None and me_old.users==0:
            bpy.data.meshes.remove(me_old)
me=bpy.data.meshes.new('Kitchen - Fruit Bowl Mesh')
me.from_pydata(verts,[],faces)
me.materials.append(L.solid_mat('OP - Bowl (glazed bone)', (0.93,0.91,0.86,1), roughness=0.14, coat=0.6))
for p in me.polygons: p.use_smooth=True
me.update()
bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
bm.to_mesh(me); bm.free(); me.update()
ob=bpy.data.objects.new('Kitchen - Fruit Bowl', me); col.objects.link(ob)
R['bowl_rim_radius']=round(0.206*S,3)
INNER=BOWL[2]+0.030
for nm,model,dx,dy in (('Pomegranate','food_pomegranate_01',0.0,0.0),
                       ('Lemon A','lemon', 0.125, 0.045),
                       ('Lemon B','lemon',-0.095, 0.105),
                       ('Lemon C','lemon', 0.020,-0.135)):
    L.place(model, 'Kitchen - Fruit - '+nm, (BOWL[0]+dx, BOWL[1]+dy, INNER),
            yaw=math.radians(40.0), col=col)

# ---- spacing fixes found by the sweep --------------------------------------
def move(name, ang, r, z=None, yaw=None):
    o=bpy.data.objects.get(name)
    if not o: return False
    p=L.P(ang, r, o.location.z if z is None else z)
    o.location=p
    if yaw is not None: o.rotation_euler.z=yaw
    return True
moved=[]
for tag,C in (('Bedroom One', 67.5), ('Bedroom Two', 247.5)):
    moved.append(move('%s - Chair'%tag,      C+7.2, 22.0))
    moved.append(move('%s - Side Table'%tag, C+9.6, 22.4))
    moved.append(move('%s - Plant'%tag,      C+13.2, 23.6))
    for lab,s in (('L',-1),('R',1)):
        ns=bpy.data.objects.get('%s - Nightstand %s'%(tag,lab))
        lp=bpy.data.objects.get('%s - Lamp %s'%(tag,lab))
        if ns and lp: lp.location.z = ns.location.z + 0.62
moved.append(move('Lounge - Plant', 112.5+13.6, 21.4))
tp=bpy.data.objects.get('Lounge - Tea')
ct=bpy.data.objects.get('Lounge - Coffee Table')
if tp and ct: tp.location.z = ct.location.z + 0.46
qf=bpy.data.objects.get('Quiet - Footstool')
if qf: qf.location = L.P(337.5-4.6, 25.4, qf.location.z)
R['moved']=sum(1 for m in moved if m)
bpy.context.view_layer.update()
with open(ROOT+'recovery_review/sweep_fixes.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('FIXES OK')
