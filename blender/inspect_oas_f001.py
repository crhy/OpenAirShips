"""oas-f001 inspection: what the current master actually contains around the stair, sun deck and pool.
READ-ONLY (never saves). Prints a JSON report to stdout; captures the lane-gap map like walk_test does.
Usage: flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" --python <abs>/blender/inspect_oas_f001.py
"""
import bpy, json, math, sys
from mathutils import Vector

CX, CY = 0.923723, 0.925320
rep = {}

# ---- 1. objects of interest -------------------------------------------------
keys = ('staircase', 'pool', 'gym', 'sun deck', 'sundeck', 'landing', 'sun_deck')
oi = {}
for o in bpy.data.objects:
    low = o.name.lower()
    if not any(k in low for k in keys):
        continue
    d = {'type': o.type, 'parent': o.parent.name if o.parent else None,
         'cols': [c.name for c in o.users_collection],
         'vis': o.visible_get()}
    if o.type == 'MESH':
        me = o.data
        d['verts'] = len(me.vertices)
        d['faces'] = len(me.polygons)
        d['uv'] = [u.name for u in me.uv_layers]
        d['mats'] = [s.material.name if s.material else None for s in o.material_slots]
        mw = o.matrix_world
        pts = [mw @ v.co for v in me.vertices]
        if pts:
            d['bounds'] = [[round(min(p[i] for p in pts), 2), round(max(p[i] for p in pts), 2)]
                           for i in range(3)]
    oi[o.name] = d
rep['objects'] = oi

# ---- 2. staircase mesh anatomy ----------------------------------------------
st = {}
for o in bpy.data.objects:
    if 'Staircase' not in o.name or o.type != 'MESH':
        continue
    me = o.data
    mw = o.matrix_world
    mats = [s.material.name if s.material else '' for s in o.material_slots]
    per = {}
    tread_z = []
    tread_ang = []
    for p in me.polygons:
        m = mats[p.material_index] if p.material_index < len(mats) else ''
        nz = (mw.to_3x3() @ p.normal).z
        key = '%s|nz%.1f' % (m, round(nz, 1))
        per[key] = per.get(key, 0) + 1
        if 'Tread' in m and nz > 0.9:
            c = mw @ p.center
            tread_z.append(round(c.z, 2))
            tread_ang.append(round(math.degrees(math.atan2(c.y - CY, c.x - CX)) % 360))
    st[o.name] = {'faces': len(me.polygons), 'uv': [u.name for u in me.uv_layers],
                  'faces_by_mat_normal': per,
                  'tread_faces': len(tread_z),
                  'tread_z_range': [min(tread_z), max(tread_z)] if tread_z else None,
                  'tread_ang_cover': sorted(set(tread_ang))[:5] + ['...'] + sorted(set(tread_ang))[-5:] if tread_ang else []}
rep['staircase'] = st

# ---- 3. lane gap map (mirror walk_test floor_support with a 5-ray footprint) --
wl = json.load(open('/media/rhy/data/OpenAirShipsUE/Scripts/walk_lines.json'))
dg = bpy.context.evaluated_depsgraph_get()
sc = bpy.context.scene


def resample(pts, step=0.5):
    r = [pts[0]]
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        L = math.sqrt(dx * dx + dy * dy)
        k = max(1, int(L / step + 0.999))
        for j in range(1, k + 1):
            t = j / k
            r.append([a[0] + dx * t, a[1] + dy * t, a[2] + dz * t])
    return r


gaps = {}
for hk in ('helix1', 'helix2'):
    lane = wl[hk][0]
    pts = resample(lane)
    nf = []
    for p in pts:
        foot = Vector(p)
        hit = None
        for dx, dy in ((0, 0), (0.25, 0), (-0.25, 0), (0, 0.25), (0, -0.25)):
            h, loc, nor, idx, ob, _ = sc.ray_cast(dg, foot + Vector((dx, dy, 0.6)),
                                                 Vector((0, 0, -1)), distance=1.8)
            if h and nor.z > 0.6:
                hit = ob.name if ob else '?'
                break
        if not hit:
            nf.append([round(p[0], 2), round(p[1], 2), round(p[2], 2)])
    gaps[hk] = {'n_samples': len(pts), 'nofloor': len(nf), 'ex': nf[:10],
                'nofloor_z': sorted({round(p[2], 1) for p in nf})}
rep['lane_gaps'] = gaps

# ---- 4. sun-deck landing area -------------------------------------------------
# what surfaces exist near the lane top / sun_deck route points?
probes = [(8.667, -3.192, 18.03, 'lane_top'),
          (7.765, -5.847, 18.395, 'sunroute1'),
          (8.177, -5.441, 18.395, 'sunroute2'),
          (7.354, -6.253, 18.395, 'sunroute3')]
land = {}
for x, y, z, tag in probes:
    foot = Vector((x, y, z))
    hits = []
    for dx, dy in ((0, 0), (0.3, 0), (-0.3, 0), (0, 0.3), (0, -0.3)):
        h, loc, nor, idx, ob, _ = sc.ray_cast(dg, foot + Vector((dx, dy, 0.6)),
                                              Vector((0, 0, -1)), distance=2.5)
        if h:
            hits.append({'obj': ob.name if ob else '?', 'nz': round(nor.z, 2),
                         'z': round(loc.z, 2)})
    near = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.visible_get():
            continue
        mw = o.matrix_world
        pts = [mw @ v.co for v in o.data.vertices]
        if not pts:
            continue
        xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
        if (min(xs) - 1.5 <= x <= max(xs) + 1.5 and min(ys) - 1.5 <= y <= max(ys) + 1.5
                and min(zs) <= z + 1.0 and max(zs) >= z - 1.5):
            near.append({'obj': o.name, 'z': [round(min(zs), 2), round(max(zs), 2)]})
    land[tag] = {'hits': hits[:6], 'near_objects': near[:12]}
rep['landing_area'] = land

# ---- 5. tread material --------------------------------------------------------
mat = bpy.data.materials.get('Stair Treads - Polished Warm Oak')
if mat:
    rep['tread_mat'] = {'nodes': sorted({n.bl_idname for n in mat.node_tree.nodes}) if mat.node_tree else []}
users = [o.name for o in bpy.data.objects if o.type == 'MESH'
         and any(s.material and s.material.name == 'Stair Treads - Polished Warm Oak'
                 for s in o.material_slots)]
rep['tread_mat_users'] = users

print('INSPECT_JSON_START')
print(json.dumps(rep))
print('INSPECT_JSON_END')