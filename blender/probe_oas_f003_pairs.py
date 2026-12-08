"""READ-ONLY probe for oas-f003: dump the geometry facts behind each of the 41
interpenetration findings so the fix script can choose per-pair moves.

Replicates ue_ready_audit.py's hierarchy/BVH/kind/inside logic exactly, then for
every interpenetration finding prints:
  - both hierarchies: kind, bbox, member meshes, tri count
  - the movable side's support (floating-check raycast: best gap + support object)
  - where the deep overlap is (centroid of the inside verts, per direction)
  - neighbouring hierarchies within 0.6 m of the movable side's bbox
  - per horizontal direction: the step at which bbox overlap drops to <= 0.015
  - for lift-type ids: the support surface z directly under the prop

Usage: flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
    --python <abs>/blender/probe_oas_f003_pairs.py
Writes blender/audit/out/oas_f003_probe.json + prints a compact summary.
"""
import bpy, json, os, sys, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

OUT = '/home/rhy/strata-fleet/repos/OpenAirShips/blender/audit/out'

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
OVERLAP_DEPTH = 0.015
FLOAT_GAP = 0.02

dg = bpy.context.evaluated_depsgraph_get()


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
    V = []; F = []; ntri = 0
    for m in ms:
        ev = m.evaluated_get(dg); me = ev.to_mesh()
        if me is None:
            continue
        me.calc_loop_triangles(); base = len(V); mw = m.matrix_world
        V.extend(mw @ v.co for v in me.vertices)
        F.extend(tuple(base + i for i in t.vertices) for t in me.loop_triangles)
        ntri += len(me.loop_triangles)
        ev.to_mesh_clear(); owner[m.name] = r.name
    if len(F) < 4:
        continue
    xs = [v.x for v in V]; ys = [v.y for v in V]; zs = [v.z for v in V]
    bb = (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))
    big = max(bb[3] - bb[0], bb[4] - bb[1]) > 4.5 or bb[5] - bb[2] > 3.2
    kind = ('cover' if any(k in r.name for k in COVER)
            else ('arch' if big or any(k in r.name for k in ARCH)
            else ('hang' if any(k in r.name for k in HANG) else 'prop')))
    G[r.name] = {'bvh': BVHTree.FromPolygons(V, F, epsilon=0.0), 'V': V, 'F': F, 'bb': bb,
                 'kind': kind, 'ntri': ntri, 'members': [m.name for m in ms],
                 'cols': [c.name for c in r.users_collection]}
print('hierarchies:', len(G))

scn = bpy.context.scene


