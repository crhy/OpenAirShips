"""oas-f013 zeroarea clean: dissolve the cleanly-clearable zero-area slivers.

The `zeroarea` minor findings of the fresh audit (blender/audit/out/audit.json), rhY
#25 polish. The oas-plan round-7 probe (oasplan7_probe.json) picked 139 objects as
"za -> 0" - but it measured za with bmesh calc_area(), while the AUDIT (and the gate)
count za with me.polygons p.area < 1e-10 (ue_ready_audit.py line 65). The two formulas
straddle the 1e-10 threshold on 30 of the 139 (6 shared book-cover meshes x 5 placed
copies each): dissolve at 1e-6 clears calc_area-za but leaves 1-2 faces with
p.area < 1e-10 (measured by the first run of this script, which refused to save).

Two read-only diagnostic probes settled the 30 (oas_f013_za_probe.json,
oas_f013_za2_probe.json, mesh-copy writebacks, audit formula, never saved):
  - cover68 / cover69 / catalogue_cover03 (15 objects): dissolve at dist=1e-4 gives
    za=0, nm=0, no loose, ZERO verts lost -> moved to dist=1e-4 (surgical; the task
    already uses 1e-4 for 6 other objects).
  - cover36 (5 objects): the survivor at 1e-4 is a collinear-vertex triangle (edges
    3.7 cm, p.area 1.5e-12); it clears only at dist=5e-4 losing 122 verts (14% of the
    mesh) or at 1e-3 losing 263 (30%) - the removed verts are NOT the slivers, so this
    is the over-dissolve class the planner rejected for the 55 book covers. NOT touched.
  - cover42 / cover65 (10 objects): the collinear-vertex survivor (edges 3.2-3.8 cm,
    p.area 3.4-3.5e-11) survives EVERY distance tested up to 1e-3, and 7e-4 creates
    NEW zero-area faces. Geometrically un-clearable by dissolve_degenerate at any
    surgical distance. NOT touched - needs a sliver-targeted collapse (Claude's call,
    as the planner predicted for the book-cover family).

So THIS task fixes 124 of the 139: 103 at dist=1e-6, the 6 the task lists at 1e-4,
and the 15 cover68/69/catalogue03 copies moved to 1e-4. The 15 untouched keep their
ids; the gate (all 139 gone) therefore fails honestly on those 15 - measured numbers
are in the notes and in oas_f013_zeroarea_report.json.

Fix per object: bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=D) written
back to obj.data - the BASE mesh, which is what the audit reads (ue_ready_audit.py
line 60 `me = obj.data`), NOT the modifier-evaluated mesh. 132 of the 139 carry
modifiers (DISPLACE/SUBSURF/NODES/WEIGHTED_NORMAL); they are NOT applied, baked or
removed - dissolving obj.data is what clears the ids.

Guards, all probe-verified first and re-asserted per object here:
  - none of the 124 carries shape keys (shape-key meshes would refuse the dissolve);
  - a mesh datablock with users > 1 is COPIED before dissolving (f012 precedent), so a
    non-target user of a shared datablock can never be over-dissolved; the copy keeps
    both UV layers and the materials (asserted, f012 trap 1);
  - per object: za -> 0 by the AUDIT formula (p.area < 1e-10), nonmanifold UNCHANGED,
    no loose verts/edges, material slots and len(mesh.materials) preserved, BOTH UV
    layers preserved by name, and the vertex count never grows. The surgical outliers
    (Patio Pitcher - Iced tea and floating ice, Drink - Hollow Glass Tumbler, Second
    Drink - Hollow Glass Tumbler, Patio Pitcher - Clear glass with handle and pouring
    spout) legitimately lose 126-252 verts because the removed verts ARE the slivers -
    za=0 and nonmanifold unchanged are the assertions, NOT a fixed vert delta.

Run ONCE from CURRENT (the oas-f012 master); re-running from the output is refused:
    nice -n 10 flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
        --python <abs>/blender/fix_oas_f013_zeroarea_clean.py

Saves next to CURRENT as "AirShip - oas-f013 zeroarea clean.blend" (never overwrites
the master) and points blender/CURRENT at it. Per-object report in
blender/audit/out/oas_f013_zeroarea_report.json. The UE side (which of the fixed
objects Lvl_AirShip carries, surgical export/reimport) is steps 2-4, separate scripts.
"""
import bpy
import bmesh
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CURRENT = os.path.join(HERE, 'CURRENT')
OUT_NAME = 'AirShip - oas-f013 zeroarea clean.blend'
REPORT = os.path.join(HERE, 'audit', 'out', 'oas_f013_zeroarea_report.json')

