"""oas-f005: clear the 63 major `floating` findings by seating each prop on its real
support. READ of the master; saves a NEW version, never overwrites.

Three kinds of fix, in this order:
  1. structural merge - the patio table is one piece of furniture drawn as five
     separate roots (Round Molded Top, Underside Apron, Splayed Leg 01..04). The top
     is 0.45 m above the hull and the apron 0.374 m above a leg, so both read as
     floating. Parenting the apron and the legs under the top (matrix_parent_inverse
     keeps every world transform bit-identical) makes the assembly one hierarchy whose
     feet stand on the deck: the top's bottom gap becomes the leg-to-deck gap and both
     ids stop existing. f001 merge precedent; no UE re-export (world transforms do not
     move).
  2. vertical seating - every other floater is measured with the audit's own bottom-vert
     sampling. A prop with a support below is dropped by (gap - SEAT) so the min gap
     lands just inside FLOAT_GAP; a prop hung from above (the 30 pergola festoon bulbs,
     0.0202-0.0203 m under a bevelled CURVE the audit graph never sees) is lifted by the
     smallest amount that puts an attachment surface inside FLOAT_GAP, bounded so the
     cast origin stays under the cable. A prop sunk with no support found (Library -
     Cabinet, 0.28 m below the library floor) is raised until a support appears under
     its bottom; the bust standing on that cabinet is lifted with it so raising the
     cabinet does not sink the bust into it.
  3. verification - every move is accepted only when the audit's floating check passes
     for the moved prop AND no interpenetration pair fires that was not already firing
     before the move (the audit's own bbox prefilter + BVH overlap + inside-vertex
     sampling, replicated from ue_ready_audit.py). After all moves a FULL scene re-check
     runs; the save happens only if all 63 ids are gone and no new finding at
     severity >= major appeared.

Usage: flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
    --python <abs>/blender/fix_oas_f005_floating.py
"""
import bpy, json, os, sys, time, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

BLENDER_DIR = os.path.dirname(os.path.abspath(__file__))
AUDIT_DIR = os.path.join(BLENDER_DIR, 'audit')
OUT = os.path.join(AUDIT_DIR, 'out')
CURRENT = open(os.path.join(BLENDER_DIR, 'CURRENT')).read().strip()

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
SEAT = 0.005          # target clearance once seated on a support
ATTACH_MARGIN = 0.005 # keep the hung attachment this far inside FLOAT_GAP
PATIO_TOP = 'Patio Table - Round Molded Top'
PATIO_CHILDREN = ('Patio Table - Underside Apron',
                  'Patio Table - Splayed Leg 01', 'Patio Table - Splayed Leg 02',
                  'Patio Table - Splayed Leg 03', 'Patio Table - Splayed Leg 04')
BULB_PREFIX = 'Pergola - Warm bulb'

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


# ---- audit logic, replicated exactly -----------------------------------------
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
    return [v for v in G[name]['V']
            if bb[0] - expand < v.x < bb[3] + expand
            and bb[1] - expand < v.y < bb[4] + expand
            and bb[2] - expand < v.z < bb[5] + expand]


def pair_fires(nameM, nameI, delta=None, nearI=None):
    """True iff the audit would flag this pair (both directions), with M moved by delta."""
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


def swept_overlap_all(name, delta, skip):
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


def refresh():
    """Move geometry in G and rebuild the depsgraph so ray_cast sees the new world."""
    global dg
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()


