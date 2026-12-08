"""Lower deck, bay 292.5 - the Library and Media room.

One of the eight wedge rooms on the lower deck. The bay is a clean trapezoid:
7.9 m wide at the door, 14.9 m at the window, 12.1 m deep, 3.06 m tall, with the
curved lower-deck glass filling the whole outer end. The room does double duty as
the ship's library and its cinema: the projection screen drops in front of the
glass so the valley view is what you lose when the film starts, not floor space.
"""
import bpy, importlib, json, math, random, sys
ROOT = '/media/rhy/data/OpenAirShipsBlender'
sys.path.insert(0, ROOT)
import interior_lib as L      # noqa: E402
import openplan_lib as O      # noqa: E402
importlib.reload(L); importlib.reload(O)
from mathutils import Vector  # noqa: E402

C       = 292.5                 # bay centre bearing
A0, A1  = 276.5, 308.5          # usable arc
R_IN    = 13.63                 # outer face of the circular core wall
R_OUT   = 25.82                 # floor edge at the glass
STRUCT  = -15.3934
FIN     = STRUCT + 0.020
CEIL    = -12.3344
rng     = random.Random(2915)

K = O.palette_colour()
P = L.P
# Poly Haven furniture faces 180 degrees from what these helpers imply, so they
# are swapped here: out() really does put the front toward the glass.
out, inn = L.yaw_center, L.yaw_out
REPORT = {'bay': C, 'placed': []}

root = L.zone('Lower Deck', 'Library and Media')
L.clear_collection(root)

def place(model, name, angle, r, z=None, yaw=None, scale=1.0, **kw):
    ob = L.place(model, name, P(angle, r, FIN if z is None else z),
                 yaw=out(angle) if yaw is None else yaw, scale=scale, col=root, **kw)
    REPORT['placed'].append(name)
    return ob

# --------------------------------------------------------------- materials

# --- Persian rugs built as geometry, so the pattern reads without relying on a
# --- texture: a dark border, a field, an inner guard stripe and a medallion.
def persian_rug(m, C, half_deg, r0, r1, z, field, border, guard, medallion):
    da = half_deg
    dr = (r1 - r0)
    m.sector(C - da, C + da, r0, r1, z, z + 0.018, border, step_deg=0.5)
    m.sector(C - da * 0.90, C + da * 0.90, r0 + dr * 0.075, r1 - dr * 0.075,
             z + 0.018, z + 0.0205, guard, step_deg=0.5)
    m.sector(C - da * 0.84, C + da * 0.84, r0 + dr * 0.105, r1 - dr * 0.105,
             z + 0.0205, z + 0.023, field, step_deg=0.5)
    m.sector(C - da * 0.34, C + da * 0.34, r0 + dr * 0.34, r1 - dr * 0.34,
             z + 0.023, z + 0.0255, medallion, step_deg=0.5)
    m.sector(C - da * 0.16, C + da * 0.16, r0 + dr * 0.44, r1 - dr * 0.44,
             z + 0.0255, z + 0.028, guard, step_deg=0.5)

