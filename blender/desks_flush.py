"""(round 4: blades are one clean circular arc)\nStanding laptop stations moved to the window end of the thrust pipe, rebuilt
as 22 mm blades, plus the famous works hung on the empty walls above the pipes.

The station sits on the flank of the pipe at the room's lower-bearing edge, so a
person standing at it faces the pipe with the window on their left, exactly as
asked, while staying inside their own bay. The monitor is backed onto the pipe;
the keyboard, mouse and laptop are on the blade in front of it.
"""
import bpy, math, json, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import interior_lib as L
CX,CY=0.923723,0.925320
HULL='Airship - Complete Exterior'
LD=-15.3934+0.020
MF=-12.209
R={'stations':[], 'art':[]}

deskw = L.solid_mat('Desk - Blade White', (0.96,0.96,0.95,1), roughness=0.10, coat=0.85)
screen= L.solid_mat('Desk - Screen', (0.035,0.035,0.04,1), roughness=0.22)
alu   = L.solid_mat('Desk - Anodised', (0.72,0.73,0.75,1), roughness=0.30, metallic=1.0)
frame_mat=L.solid_mat('Art - Understated Frame', (0.22,0.19,0.16,1), roughness=0.34, coat=0.25)

WORKS=[('Mona Lisa','mona_lisa'),('The Starry Night','starry_night'),
       ('The Scream','the_scream'),('Girl with a Pearl Earring','girl_pearl'),
       ('The Kiss','the_kiss'),('The Birth of Venus','birth_of_venus'),
       ('Guernica','guernica'),('The Persistence of Memory','persistence'),
       ('American Gothic','american_gothic'),('The Night Watch','night_watch'),
       ('Las Meninas','las_meninas'),('The Great Wave off Kanagawa','great_wave'),
       ('Water Lilies','water_lilies'),('The Creation of Adam','creation_of_adam'),
       ('Nighthawks','nighthawks'),('Waterfall (M.C. Escher)','escher_waterfall')]

def art_mat(name, png):
    m=bpy.data.materials.get(name)
    if m: bpy.data.materials.remove(m)
    m=bpy.data.materials.new(name); m.use_nodes=True
    nt=m.node_tree; nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial'); b=nt.nodes.new('ShaderNodeBsdfPrincipled')
    t=nt.nodes.new('ShaderNodeTexImage')
    t.image=bpy.data.images.load(ROOT+'textures/art/'+png+'.png', check_existing=True)
    b.inputs['Roughness'].default_value=0.62
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    return m

def wipe(prefixes):
    for nm in list(bpy.data.objects.keys()):
        o=bpy.data.objects.get(nm)
        if o is None or o.parent is not None: continue
        if any(nm.startswith(p) or nm.endswith(p) for p in prefixes):
            if o.get('polyhaven_asset'): L.remove_hierarchy(nm)
            else: bpy.data.objects.remove(o, do_unlink=True)

wipe((' - Standing Desk',))
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()

def flank_face(r, z, axis, side, span=15.0, step=0.2):
    """Bearing of the pipe surface on the `side` flank (+1 = higher bearings)."""
    for k in range(int(span/step)+1):
        b=axis+side*(span-k*step)
        a=math.radians(b); p=Vector((CX+r*math.cos(a), CY+r*math.sin(a), z))
        t=Vector((-math.sin(a), math.cos(a), 0.0))*(-side)
        hit,loc,n,i,ob,mw=bpy.context.scene.ray_cast(dg,p,t,distance=r*math.radians(step)*1.8)
        if hit and ob.name.startswith(HULL): return b
    return None

def surf(r, z, axis, side):
    b=flank_face(r, z, axis, side)
    if b is None: return None
    a=math.radians(b)
    p=Vector((CX+r*math.cos(a), CY+r*math.sin(a)))
    n=Vector((-math.sin(a), math.cos(a)))*side          # away from the pipe
    return p, n

