"""Issue #25 music studio: speakers fully in the bay corners; cables wind lazily to the desk and plug into
the soundboard; better mic stands (tripod, boom + clutch, SM58-style mic with ball grille); a task chair
at the desk; desk monitors turned round; computer monitor, keyboard and mouse. Re-runnable."""
import bpy, math, sys, random
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320; MF=-12.209; BC=337.5
random.seed(25)
col=bpy.data.collections['09 - Music Studio']
def P(a,r,z=MF): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
for nm in [o.name for o in bpy.data.objects if o.parent is None and o.name.startswith(('Studio - Speaker','Studio - Mic','Studio - Cables','Studio - Chair','Studio - Computer'))]:
    G.remove_tree(nm)
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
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
def lathe(mesh, prof, base, mat, seg=24):
    before=mesh._begin(); rings=[]
    for r,z in prof:
        rings.append([mesh.bm.verts.new(base+Vector((r*math.cos(2*math.pi*k/seg),r*math.sin(2*math.pi*k/seg),z))) for k in range(seg)])
    for a_,b_ in zip(rings,rings[1:]):
        for k in range(seg):
            j=(k+1)%seg
            try: mesh.bm.faces.new((a_[k],b_[k],b_[j],a_[j]))
            except ValueError: pass
    return mesh._finish(before, mat)
def smooth(pts_, n=8):
    out=[]
    P_=[pts_[0]]+pts_+[pts_[-1]]
    for i in range(1,len(P_)-2):
        p0,p1,p2,p3=P_[i-1],P_[i],P_[i+1],P_[i+2]
        for k in range(n):
            t=k/n; t2=t*t; t3=t2*t
            out.append(0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t2+(-p0+3*p1-3*p2+p3)*t3))
    out.append(pts_[-1]); return out
blk=L.solid_mat('Studio - Satin Black',(0.02,0.02,0.022,1),roughness=0.35)
steel=L.solid_mat('Studio - Stand Steel',(0.05,0.05,0.055,1),roughness=0.3,metallic=0.8)
grille=L.solid_mat('Studio - Mic Grille',(0.62,0.62,0.64,1),roughness=0.3,metallic=1.0)
cablem=L.solid_mat('Studio - Cable Rubber',(0.015,0.015,0.017,1),roughness=0.6)
fabric=L.solid_mat('Studio - Chair Mesh Fabric',(0.03,0.03,0.035,1),roughness=0.9)
alu=L.solid_mat('Studio - Chair Alloy',(0.7,0.7,0.72,1),roughness=0.3,metallic=1.0)
screen=L.solid_mat('Desk - Screen',(0.035,0.035,0.04,1),roughness=0.22)
white=L.solid_mat('Studio - Desk White',(0.94,0.94,0.93,1),roughness=0.25,coat=0.4)
# ---- bay corners by ray ------------------------------------------------------------------------
def flank(a_from, r, z, direction):
    """bearing of the pipe flank met going from a_from in `direction` (+1 up, -1 down) at radius r"""
    a=a_from
    for k in range(215):
        a2=a+direction*0.1
        p=P(a,r,z); q=P(a2,r,z)
        h,l,n,i,ob,_=sc.ray_cast(dg,p,(q-p).normalized(),distance=(q-p).length)
        if h and ob.name.startswith('Airship'): return a
        a=a2
    return a
def window_r(a,z=MF+0.8):
    h,l,n,i,ob,_=sc.ray_cast(dg,P(a,20,z),Vector((math.cos(math.radians(a)),math.sin(math.radians(a)),0)),distance=15)
    return math.hypot(l.x-CX,l.y-CY) if h else 29.0
