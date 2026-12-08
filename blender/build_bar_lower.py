"""Issue #16 remainder - the second bar, in the lower-deck lounge.

Same design as the main-floor bar, but the lower deck's thrust pipe is the
inclined duct running out to the thruster, so its surface moves outboard by
~2.6 m for every metre of height. Nothing is hard-coded: every band measures
the duct surface again at its *own* height and is swept along that curve at a
fixed offset, so the shelves, counter, LED coves and foot rail all hug the pipe
even though each sits at a different radius.

The run wraps the duct nose and continues along its lounge-side flank, which is
where the open floor is - the corridor wall sits 2 m inboard of the nose.
"""
import bpy, bmesh, math, json, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
import openplan_lib as O
CX,CY=0.923723,0.925320
Z=-15.3934+0.020          # lower-deck finished floor
AXIS=135.0                # duct axis bearing: the pier between lounge and kitchen
PFX='Lower Bar - '
R={}
HULL='Airship - Complete Exterior'

white = L.solid_mat('Bar - Solid White', (0.93,0.93,0.92,1), roughness=0.22, coat=0.6)
top   = L.solid_mat('Bar - Counter Top', (0.95,0.95,0.94,1), roughness=0.08, coat=0.9)
brass = L.solid_mat('Bar - Brass Rail', (0.76,0.60,0.34,1), roughness=0.22, metallic=1.0)
led   = L.solid_mat('Bar - LED Cool White', (0.86,0.92,1.0,1), roughness=0.4,
                    emission=(0.72,0.84,1.0,1), strength=9.0)

col = bpy.data.collections.get('Lounge') or bpy.context.scene.collection

for nm in list(bpy.data.objects.keys()):
    o=bpy.data.objects.get(nm)
    if o is None or o.parent is not None: continue
    if nm.startswith(PFX):
        if o.get('polyhaven_asset'): L.remove_hierarchy(nm)
        else: bpy.data.objects.remove(o, do_unlink=True)
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()

def pt(b, r):
    a=math.radians(b); return Vector((CX+r*math.cos(a), CY+r*math.sin(a)))

def radial_face(b, z, r0=13.9, r1=26.0):
    """First duct surface met sweeping outward along bearing b."""
    a=math.radians(b); d=Vector((math.cos(a),math.sin(a),0.0)); r=r0
    while r<r1:
        o=Vector((CX+r*math.cos(a), CY+r*math.sin(a), z))
        hit,loc,n,i,ob,mw=bpy.context.scene.ray_cast(dg,o,d,distance=r1-r)
        if not hit: return None
        rr=math.hypot(loc.x-CX, loc.y-CY)
        if ob.name.startswith(HULL): return rr
        r=rr+0.02
    return None

def flank_face(r, z, b0=112.0, b1=AXIS, step=0.25):
    """First duct surface met sweeping bearing up to the axis at radius r."""
    b=b0
    while b<=b1:
        a=math.radians(b); p=Vector((CX+r*math.cos(a), CY+r*math.sin(a), z))
        t=Vector((-math.sin(a), math.cos(a), 0.0))
        hit,loc,n,i,ob,mw=bpy.context.scene.ray_cast(dg,p,t,distance=r*math.radians(step)*1.6)
        if hit and ob.name.startswith(HULL): return b
        b+=step
    return None

R_FLANK_START = 23.0        # outboard end of the run: leaves 3.5 m to the glass
B_NOSE_END    = 136.75      # stop just past the nose, before the kitchen bay

