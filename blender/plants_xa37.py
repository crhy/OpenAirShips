"""Issue #37 'The Plants for our Unreal Level?' (video: Chlorophyll Engine 10M trees / 15 km2):
the Wailau valley in the current master has terrain and clouds but ZERO trees (probe: 0 'Jungle - '
objects). First slice: dress the valley like the video - dense jungle canopy over the valley floor,
a tight ring round the landing meadow, fern/grass understorey at the meadow edge, palms on the
beach falloff. All instances share template meshes (kept out of the export in _Asset Templates):
Jungletree (Sketchfab, CC-BY), Island Tree 01..03 (Poly Haven, CC0), Palm (Sketchfab, CC-BY),
Fern (Poly Haven, CC0), Scanned Plants and Grass (Sketchfab, CC-BY). Re-runnable.
Renders two verification views (aerial over the valley, ground-level at the meadow edge)."""
import bpy, math, sys, random
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320
random.seed(3737)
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
for nm,src in (('XA37 Template - Jungletree','realistic_jungletree.glb'),
               ('XA37 Template - Palm','palm_tree_png_realistic.glb'),
               ('XA37 Template - Grass','scanned_plants_and_grass_free_download.glb')):
    old=bpy.data.objects.get(nm)
    if old: T[nm]=old; continue
    root,ext=G.import_parts(ROOT+'assets/sketchfab/incoming/'+src,None,nm+' root',hold,src)
    T[nm]=join_template(root,nm)
for k in (1,2,3):
    nm='XA37 Template - Island Tree %d'%k
    old=bpy.data.objects.get(nm)
    if old: T[nm]=old; continue
    root=L.place('island_tree_0%d'%k,nm+' root',(0,0,0),col=hold)
    bpy.context.view_layer.update()
    T[nm]=join_template(root,nm)
nm='XA37 Template - Fern'
old=bpy.data.objects.get(nm)
if old: T[nm]=old
else:
    root=L.place('fern_02',nm+' root',(0,0,0),col=hold)
    bpy.context.view_layer.update()
    T[nm]=join_template(root,nm)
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
    h,l,n,i,ob,_=sc.ray_cast(dg,Vector((x,y,200.0)),Vector((0,0,-1)),distance=1200)
    while h and ob.name not in ground and not ob.name.startswith('Wailau - Pacific'):
        h,l,n,i,ob,_=sc.ray_cast(dg,l-Vector((0,0,0.05)),Vector((0,0,-1)),distance=1200)
    if not h or ob.name.startswith('Wailau - Pacific') or abs(n.z)<0.8: return None
    return l.z
counters={}
def plant(tname, x, y, height, prefix='Jungle'):
    z=ground_z(x,y)
    if z is None or z<-414.0: return False
    t=T[tname]; s=height/t['h']
    kind=tname.split(' - ')[1]
    n=counters.get(kind,0); counters[kind]=n+1
    o=bpy.data.objects.new('%s - %s %03d'%(prefix,kind,n),t.data); env.objects.link(o)
    o.matrix_world=Matrix.Translation((x,y,z-0.15))@Matrix.Rotation(random.uniform(0,6.283),4,'Z')@Matrix.Scale(s,4)
    return True
big=['XA37 Template - Jungletree','XA37 Template - Island Tree 1','XA37 Template - Island Tree 2','XA37 Template - Island Tree 3']
for k in range(90):
    a=2*math.pi*k/90+random.uniform(-0.03,0.03); r=random.uniform(205,248)
    plant(random.choice(big),CX+r*math.cos(a),CY+r*math.sin(a),random.uniform(16,26))
placed=0; tries=0
while placed<900 and tries<14000:
    tries+=1
    x=random.uniform(-1600,1600); y=random.uniform(-1200,3200)
    if math.hypot(x-CX,y-CY)<330: continue
    if plant(random.choice(big),x,y,random.uniform(18,34)): placed+=1
for k in range(260):
    a=2*math.pi*k/260+random.uniform(-0.12,0.12); r=random.uniform(198,430)
    plant(random.choice(['XA37 Template - Fern','XA37 Template - Grass']),CX+r*math.cos(a),CY+r*math.sin(a),random.uniform(0.5,1.4))
under=0; tries=0
while under<140 and tries<3000:
    tries+=1
    x=random.uniform(-1600,1600); y=random.uniform(-1200,3200)
    if math.hypot(x-CX,y-CY)<330: continue
    if plant(random.choice(['XA37 Template - Fern','XA37 Template - Grass']),x,y,random.uniform(0.5,1.2)): under+=1
for k in range(60):
    a=2*math.pi*k/60+random.uniform(-0.04,0.04); r=random.uniform(252,275)
    plant('XA37 Template - Palm',CX+r*math.cos(a),CY+r*math.sin(a),random.uniform(9,14))
print('XA37 planted',counters,'valley scatter',placed,'understorey',under)
print('XA37 template heights',{k:round(v['h'],1) for k,v in T.items()})
OUT='/home/rhy/strata-fleet/worktrees/xa37-openairships-the-plants-for-our-unreal-level/CurrentModel/Analysis/build/xa37/views'
import os
os.makedirs(OUT,exist_ok=True)
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=32
sc.cycles.use_denoising=True
sc.render.resolution_x=960; sc.render.resolution_y=540
mz=ground_z(CX,CY)
SHOTS=[('xa37_valley_aerial',Vector((CX-750,CY-1050,380)),Vector((CX,CY,mz if mz is not None else -410)),40.0),
       ('xa37_meadow_edge',Vector((CX-235,CY-35,(mz if mz is not None else -414)+1.7)),Vector((CX+140,CY+70,(mz if mz is not None else -414)+9)),28.0)]
for name,loc,tgt,lens in SHOTS:
    cam=bpy.data.objects.get(name)
    if cam is None:
        cam=bpy.data.objects.new(name,bpy.data.cameras.new(name)); sc.collection.objects.link(cam)
    cam.location=loc; cam.data.lens=lens
    d=(tgt-loc).normalized(); cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    sc.camera=cam
    sc.render.filepath=os.path.join(OUT,name+'.png')
    bpy.ops.render.render(write_still=True)
    print('XA37 rendered',name)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - xa37 dense valley jungle.blend',compress=True)
print('XA37 saved',ROOT+'AirShip - xa37 dense valley jungle.blend')