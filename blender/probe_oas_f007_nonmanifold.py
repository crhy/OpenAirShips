"""oas-f007 diagnosis of the 519 nonmanifold majors. READ-ONLY (never saves the file).

Usage: flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" --python <abs>/blender/probe_oas_f007_nonmanifold.py

For each target object (tasks/oas-f007-gone-ids.txt minus the 'nonmanifold:' prefix): raw edge
census (1-face boundary / 0-face wire / >=3-face interior, cross-checked against the audit
detail count), then a simulated repair in the task's order - remove_doubles(0.0001 m),
degenerate/duplicate-face removal, wire + loose deletion, normal recalc (flip count), boundary
hole fill - with the nonmanifold census after every step and the residual (interior edges,
unfilled boundary chains). Per-object verdict: can the recipe reach 0 nonmanifold edges?
Writes blender/audit/out/oas_f007_diagnosis.json.
"""
import bpy, bmesh, json, os, re

OUT = '/home/rhy/strata-fleet/repos/OpenAirShips/blender/audit/out'
TARGETS = '/home/rhy/strata-fleet/tasks/oas-f007-gone-ids.txt'
AUDIT = os.path.join(OUT, 'audit.json')
DIST = 0.0001

names = []
for line in open(TARGETS):
    line = line.strip()
    if line:
        assert line.startswith('nonmanifold:'), line
        names.append(line[len('nonmanifold:'):])
assert len(names) == 519, len(names)

audit_nm = {}
for f in json.load(open(AUDIT)):
    if f['check'] == 'nonmanifold':
        m = re.match(r'(\d+) edge', f['detail'])
        audit_nm[f['object']] = int(m.group(1)) if m else None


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


def boundary_components(bm):
    beds = [e for e in bm.edges if len(e.link_faces) == 1]
    if not beds:
        return 0, 0, 0, 0
    seen = set()
    loops = chains = 0
    loop_edges = 0
    biggest = 0
    for e in beds:
        if id(e) in seen:
            continue
        comp = []
        stack = [e]
        vis = set()
        while stack:
            ed = stack.pop()
            if id(ed) in vis:
                continue
            vis.add(id(ed))
            comp.append(ed)
            for v in ed.verts:
                for e2 in v.link_edges:
                    if len(e2.link_faces) == 1 and id(e2) not in vis:
                        stack.append(e2)
        for ed in comp:
            seen.add(id(ed))
        deg = {}
        for ed in comp:
            for v in ed.verts:
                deg[id(v)] = deg.get(id(v), 0) + 1
        if all(d == 2 for d in deg.values()):
            loops += 1
            loop_edges += len(comp)
        else:
            chains += 1
        biggest = max(biggest, len(comp))
    return loops, chains, loop_edges, biggest


