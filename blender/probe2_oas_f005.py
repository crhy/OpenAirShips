"""oas-f005 probe 2: cable identity, patio table assembly, Quiet Books support, ice cube in glass.
READ-ONLY (never saves). Writes blender/audit/out/oas_f005_probe2.json
Usage: flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
    --python <abs>/blender/probe2_oas_f005.py
"""
import bpy, json, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree

BLENDER_DIR = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BLENDER_DIR, 'audit', 'out')
CURRENT = open(os.path.join(BLENDER_DIR, 'CURRENT')).read().strip()
print('CURRENT:', CURRENT)

EXCL_COL = ('_Asset Templates', 'PH Template', '90 - Environment', 'Hero Cameras', 'Tour Cameras')
dg = bpy.context.evaluated_depsgraph_get()
scn = bpy.context.scene

def excluded(o):
    cs = o.users_collection
    return (not cs) or all(any(c.name.startswith(e) for e in EXCL_COL) for c in cs)

def hier_verts(root):
    """World verts of a root and all its child meshes (EMPTY roots have no own geometry)."""
    out = []
    st = [root]
    while st:
        c = st.pop(); st.extend(c.children)
        if c.type == 'MESH' and c.visible_get():
            ev = c.evaluated_get(dg); me = ev.to_mesh()
            if me is not None:
                mw = c.matrix_world
                out.extend(mw @ v.co for v in me.vertices)
                ev.to_mesh_clear()
    return out


def world_bb(root):
    xs = []; ys = []; zs = []
    for w in hier_verts(root):
        xs.append(w.x); ys.append(w.y); zs.append(w.z)
    if not xs:
        return None
    return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))

out = {}

# ---- 1. Festoon cable identity ----
cables = []
for o in bpy.data.objects:
    if 'festoon' in o.name.lower() or 'cable' in o.name.lower():
        chain = []
        p = o.parent
        while p:
            chain.append(p.name); p = p.parent
        ev = o.evaluated_get(dg); me = ev.to_mesh() if o.type == 'MESH' else None
        nf = len(me.polygons) if me else None
        bb = world_bb(o)
        curve_info = None
        if o.type == 'CURVE':
            d = o.data
            curve_info = {'bevel_depth': d.bevel_depth, 'bevel_resolution': d.bevel_resolution,
                          'extrude': d.extrude, 'dimensions': d.dimensions}
        cables.append({'name': o.name, 'type': o.type, 'parent': o.parent.name if o.parent else None,
                       'chain': chain, 'cols': [c.name for c in o.users_collection],
                       'visible': o.visible_get(), 'n_faces': nf,
                       'bb': [round(x, 3) for x in bb] if bb else None,
                       'curve': curve_info,
                       'hide_render': o.hide_render, 'hide_viewport': o.hide_viewport})
        if me:
            ev.to_mesh_clear()
out['cables'] = cables

# ---- 2. bulb <-> cable exact distance (BVH nearest) ----
bulb_names = [o.name for o in bpy.data.objects if 'Warm bulb' in o.name and o.type == 'MESH']
cable_meshes = []
for o in bpy.data.objects:
    if 'Festoon cable' not in o.name or not o.visible_get():
        continue
    if o.type == 'MESH':
        cable_meshes.append(o)
    elif o.type == 'CURVE' and o.data.bevel_depth > 0:
        cable_meshes.append(o)
if cable_meshes and bulb_names:
    V = []; F = []
    for m in cable_meshes:
        ev = m.evaluated_get(dg)
        try:
            me = ev.to_mesh()
        except RuntimeError:
            me = None
        if me is None:
            continue
        me.calc_loop_triangles(); base = len(V); mw = m.matrix_world
        V.extend(mw @ v.co for v in me.vertices)
        F.extend(tuple(base + i for i in t.vertices) for t in me.loop_triangles)
        ev.to_mesh_clear()
    bvh = BVHTree.FromPolygons(V, F, epsilon=0.0)
    dists = []
    for bn in sorted(bulb_names)[:6]:
        b = bpy.data.objects[bn]
        ev = b.evaluated_get(dg); me = ev.to_mesh()
        if me is None:
            continue
        mw = b.matrix_world
        dmin = min(bvh.find_nearest(mw @ v.co)[3] for v in me.vertices)
        dists.append({'bulb': bn, 'min_dist_to_cable': round(dmin, 4)})
        ev.to_mesh_clear()
    out['bulb_cable_dist'] = dists

