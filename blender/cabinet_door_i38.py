"""xa38 cabinet-door pilot: one repeated hard-surface prop through the whole Unreal import cycle.

Parametric in WIDTH_CM - the issue's own test: change just the width in the source, reimport, and
the placed instance keeps its position and material overrides. Builds the door beside a
known-size reference (the Kitchen joinery run), records the spec the issue asks for - target
dimensions in centimetres, hinge pivot, material slots, collision, triangle count, source rights -
measures the swing clearance against the scene, exports a GLB for the UE commandlet, and saves a
new master version (never overwrites the one CURRENT points at). Re-runnable.

Usage: nice -n 10 flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
    --python <abs>/blender/cabinet_door_i38.py -- [width_cm]
"""
import bpy, bmesh, json, math, os, sys
from mathutils import Vector

ROOT = '/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import interior_lib as L
import glb_lib as G

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'audit', 'out')
os.makedirs(OUT, exist_ok=True)
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
WIDTH_CM = float(argv[0]) if argv else 48.0

# ---- the spec the issue asks to record ---------------------------------------------------------
HEIGHT_CM = 72.0          # a lower-deck cabinet door; the joinery run beside it is 2.30 m tall
THICK_CM = 2.0            # door slab
PANEL_CM = 1.0            # raised panel proud of the slab
REVEAL_CM = 0.3           # gap around the door in its opening
PULL_H_CM = 12.0          # steel bar pull length
MATS = ('xa38 - Cabinet Door Walnut', 'xa38 - Cabinet Door Steel')
RIGHTS = ('original: built in Blender from primitives by this script, no third-party source '
          'asset, no licence to carry')

W, H, T = WIDTH_CM / 100.0, HEIGHT_CM / 100.0, THICK_CM / 100.0
PANEL, REVEAL, PULL = PANEL_CM / 100.0, REVEAL_CM / 100.0, PULL_H_CM / 100.0

col = bpy.data.collections['Kitchen']
scn = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()

joinery = bpy.data.objects['Lower Deck - Kitchen Joinery']
JV = [mm.matrix_world @ v.co for mm in G.hier(joinery) if mm.type == 'MESH' for v in mm.data.vertices]
jlo = Vector((min(p.x for p in JV), min(p.y for p in JV), min(p.z for p in JV)))
jhi = Vector((max(p.x for p in JV), max(p.y for p in JV), max(p.z for p in JV)))
FLOOR = jlo.z                                    # the joinery stands on the finished floor
jcen = Vector(((jlo.x + jhi.x) / 2, (jlo.y + jhi.y) / 2, FLOOR + H / 2))

room = bpy.data.objects['Lower Deck - Kitchen Floor']
RV = [mm.matrix_world @ v.co for mm in G.hier(room) if mm.type == 'MESH' for v in mm.data.vertices]
rcen = Vector((sum(p.x for p in RV) / len(RV), sum(p.y for p in RV) / len(RV), FLOOR + H / 2))

# The joinery's front face: the largest face of the joinery mesh whose outward normal points
# away from the room centre. A ray cast from the room centre misses it (the run is L-shaped and
# the centre-to-centre line passes through the room's own floor geometry), so read the faces.
best = None
for mm in G.hier(joinery):
    if mm.type != 'MESH':
        continue
    mw = mm.matrix_world
    for p in mm.data.polygons:
        c = mw @ p.center
        n = (mw.to_3x3() @ p.normal).normalized()
        if n.z != 0:
            continue
        away = (c - rcen).length
        if n.dot(rcen - c) > 0 and (best is None or p.area > best[0]):
            best = (p.area, c, n, mm.name)
assert best is not None, 'no joinery face points away from the room centre'
front = Vector((best[1].x, best[1].y, FLOOR))     # a point on the joinery's front face, at the floor
n2 = Vector((best[2].x, best[2].y, 0)).normalized()   # outward from the joinery, into the room
side = Vector((-n2.y, n2.x, 0))                   # along the face
yaw = math.atan2(side.y, side.x)
# The chosen face can be a recessed panel with the run's frame proud of it, so put the door on
# the run's outermost plane along n2: the arc then starts in front of every joinery face.
out_max = max((p - front).dot(n2) for p in JV)
front = front + n2 * out_max