report = {'dist': DIST, 'objects': {}, 'summary': {}}
verdicts = {'clean_after_merge': 0, 'clean_after_recipe': 0, 'residual': 0, 'missing': 0}
flip_total = 0
for n in sorted(names):
    o = bpy.data.objects.get(n)
    if o is None or o.type != 'MESH':
        report['objects'][n] = {'error': 'missing or not MESH'}
        verdicts['missing'] += 1
        continue
    me = o.data
    users = [x.name for x in bpy.data.objects if x.type == 'MESH' and x.data is me]
    all_users_targets = me.users == len(users) and all(u in names for u in users)

    bm = bmesh.new()
    bm.from_mesh(me)
    b0, w0, i0 = census(bm)
    nm0 = b0 + w0 + i0
    audit_n = audit_nm.get(n)

    dup_raw = 0
    seen_k = set()
    for f in bm.faces:
        k = tuple(sorted((round(v.co.x, 6), round(v.co.y, 6), round(v.co.z, 6)) for v in f.verts))
        if k in seen_k:
            dup_raw += 1
        else:
            seen_k.add(k)

    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=DIST)
    v1 = len(bm.verts)
    b1, w1, i1 = census(bm)

    bm.verts.index_update()
    seen = set()
    degen = 0
    dups = 0
    kill = []
    for f in bm.faces:
        if len(f.verts) < 3 or f.calc_area() < 1e-12:
            degen += 1
            kill.append(f)
            continue
        k = frozenset(v.index for v in f.verts)
        if k in seen:
            dups += 1
            kill.append(f)
        else:
            seen.add(k)
    if kill:
        bmesh.ops.delete(bm, geom=kill, context='FACES_ONLY')
    b2, w2, i2 = census(bm)

    wire = [e for e in bm.edges if not e.link_faces]
    if wire:
        bmesh.ops.delete(bm, geom=wire, context='EDGES')
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
    b3, w3, i3 = census(bm)

    flipped = 0
    bm.verts.index_update()
    fmap = {}
    for f in bm.faces:
        fmap[frozenset(v.index for v in f.verts)] = f.normal.copy()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        old = fmap.get(frozenset(v.index for v in f.verts))
        if old is not None and old.dot(f.normal) < -0.99:
            flipped += 1
    flip_total += flipped

    loops, chains, loop_edges, biggest = boundary_components(bm)
    beds = [e for e in bm.edges if len(e.link_faces) == 1]
    b4 = w4 = i4 = 0
    fill_error = None
    if beds:
        try:
            bmesh.ops.holes_fill(bm, edges=beds, sides=0)
            b4, w4, i4 = census(bm)
        except Exception as ex:
            b4 = w4 = i4 = -1
            fill_error = str(ex)
    nm_final = b4 + w4 + i4 if b4 >= 0 else -1

    bb = [min(v.co[i] for v in me.vertices) for i in range(3)] + \
         [max(v.co[i] for v in me.vertices) for i in range(3)]
    rec = {
        'verts': len(me.vertices), 'faces': len(me.polygons),
        'mesh_users': me.users, 'all_users_targets': all_users_targets,
        'modifiers': len(o.modifiers),
        'uv_layers': [u.name for u in me.uv_layers],
        'materials': len(me.materials),
        'audit_nm': audit_n, 'raw_nm': nm0, 'raw_b': b0, 'raw_w': w0, 'raw_i': i0,
        'merged_verts': len(me.vertices) - v1,
        'after_merge_nm': b1 + w1 + i1, 'after_merge_b': b1, 'after_merge_w': w1, 'after_merge_i': i1,
        'dup_faces_removed': dups, 'degen_faces_removed': degen, 'dup_faces_raw': dup_raw,
        'after_dedup_nm': b2 + w2 + i2,
        'after_loose_nm': b3 + w3 + i3, 'wire_removed': len(wire), 'loose_removed': len(loose),
        'normals_flipped': flipped,
        'boundary_loops': loops, 'boundary_chains': chains, 'loop_edges': loop_edges,
        'biggest_component': biggest,
        'after_fill_nm': nm_final, 'after_fill_b': b4, 'after_fill_w': w4, 'after_fill_i': i4,
        'verdict': 'clean' if nm_final == 0 else 'residual',
        'bbox': [round(x, 3) for x in bb],
    }
    if fill_error:
        rec['fill_error'] = fill_error
    report['objects'][n] = rec
    if nm_final == 0 and (b1 + w1 + i1) == 0:
        verdicts['clean_after_merge'] += 1
    elif nm_final == 0:
        verdicts['clean_after_recipe'] += 1
    else:
        verdicts['residual'] += 1
    bm.free()
    if len(report['objects']) % 50 == 0:
        print('progress %d/%d' % (len(report['objects']), 519), flush=True)

objs = [(n, r) for n, r in report['objects'].items() if 'raw_nm' in r]
objs.sort(key=lambda kv: -kv[1]['raw_nm'])
report['summary'] = verdicts
report['normals_flipped_total'] = flip_total
report['summary']['worst_raw'] = [
    [n, r['raw_nm'], r['raw_b'], r['raw_w'], r['raw_i'], r['after_fill_nm']]
    for n, r in objs[:15]]
report['summary']['audit_mismatch'] = [n for n, r in objs
                                       if r['audit_nm'] is not None and r['audit_nm'] != r['raw_nm']]

os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, 'oas_f007_diagnosis.json'), 'w') as fh:
    json.dump(report, fh, indent=1)
print('DIAGNOSIS DONE -> %s' % os.path.join(OUT, 'oas_f007_diagnosis.json'))
print('verdicts:', verdicts, 'normals_flipped_total:', flip_total)
print('audit_mismatch:', len(report['summary']['audit_mismatch']))
print('worst_raw:', report['summary']['worst_raw'][:5])