# ---- 3. Patio table assembly ----
patio = [o for o in bpy.data.objects if o.name.startswith('Patio Table') and o.type == 'MESH' and o.visible_get()]
top = bpy.data.objects.get('Patio Table - Round Molded Top')
apron = bpy.data.objects.get('Patio Table - Underside Apron')
leg = bpy.data.objects.get('Patio Table - Splayed Leg 01')
pat = {}
if top and apron and leg:
    tv = hier_verts(top); av = hier_verts(apron); lv = hier_verts(leg)
    tzmin = min(v.z for v in tv); azmin = min(v.z for v in av); azmax = max(v.z for v in av)
    lzmax = max(v.z for v in lv)
    # down-cast from top bottom-face verts (z within 2cm of tzmin), grid-subsampled
    lowt = [v for v in tv if v.z < tzmin + 0.02]
    lowt = lowt[::max(1, len(lowt) // 40)]
    hits = {}
    for v in lowt:
        o = Vector((v.x, v.y, v.z + 0.003))
        for _ in range(6):
            h, l, nn, i, ob, mw = scn.ray_cast(dg, o, Vector((0, 0, -1)), distance=3.0)
            if not h:
                break
            if ob.name.startswith('Patio Table - Round Molded Top'):
                o = l - Vector((0, 0, 0.0005)); continue
            k = (ob.name, round(v.z - l.z, 3))
            hits[k] = hits.get(k, 0) + 1
            break
    pat['top_down_hits'] = [{'hit': h, 'gap': g, 'n': c} for (h, g), c in sorted(hits.items(), key=lambda x: -x[1])]
    # apron: bottom-face verts down-cast
    lowa = [v for v in av if v.z < azmin + 0.02]
    lowa = lowa[::max(1, len(lowa) // 40)]
    hits2 = {}
    for v in lowa:
        o = Vector((v.x, v.y, v.z + 0.003))
        for _ in range(6):
            h, l, nn, i, ob, mw = scn.ray_cast(dg, o, Vector((0, 0, -1)), distance=3.0)
            if not h:
                break
            if ob.name.startswith('Patio Table - Underside Apron'):
                o = l - Vector((0, 0, 0.0005)); continue
            k = (ob.name, round(v.z - l.z, 3))
            hits2[k] = hits2.get(k, 0) + 1
            break
    pat['apron_down_hits'] = [{'hit': h, 'gap': g, 'n': c} for (h, g), c in sorted(hits2.items(), key=lambda x: -x[1])]
    # apron centre: is there a hole? cast up from below centre
    cx = (min(v.x for v in av) + max(v.x for v in av)) / 2
    cy = (min(v.y for v in av) + max(v.y for v in av)) / 2
    h, l, nn, i, ob, mw = scn.ray_cast(dg, Vector((cx, cy, azmin - 0.1)), Vector((0, 0, 1)), distance=1.0)
    pat['apron_centre_up'] = {'hit': ob.name if h else None, 'z': round(l.z, 3) if h else None}
    pat['z'] = {'top_zmin': round(tzmin, 3), 'apron_zmin': round(azmin, 3), 'apron_zmax': round(azmax, 3),
                'leg_zmax': round(lzmax, 3)}
    pat['n_verts'] = {'top': len(tv), 'apron': len(av), 'leg': len(lv)}
out['patio'] = pat

# ---- 4. Quiet - Books support ----
qb = bpy.data.objects.get('Quiet - Books')
if qb:
    vs = hier_verts(qb)
    zb = min(v.z for v in vs)
    cx = (min(v.x for v in vs) + max(v.x for v in vs)) / 2
    cy = (min(v.y for v in vs) + max(v.y for v in vs)) / 2
    grid = []
    for ix in range(-3, 4):
        for iy in range(-3, 4):
            x = cx + ix * 0.3; y = cy + iy * 0.3
            h, l, nn, i, ob, mw = scn.ray_cast(dg, Vector((x, y, zb - 0.05)), Vector((0, 0, -1)), distance=2.5)
            grid.append({'x': round(x, 2), 'y': round(y, 2), 'hit': ob.name if h else None,
                         'z': round(l.z, 3) if h else None, 'gap': round(zb - l.z, 3) if h else None})
    out['quiet_books'] = {'bb_z': [round(min(v.z for v in vs), 3), round(max(v.z for v in vs), 3)],
                          'grid_below': grid}
    # nearby hierarchies within 1.2 m
    near = []
    for o in bpy.data.objects:
        if o.type not in ('MESH', 'EMPTY') or not o.visible_get() or excluded(o) \
                or o.name.startswith('Quiet - Books'):
            continue
        vs = hier_verts(o)
        if not vs:
            continue
        ob = (min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs),
              max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs))
        if (ob[0] - 1.2 < cx < ob[3] + 1.2 and ob[1] - 1.2 < cy < ob[4] + 1.2
                and ob[5] > zb - 1.5 and ob[2] < zb + 1.5):
            near.append({'name': o.name, 'type': o.type, 'bb': [round(x, 3) for x in ob]})
    out['quiet_books_nearby'] = near[:40]

# ---- 5. Ice cube in glass ----
for drink in ('Drink', 'Second Drink'):
    cube = bpy.data.objects.get(f'{drink} - Ice Cube 04')
    tea = bpy.data.objects.get(f'{drink} - Iced Tea')
    if not cube or not tea:
        continue
    cb = world_bb(cube)
    tb = world_bb(tea)
    # liquid surface: cast down from cube bottom centre
    cx = (cb[0] + cb[3]) / 2; cy = (cb[1] + cb[4]) / 2
    h, l, nn, i, ob, mw2 = scn.ray_cast(dg, Vector((cx, cy, cb[2] + 0.003)), Vector((0, 0, -1)), distance=1.0)
    # glass inner bottom: cast down from tea top centre
    tcx = (tb[0] + tb[3]) / 2; tcy = (tb[1] + tb[4]) / 2
    h2, l2, nn2, i2, ob2, mw3 = scn.ray_cast(dg, Vector((tcx, tcy, tb[5] - 0.003)), Vector((0, 0, -1)), distance=2.0)
    out[drink] = {'cube_bb': [round(x, 3) for x in cb], 'tea_bb': [round(x, 3) for x in tb],
                  'cube_down': {'hit': ob.name if h else None, 'z': round(l.z, 3) if h else None,
                               'gap': round(cb[2] - l.z, 3) if h else None},
                  'tea_down_from_top': {'hit': ob2.name if h2 else None, 'z': round(l2.z, 3) if h2 else None}}

with open(os.path.join(OUT, 'oas_f005_probe2.json'), 'w') as fp:
    json.dump(out, fp, indent=1)
print('WROTE', os.path.join(OUT, 'oas_f005_probe2.json'))
print('PROBE2 DONE (no save)')