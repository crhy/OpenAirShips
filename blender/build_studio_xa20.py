"""Issue #20 - music studio bay, upper (main) floor, bearing 337.5, all white.

Rebuilds the bay on the current master (its contents were lost with the missing
AirShip - Structural Complete.blend, as with xa21/xa22): cream carpet throughout,
white grand piano and white drum kit facing the central intake bore, white guitars
(acoustic, classical, jazz hollowbody with Bigsby) hung on a panel in front of the
315 deg thrust pipe, white bass/cello/violin hung in front of the 360 deg pipe,
white desk with computer and white sound board facing the window between drums and
piano, white guitar cables hung beside the instruments, four white stage speakers on
white subwoofers in the bay corners facing inward. Follows rhY's own approved rounds:
blender/studio_build.py (real instruments), studio_i24.py + studio_i25.py (desk,
mixer, monitors, corner speakers, mic stands, cables, computer, chair) and
studio_desk_flip.py (engineer inboard facing the band and the window). Re-runnable.
"""
import bpy, bmesh, math, sys, json, random
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT = '/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L, glb_lib as G
CX, CY = 0.923723, 0.925320
MF = L.FIN                      # -12.209 finished floor of the upper (main) deck
INC = ROOT + 'assets/sketchfab/incoming/'
C = 337.5                       # bay centre; thrust pipes at 315 and 360 bound it
R = {}

white = L.solid_mat('Studio - White', (0.95, 0.95, 0.94, 1), roughness=0.18, coat=0.6)
gloss = L.solid_mat('Studio - White Gloss', (0.96, 0.96, 0.95, 1), roughness=0.06, coat=1.0)
cream = L.solid_mat('Studio - Cream Carpet', (0.90, 0.86, 0.76, 1), roughness=0.92, sheen=0.35)
chrome = L.solid_mat('Studio - Chrome', (0.90, 0.91, 0.93, 1), roughness=0.10, metallic=1.0)
screen = L.solid_mat('Studio - Screen', (0.04, 0.04, 0.05, 1), roughness=0.18, coat=0.7)
blk = L.solid_mat('Studio - Satin Black', (0.02, 0.02, 0.022, 1), roughness=0.35)
steel = L.solid_mat('Studio - Stand Steel', (0.05, 0.05, 0.055, 1), roughness=0.3, metallic=0.8)
grille = L.solid_mat('Studio - Mic Grille', (0.62, 0.62, 0.64, 1), roughness=0.3, metallic=1.0)
cablem = L.solid_mat('Studio - Cable White', (0.92, 0.92, 0.90, 1), roughness=0.55)
fabric = L.solid_mat('Studio - Chair Mesh Fabric', (0.90, 0.90, 0.88, 1), roughness=0.9)
alu = L.solid_mat('Studio - Chair Alloy', (0.85, 0.85, 0.86, 1), roughness=0.3, metallic=1.0)

# ---- collection: Quiet Lounge becomes the music studio -----------------------
col = None
for c in bpy.data.collections:
    if c.name.endswith('Music Studio') or c.name.endswith('Quiet Lounge'):
        col = c
        break
if col is None:
    col = bpy.context.scene.collection
for nm in list(bpy.data.objects.keys()):
    o = bpy.data.objects.get(nm)
    if o is None or o.parent is not None:
        continue
    if nm.startswith('Quiet - ') or nm == 'Quiet Lounge' or nm.startswith('Studio - '):
        if o.get('polyhaven_asset'):
            L.remove_hierarchy(nm)
        else:
            G.remove_tree(nm)
col.name = '09 - Music Studio'

def P(a, r, z=MF):
    return L.P(a, r, z)

def pts(o):
    return [m.matrix_world @ v.co for m in G.hier(o) if m.type == 'MESH' for v in m.data.vertices]

