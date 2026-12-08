"""Issue #24 small fixes (re-runnable via object tags):
 - library giant screen: 9.6 m floor-to-ceiling wall -> 3.6 m x 2.3 m cinema screen so you can walk
   round/behind it; soundbar trimmed to match
 - bar shelf LEDs tucked under the shelf front edges (were 4 cm proud of them) - both bars
 - library bust onto the top of the west bookcase, scaled to fit under the ceiling
 - toilet materials double-sided (back-face culling made parts vanish in UE)"""
import bpy, bmesh, math, sys
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import glb_lib as G
CX,CY=0.923723,0.925320
R={}
def radial_frame(bearing, r, z):
    a=math.radians(bearing)
    p=Vector((CX+r*math.cos(a), CY+r*math.sin(a), z))
    rot=Matrix.Rotation(a,4,'Z')
    return Matrix.Translation(p)@rot, rot
# ---- giant screen ------------------------------------------------------------------
LD=-15.3734
for n,(sx,sz) in (('Lower Deck - Library Giant Television',(0.375,0.75)),('Lower Deck - Library Soundbar',(0.6,1.0))):
    o=bpy.data.objects[n]
    if o.get('issue24_scaled'): continue
    M,rot=radial_frame(292.5, 24.0, LD)
    S=Matrix.Diagonal((1.0, sx, sz, 1.0))
    o.matrix_world=M@S@M.inverted()@o.matrix_world
    o['issue24_scaled']=True; R[n]='scaled'
# ---- bar LEDs ------------------------------------------------------------------------
for n in ('Bar - Wrapped Shelving','Lower Bar - Wrapped Shelving'):
    o=bpy.data.objects[n]
    if o.get('issue24_led'): continue
    mats=[s.material.name if s.material else '' for s in o.material_slots]
    led={i for i,m in enumerate(mats) if 'LED' in m}
    mw=o.matrix_world; inv=mw.inverted()
    bm=bmesh.new(); bm.from_mesh(o.data)
    vs={v for f in bm.faces if f.material_index in led for v in f.verts}
    for v in vs:
        w=mw@v.co; d=Vector((w.x-CX,w.y-CY,0)).normalized()
        v.co=inv@(w+d*0.045)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    o['issue24_led']=True; R[n]='LED verts %d'%len(vs)
# ---- bust on the bookcase ------------------------------------------------------------
bust=bpy.data.objects['Library - Bust']
if not bust.get('issue24_bust'):
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
    V=[m.matrix_world@v.co for m in G.hier(bust) if m.type=='MESH' for v in m.data.vertices]
    h=max(v.z for v in V)-min(v.z for v in V); c=sum(V,Vector())/len(V)
    bc=bpy.data.objects['Lower Deck - Library Bookcase West']
    BV=[bc.matrix_world@v.co for v in bc.data.vertices]; top=max(v.z for v in BV)
    tops=[v for v in BV if v.z>top-0.005]; tc=sum(tops,Vector())/len(tops)
    # keep clear of the horse: pick the end of the bookcase top farthest from it
    horse=bpy.data.objects.get('Library - Horse')
    far=max(tops,key=lambda v:(v-(horse.matrix_world.translation if horse else tc)).length)
    target=tc+(far-tc)*0.55
    ceil=-12.334; s=min(1.0,(ceil-top-0.04)/h)
    S=Matrix.Translation((c.x,c.y,min(v.z for v in V)))@Matrix.Scale(s,4)@Matrix.Translation((-c.x,-c.y,-min(v.z for v in V)))
    bust.matrix_world=S@bust.matrix_world
    bpy.context.view_layer.update()
    V=[m.matrix_world@v.co for m in G.hier(bust) if m.type=='MESH' for v in m.data.vertices]
    c=sum(V,Vector())/len(V); lo=min(v.z for v in V)
    bust.location+=Vector((target.x-c.x, target.y-c.y, top-lo+0.001))
    bust['issue24_bust']=True; R['bust']='scale %.2f onto bookcase top %.2f'%(s,top)
# ---- toilet double-sided -----------------------------------------------------------------
for m in bpy.data.materials:
    if m.use_backface_culling and 'Glass' not in m.name:
        m.use_backface_culling=False; R.setdefault('double_sided',[]).append(m.name)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('SMALLFIX', R)
