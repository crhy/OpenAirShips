"""oas-f005 probe 4: resolve the open support questions before writing the fix.

  A. Kitchen - Herbs / Kitchen - Herb Plant : is there a counter/shelf under them,
     or is the floor the true support?  (grid of down-casts + horizontal edge scans)
  B. Quiet - Books / Lounge - Console / Suite - Throw Pillows / Bedroom One - Books /
     Library - Pillows / Orchard 01 : confirm the audit's support and the exact
     support-surface z under the prop's own footprint.
  C. Patio table : leg foot z vs the deck top under each leg.
  D. Library cabinet : floor top and rug top at points just outside the footprint,
     cabinet bottom z, bust bottom z and the cabinet top surface under the bust.
  E. Pergola bulbs : up-cast from the bulb top -> festoon cable z, and the raise that
     leaves a 0.010 m attachment gap.

READ-ONLY, prints JSON.
"""
import bpy, json
from mathutils import Vector

dg = bpy.context.evaluated_depsgraph_get()
scn = bpy.context.scene
out = {}


def obj_bb(name):
    """World bbox of a root's whole mesh hierarchy (EMPTY roots have no own geometry)."""
    o = bpy.data.objects.get(name)
    if o is None:
        return None
    st = [o]; ms = []
    while st:
        c = st.pop(); st.extend(c.children)
        if c.type == 'MESH' and c.visible_get():
            ms.append(c)
    if not ms:
        return None
    V = []
    for m in ms:
        ev = m.evaluated_get(dg)
        try:
            me = ev.to_mesh()
        except RuntimeError:
            ev.to_mesh_clear()
            continue
        if me is None or not len(me.vertices):
            ev.to_mesh_clear()
            continue
        mw = m.matrix_world
        V.extend(mw @ v.co for v in me.vertices)
        ev.to_mesh_clear()
    if not V:
        return None
    xs = [v.x for v in V]; ys = [v.y for v in V]; zs = [v.z for v in V]
    return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))


def down(x, y, z, dist=6.0):
    h, l, n, i, ob, mw = scn.ray_cast(dg, Vector((x, y, z)), Vector((0, 0, -1)), distance=dist)
    return {'hit': ob.name if h else None, 'z': round(l.z, 4) if h else None}


def up(x, y, z, dist=6.0):
    h, l, n, i, ob, mw = scn.ray_cast(dg, Vector((x, y, z)), Vector((0, 0, 1)), distance=dist)
    return {'hit': ob.name if h else None, 'z': round(l.z, 4) if h else None}


def horiz(x, y, z, dx, dy, dist=2.0):
    h, l, n, i, ob, mw = scn.ray_cast(dg, Vector((x, y, z)), Vector((dx, dy, 0)), distance=dist)
    return {'hit': ob.name if h else None,
            'p': [round(v, 4) for v in (l.x, l.y, l.z)] if h else None}


def grid(name, zstart, n=5, span=0.6, dist=6.0):
    bb = obj_bb(name)
    if bb is None:
        return {'bb': None}
    cx = (bb[0] + bb[3]) / 2; cy = (bb[1] + bb[4]) / 2
    res = []
    for i in range(n):
        for j in range(n):
            x = cx - span / 2 + span * i / (n - 1)
            y = cy - span / 2 + span * j / (n - 1)
            res.append({'xy': [round(x, 3), round(y, 3)], **down(x, y, zstart, dist)})
    return {'bb': [round(v, 4) for v in bb], 'casts': res}


# ---- A. kitchen ---------------------------------------------------------------
for nm in ['Kitchen - Herbs', 'Kitchen - Herb Plant']:
    bb = obj_bb(nm)
    out['A_' + nm] = {'bb': [round(v, 4) for v in bb] if bb else None}
    if bb:
        cx = (bb[0] + bb[3]) / 2; cy = (bb[1] + bb[4]) / 2
        out['A_' + nm]['down_from_top'] = grid(nm, bb[5] + 0.5, 5, max(bb[3] - bb[0], bb[4] - bb[1]) + 0.4)
        out['A_' + nm]['down_just_below'] = grid(nm, bb[2] - 0.001, 5, max(bb[3] - bb[0], bb[4] - bb[1]) + 0.4)
        out['A_' + nm]['edges'] = {
            'px': horiz(cx, cy, bb[2] + 0.02, 1, 0), 'nx': horiz(cx, cy, bb[2] + 0.02, -1, 0),
            'py': horiz(cx, cy, bb[2] + 0.02, 0, 1), 'ny': horiz(cx, cy, bb[2] + 0.02, 0, -1)}
        out['A_' + nm]['counter_scan'] = [
            {'z': round(z, 3), **down(cx, cy, z)} for z in (-13.0, -13.5, -14.0, -14.3, -14.39, -14.5, -15.0)]