def whiten(root, mat):
    for o in G.hier(root):
        if o.type != 'MESH':
            continue
        if not o.data.materials:
            o.data.materials.append(mat)
        for i in range(len(o.data.materials)):
            o.data.materials[i] = mat

# ---- hull BVH around the bay: pipe surface + wall radius by bearing/height ---
ex = bpy.data.objects['Airship - Complete Exterior']
ew = ex.matrix_world
HV, HF, idx = [], [], {}
for p in ex.data.polygons:
    q = ew @ p.center
    a = math.degrees(math.atan2(q.y - CY, q.x - CX)) % 360
    if not (MF - 0.3 < q.z < MF + 3.4 and (a > 300 or a < 15)):
        continue
    f = []
    for vi in p.vertices:
        if vi not in idx:
            idx[vi] = len(HV)
            HV.append(ew @ ex.data.vertices[vi].co)
        f.append(idx[vi])
    HF.append(f)
hull = BVHTree.FromPolygons(HV, HF)

def pipe_r(b, z):
    """Radius of the thrust-pipe surface (hull) met going out from the axis at bearing b, height z."""
    a = math.radians(b)
    d = Vector((math.cos(a), math.sin(a), 0))
    hit = hull.ray_cast(Vector((CX, CY, z)) + d * 9.0, d, 40.0)
    return None if hit[0] is None else 9.0 + hit[3]

def clear(o, margin=0.08):
    return all(hull.find_nearest(v)[3] > margin for v in pts(o)[::7] if v.z > MF + 0.15)

def tube(mesh, path, radius, mat, seg=10):
    before = mesh._begin()
    rings = []
    for i, p in enumerate(path):
        t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        a = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        u = t.cross(a).normalized()
        v = t.cross(u).normalized()
        rings.append([mesh.bm.verts.new(p + (u * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg)) * radius) for k in range(seg)])
    for a_, b_ in zip(rings, rings[1:]):
        for k in range(seg):
            j = (k + 1) % seg
            try:
                mesh.bm.faces.new((a_[k], b_[k], b_[j], a_[j]))
            except ValueError:
                pass
    for cap, rev in ((rings[0], True), (rings[-1], False)):
        try:
            mesh.bm.faces.new(tuple(reversed(cap)) if rev else tuple(cap))
        except ValueError:
            pass
    return mesh._finish(before, mat)

def panel_band(m, b0, b1, z0, z1, t_in, t_out, mat, nb=16):
    """Panel hugging the pipe's room-side face; the pipe flares with height, so each
    bearing station takes its own pipe radius at z0 and at z1 (rings follow the flare)."""
    before = m._begin()
    rings = []
    for i in range(nb + 1):
        bb = b0 + (b1 - b0) * i / nb
        a = math.radians(bb)
        ca, sa = math.cos(a), math.sin(a)
        rf0 = pipe_r(bb, z0) or pipe_r(bb, MF + 1.0) or 28.0
        rf1 = pipe_r(bb, z1) or pipe_r(bb, MF + 2.0) or 29.0
        rings.append([m.bm.verts.new((CX + r * ca, CY + r * sa, z))
                      for r, z in ((rf0 - t_out, z0), (rf0 - t_in, z0), (rf1 - t_in, z1), (rf1 - t_out, z1))])
    for i in range(len(rings) - 1):
        a2, b2 = rings[i], rings[i + 1]
        for k in range(4):
            j = (k + 1) % 4
            try:
                m.bm.faces.new((a2[k], b2[k], b2[j], a2[j]))
            except ValueError:
                pass
    for cap, rev in ((rings[0], True), (rings[-1], False)):
        try:
            m.bm.faces.new(tuple(reversed(cap)) if rev else tuple(cap))
        except ValueError:
            pass
    return m._finish(before, mat)

