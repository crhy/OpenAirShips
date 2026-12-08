"""Lower deck blockout - the seven remaining wedge rooms.

Bay assignment follows the hand-drawn Lower Floor plan, anchored so the lower
kitchen sits directly beneath the main-floor kitchen at 157.5 and the ring runs
clockwise from there. Each bay is a trapezoid 7.9 m wide at the door, 14.9 m at
the glass, 12.1 m deep, 3.06 m tall.
"""
import bpy, importlib, json, math, random, sys
ROOT = '/media/rhy/data/OpenAirShipsBlender'
sys.path.insert(0, ROOT)
import interior_lib as L      # noqa: E402
import openplan_lib as O      # noqa: E402
importlib.reload(L); importlib.reload(O)

R_IN, R_OUT = 13.63, 25.82
STRUCT = -15.3934
FIN = STRUCT + 0.020
CEIL = -12.3344
HALF = 15.5                      # usable half-arc either side of the bay centre
P = L.P
# Poly Haven furniture faces 180 degrees from what these helpers imply, so they
# are swapped here: out() really does put the front toward the glass.
out, inn = L.yaw_center, L.yaw_out
rng = random.Random(70707)
REPORT = {}

def M():
    d = {}
    d['marble_fl']= L.tex_mat('LD - White Marble Tile', 'marble_01', scale=1.15,
                              saturation=0.28, value=1.22, rough_mult=0.32, coat=0.45)
    d['oak']      = d['marble_fl']
    d['parquet']  = L.tex_mat('LD - White Marble Tile', 'marble_01', scale=1.15,
                              saturation=0.28, value=1.22, rough_mult=0.32, coat=0.45)
    d['stonefl']  = L.tex_mat('LD - White Marble Tile', 'marble_01', scale=1.15,
                              saturation=0.28, value=1.22, rough_mult=0.32, coat=0.45)
    d['mosaic']   = L.tex_mat('LD - White Marble Tile', 'marble_01', scale=1.15,
                              saturation=0.28, value=1.22, rough_mult=0.32, coat=0.45)
    d['marble']   = L.tex_mat('LD - Pale Marble', 'marble_01', scale=3.2, saturation=0.5, value=1.1,
                              rough_mult=0.3, coat=0.35)
    d['walnut']   = L.tex_mat('LD - Library Joinery (walnut)', 'black_walnut_veneer_01', scale=1.1,
                              saturation=1.15, value=0.42, rough_mult=0.55, coat=0.25)
    d['cherry']   = L.tex_mat('LD - Library Back Panel (cherry)', 'lacquered_cherry_wood', scale=1.2,
                              saturation=1.1, value=0.55, rough_mult=0.5, coat=0.3)
    d['plaster']  = L.tex_mat('LD - Warm Lime Plaster', 'plastered_wall_04', scale=3.0,
                              desaturate=True, value=1.0, tint=(0.80, 0.76, 0.69, 1), rough_mult=1.1)
    d['linen']    = L.tex_mat('LD - Oatmeal Linen', 'wool_boucle', scale=0.7, desaturate=True,
                              value=1.0, tint=(0.78, 0.73, 0.63, 1), rough_mult=1.2, sheen=0.25)
    d['rug_red']  = L.tex_mat('LD - Persian Rug (madder red)', 'floral_jacquard', scale=1.5,
                              saturation=1.9, value=0.62, tint=(0.78, 0.26, 0.20, 1),
                              rough_mult=1.35, sheen=0.12, normal_strength=0.6)
    d['rug_blue'] = L.tex_mat('LD - Persian Rug (indigo medallion)', 'floral_jacquard', scale=1.5,
                              saturation=1.8, value=0.60, tint=(0.24, 0.32, 0.62, 1),
                              rough_mult=1.35, sheen=0.12, normal_strength=0.6)
    d['rug_green']= L.tex_mat('LD - Persian Rug (heriz rust)', 'floral_jacquard', scale=1.5,
                              saturation=1.85, value=0.66, tint=(0.72, 0.40, 0.22, 1),
                              rough_mult=1.35, sheen=0.12, normal_strength=0.6)
    d['velvet']   = L.tex_mat('LD - Velvet (moss)', 'velour_velvet', scale=0.6, desaturate=True,
                              value=1.0, tint=(0.18, 0.30, 0.20, 1), sheen=0.4)
    d['steel']    = L.solid_mat('LD - Brushed Stainless', (0.74, 0.75, 0.77, 1), roughness=0.26, metallic=1.0)
    d['chrome']   = L.solid_mat('LD - Polished Chrome', (0.92, 0.93, 0.95, 1), roughness=0.07, metallic=1.0)
    d['brass']    = L.solid_mat('LD - Aged Brass', (0.71, 0.56, 0.33, 1), roughness=0.34, metallic=1.0)
    d['white']    = L.solid_mat('LD - Sanitary White', (0.92, 0.92, 0.90, 1), roughness=0.16, coat=0.5)
    d['black']    = L.solid_mat('LD - Matte Black', (0.045, 0.045, 0.05, 1), roughness=0.62)
    d['glass']    = L.solid_mat('LD - Shower Glass', (0.86, 0.90, 0.90, 1), roughness=0.03, coat=1.0)
    d['glass'].use_nodes = True
    for n in d['glass'].node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            n.inputs['Alpha'].default_value = 0.14
    d['glass'].blend_method = 'BLEND'
    d['mirror']   = L.solid_mat('LD - Mirror Glass', (0.95, 0.96, 0.97, 1), roughness=0.02, metallic=1.0)
    d['screen']   = L.solid_mat('LD - Screen (off)', (0.03, 0.03, 0.035, 1), roughness=0.28)
    d['water']    = L.solid_mat('LD - Jacuzzi Water', (0.035, 0.26, 0.34, 1), roughness=0.09,
                                coat=0.18, emission=(0.04, 0.24, 0.32, 1), strength=0.22)
    d['tub_liner']= L.solid_mat('LD - Jacuzzi Liner', (0.09, 0.33, 0.42, 1), roughness=0.16, coat=0.4)
    d['towel']    = L.solid_mat('LD - Towel', (0.90, 0.88, 0.83, 1), roughness=0.85)
    d['rug_field_red']   = L.solid_mat('LD - Rug Field (madder)',   (0.40,0.065,0.055,1), roughness=0.92)
    d['rug_field_blue']  = L.solid_mat('LD - Rug Field (indigo)',   (0.07,0.10,0.26,1),  roughness=0.92)
    d['rug_field_rust']  = L.solid_mat('LD - Rug Field (heriz)',    (0.50,0.19,0.075,1), roughness=0.92)
    d['rug_border']      = L.solid_mat('LD - Rug Border (midnight)',(0.055,0.075,0.16,1),roughness=0.92)
    d['rug_border_red']  = L.solid_mat('LD - Rug Border (oxblood)', (0.26,0.045,0.05,1), roughness=0.92)
    d['rug_guard']       = L.solid_mat('LD - Rug Guard (ivory)',    (0.80,0.72,0.56,1),  roughness=0.90)
    d['rug_medallion']   = L.solid_mat('LD - Rug Medallion (saffron)',(0.72,0.50,0.14,1),roughness=0.90)
    return d
