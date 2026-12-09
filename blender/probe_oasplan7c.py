"""oas-plan round 7 book-cover probe (READ-ONLY, never saves):
can the 55 book-cover zeroarea objects be cleared by dissolve_degenerate at a larger
distance without creating nonmanifold? Also inspect one sample's za faces.
Usage: flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" --python <abs>/probe_oasplan7c.py
"""
import bpy, bmesh, json, os

OUT = '/home/rhy/strata-fleet/repos/OpenAirShips/blender/audit/out'
ids = [l.strip() for l in open('/home/rhy/strata-fleet/tasks/oas-f014-bookcover-ids.txt') if l.strip()]
want = set(ids)
DIST = [1e-6, 1e-4, 1e-3, 1e-2]
rep = {'objects': [], 'sample_za_faces': []}

def stats(bm):
    za = sum(1 for f in bm.faces if f.calc_area() < 1e-10)
    nm = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    lv = sum(1 for v in bm.verts if not v.link_faces)
    return za, nm, lv, len(bm.verts), len(bm.faces)

for obj in bpy.data.objects:
    if obj.type != 'MESH' or obj.name not in want:
        continue
    me = obj.data
    entry = {'object': obj.name}
    base = bmesh.new(); base.from_mesh(me)
    entry['before'] = stats(base)
    base.free()
    entry['by_dist'] = {}
    for d in DIST:
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=d)
        entry['by_dist'][f'{d:g}'] = stats(bm)
        bm.free()
    rep['objects'].append(entry)
    # inspect za faces on the first sample object only
    if len(rep['sample_za_faces']) < 12 and obj.name.startswith('Bedroom One - Books'):
        bm = bmesh.new(); bm.from_mesh(me)
        for f in bm.faces:
            if f.calc_area() < 1e-10:
                rep['sample_za_faces'].append({'object': obj.name, 'nverts': len(f.verts),
                                              'area': f.calc_area(),
                                              'edgelens': [round(e.calc_length(), 8) for e in f.edges]})
        bm.free()

with open(os.path.join(OUT, 'oasplan7_probeC.json'), 'w') as fjson:
    json.dump(rep, fjson, indent=1)
print('PROBE_C OK', len(rep['objects']), 'objects')