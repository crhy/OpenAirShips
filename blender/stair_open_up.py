"""Open the central stairs all the way from the main deck to the sun deck (rhY: 'couldn't get
upstairs from the main deck, the ceiling blocked the path').
Iterative: cast 2.10 m up from every tread sample of both helices; every non-stair blocker gets a
sector opening (bisected along the stair annulus r 8.12-9.60 and the blocked arc) in the z band
where it blocks. Plants/props standing over the stair exit are moved outward. Re-runnable."""
import bpy, bmesh, math, sys, json, collections
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import glb_lib as G
CX,CY=0.923723,0.925320
R0,R1=8.12,9.60
HEAD=2.10
def ang(v): return math.degrees(math.atan2(v.y-CY,v.x-CX))%360
def rr(v): return math.hypot(v.x-CX,v.y-CY)
def P(a,r,z): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
SKIP=('Staircase','Balustrade','Stairway Tunnel','Stairwell Openings')
sc=bpy.context.scene
def is_stair(o): return any(s in o.name for s in ('Central Staircase',))

def audit():
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
    block=collections.defaultdict(list); tz=collections.defaultdict(list)
    for r in (8.35,8.8,9.25):
        for k in range(0,360*2):
            a=k*0.5; z=18.6
            while z>-12.3:
                hit,loc,nor,idx,ob,_=sc.ray_cast(dg,P(a,r,z),Vector((0,0,-1)))
                if not hit: break
                if nor.z>0.7 and is_stair(ob) and loc.z>-12.25:
                    tz[ob.name].append(loc.z)
                    h2,l2,n2,i2,o2,_=sc.ray_cast(dg,loc+Vector((0,0,0.02)),Vector((0,0,1)),distance=HEAD)
                    if h2 and not any(s in o2.name for s in SKIP):
                        block[o2.name].append((a,loc.z,l2.z))
                z=loc.z-0.01
    return block,tz

def sectors_of(samples):
    """merge blocked angles into arcs (deg), padded"""
    A=sorted({round(s[0]*2)/2 for s in samples}); arcs=[]
    for a in A:
        if arcs and a-arcs[-1][1]<=2.0: arcs[-1][1]=a
        else: arcs.append([a,a])
    if len(arcs)>1 and arcs[0][0]<=0.5 and arcs[-1][1]>=359.0:   # wrap
        arcs[0][0]=arcs[-1][0]-360; arcs.pop()
    return [(a0-2.0,a1+2.0) for a0,a1 in arcs]

def cut(obj, arcs, zlo, zhi):
    ew=obj.matrix_world; inv=ew.inverted()
    bm=bmesh.new(); bm.from_mesh(obj.data)
    def band(): return [f for f in bm.faces if zlo<=(ew@f.calc_center_median()).z<=zhi]
    def in_sec(p):
        if not (R0<rr(p)<R1): return False
        a=ang(p)
        return any(0<=(a-a0)%360<=(a1-a0) for a0,a1 in arcs)
    planes=[]
    for a0,a1 in arcs:
        for a in (a0,a1):
            planes.append((Vector((CX,CY,0)),Vector((-math.sin(math.radians(a)),math.cos(math.radians(a)),0))))
        n=max(4,int((a1-a0)/3))
        for rad_ in (R0,R1):
            for k in range(n+1):
                a=math.radians(a0+(a1-a0)*k/n); d=Vector((math.cos(a),math.sin(a),0))
                planes.append((Vector((CX,CY,0))+d*rad_*math.cos(math.radians((a1-a0)/n/2)),d))
    for co,no in planes:
        fs=band()
        if not fs: break
        geom=list({e for f in fs for e in f.edges})+fs+list({v for f in fs for v in f.verts})
        bmesh.ops.bisect_plane(bm,geom=geom,plane_co=inv@co,plane_no=(inv.to_3x3()@no).normalized(),dist=1e-5)
    dead=[f for f in band() if in_sec(ew@f.calc_center_median())]
    bmesh.ops.delete(bm,geom=dead,context='FACES'); bm.to_mesh(obj.data); bm.free(); obj.data.update()
    return len(dead)

def top_root(o):
    while o.parent: o=o.parent
    return o

def move_clear(root, samples):
    """push a prop radially outward until its footprint clears the stair annulus by 0.6 m"""
    V=[m.matrix_world@v.co for m in G.hier(root) if m.type=='MESH' for v in m.data.vertices]
    c=sum(V,Vector())/len(V); d=Vector((c.x-CX,c.y-CY,0)).normalized()
    rmin=min(rr(v) for v in V)
    push=max(0.0,(R1+0.6)-rmin)
    root.location+=d*push
    return round(push,2)

R={'cuts':[], 'moved':[]}
for it in range(6):
    block,tz=audit()
    if not block: break
    did=False
    for name,s in sorted(block.items(),key=lambda x:-len(x[1])):
        o=bpy.data.objects[name]
        if o.type=='MESH' and (o.data.polygons and len(o.data.polygons)>0) and ('Ceiling' in name or 'Floor' in name or 'Slab' in name or 'Deck' in name or 'Exterior' in name or 'Infill' in name or 'Lift' in name or 'Plate' in name) :
            arcs=sectors_of(s); zs=[p[2] for p in s]
            n=cut(o,arcs,min(zs)-0.35,max(zs)+0.35)
            R['cuts'].append((name,[(round(a,1),round(b,1)) for a,b in arcs],round(min(zs),2),round(max(zs),2),n)); did=True
        else:
            root=top_root(o)
            if root.get('stair_moved') or max(root.dimensions)>6.0 and root.type=='MESH': continue
            if max((m.matrix_world@Vector(b)-root.matrix_world.translation).length for m in G.hier(root) if m.type=='MESH' for b in m.bound_box)>6.0: continue
            R['moved'].append((root.name,move_clear(root,s))); root['stair_moved']=True; did=True
    if not did:
        R['unhandled']={k:len(v) for k,v in block.items()}; break
block,tz=audit()
R['remaining']={k:(len(v),round(min(p[2]-p[1] for p in v),2),round(min(p[1] for p in v),2),round(max(p[1] for p in v),2)) for k,v in block.items()}
# continuity: biggest vertical gap between consecutive tread samples, per stair object
gaps={}
for n,zs in tz.items():
    zs=sorted(set(round(z,2) for z in zs)); g=max((b-a,a) for a,b in zip(zs,zs[1:])) if len(zs)>1 else (0,0)
    gaps[n]=(round(zs[0],2),round(zs[-1],2),round(g[0],2),g[1])
R['tread_range_and_max_gap']=gaps
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('STAIRUP',json.dumps(R))
