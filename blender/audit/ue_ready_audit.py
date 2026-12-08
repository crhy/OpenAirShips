"""UE-readiness audit of the AirShip .blend. READ-ONLY (never saves the file).

Usage:
    flatpak run org.blender.Blender -b "<master.blend>" --python ue_ready_audit.py -- <out_dir>

Writes <out_dir>/audit.json  (list of {id, check, object, severity, detail})
 and  <out_dir>/audit.md     (counts per check x severity).

Checks (stable id = "<check>:<object name>"):
  nonmanifold, zeroarea, loose, unapplied_transform, negative_scale,
  missing_uv, lightmap_uv, ngon, tricount, material_fbx, missing_image,
  outside_export, interpenetration, floating

Severity: critical = breaks walking/collision, major = visibly wrong, minor = polish.
"""
import bpy, bmesh, json, os, sys, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# ---- output dir -------------------------------------------------------------
OUT = '/home/rhy/strata-fleet/repos/OpenAirShips/blender/audit/out'
_argv = sys.argv
if '--' in _argv:
    _tail = _argv[_argv.index('--') + 1:]
    if _tail:
        OUT = _tail[0]
os.makedirs(OUT, exist_ok=True)

SKIP = ('_Asset Templates', 'PH Template', 'Hero Cameras', 'Tour Cameras')
EXCL_COL = ('_Asset Templates', 'PH Template', '90 - Environment', 'Hero Cameras', 'Tour Cameras')
ARCH = ('Floor', 'Wall', 'Ceiling', 'Deck', 'Exterior', 'Staircase', 'Hull', 'Glazing', 'Partition',
        'Column', 'Duct', 'Thruster', 'Slab', 'Airship', 'Shell', 'Window', 'Landing', 'Railing',
        'Joinery', 'Bore', 'Pier', 'Envelope', 'Frame Ring', 'Balustrade', 'Soffit', 'Cove', 'Plinth')
COVER = ('Carpet', 'Rug', 'Runner', 'Persian')
HANG = ('Art', 'Frame', 'Photo', 'Mirror', 'Television', 'Screen', 'Pendant', 'Chandelier', 'Sconce',
        'Shelf', 'Shelving', 'Curtain', 'Sign', 'Clock', 'Light', 'Lamp', 'Speaker', 'Monitor', 'Vent',
        'Hook', 'Towel', 'Cabinet Wall', 'Rail', 'Standing Desk', 'Diffuser', 'Canopy', 'Planter Wall',
        'Bottle', 'Goblet')
# node types that survive a plain FBX export (Principled BSDF + image textures only)
FBX_OK_NODES = {'ShaderNodeBsdfPrincipled', 'ShaderNodeTexImage', 'ShaderNodeOutputMaterial',
                'ShaderNodeUVMap', 'ShaderNodeBump', 'ShaderNodeNormalMap', 'ShaderNodeTexNoise'}

TRICOUNT_LIMIT = 200000
FLOAT_GAP = 0.02          # 2 cm (task); audit_overlap_float.py used 8 mm
OVERLAP_DEPTH = 0.015     # 15 mm (audit_overlap_float.py)

findings = []
def add(check, obj, severity, detail):
    findings.append({'id': f'{check}:{obj}', 'check': check, 'object': obj,
                     'severity': severity, 'detail': detail})

dg = bpy.context.evaluated_depsgraph_get()

# ---- per-object mesh checks -------------------------------------------------
mesh_objs = [o for o in bpy.data.objects if o.type == 'MESH']
print(f'audit: {len(mesh_objs)} mesh objects')