MAT = M()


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


def lathe(m, profile, centre, mat, segments=64, smooth=True):
    """Revolve a closed (r, z) profile about the vertical axis at `centre`."""
    import bmesh as _bm
    cx, cy, cz = centre
    verts = []
    n = len(profile)
    for i in range(segments):
        a = 2 * math.pi * i / segments
        ca, sa = math.cos(a), math.sin(a)
        for r, z in profile:
            verts.append((cx + r * ca, cy + r * sa, cz + z))
    faces = []
    for i in range(segments):
        j = (i + 1) % segments
        for k in range(n):
            l = (k + 1) % n
            faces.append([i * n + k, j * n + k, j * n + l, i * n + l])
    before = m._begin()
    bmv = [m.bm.verts.new(v) for v in verts]
    for f in faces:
        try:
            m.bm.faces.new([bmv[i] for i in f])
        except ValueError:
            pass
    return m._finish(before, mat)


def jacuzzi(m, C, r_centre, z0, mats):
    """A jacuzzi hot tub: clad cabinet, moulded seat ledge, water, jets."""
    p = P(C, r_centre, z0)
    ctr = (p.x, p.y, z0)
    PROF = [(0.00, 0.00), (1.30, 0.00), (1.36, 0.09), (1.38, 0.84), (1.44, 0.90),
            (1.44, 0.99), (1.15, 0.99), (1.13, 0.62), (0.84, 0.55), (0.82, 0.30),
            (0.74, 0.17), (0.00, 0.15)]
    lathe(m, PROF, ctr, mats['shell'])
    # a tinted liner inside, so the water reads deep instead of milky
    m.cylinder(1.115, 0.66, (p.x, p.y, z0 + 0.50), mats['liner'], segments=64)
    # clad skirt so the outside reads as stone rather than acrylic
    m.cylinder(1.395, 0.80, (p.x, p.y, z0 + 0.44), mats['clad'], segments=64)
    # water sitting just under the rim
    m.cylinder(1.122, 0.012, (p.x, p.y, z0 + 0.865), mats['water'], segments=64)
    # jets around the inner wall, two rings
    for ring_z, count, rad in ((0.42, 10, 0.80), (0.70, 12, 1.11)):
        for k in range(count):
            a = 2 * math.pi * k / count + 0.12
            jx = p.x + rad * math.cos(a)
            jy = p.y + rad * math.sin(a)
            m.cylinder(0.042, 0.05, (jx, jy, z0 + ring_z), mats['chrome'], segments=12,
                       axis=(math.cos(a), math.sin(a), 0))
    # headrests on the rim and a control pad
    for da in (-26.0, 26.0):
        a = math.radians(C + da)
        hx = p.x + 1.22 * math.cos(a - math.pi / 2) * 0
        hr = 1.20
        hx = p.x + hr * math.cos(math.radians(C) + math.radians(da) * 2.2)
        hy = p.y + hr * math.sin(math.radians(C) + math.radians(da) * 2.2)
        m.box((0.34, 0.18, 0.07), (hx, hy, z0 + 1.02), mats['head'],
              yaw=math.radians(C + da), bevel=0.025)
    cp = P(C - 9.0, r_centre + 1.28, z0)
    m.box((0.22, 0.14, 0.02), (cp.x, cp.y, z0 + 1.00), mats['chrome'], yaw=math.radians(C))
    # step up
    sp = P(C, r_centre - 1.62, z0)
    m.box((0.70, 1.30, 0.20), (sp.x, sp.y, z0 + 0.10), mats['clad'],
          yaw=math.radians(C), bevel=0.02)
    sp2 = P(C, r_centre - 1.30, z0)
    m.box((0.36, 1.30, 0.40), (sp2.x, sp2.y, z0 + 0.20), mats['clad'],
          yaw=math.radians(C), bevel=0.02)


