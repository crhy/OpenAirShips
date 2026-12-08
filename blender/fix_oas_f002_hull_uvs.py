"""oas-f002: UV-unwrap the 40 hull exterior actors, and put the 8 propulsion ducts back on the
canonical thruster ring before the surgical re-import.

Run ONCE from CURRENT (the master); re-running from the output is refused:
    flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" --python <abs>/blender/fix_oas_f002_hull_uvs.py

What it does:
  1. Restores the canonical propulsion-duct placement. The master's ducts had drifted off it: their
     world geometry sits at radii 5.31..77.09 m from the hull axis (one duct inside the hull at
     r 5.3, another 77 m out), while Lvl_AirShip still holds the canonical ring. remount_thrusters.py
     and repair_duct_parenting.py both define that placement as location=PIV=(0.923723, 0.925320, 0),
     rotation_euler=(0, 0, 45k deg), which with the duct mesh's local bbox y[32.80, 49.51] puts the
     geometry on a ring centred at r 41.155 m - and reproduces all eight UE actor centres to the
     centimetre under the Blender->UE map (x, y, z) -> (x*100, -y*100, z*100). Re-importing the
     drifted positions would have moved 8 exterior actors in the level, so the placement is restored
     first and the re-import is position-preserving for all 40 actors. The pivots are re-hung at the
     duct centre (repivot_thrusters.py) so the articulation rig survives.
  2. UV-unwraps all 40 actors with 2 layers each. 'UVMap' uses the hull sun-deck tile scale
     (1 UV unit = 3.2 m, phase 0.923723/0.925320/0.0 - the formula texture_sundeck.py applies to
     Airship - Complete Exterior), so the skin tiles across segments and reduces exactly to the hull
     formula on the upward-facing deck surfaces. 'Lightmap' is the same projection at 1 UV unit = 1 m
     (the oas-f001 convention). Both are world-space dominant-axis box projections, so the vertical
     duct faces stay non-degenerate. Materials are untouched.

The 5 mesh datablocks are shared by 8 instances each, so every object gets its own mesh copy first:
a world-space bake into a shared datablock would hand 7 of the 8 instances the wrong UVs.

Saves next to CURRENT as "AirShip - oas-f002 hull uvs.blend" (never overwrites the master).
"""
import bpy, json, math, os, re
from mathutils import Vector

ROOT = '/media/rhy/data/OpenAirShipsBlender/'
OUT_BLEND = ROOT + 'AirShip - oas-f002 hull uvs.blend'
REPORT = ROOT + 'recovery_review/oas_f002_hull_uvs.json'

CX, CY = 0.923723, 0.925320
PHASE = (CX, CY, 0.0)
TILE_M = 3.2
PIV = Vector((CX, CY, 0.0))

targets = [o for o in bpy.data.objects
           if o.type == 'MESH' and o.name.startswith('Airship - ')
           and ('Core Segment' in o.name or 'Propulsion Duct' in o.name)]
assert len(targets) == 40, len(targets)
assert all(len(o.data.uv_layers) == 0 for o in targets), \
    'targets already carry UV layers - run from CURRENT, not from the output'

report = {'targets': len(targets)}


def world_radius(o):
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    rs = [math.hypot(p.x - CX, p.y - CY) for p in pts]
    return [round(min(rs), 2), round(max(rs), 2)]


def world_centre(o):
    mw = o.matrix_world
    pts = [mw @ v.co for v in o.data.vertices]
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    return [(lo[i] + hi[i]) / 2 for i in range(3)]


ducts = [bpy.data.objects['Airship - Propulsion Duct %02d' % k] for k in range(1, 9)]
report['duct_radius_before'] = {d.name: world_radius(d) for d in ducts}

for k, d in enumerate(ducts):
    d.parent = None
    d.matrix_parent_inverse.identity()
    d.location = PIV
    d.rotation_euler = (0.0, 0.0, math.radians(45.0 * k))
    d.scale = (1.0, 1.0, 1.0)
bpy.context.view_layer.update()

for k, d in enumerate(ducts):
    piv = bpy.data.objects['Airship - Thruster Pivot %02d' % (k + 1)]
    pts = [d.matrix_world @ v.co for v in d.data.vertices]
    ctr = Vector((sum(p.x for p in pts) / len(pts),
                  sum(p.y for p in pts) / len(pts),
                  sum(p.z for p in pts) / len(pts)))
    world = d.matrix_world.copy()
    piv.parent = None
    piv.location = ctr
    piv.rotation_euler = (0.0, 0.0, math.atan2(ctr.y - CY, ctr.x - CX))
    bpy.context.view_layer.update()
    d.parent = piv
    d.matrix_parent_inverse = piv.matrix_world.inverted()
    d.matrix_world = world
    bpy.context.view_layer.update()

report['duct_radius_after'] = {d.name: world_radius(d) for d in ducts}
report['duct_ue_centres'] = {}
for d in ducts:
    c = world_centre(d)
    report['duct_ue_centres'][d.name] = [round(c[0] * 100), round(-c[1] * 100), round(c[2] * 100)]


def world_uv(p, wn, scale):
    ax = max(range(3), key=lambda i: abs(wn[i]))
    i, j = [k for k in range(3) if k != ax]
    return ((p[i] - PHASE[i]) * scale, (p[j] - PHASE[j]) * scale)


families = {}
for o in sorted(targets, key=lambda x: x.name):
    me = o.data.copy()
    o.data = me
    base = me.uv_layers.new(name='UVMap')
    light = me.uv_layers.new(name='Lightmap')
    mw = o.matrix_world
    umin = vmin = 1e18
    umax = vmax = -1e18
    for poly in me.polygons:
        wn = (mw.to_3x3() @ poly.normal).normalized()
        for li in poly.loop_indices:
            wp = mw @ me.vertices[me.loops[li].vertex_index].co
            u, v = world_uv(wp, wn, 1.0 / TILE_M)
            base.data[li].uv = (u, v)
            light.data[li].uv = world_uv(wp, wn, 1.0)
            umin = min(umin, u); umax = max(umax, u)
            vmin = min(vmin, v); vmax = max(vmax, v)
    me.update()

    fam = re.sub(r'[- ]\d\d$', '', o.name[len('Airship - '):])
    f = families.setdefault(fam, {'objects': 0, 'verts': 0, 'faces': 0, 'uv': [],
                                  'uv_u': [0, 0], 'uv_v': [0, 0], 'materials': []})
    f['objects'] += 1
    f['verts'] += len(me.vertices)
    f['faces'] += len(me.polygons)
    f['uv'] = [u.name for u in me.uv_layers]
    f['materials'] = [m.name if m else None for m in me.materials]
    f['uv_u'] = [round(min(f['uv_u'][0], umin), 2), round(max(f['uv_u'][1], umax), 2)]
    f['uv_v'] = [round(min(f['uv_v'][0], vmin), 2), round(max(f['uv_v'][1], vmax), 2)]

report['families'] = families
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
os.makedirs(os.path.dirname(REPORT), exist_ok=True)
with open(REPORT, 'w') as fh:
    json.dump(report, fh, indent=1)

print('FIX OK ->', OUT_BLEND)
print('duct radius before:', json.dumps(report['duct_radius_before']))
print('duct radius after: ', json.dumps(report['duct_radius_after']))
print('duct UE centres:   ', json.dumps(report['duct_ue_centres']))
print('families:', json.dumps(families, indent=1))
print('REPORT ->', REPORT)