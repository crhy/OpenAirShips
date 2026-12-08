"""oas-f003: separate the 41 critical interpenetration findings (33 ids) by sliding
props along their supports. READ of the master; saves a NEW version, never overwrites.

For each interpenetration finding the movable side is chosen per the task rules:
  - the id names an arch/hull root (Kitchen, Master Suite, Airship - Complete Exterior):
    move the prop side, never the arch/hull side.
  - prop-vs-prop pairs where the id names a fixed furniture piece (sofa, coffee table):
    move the sunk prop (pillows, tea) or the free prop, whichever the rules name.
A move is accepted only when ALL hold, evaluated with the audit's own logic:
  1. the pair no longer fires (bbox prefilter, BVH overlap, inside-vertex sampling,
     n_in >= 3, depth > OVERLAP_DEPTH = 0.015 m) - replicated from ue_ready_audit.py;
  2. the prop stays supported: bottom gap <= FLOAT_GAP = 0.02 m, OR the prop already
     carries a floating finding pre-fix (then the move may not be worse);
  3. no NEW interpenetration appears: every hierarchy whose bbox overlaps the moved
     prop's swept bbox by > OVERLAP_DEPTH on all axes (the audit's own prefilter) is
     re-tested with the same pair logic.
Candidates: 8 horizontal slide directions x 0.5 cm steps up to 80 cm (slide along the
support, never lift a non-floating prop clear of it), plus vertical lifts up to 40 cm
for the counter/table cases (fruit onto the Kitchen counter, lemons onto the dining
table) - the smallest passing move wins. After all moves, a FULL scene re-check (every interpenetration pair
+ every prop's floating) is run in-process; the save happens only if all 33 ids are
gone and no new finding at severity >= major appeared.

Usage: flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
    --python <abs>/blender/fix_oas_f003_interpenetration.py
"""
import bpy, json, os, sys, math, time
from mathutils import Vector
from mathutils.bvhtree import BVHTree

BLENDER_DIR = os.path.dirname(os.path.abspath(__file__))
AUDIT_DIR = os.path.join(BLENDER_DIR, 'audit')
OUT = os.path.join(AUDIT_DIR, 'out')
CURRENT = open(os.path.join(BLENDER_DIR, 'CURRENT')).read().strip()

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


def members(r):
    out = []; st = [r]
    while st:
        c = st.pop(); st.extend(c.children)
        if c.type == 'MESH' and c.visible_get():
            out.append(c)
    return out


def build_G():
    G = {}; owner = {}
    roots = [o for o in bpy.data.objects if o.parent is None and o.type in ('MESH', 'EMPTY')
             and not excluded(o) and o.visible_get()]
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
        G[r.name] = {'obj': r, 'bvh': BVHTree.FromPolygons(V, F, epsilon=0.0), 'V': V, 'F': F,
                     'bb': bb, 'bb0': bb, 'kind': kind}
    return G, owner


G, owner = build_G()
print('hierarchies:', len(G))

# ---- audit pair logic, replicated exactly ------------------------------------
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


def bb_translate(bb, d):
    return (bb[0] + d[0], bb[1] + d[1], bb[2] + d[2], bb[3] + d[0], bb[4] + d[1], bb[5] + d[2])


def near_verts(name, bb, expand=0.45):
    """Verts of a hierarchy within bb expanded by `expand` - cached for big hierarchies
    so the per-candidate bbox filter does not rescan millions of verts."""
    return [v for v in G[name]['V']
            if bb[0] - expand < v.x < bb[3] + expand
            and bb[1] - expand < v.y < bb[4] + expand
            and bb[2] - expand < v.z < bb[5] + expand]


