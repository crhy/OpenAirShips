"""READ-ONLY diagnostic probe for oas-f013.

The round-7 probe classified 139 objects as "za -> 0 at dist 1e-6" using bmesh
calc_area(), but the AUDIT (ue_ready_audit.py line 65) and the gate count za with
me.polygons p.area < 1e-10. For 30 of the 139 (5 locations x 6 shared base cover
meshes: cover36/42/65/68/69/catalogue03) the two formulas straddle the 1e-10
threshold: dissolve at 1e-6 clears calc_area-za but leaves 1-2 faces with
p.area < 1e-10 (measured by fix_oas_f013_zeroarea_clean.py, which refused to save).
This probe measures, on mesh COPY writebacks (never saves the blend), the
audit-formula za / nm / loose / vert-delta for candidate treatments, so the fix can
use the smallest surgical one:
  A : dissolve_degenerate 1e-6                (baseline - known to leave za>0)
  C : remove_doubles 1e-5 + dissolve 1e-6
  D5: dissolve_degenerate 1e-5
  D4: dissolve_degenerate 1e-4
  D3: dissolve_degenerate 1e-3                (reference: the 55-cover level)
It also dumps the pre-dissolve geometry of every near-zero face (calc_area vs
p.area, vert count, edge lengths) and the mesh-sharing pattern.

Usage: flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
    --python <abs>/blender/probe_oas_f013_za.py
Writes blender/audit/out/oas_f013_za_probe.json
"""
import bpy
import bmesh
import json
import os

OUT = '/home/rhy/strata-fleet/repos/OpenAirShips/blender/audit/out'
BASES = [
    'book_hardcover_01_cover36',
    'book_hardcover_01_cover42',
    'book_hardcover_01_cover65',
    'book_hardcover_01_cover68',
    'book_hardcover_01_cover69',
    'catalogue_hardcover_01_cover03',
]
THRESH = 1e-8  # dump faces below this (superset of the 1e-10 za threshold)


def audit_stats(me):
    """za by the audit formula; nm/loose by the audit's bmesh formulas."""
    za = sum(1 for p in me.polygons if p.area < 1e-10)
    bm = bmesh.new()
    bm.from_mesh(me)
    nm = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    lv = sum(1 for v in bm.verts if not v.link_faces)
    le = sum(1 for e in bm.edges if not e.link_faces)
    bm.free()
    return za, nm, lv, le


def writeback(me, ops):
    """Apply ops on a bmesh copy, write back to a COPY of me, measure. Never touches me."""
    work = me.copy()
    bm = bmesh.new()
    bm.from_mesh(work)
    for op in ops:
        op(bm)
    bm.to_mesh(work)
    bm.free()
    work.update()
    za, nm, lv, le = audit_stats(work)
    res = {'za': za, 'nm': nm, 'loose_v': lv, 'loose_e': le, 'verts': len(work.vertices)}
    bpy.data.meshes.remove(work)
    return res


def op_dissolve(d):
    def f(bm):
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=d)
    return f


def op_rmdoubles(d):
    def f(bm):
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=d)
    return f


CANDIDATES = {
    'A_dissolve_1e-6': [op_dissolve(1e-6)],
    'C_rmdoubles_1e-5_dissolve_1e-6': [op_rmdoubles(1e-5), op_dissolve(1e-6)],
    'D5_dissolve_1e-5': [op_dissolve(1e-5)],
    'D4_dissolve_1e-4': [op_dissolve(1e-4)],
    'D3_dissolve_1e-3': [op_dissolve(1e-3)],
}

report = []
for name in BASES:
    o = bpy.data.objects.get(name)
    if o is None or o.type != 'MESH' or o.data is None:
        report.append({'base': name, 'missing': True})
        continue
    me = o.data
    sharers = sorted(ob.name for ob in bpy.data.objects
                     if ob.type == 'MESH' and ob.data is me)
    entry = {'base': name, 'mesh': me.name, 'users': me.users, 'sharers': sharers,
             'verts': len(me.vertices), 'faces': len(me.polygons)}
    # pre-dump: near-zero faces, calc_area vs p.area (from_mesh keeps face order)
    bm = bmesh.new()
    bm.from_mesh(me)
    near = []
    for i, f in enumerate(bm.faces):
        ca = f.calc_area()
        pa = me.polygons[i].area if i < len(me.polygons) else None
        if ca < THRESH or (pa is not None and pa < THRESH):
            near.append({'idx': i, 'calc_area': ca, 'p_area': pa,
                         'n_verts': len(f.verts),
                         'edge_lens': sorted(round(e.calc_length(), 9) for e in f.edges)})
    entry['near_zero_faces'] = near
    entry['za_audit_before'] = audit_stats(me)[0]
    entry['za_bmesh_before'] = sum(1 for f in bm.faces if f.calc_area() < 1e-10)
    bm.free()
    entry['candidates'] = {k: writeback(me, ops) for k, ops in CANDIDATES.items()}
    report.append(entry)

with open(os.path.join(OUT, 'oas_f013_za_probe.json'), 'w') as f:
    json.dump(report, f, indent=1)
print('ZA PROBE OK: %d bases measured, wrote oas_f013_za_probe.json' % len(report))