def rbox(m, b, r, zc, size, mat, **kw):
    """Box with local X radial. size = (radial, tangential, height); zc = centre height."""
    p = P(b, r, FIN)
    m.box(size, (p.x, p.y, zc), mat, yaw=math.radians(b), **kw)

def room(name):
    col = L.zone('Lower Deck', name)
    L.clear_collection(col)
    return col

DOOR_HALF = 3.6          # clear half-arc on the bay centreline for the doorway

def arcs(C, half=None):
    """The two wall arcs either side of the doorway, so the door is never sealed."""
    h = HALF if half is None else half
    return [(C - h, C - DOOR_HALF), (C + DOOR_HALF, C + h)]

def wall_run(m, C, r0, r1, z0, z1, mat, a0=None, a1=None, step=0.5):
    """Draw an inner-wall run, automatically split around the doorway."""
    lo = C - HALF if a0 is None else a0
    hi = C + HALF if a1 is None else a1
    for s0, s1 in ((lo, min(hi, C - DOOR_HALF)), (max(lo, C + DOOR_HALF), hi)):
        if s1 - s0 > 0.2:
            m.sector(s0, s1, r0, r1, z0, z1, mat, step_deg=step)

def shell(col, name, C, floor_mat):
    m = L.Mesh('Lower Deck - %s Floor' % name)
    m.sector(C - HALF, C + HALF, R_IN, R_OUT, FIN - 0.020, FIN, floor_mat, step_deg=0.5)
    wall_run(m, C, R_IN, R_IN + 0.022, FIN, FIN + 0.11, MAT['walnut'])
    wall_run(m, C, R_IN, R_IN + 0.030, FIN + 0.11, CEIL - 0.34, MAT['plaster'])
    m.build(col, uv_scale=1.0)

