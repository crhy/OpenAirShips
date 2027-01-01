"""Issue #16 - both bars, rebuilt as thin blades cantilevered off the thrust pipe.

Corrections applied from the walkthrough:
  * the counter and the shelves are slabs no more than 22 mm thick, rounded to a
    narrow lip at the front and blended back into the pipe on a deep cove, not
    the chunky boxes of the first pass
  * every element starts hard against the measured pipe surface
  * the run wraps out along the pipe to finish beside the window, and tapers to
    nothing at the inboard end where the pipe's foot juts out and nobody could
    stand anyway
  * six stools, not sixteen
  * the brass foot rail is 150 mm off the pipe - the pipe is the bar's base
  * the shelves stagger back up the sloping pipe on purpose: the top shelf is
    meant to be hard to reach, that is where the special-occasion bottles live
"""
import bpy, bmesh, math, json, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import interior_lib as L
import openplan_lib as O
CX,CY=0.923723,0.925320
HULL='Airship - Complete Exterior'
R={}

white = L.solid_mat('Bar - Solid White', (0.93,0.93,0.92,1), roughness=0.22, coat=0.6)
top   = L.solid_mat('Bar - Counter Top', (0.95,0.95,0.94,1), roughness=0.08, coat=0.9)
brass = L.solid_mat('Bar - Brass Rail', (0.76,0.60,0.34,1), roughness=0.22, metallic=1.0)
led   = L.solid_mat('Bar - LED Cool White', (0.86,0.92,1.0,1), roughness=0.4,
                    emission=(0.72,0.84,1.0,1), strength=9.0)
rug_border = L.solid_mat('LD - Rug Border (oxblood)', (0.26,0.045,0.05,1), roughness=0.92)
rug_guard  = L.solid_mat('LD - Rug Guard (ivory)',    (0.80,0.72,0.56,1),  roughness=0.90)
rug_med    = L.solid_mat('LD - Rug Medallion (saffron)',(0.72,0.50,0.14,1),roughness=0.90)
rug_field  = L.solid_mat('LD - Rug Field (madder)', (0.40,0.065,0.055,1), roughness=0.92)

THICK = 0.022          # under one inch
LIP   = THICK/2.0
COVE  = 0.34           # radius of the cove where the blade meets the pipe


