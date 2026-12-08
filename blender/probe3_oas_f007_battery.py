"""oas-f007 probe 3: strategy battery on the 87 residuals. READ-ONLY (never saves).

For each representative residual object, try candidate repair strategies and report
the resulting census (boundary, wire, interior) so we can pick a per-object fix that
drives nm to 0. Strategies:
  ladder@<d>   : merge@d + dedup + loose + recalc + fill
  nomerge      : dedup + loose + recalc + fill (no merge)
  +solidify    : best recipe then solidify every lone-sheet face (all edges boundary)
Also: lone-sheet count, interior-edge samples, boundary component decomposition.
Writes blender/audit/out/oas_f007_probe3.json and prints a summary.
"""
import bpy, bmesh, json, os

OUT = '/home/rhy/strata-fleet/repos/OpenAirShips/blender/audit/out'

REPS = [
    'Meadow - Dense fine grass blade clusters',
    'sofa_03',
    'ClassicNightstand_01',
    'Wailau - Waterfall 01',
    'Water feature - Gentle cascade 01',
    'wine_bottles_01_bordeaux',
    'wine_bottles_01_burgundy',
    'mantel_clock_01',
    'Dining - Chair E1 | dining_chair_02',
    'bar_chair_round_01',
    'Central Staircase - Main Spiral',
    'Central Staircase - Curved Segment A',
    'gaming_console',
    'Scale Reference - Aya (Seated, Sun Deck)',
    'Airship - Complete Exterior',
    'vintage_cabinet_01_body',
    'Library - Cabinet | vintage_cabinet_01_door_01',
    'standing_picture_frame_01',
    'vintage_grandfather_clock_01_Body',
    'ArmChair_01',
]
DISTANCES = [0.0001, 0.0005, 0.001, 0.005, 0.01]


def census(bm):
    b = w = i = 0
    for e in bm.edges:
        n = len(e.link_faces)
        if n == 1:
            b += 1
        elif n == 0:
            w += 1
        elif n > 2:
            i += 1
    return b, w, i


def clean(bm):
    """dedup faces, degen faces, loose verts/edges. Returns counts."""
    bm.verts.index_update()
    bm.faces.index_update()
    kill = []
    seen = set()
    dup = degen = 0
    for f in bm.faces:
        if len(f.verts) < 3 or f.calc_area() < 1e-12:
            kill.append(f)
            degen += 1
            continue
        k = frozenset(v.index for v in f.verts)
        if k in seen:
            kill.append(f)
            dup += 1
        else:
            seen.add(k)
    if kill:
        bmesh.ops.delete(bm, geom=kill, context='FACES_ONLY')
    wire = [e for e in bm.edges if not e.link_faces]
    if wire:
        bmesh.ops.delete(bm, geom=wire, context='EDGES')
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
    return dup, degen, len(wire), len(loose)


def fill(bm):
    """holes_fill on boundary edges, up to 16 sides, only if the fill stays in bounds."""
    bm.verts.index_update()
    bm.edges.index_update()
    beds = [e for e in bm.edges if len(e.link_faces) == 1]
    if not beds:
        return 0
    try:
        ret = bmesh.ops.holes_fill(bm, edges=beds, sides=16)
        return len([g for g in ret['faces']])
    except Exception:
        return -1


def lone_sheets(bm):
    return [f for f in bm.faces if len(f.verts) >= 3
            and all(len(e.link_faces) == 1 for e in f.edges)]


def interior_samples(bm, limit=5):
    out = []
    for e in bm.edges:
        if len(e.link_faces) > 2:
            out.append({'k': len(e.link_faces),
                        'co': [round(c, 4) for c in ((e.verts[0].co + e.verts[1].co) / 2)],
                        'areas': [round(f.calc_area(), 6) for f in e.link_faces],
                        'norms': [[round(c, 2) for c in f.normal] for f in e.link_faces]})
            if len(out) >= limit:
                break
    return out


