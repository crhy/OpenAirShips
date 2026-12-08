"""oas-f005 probe: measure the 63 floating findings in the current master. READ-ONLY (never saves).

For each floating id report:
  - hierarchy kind, bbox, child mesh names
  - the audit's own downward support search (bottom verts, min gap, hit name)
  - an upward attachment search (top verts cast up: gap, hit name) - the pergola bulbs
    hang from the Oak frame above, which a downward-only search can never see
  - for bulbs: nearest distance from the bulb mesh to 'Wedding grape pergola - Oak frame'
    and to the wedding arbor, plus hierarchies within 0.6 m of the bulb
  - for Library - Cabinet: a downward grid around it (the audit found NO support within 3 m)
  - for the kitchen items: nearby Kitchen/counter/shelf hierarchies and a surface grid
Usage: flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
    --python <abs>/blender/probe_oas_f005_floating.py
Writes blender/audit/out/oas_f005_probe.json
"""
import bpy, json, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree

BLENDER_DIR = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BLENDER_DIR, 'audit', 'out')
CURRENT = open(os.path.join(BLENDER_DIR, 'CURRENT')).read().strip()
print('CURRENT:', CURRENT)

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


G = {}
owner = {}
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
    G[r.name] = {'obj': r, 'bvh': BVHTree.FromPolygons(V, F, epsilon=0.0), 'V': V, 'bb': bb,
                 'kind': kind, 'children': [m.name for m in ms if m != r]}
print('hierarchies:', len(G))

scn = bpy.context.scene


def cast_dir(name, verts, direction, limit=3.0):
    """Audit-style ray sweep: from each vertex offset 3 mm against the direction, skip
    self-hits (up to 6), return the min |gap| along the direction and the hit name."""
    best = None; hitname = None
    sign = 1.0 if direction.z > 0 else -1.0
    for v in verts:
        o = Vector((v.x, v.y, v.z + sign * 0.003))
        for _ in range(6):
            h, l, nn, i, ob, mw = scn.ray_cast(dg, o, direction, distance=limit)
            if not h:
                break
            if owner.get(ob.name) == name:
                o = l - direction * 0.0005; continue
            gap = sign * (l.z - v.z)
            if best is None or gap < best:
                best = gap; hitname = ob.name
            break
    return best, hitname


