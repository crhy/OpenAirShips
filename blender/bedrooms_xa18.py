"""Issue #18 bedrooms, rebuilt on the live master (xa18).

Runs rhY's own bedroom chain in one Blender session (one load of the master, one save):
  build_bedrooms_issue18.py  issue #18 primitives - centred bed with a short headboard
                             facing the glass, sleek white couches either side, thick
                             fluffy white carpet, standing desk band round the thrust pipe
                             carrying monitor, laptop, keyboard, mouse and mouse pad
  beds_i24.py                real beds (FORSSA in Bedroom One and the Master Suite, twin
                             over twin bunk in Bedroom Two), nightstands, armchair pair and
                             side table facing the view on the other side
  fix_nightstands.py         nightstands mirrored about the bed axis
  desks_flush.py             standing desks flush to the pipe flank, one clean crescent arc
Then the two issue #25 bedroom placements rhY approved (bed and nightstands clear of the
doorway in Bedroom One; bunk long side on the core wall, ladder side to the window) and the
issue #18 thick fluffy white carpet, which beds_i24.py deletes with the 'Bedroom Build' mesh.
Re-runnable: every step is guarded by a custom property.
"""
import bpy, bmesh, math, json, sys, runpy
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

ROOT = '/media/rhy/data/OpenAirShipsBlender/'
REPO = '/home/rhy/strata-fleet/worktrees/xa18-openairships-bedroom-designs/blender/'
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import interior_lib as L
import glb_lib as G

CX, CY = 0.923723, 0.925320
LD = -15.3934 + 0.020
MF = -12.209
R = {'steps': [], 'carpet': [], 'i25': []}


def P(a, r, z=0.0):
    a = math.radians(a)
    return Vector((CX + r * math.cos(a), CY + r * math.sin(a), z))


def ang(v):
    return math.degrees(math.atan2(v.y - CY, v.x - CX)) % 360


def rr(v):
    return math.hypot(v.x - CX, v.y - CY)


def pts(o):
    return [m.matrix_world @ v.co for m in G.hier(o) if m.type == 'MESH' for v in m.data.vertices]


def cen(o):
    V = pts(o)
    return sum(V, Vector()) / len(V)


def move(objs, d):
    for o in objs:
        o.location += d
    bpy.context.view_layer.update()


def rotate_about(o, deg):
    V = pts(o)
    c = sum(V, Vector()) / len(V)
    o.matrix_world = (Matrix.Translation((c.x, c.y, 0)) @ Matrix.Rotation(math.radians(deg), 4, 'Z')
                      @ Matrix.Translation((-c.x, -c.y, 0)) @ o.matrix_world)
    bpy.context.view_layer.update()


ex = bpy.data.objects['Airship - Complete Exterior']
ew = ex.matrix_world
HV = [ew @ v.co for v in ex.data.vertices]
HULL = BVHTree.FromPolygons(HV, [list(p.vertices) for p in ex.data.polygons])


def clear_of_hull(objs, margin=0.03, zmin=None):
    for o in objs:
        for v in pts(o)[::5]:
            if zmin is not None and v.z < zmin:
                continue
            if HULL.find_nearest(v)[3] < margin:
                return False
    return True


# ---- rhY's chain, in order ---------------------------------------------------
for script in ('build_bedrooms_issue18.py', 'beds_i24.py', 'fix_nightstands.py', 'desks_flush.py'):
    runpy.run_path(REPO + script, run_name='__main__')
    R['steps'].append(script)
    print('CHAIN OK', script)
    sys.stdout.flush()

# ---- issue #25 bedroom placements (the two rhY approved for these rooms) ------
# 5 beds out of the doorway (lower bedrooms): slide bed + nightstands along the bay
for tag, bay in (('Bedroom One', 67.5),):
    bed = bpy.data.objects.get(tag + ' - Bed')
    ns = [bpy.data.objects.get('%s - Nightstand %d' % (tag, k)) for k in (1, 2)]
    grp = [o for o in [bed] + ns if o]
    if not grp or bed.get('i25_shift'):
        continue
    tan = Vector((-math.sin(math.radians(bay)), math.cos(math.radians(bay)), 0))
    moved = 0.0
    for _ in range(30):
        move(grp, tan * 0.05)
        moved += 0.05
        if not clear_of_hull(grp, 0.04, zmin=LD + 0.1):
            move(grp, -tan * 0.05)
            moved -= 0.05
            break
    bed['i25_shift'] = round(moved, 2)
    R['i25'].append({'tag': tag, 'bed_shift': round(moved, 2)})