# 103 objects clear at dist=1e-6 (round-7 probe + first-run measured, audit formula).
NAMES_1E6 = [
    'Bedroom One - Books | book_hardcover_01_cover02',
    'Bedroom One - Books | book_hardcover_01_cover06',
    'Bedroom One - Books | book_hardcover_01_cover07',
    'Bedroom One - Books | book_hardcover_01_cover08',
    'Bedroom One - Books | book_hardcover_01_cover24',
    'Bedroom One - Books | book_hardcover_01_cover29',
    'Bedroom One - Books | book_hardcover_01_cover35',
    'Bedroom One - Books | book_hardcover_01_cover37',
    'Bedroom One - Books | book_hardcover_01_cover41',
    'Bedroom One - Books | book_hardcover_01_cover47',
    'Bedroom One - Books | book_hardcover_01_cover48',
    'Bedroom One - Books | book_hardcover_01_cover49',
    'Bedroom One - Books | book_hardcover_01_cover51',
    'Bedroom One - Books | book_hardcover_01_cover54',
    'Bedroom One - Books | book_hardcover_01_cover79',
    'Bedroom One - Books | book_hardcover_01_cover80',
    'Bedroom One - Books | book_hardcover_01_cover85',
    'Bedroom One - Books | book_hardcover_01_cover87',
    'Bedroom Two - Books | book_hardcover_01_cover02',
    'Bedroom Two - Books | book_hardcover_01_cover06',
    'Bedroom Two - Books | book_hardcover_01_cover07',
    'Bedroom Two - Books | book_hardcover_01_cover08',
    'Bedroom Two - Books | book_hardcover_01_cover24',
    'Bedroom Two - Books | book_hardcover_01_cover29',
    'Bedroom Two - Books | book_hardcover_01_cover35',
    'Bedroom Two - Books | book_hardcover_01_cover37',
    'Bedroom Two - Books | book_hardcover_01_cover41',
    'Bedroom Two - Books | book_hardcover_01_cover47',
    'Bedroom Two - Books | book_hardcover_01_cover48',
    'Bedroom Two - Books | book_hardcover_01_cover49',
    'Bedroom Two - Books | book_hardcover_01_cover51',
    'Bedroom Two - Books | book_hardcover_01_cover54',
    'Bedroom Two - Books | book_hardcover_01_cover79',
    'Bedroom Two - Books | book_hardcover_01_cover80',
    'Bedroom Two - Books | book_hardcover_01_cover85',
    'Bedroom Two - Books | book_hardcover_01_cover87',
    'Drink - Hollow Glass Tumbler',
    'Library - Cabinet | vintage_cabinet_01_door_01',
    'Library - Cabinet | vintage_cabinet_01_door_04',
    'Library - Chess Set | board',
    'Library - Table Books | book_hardcover_01_cover02',
    'Library - Table Books | book_hardcover_01_cover06',
    'Library - Table Books | book_hardcover_01_cover07',
    'Library - Table Books | book_hardcover_01_cover08',
    'Library - Table Books | book_hardcover_01_cover24',
    'Library - Table Books | book_hardcover_01_cover29',
    'Library - Table Books | book_hardcover_01_cover35',
    'Library - Table Books | book_hardcover_01_cover37',
    'Library - Table Books | book_hardcover_01_cover41',
    'Library - Table Books | book_hardcover_01_cover47',
    'Library - Table Books | book_hardcover_01_cover48',
    'Library - Table Books | book_hardcover_01_cover49',
    'Library - Table Books | book_hardcover_01_cover51',
    'Library - Table Books | book_hardcover_01_cover54',
    'Library - Table Books | book_hardcover_01_cover79',
    'Library - Table Books | book_hardcover_01_cover80',
    'Library - Table Books | book_hardcover_01_cover85',
    'Library - Table Books | book_hardcover_01_cover87',
    'Lower Deck - Bedroom Two Joinery',
    'Master Suite',
    'Patio Pitcher - Clear glass with handle and pouring spout',
    'Patio Pitcher - Iced tea and floating ice',
    'Quiet - Books | book_hardcover_01_cover02',
    'Quiet - Books | book_hardcover_01_cover06',
    'Quiet - Books | book_hardcover_01_cover07',
    'Quiet - Books | book_hardcover_01_cover08',
    'Quiet - Books | book_hardcover_01_cover24',
    'Quiet - Books | book_hardcover_01_cover29',
    'Quiet - Books | book_hardcover_01_cover35',
    'Quiet - Books | book_hardcover_01_cover37',
    'Quiet - Books | book_hardcover_01_cover41',
    'Quiet - Books | book_hardcover_01_cover47',
    'Quiet - Books | book_hardcover_01_cover48',
    'Quiet - Books | book_hardcover_01_cover49',
    'Quiet - Books | book_hardcover_01_cover51',
    'Quiet - Books | book_hardcover_01_cover54',
    'Quiet - Books | book_hardcover_01_cover79',
    'Quiet - Books | book_hardcover_01_cover80',
    'Quiet - Books | book_hardcover_01_cover85',
    'Quiet - Books | book_hardcover_01_cover87',
    'Quiet - Chess | board',
    'Second Drink - Hollow Glass Tumbler',
    'board',
    'book_hardcover_01_cover02',
    'book_hardcover_01_cover06',
    'book_hardcover_01_cover07',
    'book_hardcover_01_cover08',
    'book_hardcover_01_cover24',
    'book_hardcover_01_cover29',
    'book_hardcover_01_cover35',
    'book_hardcover_01_cover37',
    'book_hardcover_01_cover41',
    'book_hardcover_01_cover47',
    'book_hardcover_01_cover48',
    'book_hardcover_01_cover49',
    'book_hardcover_01_cover51',
    'book_hardcover_01_cover54',
    'book_hardcover_01_cover79',
    'book_hardcover_01_cover80',
    'book_hardcover_01_cover85',
    'book_hardcover_01_cover87',
    'vintage_cabinet_01_door_01',
    'vintage_cabinet_01_door_04',
]