def mat():
    M = {}
    M['floor']   = L.tex_mat('LD - White Marble Tile', 'marble_01', scale=1.15,
                             saturation=0.28, value=1.22, rough_mult=0.32, coat=0.45)
    M['walnut']  = L.tex_mat('LD - Library Joinery (walnut)', 'black_walnut_veneer_01', scale=1.1,
                             saturation=1.15, value=0.42, rough_mult=0.55, coat=0.25)
    M['cherry']  = L.tex_mat('LD - Library Back Panel (cherry)', 'lacquered_cherry_wood', scale=1.2,
                             saturation=1.1, value=0.55, rough_mult=0.5, coat=0.3)
    M['plaster'] = L.tex_mat('LD - Warm Lime Plaster', 'plastered_wall_04', scale=3.0,
                             desaturate=True, value=1.0, tint=(0.80, 0.76, 0.69, 1), rough_mult=1.1)
    M['brass']   = L.solid_mat('LD - Aged Brass', (0.71, 0.56, 0.33, 1), roughness=0.34, metallic=1.0)
    M['black']   = L.solid_mat('LD - Matte Black', (0.045, 0.045, 0.05, 1), roughness=0.62)
    M['screen']  = L.solid_mat('LD - Projection Screen', (0.88, 0.88, 0.86, 1), roughness=0.85)
    M['felt']    = L.tex_mat('LD - Acoustic Felt (ink)', 'wool_boucle', scale=0.7, desaturate=True,
                             value=1.0, tint=(0.11, 0.14, 0.22, 1), rough_mult=1.3, sheen=0.1)
    M['rug']     = L.tex_mat('LD - Persian Rug (library crimson)', 'floral_jacquard', scale=1.5,
                             saturation=1.9, value=0.58, tint=(0.70, 0.22, 0.18, 1),
                             rough_mult=1.35, sheen=0.12, normal_strength=0.6)
    M['leather'] = L.tex_mat('LD - Cognac Leather', 'brown_leather', scale=0.8, saturation=1.05,
                             value=0.92, rough_mult=0.9, coat=0.15)
    M['rug_field']     = L.solid_mat('LD - Rug Field (madder)',    (0.40,0.065,0.055,1), roughness=0.92)
    M['rug_border']    = L.solid_mat('LD - Rug Border (midnight)', (0.055,0.075,0.16,1), roughness=0.92)
    M['rug_guard']     = L.solid_mat('LD - Rug Guard (ivory)',     (0.80,0.72,0.56,1),   roughness=0.90)
    M['rug_medallion'] = L.solid_mat('LD - Rug Medallion (saffron)',(0.72,0.50,0.14,1),  roughness=0.90)
    return M
M = mat()

BOOK_COLS = [(0.42,0.11,0.10),(0.14,0.22,0.36),(0.20,0.31,0.21),(0.55,0.40,0.16),
             (0.33,0.17,0.31),(0.68,0.62,0.50),(0.11,0.13,0.15),(0.50,0.26,0.13),
             (0.17,0.35,0.36),(0.60,0.50,0.32)]
BOOK_MATS = [L.solid_mat('LD - Book %02d' % i, (*c, 1), roughness=0.72) for i, c in enumerate(BOOK_COLS)]

# --------------------------------------------------------------- shell
DOOR_HALF = 3.6
def wall_run(m, r0, r1, z0, z1, mat, a0=A0, a1=A1, step=0.5):
    for s0, s1 in ((a0, min(a1, C - DOOR_HALF)), (max(a0, C + DOOR_HALF), a1)):
        if s1 - s0 > 0.2:
            m.sector(s0, s1, r0, r1, z0, z1, mat, step_deg=step)

m = L.Mesh('Lower Deck - Library Floor')
m.sector(A0, A1, R_IN, R_OUT, FIN - 0.020, FIN, M['floor'], step_deg=0.5)
wall_run(m, R_IN, R_IN + 0.02, FIN, FIN + 0.11, M['walnut'])                      # skirting
m.build(root, uv_scale=1.4)

# acoustic felt band high on the inner wall, and a light cove
m = L.Mesh('Lower Deck - Library Wall Treatment')
wall_run(m, R_IN, R_IN + 0.030, FIN + 0.11, CEIL - 0.36, M['plaster'])
wall_run(m, R_IN, R_IN + 0.22, CEIL - 0.36, CEIL - 0.28, M['walnut'])
m.build(root, uv_scale=1.2)