def low_verts(g, n=60):
    zmin = g['bb'][2]
    low = [v for v in g['V'] if v.z < zmin + 0.02]
    return low[::max(1, len(low) // n)]


def high_verts(g, n=60):
    zmax = g['bb'][5]
    high = [v for v in g['V'] if v.z > zmax - 0.02]
    return high[::max(1, len(high) // n)]


def nearest_dist(name, other, samples=300):
    g = G[name]; ob = G[other]
    V = g['V']
    V = V[::max(1, len(V) // samples)]
    d = min(ob['bvh'].find_nearest(v)[3] for v in V)
    return round(d, 4)


audit = json.load(open(os.path.join(OUT, 'audit.json')))
targets = [f for f in audit if f['check'] == 'floating']
print('targets:', len(targets))

report = []
for t in sorted(targets, key=lambda x: x['object']):
    n = t['object']
    g = G.get(n)
    row = {'id': t['id'], 'detail': t['detail'], 'exists': g is not None}
    if g is None:
        report.append(row); continue
    row.update({'kind': g['kind'], 'bb': [round(x, 3) for x in g['bb']],
                'children': g['children'][:12], 'n_verts': len(g['V'])})
    dn, dh = cast_dir(n, low_verts(g), Vector((0, 0, -1)))
    row['down'] = {'gap': round(dn, 4) if dn is not None else None, 'hit': dh}
    un, uh = cast_dir(n, high_verts(g), Vector((0, 0, 1)))
    row['up'] = {'gap': round(un, 4) if un is not None else None, 'hit': uh}
    low = 'Pergola' in n or 'bulb' in n
    if low:
        for other in ('Wedding grape pergola - Oak frame',
                      'Wedding arbor - Trained grape vines, lobed leaves and hanging fruit'):
            if other in G:
                row['nearest_' + other.split(' - ')[0]] = nearest_dist(n, other)
        near = []
        bb = g['bb']
        for n2, g2 in G.items():
            if n2 == n:
                continue
            b2 = g2['bb']
            ov = [min(bb[k + 3], b2[k + 3]) - max(bb[k], b2[k]) for k in range(3)]
            if min(ov) > -0.6:
                near.append({'name': n2, 'kind': g2['kind'],
                             'bb': [round(x, 2) for x in b2]})
        row['within_0.6m'] = near
    if n == 'Library - Cabinet':
        cx = (g['bb'][0] + g['bb'][3]) / 2; cy = (g['bb'][1] + g['bb'][4]) / 2
        grid = []
        for ix in range(-4, 5):
            for iy in range(-4, 5):
                x = cx + ix * 0.5; y = cy + iy * 0.5
                h, l, nn, i, ob, mw = scn.ray_cast(dg, Vector((x, y, g['bb'][2] + 0.5)),
                                                  Vector((0, 0, -1)), distance=12.0)
                grid.append({'x': round(x, 2), 'y': round(y, 2),
                             'hit': ob.name if h else None,
                             'z': round(l.z, 3) if h else None})
        row['cabinet_grid_below'] = grid
    if 'Kitchen' in n and ('Herb' in n):
        cx = (g['bb'][0] + g['bb'][3]) / 2; cy = (g['bb'][1] + g['bb'][4]) / 2
        zb = g['bb'][2]
        neark = []
        for n2, g2 in G.items():
            if n2 == n or 'Kitchen' not in n2:
                continue
            b2 = g2['bb']
            if (b2[0] - 2.0 < cx < b2[3] + 2.0 and b2[1] - 2.0 < cy < b2[4] + 2.0
                    and b2[5] > zb - 1.2 and b2[2] < zb + 1.2):
                neark.append({'name': n2, 'kind': g2['kind'], 'bb': [round(x, 3) for x in b2]})
        row['kitchen_nearby'] = neark
        grid = []
        for ix in range(-3, 4):
            for iy in range(-3, 4):
                x = cx + ix * 0.4; y = cy + iy * 0.4
                h, l, nn, i, ob, mw = scn.ray_cast(dg, Vector((x, y, zb + 0.2)),
                                                  Vector((0, 0, -1)), distance=4.0)
                grid.append({'x': round(x, 2), 'y': round(y, 2),
                             'hit': ob.name if h else None, 'z': round(l.z, 3) if h else None})
        row['kitchen_grid_below'] = grid
    if 'Patio Table' in n:
        pat = []
        for n2, g2 in G.items():
            if 'Patio Table' in n2:
                pat.append({'name': n2, 'kind': g2['kind'], 'bb': [round(x, 3) for x in g2['bb']]})
        row['patio_parts'] = pat
    report.append(row)
    print('PROBE %-55s kind=%-5s down=%s/%s up=%s/%s' % (
        n, g['kind'], row['down']['gap'], row['down']['hit'],
        row['up']['gap'], row['up']['hit']))

ctx = []
for n2, g2 in sorted(G.items()):
    if any(k in n2 for k in ('Pergola', 'pergola', 'arbor', 'Bulb', 'bulb', 'Kitchen',
                             'Counter', 'Nightstand', 'Quiet', 'Patio', 'Library', 'Suite',
                             'Drink', 'Orchard', 'Date palm', 'Iced')):
        ctx.append({'name': n2, 'kind': g2['kind'], 'bb': [round(x, 3) for x in g2['bb']],
                    'n_children': len(g2['children'])})
with open(os.path.join(OUT, 'oas_f005_probe.json'), 'w') as fp:
    json.dump({'report': report, 'context': ctx}, fp, indent=1)
print('WROTE', os.path.join(OUT, 'oas_f005_probe.json'))
print('PROBE DONE (no save)')