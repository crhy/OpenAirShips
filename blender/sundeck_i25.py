"""Issue #25 sun deck: winding path round the whole ring (clear, reaching both stairwells), grass on the
lawn, taller realistic trees, water in the pond, realistic grapes. Re-runnable (tagged)."""
import bpy, bmesh, math, sys, random
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320; DECK=18.02
random.seed(2525)
def P(a,r,z=0): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
def ang(v): return math.degrees(math.atan2(v.y-CY,v.x-CX))%360
def rr(v): return math.hypot(v.x-CX,v.y-CY)
env=bpy.data.collections['07 - Edible Wedding Garden'] if '07 - Edible Wedding Garden' in bpy.data.collections else [c for c in bpy.data.collections if c.name.startswith('07')][0]
meadow=[c for c in bpy.data.collections if c.name.startswith('09 - Meadow')][0]
R={}
# 1) the two lifted trees back down; pear off the stair exit
for n,ref in (('Orchard 14 - Pear tree and planter','Orchard 13 - Peach tree and planter'),('Date palm 04 - Potted edible Phoenix','Date palm 03 - Potted edible Phoenix')):
    o=bpy.data.objects[n]; zr=min(v.z for v in pts(bpy.data.objects[ref])); o.location.z+=zr-min(v.z for v in pts(o))
bpy.context.view_layer.update()
pear=bpy.data.objects['Orchard 14 - Pear tree and planter']
if not pear.get('i25_moved'):
    V=pts(pear); c=sum(V,Vector())/len(V); t=P(282.0,rr(c))
    pear.location+=Vector((t.x-c.x,t.y-c.y,0)); pear['i25_moved']=True
bpy.context.view_layer.update()
# 7) realistic taller trees: orchard canopies -> Poly Haven island trees (planters kept as root flares)
TPL=[bpy.data.objects.get('JT Template - Jungletree')]
for o in [o for o in bpy.data.objects if o.name.startswith('Sun Deck Tree ')]: bpy.data.objects.remove(o,do_unlink=True)
orchard=[o for o in bpy.data.objects if o.parent is None and o.name.startswith('Orchard ')]
for o in orchard:
    V=pts(o); base=[v for v in V if v.z<min(w.z for w in V)+0.4]; c=sum(base,Vector())/len(base)
    t=TPL[0]; h=random.uniform(6.0,7.5); s=h/t['h']
    nt=bpy.data.objects.new('Sun Deck Tree '+o.name.split(' - ')[0].split()[-1],t.data); env.objects.link(nt)
    nt.matrix_world=Matrix.Translation((c.x,c.y,DECK-0.05))@Matrix.Rotation(random.uniform(0,6.28),4,'Z')@Matrix.Scale(s,4)
    o.hide_render=True; o.hide_viewport=True; o['i25_replaced']=True
for o in [o for o in bpy.data.objects if o.parent is None and o.name.startswith('Date palm') and not o.get('i25_scaled')]:
    V=pts(o); base=[v for v in V if v.z<min(w.z for w in V)+0.3]; c=sum(base,Vector())/len(base); zb=min(v.z for v in V)
    o.matrix_world=Matrix.Translation((c.x,c.y,zb))@Matrix.Scale(1.3,4)@Matrix.Translation((-c.x,-c.y,-zb))@o.matrix_world
    o['i25_scaled']=True
bpy.context.view_layer.update()
# 2) path planner: obstacles = everything standing on the deck except lawn/grass/beds/overhead pergola parts
skipn=('Meandering meadow','Meadow - ','Natural root flares','Grape vines - Grounded','Water feature - Lily','Water feature - Clear','Water feature - Dark','Sun Deck Path','Sun Deck Lawn','Sun Deck Grass','Pergola - Warm bulb','Wedding arbor','Edible wedding border')
kd_pts=[]
for o in bpy.data.objects:
    if o.parent is not None or o.type not in ('MESH','EMPTY') or o.hide_render: continue
    if any(o.name.startswith(k) for k in skipn): continue
    if any(c.name.startswith(('_Asset','PH Template')) for c in o.users_collection): continue
    for v in pts(o)[::3]:
        if DECK+0.12<v.z<DECK+1.1 and 8.0<rr(v)<15.2: kd_pts.append(v)
# the stair wells themselves (r 8.1-9.6 round the exits) are handled by the endpoint constraint
kd=KDTree(len(kd_pts))
for i,v in enumerate(kd_pts): kd.insert(Vector((v.x,v.y,0)),i)
kd.balance()
RMIN,RMAX,DR=9.8,14.2,0.1
rs=[RMIN+DR*i for i in range(int((RMAX-RMIN)/DR)+1)]
HALF=0.8
def free(a,r):
    q=P(a,r); co,idx,d=kd.find(Vector((q.x,q.y,0)))
    return d>HALF+0.12 if idx is not None else True
cost_cell=[[0.0 if free(a,r) else 1e6 for r in rs] for a in range(360)]
EX=(132,312)
def dp(start_r_idx):
    INF=1e18; best=[[INF]*len(rs) for _ in range(361)]; back=[[0]*len(rs) for _ in range(361)]
    best[0][start_r_idx]=cost_cell[0][start_r_idx]
    for a in range(1,361):
        aa=a%360
        for j in range(len(rs)):
            cc=cost_cell[aa][j]
            if aa in EX and rs[j]>10.3: cc+=1e6
            if cc>=1e6 and not (aa in EX):
                pass
            bestv=INF; bj=0
            for dj in range(-3,4):
                k=j+dj
                if 0<=k<len(rs) and best[a-1][k]<INF:
                    v=best[a-1][k]+dj*dj*4.0+cc
                    if v<bestv: bestv=v; bj=k
            best[a][j]=bestv; back[a][j]=bj
    j=start_r_idx; path=[0]*361; path[360]=j
    for a in range(360,0,-1): j=back[a][j]; path[a-1]=j
    return best[360][start_r_idx],path
