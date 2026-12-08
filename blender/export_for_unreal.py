"""Export the AirShip for Unreal in chunks (one Blender process per chunk keeps memory bounded).
Usage: blender -b file --python export_for_unreal.py -- <chunk>   chunk in hull|heavy|lower|main|valley"""
import bpy, os, sys, time
OUT='/media/rhy/data/OpenAirShipsUE/Import/'
chunk=sys.argv[sys.argv.index('--')+1]
SKIP=('_Asset Templates','PH Template','Hero Cameras','Tour Cameras')
LOWER=('Lower Deck','Bathroom','Bedroom','Kitchen','Laundry','Library','Lounge')
for lc in bpy.context.view_layer.layer_collection.children:
    if lc.name.startswith(('90 - Environment','07 - Edible','09 - Meadow')): lc.exclude=False
bpy.context.view_layer.update()
def cols(o): return [c.name for c in o.users_collection]
def root(o):
    while o.parent: o=o.parent
    return o
def faces(o):
    return sum(len(m.data.polygons) for m in [o]+list(o.children_recursive) if m.type=='MESH')
heavy_roots=set()
for o in bpy.context.view_layer.objects:
    if o.parent is None and o.name!='Airship - Complete Exterior' and faces(o)>200000: heavy_roots.add(o.name)
def classify(o):
    r=root(o); c=cols(r)
    if any(x.startswith(SKIP) for x in c): return None
    if r.name=='Airship - Complete Exterior': return 'hull'
    if r.name in heavy_roots: return 'heavy'
    if any(x.startswith('90 - Environment') for x in c): return 'valley'
    if any(x.startswith('Library') for x in c): return 'lower1'
    if any(x.startswith('Lounge') for x in c): return 'lower2'
    if any(x.startswith(('Kitchen','Bathroom','Bedroom')) for x in c): return 'lower3'
    if any(x.startswith(('Laundry','Lower Deck')) for x in c): return 'lower4'
    return 'main'
bpy.ops.object.select_all(action='DESELECT'); n=0
for o in bpy.context.view_layer.objects:
    if o.type in ('MESH','EMPTY','LIGHT') and o.visible_get() and classify(o)==chunk:
        o.select_set(True); n+=1
t=time.time(); fn=OUT+'airship_%s.glb'%chunk
bpy.ops.export_scene.gltf(filepath=fn, export_format='GLB', use_selection=True, export_apply=True,
                          export_lights=True, export_cameras=False, export_extras=False,
                          export_image_format='AUTO', export_yup=True)
print('EXPORTED %s objects %d  %.1f MB  %.0fs heavy=%s'%(chunk,n,os.path.getsize(fn)/1e6,time.time()-t,sorted(heavy_roots) if chunk=='heavy' else ''))