# 21 objects at dist=1e-4: the 6 the task lists, plus the 15 cover68/69/catalogue03
# copies that the diagnostic probe proved surgical at 1e-4 (za=0, 0 verts lost).
NAMES_1E4 = [
    'Bedroom One - Books | book_hardcover_01_cover68',
    'Bedroom One - Books | book_hardcover_01_cover69',
    'Bedroom One - Books | catalogue_hardcover_01_cover03',
    'Bedroom One - Books | catalogue_hardcover_01_cover55',
    'Bedroom Two - Books | book_hardcover_01_cover68',
    'Bedroom Two - Books | book_hardcover_01_cover69',
    'Bedroom Two - Books | catalogue_hardcover_01_cover03',
    'Bedroom Two - Books | catalogue_hardcover_01_cover55',
    'Library - Table Books | book_hardcover_01_cover68',
    'Library - Table Books | book_hardcover_01_cover69',
    'Library - Table Books | catalogue_hardcover_01_cover03',
    'Library - Table Books | catalogue_hardcover_01_cover55',
    'Lower Deck - Bedroom One Joinery',
    'Quiet - Books | book_hardcover_01_cover68',
    'Quiet - Books | book_hardcover_01_cover69',
    'Quiet - Books | catalogue_hardcover_01_cover03',
    'Quiet - Books | catalogue_hardcover_01_cover55',
    'book_hardcover_01_cover68',
    'book_hardcover_01_cover69',
    'catalogue_hardcover_01_cover03',
    'catalogue_hardcover_01_cover55',
]