def lights(col, name, C, warm=(1.0, 0.86, 0.70)):
    L.light('LD %s Ambient A' % name, 'AREA', P(C, 16.6, CEIL - 0.25), 190, col, color=warm, size=3.0)
    L.light('LD %s Ambient B' % name, 'AREA', P(C, 22.0, CEIL - 0.25), 130, col, color=warm, size=3.2)
    for b in (C - 10.5, C + 10.5):
        L.light('LD %s Wash %.0f' % (name, b * 10), 'AREA', P(b, 19.0, CEIL - 0.30), 55, col,
                color=warm, size=1.3)

def put(col, model, name, b, r, z=None, yaw=None, **kw):
    return L.place(model, name, P(b, r, FIN if z is None else z),
                   yaw=out(b) if yaw is None else yaw, col=col, **kw)

# ------------------------------------------------------------------ BATHROOM
def bathroom(C, tag):
    n = 'Bathroom %s' % tag
    col = room(n); shell(col, n, C, MAT['mosaic']); lights(col, n, C, warm=(1.0, 0.92, 0.84))
    m = L.Mesh('Lower Deck - %s Fittings' % n)
    # jacuzzi hot tub, centred in the room and out toward the glass
    jacuzzi(m, C, 22.8, FIN, {'shell': MAT['white'], 'clad': MAT['marble'],
                              'water': MAT['water'], 'chrome': MAT['chrome'],
                              'head': MAT['towel'], 'liner': MAT['tub_liner']})
    # double vanity against the inner wall
    m.sector(C - 12.5, C - 4.0, 13.70, 14.50, FIN + 0.12, FIN + 0.86, MAT['walnut'], step_deg=0.5)
    m.sector(C - 12.5, C - 4.0, 13.73, 14.54, FIN + 0.86, FIN + 0.92, MAT['marble'], step_deg=0.5)
    for b in (C - 10.4, C - 6.1):
        bp = P(b, 14.12, FIN)
        m.cylinder(0.26, 0.14, (bp.x, bp.y, FIN + 0.90), MAT['white'], segments=28)
        rbox(m, b, 13.86, FIN + 1.06, (0.05, 0.05, 0.26), MAT['chrome'])
        rbox(m, b, 13.98, FIN + 1.18, (0.20, 0.04, 0.04), MAT['chrome'])
    m.sector(C - 12.5, C - 4.0, 13.70, 13.74, FIN + 1.20, FIN + 2.30, MAT['mirror'], step_deg=0.5)
    # walk-in shower
    m.sector(C + 4.5, C + 13.0, 13.70, 15.30, FIN, FIN + 0.05, MAT['marble'], step_deg=0.5)
    m.sector(C + 4.5, C + 13.0, 15.30, 15.34, FIN, FIN + 2.35, MAT['glass'], step_deg=0.5)
    rbox(m, C + 4.5, 14.52, FIN + 1.18, (1.55, 0.04, 2.35), MAT['glass'])
    rbox(m, C + 8.0, 13.86, FIN + 2.18, (0.16, 0.32, 0.05), MAT['chrome'])
    rbox(m, C + 8.0, 14.30, FIN + 2.28, (0.36, 0.36, 0.04), MAT['chrome'])
    # wc and towels
    rbox(m, C + 14.0, 14.10, FIN + 0.21, (0.62, 0.40, 0.42), MAT['white'], bevel=0.04)
    rbox(m, C + 14.0, 13.86, FIN + 0.62, (0.18, 0.40, 0.42), MAT['white'], bevel=0.03)
    for i, b in enumerate((C - 15.0, C - 14.0)):
        rbox(m, b, 13.88, FIN + 1.28, (0.05, 0.05, 0.62), MAT['brass'])
        rbox(m, b, 14.04, FIN + 1.05, (0.30, 0.34, 0.46), MAT['towel'], bevel=0.02)
    m.build(col, uv_scale=1.0, smooth_angle=38)
    put(col, 'Ottoman_01', '%s - Stool' % n, C - 10.5, 20.2)
    put(col, 'potted_plant_02', '%s - Plant' % n, C + 13.4, 23.4)
    put(col, 'calathea_orbifolia_01', '%s - Calathea' % n, C - 13.8, 23.2)
    put(col, 'ceramic_vase_02', '%s - Vase' % n, C - 8.2, 14.2, FIN + 0.92)
    REPORT[n] = C