def support_gap(name, delta):
    """Audit downward floating sample: min gap of bottom verts to a support.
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


def attach_gap(name, delta):
    """Audit upward attachment sample (oas-f005 mirrored search): first top vert whose
    surface above is within FLOAT_GAP. Returns (best, hitname)."""
    g = G[name]
    Vm = [v + delta for v in g['V']] if delta.length_squared > 0 else g['V']
    zmax = max(v.z for v in Vm)
    high = [v for v in Vm if v.z > zmax - 0.02]
    step = max(1, len(high) // 60); high = high[::step]
    best = None; hitname = None
    for v in high:
        o = Vector((v.x, v.y, v.z + 0.003))
        for _ in range(6):
            h, l, nn, i, ob, mw = bpy.context.scene.ray_cast(dg, o, Vector((0, 0, 1)),
                                                             distance=3.0)
            if not h:
                break
            if owner.get(ob.name) == name:
                o = l + Vector((0, 0, 0.0005)); continue
            gap = l.z - v.z
            if best is None or gap < best:
                best = gap; hitname = ob.name
            break
    return best, hitname


def float_ok(name, delta):
    """The audit's whole floating verdict for one prop after a move."""
    best, hit = support_gap(name, delta)
    if best is not None and best <= FLOAT_GAP:
        return True, best, hit
    ab, ah = attach_gap(name, delta)
    if ab is not None and ab <= FLOAT_GAP:
        return True, ab, ah
    return False, (best if best is not None else ab), (hit if best is not None else ah)


def set_move(names, deltas):
    """Apply a set of translations to the scene and to G without rebuilding it."""
    for n, d in zip(names, deltas):
        G[n]['obj'].location = G[n]['obj'].location + d
        g = G[n]
        g['V'] = [v + d for v in g['V']]
        g['bb'] = bb_translate(g['bb'], d)
        g['bvh'] = BVHTree.FromPolygons(g['V'], g['F'], epsilon=0.0)
    refresh()


def undo_move(names, deltas):
    for n, d in zip(names, deltas):
        G[n]['obj'].location = G[n]['obj'].location - d
        g = G[n]
        g['V'] = [v - d for v in g['V']]
        g['bb'] = bb_translate(g['bb'], (-d[0], -d[1], -d[2]))
        g['bvh'] = BVHTree.FromPolygons(g['V'], g['F'], epsilon=0.0)
    refresh()


# ---- pre-fix state -----------------------------------------------------------
audit = json.load(open(os.path.join(OUT, 'audit.json')))
float_findings = [x for x in audit if x['check'] == 'floating']
target_ids = set(x['id'] for x in float_findings)
print('floating findings:', len(float_findings), 'unique ids:', len(target_ids))

moves = []
structural = []
failures = []
t0 = time.time()

# ---- 1. structural merge: the patio table is one piece of furniture ----------
top = bpy.data.objects.get(PATIO_TOP)
if top is None:
    print('FAIL patio top missing'); failures.append(PATIO_TOP)
else:
    for cn in PATIO_CHILDREN:
        c = bpy.data.objects.get(cn)
        if c is None:
            print('FAIL patio child missing', cn); continue
        c.parent = top
        c.matrix_parent_inverse = top.matrix_world.inverted()
        structural.append(cn)
    bpy.context.view_layer.update()
    print('patio merged:', structural, 'in %.1fs' % (time.time() - t0))

G, owner = build_G()
print('hierarchies after merge:', len(G))
for pid in (PATIO_TOP,) + PATIO_CHILDREN:
    if pid in G:
        g = G[pid]
        print('  %-38s kind=%-5s bb_z=(%.4f, %.4f) verts=%d' %
              (pid, g['kind'], g['bb'][2], g['bb'][5], len(g['V'])))

# ---- 2. vertical seating -----------------------------------------------------
floaters = sorted(t.split(':', 1)[1] for t in target_ids
                  if t.split(':', 1)[1] in G
                  and t.split(':', 1)[1] not in (PATIO_TOP,) + PATIO_CHILDREN)
missing = sorted(set(t.split(':', 1)[1] for t in target_ids) - set(floaters))
if missing:
    print('ids not in G (cleared structurally or absent):', missing)

pre_fire = {}
near_cache = {}


def nearI_for(M, n2):
    key = (M, n2)
    if key not in near_cache:
        near_cache[key] = (near_verts(n2, G[M]['bb'], 0.55)
                           if len(G[n2]['V']) > 50000 else None)
    return near_cache[key]


def pre_pairs(M):
    if M not in pre_fire:
        pre_fire[M] = {n2 for n2 in G if n2 != M and pair_fires(M, n2, nearI=nearI_for(M, n2))}
    return pre_fire[M]