def boundary_components(bm):
    bm.verts.index_update()
    bm.edges.index_update()
    beds = [e for e in bm.edges if len(e.link_faces) == 1]
    if not beds:
        return {'loops': 0, 'chains': 0, 'loop_edges': 0, 'chain_edges': 0, 'biggest': 0}
    seen = set()
    loops = chains = loop_edges = chain_edges = biggest = 0
    for e in beds:
        if e.index in seen:
            continue
        comp = []
        stack = [e]
        vis = set()
        while stack:
            ed = stack.pop()
            if ed.index in vis:
                continue
            vis.add(ed.index)
            comp.append(ed)
            for v in ed.verts:
                for e2 in v.link_edges:
                    if len(e2.link_faces) == 1 and e2.index not in vis:
                        stack.append(e2)
        for ed in comp:
            seen.add(ed.index)
        deg = {}
        for ed in comp:
            for v in ed.verts:
                deg[v.index] = deg.get(v.index, 0) + 1
        open_ends = sum(1 for d in deg.values() if d == 1)
        if open_ends == 0:
            loops += 1
            loop_edges += len(comp)
        else:
            chains += 1
            chain_edges += len(comp)
        biggest = max(biggest, len(comp))
    return {'loops': loops, 'chains': chains, 'loop_edges': loop_edges,
            'chain_edges': chain_edges, 'biggest': biggest}


def recipe(o, dist, do_solidify=False):
    me = o.data
    bm = bmesh.new()
    bm.from_mesh(me)
    v0 = len(bm.verts)
    if dist is not None:
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=dist)
    merged = v0 - len(bm.verts)
    dup, degen, wire, loose = clean(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    filled = fill(bm)
    b1, w1, i1 = census(bm)
    ls = lone_sheets(bm)
    solid = 0
    if do_solidify and ls:
        try:
            bmesh.ops.solidify(bm, geom=ls, thickness=0.0001)
            solid = len(ls)
        except Exception:
            solid = -1
    b2, w2, i2 = census(bm)
    bc = boundary_components(bm)
    isamp = interior_samples(bm)
    bm.free()
    return {'merged': merged, 'dup': dup, 'degen': degen, 'wire': wire, 'loose': loose,
            'filled': filled, 'pre_census': [b1, w1, i1], 'lone_sheets': len(ls),
            'solidified': solid, 'post_census': [b2, w2, i2],
            'components': bc, 'interior_samples': isamp}


report = {}
for n in REPS:
    o = bpy.data.objects.get(n)
    if o is None:
        report[n] = {'error': 'missing'}
        continue
    rec = {'verts': len(o.data.vertices), 'faces': len(o.data.polygons),
           'uv_layers': [u.name for u in o.data.uv_layers],
           'materials': len(o.data.materials)}
    rec['nomerge'] = recipe(o, None)
    for d in DISTANCES:
        rec['merge_%s' % d] = recipe(o, d)
    # best single recipe + solidify
    rec['merge_0.0001_solidify'] = recipe(o, 0.0001, do_solidify=True)
    report[n] = rec
    pr = rec['merge_0.0001']['post_census']
    print('== %s' % n, flush=True)
    print('   nomerge post:', rec['nomerge']['post_census'], 'filled=%s lone=%d' % (rec['nomerge']['filled'], rec['nomerge']['lone_sheets']))
    for d in DISTANCES:
        r = rec['merge_%s' % d]
        print('   merge %-7s merged=%-6d post=%s filled=%s lone=%d' % (d, r['merged'], r['post_census'], r['filled'], r['lone_sheets']))
    rs = rec['merge_0.0001_solidify']
    print('   +solidify post:', rs['post_census'], 'solid=%d lone=%d' % (rs['solidified'], rs['lone_sheets']))

with open(os.path.join(OUT, 'oas_f007_probe3.json'), 'w') as fh:
    json.dump(report, fh)
print('WROTE', os.path.join(OUT, 'oas_f007_probe3.json'))