# ------------------------------------------------------------------- BEDROOM
def bedroom(C, tag, rugmat, accent):
    n = 'Bedroom %s' % tag
    col = room(n); shell(col, n, C, MAT['oak']); lights(col, n, C)
    B = C - 6.2                 # bed sits off the doorway line, leaving a walk-in aisle
    m = L.Mesh('Lower Deck - %s Joinery' % n)
    persian_rug(m, B, 5.2, 16.0, 19.8, FIN, rugmat, MAT['rug_border'],
                MAT['rug_guard'], MAT['rug_medallion'])
    # king bed, head toward the core, facing the glass
    rbox(m, B, 17.55, FIN + 0.22, (2.12, 2.05, 0.40), MAT['walnut'], bevel=0.03)
    rbox(m, B, 17.55, FIN + 0.60, (2.02, 1.95, 0.36), MAT['linen'], bevel=0.06)
    rbox(m, B, 16.45, FIN + 0.78, (0.12, 2.05, 1.12), accent, bevel=0.04)            # headboard
    for s in (-1, 1):
        rbox(m, B + s * 2.0, 17.05, FIN + 0.84, (0.62, 0.42, 0.14), MAT['towel'], bevel=0.05)
    rbox(m, B, 18.40, FIN + 0.80, (0.55, 1.95, 0.06), accent, bevel=0.03)            # throw
    # wardrobe run on the inner wall
    m.sector(C - 14.5, C - 6.0, 13.70, 14.42, FIN, FIN + 2.32, MAT['walnut'], step_deg=0.5)
    for k in range(6):
        b = C - 14.1 + k * 1.35
        rbox(m, b, 13.73, FIN + 1.16, (0.03, 0.05, 1.10), MAT['brass'])
    # dresser and long mirror
    m.sector(C + 6.0, C + 12.0, 13.70, 14.32, FIN, FIN + 0.82, MAT['cherry'], step_deg=0.5)
    m.sector(C + 6.0, C + 12.0, 13.70, 13.74, FIN + 1.05, FIN + 2.20, MAT['mirror'], step_deg=0.5)
    m.build(col, uv_scale=1.0, smooth_angle=38)
    for s, lab in ((-1, 'L'), (1, 'R')):
        put(col, 'ClassicNightstand_01', '%s - Nightstand %s' % (n, lab), B + s * 4.6, 16.6,
            yaw=inn(B + s * 4.6))
        put(col, 'brass_vase_02', '%s - Lamp %s' % (n, lab), B + s * 4.6, 16.6, FIN + 0.58)
    put(col, 'modern_arm_chair_01', '%s - Chair' % n, C + 8.0, 22.2, yaw=out(C + 8.0) - 0.35)
    put(col, 'side_table_01', '%s - Side Table' % n, C + 10.0, 22.6)
    put(col, 'pachira_aquatica_01', '%s - Plant' % n, C + 12.0, 23.2)
    put(col, 'potted_plant_01', '%s - Plant 2' % n, C - 13.0, 23.4)
    put(col, 'standing_picture_frame_01', '%s - Photo' % n, C + 9.0, 14.2, FIN + 0.84)
    put(col, 'decorative_book_set_01', '%s - Books' % n, C + 4.6, 16.6, FIN + 0.56)
    REPORT[n] = C