# --------------------------------------------------------------- bookcases
def bookcase(name, bearing, r0, r1, facing, height=2.45, depth=0.46, shelves=6):
    mm = L.Mesh(name)
    yaw = math.radians(bearing)
    rmid = (r0 + r1) / 2.0
    span = r1 - r0
    base = P(bearing, rmid, FIN)
    mm.box((span, depth, 0.10), (base.x, base.y, FIN + 0.053), M['walnut'], yaw=yaw)
    # carcass back and sides
    back_off = facing * (depth / 2 - 0.02)
    bx = base.x - math.sin(yaw) * back_off
    by = base.y + math.cos(yaw) * back_off
    mm.box((span, 0.04, height), (bx, by, FIN + height / 2), M['cherry'], yaw=yaw)
    for k in range(shelves + 1):
        z = FIN + 0.10 + (height - 0.16) * k / shelves
        mm.box((span - 0.04, depth - 0.06, 0.035), (base.x, base.y, z), M['walnut'], yaw=yaw)
    for k in range(7):
        rr = r0 + span * k / 6.0
        p = P(bearing, rr, FIN)
        mm.box((0.045, depth, height), (p.x, p.y, FIN + height / 2), M['walnut'], yaw=yaw)
    mm.box((span, 0.06, 0.13), (base.x, base.y, FIN + height + 0.06), M['walnut'], yaw=yaw)
    # books: rows of coloured slabs on every shelf
    for k in range(shelves):
        z = FIN + 0.10 + (height - 0.16) * k / shelves
        rr = r0 + 0.10
        while rr < r1 - 0.12:
            n = rng.randint(4, 11)
            run = 0.0
            for _ in range(n):
                w = rng.uniform(0.028, 0.055)
                if rr + run + w > r1 - 0.12: break
                hgt = rng.uniform(0.21, 0.31)
                lean = rng.uniform(-0.05, 0.05)
                p = P(bearing, rr + run + w / 2, FIN)
                off = facing * (depth / 2 - 0.16)
                px = p.x - math.sin(yaw) * off
                py = p.y + math.cos(yaw) * off
                mm.box((w, 0.20, hgt), (px, py, z + 0.018 + hgt / 2),
                       rng.choice(BOOK_MATS), yaw=yaw, pitch=lean)
                run += w
            rr += run + rng.uniform(0.06, 0.30)
    return mm.build(root, uv_scale=0.9)

bookcase('Lower Deck - Library Bookcase West', 279.6, 15.1, 22.8, -1)
bookcase('Lower Deck - Library Bookcase East', 305.4, 15.1, 22.8, +1)

# --------------------------------------------------------------- seating tier
PL = FIN

m = L.Mesh('Lower Deck - Library Rug')
persian_rug(m, C, 8.4, 17.8, 22.4, PL, M['rug_field'], M['rug_border'],
            M['rug_guard'], M['rug_medallion'])
m.build(root, uv_scale=0.9)

place('sofa_03', 'Library - Main Sofa', C, 19.20, PL, yaw=out(C))
place('sofa_02', 'Library - Side Sofa', C - 8.2, 19.9, PL, yaw=out(C - 8.2) + 0.80)
place('mid_century_lounge_chair', 'Library - Lounge Chair', C + 8.2, 19.9, PL, yaw=out(C + 8.2) - 0.80)
place('modern_coffee_table_01', 'Library - Coffee Table', C - 4.6, 21.4, PL)
place('Ottoman_01', 'Library - Footstool', 289.8, 19.7, PL)
place('modern_arm_chair_01', 'Library - Arm Chair', C + 12.5, 21.6, PL, yaw=out(C + 12.5) - 0.55)
place('throw_pillows_01', 'Library - Pillows', C, 19.20, PL + 0.42)
place('decorative_book_set_01', 'Library - Table Books', C - 4.6, 21.4, PL + 0.40)
place('gaming_console', 'Library - Console', 296.2, 23.9, PL + 0.47)
place('gamepad', 'Library - Gamepad', C - 3.8, 21.4, PL + 0.40)
place('tea_set_01', 'Library - Tea Set', C - 5.4, 21.4, PL + 0.40)

# --------------------------------------------------------------- reading nooks
# chess nook: the board between two chairs that face each other
CHESS_A, CHESS_R = 305.0, 23.9
def face_point(from_deg, from_r, to_deg, to_r, z=FIN):
    a = P(from_deg, from_r, z); b = P(to_deg, to_r, z)
    return math.atan2(a.y - b.y, a.x - b.x)      # assets front the opposite way
place('ArmChair_01', 'Library - Chess Chair West', 302.5, CHESS_R,
      yaw=face_point(302.5, CHESS_R, CHESS_A, CHESS_R))
place('GreenChair_01', 'Library - Chess Chair East', 307.5, CHESS_R,
      yaw=face_point(307.5, CHESS_R, CHESS_A, CHESS_R))