desk=bpy.data.objects['Studio - Desk']; DV=pts(desk); dc=sum(DV,Vector())/len(DV); dtop=max(v.z for v in DV if v.z<MF+0.8)
yaw=math.radians(BC); radv=Vector((math.cos(yaw),math.sin(yaw),0)); tanv=Vector((-radv.y,radv.x,0))
centre=P(BC,22.0)
spk=[]
for k,(side,rsel) in enumerate(((-1,'in'),(1,'in'),(-1,'out'),(1,'out'))):
    rw=window_r(BC+side*14)
    r=17.2 if rsel=='in' else min(rw-0.75,26.4)
    af=flank(BC,r,MF+0.9,side)
    nm='Studio - Speaker %d'%(k+1)
    root,ext=G.import_parts(ROOT+'assets/sketchfab/incoming/stage_speaker_-_black.glb',None,nm,col,'Stage Speaker - black by Sousinho (Sketchfab), CC-BY-4.0')
    s=1.15/ext.z; half=max(ext.x,ext.y)*s*0.72
    a=af-side*math.degrees((half+0.06)/r)
    p=P(a,r); face=math.atan2(centre.y-p.y,centre.x-p.x)
    root.matrix_world=Matrix.Translation(p)@Matrix.Rotation(face-math.pi/2,4,'Z')@Matrix.Scale(s,4)
    spk.append((p,nm))
# ---- desk monitors turned round ---------------------------------------------------------------------
for n in ('Studio - Monitor 1','Studio - Monitor 2'):
    o=bpy.data.objects.get(n)
    if o and not o.get('i25_turn'):
        V=pts(o); c=sum(V,Vector())/len(V)
        o.matrix_world=Matrix.Translation((c.x,c.y,0))@Matrix.Rotation(math.pi,4,'Z')@Matrix.Translation((-c.x,-c.y,0))@o.matrix_world
        o['i25_turn']=True
# ---- computer on the desk --------------------------------------------------------------------------
m=L.Mesh('Studio - Computer')
def at(dr,dt,z): q=dc+radv*dr+tanv*dt; return (q.x,q.y,z)
m.box((0.02,0.62,0.37),at(-0.2,0.0,MF+0.91+0.03+0.2),screen,yaw=yaw,bevel=0.004)
m.box((0.05,0.64,0.39),at(-0.215,0.0,MF+0.91+0.03+0.2),blk,yaw=yaw,bevel=0.006)
m.box((0.03,0.06,0.2),at(-0.24,0.0,MF+0.91+0.1),alu,yaw=yaw)
m.box((0.16,0.22,0.01),at(-0.22,0.0,MF+0.905),alu,yaw=yaw,bevel=0.003)
m.box((0.14,0.44,0.02),at(0.26,-0.62,dtop+0.01),blk,yaw=yaw,bevel=0.004)
m.box((0.11,0.065,0.035),at(0.26,-0.28,dtop+0.018),blk,yaw=yaw,bevel=0.015)
m.build(col,uv_scale=1.0,smooth_angle=30)
mixer=bpy.data.objects.get('Studio - Mixer'); MV=pts(mixer) if mixer else DV
mc=sum(MV,Vector())/len(MV); mix_back=mc-radv*0.22; mix_back.z=max(v.z for v in MV)-0.02
# ---- task chair -------------------------------------------------------------------------------------
m=L.Mesh('Studio - Chair'); cp=dc+radv*0.85; cp.z=MF
for k in range(5):
    t=2*math.pi*k/5; d=Vector((math.cos(t),math.sin(t),0))
    tube(m,[cp+Vector((0,0,0.1)),cp+d*0.32+Vector((0,0,0.06))],0.018,alu,8)
    w=cp+d*0.32; m.cylinder(0.025,0.03,(w.x,w.y,MF+0.03),blk,segments=12)
tube(m,[cp+Vector((0,0,0.1)),cp+Vector((0,0,0.44))],0.025,alu,12)
m.box((0.5,0.5,0.08),(cp.x,cp.y,MF+0.48),fabric,yaw=yaw,bevel=0.03)
bk=cp+radv*0.24
m.box((0.05,0.46,0.55),(bk.x,bk.y,MF+0.86),fabric,yaw=yaw,bevel=0.02)
for sd in (-1,1):
    a_=cp+tanv*sd*0.26; tube(m,[a_+Vector((0,0,0.5)),a_+Vector((0,0,0.68)),a_-radv*0.2+Vector((0,0,0.68))],0.015,blk,8)