# ---- cream carpet throughout the bay ------------------------------------------
prof = []
b = 315.4
while b <= 359.6:
    # floor-level hull/pipe surface: the band BVH hits the pipe's room-side wall here
    # (21.8 at the pipes, 29.69 mid-bay); at MF+0.5/1.0 mid-bay it reads null.
    rf = pipe_r(b, MF + 0.1)
    if rf is None:
        rf = pipe_r(b, MF + 0.5)
    if rf is None:
        rf = pipe_r(b, MF + 1.0)
    if rf:
        prof.append((b, rf))
    b += 0.4
R['carpet_stations'] = len(prof)
m = L.Mesh('Studio - Cream Carpet')
rings = []
for bb, rf in prof:
    a = math.radians(bb)
    ca, sa = math.cos(a), math.sin(a)
    rings.append([m.bm.verts.new((CX + r * ca, CY + r * sa, z))
                  for r, z in ((8.35, MF), (rf - 0.35, MF), (rf - 0.35, MF + 0.03), (8.35, MF + 0.03))])
for i in range(len(rings) - 1):
    a2, b2 = rings[i], rings[i + 1]
    for k in range(4):
        j = (k + 1) % 4
        try:
            m.bm.faces.new((a2[k], b2[k], b2[j], a2[j]))
        except ValueError:
            pass
for cap, rev in ((rings[0], True), (rings[-1], False)):
    try:
        m.bm.faces.new(tuple(reversed(cap)) if rev else tuple(cap))
    except ValueError:
        pass
m._finish(m._begin(), cream)
m.build(col, uv_scale=1.0, smooth_angle=38)