def has_move(M, delta, allow_lift=False):
    """Full acceptance test for one candidate move."""
    ok, gap, hit = float_ok(M, delta)
    if not ok:
        return False, 'float gap=%s hit=%s' % (round(gap, 4) if gap is not None else None, hit)
    pre = pre_pairs(M)
    for n2 in swept_overlap_all(M, delta, {M}):
        if n2 in pre:
            continue
        if pair_fires(M, n2, delta, nearI=nearI_for(M, n2)):
            return False, 'new interpenetration vs %s' % n2
    return True, 'gap=%s hit=%s' % (round(gap, 4) if gap is not None else None, hit)


def apply_move(M, delta, why):
    obj = G[M]['obj']
    obj.location = obj.location + delta
    g = G[M]
    g['V'] = [v + delta for v in g['V']]
    g['bb'] = bb_translate(g['bb'], delta)
    g['bvh'] = BVHTree.FromPolygons(g['V'], g['F'], epsilon=0.0)
    refresh()
    moves.append((M, [round(x, 4) for x in delta], why))
    print('OK %-40s dz=%+.4f  %s  (%.0fs)' % (M, delta.z, why, time.time() - t0))


OFFSETS = [(0.0, 0.0)]
for _s in (0.05, 0.10, 0.20, 0.30, 0.50):
    for _dx, _dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        OFFSETS.append((_dx * _s, _dy * _s))


def support_grid(name, n=3):
    """Support z under a grid over the prop's footprint: what a straight drop lands on."""
    bb = G[name]['bb']
    out = []
    for i in range(n):
        for j in range(n):
            x = bb[0] + (bb[3] - bb[0]) * (i + 0.5) / n
            y = bb[1] + (bb[4] - bb[1]) * (j + 0.5) / n
            h, l, nn, idx, ob, mw = bpy.context.scene.ray_cast(
                dg, Vector((x, y, bb[2] - 0.001)), Vector((0, 0, -1)), distance=3.0)
            out.append('%s,%s->%s@%s' % (round(x, 2), round(y, 2),
                                         ob.name if h else '-', round(l.z, 3) if h else '-'))
    return out


def seat_drop_wide(M, best):
    """Last resort for a prop that cannot come down where it stands: walk out in eight
    directions, re-measure the support under the moved prop at each stop, and seat it
    there. The smallest stop that clears wins."""
    dirs = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))
    for dist in (0.15, 0.30, 0.50, 0.80, 1.20):
        for dx, dy in dirs:
            n = math.hypot(dx, dy)
            off = Vector((dx * dist / n, dy * dist / n, 0))
            set_move([M], [off])
            b2, h2 = support_gap(M, Vector((0, 0, 0)))
            undo_move([M], [off])
            if b2 is None or b2 > 1.5:
                continue
            d = off + Vector((0, 0, -(b2 - SEAT)))
            ok, info = has_move(M, d)
            if ok:
                return d, 'walked %.2f m onto %s: %s' % (dist, h2, info)
    return None, 'no horizontal stop seats it'


def seat_drop(M, best):
    """Seat a prop on its measured support: a straight drop first, then the same drop
    with small horizontal offsets. A prop whose footprint spans two levels, or that
    stands against a neighbour, cannot come straight down without cutting into it."""
    cands = []
    for seat in (SEAT, 0.010, 0.015):
        dz = -(best - seat)
        for ox, oy in OFFSETS:
            cands.append((math.hypot(ox, oy), Vector((ox, oy, dz))))
    cands.sort(key=lambda c: c[0])
    straight = None
    for dist, d in cands:
        ok, info = has_move(M, d)
        if ok:
            if dist > 0:
                info = 'offset %.2f m: %s' % (dist, info)
            return d, info
        if dist == 0.0 and straight is None:
            straight = info
    return None, straight or 'no candidate clears'