# ---- the door ----------------------------------------------------------------------------------
walnut = L.solid_mat(MATS[0], (0.30, 0.20, 0.13, 1), roughness=0.45)
steel = L.solid_mat(MATS[1], (0.62, 0.63, 0.65, 1), roughness=0.3, metallic=1.0)
m = L.Mesh('Kitchen - Cabinet Door')
# The hinge edge is the placement anchor: it stays put when WIDTH_CM changes and the door grows
# away from it, which is what lets a placed instance keep its position across a reimport.
anchor = front + n2 * T
slab_c = anchor + side * (W / 2) + n2 * (T / 2) + Vector((0, 0, H / 2))
m.box((T, W, H), (slab_c.x, slab_c.y, slab_c.z), walnut, yaw=yaw, bevel=0.004)
pc = slab_c + n2 * (PANEL / 2) + side * (W * 0.06)
m.box((PANEL, W * 0.72, H * 0.74), (pc.x, pc.y, pc.z), walnut, yaw=yaw, bevel=0.003)
pull_c = slab_c + n2 * (T / 2 + 0.035) + side * (W * 0.36) + Vector((0, 0, H * 0.12))
m.cylinder(0.009, PULL, (pull_c.x, pull_c.y, pull_c.z), steel, segments=16, axis=side)
for s in (-1, 1):
    q = pull_c + side * (s * PULL / 2)
    m.cylinder(0.007, 0.035, (q.x, q.y, q.z), steel, segments=12, axis=n2)
door = m.build(col, uv_scale=1.0, smooth_angle=35,
               props={'xa38_width_cm': WIDTH_CM, 'xa38_height_cm': HEIGHT_CM,
                      'xa38_source_rights': RIGHTS})

# second UV layer: the UE audit wants a lightmap UV next to the standard one. The pull's cone
# caps are ngons (interior_lib builds them with cap_tris=False), so triangulate them here -
# the f008 recipe - before the UV copy, so both layers cover the same faces.
me = door.data
bm = bmesh.new()
bm.from_mesh(me)
ng = [f for f in bm.faces if len(f.verts) > 4]
if ng:
    bmesh.ops.triangulate(bm, faces=ng)
uv0 = bm.loops.layers.uv.active
uv1 = bm.loops.layers.uv.new('Lightmap')
for f in bm.faces:
    for loop in f.loops:
        loop[uv1].uv = loop[uv0].uv
bm.to_mesh(me)
bm.free()

# hinge pivot: an empty on the hinge edge at mid-height, on the slab's front face
hinge_pt = anchor + Vector((0, 0, H / 2))
hinge = bpy.data.objects.new('Kitchen - Cabinet Door Hinge', None)
hinge.location = hinge_pt
hinge.empty_display_type = 'ARROWS'
hinge.empty_display_size = 0.12
col.objects.link(hinge)
hinge.parent = door
hinge.matrix_parent_inverse = door.matrix_world.inverted()
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()

# ---- swing clearance ---------------------------------------------------------------------------
# The door swings about the hinge's vertical axis from closed (slab flat along the joinery face)
# to 90 deg open (slab standing out into the room). At each angle, cast from the hinge along the
# door's own free-edge direction, starting just in front of the slab, and measure what the arc
# meets: clearance = hit distance - W, so a negative number is the arc hitting something before
# the free edge reaches it.
arc = []
for deg in range(0, 91, 15):
    a = math.radians(deg)
    d = (side * math.cos(a) + n2 * math.sin(a)).normalized()
    o = hinge_pt + n2 * (T + 0.01)
    hitob = None
    dist = None
    for _ in range(8):
        h, loc, nrm, idx, ob, _ = scn.ray_cast(dg, o, d, distance=W + 3.0)
        if not h:
            break
        if ob.name.startswith(door.name) or ob.name == hinge.name:
            o = loc + d * 1e-4
            continue
        hitob, dist = ob.name, (loc - hinge_pt).length
        break
    # nothing in range means the arc is clear for the whole probe (W + 3.0 m)
    eff = dist if dist is not None else W + 3.0
    arc.append({'deg': deg, 'obstructed_by': hitob, 'clearance_cm': round((eff - W) * 100, 2)})