# ---- white grand piano and white drum kit, facing the central intake bore -----
room_c = P(C, 21.0)
def put(path, keep, name, bear, r, face_to, front_local=(0, -1), size=None, axis='max', mat=None, credit=''):
    root, ext = G.import_parts(path, keep, name, col, credit)
    s = 1.0
    if size:
        s = size / (max(ext) if axis == 'max' else ext[{'x': 0, 'y': 1, 'z': 2}[axis]])
    pos = P(bear, r)
    d = (face_to - pos).xy.normalized()
    fl = Vector(front_local)
    yaw = math.atan2(d.y, d.x) - math.atan2(fl.y, fl.x)
    root.matrix_world = Matrix.Translation((pos.x, pos.y, MF)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Scale(s, 4)
    bpy.context.view_layer.update()
    root.location.z += MF - min(p.z for p in pts(root))
    if mat:
        whiten(root, mat)
    bpy.context.view_layer.update()
    R[name] = {'scale': round(s, 4), 'bearing': bear, 'r': r,
               'faces': sum(len(mm.data.polygons) for mm in G.hier(root) if mm.type == 'MESH')}
    return root

put(INC + 'grand_piano.glb', None, 'Studio - Grand Piano', 331.0, 27.0, room_c, (0, -1), size=2.10, axis='y',
    mat=gloss, credit='Grand Piano by Amatsukast (Sketchfab), CC-BY-NC-SA-4.0')
put(INC + 'drumset.glb', None, 'Studio - Drum Kit', 343.5, 24.3, room_c, (0, -1), mat=white,
    credit='Drumset by Andreas.Bauer1 (Sketchfab), CC-BY-4.0')

# ---- instrument panels in front of each thrust pipe ---------------------------
PA, PB = 315.0, 360.0            # the two thrust pipes that bound the bay
m = L.Mesh('Studio - Guitar Panel')
panel_band(m, PA - 1.9, PA + 1.9, MF + 0.90, MF + 3.05, 0.06, 0.26, white)
def guitar(mm, a, r, z0, scale=1.0, hollow=False):
    """White guitar hung on the panel: two-bout body, sound hole, neck, headstock."""
    q = P(a, r)
    yy = math.radians(a)
    rad = Vector((math.cos(yy), math.sin(yy), 0))
    body = 0.19 * scale
    mm.cylinder(body, 0.055, (q.x, q.y, MF + z0), gloss, segments=26, axis=rad)
    mm.cylinder(body * 0.80, 0.055, (q.x, q.y, MF + z0 + body * 1.05), gloss, segments=26, axis=rad)
    hq = q - rad * 0.031
    mm.cylinder(body * 0.30, 0.006, (hq.x, hq.y, MF + z0 + body * 0.55), blk, segments=20, axis=rad)
    nk = 0.62 * scale
    mm.box((0.045, 0.05, nk), (q.x, q.y, MF + z0 + body * 1.1 + nk / 2), gloss, yaw=yy)
    mm.box((0.075, 0.03, 0.14), (q.x, q.y, MF + z0 + body * 1.1 + nk + 0.07), gloss, yaw=yy)
    if hollow:
        bq = q - rad * 0.033
        mm.box((0.05, 0.02, 0.09), (bq.x, bq.y, MF + z0 + body * 0.28), chrome, yaw=yy)  # Bigsby tailpiece
for i, (sc, hl) in enumerate(((1.0, False), (0.98, False), (1.04, True))):
    a = PA - 1.3 + i * 1.3
    rp = pipe_r(a, MF + 1.6) or 28.0
    guitar(m, a, rp - 0.29, 1.15, sc, hl)
m.build(col, uv_scale=1.0, smooth_angle=38)

m = L.Mesh('Studio - String Panel')
panel_band(m, PB - 1.9, PB + 1.9, MF + 0.90, MF + 3.05, 0.06, 0.26, white)
m.build(col, uv_scale=1.0, smooth_angle=38)

def hang_string(path, name, bear, r, length, credit='', strip_floor=False):
    root, ext = G.import_parts(path, None, name, col, credit)
    meshes = [o for o in G.hier(root) if o.type == 'MESH']
    if strip_floor:
        # bass scan: drop the floor patch and the stand, keep the largest component (the bass)
        main = meshes[0]
        bm = bmesh.new()
        bm.from_mesh(main.data)
        mw = main.matrix_world
        zs = [(mw @ v.co).z for v in bm.verts]
        z0, z1 = min(zs), max(zs)
        H_ = z1 - z0
        up = [mw @ v.co for v in bm.verts if (mw @ v.co).z > z0 + 0.35 * H_]
        ax = sum(up, Vector()) / max(1, len(up))
        dead = []
        for f in bm.faces:
            cc = mw @ f.calc_center_median()
            if cc.z > z0 + 0.12 * H_:
                continue
            if (Vector((cc.x, cc.y)) - Vector((ax.x, ax.y))).length > 0.16 * H_ or cc.z < z0 + 0.02 * H_:
                dead.append(f)
        bmesh.ops.delete(bm, geom=dead, context='FACES')
        seen, comps = set(), []
        for f0 in bm.faces:
            if f0.index in seen:
                continue
            q = [f0]
            seen.add(f0.index)
            fs = []
            while q:
                f = q.pop()
                fs.append(f)
                for e in f.edges:
                    for g in e.link_faces:
                        if g.index not in seen:
                            seen.add(g.index)
                            q.append(g)
            comps.append(fs)
        big = max(len(c) for c in comps)
        bmesh.ops.delete(bm, geom=[f for c in comps if len(c) < 0.5 * big for f in c], context='FACES')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        bm.to_mesh(main.data)
        bm.free()
        main.data.update()
    bpy.context.view_layer.update()
    V = pts(root)
    h = max(p.z for p in V) - min(p.z for p in V)
    s = length / h
    q = P(bear, r)
    centre = sum(V, Vector()) / len(V)
    yaw = math.atan2(room_c.y - q.y, room_c.x - q.x) + math.pi / 2
    root.matrix_world = (Matrix.Translation((q.x, q.y, MF + 1.05))
                         @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Scale(s, 4)
                         @ Matrix.Translation((-centre.x, -centre.y, -min(p.z for p in V))))
    whiten(root, white)
    bpy.context.view_layer.update()
    V = pts(root)
    R[name] = {'scale': round(s, 3), 'bearing': bear, 'r': r,
               'z': [round(min(p.z for p in V), 2), round(max(p.z for p in V), 2)]}
    return root

hang_string(INC + '1967_baldwin_bass.glb', 'Studio - Bass', PB - 1.35, (pipe_r(PB - 1.35, MF + 1.6) or 26.5) - 0.40, 1.05,
            credit='1967 Baldwin Bass by joefxoom (Sketchfab), CC-BY-4.0', strip_floor=True)
hang_string(INC + 'cello.glb', 'Studio - Cello', PB, (pipe_r(PB, MF + 1.6) or 26.5) - 0.40, 1.18,
            credit='Cello by slidon (Sketchfab), CC-BY-4.0')
hang_string(INC + 'violin.glb', 'Studio - Violin', PB + 1.35, (pipe_r(PB + 1.35, MF + 1.6) or 26.5) - 0.40, 0.62,
            credit='Violin by Virtual Museums of Malopolska (Sketchfab), CC0')

# ---- white guitar cables hung beside the instruments --------------------------
m = L.Mesh('Studio - Hung Cables')
for ca in (PA + 1.75, PB - 1.75):
    for i in range(3):
        q = P(ca, (pipe_r(ca, MF + 2.0) or 28.0) - 0.30)
        yy = math.radians(ca)
        m.cylinder(0.10, 0.035, (q.x, q.y, MF + 2.45 - i * 0.34), white, segments=20,
                   axis=(math.cos(yy), math.sin(yy), 0))
m.build(col, uv_scale=1.0, smooth_angle=38)

# ---- control desk at the inner end; engineer inboard facing band and window ---
DA, DR = C, 18.2
yaw = math.radians(DA)
rad = Vector((math.cos(yaw), math.sin(yaw), 0))
tan = Vector((-rad.y, rad.x, 0))
c = P(DA, DR)
m = L.Mesh('Studio - Desk')
def bx(size, dr, dt, z, mat, bev=0.0):
    q = c + rad * dr + tan * dt
    m.box(size, (q.x, q.y, MF + z), mat, yaw=yaw, bevel=bev)
bx((0.85, 2.0, 0.04), 0, 0, 0.74, white, 0.006)                    # top
for s in (-1, 1):
    bx((0.80, 0.04, 0.72), 0, s * 0.96, 0.36, white)               # panel legs
bx((0.04, 1.9, 0.40), -0.38, 0, 0.52, white)                       # modesty panel
bx((0.30, 1.6, 0.03), 0.18, 0, 0.88, white, 0.004)                 # monitor bridge
for s in (-1, 1):
    bx((0.28, 0.04, 0.12), 0.18, s * 0.78, 0.80, white)
m.build(col, uv_scale=1.0, smooth_angle=30)
desk_top = MF + 0.76
root, ext = G.import_parts(INC + 'mackie_board_1202-vlz_pro_mixer.glb', None, 'Studio - Mixer', col,
                           'Mackie Board 1202-VLZ Pro Mixer by thiscosmiccreator (Sketchfab), CC-BY-NC-SA-4.0')
s = 0.48 / max(ext.x, ext.y)
q = c + rad * 0.18
root.matrix_world = Matrix.Translation((q.x, q.y, MF + 0.895)) @ Matrix.Rotation(yaw + math.pi / 2, 4, 'Z') @ Matrix.Scale(s, 4)
whiten(root, white)
for k, sd in enumerate((-1, 1)):
    root, ext = G.import_parts(INC + 'subwoofer_stage_speaker.glb', None, 'Studio - Monitor %d' % (k + 1), col,
                               'Subwoofer Stage Speaker by Eveston (Sketchfab), CC-BY-4.0')
    s = 0.30 / ext.z
    q = c + rad * 0.18 + tan * sd * 0.72
    root.matrix_world = Matrix.Translation((q.x, q.y, MF + 0.895)) @ Matrix.Rotation(yaw + math.pi / 2 - sd * math.radians(20), 4, 'Z') @ Matrix.Scale(s, 4)
    whiten(root, white)
bpy.context.view_layer.update()
DV = pts(bpy.data.objects['Studio - Desk'])
dc = sum(DV, Vector()) / len(DV)
dtop = max(v.z for v in DV if v.z < MF + 0.8)

# ---- computer, keyboard, mouse, task chair (studio_i25, white) ----------------
m = L.Mesh('Studio - Computer')
def at(dr, dt, z):
    q = dc + rad * dr + tan * dt
    return (q.x, q.y, z)
m.box((0.02, 0.62, 0.37), at(-0.02, 0.0, MF + 1.14), screen, yaw=yaw, bevel=0.004)
m.box((0.05, 0.64, 0.39), at(0.045, 0.0, MF + 1.14), white, yaw=yaw, bevel=0.006)
m.box((0.03, 0.06, 0.2), at(0.02, 0.0, MF + 1.03), alu, yaw=yaw)
m.box((0.16, 0.22, 0.01), at(0.0, 0.0, MF + 0.935), alu, yaw=yaw, bevel=0.003)
m.box((0.14, 0.44, 0.02), at(-0.30, -0.55, dtop + 0.01), white, yaw=yaw, bevel=0.004)
m.box((0.11, 0.065, 0.035), at(-0.30, -0.20, dtop + 0.018), white, yaw=yaw, bevel=0.015)
m.build(col, uv_scale=1.0, smooth_angle=30)
m = L.Mesh('Studio - Chair')
cp = dc - rad * 0.90
cp.z = MF
for k in range(5):
    t = 2 * math.pi * k / 5
    d = Vector((math.cos(t), math.sin(t), 0))
    tube(m, [cp + Vector((0, 0, 0.1)), cp + d * 0.32 + Vector((0, 0, 0.06))], 0.018, alu, 8)
    w = cp + d * 0.32
    m.cylinder(0.025, 0.03, (w.x, w.y, MF + 0.03), blk, segments=12)
tube(m, [cp + Vector((0, 0, 0.1)), cp + Vector((0, 0, 0.44))], 0.025, alu, 12)
m.box((0.5, 0.5, 0.08), (cp.x, cp.y, MF + 0.48), fabric, yaw=yaw, bevel=0.03)
bk = cp - rad * 0.24
m.box((0.05, 0.46, 0.55), (bk.x, bk.y, MF + 0.86), fabric, yaw=yaw, bevel=0.02)
for sd in (-1, 1):
    a_ = cp + tan * sd * 0.26
    tube(m, [a_ + Vector((0, 0, 0.5)), a_ + Vector((0, 0, 0.68))], 0.015, blk, 8)
    tube(m, [a_ + Vector((0, 0, 0.68)), a_ + rad * 0.2 + Vector((0, 0, 0.68))], 0.015, blk, 8)
m.build(col, uv_scale=1.0, smooth_angle=35)

# ---- four white stage speakers on white subwoofers, bay corners, inward -------
scn = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()
def flank(a_from, r, z, direction):
    """bearing of the pipe flank met going from a_from in `direction` (+1 up, -1 down) at radius r"""
    a = a_from
    for k in range(215):
        a2 = a + direction * 0.1
        p = P(a, r, z)
        q = P(a2, r, z)
        h, l, n, i, ob, _ = scn.ray_cast(dg, p, (q - p).normalized(), distance=(q - p).length)
        if h and ob.name.startswith('Airship'):
            return a
        a = a2
    return a
def window_r(a, z=MF + 0.8):
    h, l, n, i, ob, _ = scn.ray_cast(dg, P(a, 20, z), Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)), distance=15)
    return math.hypot(l.x - CX, l.y - CY) if h else 29.0