THICK=0.022; LIP=THICK/2.0
def section(D, cove):
    s=[(0.0,0.0),(D-LIP,0.0)]
    for k in range(1,9):
        th=math.radians(90.0-k*(180.0/8))
        s.append((D-LIP+LIP*math.cos(th), -LIP+LIP*math.sin(th)))
    c=min(cove, max(0.02, D-LIP*2.2))
    s.append((c, -THICK))
    for k in range(1,9):
        th=math.radians(90.0+k*(90.0/8))
        s.append((c+c*math.cos(th), -THICK-c+c*math.sin(th)))
    return s

def blade(mesh, pts, ns, D, z_top, mat, cove=0.16, taper=0.22):
    before=mesh._begin(); rings=[]
    for i,(p,n) in enumerate(zip(pts,ns)):
        s=i/(len(pts)-1.0)
        f=min(1.0, s/taper, (1.0-s)/taper)              # tapers away at both ends
        d=max(LIP*2.4, D*f)
        sec=section(d, cove)
        rings.append([mesh.bm.verts.new((p.x+n.x*o, p.y+n.y*o, z_top+dz)) for o,dz in sec])
    for i in range(len(rings)-1):
        u,v=rings[i],rings[i+1]
        for k in range(len(u)):
            j=(k+1)%len(u)
            try: mesh.bm.faces.new((u[k],v[k],v[j],u[j]))
            except ValueError: pass
    for cap,rev in ((rings[0],True),(rings[-1],False)):
        try: mesh.bm.faces.new(tuple(reversed(cap)) if rev else tuple(cap))
        except ValueError: pass
    return mesh._finish(before, mat)

# ---- (issue #24) desks flush to the thrust pipe, front edge one clean arc -----------------
def pipe_pt(r, z, axis):
    """Pipe flank point at radius r: horizontal ray from inside the room toward the pipe (lower bearing)."""
    b0=axis+9.0; a=math.radians(b0)
    p=Vector((CX+r*math.cos(a), CY+r*math.sin(a), z))
    t=-Vector((-math.sin(a), math.cos(a), 0.0))            # toward decreasing bearing
    hit,loc,n,i,ob,mw=bpy.context.scene.ray_cast(dg,p,t,distance=r*math.radians(12.0))
    if hit and ob.name.startswith(HULL): return Vector((loc.x,loc.y))
    return None

def blade_var(mesh, pts, ns, Ds, z_top, mat, cove=0.16, taper=0.10):
    before=mesh._begin(); rings=[]
    for i,(p,n,D) in enumerate(zip(pts,ns,Ds)):
        s=i/(len(pts)-1.0)
        f=math.sin(math.pi*s)**0.6                       # issue #25: crescent, meets the pipe smoothly
        d=max(LIP*2.4, D*f)
        sec=section(d, cove)
        rings.append([mesh.bm.verts.new((p.x+n.x*(o-0.004), p.y+n.y*(o-0.004), z_top+dz)) for o,dz in sec])
    for i in range(len(rings)-1):
        u,v=rings[i],rings[i+1]
        for k in range(len(u)):
            j=(k+1)%len(u)
            try: mesh.bm.faces.new((u[k],v[k],v[j],u[j]))
            except ValueError: pass
    for cap,rev in ((rings[0],True),(rings[-1],False)):
        try: mesh.bm.faces.new(tuple(reversed(cap)) if rev else tuple(cap))
        except ValueError: pass
    return mesh._finish(before, mat)

STATIONS=[('Bedroom One','Bedroom One', 44.87, LD, 26.08),
          ('Bedroom Two','Bedroom Two',224.87, LD, 26.08),
          ('Lounge',     'Lounge',       89.87, LD, 26.08),
          ('Master Suite','01 - Master Suite', 359.87, MF, 29.30),
          ('Library',    'Library and Media',269.87, LD, 26.08)]