m.build(col,uv_scale=1.0,smooth_angle=35)
# ---- mic stands -------------------------------------------------------------------------------------
piano=bpy.data.objects['Studio - Grand Piano']; drums=bpy.data.objects['Studio - Drum Kit']
pc=sum(pts(piano),Vector())/len(pts(piano)); drc=sum(pts(drums),Vector())/len(pts(drums))
stands=[('Vocal',P(BC,22.3),1.5,-radv),('Piano',pc+(P(BC,20.5)-pc).normalized()*1.2,1.3,None),('Drums',drc+(P(BC,20.5)-drc).normalized()*1.05,1.6,None)]
m=L.Mesh('Studio - Mic Stands'); bases=[]
for label,b,h,look in stands:
    base=Vector((b.x,b.y,MF)); tgt=pc if label=='Piano' else drc if label=='Drums' else base+look
    d=Vector((tgt.x-base.x,tgt.y-base.y,0)).normalized()
    hub=base+Vector((0,0,0.32))
    for k in range(3):
        t=2*math.pi*k/3+0.5; f=base+Vector((math.cos(t)*0.34,math.sin(t)*0.34,0.012))
        tube(m,[hub,f],0.009,blk,8); m.cylinder(0.012,0.012,(f.x,f.y,MF+0.006),blk,segments=8)
    tube(m,[hub-Vector((0,0,0.02)),hub+Vector((0,0,0.55))],0.013,blk,12)
    top=base+Vector((0,0,h))
    tube(m,[hub+Vector((0,0,0.55)),top],0.009,steel,10)
    m.cylinder(0.022,0.05,(top.x,top.y,top.z),blk,segments=16)                 # clutch
    e=top+d*0.62+Vector((0,0,0.22)); tail=top-d*0.26-Vector((0,0,0.1))
    tube(m,[tail,e],0.008,blk,8); m.cylinder(0.03,0.07,(tail.x,tail.y,tail.z),blk,segments=16)
    # SM58-style mic pointing down-forward
    md=(d-Vector((0,0,0.45))).normalized(); m0=e+md*0.03
    body=[m0+md*(0.16*k/10) for k in range(11)]
    before=m._begin()
    tube(m,body,0.02,blk,16)
    g=m0+md*0.19
    lathe(m,[(0.0,-0.03),(0.018,-0.028),(0.026,-0.018),(0.03,0),(0.026,0.018),(0.018,0.028),(0.0,0.03)],g,grille,20)
    bases.append(base)
m.build(col,uv_scale=1.0,smooth_angle=40)
# ---- lazy cables to the mixer --------------------------------------------------------------------------
m=L.Mesh('Studio - Cables')
leg=dc+tanv*0.9-radv*0.3
sources=[b for b in bases]+[p for p,_ in spk]
for k,src in enumerate(sources):
    a=Vector((src.x,src.y,MF+0.007)); b=Vector((leg.x,leg.y,MF+0.007))+tanv*random.uniform(-0.05,0.05)
    n=7; ctrl=[a]
    side=Vector((-(b-a).y,(b-a).x,0)).normalized()
    for i in range(1,n):
        t=i/n; p=a.lerp(b,t)+side*random.uniform(-0.55,0.55)*math.sin(t*math.pi)+ (b-a).normalized()*random.uniform(-0.2,0.2)
        p.z=MF+0.007; ctrl.append(p)
    ctrl.append(b)
    path=smooth(ctrl,10)
    # up the desk leg and across the top to the mixer's back
    path+=[Vector((b.x,b.y,MF+0.3)),Vector((b.x,b.y,dtop-0.02)),Vector((b.x,b.y,dtop+0.01)),mix_back+tanv*random.uniform(-0.12,0.12)]
    tube(m,path,0.0045,cablem,8)
m.build(col,uv_scale=1.0,smooth_angle=45)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('STUDIO25 speakers',[ (round(math.degrees(math.atan2(p.y-CY,p.x-CX))%360,1),round(math.hypot(p.x-CX,p.y-CY),1)) for p,_ in spk])