worst = min((x['clearance_cm'] for x in arc if x['clearance_cm'] is not None), default=None)

# ---- spec --------------------------------------------------------------------------------------
me.calc_loop_triangles()
spec = {
    'task': 'xa38',
    'object': door.name,
    'hinge': hinge.name,
    'width_cm': round(WIDTH_CM, 2),
    'height_cm': HEIGHT_CM,
    'thickness_cm': THICK_CM,
    'panel_cm': PANEL_CM,
    'reveal_cm': REVEAL_CM,
    'pull_cm': PULL_H_CM,
    'hinge_pivot_world_m': [round(v, 4) for v in hinge_pt],
    'material_slots': [mt.name for mt in me.materials],
    'collision': 'simple box %g x %g x %g cm at the slab' % (WIDTH_CM, HEIGHT_CM, THICK_CM),
    'triangles': len(me.loop_triangles),
    'ngons': sum(1 for p in me.polygons if len(p.vertices) > 4),
    'uv_layers': [u.name for u in me.uv_layers],
    'source_rights': RIGHTS,
    'swing_arc': arc,
    'swing_worst_clearance_cm': worst,
    'reference': {'object': joinery.name, 'bounds_m': [round(v, 4) for v in (*jlo, *jhi)],
                  'front_face_point_m': [round(v, 4) for v in front], 'floor_m': round(FLOOR, 4)},
}

GLB = '/media/rhy/data/OpenAirShipsUE/Import/airship_xa38_cabinet_door_%d.glb' % int(WIDTH_CM)
bpy.ops.object.select_all(action='DESELECT')
door.select_set(True)
bpy.context.view_layer.objects.active = door
bpy.ops.export_scene.gltf(filepath=GLB, export_format='GLB', use_selection=True, export_apply=True,
                          export_lights=False, export_cameras=False, export_extras=False,
                          export_image_format='AUTO', export_yup=True)
spec['glb'] = GLB
spec['glb_bytes'] = os.path.getsize(GLB)

MASTER = ROOT + 'AirShip - xa38 cabinet door.blend'
if not os.environ.get('OAS_XA38_NOSAVE'):
    bpy.ops.wm.save_as_mainfile(filepath=MASTER)
spec['master'] = MASTER if not os.environ.get('OAS_XA38_NOSAVE') else None

# ---- a look at it -----------------------------------------------------------------------------
if not os.environ.get('OAS_XA38_NORENDER'):
    VIEWS = os.path.join(OUT, 'views')
    os.makedirs(VIEWS, exist_ok=True)
    cam_loc = front + n2 * 1.6 + side * (-W * 0.9) + Vector((0, 0, FLOOR + H * 1.1))
    cam_tgt = front + n2 * (T + PANEL) + Vector((0, 0, FLOOR + H * 0.5))
    cam = L.camera('xa38 - Cabinet Door Cam', cam_loc, cam_tgt, col, lens=35.0)
    scn.camera = cam
    scn.render.resolution_x, scn.render.resolution_y = 960, 540
    scn.render.engine = 'CYCLES'
    scn.cycles.device = 'CPU'
    scn.cycles.samples = 24
    scn.cycles.use_denoising = True
    png = os.path.join(VIEWS, 'xa38_cabinet_door_%dcm.png' % int(WIDTH_CM))
    scn.render.filepath = png
    bpy.ops.render.render(write_still=True)
    spec['render'] = png
    spec['render_bytes'] = os.path.getsize(png)

with open(os.path.join(OUT, 'cabinet_door_i38.json'), 'w') as fh:
    json.dump(spec, fh, indent=1)

print('XA38 DOOR width_cm=%s tris=%d ngons=%d mats=%d glb=%d bytes worst_swing_cm=%s' %
      (WIDTH_CM, spec['triangles'], spec['ngons'], len(me.materials), spec['glb_bytes'], worst))
print('XA38 hinge', [round(v, 4) for v in hinge_pt], 'front', [round(v, 4) for v in front])
print('XA38 arc', [(a['deg'], a['clearance_cm'], a['obstructed_by']) for a in arc])