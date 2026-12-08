"""Wailau Valley, Molokai - the world the airship floats in.

Built as real geometry rather than an environment image. An HDRI sits at infinite
distance, so it can never give the downward view into a valley that "floating above
waterfalls" implies, and it produces no parallax between the eight window bays. Every
ground-shot HDRI in the library also carries foreground clutter - a road, a fence, a
park bench - which is ruinous outside a flying craft. So the valley is modelled.

The shape is a Molokai north-shore amphitheatre valley: a near-vertical fluted headwall
about a kilometre high, wrapping most of the way round, opening north to the Pacific,
with ribbon waterfalls dropping the full height of the wall. The airship floats in the
middle of the bowl at roughly mid-cliff, so the walls rise ~600 m above the sun deck and
the valley floor lies ~400 m below the keel.

The sky HDRI stays as the light source - a pure sky has no ground clutter, and now there
is real ground in front of it.
"""
import bmesh
import bpy
import json
import math
import os
import sys

ROOT = '/media/rhy/data/OpenAirShipsBlender'
sys.path.insert(0, ROOT)
import interior_lib as L       # noqa: E402

scene = bpy.context.scene
REPORT = {}

# --------------------------------------------------------------------------- scale
SEA = -415.0            # sea level
FLOOR = -400.0          # valley floor beside the walls
TOP = 600.0             # plateau / cliff top  (1000 m of cliff above the valley floor)
OPEN_DIR = 90.0         # bearing the valley opens toward (+Y, north, to the Pacific)
R_INNER = 1150.0        # wall base radius in the closed sector
R_MOUTH = 4200.0        # wall base radius where the valley opens out
R_FAR = 16000.0         # ocean / horizon radius

N_THETA = 720           # 0.5 deg around
N_T = 48                # vertical divisions of the wall


def clamp(v, a=0.0, b=1.0):
    return a if v < a else (b if v > b else v)


def smoothstep(t):
    t = clamp(t)
    return t * t * (3.0 - 2.0 * t)


def ang_dist(a, b):
    return abs((a - b + 180.0) % 360.0 - 180.0)


def _hash(i, j):
    n = (int(i) * 73856093) ^ (int(j) * 19349663)
    n = (n ^ (n >> 13)) * 1274126177
    return (((n ^ (n >> 16)) & 0xFFFFFF) / 0xFFFFFF) * 2.0 - 1.0


def noise2(x, y):
    """Deterministic bilinear value noise."""
    xi, yi = math.floor(x), math.floor(y)
    fx, fy = x - xi, y - yi
    sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = _hash(xi, yi) + (_hash(xi + 1, yi) - _hash(xi, yi)) * sx
    b = _hash(xi, yi + 1) + (_hash(xi + 1, yi + 1) - _hash(xi, yi + 1)) * sx
    return a + (b - a) * sy


def fbm(x, y, octaves=4):
    v, amp, f = 0.0, 1.0, 1.0
    for _ in range(octaves):
        v += noise2(x * f, y * f) * amp
        amp *= 0.5
        f *= 2.03
    return v


def openness(theta):
    """0 across the sea opening, 1 deep in the closed amphitheatre."""
    return smoothstep((ang_dist(theta, OPEN_DIR) - 22.0) / 36.0)


def wall_height_factor(theta):
    """Wall tapers to sea level at the opening, so ridges run down into the sea."""
    return smoothstep((ang_dist(theta, OPEN_DIR) - 20.0) / 25.0)


def wall_r(theta, t):
    """Radius of the cliff face at bearing theta and height fraction t (0 base, 1 top)."""
    o = openness(theta)
    base = R_MOUTH + (R_INNER - R_MOUTH) * o
    th = math.radians(theta)
    # vertical fluting - the signature Molokai look - deepening toward the top
    # sharp narrow gullies between rounded spurs: raise the sine to an odd power
    g = math.sin(th * 34.0)
    flute = (92.0 * (g * abs(g))
             + 26.0 * math.sin(th * 91.0 + 1.3)
             + 150.0 * math.sin(th * 3.0 + 0.7))
    rough = fbm(theta * 0.09, t * 2.4, 4) * 55.0
    lean = 90.0 * (t ** 1.9) + 260.0 * (max(0.0, (t - 0.88) / 0.12) ** 2)
    return base + (flute * (0.45 + 0.55 * t) + rough + lean) * o


