"""xa16 verify + renders for the two issue-16 bars, headless on the built master.

Loads "AirShip - xa16 bar.blend", checks the new bar objects against the issue
(both bars present, old September bar furniture gone, old counter cut out,
stools on the floor / runner), then renders two views of each bar with Cycles
on CPU and reports mean luminance so a black render is caught.

Usage:
    flatpak run org.blender.Blender -b "<built.blend>" --python render_bars_xa16.py
"""
import bpy, json, math, os, sys
from mathutils import Vector
ROOT = '/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L

BLEND = ROOT + 'AirShip - xa16 bar.blend'
OUT = ROOT + 'recovery_review/bars_xa16'
os.makedirs(OUT, exist_ok=True)
R = json.load(open(ROOT + 'recovery_review/bars_xa16.json'))
C = L.C
MF = -12.209            # main floor finished floor
LD = -15.3934 + 0.020   # lower deck finished floor
CHECKS = {}

def bounds(o):
    mw = o.matrix_world
    pts = [mw @ Vector(c) for c in o.bound_box]
    return (round(min(p.x for p in pts), 2), round(max(p.x for p in pts), 2),
            round(min(p.y for p in pts), 2), round(max(p.y for p in pts), 2),
            round(min(p.z for p in pts), 2), round(max(p.z for p in pts), 2))

# ---- what must exist --------------------------------------------------------
NEW_MAIN = ['Bar - Floating Counter', 'Bar - Counter LED', 'Bar - Wrapped Shelving',
            'Bar - Brass Foot Rail', 'Bar - Persian Runner', 'Bar - Stools']
NEW_LOWER = ['Lower Bar - Floating Counter', 'Lower Bar - Counter LED', 'Lower Bar - Wrapped Shelving',
             'Lower Bar - Brass Foot Rail', 'Lower Bar - Persian Runner', 'Lower Bar - Stools']
GONE = ['Bar - Bottles', 'Bar - Glasses', 'Bar - Stool 1', 'Bar - Stool 2', 'Bar - Stool 3',
        'Bar - Sofa', 'Bar - Green Chair', 'Bar - Ottoman', 'Bar - Coffee Table']

for nm in NEW_MAIN + NEW_LOWER:
    o = bpy.data.objects.get(nm)
    CHECKS[nm] = bounds(o) if o else 'MISSING'
CHECKS['old_gone'] = {nm: nm not in bpy.data.objects for nm in GONE}
CHECKS['old_gone_children'] = sum(1 for o in bpy.data.objects if o.name.startswith(tuple(GONE)) and '|' in o.name)

# stools on a floor, and the lower stools on the runner
dg = bpy.context.evaluated_depsgraph_get()
stool_pts = []
for nm, zc in (('Bar - Stools', MF), ('Lower Bar - Stools', LD)):
    o = bpy.data.objects.get(nm)
    if not o:
        continue
    seats = [v.co for v in o.data.vertices if abs(v.co.z - (zc + 0.70)) < 0.05]
    bad = []
    for s in seats[:40]:
        hit, loc, n, i, ob, mw = bpy.context.scene.ray_cast(
            dg, Vector((s.x, s.y, zc + 0.40)), Vector((0, 0, -1)), distance=1.5)
        if not hit:
            bad.append(('no floor', round(s.x, 2), round(s.y, 2)))
    stool_pts.append((nm, len(seats), bad))
CHECKS['stools'] = stool_pts

# old counter cut: no zone-mesh faces left near the old 247.5 deg spot
zm = bpy.data.objects.get('Bar Lounge')
if zm:
    OLD = L.P(247.5, 27.1, MF)
    mw = zm.matrix_world
    near = sum(1 for f in zm.data.polygons
               if Vector(((mw @ f.center).x - OLD[0], (mw @ f.center).y - OLD[1], 0)).length < 2.6
               and MF - 0.05 < (mw @ f.center).z < MF + 1.60)
    CHECKS['old_counter_faces_left'] = near
    CHECKS['old_faces_in_new_footprint'] = sum(
        1 for f in zm.data.polygons
        if MF - 0.05 < (mw @ f.center).z < MF + 1.60
        and 252.0 <= math.degrees(math.atan2((mw @ f.center).y - C.y,
                                             (mw @ f.center).x - C.x)) % 360 <= 274.0
        and 20.0 <= math.hypot((mw @ f.center).x - C.x, (mw @ f.center).y - C.y) <= 29.0)
else:
    CHECKS['old_counter_faces_left'] = 'no Bar Lounge mesh'

# shelf stock present
CHECKS['shelf_items'] = {p: sum(1 for o in bpy.data.objects
                                if o.name.startswith(p + 'Shelf Bottles') or o.name.startswith(p + 'Shelf Glass'))
                         for p in ('Bar - ', 'Lower Bar - ')}

# ---- renders ----------------------------------------------------------------
scn = bpy.context.scene
scn.render.engine = 'CYCLES'
scn.cycles.device = 'CPU'
try:
    bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
except Exception:
    pass
scn.cycles.samples = 32
scn.cycles.use_denoising = True
scn.render.resolution_x = 960
scn.render.resolution_y = 540
scn.render.resolution_percentage = 100
scn.render.image_settings.file_format = 'PNG'

main_nose = R['main']['nose_r']
main_win = R['main']['window_end_r']
low_nose = R['lower']['nose_r']
col = L.collection('Audit Views')
SHOTS = [
    ('main_bar_wide', L.P(258.0, main_nose - 5.5, MF + 1.62), L.P(269.0, main_nose + 0.3, MF + 1.02), 24.0),
    ('main_bar_flank', L.P(252.0, main_win - 2.5, MF + 1.55), L.P(268.0, main_nose + 0.2, MF + 0.95), 21.0),
    ('lower_bar_wide', L.P(125.0, low_nose + 4.5, LD + 1.62), L.P(134.5, low_nose + 0.3, LD + 1.00), 24.0),
    ('lower_bar_nose', L.P(142.0, low_nose + 3.5, LD + 1.55), L.P(134.0, low_nose + 0.2, LD + 0.95), 21.0),
]
lum = {}
for name, eye, tgt, lens in SHOTS:
    cam = L.camera('xa16 Cam - ' + name, Vector(eye), Vector(tgt), col, lens=lens)
    scn.camera = cam
    path = os.path.join(OUT, name + '.png')
    scn.render.filepath = path
    print('render:', name, '->', path, flush=True)
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path, check_existing=False)
    px = img.pixels[:]
    lum[name] = round(sum(px[0::4]) * 255 / (len(px) // 4), 1)
    bpy.data.images.remove(img)
    print('  done', name, 'luminance', lum[name], flush=True)

with open(os.path.join(OUT, 'verify_xa16.json'), 'w') as f:
    json.dump({'checks': CHECKS, 'luminance': lum}, f, indent=1)
print('VERIFY+RENDER OK', json.dumps(CHECKS))
print('LUMINANCE', json.dumps(lum))