def hang_lift(M):
    """Lift a prop hung from above until an attachment is inside FLOAT_GAP with margin,
    bounded so the upward cast origin stays under the attachment surface."""
    ab, ah = attach_gap(M, Vector((0, 0, 0)))
    if ab is None:
        return None, 'no attachment above'
    limit = ab - 0.003 - 0.001          # keep the origin clear of the cable surface
    k = 1
    while k * 0.005 <= max(limit, 0.005):
        d = Vector((0, 0, k * 0.005))
        ok, info = has_move(M, d)
        if ok:
            ab2, _ = attach_gap(M, d)
            if ab2 is not None and ab2 <= FLOAT_GAP - ATTACH_MARGIN:
                return d, info
        k += 1
    return None, 'no lift inside FLOAT_GAP-%.3f (attach=%s)' % (ATTACH_MARGIN, round(ab, 4))


# the pristine interpenetration state, captured before anything moves
print('capturing pre-move interpenetration state for %d floaters ...' % len(floaters))
for M in floaters:
    pre_pairs(M)
print('pre-move state captured in %.0fs' % (time.time() - t0))

# ---- 2a. the library cabinet is sunk into its floor and the bust stands on it.
#         Raising the cabinet alone sinks the bust into it, so the two move together:
#         the cabinet is lifted onto its floor and the bust is lifted by the same
#         amount less the seat it already had on the cabinet top.
COUPLED = ('Library - Cabinet', 'Library - Bust')
if all(n in G for n in COUPLED):
    cab, bust = COUPLED
    bg, bh = support_gap(bust, Vector((0, 0, 0)))
    if bg is None:
        failures.extend(COUPLED)
        print('FAIL %s: no support under the bust, cannot derive the coupled move' % bust)
    else:
        seat_bust = bg - SEAT          # bust clearance to keep once both are up

        def coupled_ok(dc, db):
            """Apply the coupled lift, then run every acceptance test on the result."""
            set_move([cab, bust], [dc, db])
            okc, gc, hc = float_ok(cab, Vector((0, 0, 0)))
            okb, gb, hb = float_ok(bust, Vector((0, 0, 0)))
            info_c = 'gap=%s hit=%s' % (round(gc, 4) if gc is not None else None, hc)
            info_b = 'gap=%s hit=%s' % (round(gb, 4) if gb is not None else None, hb)
            if not okc:
                return False, 'cabinet %s' % info_c, info_c, info_b, gc
            if not okb:
                return False, 'bust %s' % info_b, info_c, info_b, gc
            if pair_fires(cab, bust):
                return False, 'cabinet vs bust', info_c, info_b, gc
            for M in (cab, bust):
                other = bust if M == cab else cab
                for n2 in swept_overlap_all(M, Vector((0, 0, 0)), {M, cab, bust}):
                    if n2 in pre_fire[M] or n2 == other:
                        continue
                    if pair_fires(M, n2, nearI=nearI_for(M, n2)):
                        return False, '%s vs %s' % (M, n2), info_c, info_b, gc
            return True, 'ok', info_c, info_b, gc

        first = None
        for k in range(1, 161):        # 0.5 cm steps up to 80 cm
            L = k * 0.005
            dc = Vector((0, 0, L)); db = Vector((0, 0, L - seat_bust))
            ok, bad, info_c, info_b, gc = coupled_ok(dc, db)
            if ok:
                first = (L, info_c, info_b, gc); break
            undo_move([cab, bust], [dc, db])
        if first is None:
            failures.extend(COUPLED)
            print('FAIL %s + %s: no coupled lift clears (bust gap %s on %s)'
                  % (cab, bust, round(bg, 4), bh))
        else:
            L, info_c, info_b, gc = first
            # the first lift only clears the floor plane; seat the cabinet ON it
            if gc is not None and gc < SEAT:
                L2 = round(L + (SEAT - gc), 4)
                dc2 = Vector((0, 0, L2)); db2 = Vector((0, 0, L2 - seat_bust))
                undo_move([cab, bust], [Vector((0, 0, L)), Vector((0, 0, L - seat_bust))])
                ok2, bad2, info_c2, info_b2, gc2 = coupled_ok(dc2, db2)
                if ok2:
                    L, info_c, info_b, gc = L2, info_c2, info_b2, gc2
                else:
                    undo_move([cab, bust], [dc2, db2])
                    set_move([cab, bust], [Vector((0, 0, L)), Vector((0, 0, L - seat_bust))])
                    print('note: seat refinement to %.4f rejected (%s), keeping %.4f'
                          % (L2, bad2, L))
            moves.append((cab, [0.0, 0.0, round(L, 4)], 'raise onto floor: %s' % info_c))
            moves.append((bust, [0.0, 0.0, round(L - seat_bust, 4)],
                          'hold seat on cabinet: %s' % info_b))
            print('OK %-40s dz=%+.4f  %s' % (cab, L, info_c))
            print('OK %-40s dz=%+.4f  %s' % (bust, L - seat_bust, info_b))