def shore_r(theta):
    th = math.radians(theta)
    return 2600.0 + 520.0 * math.sin(th * 4.0 + 0.4) + 260.0 * math.sin(th * 11.0)


def land_r(theta):
    return min(wall_r(theta, 0.0), shore_r(theta))


def floor_z(theta, r):
    rl = max(land_r(theta), 1.0)
    f = clamp(r / rl)
    return FLOOR - 13.0 * (f ** 1.3) + fbm(math.cos(math.radians(theta)) * r * 0.0016,
                                           math.sin(math.radians(theta)) * r * 0.0016, 3) * 7.0


def wall_z(theta, t):
    """Height of the cliff face. The base is pinned to the valley floor at the wall foot so
    the two surfaces meet, and the wall tapers to nothing across the sea opening."""
    base = floor_z(theta, wall_r(theta, 0.0))
    return base + (TOP - base) * t * wall_height_factor(theta)


# --------------------------------------------------------------------------- materials
def solid(name, color, roughness=0.9, metallic=0.0, emission=None, strength=0.0,
          alpha=1.0, blend=False):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = color
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metallic
    if 'Alpha' in bsdf.inputs:
        bsdf.inputs['Alpha'].default_value = alpha
    if emission is not None:
        if 'Emission Color' in bsdf.inputs:
            bsdf.inputs['Emission Color'].default_value = emission
            bsdf.inputs['Emission Strength'].default_value = strength
    if blend:
        mat.surface_render_method = 'BLENDED'
        mat.use_backface_culling = False
    return mat


MATS = {
    # From the reference photographs: the walls are clothed in vivid green vegetation
    # top to bottom. Bare basalt shows only as thin scars in the deepest gullies.
    'veg_deep': solid('Wailau - Vegetation (gully)', (0.022, 0.058, 0.020, 1), 0.93),
    'veg_mid': solid('Wailau - Vegetation (slope)', (0.055, 0.150, 0.035, 1), 0.90),
    'veg_lit': solid('Wailau - Vegetation (sunlit)', (0.110, 0.300, 0.045, 1), 0.86),
    'rock': solid('Wailau - Basalt Scar', (0.048, 0.045, 0.040, 1), 0.85),
    'floor': solid('Wailau - Valley Floor', (0.070, 0.175, 0.045, 1), 0.90),
    'ocean': solid('Wailau - Pacific', (0.006, 0.026, 0.050, 1), 0.06),
    'water': solid('Wailau - Waterfall', (0.90, 0.95, 0.98, 1), 0.16,
                   emission=(0.85, 0.92, 1.0, 1), strength=0.5),
    'mist': solid('Wailau - Falls Mist', (0.92, 0.95, 0.97, 1), 0.5, alpha=0.10, blend=True),
    'cloud': solid('Wailau - Valley Cloud', (0.95, 0.96, 0.97, 1), 0.6, alpha=0.34, blend=True),
}