def build_bar(pfx, Z, axis_bearing, flank_from, r_window, col_name, lounge_side=-1):
    """lounge_side -1 = the room is on the lower-bearing flank, +1 the higher."""
    res={}
    col = bpy.data.collections.get(col_name) or bpy.context.scene.collection
    for nm in list(bpy.data.objects.keys()):
        o=bpy.data.objects.get(nm)
        if o is None or o.parent is not None: continue
        if nm.startswith(pfx):
            if o.get('polyhaven_asset'): L.remove_hierarchy(nm)
            else: bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()

    def pt(b,r):
        a=math.radians(b); return Vector((CX+r*math.cos(a), CY+r*math.sin(a)))

    def radial_face(b, z, r0, r1):
        a=math.radians(b); d=Vector((math.cos(a),math.sin(a),0.0)); r=r0
        while r<r1:
            o=Vector((CX+r*math.cos(a), CY+r*math.sin(a), z))
            hit,loc,n,i,ob,mw=bpy.context.scene.ray_cast(dg,o,d,distance=r1-r)
            if not hit: return None
            rr=math.hypot(loc.x-CX, loc.y-CY)
            if ob.name.startswith(HULL): return rr
            r=rr+0.02
        return None

    def flank_face(r, z, step=0.25):
        span=14.0
        for k in range(int(span/step)+1):
            b=axis_bearing+lounge_side*(span-k*step)
            a=math.radians(b); p=Vector((CX+r*math.cos(a), CY+r*math.sin(a), z))
            t=Vector((-math.sin(a), math.cos(a), 0.0))*(-lounge_side)
            hit,loc,n,i,ob,mw=bpy.context.scene.ray_cast(dg,p,t,distance=r*math.radians(step)*1.6)
            if hit and ob.name.startswith(HULL): return b
        return None

    def profile(z, r_start=None):
        """Surface points at height z, ordered window end -> pipe nose."""
        nose=[]
        for k in range(0,45):
            b=axis_bearing+lounge_side*(6.0-k*0.25)
            if lounge_side*(b-axis_bearing)<-0.5: continue   # stop just past the nose
            r=radial_face(b, z, 11.0, r_window+1.0)
            if r: nose.append((b,r))
        if not nose: return []
        nose_r=min(r for _,r in nose)
        nose=[(b,r) for b,r in nose if r<=nose_r+1.90]
        flank=[]
        r=(r_start if r_start is not None else flank_from)
        while r>nose_r+1.20:
            b=flank_face(r, z)
            if b is not None and lounge_side*(b-axis_bearing)>0.8: flank.append((b,r))
            r-=0.30
        if flank:
            last=flank[-1][0]
            nose=[(b,r) for b,r in nose if lounge_side*(b-last)<-0.05]
        pts=[pt(b,r) for b,r in flank+nose]
        if not pts: return []
        out=[pts[0]]
        for q in pts[1:]:
            if (q-out[-1]).length>0.06: out.append(q)
        for _ in range(2):
            out=[out[0]]+[(out[i-1]+out[i]*2.0+out[i+1])/4.0 for i in range(1,len(out)-1)]+[out[-1]]
        return out

    AX=Vector((math.cos(math.radians(axis_bearing)), math.sin(math.radians(axis_bearing))))
    INSIDE=Vector((CX,CY))+AX*((flank_from+r_window)*0.5)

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

    def section(D, cove):
        """Closed (offset, dz) outline of a blade of depth D: flat top, rounded
        lip, then a cove sweeping back into the pipe face."""
        if D<=LIP*2.2: return None
        s=[(0.0,0.0),(D-LIP,0.0)]
        for k in range(1,9):                      # the rounded lip
            th=math.radians(90.0-k*(180.0/8))
            s.append((D-LIP+LIP*math.cos(th), -LIP+LIP*math.sin(th)))
        c=min(cove, max(0.02, D-LIP*2.2))
        s.append((c, -THICK))
        for k in range(1,9):                      # the cove into the pipe
            th=math.radians(90.0+k*(90.0/8))
            s.append((c+c*math.cos(th), -THICK-c+c*math.sin(th)))
        return s

    def blade(mesh, pts, ns, depth_of, z_top, mat, cove=COVE):
        before=mesh._begin(); rings=[]
        for i,(p,n) in enumerate(zip(pts,ns)):
            sec=section(depth_of(i/(len(pts)-1.0)), cove)
            if sec is None:
                rings.append(None); continue
            rings.append([mesh.bm.verts.new((p.x+n.x*d, p.y+n.y*d, z_top+dz)) for d,dz in sec])
        live=[r for r in rings if r]
        for i in range(len(rings)-1):
            u,v=rings[i],rings[i+1]
            if not u or not v: continue
            for k in range(len(u)):
                j=(k+1)%len(u)
                try: mesh.bm.faces.new((u[k],v[k],v[j],u[j]))
                except ValueError: pass
        for cap,rev in ((live[0],True),(live[-1],False)):
            try: mesh.bm.faces.new(tuple(reversed(cap)) if rev else tuple(cap))
            except ValueError: pass
        return mesh._finish(before, mat)

    def sweep(mesh, pts, ns, o_in, o_out, z0, z1, mat):
        before=mesh._begin(); rings=[]
        for p,n in zip(pts,ns):
            a=p+n*o_in; b=p+n*o_out
            rings.append([mesh.bm.verts.new((v.x,v.y,z)) for v,z in ((a,z0),(b,z0),(b,z1),(a,z1))])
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

    def stations(pts, ns, off_of, spacing, margin, count=None):
        line=[p+n*(off_of(i/(len(pts)-1.0))) for i,(p,n) in enumerate(zip(pts,ns))]
        cum=[0.0]
        for i in range(1,len(line)): cum.append(cum[-1]+(line[i]-line[i-1]).length)
        usable=cum[-1]-2*margin
        if usable<=0: return [len(line)//2]
        n=count if count else max(1,int(usable//spacing)+1)
        return [min(range(len(cum)), key=lambda i: abs(cum[i]-(margin+(usable*k/(n-1) if n>1 else usable*0.5))))
                for k in range(n)]

    TOPZ=Z+1.06
    D_MAX=0.95
    def depth(s):
        """Full depth out by the window, tapering to nothing at the pipe nose."""
        return D_MAX if s<=0.58 else D_MAX*max(0.0, 1.0-(s-0.58)/0.42)

    prof=profile(TOPZ); ns=normals(prof)
    if len(prof)<8: raise RuntimeError('no pipe surface at %.1f deg, z %.2f'%(axis_bearing,TOPZ))
    res['counter_stations']=len(prof)
    res['nose_r']=round(min(math.hypot(p.x-CX,p.y-CY) for p in prof),2)
    res['window_end_r']=round(math.hypot(prof[0].x-CX,prof[0].y-CY),2)
    res['blade_mm']=int(THICK*1000)

    # ---- the counter: one thin blade off the pipe --------------------------
    m=L.Mesh(pfx+'Floating Counter')
    blade(m, prof, ns, depth, TOPZ, top)
    m.build(col, uv_scale=1.0, smooth_angle=34)

    # ---- LED cove tucked under the lip -------------------------------------
    m=L.Mesh(pfx+'Counter LED')
    for i in range(len(prof)-1):
        s=i/(len(prof)-1.0); d=depth(s)
        if d<0.20: continue
        sweep(m, prof[i:i+2], ns[i:i+2], d-0.14, d-0.06, TOPZ-THICK-0.012, TOPZ-THICK-0.002, led)
    m.build(col, uv_scale=1.0, smooth_angle=34)

    # ---- shelves, each hugging the pipe at its own height -------------------
    m=L.Mesh(pfx+'Wrapped Shelving')
    tiers=0
    for k in range(3):
        z0=TOPZ+0.40+k*0.42
        p=profile(z0, r_start=flank_from); n=normals(p)
        if len(p)<8: continue
        tiers+=1
        blade(m, p, n, lambda s: 0.46 if s<=0.70 else 0.46*max(0.0,1.0-(s-0.70)/0.30), z0, white, cove=0.16)
        for i in range(len(p)-1):
            sweep(m, p[i:i+2], n[i:i+2], 0.34, 0.42, z0-THICK-0.012, z0-THICK-0.002, led)
    m.build(col, uv_scale=1.0, smooth_angle=34)
    res['shelf_tiers']=tiers

    # ---- brass foot rail, 150 mm off the pipe -------------------------------
    m=L.Mesh(pfx+'Brass Foot Rail')
    pr=profile(Z+0.23, r_start=flank_from); nr=normals(pr)
    sweep(m, pr, nr, 0.12, 0.18, Z+0.20, Z+0.26, brass)
    for idx in stations(pr, nr, lambda s: 0.15, 1.30, 0.20):
        c=pr[idx]+nr[idx]*0.15
        m.box((0.05,0.05,0.23), (c.x,c.y, Z+0.115), brass, yaw=math.atan2(nr[idx].y,nr[idx].x))
    m.build(col, uv_scale=1.0, smooth_angle=30)
    res['foot_rail_mm_off_pipe']=150

    # ---- persian runner under the seating ----------------------------------
    stool_off=lambda s: depth(s)+0.42
    m=L.Mesh(pfx+'Persian Runner')
    band=lambda a,b: (lambda s: depth(s)*0+a, lambda s: b)
    def runner(o0,o1,z0,z1,mat):
        before=m._begin(); rings=[]
        for i,(p,n) in enumerate(zip(prof,ns)):
            s=i/(len(prof)-1.0)
            base=max(0.30, depth(s))
            a=p+n*(base+o0); b=p+n*(base+o1)
            rings.append([m.bm.verts.new((v.x,v.y,z)) for v,z in ((a,z0),(b,z0),(b,z1),(a,z1))])
        for i in range(len(rings)-1):
            u,v=rings[i],rings[i+1]
            for k in range(4):
                j=(k+1)%4
                try: m.bm.faces.new((u[k],v[k],v[j],u[j]))
                except ValueError: pass
        for cap,rev in ((rings[0],True),(rings[-1],False)):
            try: m.bm.faces.new(tuple(reversed(cap)) if rev else tuple(cap))
            except ValueError: pass
        m._finish(before, mat)
    runner( 0.02, 1.62, Z,        Z+0.018, rug_border)
    runner( 0.14, 1.50, Z+0.018,  Z+0.0205, rug_guard)
    runner( 0.20, 1.44, Z+0.0205, Z+0.023,  rug_field)
    runner( 0.58, 1.06, Z+0.023,  Z+0.0255, rug_med)
    runner( 0.74, 0.90, Z+0.0255, Z+0.028,  rug_guard)
    m.build(col, uv_scale=1.0, smooth_angle=30)

    # ---- six stools --------------------------------------------------------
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
    m=L.Mesh(pfx+'Stools')
    picks=[i for i in stations(prof, ns, stool_off, 0.0, 0.55, count=7)
           if depth(i/(len(prof)-1.0))>0.55]
    seats=[]; seatz=0.70
    for idx in picks:
        c=prof[idx]+ns[idx]*stool_off(idx/(len(prof)-1.0))
        cx,cy=c.x,c.y; a=math.atan2(ns[idx].y, ns[idx].x)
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
    res['stools']=len(picks)

    # ---- stock the staggered shelves ---------------------------------------
    placed=0
    for k in range(3):
        z0=TOPZ+0.40+k*0.42
        p=profile(z0, r_start=flank_from); n=normals(p)
        if len(p)<8: continue
        for i,idx in enumerate(stations(p, n, lambda s: 0.24, 0.52, 0.22)):
            if 0.46*(1.0 if idx/(len(p)-1.0)<=0.70 else 0.0)<0.2: continue
            c=p[idx]+n[idx]*0.24
            loc=(c.x, c.y, z0)
            face=math.atan2(n[idx].y, n[idx].x)
            if (k+i)%4==3:
                L.place('brass_goblets',pfx+'Shelf Glass %d-%d'%(k+1,i+1), loc, col=col)
            else:
                inc=['alsace'] if i%3==0 else (['bordeaux'] if i%3==1 else ['burgundy'])
                L.place('wine_bottles_01',pfx+'Shelf Bottles %d-%d'%(k+1,i+1), loc,
                        yaw=face, col=col, include=inc)
            placed+=1
    res['shelf_items']=placed

    for f in (0.15,0.5,0.82):
        idx=int((len(prof)-1)*f); c=prof[idx]+ns[idx]*0.9
        L.light(pfx+'LED Wash %.2f'%f,'AREA',(c.x,c.y,TOPZ+0.22), 22, col,
                color=(0.80,0.88,1.0), size=0.9)

    # ---- push stray furniture out of the bar footprint ---------------------
    bpy.context.view_layer.update()
    for o in list(col.objects):
        if o.name.startswith(pfx) or o.parent or o.type=='LIGHT': continue
        for _ in range(12):
            q=o.matrix_world.translation
            near=min(seats, key=lambda s2: math.hypot(q.x-s2[0], q.y-s2[1]))
            if math.hypot(q.x-near[0], q.y-near[1])>=1.55: break
            v=Vector((q.x-near[0], q.y-near[1]))
            if v.length<1e-3: v=Vector((1.0,0.0))
            v.normalize()
            o.location.x+=v.x*0.40; o.location.y+=v.y*0.40
            bpy.context.view_layer.update()
    return res


# xa16: cut the old 247.5-deg counter slab out of the zone mesh before the new
# bars go up (same cut build_bar_issue16.py made, kept so the old counter does
# not survive next to the new wrap).
zm = bpy.data.objects.get('Bar Lounge')
if zm:
    OLD = L.P(247.5, 27.1, -12.209)
    bm = bmesh.new(); bm.from_mesh(zm.data); bm.faces.ensure_lookup_table()
    mw = zm.matrix_world

    def doomed_face(f):
        c = mw @ f.calc_center_median()
        if not (-12.209 - 0.05 < c.z < -12.209 + 1.60):
            return False
        if Vector((c.x - OLD[0], c.y - OLD[1], 0)).length < 2.6:
            return True
        # xa16: also clear the old slab's ends inside the new bar's own footprint
        # (bearings 252-274, r 20-29), so the flank of the new wrap does not
        # intersect a leftover piece of the old counter
        b = math.degrees(math.atan2(c.y - CY, c.x - CX)) % 360
        r = math.hypot(c.x - CX, c.y - CY)
        return 252.0 <= b <= 274.0 and 20.0 <= r <= 29.0

    doomed = [f for f in bm.faces if doomed_face(f)]
    if doomed:
        bmesh.ops.delete(bm, geom=doomed, context='FACES')
        bm.to_mesh(zm.data); zm.data.update()
    R['old_counter_faces_cut'] = len(doomed)
    bm.free()

R['lower'] = build_bar('Lower Bar - ', -15.3934+0.020, 135.0, 25.4, 26.6, 'Lounge', lounge_side=-1)
R['main']  = build_bar('Bar - ',       -12.209,        270.0, 27.6, 28.8, '06 - Bar Lounge', lounge_side=-1)
bpy.context.view_layer.update()

# xa16: health of every new bar mesh (built objects only; polyhaven children excluded)
def mesh_health(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    h = {'verts': len(o.data.vertices), 'faces': len(o.data.polygons),
         'nonmanifold': sum(1 for e in bm.edges if not e.is_manifold),
         'zero_area': sum(1 for f in bm.faces if f.calc_area() < 1e-9),
         'loose_verts': sum(1 for v in bm.verts if not v.link_edges)}
    bm.free()
    return h
R['health'] = {o.name: mesh_health(o) for o in bpy.data.objects
               if o.type == 'MESH' and '|' not in o.name
               and o.name.startswith(('Bar - ', 'Lower Bar - '))}

with open(ROOT+'recovery_review/bars_xa16.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - xa16 bar.blend')
print('BARS XA16 OK', json.dumps(R))