centre = P(C, 22.0)
spk = []
for k, (side, rsel) in enumerate(((-1, 'in'), (1, 'in'), (-1, 'out'), (1, 'out'))):
    rw = window_r(C + side * 14)
    r = 17.2 if rsel == 'in' else min(rw - 0.75, 26.4)
    af = flank(C, r, MF + 0.9, side)
    nm = 'Studio - Speaker %d' % (k + 1)
    root, ext = G.import_parts(INC + 'subwoofer_stage_speaker.glb', None, nm + ' Sub', col,
                               'Subwoofer Stage Speaker by Eveston (Sketchfab), CC-BY-4.0')
    s = 0.55 / ext.z
    a = af - side * math.degrees((max(ext.x, ext.y) * s * 0.6 + 0.06) / r)
    q = P(a, r)
    face = math.atan2(centre.y - q.y, centre.x - q.x)
    root.matrix_world = Matrix.Translation((q.x, q.y, MF)) @ Matrix.Rotation(face - math.pi / 2, 4, 'Z') @ Matrix.Scale(s, 4)
    whiten(root, white)
    root, ext = G.import_parts(INC + 'stage_speaker_-_black.glb', None, nm, col,
                               'Stage Speaker - black by Sousinho (Sketchfab), CC-BY-4.0')
    s = 1.15 / ext.z
    half = max(ext.x, ext.y) * s * 0.72
    a = af - side * math.degrees((half + 0.06) / r)
    q = P(a, r)
    face = math.atan2(centre.y - q.y, centre.x - q.x)
    root.matrix_world = Matrix.Translation((q.x, q.y, MF + 0.55)) @ Matrix.Rotation(face - math.pi / 2, 4, 'Z') @ Matrix.Scale(s, 4)
    whiten(root, white)
    bpy.context.view_layer.update()
    spk.append((q, nm))
