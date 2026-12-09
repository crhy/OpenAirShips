"""READ-ONLY diagnostic probe for oas-f013, part 2: the exact surviving za faces.

Part 1 (oas_f013_za_probe.json) showed: at dist 1e-4, cover68/69/catalogue03 clear
(za=0, 0 verts lost), but cover36/42/65 each keep exactly 1 za face; cover36 clears
only at 1e-3 with 263 verts lost (30% - the rejected over-dissolve class). This probe
dumps the SURVIVING faces' exact geometry after 1e-4 / 5e-4 / 1e-3 writebacks and the
full pre-dissolve za list, so the fix can tell "clearable at a slightly larger dist"
from "geometrically un-removable" (collinear-vertex faces with cm-scale edges).

Never saves. Usage: flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
    --python <abs>/blender/probe_oas_f013_za2.py
Writes blender/audit/out/oas_f013_za2_probe.json
"""
import bpy
import bmesh
import json

OUT = '/home/rhy/strata-fleet/repos/OpenAirShips/blender/audit/out'
BASES = ['book_hardcover_01_cover36', 'book_hardcover_01_cover42', 'book_hardcover_01_cover65']
DISTS = {'D4': 1e-4, 'D5e4': 5e-4, 'D7e4': 7e-4, 'D3': 1e-3}


def za_faces(me):
    """Every face the AUDIT counts (p.area < 1e-10), with geometry. from_mesh keeps
    face order, so bm.faces[i] <-> me.polygons[i]."""
    bm = bmesh.new()
    bm.from_mesh(me)
    out = []
    for i, f in enumerate(bm.faces):
        pa = me.polygons[i].area
        if pa < 1e-10:
            out.append({'idx': i, 'calc_area': f.calc_area(), 'p_area': pa,
                        'n_verts': len(f.verts),
                        'edge_lens': sorted(round(e.calc_length(), 9) for e in f.edges),
                        'verts': [[round(c, 9) for c in v.co] for v in f.verts]})
    bm.free()
    return out


def counts(me):
    za = sum(1 for p in me.polygons if p.area < 1e-10)
    bm = bmesh.new()
    bm.from_mesh(me)
    nm = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    lv = sum(1 for v in bm.verts if not v.link_faces)
    le = sum(1 for e in bm.edges if not e.link_faces)
    bm.free()
    return {'za': za, 'nm': nm, 'loose_v': lv, 'loose_e': le, 'verts': len(me.vertices)}


report = []
for name in BASES:
    o = bpy.data.objects.get(name)
    me = o.data
    entry = {'base': name, 'verts': len(me.vertices),
             'za_before': za_faces(me), 'counts_before': counts(me)}
    for label, d in DISTS.items():
        work = me.copy()
        bm = bmesh.new()
        bm.from_mesh(work)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=d)
        bm.to_mesh(work)
        bm.free()
        work.update()
        entry[label] = {'dist': d, 'counts': counts(work), 'za_faces': za_faces(work)}
        bpy.data.meshes.remove(work)
    report.append(entry)

with open(OUT + '/oas_f013_za2_probe.json', 'w') as f:
    json.dump(report, f, indent=1)
print('ZA2 PROBE OK: %d bases, wrote oas_f013_za2_probe.json' % len(report))