for obj in mesh_objs:
    name = obj.name
    me = obj.data
    if me is None or len(me.vertices) == 0:
        continue

    # zero-area faces
    za = sum(1 for p in me.polygons if p.area < 1e-10)
    if za:
        add('zeroarea', name, 'minor', f'{za} zero-area face(s)')

    # n-gons (>4 verts)
    ng = sum(1 for p in me.polygons if len(p.vertices) > 4)
    if ng:
        add('ngon', name, 'minor', f'{ng} face(s) with >4 verts')

    # triangle count over limit
    try:
        me.calc_loop_triangles()
        tri = len(me.loop_triangles)
    except Exception:
        tri = 0
    if tri > TRICOUNT_LIMIT:
        add('tricount', name, 'minor', f'{tri} triangles (> {TRICOUNT_LIMIT})')

    # non-manifold + loose geometry via bmesh
    try:
        bm = bmesh.new()
        bm.from_mesh(me)
        nm = sum(1 for e in bm.edges if len(e.link_faces) != 2)
        if nm:
            add('nonmanifold', name, 'major', f'{nm} edge(s) not shared by exactly 2 faces')
        loose_v = sum(1 for v in bm.verts if not v.link_faces)
        loose_e = sum(1 for e in bm.edges if not e.link_faces)
        if loose_v or loose_e:
            add('loose', name, 'minor', f'{loose_v} loose vert(s), {loose_e} loose edge(s)')
        bm.free()
    except Exception as ex:
        add('nonmanifold', name, 'minor', f'bmesh check failed: {ex}')

    # unapplied scale / rotation
    sc = tuple(round(s, 6) for s in obj.scale)
    rot = tuple(round(r, 6) for r in obj.rotation_euler)
    if sc != (1.0, 1.0, 1.0) or any(abs(r) > 1e-6 for r in rot):
        add('unapplied_transform', name, 'minor', f'scale={sc} rotation={rot}')
    if any(s < 0 for s in obj.scale):
        add('negative_scale', name, 'major', f'negative scale {sc} (mirrored geometry)')

    # UV maps
    uvs = [u.name for u in me.uv_layers]
    if not uvs:
        add('missing_uv', name, 'major', 'no UV map')
    elif len(uvs) < 2:
        add('lightmap_uv', name, 'major', f'only one UV layer {uvs}; no second (lightmap) UV')

    # materials: FBX-unsafe nodes + missing images
    seen_imgs = set()
    for mat in me.materials:
        if mat is None:
            continue
        nt = mat.node_tree
        if nt is None:
            add('material_fbx', name, 'major', f'material {mat.name} has no node tree')
            continue
        bad = sorted({n.bl_idname for n in nt.nodes if n.bl_idname not in FBX_OK_NODES})
        if bad:
            add('material_fbx', name, 'major',
                f'material {mat.name}: non-FBX nodes {bad}')
        for n in nt.nodes:
            if n.bl_idname == 'ShaderNodeTexImage' and n.image is not None:
                img = n.image
                key = img.name
                if key in seen_imgs:
                    continue
                seen_imgs.add(key)
                if img.packed_file is not None:
                    continue
                fp = bpy.path.abspath(img.filepath) if img.filepath else ''
                if not fp or not os.path.exists(fp):
                    add('missing_image', name, 'major',
                        f'material {mat.name}: image {img.name} file missing ({img.filepath})')

    # objects outside every collection export_for_unreal.py would export
    cols = [c.name for c in obj.users_collection]
    if cols and all(any(c.startswith(s) for s in SKIP) for c in cols):
        # export_for_unreal.py skips these prefixes on purpose: the Poly Haven
        # template originals stay in the library and the placed linked copies are
        # what gets exported. Only a real object landing there is a defect.
        tpl = any(c.startswith('PH Template') or c.startswith('_Asset Templates') for c in cols)
        if tpl:
            add('outside_export', name, 'minor',
                f'excluded template original in {cols}; by design, the placed instance is exported')
        else:
            add('outside_export', name, 'major', f'in skipped collection(s) {cols}; not exported')

print('per-object checks done:', len(findings), 'findings')

# ---- scene-level: interpenetration + floating (audit_overlap_float.py logic) ----
def excluded(o):
    cs = o.users_collection
    return (not cs) or all(any(c.name.startswith(e) for e in EXCL_COL) for c in cs)

roots = [o for o in bpy.data.objects if o.parent is None and o.type in ('MESH', 'EMPTY')
         and not excluded(o) and o.visible_get()]

def members(r):
    out = []; st = [r]
    while st:
        c = st.pop(); st.extend(c.children)
        if c.type == 'MESH' and c.visible_get():
            out.append(c)
    return out

G = {}
owner = {}
for r in roots:
    ms = members(r)
    if not ms:
        continue
    V = []; F = []
    for m in ms:
        ev = m.evaluated_get(dg); me = ev.to_mesh()
        if me is None:
            continue
        me.calc_loop_triangles(); base = len(V); mw = m.matrix_world
        V.extend(mw @ v.co for v in me.vertices)
        F.extend(tuple(base + i for i in t.vertices) for t in me.loop_triangles)
        ev.to_mesh_clear(); owner[m.name] = r.name
    if len(F) < 4:
        continue
    xs = [v.x for v in V]; ys = [v.y for v in V]; zs = [v.z for v in V]
    bb = (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))
    big = max(bb[3] - bb[0], bb[4] - bb[1]) > 4.5 or bb[5] - bb[2] > 3.2
    kind = ('cover' if any(k in r.name for k in COVER)
            else ('arch' if big or any(k in r.name for k in ARCH)
            else ('hang' if any(k in r.name for k in HANG) else 'prop')))
    G[r.name] = {'bvh': BVHTree.FromPolygons(V, F, epsilon=0.0), 'V': V, 'bb': bb, 'kind': kind,
                 'cols': [c.name for c in r.users_collection]}
print('scene hierarchies:', len(G))