R['speakers'] = [(round(math.degrees(math.atan2(p.y - CY, p.x - CX)) % 360, 1), round(math.hypot(p.x - CX, p.y - CY), 1)) for p, _ in spk]

# ---- mic stands (studio_i25) and lazy white cables to the sound board ---------
piano = bpy.data.objects['Studio - Grand Piano']
drums = bpy.data.objects['Studio - Drum Kit']
pc = sum(pts(piano), Vector()) / len(pts(piano))
drc = sum(pts(drums), Vector()) / len(pts(drums))
stands = [('Vocal', P(C, 22.3), 1.5, -rad), ('Piano', pc + (P(C, 20.5) - pc).normalized() * 1.2, 1.3, None),
          ('Drums', drc + (P(C, 20.5) - drc).normalized() * 1.05, 1.6, None)]
m = L.Mesh('Studio - Mic Stands')
bases = []
for label, b, h, look in stands:
    base = Vector((b.x, b.y, MF))
    tgt = pc if label == 'Piano' else drc if label == 'Drums' else base + look
    d = Vector((tgt.x - base.x, tgt.y - base.y, 0)).normalized()
    hub = base + Vector((0, 0, 0.32))
    for k in range(3):
        t = 2 * math.pi * k / 3 + 0.5
        f = base + Vector((math.cos(t) * 0.34, math.sin(t) * 0.34, 0.012))
        tube(m, [hub, f], 0.009, blk, 8)
        m.cylinder(0.012, 0.012, (f.x, f.y, MF + 0.006), blk, segments=8)
    tube(m, [hub - Vector((0, 0, 0.02)), hub + Vector((0, 0, 0.55))], 0.013, blk, 12)
    top = base + Vector((0, 0, h))
    tube(m, [hub + Vector((0, 0, 0.55)), top], 0.009, steel, 10)
    m.cylinder(0.022, 0.05, (top.x, top.y, top.z), blk, segments=16)
    e = top + d * 0.62 + Vector((0, 0, 0.22))
    tail = top - d * 0.26 - Vector((0, 0, 0.1))
    tube(m, [tail, e], 0.008, blk, 8)
    m.cylinder(0.03, 0.07, (tail.x, tail.y, tail.z), blk, segments=16)
    md = (d - Vector((0, 0, 0.45))).normalized()
    m0 = e + md * 0.03
    tube(m, [m0 + md * (0.16 * k / 10) for k in range(11)], 0.02, blk, 16)
    g = m0 + md * 0.19
    before = m._begin()
    rings = []
    for rr, zz in ((0.0, -0.03), (0.018, -0.028), (0.026, -0.018), (0.03, 0), (0.026, 0.018), (0.018, 0.028), (0.0, 0.03)):
        rings.append([m.bm.verts.new(g + Vector((rr * math.cos(2 * math.pi * k2 / 20), rr * math.sin(2 * math.pi * k2 / 20), zz))) for k2 in range(20)])
    for i2 in range(len(rings) - 1):
        a2_, b2_ = rings[i2], rings[i2 + 1]
        for k2 in range(20):
            j2 = (k2 + 1) % 20
            try:
                m.bm.faces.new((a2_[k2], b2_[k2], b2_[j2], a2_[j2]))
            except ValueError:
                pass
    m._finish(before, grille)
    bases.append(base)
