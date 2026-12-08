"""Issue #24: 'Music room needs a lot of work, needs a desk with the sound board, microphones, speakers,
and all the cables.' (+ round-1: speakers in the bay corners facing the bay centre)
 - control desk at the inner end of the studio bay facing the players/window: Mackie 1202-VLZ mixer
   (Sketchfab, CC-BY-NC-SA!) + two near-field monitors
 - four stage speakers in the bay corners, each aimed at the bay centre, nudged clear of the pipes
 - three boom mic stands (vocal, piano, drum overhead), procedural
 - floor cables from every stand and speaker back to the desk, procedural
Re-runnable."""
import bpy, bmesh, math, sys, random
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320; MF=-12.209
col=bpy.data.collections['09 - Music Studio']
def P(a,r,z=MF): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
for nm in [o.name for o in bpy.data.objects if o.parent is None and o.name.startswith(('Studio - Desk','Studio - Mixer','Studio - Monitor','Studio - Speaker','Studio - Mic','Studio - Cables'))]:
    G.remove_tree(nm)
# hull BVH around the bay for clearance
ex=bpy.data.objects['Airship - Complete Exterior']; ew=ex.matrix_world
HV=[];HF=[];idx={}
for p in ex.data.polygons:
    q=ew@p.center
    a=math.degrees(math.atan2(q.y-CY,q.x-CX))%360
    if not (MF-0.2<q.z<MF+3.2 and (a>305 or a<10)): continue
    f=[]
    for vi in p.vertices:
        if vi not in idx: idx[vi]=len(HV); HV.append(ew@ex.data.vertices[vi].co)
        f.append(idx[vi])
    HF.append(f)
hull=BVHTree.FromPolygons(HV,HF)
def clear(o, margin=0.08):
    return all(hull.find_nearest(v)[3]>margin for v in pts(o)[::7] if v.z>MF+0.15)
white=L.solid_mat('Studio - Desk White',(0.94,0.94,0.93,1),roughness=0.25,coat=0.4)
black=L.solid_mat('Studio - Satin Black',(0.02,0.02,0.022,1),roughness=0.35)
steel=L.solid_mat('Studio - Stand Steel',(0.05,0.05,0.055,1),roughness=0.3,metallic=0.8)
grille=L.solid_mat('Studio - Mic Grille',(0.55,0.55,0.57,1),roughness=0.35,metallic=1.0)
cable=L.solid_mat('Studio - Cable Rubber',(0.015,0.015,0.017,1),roughness=0.6)
BC=337.5
# ---- control desk -----------------------------------------------------------------------
DA,DR=BC,18.2; yaw=math.radians(DA)            # desk faces +radial (toward the players and window)
m=L.Mesh('Studio - Desk'); c=P(DA,DR)
def bx(size,dr,dt,z,mat,bev=0.0):
    rad=Vector((math.cos(yaw),math.sin(yaw),0)); tan=Vector((-rad.y,rad.x,0))
    q=c+rad*dr+tan*dt; m.box(size,(q.x,q.y,MF+z),mat,yaw=yaw,bevel=bev)
bx((0.85,2.0,0.04),0,0,0.74,white,0.006)                 # top
for s in (-1,1): bx((0.80,0.04,0.72),0,s*0.96,0.36,white)  # panel legs
bx((0.04,1.9,0.40),-0.38,0,0.52,white)                    # modesty panel
bx((0.30,1.6,0.03),-0.18,0,0.88,white,0.004)              # monitor bridge
for s in (-1,1): bx((0.28,0.04,0.12),-0.18,s*0.78,0.80,white)
m.build(col,uv_scale=1.0,smooth_angle=30)
desk_top=MF+0.76
root,ext=G.import_parts(ROOT+'assets/sketchfab/incoming/mackie_board_1202-vlz_pro_mixer.glb',None,'Studio - Mixer',col,
                        'Mackie Board 1202-VLZ Pro Mixer by thiscosmiccreator (Sketchfab), CC-BY-NC-SA-4.0 (non-commercial)')
s=0.48/max(ext.x,ext.y)
q=c+Vector((math.cos(yaw),math.sin(yaw),0))*0.12
root.matrix_world=Matrix.Translation((q.x,q.y,desk_top))@Matrix.Rotation(yaw-math.pi/2,4,'Z')@Matrix.Scale(s,4)
for k,sd in enumerate((-1,1)):
    root,ext=G.import_parts(ROOT+'assets/sketchfab/incoming/subwoofer_stage_speaker.glb',None,'Studio - Monitor %d'%(k+1),col,
                            'Subwoofer Stage Speaker by Eveston (Sketchfab), CC-BY-4.0')
    s=0.30/ext.z
    rad=Vector((math.cos(yaw),math.sin(yaw),0)); tan=Vector((-rad.y,rad.x,0))
    q=c-rad*0.18+tan*sd*0.72
    root.matrix_world=Matrix.Translation((q.x,q.y,MF+0.895))@Matrix.Rotation(yaw-math.pi/2-sd*math.radians(20),4,'Z')@Matrix.Scale(s,4)
# ---- corner speakers aimed at the bay centre ---------------------------------------------
centre=P(BC,22.5)
spk=[]
for k,(a,r) in enumerate(((BC-17,17.2),(BC+17,17.2),(BC-15,26.2),(BC+15,26.2))):
    nm='Studio - Speaker %d'%(k+1)
    root,ext=G.import_parts(ROOT+'assets/sketchfab/incoming/stage_speaker_-_black.glb',None,nm,col,
                            'Stage Speaker - black by Sousinho (Sketchfab), CC-BY-4.0')
    s=1.15/ext.z
    for step in range(40):
        p=P(a,r)
        face=math.atan2(centre.y-p.y,centre.x-p.x)
        root.matrix_world=Matrix.Translation(p)@Matrix.Rotation(face-math.pi/2,4,'Z')@Matrix.Scale(s,4)
        bpy.context.view_layer.update()
        if clear(root): break
        a+= 0.8 if a<BC else -0.8                       # slide toward the bay centre line
    spk.append(p)
