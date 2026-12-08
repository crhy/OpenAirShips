"""(1) Sun deck: keep a clear walking ring round the column from both stair exits - any plant whose
foliage/planter reaches inside r 10.8 between deck level and head height is pushed radially out.
(2) Warm point lights up the central stairway tunnel (between the stair's outer rail and the tunnel
wall) so the climb through the lift-gas zone is lit. Re-runnable."""
import bpy, math, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import glb_lib as G
CX,CY=0.923723,0.925320
DECK=18.02; RING=10.8
def rr(v): return math.hypot(v.x-CX,v.y-CY)
PLANT=('palm','Orchard','tree','Tree','plant','Plant','Olive','Fig','Citrus','Lemon','Planter','planter')
moved=[]
roots=[o for o in bpy.data.objects if o.parent is None and any(k in o.name for k in PLANT)]
for o in []:  # ring move disabled: planters are sunk into deck beds
    V=[m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
    if not V: continue
    near=[v for v in V if DECK<v.z<DECK+2.1 and rr(v)<RING]
    if not near or min(v.z for v in V)<DECK-2.0: continue
    if max(max(v.x for v in V)-min(v.x for v in V),max(v.y for v in V)-min(v.y for v in V))>5.0:
        print('RINGSKIP (large)',o.name); continue
    base=[v for v in V if v.z<min(w.z for w in V)+0.3]; c=sum(base,Vector())/len(base)
    d=Vector((c.x-CX,c.y-CY,0)).normalized()
    push=RING-min(rr(v) for v in near)+0.05
    o.location+=d*push
    moved.append((o.name,round(push,2),round(rr(c),2),round(rr(c+d*push),2)))
for m in moved: print('RINGMOVE',m)
# tunnel lights
col=bpy.data.collections.get('05 - Lighting') or bpy.context.scene.collection
for o in [o for o in bpy.data.objects if o.name.startswith('Stair Tunnel Light')]:
    bpy.data.objects.remove(o,do_unlink=True)
zs=[-7.0,-3.5,0.0,3.5,7.0,10.5,14.0,16.8]
for k,z in enumerate(zs):
    a=math.radians(20+k*137.5)
    ld=bpy.data.lights.new('Stair Tunnel Light %02d'%(k+1),'POINT')
    ld.energy=120; ld.color=(1.0,0.86,0.70); ld.shadow_soft_size=0.15
    lo=bpy.data.objects.new('Stair Tunnel Light %02d'%(k+1),ld)
    lo.location=(CX+9.62*math.cos(a),CY+9.62*math.sin(a),z)
    col.objects.link(lo)
print('TUNNELLIGHTS',len(zs),'in',col.name)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
