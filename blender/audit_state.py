"""Headless audit of the current scene state (CPU only, no GPU driver).

Writes recovery_review/scene_audit.json with:
  * collection tree + object counts
  * main-floor and lower-deck floor coverage report (ray-cast grid vs floor finish)
  * pipeline/thrust bore positions on each deck (so gaps around pipes can be judged)
  * inventory of named assets relevant to open issues #16-#22
"""
import bpy, json, math, sys
from mathutils import Vector

ROOT = '/media/rhy/data/OpenAirShipsBlender'
OUT = {'collections': [], 'floors': {}, 'pits': [], 'asset_inventory': {}, 'counts': {}}


def walk(coll, prefix=''):
    row = {'name': coll.name, 'path': prefix + coll.name, 'objects': 0, 'children': []}
    for c in coll.children:
        row['children'].append(walk(c, prefix + coll.name + '/'))
    for o in coll.objects:
        row['objects'] += 1
    return row


for vl in bpy.data.collections:
    OUT['collections'].append(walk(vl))

# counts
OUT['counts'] = {
    'objects': len(bpy.data.objects),
    'meshes': len(bpy.data.meshes),
    'materials': len(bpy.data.materials),
    'images': len(bpy.data.images),
    'collections': len(bpy.data.collections),
}

# ---- floor coverage -------------------------------------------------------
CX, CY = 0.923723, 0.925320
FINE_Z = {
    'main': -12.229 + 0.020,   # main floor finish
    'lower': -15.3934 + 0.020, # lower deck finish (from gui_start_library.py)
}
CORE_R = 8.09

def sample_floor(tag, z_fine, r_lo, r_hi, dr, da):
    """Radial grid ray-cast straight down over the deck area; record coverage."""
    scn = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    hits = miss = 0
    misses = []
    r = r_lo
    while r <= r_hi:
        a = 0.0
        while a <= 360.0 + 1e-6:
            ang = math.radians(a)
            x = CX + r * math.cos(ang)
            y = CY + r * math.sin(ang)
            res, loc, nrm, idx, ob, mat = scn.ray_cast(dg, Vector((x, y, z_fine + 0.11)), Vector((0, 0, -1)), distance=0.30)
            if res and abs(loc.z - z_fine) < 0.03 and abs(nrm.z) > 0.9:
                hits += 1
            else:
                miss += 1
                if len(misses) < 400:
                    misses.append([round(math.degrees(a), 1), round(r, 2)])
            a += da
        r += dr
    detail = {'tag': tag, 'z': z_fine, 'r': [r_lo, r_hi], 'step': [dr, da],
              'hits': hits, 'misses': miss, 'miss_pct': round(100.0 * miss / max(1, hits + miss), 2),
              'misses_sample': misses}
    OUT['floors'][tag] = detail
    print('FLOOR', tag, 'hits=%d misses=%d (%.1f%%)' % (hits, miss, 100.0 * miss / max(1, hits + miss)))
    return detail

# main floor: radius up to glass at its height (~30m). Use 29.5 to stay inside glass.
sample_floor('main', FINE_Z['main'], CORE_R, 29.5, 0.5, 3.0)
# lower deck: glass radius at z=-15.4 is smaller; estimate 17.0
sample_floor('lower', FINE_Z['lower'], CORE_R, 16.8, 0.5, 3.0)

# ---- thrust pipe pits -------------------------------------------------------
# Ray-cast UP from just below the floor to find where there is no floor slab at all
# (open pits / egress around thrust pipes), using a coarser grid.
def find_pits(tag, z_fine, r_lo, r_hi, dr=0.6, da=2.0):
    scn = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    pits = []
    r = r_lo
    while r <= r_hi:
        a = 0.0
        while a <= 360.0 + 1e-6:
            ang = math.radians(a)
            x = CX + r * math.cos(ang)
            y = CY + r * math.sin(ang)
            res, loc, nrm, idx, ob, mat = scn.ray_cast(dg, Vector((x, y, z_fine - 0.01)), Vector((0, 0, 1)), distance=2.5)
            # a pit is where the downward floor test failed: no hit just below the finish line
            res_dn, loc_dn, nrm_dn, idx_dn, ob_dn, mat_dn = scn.ray_cast(dg, Vector((x, y, z_fine + 0.10)), Vector((0, 0, -1)), distance=0.30)
            if not (res_dn and abs(loc_dn.z - z_fine) < 0.05 and abs(nrm_dn.z) > 0.9):
                depth = None
                if res:
                    depth = round(z_fine - loc.z, 2)
                pits.append([tag, round(math.degrees(a), 1), round(r, 2), depth, ob.name if ob else None])
            a += da
        r += dr
    # cluster: keep only pits adjacent to at least one other pit within 1 step
    keep = []
    for i, p in enumerate(pits):
        r_, a_ = p[1], p[2]
        near = False
        for q in pits:
            if q is p:
                continue
            if abs(q[1] - a_) < da and abs(q[2] - r_) < dr:
                near = True
                break
        if near:
            keep.append(p)
    OUT['pits'].extend(keep)
    print('PITS', tag, 'raw=%d clustered=%d sample=%s' % (len(pits), len(keep), keep[:8]))

find_pits('main', FINE_Z['main'], CORE_R, 29.5)
find_pits('lower', FINE_Z['lower'], CORE_R, 16.8)

# ---- asset inventory --------------------------------------------------------
INV_KEYS = ['piano', 'drum', 'guitar', 'bass', 'cello', 'violin', 'dart', 'car',
            'workshop', 'washer', 'dryer', 'bench', 'cnc', 'vise', 'tumbling',
            'pool', 'workout', 'speaker', 'sound board', 'monitor', 'laptop',
            'desk', 'toolbox', 'printer']
inv = {}
for o in bpy.data.objects:
    if o.type not in ('MESH', 'LIGHT', 'CAMERA'):
        continue
    for k in INV_KEYS:
        if k in o.name.lower():
            inv[o.name] = k
            break
OUT['asset_inventory'] = dict(sorted(inv.items()))
print('ASSET INVENTORY', len(inv), 'entries; sample:', list(inv.keys())[:15])

# ---- heavy objects -----------------------------------------------------------
heavy = []
for o in bpy.data.objects:
    if o.type == 'MESH':
        n = len(o.data.vertices) if o.data else 0
        if n > 50000:
            heavy.append([o.name, n])
heavy.sort(key=lambda x: -x[1])
OUT['heavy'] = heavy[:15]
print('HEAVY', heavy[:10])

with open(ROOT + '/recovery_review/scene_audit.json', 'w') as f:
    json.dump(OUT, f, indent=1)
print('AUDIT DONE')