# -------------------------------------------------------------------- LOUNGE
def lounge(C):
    n = 'Lounge'
    col = room(n); shell(col, n, C, MAT['parquet']); lights(col, n, C)
    m = L.Mesh('Lower Deck - %s Joinery' % n)
    persian_rug(m, C, 6.8, 15.8, 21.2, FIN, MAT['rug_field_rust'], MAT['rug_border_red'],
                MAT['rug_guard'], MAT['rug_medallion'])
    # media wall on the inner face
    wall_run(m, C, 13.70, 13.90, FIN + 0.11, CEIL - 0.34, MAT['walnut'], C - 9.0, C + 9.0)
    wall_run(m, C, 13.90, 14.46, FIN + 0.003, FIN + 0.44, MAT['cherry'], C - 9.0, C + 9.0)
    m.build(col, uv_scale=1.0, smooth_angle=38)
    put(col, 'sofa_03', '%s - Sofa' % n, C, 18.0, yaw=out(C))
    put(col, 'sofa_02', '%s - Side Sofa' % n, C - 7.4, 20.2, yaw=out(C - 7.4) + 1.15)
    put(col, 'GreenChair_01', '%s - Chair A' % n, C + 7.4, 20.2, yaw=out(C + 7.4) - 1.15)
    put(col, 'mid_century_lounge_chair', '%s - Chair B' % n, C + 11.0, 23.4, yaw=out(C + 11.0) - 0.6)
    put(col, 'coffee_table_round_01', '%s - Coffee Table' % n, C, 20.3)
    put(col, 'Ottoman_01', '%s - Ottoman' % n, C - 3.4, 21.8)
    put(col, 'side_table_tall_01', '%s - Drinks Table' % n, C - 10.5, 22.3)
    put(col, 'wine_bottles_01', '%s - Bottles' % n, C - 10.5, 22.3, FIN + 0.76)
    put(col, 'brass_goblets', '%s - Goblets' % n, C - 9.6, 22.3, FIN + 0.76)
    put(col, 'throw_pillows_01', '%s - Pillows' % n, C, 18.0, FIN + 0.42)
    put(col, 'tea_set_01', '%s - Tea' % n, C + 1.2, 20.3, FIN + 0.42)
    put(col, 'gaming_console', '%s - Console' % n, C + 5.6, 14.2, FIN + 0.46)
    put(col, 'gamepad', '%s - Gamepad' % n, C - 1.4, 20.3, FIN + 0.42)
    put(col, 'potted_plant_01', '%s - Plant' % n, C + 13.0, 23.0)
    put(col, 'anthurium_botany_01', '%s - Flowers' % n, C - 13.0, 23.2)
    put(col, 'fancy_picture_frame_01', '%s - Art' % n, C - 9.0, 13.95, FIN + 1.60)
    REPORT[n] = C

