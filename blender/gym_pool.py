"""Gym (main deck bay 67.5), rhY 'PoolNotAPool': the solid white box becomes a real raised lap pool
along the glass - clear glass side to the room, white tiled walls and floor, stone coping, water,
access steps and a chrome ladder. The blue tumbling pad (read as water) becomes charcoal rubber."""
import bpy, bmesh, math, sys, json
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT); import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320; MF=-12.209
def P(a,r,z=0.0): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
g=bpy.data.objects['Gym - Build']; mw=g.matrix_world
mats=[s.material.name if s.material else '' for s in g.material_slots]
bm=bmesh.new(); bm.from_mesh(g.data); seen=set(); dead=[]
for f0 in bm.faces:
    if f0.index in seen: continue
    q=[f0]; seen.add(f0.index); fs=[]
    while q:
        f=q.pop(); fs.append(f)
        for e in f.edges:
            for h in e.link_faces:
                if h.index not in seen: seen.add(h.index); q.append(h)
    vs=[mw@v.co for f in fs for v in f.verts]; sx=max(v.x for v in vs)-min(v.x for v in vs); sy=max(v.y for v in vs)-min(v.y for v in vs)
    m=mats[fs[0].material_index]
    if m in ('Gym - Pool Tile','Gym - Pool Water') or (m=='Gym - Matte Black' and sx*sy>20): dead+=fs
bmesh.ops.delete(bm,geom=dead,context='FACES'); bm.to_mesh(g.data); bm.free(); g.data.update()
pad=bpy.data.materials.get('Gym - Tumbling Pad')
if pad and pad.use_nodes:
    b=next(n for n in pad.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    for l in list(b.inputs['Base Color'].links): pad.node_tree.links.remove(l)
    b.inputs['Base Color'].default_value=(0.06,0.06,0.065,1); b.inputs['Roughness'].default_value=0.85; pad.diffuse_color=(0.06,0.06,0.065,1)
col=g.users_collection[0]
G.remove_tree('Gym - Lap Pool')
tile=L.solid_mat('Pool - White Tile',(0.93,0.95,0.95,1),roughness=0.15,coat=0.4)
aqua=L.solid_mat('Pool - Aqua Floor Tile',(0.62,0.84,0.88,1),roughness=0.2,coat=0.4)
stone=L.solid_mat('Pool - Stone Coping',(0.90,0.89,0.86,1),roughness=0.45)
steel=L.solid_mat('Pool - Chrome',(0.86,0.87,0.89,1),roughness=0.08,metallic=1.0)
glass=bpy.data.materials['LD - Shower Glass']
water=bpy.data.materials.get('Pool - Water') or bpy.data.materials.new('Pool - Water')
water.use_nodes=True; wb=water.node_tree.nodes.get('Principled BSDF')
wb.inputs['Base Color'].default_value=(0.55,0.82,0.92,1); wb.inputs['Roughness'].default_value=0.02; wb.inputs['IOR'].default_value=1.333
if 'Transmission Weight' in wb.inputs: wb.inputs['Transmission Weight'].default_value=1.0
water.diffuse_color=(0.45,0.75,0.88,0.6)
R0,R1=25.6,28.6; A0,A1=59.5,75.5; TOP=MF+1.10; T=0.15
m=L.Mesh('Gym - Lap Pool')
m.sector(A0,A1,R0-T,R0+0.0,MF,MF+0.12,tile)                         # base under the glass
m.sector(A0,A1,R0,R1,MF,MF+0.12,aqua)                               # pool floor
m.sector(A0,A1,R1,R1+T,MF,TOP-0.05,tile)                            # outer wall
dA0=math.degrees(T/R1); 
m.sector(A0-dA0,A0,R0-T,R1+T,MF,TOP-0.05,tile)                      # end walls
m.sector(A1,A1+dA0,R0-T,R1+T,MF,TOP-0.05,tile)
m.sector(A0,A1,R0-0.025,R0,MF+0.12,TOP-0.03,glass)                  # clear glass to the room
m.sector(A0,A1,R0-0.035,R0+0.01,TOP-0.03,TOP,steel)                 # slim steel cap on the glass
m.sector(A0-dA0,A1+dA0,R1-0.10,R1+T+0.05,TOP-0.05,TOP,stone)        # coping, outer
for aa in (A0-dA0,A1-0.05):
    m.sector(aa,aa+dA0+0.05,R0-T,R1+T,TOP-0.05,TOP,stone)           # coping, ends
m.sector(A0+0.02,A1-0.02,R0+0.01,R1-0.01,MF+0.12,TOP-0.12,water)    # water, 12 cm below the coping
# steps up to the coping at the A0 end
for k in range(3):
    h=(k+1)*(TOP-MF)/3.0; t0=0.30*(3-k)
    a_lo=A0-dA0-math.degrees(t0/27.0); a_hi=a_lo+math.degrees(0.30/27.0)
    m.sector(a_lo,a_hi,26.4,27.8,MF,MF+h,stone)
# chrome ladder into the water at the A0 end
for rr_ in (26.75,27.45):
    a=A0+math.degrees(0.25/rr_); p=P(a,rr_)
    m.cylinder(0.02,TOP+0.55-(MF+0.3),(p.x,p.y,(TOP+0.55+MF+0.3)/2),steel,segments=16)
m.build(col,uv_scale=1.0,smooth_angle=35)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('POOL OK removed faces',len(dead))