# 15 objects NOT touched - collinear-vertex zero-area faces dissolve_degenerate cannot
# clear at any surgical distance (measured: oas_f013_za_probe.json / oas_f013_za2_probe.json).
# Their ids stay; the gate fails honestly on them.
NOT_CLEARABLE = [
    'Bedroom One - Books | book_hardcover_01_cover36',
    'Bedroom One - Books | book_hardcover_01_cover42',
    'Bedroom One - Books | book_hardcover_01_cover65',
    'Bedroom Two - Books | book_hardcover_01_cover36',
    'Bedroom Two - Books | book_hardcover_01_cover42',
    'Bedroom Two - Books | book_hardcover_01_cover65',
    'Library - Table Books | book_hardcover_01_cover36',
    'Library - Table Books | book_hardcover_01_cover42',
    'Library - Table Books | book_hardcover_01_cover65',
    'Quiet - Books | book_hardcover_01_cover36',
    'Quiet - Books | book_hardcover_01_cover42',
    'Quiet - Books | book_hardcover_01_cover65',
    'book_hardcover_01_cover36',
    'book_hardcover_01_cover42',
    'book_hardcover_01_cover65',
]

NOT_CLEARABLE_WHY = {
    'book_hardcover_01_cover36': 'survivor at 1e-4 is a collinear triangle (edges 3.7 cm, p.area 1.5e-12); clears only at 5e-4 losing 122 verts (14%) or 1e-3 losing 263 (30%) - over-dissolve class, not surgical',
    'book_hardcover_01_cover42': 'collinear-vertex survivor (edges 3.8 cm, p.area 3.5e-11) survives every dist up to 1e-3; 7e-4 creates NEW zero-area faces - un-clearable by dissolve',
    'book_hardcover_01_cover65': 'collinear-vertex survivor (edges 3.2-3.8 cm, p.area 3.4e-11) survives every dist up to 1e-3 - un-clearable by dissolve',
}

TARGETS = {}
for n in NAMES_1E6:
    TARGETS[n] = 1e-6
for n in NAMES_1E4:
    TARGETS[n] = 1e-4

cur = open(CURRENT).read().strip()
if os.path.basename(cur) == OUT_NAME:
    raise SystemExit('refusing to re-run: CURRENT already points at the f013 output')
OUT_BLEND = os.path.join(os.path.dirname(cur), OUT_NAME)


def stats(me):
    """za by the audit formula (p.area < 1e-10 on me.polygons); nm/loose by the
    audit's bmesh formulas (edge link_faces != 2; verts/edges without link_faces)."""
    za = sum(1 for p in me.polygons if p.area < 1e-10)
    bm = bmesh.new()
    bm.from_mesh(me)
    nm = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    lv = sum(1 for v in bm.verts if not v.link_faces)
    le = sum(1 for e in bm.edges if not e.link_faces)
    bm.free()
    return za, nm, lv, le


report = {'targets': len(TARGETS), 'fixed': [], 'missing': [], 'skipped': [],
          'shape_keys': [], 'shared_copies': 0, 'not_clearable': [],
          'za_not_zero': [], 'nonmanifold_changed': [], 'loose_present': [],
          'uv_changed': [], 'material_changed': [], 'verts_grew': [],
          'errors': []}

for n in sorted(NOT_CLEARABLE):
    base = n.split(' | ')[-1]
    report['not_clearable'].append({'name': n, 'mesh': base,
                                    'why': NOT_CLEARABLE_WHY[base]})