else:
    print('coupled group incomplete:', [n for n in COUPLED if n not in G])

for M in floaters:
    if M in COUPLED:
        continue
    if M.startswith(BULB_PREFIX):
        d, info = hang_lift(M)
        if d is None:
            failures.append(M); print('FAIL %-40s %s' % (M, info)); continue
        apply_move(M, d, 'hung: ' + info)
        continue
    best, hit = support_gap(M, Vector((0, 0, 0)))
    if best is not None and best > FLOAT_GAP:
        d, info = seat_drop(M, best)
        if d is None:
            d2, info2 = seat_drop_wide(M, best)
            if d2 is not None:
                d, info = d2, info2
        if d is not None:
            apply_move(M, d, 'drop onto %s: %s' % (hit, info))
            continue
        print('FAIL %-40s drop onto %s (gap %s) rejected: %s'
              % (M, hit, round(best, 4), info))
        print('     grid: %s' % ' | '.join(support_grid(M)))
        failures.append(M)
        continue
    if best is not None:
        print('SKIP %-40s already supported (gap=%s %s)' % (M, round(best, 4), hit))
        continue
    # no support below and not the coupled case: raise until a support appears
    chosen = None
    for k in range(1, 161):
        d = Vector((0, 0, k * 0.005))
        ok, info = has_move(M, d)
        if ok:
            chosen = (d, info); break
    if chosen is None:
        failures.append(M); print('FAIL %-40s no support below, no lift clears' % M)
        continue
    apply_move(M, chosen[0], 'raise: ' + chosen[1])

print('moves applied:', len(moves), 'failures:', len(failures), 'in %.0fs' % (time.time() - t0))
with open(os.path.join(OUT, 'oas_f005_moves.json'), 'w') as fp:
    json.dump({'moves': moves, 'structural': structural, 'failures': failures}, fp, indent=1)

# ---- 3. full scene re-check (authoritative) ----------------------------------
refresh()
G2, owner2 = build_G()
owner = owner2
scn = bpy.context.scene
new_float = set()
for n, g in G2.items():
    if g['kind'] != 'prop':
        continue
    ok, gap, hit = float_ok(n, Vector((0, 0, 0)))
    if not ok:
        new_float.add('floating:%s' % n)

new_inter = set(); new_pairs = []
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
            new_inter.add('interpenetration:%s' % a)
            new_pairs.append((a, b, worst[0], worst[1]))

old_ids = set(x['id'] for x in audit)
still = target_ids & (new_float | new_inter)
new_all = (new_inter | new_float) - old_ids
print('target ids still firing:', sorted(still))
print('NEW ids (any severity):', sorted(new_all))
for a, b, d, n in new_pairs[:20]:
    print('  pair %s vs %s depth=%s n=%d' % (a, b, d, n))

ok = not still and not any(i.startswith(('interpenetration:', 'floating:')) for i in new_all)
if not ok:
    print('VERIFICATION FAILED - blend NOT saved')
    sys.exit(1)

# ---- save --------------------------------------------------------------------
dest = '/media/rhy/data/OpenAirShipsBlender/AirShip - oas-f005 floating props.blend'
bpy.ops.wm.save_as_mainfile(filepath=dest)
with open(os.path.join(BLENDER_DIR, 'CURRENT'), 'w') as fp:
    fp.write(dest + '\n')
print('SAVED', dest)
print('DONE oas-f005: %d ids cleared, %d moves, %d structural merges, 0 new '
      'interpenetration/floating ids' % (len(target_ids) - len(still), len(moves),
                                         len(structural)))