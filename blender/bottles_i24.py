"""Issue #24: 'Bottles seem to glow ... best to replace them all with better models.'
Bottle assemblies (glass body + cap + label) are taken from 'Bar with bottles' (Sketchfab, CC-BY), five
distinct shapes. Every 'Shelf Bottles' group on both bars is replaced with a pair of these standing on the
same shelf spot. Re-runnable (old groups are recorded in a custom property before removal)."""
import bpy, math, sys, random, json
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import glb_lib as G
CX,CY=0.923723,0.925320
SRC=ROOT+'assets/sketchfab/incoming/bar_with_bottles.glb'
import shutil, os
if not os.path.exists(SRC): shutil.copy(os.path.expanduser('~/Downloads/bar_with_bottles.glb'), SRC)
scene=bpy.context.scene
# ---- spots: from the old groups (first run) or the stored list (re-runs) --------------------------
store=scene.get('i24_bottle_spots')
if store: spots=json.loads(store)
else:
    spots=[]
    for o in [o for o in bpy.data.objects if o.parent is None and ' - Shelf Bottles ' in o.name]:
        V=[m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
        c=sum(V,Vector())/len(V)
        spots.append({'name':o.name,'x':c.x,'y':c.y,'z':min(v.z for v in V),'col':o.users_collection[0].name})
    scene['i24_bottle_spots']=json.dumps(spots)
for o in [o for o in bpy.data.objects if o.parent is None and (' - Shelf Bottles ' in o.name or ' - Shelf Bottle Pair ' in o.name)]:
    G.remove_tree(o.name)
for o in [o for o in bpy.data.objects if o.name.startswith('BWB Template')]:
    bpy.data.objects.remove(o,do_unlink=True)
# ---- import and build five bottle templates ---------------------------------------------------
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=SRC)
new=[o for o in bpy.data.objects if o not in before]
bpy.context.view_layer.update()
groups={}
for o in new:
    if o.type!='MESH': continue
    key=o.name.split('_')[0]
    groups.setdefault(key,[]).append(o)
bottles={k:v for k,v in groups.items() if any('glassbilel' in o.name for o in v)}
shapes={}
for k,parts in bottles.items():
    body=[o for o in parts if 'glassbilel' in o.name][0]
    shapes.setdefault(len(body.data.polygons),k)
tmpl=[]
hold=bpy.data.collections.get('_Asset Templates') or bpy.data.collections.new('_Asset Templates')
if hold.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(hold)
for i,(npoly,k) in enumerate(sorted(shapes.items())):
    parts=bottles[k]
    for o in parts:
        o.data=o.data.copy(); o.data.transform(o.matrix_world); o.matrix_world=Matrix.Identity(4); o.parent=None
    ctx={'selected_editable_objects':parts,'active_object':parts[0]}
    with bpy.context.temp_override(**{'selected_editable_objects':parts,'active_object':parts[0],'object':parts[0]}):
        bpy.ops.object.join()
    t=parts[0]; t.name='BWB Template %d'%(i+1)
    V=[v.co for v in t.data.vertices]
    lo=Vector([min(p[i_] for p in V) for i_ in range(3)]); hi=Vector([max(p[i_] for p in V) for i_ in range(3)])
    base=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z))
    t.data.transform(Matrix.Translation(-base))
    h=hi.z-lo.z; t['h_raw']=h
    for c in t.users_collection: c.objects.unlink(t)
    hold.objects.link(t); tmpl.append(t)
for o in [o for o in bpy.data.objects if o in set(new) and o.name in bpy.data.objects and not o.name.startswith('BWB Template')]:
    bpy.data.objects.remove(o,do_unlink=True)
hmax=max(t['h_raw'] for t in tmpl)
# ---- place pairs on the old spots -----------------------------------------------------------------
random.seed(24)
for k,s in enumerate(spots):
    a=math.atan2(s['y']-CY,s['x']-CX); tan=Vector((-math.sin(a),math.cos(a),0))
    col=bpy.data.collections[s['col']]
    root=bpy.data.objects.new(s['name'].replace('Shelf Bottles','Shelf Bottle Pair'),None); col.objects.link(root)
    root.matrix_world=Matrix.Translation((s['x'],s['y'],s['z']))
    for j,dt in enumerate((-0.055,0.055)):
        t=random.choice(tmpl)
        sc=0.33/hmax
        ob=bpy.data.objects.new('%s %d'%(root.name,j+1),t.data); col.objects.link(ob)
        ob.matrix_world=Matrix.Translation(Vector((s['x'],s['y'],s['z']))+tan*dt)@Matrix.Rotation(random.uniform(0,6.28),4,'Z')@Matrix.Scale(sc,4)
        ob.parent=root; ob.matrix_parent_inverse=root.matrix_world.inverted()
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('BOTTLES templates',len(tmpl),'spots',len(spots))
