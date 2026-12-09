"""oas-plan round 7 READ-ONLY probe: is the zeroarea / ngon family cleanly fixable?

Loads the CURRENT blend (read-only, never saves). For every object carrying a
zeroarea or ngon finding, tries the candidate fix on bmesh COPIES and measures the
result, so the planner knows which ids are gateable:

  zeroarea attempts (in order, each on a fresh copy):
    A: dissolve_degenerate(dist=1e-6)
    B: dissolve_degenerate(dist=1e-4)
    C: remove_doubles(dist=1e-5) then dissolve_degenerate(dist=1e-6)
  ngon attempt:
    triangulate(>4 verts, quad_method='BEAUTY', ngon_method='BEAUTY')  (f008 pattern)

Per object reports: za/ng/nm/loose before and after, verts/faces delta, shape keys,
modifiers, UV layers, material count. Water ribbons are measured too (f009 documented
their 14-gon as a triangulation trap - the probe confirms it).

Usage:
    flatpak run org.blender.Blender -b "<master.blend>" --python <abs>/probe_oasplan7.py

Writes blender/audit/out/oasplan7_probe.json
"""
import bpy, bmesh, json, os, sys

OUT = '/home/rhy/strata-fleet/repos/OpenAirShips/blender/audit/out'
_argv = sys.argv
if '--' in _argv:
    _tail = _argv[_argv.index('--') + 1:]
    if _tail:
        OUT = _tail[0]
os.makedirs(OUT, exist_ok=True)

audit = json.load(open(os.path.join(OUT, 'audit.json')))
za_ids = {f['object'] for f in audit if f['check'] == 'zeroarea'}
ng_ids = {f['object'] for f in audit if f['check'] == 'ngon'}
print('probe: %d zeroarea objects, %d ngon objects' % (len(za_ids), len(ng_ids)))


def stats(bm):
    za = sum(1 for f in bm.faces if f.calc_area() < 1e-10)
    nm = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    ng = sum(1 for f in bm.faces if len(f.verts) > 4)
    lv = sum(1 for v in bm.verts if not v.link_faces)
    le = sum(1 for e in bm.edges if not e.link_faces)
    return {'za': za, 'nm': nm, 'ng': ng, 'loose_v': lv, 'loose_e': le,
            'verts': len(bm.verts), 'faces': len(bm.faces)}


def fresh(me):
    bm = bmesh.new()
    bm.from_mesh(me)
    return bm


report = []
for obj in bpy.data.objects:
    if obj.type != 'MESH' or obj.data is None:
        continue
    if obj.name not in za_ids and obj.name not in ng_ids:
        continue
    me = obj.data
    entry = {'object': obj.name, 'in_za': obj.name in za_ids, 'in_ng': obj.name in ng_ids,
             'shape_keys': bool(me.shape_keys),
             'modifiers': [m.type for m in obj.modifiers],
             'uvs': [u.name for u in me.uv_layers], 'mats': len(me.materials)}
    bm = fresh(me)
    entry['before'] = stats(bm)
    if obj.name in za_ids:
        attempts = {}
        bmA = fresh(me)
        bmesh.ops.dissolve_degenerate(bmA, edges=bmA.edges[:], dist=1e-6)
        attempts['A_dissolve_1e-6'] = stats(bmA)
        bmA.free()
        bmB = fresh(me)
        bmesh.ops.dissolve_degenerate(bmB, edges=bmB.edges[:], dist=1e-4)
        attempts['B_dissolve_1e-4'] = stats(bmB)
        bmB.free()
        bmC = fresh(me)
        bmesh.ops.remove_doubles(bmC, verts=bmC.verts[:], dist=1e-5)
        bmesh.ops.dissolve_degenerate(bmC, edges=bmC.edges[:], dist=1e-6)
        attempts['C_rmdoubles_1e-5_dissolve_1e-6'] = stats(bmC)
        bmC.free()
        entry['za_attempts'] = attempts
    if obj.name in ng_ids:
        bmN = fresh(me)
        big = [f for f in bmN.faces if len(f.verts) > 4]
        bmesh.ops.triangulate(bmN, faces=big, quad_method='BEAUTY', ngon_method='BEAUTY')
        entry['ng_after_triangulate'] = stats(bmN)
        bmN.free()
    bm.free()
    report.append(entry)

with open(os.path.join(OUT, 'oasplan7_probe.json'), 'w') as f:
    json.dump(report, f, indent=1)
print('PROBE OK: %d objects measured, wrote oasplan7_probe.json' % len(report))