def pair_fires(nameM, nameI, delta=None, nearI=None):
    """True iff the audit would flag this pair (both directions), with M moved by delta.
    nearI: precomputed verts of I near M's original bbox (for huge I hierarchies)."""
    A = G[nameM]; B = G[nameI]
    if delta is None:
        delta = Vector((0, 0, 0))
    moved = delta.length_squared > 0
    bbm = bb_translate(A['bb'], delta) if moved else A['bb']
    ov = [min(bbm[k + 3], B['bb'][k + 3]) - max(bbm[k], B['bb'][k]) for k in range(3)]
    if min(ov) <= OVERLAP_DEPTH:
        return False
    Vm = [v + delta for v in A['V']] if moved else A['V']
    bvhm = BVHTree.FromPolygons(Vm, A['F'], epsilon=0.0) if moved else A['bvh']
    if not bvhm.overlap(B['bvh']):
        return False
    worst = None
    for (Pv, bbq, Qb, qk) in ((Vm, B['bb'], B['bvh'], B['kind']),
                              (nearI if nearI is not None else B['V'], bbm, bvhm, A['kind'])):
        if qk == 'cover':
            continue
        pts = [v for v in Pv if bbq[0] < v.x < bbq[3] and bbq[1] < v.y < bbq[4]
               and bbq[2] < v.z < bbq[5]]
        pts = pts[::max(1, len(pts) // 250)]
        deep = 0.0; n_in = 0
        for p in pts:
            if inside(Qb, p):
                d = (Qb.find_nearest(p)[3]) or 0.0
                if d > OVERLAP_DEPTH:
                    n_in += 1; deep = max(deep, d)
        if n_in >= 3 and (worst is None or deep > worst[0]):
            worst = (deep, n_in)
    return worst is not None


def support_gap(name, delta):
    """Audit floating-check for the moved prop: min gap of bottom verts to a support.
    Returns (best, hitname); best None = no support found."""
    g = G[name]
    Vm = [v + delta for v in g['V']] if delta.length_squared > 0 else g['V']
    zmin = min(v.z for v in Vm)
    low = [v for v in Vm if v.z < zmin + 0.02]
    step = max(1, len(low) // 60); low = low[::step]
    best = None; hitname = None
    for v in low:
        o = Vector((v.x, v.y, v.z + 0.003))
        for _ in range(6):
            h, l, nn, i, ob, mw = bpy.context.scene.ray_cast(dg, o, Vector((0, 0, -1)),
                                                             distance=3.0)
            if not h:
                break
            if owner.get(ob.name) == name:
                o = l - Vector((0, 0, 0.0005)); continue
            gap = v.z - l.z
            if best is None or gap < best:
                best = gap; hitname = ob.name
            break
    return best, hitname


# ---- pre-fix state -----------------------------------------------------------
audit = json.load(open(os.path.join(OUT, 'audit.json')))
inter = [x for x in audit if x['check'] == 'interpenetration']
floating_ids = set(x['object'] for x in audit if x['check'] == 'floating')
print('interpenetration findings:', len(inter), 'floating objs:', len(floating_ids))


def parse_pair(detail):
    left, right = detail.split(' vs ')
    a = left.rsplit(' (', 1)[0]
    b = right.split(' (', 1)[0]
    return a, b


# movable-side rules (task: never move the arch/hull side the id names)
def movable(f):
    a, b = parse_pair(f['detail'])
    fid = f['id']
    if fid == 'interpenetration:Kitchen':
        return b, a                      # fruit props up onto the counter
    if fid == 'interpenetration:Kitchen - Lemons':
        return 'Kitchen - Lemons', b     # lemons up onto the dining table
    if fid == 'interpenetration:Airship - Complete Exterior':
        return b, a                      # cabinet / pond rim, never the hull
    if fid == 'interpenetration:Master Suite':
        return b, a                      # throw pillows, never the suite arch
    if fid == 'interpenetration:Library - Main Sofa':
        return b, a                      # pillows off the sofa
    if fid == 'interpenetration:Media - Main Sofa':
        return b, a                      # pillows off the sofa
    if fid == 'interpenetration:Lounge - Coffee Table':
        return b, a                      # tea up onto the coffee table
    if fid == 'interpenetration:Media - Coffee Table':
        return a, b                      # coffee table away from the console
    if fid == 'interpenetration:Library - Coffee Table':
        return a, b                      # coffee table away from the console
    if fid == 'interpenetration:Library - Cabinet':
        return a, b                      # cabinet away from the calathea
    ka, kb = G[a]['kind'], G[b]['kind']
    if ka == 'prop' and kb != 'prop':
        return a, b
    if kb == 'prop' and ka != 'prop':
        return b, a
    return a, b                          # both props: id side first


# candidate moves, smallest first
def candidates(name, lift_ok):
    cands = []
    dirs = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]
    for dx, dy in dirs:
        n = math.hypot(dx, dy)
        ux, uy = dx / n, dy / n
        for k in range(1, 161):                    # 0.5 cm steps up to 80 cm
            s = k * 0.005
            cands.append((s, Vector((ux * s, uy * s, 0))))
    if lift_ok:
        for k in range(1, 81):                     # 0.5 cm steps up to 40 cm
            cands.append((k * 0.005, Vector((0, 0, k * 0.005))))
    cands.sort(key=lambda c: c[0])
    return cands


def swept_overlap_all(name, delta, skip):
    """Hierarchies whose bbox overlaps the moved bbox by > OVERLAP_DEPTH on all axes
    (the audit's own prefilter) - any new interpenetration must pass this."""
    g = G[name]
    bbm = bb_translate(g['bb'], delta)
    out = []
    for n2, g2 in G.items():
        if n2 in skip or n2 == name:
            continue
        b2 = g2['bb']
        ov = [min(bbm[k + 3], b2[k + 3]) - max(bbm[k], b2[k]) for k in range(3)]
        if min(ov) > OVERLAP_DEPTH:
            out.append(n2)
    return out


# ---- process ----------------------------------------------------------------
# group findings by movable object so multi-pair objects move once and re-check
from collections import OrderedDict
groups = OrderedDict()
for f in inter:
    M, I = movable(f)
    if M not in G or I not in G:
        print('MISSING hierarchy for', f['id'], M, I); continue
    groups.setdefault(M, []).append((f, I))

# order: cabinet and rim first (they carry several ids), then palms, strawberries,
# kitchen, then the rest - alphabetical within the rest for determinism
order = ['Library - Cabinet', 'Water feature - River stone pond rim and cascade']
rest = sorted(groups)
proc_order = [n for n in order if n in groups] + [n for n in rest if n not in order]

done = {}
moves = []
failures = []
tot = {}
t0 = time.time()
for M in proc_order:
    near_cache = {}

    def nearI_for(n2):
        if n2 not in near_cache:
            near_cache[n2] = (near_verts(n2, G[M]['bb'], 0.55)
                              if len(G[n2]['V']) > 50000 else None)
        return near_cache[n2]

    for f, I in groups[M]:
        if not pair_fires(M, I, nearI=nearI_for(I)):
            done[f['id']] = ('already clear', None)
            continue
        # pairs that already interpenetrate M pre-move: keeping them is not a NEW finding
        pre = {n2 for n2 in G if n2 != M and pair_fires(M, n2, nearI=nearI_for(n2))}
        tp = time.time()
        chosen = None
        n_cand = n_clear = n_sup = n_new = 0
        first_new = None
        sup_samples = []
        slides = []
        for dist, delta in candidates(M, True):
            n_cand += 1
            if not pair_fires(M, I, delta, nearI=nearI_for(I)):
                n_clear += 1
                slides.append((dist, delta))
                if M in floating_ids:
                    ok_sup = True
                else:
                    best, hit = support_gap(M, delta)
                    ok_sup = best is not None and best <= FLOAT_GAP
                    sup_samples.append((round(best, 4) if best is not None else -1.0,
                                        [round(x, 3) for x in delta], hit))
                if not ok_sup:
                    n_sup += 1
                    continue
                new = False
                for n2 in swept_overlap_all(M, delta, {M, I}):
                    if n2 in pre:
                        continue
                    if pair_fires(M, n2, delta, nearI=nearI_for(n2)):
                        new = True; first_new = (round(dist, 3), n2); break
                if new:
                    n_new += 1
                    continue
                chosen = (dist, delta); break
        # settle fallback: the prop clears the pair only once it is off its seat, so drop it
        # back onto whatever is under it and keep the gap inside FLOAT_GAP.
        if chosen is None:
            for dist, delta in slides:
                best, hit = support_gap(M, delta)
                if best is None:
                    continue
                for adj in (0.0, -0.004, 0.004):
                    d2 = delta + Vector((0, 0, -(best + adj)))
                    if pair_fires(M, I, d2, nearI=nearI_for(I)):
                        continue
                    b2, h2 = support_gap(M, d2)
                    if b2 is None or b2 > FLOAT_GAP:
                        continue
                    new = False
                    for n2 in swept_overlap_all(M, d2, {M, I}):
                        if n2 in pre:
                            continue
                        if pair_fires(M, n2, d2, nearI=nearI_for(n2)):
                            new = True; break
                    if not new:
                        chosen = (round(d2.length, 3), d2); break
                if chosen:
                    break
        if chosen is None:
            failures.append(f['id'])
            sup_samples.sort(key=lambda s: s[0])
            z0, h0 = support_gap(M, Vector((0, 0, 0)))
            print('FAIL %s (M=%s I=%s) cand=%d clear=%d sup_fail=%d new_fail=%d first_new=%s '
                  'rest_gap=%s rest_hit=%s in %.1fs'
                  % (f['id'], M, I, n_cand, n_clear, n_sup, n_new, first_new,
                     round(z0, 4) if z0 is not None else None, h0, time.time() - tp))
            for gap, dl, hit in sup_samples[:6]:
                print('     sup gap=%s delta=%s hit=%s' % (gap, dl, hit))
            continue
        dist, delta = chosen
        obj = G[M]['obj']
        obj.location = obj.location + delta
        g = G[M]
        g['V'] = [v + delta for v in g['V']]
        g['bb'] = bb_translate(g['bb'], delta)
        g['bvh'] = BVHTree.FromPolygons(g['V'], g['F'], epsilon=0.0)
        tot[M] = tot.get(M, Vector((0, 0, 0))) + delta
        near_cache.clear()
        done[f['id']] = ('moved', (M, I, round(dist, 3), [round(x, 3) for x in delta]))
        moves.append((f['id'], M, I, round(dist, 3), [round(x, 3) for x in delta]))
        print('OK %s: %s moved %.3f m by %s (vs %s) in %.1fs' % (f['id'], M, dist,
              [round(x, 3) for x in delta], I, time.time() - tp))

print('moves applied:', len(moves), 'failures:', len(failures), 'in %.0fs' % (time.time() - t0))
with open(os.path.join(OUT, 'oas_f003_moves.json'), 'w') as fp:
    json.dump({'moves': moves, 'failures': failures}, fp, indent=1)

# ---- full scene re-check (authoritative) ------------------------------------
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
G2, owner2 = build_G()
owner = owner2
new_inter = set()
new_pairs = []
names = list(G2)
for i, a in enumerate(names):
    A = G2[a]
    for b in names[i + 1:]:
        B = G2[b]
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
        for (P, Q) in ((A, B), (B, A)):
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
            new_inter.add(f'interpenetration:{a}')
            new_pairs.append((a, b, worst[0], worst[1]))

# the audit id names only one side, so report which partner each target id now fires against
for fid, mv in done.items():
    if mv[0] != 'moved':
        continue
    part = sorted({b for (a, b, _, _) in new_pairs if a == fid})
    print('PAIR %-42s -> %s' % (fid, part or 'clear'))
for M, delta in tot.items():
    now = G2[M]['bb']; was = G[M]['bb0']
    real = tuple(now[k] - was[k] for k in range(6))
    want = (delta.x, delta.y, delta.z) * 2
    if max(abs(real[k] - want[k]) for k in range(6)) > 1e-4:
        print('DRIFT %s intended %s realized %s' % (M, [round(x, 4) for x in delta],
              [round(x, 4) for x in real]))

scn = bpy.context.scene
new_float = set()
for n, g in G2.items():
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
    if best is None:
        new_float.add(f'floating:{n}')
    elif best > FLOAT_GAP:
        new_float.add(f'floating:{n}')

old_ids = set(x['id'] for x in audit)
gone_target = set(f['id'] for f in inter)
still_firing = gone_target & new_inter
new_all = (new_inter | new_float) - old_ids
print('target ids still firing:', sorted(still_firing))
print('NEW ids (any severity):', sorted(new_all))

ok = not still_firing and not any(i.startswith(('interpenetration:', 'floating:')) for i in new_all)
if not ok:
    print('VERIFICATION FAILED - blend NOT saved')
    sys.exit(1)

# ---- save -------------------------------------------------------------------
dest = '/media/rhy/data/OpenAirShipsBlender/AirShip - oas-f003 prop interpenetration.blend'
bpy.ops.wm.save_as_mainfile(filepath=dest)
with open(os.path.join(BLENDER_DIR, 'CURRENT'), 'w') as fp:
    fp.write(dest + '\n')
print('SAVED', dest)
print('DONE oas-f003: %d ids cleared, %d moves, 0 new interpenetration/floating ids'
      % (len(gone_target) - len(still_firing), len(moves)))