"""Background Blender: report bounding size, object/mesh counts and triangles for each downloaded Poly Haven model."""
import bpy, glob, json, os
from mathutils import Vector
ROOT = '/media/rhy/data/OpenAirShipsBlender'
out = {}
for path in sorted(glob.glob(ROOT + '/assets/polyhaven/models/*/*.blend')):
    mid = os.path.basename(os.path.dirname(path))
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = list(src.objects)
    objs = [o for o in dst.objects if o is not None]
    scene = bpy.context.scene
    for o in objs:
        scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs if o.type == 'MESH')
    if pts:
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        out[mid] = {'size': [round(v, 3) for v in hi - lo], 'min': [round(v, 3) for v in lo], 'max': [round(v, 3) for v in hi],
                    'objects': [(o.name, o.type, o.parent.name if o.parent else None) for o in objs], 'tris': tris}
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
        for d in list(coll):
            if d.users == 0:
                coll.remove(d)
json.dump(out, open(ROOT + '/assets/polyhaven/model_measurements.json', 'w'), indent=1)
