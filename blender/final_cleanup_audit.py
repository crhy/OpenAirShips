import bpy, bmesh, math, json
from mathutils import Vector, Matrix, kdtree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
R={}
hull=bpy.data.objects['Airship - Complete Exterior']
me=hull.data
bm=bmesh.new(); bm.from_mesh(me)
before={'verts':len(bm.verts),'faces':len(bm.faces),
        'ngons':sum(1 for f in bm.faces if len(f.verts)>4),
        'nonmanifold':sum(1 for e in bm.edges if not e.is_manifold)}
ng=[f for f in bm.faces if len(f.verts)>4]
if ng: bmesh.ops.triangulate(bm, faces=ng)
bmesh.ops.dissolve_degenerate(bm, dist=0.0004, edges=bm.edges)
loose=[v for v in bm.verts if not v.link_edges]
if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
after={'verts':len(bm.verts),'faces':len(bm.faces),
       'ngons':sum(1 for f in bm.faces if len(f.verts)>4),
       'nonmanifold':sum(1 for e in bm.edges if not e.is_manifold)}
bm.to_mesh(me); bm.free(); me.update()
for p in me.polygons: p.use_smooth=True
try: me.set_sharp_from_angle(angle=math.radians(30.0))
except Exception: pass
R['hull_topology']={'before':before,'after':after}
R['sharp_edges']=sum(1 for e in me.edges if e.use_edge_sharp)

world=[hull.matrix_world@v.co for v in me.vertices]
kd=kdtree.KDTree(len(world))
for i,p in enumerate(world): kd.insert(p,i)
kd.balance()
piv=Vector((CX,CY,0.0))
sym={}
for k in (1,2,4):
    rot=Matrix.Rotation(math.radians(45.0*k),4,'Z')
    devs=[]
    for p in world[::7]:
        devs.append(kd.find(rot@(p-piv)+piv)[2])
    devs.sort()
    sym['%ddeg'%(45*k)]={'median_mm':round(devs[len(devs)//2]*1000,3),
                         'p99_mm':round(devs[int(len(devs)*0.99)]*1000,2),
                         'max_mm':round(devs[-1]*1000,1),
                         'over_1mm_pct':round(100.0*sum(1 for d in devs if d>0.001)/len(devs),3)}
R['hull_symmetry']=sym
R['instanced_families']={
 'thruster_ducts':len([o for o in bpy.data.objects if o.name.startswith('Airship - Propulsion Duct')]),
 'sun_deck_core':len([o for o in bpy.data.objects if o.name.startswith('Airship - Sun Deck Core Segment')]),
 'lower_core':len([o for o in bpy.data.objects if o.name.startswith('Airship - Lower Core Segment')]),
 'thruster_pivots':len([o for o in bpy.data.objects if o.name.startswith('Airship - Thruster Pivot')])}
with open(ROOT+'recovery_review/final_audit.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('FINAL OK')