for tag, colname, axis, Z, r_window in STATIONS:
    col=bpy.data.collections.get(colname)
    if not col: continue
    ZT=Z+1.04
    raw=[]
    r=r_window-3.4
    while r<=r_window-1.2:
        q=pipe_pt(r, ZT-0.03, axis)
        if q: raw.append(q)
        r+=0.05
    if len(raw)<10:
        R['stations'].append({'tag':tag,'built':False,'samples':len(raw)}); continue
    # smooth the back edge lightly (keeps it on the pipe), take the middle 1.9 m
    sm=[]
    for i in range(len(raw)):
        w=raw[max(0,i-2):i+3]; sm.append(sum(w,Vector((0,0)))/len(w))
    mid=len(sm)//2; half=21
    pts=sm[max(0,mid-half):mid+half+1]
    # circle fit for the clean front arc
    xs=[p.x for p in pts]; ys=[p.y for p in pts]; n_=len(pts); mx=sum(xs)/n_; my=sum(ys)/n_
    u=[x-mx for x in xs]; v=[y-my for y in ys]
    Suu=sum(a*a for a in u); Svv=sum(b*b for b in v); Suv=sum(a*b for a,b in zip(u,v))
    Suuu=sum(a**3 for a in u); Svvv=sum(b**3 for b in v); Suvv=sum(a*b*b for a,b in zip(u,v)); Svuu=sum(b*a*a for a,b in zip(u,v))
    det=Suu*Svv-Suv*Suv
    uc=(0.5*(Suuu+Suvv)*Svv-0.5*(Svvv+Svuu)*Suv)/det; vc=(0.5*(Svvv+Svuu)*Suu-0.5*(Suuu+Suvv)*Suv)/det
    c=Vector((uc+mx,vc+my)); Rf=math.sqrt(uc*uc+vc*vc+(Suu+Svv)/n_)
    # normals away from the pipe = away from the fitted centre if the pipe is convex toward the room
    probe=pts[len(pts)//2]; room=Vector((CX+ (probe.x-CX)*1.0, CY+(probe.y-CY)*1.0))
    a=math.radians(axis+9.0); roomdir=Vector((-math.sin(a), math.cos(a)))
    sign=1.0 if (probe-c).normalized().dot(roomdir)>0 else -1.0
    ns=[((p-c).normalized()*sign) for p in pts]
    front=Rf+sign*0.56
    Ds=[max(0.30, sign*(front-(p-c).length)) for p in pts]
    m=L.Mesh('%s - Standing Desk'%tag)
    blade_var(m, pts, ns, Ds, ZT, deskw)
    mi=len(pts)//2; p=pts[mi]; n=ns[mi]; yaw=math.atan2(n.y, n.x)
    def at(off, dz=0.0, lat=0.0):
        t=Vector((-n.y, n.x)); q=p+n*off+t*lat; return (q.x, q.y, ZT+dz)
    mo=at(0.10, 0.44); m.box((0.05,1.06,0.58),(mo[0],mo[1],mo[2]), screen, yaw=yaw, bevel=0.01)
    st=at(0.10, 0.08); m.box((0.12,0.22,0.16),(st[0],st[1],st[2]), alu, yaw=yaw)
    lp=at(0.30, 0.009, -0.44); m.box((0.25,0.35,0.018),(lp[0],lp[1],lp[2]), alu, yaw=yaw+0.30, bevel=0.004)
    kb=at(0.36, 0.011); m.box((0.15,0.44,0.017),(kb[0],kb[1],kb[2]), deskw, yaw=yaw, bevel=0.004)
    mp=at(0.36, 0.003, 0.36); m.box((0.20,0.26,0.004),(mp[0],mp[1],mp[2]), screen, yaw=yaw)
    ms=at(0.36, 0.024, 0.36); m.box((0.06,0.10,0.032),(ms[0],ms[1],ms[2]), deskw, yaw=yaw, bevel=0.013)
    m.build(col, uv_scale=1.0, smooth_angle=35)
    R['stations'].append({'tag':tag,'built':True,'samples':len(raw),'depth_min':round(min(Ds),2),'depth_max':round(max(Ds),2)})

bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('DESKS OK', R['stations'])