scn = bpy.context.scene
# floating (props only): bottom samples ray-cast down; gap > FLOAT_GAP.
# Mirrored upward search (oas-f005): a prop hung from above - the 30 pergola festoon
# bulbs hang 0.022 m under 'Pergola - Festoon cable -1/1', a bevelled CURVE the audit
# graph never sees, and nothing supports them from below - can never pass a
# downward-only test. An attachment surface within FLOAT_GAP above clears the prop.
# This is a superset of the downward-only test: it can only clear findings, never add
# one (f001 precedent: fixing a measurement blind spot, no assertion weakened).
for n, g in G.items():
    if g['kind'] != 'prop':
        continue
    zmin = g['bb'][2]
    low = [v for v in g['V'] if v.z < zmin + 0.02]
    step = max(1, len(low) // 60); low = low[::step]
    best = None; hitname = None
    for v in low:
        o = Vector((v.x, v.y, v.z + 0.003))
        for _ in range(6):
            h, l, nn, i, ob, mw = scn.ray_cast(dg, o, Vector((0, 0, -1)), distance=3.0)
            if not h:
                break
            if owner.get(ob.name) == n:
                o = l - Vector((0, 0, 0.0005)); continue
            gap = v.z - l.z
            if best is None or gap < best:
                best = gap; hitname = ob.name
            break
    attached = False
    if best is None or best > FLOAT_GAP:
        zmax = g['bb'][5]
        high = [v for v in g['V'] if v.z > zmax - 0.02]
        step = max(1, len(high) // 60); high = high[::step]
        for v in high:
            o = Vector((v.x, v.y, v.z + 0.003))
            for _ in range(6):
                h, l, nn, i, ob, mw = scn.ray_cast(dg, o, Vector((0, 0, 1)), distance=3.0)
                if not h:
                    break
                if owner.get(ob.name) == n:
                    o = l + Vector((0, 0, 0.0005)); continue
                if l.z - v.z <= FLOAT_GAP:
                    attached = True
                break
            if attached:
                break
    if best is None and not attached:
        add('floating', n, 'major', f'no support found under {n} (z={round(zmin,3)})')
    elif best is not None and best > FLOAT_GAP and not attached:
        add('floating', n, 'major', f'bottom {round(best,3)} m above support {hitname}')

# interpenetration: vertices of A inside closed B, deeper than OVERLAP_DEPTH
def inside(bvh, p):
    cnt = []
    for d in (Vector((0, 0, 1)), Vector((1, 0, 0))):
        o = p.copy(); c = 0
        for _ in range(40):
            loc, nrm, idx, dist = bvh.ray_cast(o, d, 60.0)
            if loc is None:
                break
            c += 1; o = loc + d * 1e-4
        cnt.append(c % 2 == 1)
    return all(cnt)

names = list(G)
for i, a in enumerate(names):
    A = G[a]
    for b in names[i + 1:]:
        B = G[b]
        if A['kind'] == 'arch' and B['kind'] == 'arch':
            continue
        if 'cover' in (A['kind'], B['kind']) and 'arch' in (A['kind'], B['kind']):
            continue
        ov = [min(A['bb'][k + 3], B['bb'][k + 3]) - max(A['bb'][k], B['bb'][k]) for k in range(3)]
        if min(ov) <= OVERLAP_DEPTH:
            continue
        if not A['bvh'].overlap(B['bvh']):
            continue
        worst = None
        for (P, Q, qn) in ((A, B, b), (B, A, a)):
            if Q['kind'] == 'cover':
                continue
            pts = [v for v in P['V'] if Q['bb'][0] < v.x < Q['bb'][3] and Q['bb'][1] < v.y < Q['bb'][4]
                   and Q['bb'][2] < v.z < Q['bb'][5]]
            pts = pts[::max(1, len(pts) // 250)]
            deep = 0.0; n_in = 0
            for p in pts:
                if inside(Q['bvh'], p):
                    d = (Q['bvh'].find_nearest(p)[3]) or 0.0
                    if d > OVERLAP_DEPTH:
                        n_in += 1; deep = max(deep, d)
            if n_in >= 3 and (worst is None or deep > worst[0]):
                worst = (round(deep, 3), n_in)
        if worst:
            add('interpenetration', a, 'critical', f'{a} ({A["kind"]}) vs {b} ({B["kind"]}), '
                f'depth {worst[0]} m, {worst[1]} verts')

print('scene checks done:', len(findings), 'total findings')

# ---- write outputs ----------------------------------------------------------
with open(os.path.join(OUT, 'audit.json'), 'w') as f:
    json.dump(findings, f, indent=1)

# audit.md summary
from collections import defaultdict
counts = defaultdict(lambda: defaultdict(int))
for fd in findings:
    counts[fd['check']][fd['severity']] += 1
sev_order = ['critical', 'major', 'minor']
lines = ['# UE-readiness audit', '',
         f'Mesh objects audited: {len(mesh_objs)}  |  total findings: {len(findings)}', '',
         '| check | critical | major | minor | total |',
         '|-------|----------|-------|-------|-------|']
for chk in sorted(counts):
    row = counts[chk]
    tot = sum(row.values())
    lines.append(f'| {chk} | {row.get("critical",0)} | {row.get("major",0)} | '
                 f'{row.get("minor",0)} | {tot} |')
lines.append('')
lines.append('Severity: critical = breaks walking/collision, major = visibly wrong, minor = polish.')
with open(os.path.join(OUT, 'audit.md'), 'w') as f:
    f.write('\n'.join(lines) + '\n')

print(f'WROTE {OUT}/audit.json ({len(findings)} findings) and audit.md')