# 6 bunk bed: long side against the core wall, ladder side facing the window
bk = bpy.data.objects.get('Bedroom Two - Bunk') or bpy.data.objects.get('Bedroom Two - Bed')
if bk and not bk.get('i25_bunk'):
    bay = 247.5
    out = Vector((math.cos(math.radians(bay)), math.sin(math.radians(bay)), 0))
    tan = Vector((-out.y, out.x, 0))
    V = pts(bk)
    c = sum(V, Vector()) / len(V)
    e_out = max((v - c).dot(out) for v in V) - min((v - c).dot(out) for v in V)
    e_tan = max((v - c).dot(tan) for v in V) - min((v - c).dot(tan) for v in V)
    if e_out > e_tan:
        rotate_about(bk, 90)
    V = pts(bk)
    c = sum(V, Vector()) / len(V)
    lo = min(v.z for v in V)
    mid = [v for v in V if lo + 0.4 < v.z < lo + 1.3]
    plus = sum(1 for v in mid if (v - c).dot(out) > 0.25)
    minus = sum(1 for v in mid if (v - c).dot(out) < -0.25)
    if minus > plus:
        rotate_about(bk, 180)
    V = pts(bk)
    hb = min(rr(v) for v in V)
    move([bk], out * (13.72 - hb))
    ns = [bpy.data.objects.get('Bedroom Two - Nightstand %d' % k) for k in (1, 2)]
    V = pts(bk)
    c = sum(V, Vector()) / len(V)
    half = max((v - c).dot(tan) for v in V)
    for k, sd in enumerate((-1, 1)):
        o = ns[k]
        if not o:
            continue
        NV = pts(o)
        nc = sum(NV, Vector()) / len(NV)
        tgt = c + tan * sd * (half + 0.32)
        tgt = Vector((tgt.x, tgt.y, 0))
        tgt = P(ang(tgt), 13.95)
        move([o], Vector((tgt.x - nc.x, tgt.y - nc.y, 0)))
    bk['i25_bunk'] = True
    R['i25'].append({'tag': 'Bedroom Two', 'bunk': 'long side on the core wall'})

# ---- issue #18: a very thick fluffy white carpet under the sleeping and sitting area
fluff = L.solid_mat('Bed - Fluffy White Rug', (0.94, 0.94, 0.93, 1), roughness=0.95, sheen=0.6)
ROOMS = [('Bedroom One', 'Bedroom One', 67.5, LD, 13.72, 26.08),
         ('Bedroom Two', 'Bedroom Two', 247.5, LD, 13.72, 26.08),
         ('Master Suite', '01 - Master Suite', 22.5, MF, 21.8, 29.30)]
for tag, colname, C, Z, r_head, r_window in ROOMS:
    col = bpy.data.collections.get(colname)
    if not col:
        continue
    nm = '%s - Fluffy Rug' % tag
    old = bpy.data.objects.get(nm)
    if old:
        L.remove_hierarchy(nm)
    m = L.Mesh(nm)
    r0 = r_head - 1.0
    r1 = min(r_window - 1.2, r_head + 7.5)
    m.sector(C - 12.0, C + 12.0, r0, r1, Z + 0.002, Z + 0.092, fluff, step_deg=0.5)
    m.build(col, uv_scale=1.0, smooth_angle=35)
    R['carpet'].append({'tag': tag, 'r': [round(r0, 2), round(r1, 2)],
                        'bearing': [C - 12.0, C + 12.0], 'pile_m': 0.09})

bpy.context.view_layer.update()
OUT = ROOT + 'AirShip - xa18 bedrooms.blend'
bpy.ops.wm.save_as_mainfile(filepath=OUT)
with open(ROOT + 'recovery_review/bedrooms_xa18.json', 'w') as f:
    json.dump(R, f, indent=1)
print('BEDROOMS XA18 OK', json.dumps(R))