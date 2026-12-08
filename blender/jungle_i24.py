"""Issue #24: 'Need Jungle foliage ... in the outside world.' Wailau valley floor dressed with real trees:
 - Realistic Jungletree (Sketchfab, CC-BY, ~20 m) + Poly Haven island_tree_01..03 (CC0)
 - a ring round the landing meadow's edge, a scatter over the valley floor above sea level,
   palms (Palm Tree PNG Realistic, CC-BY) along the lagoon beach
All instances share template meshes (kept out of the export in _Asset Templates). Re-runnable."""
import bpy, math, sys, random
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320
random.seed(4242)
env=bpy.data.collections['90 - Environment (Wailau Valley)']
hold=bpy.data.collections.get('_Asset Templates') or bpy.data.collections.new('_Asset Templates')
for o in [o for o in bpy.data.objects if o.name.startswith('Jungle - ')]: bpy.data.objects.remove(o,do_unlink=True)
def join_template(root, name):
    parts=[m for m in G.hier(root) if m.type=='MESH']
    for o in parts:
        o.data=o.data.copy(); o.data.transform(o.matrix_world); o.matrix_world=Matrix.Identity(4); o.parent=None
    with bpy.context.temp_override(selected_editable_objects=parts,active_object=parts[0],object=parts[0]):
        bpy.ops.object.join()
    t=parts[0]; t.name=name
    V=[v.co for v in t.data.vertices]; lo=Vector([min(p[i] for p in V) for i in range(3)]); hi=Vector([max(p[i] for p in V) for i in range(3)])
    t.data.transform(Matrix.Translation(-Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z))))
    for c in t.users_collection: c.objects.unlink(t)
    hold.objects.link(t); t['h']=hi.z-lo.z
    for o in [o for o in bpy.data.objects if o.name==root.name]: bpy.data.objects.remove(o,do_unlink=True)
    return t
T={}
for nm,src in (('JT Template - Jungletree','realistic_jungletree.glb'),('JT Template - Palm','palm_tree_png_realistic.glb')):
    old=bpy.data.objects.get(nm)
    if old: T[nm]=old; continue
    root,ext=G.import_parts(ROOT+'assets/sketchfab/incoming/'+src,None,nm+' root',hold,src)
    T[nm]=join_template(root,nm)
for k in (1,2,3):
    nm='JT Template - Island Tree %d'%k
    old=bpy.data.objects.get(nm)
    if old: T[nm]=old; continue
    root=L.place('island_tree_0%d'%k,nm+' root',(0,0,0),col=hold)
    bpy.context.view_layer.update()
    T[nm]=join_template(root,nm)
# terrain normals were inverted (face down): recalculate outward, majority up
import bmesh
for tn in ('Wailau - Valley Floor','Wailau - Plateau','Wailau - Amphitheatre Wall','Wailau - Landing Meadow'):
    to=bpy.data.objects.get(tn)
    if not to: continue
    bm=bmesh.new(); bm.from_mesh(to.data)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    if sum(f.normal.z*f.calc_area() for f in bm.faces)<0:
        for f in bm.faces: f.normal_flip()
    bm.to_mesh(to.data); bm.free(); to.data.update()
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
ground=('Wailau - Landing Meadow','Wailau - Valley Floor')
def ground_z(x,y):
    h,l,n,i,ob,_=sc.ray_cast(dg,Vector((x,y,200.0)),Vector((0,0,-1)),distance=800)
    # walk down through non-ground hits (clouds, mist, the airship)
    while h and ob.name not in ground and not ob.name.startswith('Wailau - Pacific'):
        h,l,n,i,ob,_=sc.ray_cast(dg,l-Vector((0,0,0.05)),Vector((0,0,-1)),distance=800)
    if not h or ob.name.startswith('Wailau - Pacific') or abs(n.z)<0.8: return None
    return l.z
n=0
def plant(tname, x, y, height):
    global n
    z=ground_z(x,y)
    if z is None or z<-414.0: return False
    t=T[tname]; s=height/t['h']
    o=bpy.data.objects.new('Jungle - %s %03d'%(tname.split(' - ')[1],n),t.data); env.objects.link(o)
    o.matrix_world=Matrix.Translation((x,y,z-0.3))@Matrix.Rotation(random.uniform(0,6.283),4,'Z')@Matrix.Scale(s,4)
    n+=1; return True
big=['JT Template - Jungletree','JT Template - Island Tree 1','JT Template - Island Tree 2','JT Template - Island Tree 3']
# ring round the meadow
for k in range(70):
    a=2*math.pi*k/70+random.uniform(-0.03,0.03); r=random.uniform(205,248)
    plant(random.choice(big),CX+r*math.cos(a),CY+r*math.sin(a),random.uniform(16,26))
# scatter across the valley floor
tries=0; placed=0
while placed<260 and tries<4000:
    tries+=1
    x=random.uniform(-1600,1600); y=random.uniform(-1200,3200)
    if math.hypot(x-CX,y-CY)<330: continue
    if plant(random.choice(big),x,y,random.uniform(18,34)): placed+=1
# palms along the beach falloff
for k in range(60):
    a=2*math.pi*k/60+random.uniform(-0.04,0.04); r=random.uniform(252,275)
    plant('JT Template - Palm',CX+r*math.cos(a),CY+r*math.sin(a),random.uniform(9,14))
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('JUNGLE trees',n,'valley scatter',placed,'templates',{k:round(v['h'],1) for k,v in T.items()})