# ------------------------------------------------------------------- KITCHEN
def kitchen(C):
    n = 'Kitchen'
    col = room(n); shell(col, n, C, MAT['stonefl']); lights(col, n, C, warm=(1.0, 0.90, 0.80))
    m = L.Mesh('Lower Deck - %s Joinery' % n)
    # back run and tall units on the inner wall
    wall_run(m, C, 13.70, 14.52, FIN, FIN + 0.90, MAT['walnut'], C - 12.0, C + 12.0)
    wall_run(m, C, 13.72, 14.56, FIN + 0.90, FIN + 0.96, MAT['marble'], C - 12.0, C + 12.0)
    wall_run(m, C, 13.74, 13.80, FIN + 0.96, FIN + 1.48, MAT['mosaic'], C - 12.0, C + 12.0)
    m.sector(C - 11.0, C - 2.0, 13.75, 14.12, FIN + 1.48, FIN + 2.30, MAT['cherry'], step_deg=0.5)
    m.sector(C + 2.0, C + 11.0, 13.75, 14.12, FIN + 1.48, FIN + 2.30, MAT['cherry'], step_deg=0.5)
    # hob and extractor
    m.sector(C - 9.6, C - 5.2, 13.95, 14.45, FIN + 0.96, FIN + 0.99, MAT['black'], step_deg=0.5)
    m.sector(C - 10.0, C - 4.8, 13.88, 14.52, FIN + 1.90, FIN + 2.10, MAT['steel'], step_deg=0.5)
    # tall stainless fridge
    m.sector(C + 12.4, C + 15.0, 13.70, 14.52, FIN, FIN + 2.30, MAT['steel'], step_deg=0.5)
    rbox(m, C + 13.7, 13.72, FIN + 1.30, (0.03, 0.05, 1.10), MAT['chrome'])
    # island with sink
    m.sector(C - 5.5, C + 5.5, 17.3, 18.7, FIN, FIN + 0.90, MAT['cherry'], step_deg=0.5)
    m.sector(C - 5.8, C + 5.8, 17.2, 18.9, FIN + 0.90, FIN + 0.98, MAT['marble'], step_deg=0.5)
    sp = P(C - 2.0, 18.0, FIN)
    m.box((0.52, 0.42, 0.04), (sp.x, sp.y, FIN + 0.96), MAT['steel'], yaw=math.radians(C - 2.0))
    rbox(m, C - 2.0, 17.55, FIN + 1.14, (0.05, 0.05, 0.34), MAT['chrome'])
    rbox(m, C - 2.0, 17.72, FIN + 1.30, (0.30, 0.04, 0.04), MAT['chrome'])
    m.build(col, uv_scale=1.0, smooth_angle=38)
    for k in range(4):
        b = C - 4.2 + k * 2.8
        put(col, 'bar_chair_round_01', '%s - Stool %d' % (n, k + 1), b, 17.1, yaw=out(b))
    # dining by the glass
    m2 = L.Mesh('Lower Deck - %s Dining Table' % n)
    m2.sector(C - 4.2, C + 4.2, 21.9, 23.5, FIN + 0.70, FIN + 0.76, MAT['walnut'], step_deg=0.5)
    for s in (-1, 1):
        rbox(m2, C + s * 3.2, 22.7, FIN + 0.35, (0.14, 0.14, 0.70), MAT['walnut'])
    m2.build(col, uv_scale=1.0, smooth_angle=38)
    for k in range(3):
        b = C - 2.6 + k * 2.6
        put(col, 'dining_chair_02', '%s - Chair N%d' % (n, k + 1), b, 21.3, yaw=out(b))
        put(col, 'dining_chair_02', '%s - Chair S%d' % (n, k + 1), b, 24.1, yaw=inn(b))
    put(col, 'food_pomegranate_01', '%s - Fruit Bowl' % n, C, 22.7, FIN + 0.76)
    put(col, 'lemon', '%s - Lemons' % n, C + 1.1, 22.7, FIN + 0.76)
    put(col, 'croissant', '%s - Croissant' % n, C + 2.6, 18.0, FIN + 0.98)
    put(col, 'tea_set_01', '%s - Tea Set' % n, C + 4.0, 18.0, FIN + 0.98)
    put(col, 'wooden_display_shelves_01', '%s - Shelves' % n, C - 13.6, 14.1, yaw=out(C - 13.6))
    put(col, 'potted_plant_02', '%s - Herbs' % n, C + 6.4, 18.0, FIN + 0.98)
    put(col, 'potted_plant_01', '%s - Plant' % n, C - 12.5, 22.8)
    REPORT[n] = C