# ---- mic stands -------------------------------------------------------------------------------
def mic_stand(m, base, h, boom_dir, boom_len=0.55, tilt=25):
    for k in range(3):                                   # tripod legs
        t=math.radians(120*k+15); f=base+Vector((math.cos(t)*0.32,math.sin(t)*0.32,0.0))
        top=base+Vector((0,0,0.28)); d=top-f
        m.box((0.018,0.018,d.length),((f+top)/2).to_tuple(),steel,yaw=0)  # coarse; rotated below
    m.cylinder(0.011,h,(base.x,base.y,base.z+h/2),steel,segments=12)
    m.cylinder(0.02,0.05,(base.x,base.y,base.z+h),steel,segments=12)
    e=base+Vector((0,0,h))+boom_dir*boom_len+Vector((0,0,math.sin(math.radians(tilt))*boom_len))
    mid=(base+Vector((0,0,h))+e)/2
    L_=((e-(base+Vector((0,0,h)))).length)
    return e, mid, L_
def tube(mesh, path, radius, mat, seg=10):
    before=mesh._begin(); rings=[]
    for i,p in enumerate(path):
        t=(path[min(i+1,len(path)-1)]-path[max(i-1,0)]).normalized()
        a=Vector((0,0,1)) if abs(t.z)<0.9 else Vector((1,0,0))
        u=t.cross(a).normalized(); v=t.cross(u).normalized()
        rings.append([mesh.bm.verts.new(p+(u*math.cos(2*math.pi*k/seg)+v*math.sin(2*math.pi*k/seg))*radius) for k in range(seg)])
    for a_,b_ in zip(rings,rings[1:]):
        for k in range(seg):
            j=(k+1)%seg
            try: mesh.bm.faces.new((a_[k],b_[k],b_[j],a_[j]))
            except ValueError: pass
    for cap,rev in ((rings[0],True),(rings[-1],False)):
        try: mesh.bm.faces.new(tuple(reversed(cap)) if rev else tuple(cap))
        except ValueError: pass
    return mesh._finish(before, mat)
piano=sum(pts(bpy.data.objects['Studio - Grand Piano']),Vector())/len(pts(bpy.data.objects['Studio - Grand Piano']))
drums=sum(pts(bpy.data.objects['Studio - Drum Kit']),Vector())/len(pts(bpy.data.objects['Studio - Drum Kit']))
vocal=P(BC,22.3)
stands=[('Vocal',vocal,1.45,centre),('Piano',piano+(P(BC,20.5)-piano).normalized()*1.15,1.25,piano),('Drums',drums+(P(BC,20.5)-drums).normalized()*1.0,1.55,drums)]
m=L.Mesh('Studio - Mic Stands'); mic_ends=[]
for label,b,h,look in stands:
    base=Vector((b.x,b.y,MF))
    d=Vector((look.x-base.x,look.y-base.y,0)); d=d.normalized() if d.length>1e-6 else Vector((1,0,0))
    if label=='Vocal': d=-Vector((math.cos(math.radians(BC)),math.sin(math.radians(BC)),0))   # singer faces the desk
    top=base+Vector((0,0,h))
    for k in range(3):
        t=math.radians(120*k+30); f=base+Vector((math.cos(t)*0.30,math.sin(t)*0.30,0.01))
        tube(m,[f,base+Vector((0,0,0.30))],0.009,steel,8)
    tube(m,[base+Vector((0,0,0.28)),top],0.011,steel,10)
    e=top+d*0.55+Vector((0,0,0.18))
    tube(m,[top-d*0.18-Vector((0,0,0.05)),e],0.008,steel,8)                           # boom + counterweight side
    m.cylinder(0.03,0.06,(top.x-d.x*0.2,top.y-d.y*0.2,top.z-0.06),steel,segments=12)
    cap=e+d*0.05
    tube(m,[e,cap+d*0.12],0.021,black,14)                                              # mic body
    m.cylinder(0.026,0.06,(cap.x+d.x*0.15,cap.y+d.y*0.15,cap.z),grille,segments=16)    # capsule/grille
    mic_ends.append(base)
m.build(col,uv_scale=1.0,smooth_angle=40)
# ---- floor cables back to the desk -------------------------------------------------------
m=L.Mesh('Studio - Cables'); random.seed(7)
desk_back=c-Vector((math.cos(yaw),math.sin(yaw),0))*0.1
for k,src in enumerate(mic_ends+spk):
    a=Vector((src.x,src.y,MF+0.006)); b=Vector((desk_back.x,desk_back.y,MF+0.006))+Vector((random.uniform(-0.6,0.6),random.uniform(-0.3,0.3),0))
    n=24; path=[]
    side=Vector((-(b-a).y,(b-a).x,0)).normalized()
    for i in range(n+1):
        t=i/n; p=a.lerp(b,t)+side*math.sin(t*math.pi*2+k)*0.12*math.sin(t*math.pi)
        path.append(p)
    tube(m,path,0.005,cable,8)
m.build(col,uv_scale=1.0,smooth_angle=40)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('STUDIO ok speakers at',[ (round(math.degrees(math.atan2(p.y-CY,p.x-CX))%360,1), round(math.hypot(p.x-CX,p.y-CY),1)) for p in spk])