def build(name, verts, faces, mats, mat_idx, col, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    for m in mats:
        me.materials.append(m)
    if mat_idx:
        for p, mi in zip(me.polygons, mat_idx):
            p.material_index = mi
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    L.remove_object(name)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


# --------------------------------------------------------------------------- collection
root = L.collection('90 - Environment (Wailau Valley)')
L.clear_collection(root)
CX, CY = L.C.x, L.C.y

# --------------------------------------------------------------------------- 1. cliff wall
verts, faces, midx = [], [], []
for i in range(N_THETA):
    th = i * 360.0 / N_THETA
    for j in range(N_T + 1):
        t = j / N_T
        r = wall_r(th, t)
        a = math.radians(th)
        verts.append((CX + r * math.cos(a), CY + r * math.sin(a), wall_z(th, t)))
for i in range(N_THETA):
    i2 = (i + 1) % N_THETA
    for j in range(N_T):
        v0 = i * (N_T + 1) + j
        v1 = i * (N_T + 1) + j + 1
        v2 = i2 * (N_T + 1) + j + 1
        v3 = i2 * (N_T + 1) + j
        faces.append((v0, v3, v2, v1))
        th = i * 360.0 / N_THETA
        t = j / N_T
        dz = abs(verts[v1][2] - verts[v0][2])
        dr = abs(wall_r(th, (j + 1) / N_T) - wall_r(th, t))
        slope = dz / (dr + 1e-6)
        n = fbm(th * 0.22, t * 5.0, 3)
        if slope > 11.0 and n < -0.34:
            midx.append(3)                                  # rare bare basalt scar
        elif n > 0.16 or t > 0.72:
            midx.append(2)                                  # sunlit spur ridges
        elif n < -0.14:
            midx.append(0)                                  # shadowed gully
        else:
            midx.append(1)
build('Wailau - Amphitheatre Wall', verts, faces,
      [MATS['veg_deep'], MATS['veg_mid'], MATS['veg_lit'], MATS['rock']], midx, root)
REPORT['wall_faces'] = len(faces)

# --------------------------------------------------------------------------- 2. plateau
N_P = 10
verts, faces = [], []
for i in range(N_THETA):
    th = i * 360.0 / N_THETA
    r0 = wall_r(th, 1.0)
    z0 = wall_z(th, 1.0)
    for j in range(N_P + 1):
        f = j / N_P
        r = r0 + (R_FAR - r0) * (f ** 1.7)
        a = math.radians(th)
        z = z0 - 140.0 * (f ** 1.5) + fbm(th * 0.05, f * 3.0, 3) * 45.0 * f
        verts.append((CX + r * math.cos(a), CY + r * math.sin(a), z))
for i in range(N_THETA):
    i2 = (i + 1) % N_THETA
    for j in range(N_P):
        v0 = i * (N_P + 1) + j
        v1 = i * (N_P + 1) + j + 1
        v2 = i2 * (N_P + 1) + j + 1
        v3 = i2 * (N_P + 1) + j
        faces.append((v0, v3, v2, v1))
build('Wailau - Plateau', verts, faces, [MATS['veg_mid']], None, root)

# --------------------------------------------------------------------------- 3. valley floor
N_R = 26
verts, faces = [], []
for i in range(N_THETA):
    th = i * 360.0 / N_THETA
    rl = land_r(th)
    for j in range(N_R + 1):
        f = j / N_R
        r = 90.0 + (rl - 90.0) * f
        a = math.radians(th)
        verts.append((CX + r * math.cos(a), CY + r * math.sin(a), floor_z(th, r)))
for i in range(N_THETA):
    i2 = (i + 1) % N_THETA
    for j in range(N_R):
        v0 = i * (N_R + 1) + j
        v1 = i * (N_R + 1) + j + 1
        v2 = i2 * (N_R + 1) + j + 1
        v3 = i2 * (N_R + 1) + j
        faces.append((v0, v3, v2, v1))
build('Wailau - Valley Floor', verts, faces, [MATS['floor']], None, root)

# --------------------------------------------------------------------------- 4. ocean
verts, faces = [(CX, CY, SEA)], []
NO = 128
for i in range(NO):
    a = math.radians(i * 360.0 / NO)
    verts.append((CX + R_FAR * math.cos(a), CY + R_FAR * math.sin(a), SEA))
for i in range(NO):
    faces.append((0, 1 + i, 1 + (i + 1) % NO))
build('Wailau - Pacific', verts, faces, [MATS['ocean']], None, root, smooth=False)

# --------------------------------------------------------------------------- 5. waterfalls
FALLS = [(196.0, 6.0), (199.5, 4.0), (214.0, 3.5), (243.0, 7.0), (246.0, 4.5),
         (262.0, 5.0), (288.0, 6.5), (291.0, 3.5), (321.0, 4.0), (338.0, 6.0)]
n_falls = 0
for k, (th, width_m) in enumerate(FALLS):
    hf = wall_height_factor(th)
    if hf < 0.35:
        continue
    t_top = 0.93
    NZ = 40
    half = math.degrees(width_m / max(wall_r(th, 0.5), 1.0)) * 0.5
    verts, faces = [], []
    for j in range(NZ + 1):
        t = t_top * (1.0 - j / NZ)
        for s in (-half, half):
            a = math.radians(th + s)
            r = wall_r(th, t) - 4.0 - 10.0 * (1.0 - t)      # leans off the face as it falls
            verts.append((CX + r * math.cos(a), CY + r * math.sin(a), wall_z(th, t)))
    for j in range(NZ):
        v0, v1 = j * 2, j * 2 + 1
        v2, v3 = (j + 1) * 2 + 1, (j + 1) * 2
        faces.append((v0, v1, v2, v3))
    build(f'Wailau - Waterfall {k + 1:02d}', verts, faces, [MATS['water']], None, root)
    # plume where it lands
    a = math.radians(th)
    r = wall_r(th, 0.0) - 14.0
    mist = L.Mesh(f'Wailau - Mist {k + 1:02d}')
    for n in range(3):
        mist.cylinder(width_m * (1.6 + n * 0.9), 40.0 + n * 26.0,
                      (CX + r * math.cos(a), CY + r * math.sin(a), FLOOR + 20.0 + n * 18.0),
                      MATS['mist'], segments=16)
    mist.build(root)
    n_falls += 1
REPORT['waterfalls'] = n_falls

# --------------------------------------------------------------------------- 5b. valley cloud
# In every reference photograph a low cloud layer sits *inside* the valley, wrapping the
# upper walls, with the waterfalls emerging out of it. Without this the walls read as a
# clean geological model rather than Hawaii.
def blob(name, center, radius, squash, mat, col, subdiv=2):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    for v in bm.verts:
        v.co.z *= squash
        v.co.x *= 1.0 + 0.35 * math.sin(v.co.y * 0.004)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    for poly in me.polygons:
        poly.use_smooth = True
    L.remove_object(name)
    ob = bpy.data.objects.new(name, me)
    ob.location = center
    col.objects.link(ob)
    return ob


n_cloud = 0
for k in range(44):
    th = (k * 137.508) % 360.0
    if wall_height_factor(th) < 0.30:
        continue
    jr = noise2(k * 1.7, 0.5)
    jz = noise2(k * 0.9, 3.1)
    js = noise2(k * 2.3, 7.7)
    r = 520.0 + 900.0 * (0.5 + 0.5 * jr)
    z = 40.0 + 300.0 * (0.5 + 0.5 * jz)
    rad = 130.0 + 190.0 * (0.5 + 0.5 * js)
    a = math.radians(th)
    blob(f'Wailau - Cloud {k + 1:02d}',
         (CX + r * math.cos(a), CY + r * math.sin(a), z),
         rad, 0.26 + 0.12 * (0.5 + 0.5 * js), MATS['cloud'], root)
    n_cloud += 1
REPORT['cloud_blobs'] = n_cloud

# --------------------------------------------------------------------------- 5c. aerial haze
# A very thin world volume gives real aerial perspective: the far walls wash out to pale
# grey-green exactly as they do in the photographs. The density is tuned for kilometres,
# so across the 60 m of the interior it contributes essentially nothing.
world = scene.world
if world is not None and world.use_nodes:
    nt = world.node_tree
    for n in list(nt.nodes):
        if n.type == 'VOLUME_SCATTER':
            nt.nodes.remove(n)
    out = next((n for n in nt.nodes if n.type == 'OUTPUT_WORLD'), None)
    if out is not None:
        vs = nt.nodes.new('ShaderNodeVolumeScatter')
        vs.inputs['Color'].default_value = (0.62, 0.70, 0.78, 1.0)
        vs.inputs['Density'].default_value = 0.000085
        vs.inputs['Anisotropy'].default_value = 0.35
        nt.links.new(vs.outputs['Volume'], out.inputs['Volume'])
        REPORT['aerial_haze'] = True

# --------------------------------------------------------------------------- 6. camera clipping
# Every tour camera was built with clip_end = 400 m, which would cut the valley away.
n_cam = 0
for cam in bpy.data.cameras:
    cam.clip_end = max(cam.clip_end, 60000.0)
    n_cam += 1
REPORT['cameras_reclipped'] = n_cam

scene['wailau_valley_v1'] = True
os.makedirs(ROOT + '/recovery_review/open_plan', exist_ok=True)
json.dump(REPORT, open(ROOT + '/recovery_review/open_plan/wailau_report.json', 'w'), indent=2)
bpy.ops.wm.save_mainfile()
print('WAILAU OK', REPORT)
