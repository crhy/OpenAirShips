"""Grass blades removed from the path band; cartoon date palms -> realistic palms (Palm Tree PNG
Realistic, CC-BY) ~5-6 m at the same spots. Re-runnable."""
import bpy, bmesh, math, sys, random
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT); import glb_lib as G
random.seed(7)
p=bpy.data.objects['Sun Deck Path']; PV=[p.matrix_world@v.co for v in p.data.vertices]
kd=KDTree(len(PV))
for i,v in enumerate(PV): kd.insert(Vector((v.x,v.y,0)),i)
kd.balance()
g=bpy.data.objects['Meadow - Dense fine grass blade clusters']; mw=g.matrix_world
bm=bmesh.new(); bm.from_mesh(g.data); seen=set(); dead=[]
for f0 in bm.faces:
    if f0.index in seen: continue
    q=[f0]; seen.add(f0.index); fs=[]
    while q:
        f=q.pop(); fs.append(f)
        for e in f.edges:
            for h in e.link_faces:
                if h.index not in seen: seen.add(h.index); q.append(h)
    c=sum((mw@v.co for f in fs for v in f.verts),Vector())/sum(len(f.verts) for f in fs)
    if kd.find(Vector((c.x,c.y,0)))[2]<0.95: dead+=fs
bmesh.ops.delete(bm,geom=dead,context='FACES'); bm.to_mesh(g.data); bm.free(); g.data.update()
env=[c for c in bpy.data.collections if c.name.startswith('07')][0]
T=bpy.data.objects['JT Template - Palm']
for o in [o for o in bpy.data.objects if o.name.startswith('Sun Deck Palm ')]: bpy.data.objects.remove(o,do_unlink=True)
n=0
for o in [o for o in bpy.data.objects if o.parent is None and o.name.startswith('Date palm')]:
    V=[m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
    base=[v for v in V if v.z<min(w.z for w in V)+0.3]; c=sum(base,Vector())/len(base)
    h=random.uniform(5.0,6.2); s=h/T['h']
    t=bpy.data.objects.new('Sun Deck Palm %02d'%n,T.data); env.objects.link(t)
    t.matrix_world=Matrix.Translation((c.x,c.y,18.0))@Matrix.Rotation(random.uniform(0,6.28),4,'Z')@Matrix.Scale(s,4)
    for m in G.hier(o): m.hide_render=True; m.hide_viewport=True
    n+=1
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend'); print('GRASSPALM grass faces removed',len(dead),'palms',n)