m.build(col, uv_scale=1.0, smooth_angle=40)

random.seed(20)
m = L.Mesh('Studio - Cables')
mixer = bpy.data.objects['Studio - Mixer']
MV = pts(mixer)
mc = sum(MV, Vector()) / len(MV)
mix_back = mc + rad * 0.20
mix_back.z = max(v.z for v in MV) - 0.02
leg = dc - tan * 0.9 - rad * 0.3
sources = bases + [p for p, _ in spk]
for k, src in enumerate(sources):
    a = Vector((src.x, src.y, MF + 0.007))
    b = Vector((leg.x, leg.y, MF + 0.007)) + tan * random.uniform(-0.05, 0.05)
    n = 7
    ctrl = [a]
    side = Vector((-(b - a).y, (b - a).x, 0)).normalized()
    for i in range(1, n):
        t = i / n
        p = a.lerp(b, t) + side * random.uniform(-0.55, 0.55) * math.sin(t * math.pi) + (b - a).normalized() * random.uniform(-0.2, 0.2)
        p.z = MF + 0.007
        ctrl.append(p)
    ctrl.append(b)
    P_ = [ctrl[0]] + ctrl + [ctrl[-1]]
    path = []
    for i in range(1, len(P_) - 2):
        p0, p1, p2, p3 = P_[i - 1], P_[i], P_[i + 1], P_[i + 2]
        for k in range(10):
            t = k / 10; t2 = t * t; t3 = t2 * t
            path.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    path = path + [Vector((b.x, b.y, MF + 0.3)), Vector((b.x, b.y, dtop - 0.02)), Vector((b.x, b.y, dtop + 0.01)), mix_back + tan * random.uniform(-0.12, 0.12)]
    tube(m, path, 0.0045, cablem, 8)
m.build(col, uv_scale=1.0, smooth_angle=45)

# ---- lights (the bay's own were lost with the old master) ----------------------
for i, dr in enumerate((23.4, 27.4)):
    L.light('MF Studio Ambient %d' % (i + 1), 'AREA', P(C, dr, -9.47), 130, col,
            color=(1.0, 0.92, 0.82), size=3.2)

R['studio'] = {'bay': C, 'piano': 331.0, 'drums': 343.5, 'pipes': [315.0, 360.0], 'desk': DR}
bpy.context.view_layer.update()
with open(ROOT + 'recovery_review/studio_xa20.json', 'w') as f:
    json.dump(R, f, indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT + 'AirShip - Structural Complete.blend')
print('STUDIO XA20 OK', json.dumps(R['studio']))