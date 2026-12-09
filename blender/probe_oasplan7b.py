"""oas-plan round 7 focused verification (READ-ONLY, never saves):
is the ngon nm explosion real, and do alternative triangulate methods avoid it?
Also dumps the outside_export finding shapes for the fallback pick.
Usage: flatpak run org.blender.Blender -b "<master>" --python <abs>/probe_oasplan7b.py
"""
import bpy, bmesh, json, os, collections, sys

OUT = '/home/rhy/strata-fleet/repos/OpenAirShips/blender/audit/out'
audit = json.load(open(os.path.join(OUT, 'audit.json')))
ng_ids = {f['object'] for f in audit if f['check'] == 'ngon'}
rep = {'outside_export': [], 'ngon_methods': []}

def hist(bm):
    h = collections.Counter(len(e.link_faces) for e in bm.edges)
    return dict(h)

targets = ['Wailau - Waterfall 01', 'ClassicNightstand_01', 'anthurium_botany_01_a',
           'Water feature - Gentle cascade 01', 'Airship - Complete Exterior']
for obj in bpy.data.objects:
    if obj.type != 'MESH' or obj.name not in targets:
        continue
    me = obj.data
    entry = {'object': obj.name, 'verts': len(me.vertices), 'edges': len(me.edges),
             'faces': len(me.polygons), 'shape_keys': bool(me.shape_keys)}
    bm = bmesh.new(); bm.from_mesh(me)
    entry['before_hist'] = hist(bm)
    entry['before_ng'] = sum(1 for f in bm.faces if len(f.verts) > 4)
    bm.free()
    methods = [('BEAUTY', 'BEAUTY'), ('SHAPE', 'SHAPE'), ('ALTERNATE', 'ALTERNATE'),
               ('FIXED', 'BEAUTY'), ('SHORT_EDGE', 'SHAPE')]
    entry['methods'] = {}
    for q, n in methods:
        bm = bmesh.new(); bm.from_mesh(me)
        big = [f for f in bm.faces if len(f.verts) > 4]
        try:
            bmesh.ops.triangulate(bm, faces=big, quad_method=q, ngon_method=n)
            bm.faces.ensure_lookup_table()
            nm = sum(1 for e in bm.edges if len(e.link_faces) != 2)
            ng = sum(1 for f in bm.faces if len(f.verts) > 4)
            za = sum(1 for f in bm.faces if f.calc_area() < 1e-10)
            degen = sum(1 for f in bm.faces if len(set(v.index for v in f.verts)) < 3)
            entry['methods'][f'{q}/{n}'] = {'nm': nm, 'ng': ng, 'za': za, 'degen_faces': degen,
                                            'hist': hist(bm)}
        except Exception as ex:
            entry['methods'][f'{q}/{n}'] = {'error': str(ex)}
        bm.free()
    # write-back verification on one method: to_mesh then fresh bmesh count
    bm = bmesh.new(); bm.from_mesh(me)
    big = [f for f in bm.faces if len(f.verts) > 4]
    bmesh.ops.triangulate(bm, faces=big, quad_method='BEAUTY', ngon_method='BEAUTY')
    me2 = bpy.data.meshes.new('probe_verify')
    bm.to_mesh(me2)
    bm.free()
    bm2 = bmesh.new(); bm2.from_mesh(me2)
    entry['writeback_nm'] = sum(1 for e in bm2.edges if len(e.link_faces) != 2)
    entry['writeback_ng'] = sum(1 for f in bm2.faces if len(f.verts) > 4)
    bm2.free()
    bpy.data.meshes.remove(me2)
    rep['ngon_methods'].append(entry)

for f in audit:
    if f['check'] == 'outside_export':
        rep['outside_export'].append({'object': f['object'], 'detail': f['detail']})

with open(os.path.join(OUT, 'oasplan7_probeB.json'), 'w') as fjson:
    json.dump(rep, fjson, indent=1)
print('PROBE_B OK')