"""Standing laptop stations moved to the window end of the thrust pipe, rebuilt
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

wipe((' - Standing Desk','Art on Pipe - ','Art on Pipe Wall - '))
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

# ---- standing laptop stations ----------------------------------------------
# tag, collection, pipe bearing at the room's LOWER-bearing edge, deck, window r
STATIONS=[('Bedroom One','Bedroom One', 44.87, LD, 26.08),
          ('Bedroom Two','Bedroom Two',224.87, LD, 26.08),
          ('Lounge',     'Lounge',       89.87, LD, 26.08),
          ('Master Suite','01 - Master Suite', 359.87, MF, 29.30),
          ('Library',    'Library and Media',269.87, LD, 26.08)]
for tag, colname, axis, Z, r_window in STATIONS:
    col=bpy.data.collections.get(colname)
    if not col: continue
    ZT=Z+1.04
    r_desk=None
    for r in [r_window-2.3-0.25*k for k in range(0,26)]:
        if surf(r, ZT, axis, +1): r_desk=r; break
    if r_desk is None:
        R['stations'].append({'tag':tag,'built':False}); continue
    pts=[]
    r=r_desk-1.0
    while r<=r_desk+1.0+1e-6:
        s=surf(r, ZT, axis, +1)
        if s: pts.append(s[0])
        r+=0.06
    for _ in range(3):
        if len(pts)>2:
            pts=[pts[0]]+[(pts[i-1]+pts[i]*2.0+pts[i+1])/4.0 for i in range(1,len(pts)-1)]+[pts[-1]]
    ns=[]
    for i,q in enumerate(pts):
        a=pts[max(0,i-1)]; b=pts[min(len(pts)-1,i+1)]
        t=(b-a)
        t=t.normalized() if t.length>1e-6 else Vector((1.0,0.0))
        nn=Vector((t.y,-t.x))
        rad=Vector((q.x-CX,q.y-CY))
        if nn.dot(Vector((-rad.y,rad.x)))<0: nn=-nn      # away from the pipe
        ns.append(nn)
    if len(pts)<6:
        R['stations'].append({'tag':tag,'built':False}); continue
    m=L.Mesh('%s - Standing Desk'%tag)
    blade(m, pts, ns, 0.56, ZT, deskw)
    mid=len(pts)//2; p=pts[mid]; n=ns[mid]
    yaw=math.atan2(n.y, n.x)
    def at(off, dz=0.0, lat=0.0):
        t=Vector((-n.y, n.x))
        q=p+n*off+t*lat
        return (q.x, q.y, ZT+dz)
    # monitor backed onto the pipe, screen looking out at the person
    mo=at(0.10, 0.44)
    m.box((0.05,1.06,0.58),(mo[0],mo[1],mo[2]), screen, yaw=yaw, bevel=0.01)
    st=at(0.10, 0.08)
    m.box((0.12,0.22,0.16),(st[0],st[1],st[2]), alu, yaw=yaw)
    # laptop, keyboard, mouse for someone standing at the blade
    lp=at(0.30, 0.009, -0.44)                     # laptop, closed and docked
    m.box((0.25,0.35,0.018),(lp[0],lp[1],lp[2]), alu, yaw=yaw+0.30, bevel=0.004)
    kb=at(0.36, 0.011)
    m.box((0.15,0.44,0.017),(kb[0],kb[1],kb[2]), deskw, yaw=yaw, bevel=0.004)
    mp=at(0.36, 0.003, 0.36)
    m.box((0.20,0.26,0.004),(mp[0],mp[1],mp[2]), screen, yaw=yaw)
    ms=at(0.36, 0.024, 0.36)
    m.box((0.06,0.10,0.032),(ms[0],ms[1],ms[2]), deskw, yaw=yaw, bevel=0.013)
    m.build(col, uv_scale=1.0, smooth_angle=35)
    stand=p+n*0.80
    R['stations'].append({'tag':tag,'built':True,'blade_mm':int(THICK*1000),
                          'desk_r':round(r_desk,2),
                          'stand_bearing':round(math.degrees(math.atan2(stand.y-CY,stand.x-CX))%360,2),
                          'faces':'the thrust pipe','window_side':'left'})

# ---- the famous works, on the flat wall above each thrust pipe --------------
# Each pier is flanked by a full-height radial wall (Lower Deck - Pipe Partition
# 01..08, r 13.6 to 21.3). The duct climbs away outboard behind that wall, so the
# clear area is bounded below by the duct's top edge and above by the ceiling.
# For each work the largest rectangle of its own aspect ratio is fitted into that
# clear area, so portrait pieces run tall near the core and landscape pieces run
# wide, each as big as the wall will take.
MAN=json.load(open(ROOT+'recovery_review/artworks.json'))
MAN=[m for m in MAN if m.get('ok')]
BAYS=[(22.5,'Bathroom Forward'),(67.5,'Bedroom One'),(112.5,'Lounge'),(157.5,'Kitchen'),
      (202.5,'Bathroom Aft'),(247.5,'Bedroom Two'),(292.5,'Library and Media'),
      (337.5,'Laundry and Utility')]
FLOOR=LD; CEIL=-12.334
R_IN, R_OUT = 13.85, 21.15
M_TOP, M_DUCT, M_END = 0.12, 0.10, 0.12
Z_MIN = FLOOR+0.70                 # nothing hangs lower than this

bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()

def wall_hit(C, side, r, z):
    a=math.radians(C)
    start=Vector((CX+r*math.cos(a), CY+r*math.sin(a), z))
    d=Vector((-math.sin(a), math.cos(a), 0.0))*side
    step=start.copy(); travelled=0.0
    while travelled<9.0:
        h,l,n,fi,ob,mw=bpy.context.scene.ray_cast(dg, step, d, distance=9.0-travelled)
        if not h: return None
        if 'Pipe Partition' in ob.name: return l, n
        travelled=(l-start).length+0.02; step=start+d*travelled
    return None

idx=0
for C, room in BAYS:
    col=bpy.data.collections.get(room) or bpy.context.scene.collection
    for side in (-1, +1):
        if idx>=len(MAN): break
        work=MAN[idx]
        ref=wall_hit(C, side, 16.3, -13.3)
        if ref is None: continue
        loc, nrm = ref
        n2=Vector((nrm.x, nrm.y))
        if n2.length<1e-4: continue
        n2.normalize()
        room_dir=Vector((CX,CY))+Vector((math.cos(math.radians(C)),math.sin(math.radians(C))))*16.3-Vector((loc.x,loc.y))
        if n2.dot(room_dir)<0: n2=-n2          # face back into the room
        b_face=math.degrees(math.atan2(loc.y-CY, loc.x-CX))
        yaw=math.atan2(n2.y, n2.x)

        def face_pt(r, z, out=0.06):
            a=math.radians(b_face)
            q=Vector((CX+r*math.cos(a), CY+r*math.sin(a)))+n2*out
            return Vector((q.x, q.y, z))

        # profile of the clear wall: the top of the duct (or the floor), plus a
        # check that nothing in the room is standing in front of that stretch
        rs=[R_IN+0.10*k for k in range(int((R_OUT-R_IN)/0.10)+1)]
        base={}
        for r in rs:
            h,l,n,fi,ob,mw=bpy.context.scene.ray_cast(dg, face_pt(r, CEIL-0.04),
                                                      Vector((0,0,-1)), distance=CEIL-FLOOR)
            z0=l.z if h else FLOOR
            h2,l2,_,_,ob2,_=bpy.context.scene.ray_cast(dg, face_pt(r, CEIL-0.55),
                                                       n2, distance=0.85)
            base[r]= None if h2 else max(z0, FLOOR)
        A=work['aspect']
        best=None
        for si,r0 in enumerate(rs):
            for ei in range(si+2, len(rs)):
                span=rs[si:ei+1]
                if any(base[r] is None for r in span): break
                W=span[-1]-span[0]-2*M_END
                if W<=0.25: continue
                bot=max(max(base[r] for r in span)+M_DUCT, Z_MIN)
                H=(CEIL-M_TOP)-bot
                if H<=0.25: continue
                if W/H > A: W=A*H
                else:       H=W/A
                if W<0.25 or H<0.25: continue
                area=W*H
                if best is None or area>best[0]:
                    best=(area, (span[0]+span[-1])/2.0, bot+H/2.0, W, H)
        if best is None: continue
        _, r_c, z_c, W, H = best
        c=Vector((face_pt(r_c, z_c, 0.05).x, face_pt(r_c, z_c, 0.05).y))
        m=L.Mesh('Art on Pipe Wall - %s'%work['title'])
        m.box((0.055, W+0.11, H+0.11), (c.x, c.y, z_c), frame_mat, yaw=yaw, bevel=0.012)
        cc=Vector((face_pt(r_c, z_c, 0.082).x, face_pt(r_c, z_c, 0.082).y))
        m.box((0.012, W, H), (cc.x, cc.y, z_c), art_mat('Art - %s'%work['title'], work['id']), yaw=yaw)
        m.build(col, uv_scale=1.0, smooth_angle=30)
        R['art'].append({'work':work['title'],'orientation':work['orientation'],
                         'bay':C,'room':room,'r':round(r_c,2),'z':round(z_c,2),
                         'w_m':round(W,2),'h_m':round(H,2),'px':'%dx%d'%(work['w'],work['h']),
                         'note':work.get('note')})
        idx+=1

bpy.context.view_layer.update()
with open(ROOT+'recovery_review/desks_and_art.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('DESKS+ART OK', len(R['stations']), len(R['art']))