# ---- B. confirm supports -----------------------------------------------------
for nm, zoff in [('Quiet - Books', 0.0), ('Lounge - Console', 0.0),
                 ('Suite - Throw Pillows', 0.0), ('Bedroom One - Books', 0.0),
                 ('Library - Pillows', 0.0), ('Orchard 01 - Orange tree and planter', 0.0),
                 ('Date palm 03 - Potted edible Phoenix', 0.0)]:
    bb = obj_bb(nm)
    if bb is None:
        out['B_' + nm] = 'MISSING'
        continue
    cx = (bb[0] + bb[3]) / 2; cy = (bb[1] + bb[4]) / 2
    out['B_' + nm] = {'bb': [round(v, 4) for v in bb],
                      'down_centre': down(cx, cy, bb[2] - 0.001),
                      'down_grid': grid(nm, bb[2] - 0.001, 3, max(bb[3] - bb[0], bb[4] - bb[1]) * 0.6),
                      'up_centre': up(cx, cy, bb[5] + 0.003)}

# ---- C. patio table ----------------------------------------------------------
legs = ['Patio Table - Splayed Leg 0%d' % i for i in range(1, 5)]
out['C_patio'] = {}
for lg in legs:
    bb = obj_bb(lg)
    out['C_patio'][lg] = {'bb': [round(v, 4) for v in bb] if bb else None}
    if bb:
        cx = (bb[0] + bb[3]) / 2; cy = (bb[1] + bb[4]) / 2
        out['C_patio'][lg]['foot_down'] = down(cx, cy, bb[2] - 0.001)
top = obj_bb('Patio Table - Round Molded Top')
apron = obj_bb('Patio Table - Underside Apron')
out['C_patio']['top_bb'] = [round(v, 4) for v in top] if top else None
out['C_patio']['apron_bb'] = [round(v, 4) for v in apron] if apron else None
if top and apron:
    out['C_patio']['apron_to_top'] = {'gap': round(top[2] - apron[5], 4)}

# ---- D. library cabinet / bust ----------------------------------------------
cab = obj_bb('Library - Cabinet')
bust = obj_bb('Library - Bust')
out['D'] = {'cabinet_bb': [round(v, 4) for v in cab] if cab else None,
            'bust_bb': [round(v, 4) for v in bust] if bust else None}
if cab:
    ccx = (cab[0] + cab[3]) / 2; ccy = (cab[1] + cab[4]) / 2
    out['D']['cabinet_bottom'] = cab[2]
    out['D']['outside_floor'] = {
        'south': down(ccx, cab[1] - 0.6, cab[5] + 0.5),
        'north': down(ccx, cab[4] + 0.6, cab[5] + 0.5),
        'west': down(cab[0] - 0.6, ccy, cab[5] + 0.5),
        'east': down(cab[3] + 0.6, ccy, cab[5] + 0.5)}
    out['D']['cabinet_top_under_bust'] = (
        down((bust[0] + bust[3]) / 2, (bust[1] + bust[4]) / 2, cab[5] - 0.001) if bust else None)
if bust and cab:
    out['D']['bust_bottom'] = bust[2]
    out['D']['bust_above_cabinet_top'] = round(bust[2] - cab[5], 4)

# ---- E. pergola bulbs --------------------------------------------------------
bulbs = ['Pergola - Warm bulb -1 %02d' % i for i in (0, 1, 7, 14)]
out['E_bulbs'] = {}
for b in bulbs:
    bb = obj_bb(b)
    if bb is None:
        out['E_bulbs'][b] = 'MISSING'
        continue
    cx = (bb[0] + bb[3]) / 2; cy = (bb[1] + bb[4]) / 2
    ups = []
    for i in range(3):
        for j in range(3):
            x = cx - 0.02 + 0.04 * i / 2
            y = cy - 0.02 + 0.04 * j / 2
            ups.append({'xy': [round(x, 3), round(y, 3)], **up(x, y, bb[5] + 0.003, 1.0)})
    out['E_bulbs'][b] = {'bb': [round(v, 4) for v in bb], 'up_centre': up(cx, cy, bb[5] + 0.003, 1.0),
                         'up_grid': ups}

print(json.dumps(out, indent=1))