# start at 0 deg: try a few radii, keep the cheapest closed loop
cands=[j for j in range(len(rs)) if cost_cell[0][j]<1e6]
bestc=None
for j in cands[::3]:
    c,p=dp(j)
    if bestc is None or c<bestc[0]: bestc=(c,p)
cost,pidx=bestc
line=[rs[pidx[a]] for a in range(360)]
# smooth the radius profile
for _ in range(6): line=[(line[a-1]+2*line[a]+line[(a+1)%360])/4 for a in range(360)]
blocked=sum(1 for a in range(360) if not free(a,line[a]))
R['path cost']=round(cost,1); R['path blocked samples']=blocked; R['r range']=(round(min(line),2),round(max(line),2))
# ground height under a point (lawn surface), ignoring grass blades
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
def ground(x,y):
    z=DECK+2.5
    for _ in range(6):
        h,l,n,i,ob,_=sc.ray_cast(dg,Vector((x,y,z)),Vector((0,0,-1)),distance=4)
        if not h: return DECK
        if ob.name.startswith(('Meandering meadow','Airship','Sun Deck Lawn','Meadow - Organic')): return l.z
        z=l.z-0.01
    return DECK
for nm in ('Sun Deck Path','Sun Deck Lawn Underlay'):
    o=bpy.data.objects.get(nm)
    if o: bpy.data.objects.remove(o,do_unlink=True)
stone=bpy.data.materials.get('Sun Deck - Matte Natural Stone Tile_001') or bpy.data.materials.get('Sun Deck - Matte Natural Stone Tile')
m=L.Mesh('Sun Deck Path'); before=m._begin(); rows=[]
for a in [x*0.5 for x in range(720)]:
    i0=int(a)%360; f=a-int(a); r=line[i0]*(1-f)+line[(i0+1)%360]*f
    row=[]
    for dw in (-HALF,-HALF/2,0,HALF/2,HALF):
        q=P(a,r+dw); row.append(m.bm.verts.new((q.x,q.y,ground(q.x,q.y)+0.02)))
    rows.append(row)
rows.append(rows[0])
for r0,r1 in zip(rows,rows[1:]):
    for k in range(4): m.bm.faces.new((r0[k],r1[k],r1[k+1],r0[k+1]))
m._finish(before,stone)
# landings from each stair exit to the path
for a in EX:
    before=m._begin(); rp=line[a]
    for aa in range(a,a+14):
        pass
    vs=[]
    for da,rr_ in ((0,9.6),(10,9.6),(10,rp),(0,rp)):
        q=P(a+da,rr_); vs.append(m.bm.verts.new((q.x,q.y,ground(q.x,q.y)+0.02)))
    m.bm.faces.new(vs)
    m._finish(before,stone)
m.build(meadow,uv_scale=1.0,smooth_angle=40)
path_o=bpy.data.objects['Sun Deck Path']
for p in path_o.data.polygons: p.use_smooth=True
# world-planar UVs
uv=path_o.data.uv_layers.active or path_o.data.uv_layers.new(name='UVMap')
for l in path_o.data.loops:
    w=path_o.matrix_world@path_o.data.vertices[l.vertex_index].co; uv.data[l.index].uv=(w.x*0.5,w.y*0.5)
# 3) lawn underlay: holes of the old path reveal show lawn instead of stray stone
lawn=bpy.data.materials.get('Meadow - Layered fine lawn')
m=L.Mesh('Sun Deck Lawn Underlay'); m.sector(0,360,8.55,14.75,DECK+0.004,DECK+0.012,lawn) if hasattr(m,'sector') else None
m.build(meadow,uv_scale=1.0,smooth_angle=30)
# 4) (grass scatter removed - the meadow blade mesh is the grass)
R['grass']='meadow blades'
# 5) pond water above the stones/lawn
def set_min(n,z):
    o=bpy.data.objects[n]; lo=min(v.z for v in pts(o)); o.location.z+=z-lo
rim=bpy.data.objects['Water feature - River stone pond rim and cascade']
set_min('Water feature - Clear lily pond',18.30); set_min('Water feature - Lily pads and blossoms',18.303); set_min('Water feature - Dark natural pond bed',18.08)
water=bpy.data.materials.get('Water feature - Clear recirculating water')
if water and water.use_nodes:
    b=[n for n in water.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]
    for l in list(b.inputs['Base Color'].links): water.node_tree.links.remove(l)
    b.inputs['Base Color'].default_value=(0.02,0.07,0.075,1); b.inputs['Roughness'].default_value=0.04
    if 'Transmission Weight' in b.inputs: b.inputs['Transmission Weight'].default_value=0.0
# 6) grapes: deep, glossy, dusty-bloom purple instead of cartoon spheres
for mt in bpy.data.materials:
    if 'grape' in mt.name.lower() and mt.use_nodes and not any(k in mt.name.lower() for k in ('vine','leaf','stem','oak','frame')):
        b=[n for n in mt.node_tree.nodes if n.type=='BSDF_PRINCIPLED']
        if not b: continue
        b=b[0]
        for l in list(b.inputs['Base Color'].links): mt.node_tree.links.remove(l)
        b.inputs['Base Color'].default_value=(0.055,0.012,0.07,1); b.inputs['Roughness'].default_value=0.28
        if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value=0.3
        R.setdefault('grape mats',[]).append(mt.name)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('DECK25',R)