def support_of(name):
    """Replicate the audit's floating raycast for one hierarchy."""
    g = G[name]
    zmin = g['bb'][2]
    low = [v for v in g['V'] if v.z < zmin + 0.02]
    if not low:
        return None, None
    step = max(1, len(low) // 60); low = low[::step]
    best = None; hitname = None
    for v in low:
        o = Vector((v.x, v.y, v.z + 0.003))
        for _ in range(6):
            h, l, nn, i, ob, mw = scn.ray_cast(dg, o, Vector((0, 0, -1)), distance=3.0)
            if not h:
                break
            if owner.get(ob.name) == name:
                o = l - Vector((0, 0, 0.0005)); continue
            gap = v.z - l.z
            if best is None or gap < best:
                best = gap; hitname = ob.name
            break
    return best, hitname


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


def deep_verts(P, Q):
    """Vertices of P inside Q's bbox with depth > OVERLAP_DEPTH (audit sampling)."""
    pts = [v for v in P['V'] if Q['bb'][0] < v.x < Q['bb'][3] and Q['bb'][1] < v.y < Q['bb'][4]
           and Q['bb'][2] < v.z < Q['bb'][5]]
    pts = pts[::max(1, len(pts) // 250)]
    out = []
    for p in pts:
        if inside(Q['bvh'], p):
            d = (Q['bvh'].find_nearest(p)[3]) or 0.0
            if d > OVERLAP_DEPTH:
                out.append((p, d))
    return out


def support_z_above(name):
    """z of the first non-self surface hit casting down from above the hierarchy."""
    g = G[name]
    cx = (g['bb'][0] + g['bb'][3]) / 2; cy = (g['bb'][1] + g['bb'][4]) / 2
    o = Vector((cx, cy, g['bb'][5] + 1.0))
    for _ in range(8):
        h, l, nn, i, ob, mw = scn.ray_cast(dg, o, Vector((0, 0, -1)), distance=60.0)
        if not h:
            return None, None
        if owner.get(ob.name) == name:
            o = l - Vector((0, 0, 0.0005)); continue
        return l.z, ob.name
    return None, None


audit = json.load(open(os.path.join(OUT, 'audit.json')))
inter = [x for x in audit if x['check'] == 'interpenetration']
print('interpenetration findings:', len(inter))

LIFT_IDS = {'interpenetration:Kitchen', 'interpenetration:Kitchen - Lemons'}

report = []
for f in inter:
    detail = f['detail']
    # detail: "A (kindA) vs B (kindB), depth D m, N verts"
    left, right = detail.split(' vs ')
    a = left.rsplit(' (', 1)[0]
    b = right.split(' (', 1)[0]
    A = G[a]; B = G[b]
    # movable side: the prop (per task rules); for lift ids the b side is the prop
    if f['id'] in LIFT_IDS:
        M_name, I_name = b, a
    elif A['kind'] == 'prop' and B['kind'] != 'prop':
        M_name, I_name = a, b
    elif B['kind'] == 'prop' and A['kind'] != 'prop':
        M_name, I_name = b, a
    else:
        M_name, I_name = a, b  # both props / both hang: id side moves first
    M = G[M_name]; I = G[I_name]
    sup_best, sup_name = support_of(M_name)
    supz, supz_name = support_z_above(M_name) if f['id'] in LIFT_IDS else (None, None)
    dvM = deep_verts(M, I)
    dvI = deep_verts(I, M)
    mv = [p for p, d in dvM]
    cen = (sum(v.x for v in mv) / len(mv), sum(v.y for v in mv), sum(v.z for v in mv)) if mv else None
    # neighbours within 0.6 m of M bbox
    neigh = []
    for n2, g2 in G.items():
        if n2 in (M_name, I_name):
            continue
        b2 = g2['bb']
        gap = max(b2[0] - M['bb'][3], M['bb'][0] - b2[3], b2[1] - M['bb'][4], M['bb'][1] - b2[4],
                  b2[2] - M['bb'][5], M['bb'][2] - b2[5])
        if gap < 0.6:
            neigh.append({'name': n2, 'kind': g2['kind'], 'gap': round(gap, 3),
                          'bb': [round(x, 3) for x in b2]})
    neigh.sort(key=lambda x: x['gap'])
    # per-direction bbox separation step
    dirs = {}
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
        need = None
        for k in range(1, 401):
            s = k * 0.005
            ov = []
            for ax in range(3):
                lo = max(M['bb'][ax], I['bb'][ax])
                hi = min(M['bb'][ax + 3] + (dx * s if ax == 0 else (dy * s if ax == 1 else 0)),
                         I['bb'][ax + 3])
                ov.append(hi - lo)
            if min(ov) <= OVERLAP_DEPTH:
                need = s; break
        if need is not None:
            dirs['%+d%+d' % (dx, dy)] = need
    report.append({'id': f['id'], 'a': a, 'b': b, 'M': M_name, 'I': I_name,
                   'kindM': M['kind'], 'kindI': I['kind'],
                   'bbM': [round(x, 3) for x in M['bb']], 'bbI': [round(x, 3) for x in I['bb']],
                   'membersM': M['members'], 'ntriM': M['ntri'], 'ntriI': I['ntri'],
                   'colsM': M['cols'],
                   'support': sup_best, 'support_name': sup_name,
                   'support_z': supz, 'support_z_name': supz_name,
                   'deepM': len(dvM), 'deepI': len(dvI),
                   'max_depthM': round(max((d for _, d in dvM), default=0), 3),
                   'max_depthI': round(max((d for _, d in dvI), default=0), 3),
                   'deep_centroid': [round(x, 3) for x in cen] if cen else None,
                   'neigh': neigh[:8], 'bbox_sep_steps': dirs})
    print('== %s | M=%s(%s) I=%s(%s) sup=%s(%s) supz=%s(%s) deepM=%d deepI=%d' % (
        f['id'], M_name, M['kind'], I_name, I['kind'],
        round(sup_best, 3) if sup_best is not None else None, sup_name,
        round(supz, 3) if supz is not None else None, supz_name, len(dvM), len(dvI)))

with open(os.path.join(OUT, 'oas_f003_probe.json'), 'w') as fp:
    json.dump(report, fp, indent=1)
print('WROTE', os.path.join(OUT, 'oas_f003_probe.json'))