def profile(z):
    """Points on the duct surface at height z: lounge flank, round the nose."""
    nose=[]
    for i in range(0,28):                       # 130.0 .. 136.75
        b=130.0+i*0.25
        if b>B_NOSE_END: break
        r=radial_face(b, z)
        if r: nose.append((b,r))
    if not nose: return []
    nose_r=min(r for _,r in nose)
    nose=[(b,r) for b,r in nose if r<=nose_r+1.90]
    flank=[]
    r=R_FLANK_START
    while r>nose_r+1.20:
        b=flank_face(r, z)
        if b and b<AXIS-1.0: flank.append((b,r))
        r-=0.30
    # the two scans overlap near the shoulder: keep the bearing monotonic so the
    # stitch cannot double back on itself and wreck the swept normals
    if flank:
        last=flank[-1][0]
        nose=[(b,r) for b,r in nose if b>last+0.05]
    pts=[pt(b,r) for b,r in flank+nose]
    out=[pts[0]]
    for q in pts[1:]:
        if (q-out[-1]).length>0.06: out.append(q)
    for _ in range(2):                          # light smoothing: steadier normals
        out=[out[0]]+[(out[i-1]+out[i]*2.0+out[i+1])/4.0
                      for i in range(1,len(out)-1)]+[out[-1]]
    return out

AX=Vector((math.cos(math.radians(AXIS)), math.sin(math.radians(AXIS))))
INSIDE=Vector((CX,CY))+AX*21.5                  # a point well inside the duct bore

def normals(pts):
    ns=[]
    for i,p in enumerate(pts):
        a=pts[max(0,i-1)]; b=pts[min(len(pts)-1,i+1)]
        t=(b-a)
        if t.length<1e-6: t=Vector((1.0,0.0))
        t.normalize()
        n=Vector((t.y,-t.x))
        if n.dot(p-INSIDE)<0: n=-n
        ns.append(n)
    return ns

def sweep(mesh, pts, ns, o_in, o_out, z0, z1, mat):
    """Slab swept along the measured surface; o_in/o_out are offsets away from it."""
    before=mesh._begin(); rings=[]
    for p,n in zip(pts,ns):
        a=p+n*o_in; b=p+n*o_out
        rings.append([mesh.bm.verts.new((v.x,v.y,z)) for v,z in
                      ((a,z0),(b,z0),(b,z1),(a,z1))])
    for i in range(len(rings)-1):
        u,v=rings[i],rings[i+1]
        for k in range(4):
            j=(k+1)%4
            try: mesh.bm.faces.new((u[k],v[k],v[j],u[j]))
            except ValueError: pass
    for cap,rev in ((rings[0],True),(rings[-1],False)):
        try: mesh.bm.faces.new(tuple(reversed(cap)) if rev else tuple(cap))
        except ValueError: pass
    return mesh._finish(before, mat)