for name in sorted(TARGETS):
    dist = TARGETS[name]
    o = bpy.data.objects.get(name)
    if o is None:
        report['missing'].append(name)
        continue
    if o.type != 'MESH' or o.data is None:
        report['skipped'].append({'name': name, 'type': o.type})
        continue
    mesh = o.data
    if mesh.shape_keys is not None:
        report['shape_keys'].append(name)  # measured: none; kept as a guard
        continue
    uv_before = [uv.name for uv in mesh.uv_layers]
    mat_before = [s.material.name if s.material else None for s in o.material_slots]
    nmats_before = len(mesh.materials)
    za_b, nm_b, lv_b, le_b = stats(mesh)
    v_b, e_b, f_b = len(mesh.vertices), len(mesh.edges), len(mesh.polygons)

    copied = False
    if mesh.users > 1:
        mesh = mesh.copy()
        o.data = mesh
        copied = True
        report['shared_copies'] += 1
        # f012 trap 1: the copy must keep both UV layers and the materials
        if [uv.name for uv in mesh.uv_layers] != uv_before:
            report['uv_changed'].append({'name': name, 'why': 'copy lost uv layers',
                                         'before': uv_before})
            continue
        if [s.material.name if s.material else None for s in o.material_slots] != mat_before:
            report['material_changed'].append({'name': name, 'why': 'copy lost materials',
                                               'before': mat_before})
            continue

    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=dist)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()

    za_a, nm_a, lv_a, le_a = stats(mesh)
    v_a, e_a, f_a = len(mesh.vertices), len(mesh.edges), len(mesh.polygons)
    uv_after = [uv.name for uv in mesh.uv_layers]
    mat_after = [s.material.name if s.material else None for s in o.material_slots]

    if za_a != 0:
        report['za_not_zero'].append({'name': name, 'dist': dist, 'za_before': za_b, 'za_after': za_a})
    if nm_a != nm_b:
        report['nonmanifold_changed'].append({'name': name, 'nm_before': nm_b, 'nm_after': nm_a})
    if lv_a or le_a:
        report['loose_present'].append({'name': name, 'loose_v': lv_a, 'loose_e': le_a})
    if uv_after != uv_before:
        report['uv_changed'].append({'name': name, 'before': uv_before, 'after': uv_after})
    if mat_after != mat_before or len(mesh.materials) != nmats_before:
        report['material_changed'].append({'name': name, 'before': mat_before, 'after': mat_after,
                                           'nmats': [nmats_before, len(mesh.materials)]})
    if v_a > v_b:
        report['verts_grew'].append({'name': name, 'verts_before': v_b, 'verts_after': v_a})

    report['fixed'].append({'name': name, 'dist': dist, 'copied': copied,
                            'za_before': za_b, 'za_after': za_a,
                            'nm_before': nm_b, 'nm_after': nm_a,
                            'loose_before': [lv_b, le_b], 'loose_after': [lv_a, le_a],
                            'verts': [v_b, v_a], 'edges': [e_b, e_a], 'faces': [f_b, f_a],
                            'uv_layers': uv_after, 'n_materials': nmats_before})

lost = sorted(((e['verts'][0] - e['verts'][1], e['name']) for e in report['fixed']), reverse=True)
report['verts_lost_total'] = sum(d for d, _ in lost)
report['verts_lost_top'] = [{'verts_lost': d, 'name': n} for d, n in lost[:6]]

with open(REPORT, 'w') as f:
    json.dump(report, f, indent=1)

assert not report['missing'], 'names not in the blend: %r' % report['missing'][:5]
assert not report['skipped'], 'non-mesh targets: %r' % report['skipped'][:5]
assert not report['shape_keys'], 'shape-key mesh among the targets: %r' % report['shape_keys'][:5]
assert not report['za_not_zero'], 'za not cleared: %r' % report['za_not_zero'][:3]
assert not report['nonmanifold_changed'], 'nonmanifold changed: %r' % report['nonmanifold_changed'][:3]
assert not report['loose_present'], 'loose geometry left: %r' % report['loose_present'][:3]
assert not report['uv_changed'], 'UV layers changed: %r' % report['uv_changed'][:3]
assert not report['material_changed'], 'materials changed: %r' % report['material_changed'][:3]
assert not report['verts_grew'], 'vertex count grew: %r' % report['verts_grew'][:3]
assert len(report['fixed']) == len(TARGETS), 'only %d of %d fixed' % (len(report['fixed']), len(TARGETS))
assert len(report['not_clearable']) == 15, 'expected 15 not_clearable, got %d' % len(report['not_clearable'])
assert not (set(NAMES_1E6) & set(NAMES_1E4)), 'name in both dist lists'
assert not (set(TARGETS) & set(NOT_CLEARABLE)), 'target also marked not_clearable'

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
with open(CURRENT, 'w') as fh:
    fh.write(OUT_BLEND + '\n')

print('FIX OK: %d objects dissolved (%d shared-mesh copies), za -> 0 on all, nonmanifold '
      'unchanged, no loose verts/edges, uv+materials preserved; %d verts lost in total '
      '(top: %s); %d objects left untouched (collinear-vertex survivors, see report); '
      'saved %s; CURRENT updated' % (
    len(report['fixed']), report['shared_copies'], report['verts_lost_total'],
    ', '.join('%s -%d' % (n, d) for d, n in lost[:3]), len(report['not_clearable']), OUT_BLEND))