place('side_table_01', 'Library - Reading Table West', 278.6, 23.6)
place('brass_vase_01', 'Library - Reading Vase West', 278.6, 23.6, FIN + 0.58)
place('side_table_tall_01', 'Library - Chess Table', CHESS_A, CHESS_R)
place('chess_set', 'Library - Chess Set', CHESS_A, CHESS_R, FIN + 0.78)
place('potted_plant_01', 'Library - Plant West', 277.4, 21.4)
place('pachira_aquatica_01', 'Library - Plant East', 307.8, 17.6)
place('calathea_orbifolia_01', 'Library - Calathea', 283.2, 16.6)
WEST_PANEL = (A0 + (C - DOOR_HALF)) / 2.0      # 282.7
EAST_PANEL = ((C + DOOR_HALF) + A1) / 2.0      # 302.3
place('vintage_grandfather_clock_01', 'Library - Clock', WEST_PANEL, 14.55,
      yaw=out(WEST_PANEL))
place('vintage_cabinet_01', 'Library - Armoire', EAST_PANEL, 14.75, yaw=out(EAST_PANEL))
place('marble_bust_01', 'Library - Bust', 277.2, 22.4, FIN + 0.0)
place('horse_statue_01', 'Library - Horse', 279.2, 20.9, FIN + 1.62)
place('antique_ceramic_vase_01', 'Library - Vase', 305.8, 19.4, FIN + 1.62)


# --------------------------------------------------------------- armoire contents
# Measure the armoire where it actually landed, then fill it: bound volumes on the
# upper shelves, folded charts and a globe stand below.
bpy.context.view_layer.update()
_arm = bpy.data.objects.get('Library - Armoire')
if _arm is not None:
    _pts = []
    _st = [_arm] + list(_arm.children)
    _seen = set()
    while _st:
        _c = _st.pop()
        if _c.name in _seen:
            continue
        _seen.add(_c.name)
        _st.extend(_c.children)
        if _c.type == 'MESH' and _c.data.vertices:
            _pts.extend(_c.matrix_world @ v.co for v in _c.data.vertices)
    if _pts:
        _zmin = min(p.z for p in _pts); _zmax = max(p.z for p in _pts)
        _rs = [math.hypot(p.x - 0.923723, p.y - 0.925320) for p in _pts]
        _bs = [math.degrees(math.atan2(p.y - 0.925320, p.x - 0.923723)) % 360 for p in _pts]
        _bmin, _bmax = min(_bs), max(_bs)
        _rmid = (min(_rs) + max(_rs)) / 2.0
        am = L.Mesh('Lower Deck - Library Armoire Contents')
        _yaw = math.radians(EAST_PANEL)
        _h = _zmax - _zmin
        for _lvl in range(3):
            _z = _zmin + _h * (0.30 + 0.21 * _lvl)
            _b = _bmin + 0.6
            while _b < _bmax - 0.6:
                _w = rng.uniform(0.030, 0.052)
                _bh = rng.uniform(0.20, 0.29)
                _pp = P(_b, _rmid - 0.02, FIN)
                am.box((_w, 0.20, _bh), (_pp.x, _pp.y, _z + _bh / 2), rng.choice(BOOK_MATS),
                       yaw=_yaw, pitch=rng.uniform(-0.04, 0.04))
                _b += math.degrees(_w / _rmid) + rng.uniform(0.02, 0.10)
        # rolled charts lying flat on the bottom shelf
        for _k in range(5):
            _b = _bmin + 0.9 + _k * ((_bmax - _bmin - 1.8) / 4.0)
            _pp = P(_b, _rmid - 0.02, FIN)
            am.cylinder(0.035, 0.46, (_pp.x, _pp.y, _zmin + _h * 0.16 + 0.04),
                        M['plaster'], segments=14,
                        axis=(math.cos(_yaw + math.pi / 2), math.sin(_yaw + math.pi / 2), 0))
        am.build(root, uv_scale=0.9, smooth_angle=35)
        REPORT['armoire'] = {'z': [round(_zmin, 2), round(_zmax, 2)],
                             'bearings': [round(_bmin, 2), round(_bmax, 2)]}