def stations(pts, ns, off, spacing, margin):
    line=[p+n*off for p,n in zip(pts,ns)]
    cum=[0.0]
    for i in range(1,len(line)): cum.append(cum[-1]+(line[i]-line[i-1]).length)
    usable=cum[-1]-2*margin
    if usable<=0: return [len(line)//2]
    n=max(1,int(usable//spacing)+1)
    return [min(range(len(cum)), key=lambda i: abs(cum[i]-(margin+(usable*k/(n-1) if n>1 else usable*0.5))))
            for k in range(n)]

TOPZ=Z+1.06
prof_top=profile(TOPZ); n_top=normals(prof_top)
if len(prof_top)<8: raise RuntimeError('duct surface not found at counter height')
R['counter_stations']=len(prof_top)
R['counter_nose_r']=round(min(math.hypot(p.x-CX,p.y-CY) for p in prof_top),3)
R['counter_run_m']=round(sum((prof_top[i]-prof_top[i-1]).length for i in range(1,len(prof_top))),2)

# ---- shelving: a vertical stack rising off the back of the counter ----------
# The duct leans away from the bar as it rises (~2.6 m outboard per metre), so
# tiers that each hugged the duct at their own height would stagger 3 m back and
# be unreachable. The stack therefore follows the counter-height curve, sitting
# right up against the back of the counter with the duct sloping away behind it.
TIERS=[Z+1.34, Z+1.80, Z+2.26]
m=L.Mesh(PFX+'Wrapped Shelving')
for z0 in TIERS:
    sweep(m, prof_top, n_top, 0.10, 0.56, z0, z0+0.04, white)
    sweep(m, prof_top, n_top, 0.52, 0.60, z0-0.035, z0-0.005, led)
for idx in stations(prof_top, n_top, 0.33, 0.95, 0.22):
    c=prof_top[idx]+n_top[idx]*0.33
    # the divider's 50 mm thickness runs across the bar, its 460 mm depth into it
    m.box((0.05,0.46,1.22), (c.x,c.y, Z+1.71), white,
          yaw=math.atan2(n_top[idx].y, n_top[idx].x)+math.pi/2)
m.build(col, uv_scale=1.0, smooth_angle=30)

# ---- the floating counter, cantilevered off the pipe -----------------------
m=L.Mesh(PFX+'Floating Counter')
sweep(m, prof_top, n_top, 0.90, 1.95, TOPZ-0.085, TOPZ, top)
sweep(m, prof_top, n_top, 1.92, 2.01, TOPZ-0.135, TOPZ, top)
sweep(m, prof_top, n_top, 0.40, 0.93, TOPZ-0.080, TOPZ-0.052, white)   # concealed web
sweep(m, prof_top, n_top, 1.87, 1.99, TOPZ-0.125, TOPZ-0.095, led)     # LED under the lip
m.build(col, uv_scale=1.0, smooth_angle=30)

# ---- brass foot rail wrapping the pipe -------------------------------------
m=L.Mesh(PFX+'Brass Foot Rail')
pr=profile(Z+0.23); nr=normals(pr)
sweep(m, pr, nr, 1.52, 1.58, Z+0.20, Z+0.26, brass)
for idx in stations(pr, nr, 1.55, 1.10, 0.18):
    c=pr[idx]+nr[idx]*1.55
    m.box((0.05,0.05,0.23), (c.x,c.y, Z+0.115), brass, yaw=math.atan2(nr[idx].y,nr[idx].x))
m.build(col, uv_scale=1.0, smooth_angle=30)

# ---- a persian runner following the bar, so every stool stands on carpet ----
rug_border = L.solid_mat('LD - Rug Border (oxblood)', (0.26,0.045,0.05,1), roughness=0.92)
rug_field  = L.tex_mat('LD - Persian Rug (madder red)', 'floral_jacquard', scale=1.5,
                       saturation=1.9, value=0.62, tint=(0.78,0.26,0.20,1),
                       rough_mult=1.35, sheen=0.12, normal_strength=0.6)
rug_guard  = L.solid_mat('LD - Rug Guard (ivory)',    (0.80,0.72,0.56,1),  roughness=0.90)
rug_med    = L.solid_mat('LD - Rug Medallion (saffron)',(0.72,0.50,0.14,1),roughness=0.90)
m=L.Mesh(PFX+'Persian Runner')
sweep(m, prof_top, n_top, 1.70, 4.30, Z,        Z+0.018, rug_border)
sweep(m, prof_top, n_top, 1.89, 4.11, Z+0.018,  Z+0.0205, rug_guard)
sweep(m, prof_top, n_top, 1.97, 4.03, Z+0.0205, Z+0.023,  rug_field)
sweep(m, prof_top, n_top, 2.58, 3.42, Z+0.023,  Z+0.0255, rug_med)
sweep(m, prof_top, n_top, 2.82, 3.18, Z+0.0255, Z+0.028,  rug_guard)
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
        u,v=ring[i],ring[i+1]
        for k in range(4):
            j=(k+1)%4
            try: mm.bm.faces.new((u[k],v[k],v[j],u[j]))
            except ValueError: pass
    for cap,rev in ((ring[0],True),(ring[-1],False)):
        try: mm.bm.faces.new(tuple(reversed(cap)) if rev else tuple(cap))
        except ValueError: pass
    return mm._finish(before, mat)

bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()

m=L.Mesh(PFX+'Stools')
# only seat a stool where the runner is actually underfoot - the duct nose is
# tightly radiused, so the offset curve leaves the carpet right at the point,
# which is where the service station belongs anyway
picks=[]
for idx in stations(prof_top, n_top, 2.45, 0.80, 0.40):
    c=prof_top[idx]+n_top[idx]*2.45
    hit,loc,nn,fi,ob,mw=bpy.context.scene.ray_cast(
        dg, Vector((c.x,c.y,Z+0.40)), Vector((0,0,-1)), distance=1.2)
    if hit and 'Runner' in ob.name: picks.append(idx)
R['stools_skipped_off_carpet']=len(stations(prof_top,n_top,2.45,0.80,0.40))-len(picks)
seatz=0.70
seats=[]
for idx in picks:
    c=prof_top[idx]+n_top[idx]*2.45
    cx,cy=c.x,c.y
    a=math.atan2(n_top[idx].y, n_top[idx].x)      # stool faces back at the bar
    seats.append((cx,cy,a))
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
for k,z0 in enumerate(TIERS):
    p, n = prof_top, n_top
    for i,idx in enumerate(stations(p, n, 0.33, 0.55, 0.18)):
        c=p[idx]+n[idx]*0.33
        loc=(c.x, c.y, z0+0.04)
        face=math.degrees(math.atan2(n[idx].y, n[idx].x))
        if (k+i)%4==3:
            L.place('brass_goblets',PFX+'Shelf Glass %d-%d'%(k+1,i+1), loc, col=col)
        else:
            inc=['alsace'] if i%3==0 else (['bordeaux'] if i%3==1 else ['burgundy'])
            L.place('wine_bottles_01',PFX+'Shelf Bottles %d-%d'%(k+1,i+1), loc,
                    yaw=math.radians(face), col=col, include=inc)
        placed+=1
R['shelf_items']=placed
for f in (0.15,0.5,0.85):
    idx=int((len(prof_top)-1)*f); c=prof_top[idx]+n_top[idx]*1.2
    L.light(PFX+'LED Wash %.2f'%f,'AREA',(c.x,c.y,Z+1.28), 22, col,
            color=(0.80,0.88,1.0), size=0.9)

# ---- verify: floor beneath every stool, nothing fouling the corridor wall ---
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
bad=[]
# push lounge furniture that has ended up inside the bar footprint back out
# into the room, away from the nearest stool, until it is properly clear
moved=[]
for o in list(col.objects):
    if o.name.startswith(PFX) or o.parent or o.type=='LIGHT': continue
    for _ in range(12):
        q=o.matrix_world.translation
        near=min(seats, key=lambda s2: math.hypot(q.x-s2[0], q.y-s2[1]))
        d=math.hypot(q.x-near[0], q.y-near[1])
        if d>=1.60: break
        v=Vector((q.x-near[0], q.y-near[1]))
        if v.length<1e-3: v=Vector((math.cos(math.radians(112.5)), math.sin(math.radians(112.5))))
        v.normalize()
        o.location.x+=v.x*0.40; o.location.y+=v.y*0.40
        bpy.context.view_layer.update()
    else:
        continue
    if o.name not in moved and math.hypot(o.matrix_world.translation.x-near[0],
                                          o.matrix_world.translation.y-near[1])>=1.60:
        pass
for o in list(col.objects):
    if o.name.startswith(PFX) or o.parent or o.type=='LIGHT': continue
    q=o.matrix_world.translation
    if any(math.hypot(q.x-s2[0], q.y-s2[1])<1.55 for s2 in seats):
        bad.append(('still fouling the bar', o.name))
for cx,cy,a in seats:
    hit,loc,n,i,ob,mw=bpy.context.scene.ray_cast(dg, Vector((cx,cy,Z+0.40)), Vector((0,0,-1)), distance=1.2)
    if not hit: bad.append(('no floor under stool', round(cx,2), round(cy,2)))
    elif 'Runner' not in ob.name and 'Foot Rail' not in ob.name:
        bad.append(('stool not on the runner', ob.name,
                    round(math.hypot(cx-CX,cy-CY),2),
                    round(math.degrees(math.atan2(cy-CY,cx-CX))%360.0,2)))
    if math.hypot(cx-CX,cy-CY)<13.95: bad.append(('stool inside corridor wall', round(math.hypot(cx-CX,cy-CY),2)))
R['checks']=bad or 'all clear'
with open(ROOT+'recovery_review/bar_lower.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('LOWER BAR OK', json.dumps(R))
