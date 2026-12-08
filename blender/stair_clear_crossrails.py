"""Remove railing that crosses the stair walking path (old end-of-flight guards left when the stairs
were extended) and baluster posts that do not stand on anything. Side rails at the inner/outer edges
stay. Re-runnable."""
import bpy, bmesh, math, json
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
def rr(v): return math.hypot(v.x-CX,v.y-CY)
RIN,ROUT=8.30,9.13          # walking band (treads r 8.14-9.48; edge rails sit outside this band)
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
R={}
for o in [o for o in bpy.data.objects if o.name.startswith('Central Staircase')]:
    mats=[s.material.name if s.material else '' for s in o.material_slots]
    rail={i for i,m in enumerate(mats) if 'anister' in m}
    mw=o.matrix_world
    bm=bmesh.new(); bm.from_mesh(o.data)
    # 1) railing faces inside the walking band
    band=[f for f in bm.faces if f.material_index in rail and RIN<rr(mw@f.calc_center_median())<ROUT]
    # 2) floating posts (small loose parts, nothing solid within 8 cm below)
    seen=set(); float_=[]
    for f in bm.faces:
        if f.index in seen or f.material_index not in rail: continue
        stack=[f]; comp=[]; seen.add(f.index)
        while stack:
            g=stack.pop(); comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); stack.append(h)
        if len(comp)>40: continue
        V=[mw@v.co for g in comp for v in g.verts]; bot=min(V,key=lambda v:v.z)
        h,l,n,i,ob,_=sc.ray_cast(dg,bot-Vector((0,0,0.005)),Vector((0,0,-1)),distance=0.08)
        if not h: float_+=comp
    dead=list(set(band)|set(float_))
    bmesh.ops.delete(bm,geom=dead,context='FACES')
    loose=[v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm,geom=loose,context='VERTS')
    bm.to_mesh(o.data); bm.free(); o.data.update()
    R[o.name]=dict(band_faces=len(band),floating_faces=len(float_))
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('CROSSRAIL',json.dumps(R))