# --------------------------------------------------------------- cinema kit
# This is the ship's theater, so the giant television deliberately stands across
# the glass and blocks most of the view while it is up.
TV_HALF = 11.0
m = L.Mesh('Lower Deck - Library Giant Television')
m.sector(C - TV_HALF - 0.45, C + TV_HALF + 0.45, 24.28, 24.40, FIN + 0.62, FIN + 3.02,
         M['black'], step_deg=0.5)                                   # bezel / chassis
m.sector(C - TV_HALF, C + TV_HALF, 24.40, 24.46, FIN + 0.74, FIN + 2.90,
         M['screen'], step_deg=0.5)                                  # panel
m.sector(C - 6.0, C + 6.0, 23.60, 24.30, FIN + 0.003, FIN + 0.42, M['walnut'], step_deg=0.5)  # credenza
m.sector(C - 6.0, C + 6.0, 23.56, 24.34, FIN + 0.42, FIN + 0.46, M['walnut'], step_deg=0.5)
for s_ in (-1, 1):
    b = C + s_ * 8.4
    p = P(b, 24.20, FIN)
    m.box((0.26, 0.9, 0.16), (p.x, p.y, FIN + 0.08), M['black'], yaw=math.radians(b))
m.build(root, uv_scale=1.0, smooth_angle=35)

m = L.Mesh('Lower Deck - Library Soundbar')
m.sector(C - 5.6, C + 5.6, 23.62, 23.80, FIN + 0.47, FIN + 0.59, M['black'], step_deg=0.5)
m.build(root, uv_scale=1.0)

# --------------------------------------------------------------- lighting
L.light('Lower Deck - Library Ambient 1', 'AREA', P(C, 17.2, CEIL - 0.25), 220, root,
        color=(1.0, 0.86, 0.70), size=3.2)
L.light('Lower Deck - Library Ambient 2', 'AREA', P(C, 22.4, CEIL - 0.25), 150, root,
        color=(1.0, 0.88, 0.74), size=3.4)
for b, r in ((280.5, 18.4), (304.5, 18.4), (280.5, 21.6), (304.5, 21.6)):
    L.light('Lower Deck - Library Shelf Wash %.0f %.0f' % (b, r), 'AREA',
            P(b, r, CEIL - 0.30), 60, root, color=(1.0, 0.80, 0.60), size=1.1)
for b, r in ((281.4, 16.6), (281.4, 19.4), (281.4, 22.0),
             (303.6, 16.6), (303.6, 19.4), (303.6, 22.0)):
    L.light('Lower Deck - Library Shelf Lamp %.0f %.0f' % (b * 10, r * 10), 'AREA',
            P(b, r, FIN + 2.34), 22, root, color=(1.0, 0.83, 0.62), size=0.8)
L.light('Lower Deck - Library Reading West', 'POINT', P(281.6, 24.2, FIN + 1.25), 30, root,
        color=(1.0, 0.78, 0.56), size=0.22)
L.light('Lower Deck - Library Reading East', 'POINT', P(303.4, 24.2, FIN + 1.25), 30, root,
        color=(1.0, 0.78, 0.56), size=0.22)


# --------------------------------------------------------------- settle on the floor
# Poly Haven assets are placed at their own origin, which is not always their base,
# so anything that ended up below the finished floor is lifted back onto it.
bpy.context.view_layer.update()
REPORT['lifted'] = []
for _name in list(REPORT['placed']):
    _o = bpy.data.objects.get(_name)
    if _o is None or _o.parent is not None:
        continue
    _pts = []
    _st = [_o] + list(_o.children); _seen = set()
    while _st:
        _c = _st.pop()
        if _c.name in _seen:
            continue
        _seen.add(_c.name); _st.extend(_c.children)
        if _c.type == 'MESH' and _c.data.vertices:
            _pts.extend(_c.matrix_world @ v.co for v in _c.data.vertices)
    if not _pts:
        continue
    _base = min(p.z for p in _pts)
    if _base < FIN - 0.02:
        _o.location.z += (FIN + 0.002) - _base
        REPORT['lifted'].append({'obj': _name, 'raised': round((FIN + 0.002) - _base, 3)})
bpy.context.view_layer.update()

with open(ROOT + '/recovery_review/lower_library.json', 'w') as f:
    json.dump(REPORT, f, indent=1)
print('LIBRARY OK', len(REPORT['placed']))