# ------------------------------------------------------------- LAUNDRY/UTILITY
def laundry(C):
    n = 'Laundry and Utility'
    col = room(n); shell(col, n, C, MAT['stonefl']); lights(col, n, C, warm=(1.0, 0.94, 0.88))
    m = L.Mesh('Lower Deck - %s Joinery' % n)
    # appliance run with worktop
    wall_run(m, C, 13.70, 14.52, FIN, FIN + 0.90, MAT['walnut'], C - 11.0, C + 2.0)
    wall_run(m, C, 13.72, 14.56, FIN + 0.90, FIN + 0.96, MAT['marble'], C - 11.5, C + 2.5)
    for k, b in enumerate((C - 9.2, C - 6.6)):
        m.sector(b - 1.1, b + 1.1, 13.72, 14.50, FIN + 0.06, FIN + 0.88, MAT['steel'], step_deg=0.5)
        dp = P(b, 13.88, FIN)
        m.cylinder(0.27, 0.06, (dp.x, dp.y, FIN + 0.50), MAT['glass'], segments=28,
                   axis=(math.cos(math.radians(b)), math.sin(math.radians(b)), 0))
        m.cylinder(0.30, 0.04, (dp.x, dp.y, FIN + 0.50), MAT['chrome'], segments=28,
                   axis=(math.cos(math.radians(b)), math.sin(math.radians(b)), 0))
    # utility sink
    sp = P(C + 5.6, 14.10, FIN)
    m.box((0.54, 0.46, 0.05), (sp.x, sp.y, FIN + 0.94), MAT['steel'], yaw=math.radians(C + 5.6))
    rbox(m, C + 5.6, 13.84, FIN + 1.14, (0.05, 0.05, 0.36), MAT['chrome'])
    # tall storage and open shelving
    m.sector(C + 3.5, C + 11.0, 13.70, 14.42, FIN, FIN + 2.32, MAT['cherry'], step_deg=0.5)
    for k in range(4):
        wall_run(m, C, 13.70, 14.16, FIN + 1.30 + k * 0.32, FIN + 1.33 + k * 0.32,
                 MAT['walnut'], C - 11.0, C + 2.0)
    # drying rail across the room
    for s in (-1, 1):
        a = C + s * 6.0
        rbox(m, a, 16.4, FIN + 1.72, (0.06, 0.06, 1.72), MAT['brass'])
    p0, p1 = P(C - 6.0, 16.4, FIN + 2.56), P(C + 6.0, 16.4, FIN + 2.56)
    m.tube(p0, p1, 0.028, MAT['brass'])
    # folding bench and baskets
    m.sector(C - 4.0, C + 4.0, 18.6, 19.8, FIN + 0.80, FIN + 0.88, MAT['walnut'], step_deg=0.5)
    for s in (-1, 1):
        rbox(m, C + s * 3.2, 19.2, FIN + 0.40, (0.14, 0.14, 0.80), MAT['walnut'])
    for k, b in enumerate((C - 2.4, C - 0.6, C + 1.4)):
        rbox(m, b, 21.6, FIN + 0.24, (0.56, 0.48, 0.48), MAT['linen'], bevel=0.04)
    m.build(col, uv_scale=1.0, smooth_angle=38)
    put(col, 'Ottoman_01', '%s - Stool' % n, C + 6.5, 20.4)
    put(col, 'potted_plant_01', '%s - Plant' % n, C + 12.5, 22.6)
    put(col, 'calathea_orbifolia_01', '%s - Calathea' % n, C - 12.5, 22.4)
    put(col, 'wooden_display_shelves_01', '%s - Shelves' % n, C - 13.8, 17.6, yaw=inn(C - 13.8))
    REPORT[n] = C

bathroom(22.5, 'Forward')
bedroom(67.5, 'One', MAT['rug_field_blue'], MAT['velvet'])
lounge(112.5)
kitchen(157.5)
bathroom(202.5, 'Aft')
bedroom(247.5, 'Two', MAT['rug_field_red'], MAT['cherry'])
laundry(337.5)

with open(ROOT + '/recovery_review/lower_all_rooms.json', 'w') as f:
    json.dump(REPORT, f, indent=1)
print('ALL ROOMS OK', len(REPORT), REPORT)
