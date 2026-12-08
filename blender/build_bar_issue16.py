"""Issue #16 - a new bar wrapped around the thrust pipe.

Floating counter cantilevered off the thrust tube with no visible support,
shelving wrapping the pipe behind it, cool-white LED glow under the counter and
every shelf, a brass foot rail round the pipe, and simplified solid-white stools.
"""
import bpy, math, json, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
import openplan_lib as O
CX,CY=0.923723,0.925320
Z=O.FIN                     # main floor finished level
PIER=270.0                  # the thrust pipe the bar wraps
R={}

# ---- materials --------------------------------------------------------------
white  = L.solid_mat('Bar - Solid White', (0.93,0.93,0.92,1), roughness=0.22, coat=0.6)
top    = L.solid_mat('Bar - Counter Top', (0.95,0.95,0.94,1), roughness=0.08, coat=0.9)
brass  = L.solid_mat('Bar - Brass Rail', (0.76,0.60,0.34,1), roughness=0.22, metallic=1.0)
led    = L.solid_mat('Bar - LED Cool White', (0.86,0.92,1.0,1), roughness=0.4,
                     emission=(0.72,0.84,1.0,1), strength=9.0)

col=None
for c in bpy.data.collections:
    if c.name.endswith('Bar Lounge'): col=c; break
if col is None: col=bpy.context.scene.collection

# ---- clear the previous bar -------------------------------------------------
removed=[]
for nm in list(bpy.data.objects.keys()):
    o=bpy.data.objects.get(nm)
    if o is None or o.parent is not None: continue
    if nm.startswith('Bar - ') and any(k in nm for k in
        ('Stool','Bottles','Glasses','Shelf','Back Bar','Shaker','Glass')):
        if o.get('polyhaven_asset'): L.remove_hierarchy(nm)
        else: bpy.data.objects.remove(o, do_unlink=True)
        removed.append(nm)
# cut the old counter out of the zone mesh
import bmesh
zm=bpy.data.objects.get('Bar Lounge')
if zm:
    OLD=L.P(247.5, 27.1, Z)
    bm=bmesh.new(); bm.from_mesh(zm.data); bm.faces.ensure_lookup_table()
    mw=zm.matrix_world
    doomed=[f for f in bm.faces
            if Vector(((mw@f.calc_center_median()).x-OLD[0],
                       (mw@f.calc_center_median()).y-OLD[1],0)).length < 2.6
            and Z-0.05 < (mw@f.calc_center_median()).z < Z+1.60]
    if doomed:
        bmesh.ops.delete(bm, geom=doomed, context='FACES')
        bm.to_mesh(zm.data); zm.data.update()
    removed.append('old counter faces: %d'%len(doomed))
    bm.free()
R['removed']=removed

# ---- geometry of the wrap ---------------------------------------------------
A0, A1 = PIER-15.0, PIER+15.0          # the bar sweeps 30 deg around the pipe
R_SHELF_IN, R_SHELF_OUT = 22.02, 22.46 # shelving hugs the pipe face (22.58)
R_CTR_IN,  R_CTR_OUT    = 20.72, 21.78 # the floating counter
TOPZ = Z + 1.06

m=L.Mesh('Bar - Floating Counter')
# counter slab, with a returned edge so it reads as a solid floating plane
m.sector(A0, A1, R_CTR_IN, R_CTR_OUT, TOPZ-0.085, TOPZ, top, step_deg=0.5)
m.sector(A0, A1, R_CTR_IN-0.03, R_CTR_IN, TOPZ-0.13, TOPZ, top, step_deg=0.5)
# concealed web tying the counter back into the thrust tube: hidden under the slab
m.sector(A0+2.0, A1-2.0, R_CTR_OUT, 22.55, TOPZ-0.085, TOPZ-0.055, white, step_deg=0.5)
# LED strip under the counter lip
m.sector(A0, A1, R_CTR_IN-0.025, R_CTR_IN+0.04, TOPZ-0.125, TOPZ-0.095, led, step_deg=0.5)
m.build(col, uv_scale=1.0, smooth_angle=30)

# ---- shelving wrapping the pipe, each tier lit ------------------------------
m=L.Mesh('Bar - Wrapped Shelving')
for k in range(4):
    z0 = Z + 0.62 + k*0.44
    m.sector(A0+1.5, A1-1.5, R_SHELF_IN, R_SHELF_OUT, z0, z0+0.04, white, step_deg=0.5)
    m.sector(A0+1.5, A1-1.5, R_SHELF_IN-0.015, R_SHELF_IN+0.03, z0-0.035, z0-0.005, led, step_deg=0.5)
# slim uprights against the pipe
for a in (A0+1.5, PIER-7.5, PIER, PIER+7.5, A1-1.5):
    p=L.P(a, R_SHELF_OUT-0.04, Z)
    m.box((0.05,0.36,2.36), (p[0],p[1], Z+1.40), white, yaw=math.radians(a))
m.build(col, uv_scale=1.0, smooth_angle=30)

# ---- brass foot rail around the pipe ---------------------------------------
m=L.Mesh('Bar - Brass Foot Rail')
m.sector(A0, A1, 21.30, 21.36, Z+0.20, Z+0.26, brass, step_deg=0.5)
for a in (A0+1.0, PIER-9.0, PIER, PIER+9.0, A1-1.0):
    p=L.P(a, 21.33, Z)
    m.box((0.05,0.05,0.23), (p[0],p[1], Z+0.115), brass, yaw=math.radians(a))
m.build(col, uv_scale=1.0, smooth_angle=30)

# ---- simplified solid white stools -----------------------------------------
def arc_shell(mm, cx, cy, yaw, r_in, r_out, z_base, half_deg, segs, mat, top_profile):
    """One smooth swept shell for the stool back, instead of discrete blocks."""
    before = mm._begin()
    ring = []
    for i in range(segs + 1):
        t = -half_deg + i * (2.0 * half_deg / segs)
        a = yaw + math.radians(180.0 + t)
        h = top_profile(t)
        ca, sa = math.cos(a), math.sin(a)
        ring.append([
            mm.bm.verts.new((cx + r_in * ca,  cy + r_in * sa,  z_base)),
            mm.bm.verts.new((cx + r_out * ca, cy + r_out * sa, z_base)),
            mm.bm.verts.new((cx + r_out * ca, cy + r_out * sa, z_base + h)),
            mm.bm.verts.new((cx + r_in * ca,  cy + r_in * sa,  z_base + h)),
        ])
    for i in range(segs):
        a, b = ring[i], ring[i + 1]
        for k in range(4):
            j = (k + 1) % 4
            try: mm.bm.faces.new((a[k], b[k], b[j], a[j]))
            except ValueError: pass
    for cap, rev in ((ring[0], True), (ring[-1], False)):
        try: mm.bm.faces.new(tuple(reversed(cap)) if rev else tuple(cap))
        except ValueError: pass
    return mm._finish(before, mat)


def stool(mm, deg, r, seat_z=0.70):
    p = L.P(deg, r, Z)
    yaw = math.radians(deg)
    cx, cy = p[0], p[1]
    mm.cylinder(0.235, 0.085, (cx, cy, Z + seat_z), white, segments=32)
    # smooth open-fronted tub back
    arc_shell(mm, cx, cy, yaw, 0.198, 0.244, Z + seat_z + 0.035, 104.0, 40, white,
              lambda t: 0.20 + 0.20 * math.cos(math.radians(t) * 0.82))
    for s1 in (-1, 1):
        for s2 in (-1, 1):
            lx = cx + 0.17 * math.cos(yaw) * s1 - 0.17 * math.sin(yaw) * s2
            ly = cy + 0.17 * math.sin(yaw) * s1 + 0.17 * math.cos(yaw) * s2
            fx = cx + 0.26 * math.cos(yaw) * s1 - 0.26 * math.sin(yaw) * s2
            fy = cy + 0.26 * math.sin(yaw) * s1 + 0.26 * math.cos(yaw) * s2
            mm.tube((lx, ly, Z + seat_z - 0.02), (fx, fy, Z), 0.018, white, segments=12)
    for s2 in (-1, 1):
        ax = cx + 0.20 * math.cos(yaw) - 0.20 * math.sin(yaw) * s2
        ay = cy + 0.20 * math.sin(yaw) + 0.20 * math.cos(yaw) * s2
        bx = cx - 0.20 * math.cos(yaw) - 0.20 * math.sin(yaw) * s2
        by = cy - 0.20 * math.sin(yaw) + 0.20 * math.cos(yaw) * s2
        mm.tube((ax, ay, Z + 0.24), (bx, by, Z + 0.24), 0.014, white, segments=10)
m=L.Mesh('Bar - Stools')
STOOLS=[PIER-12.0, PIER-7.2, PIER-2.4, PIER+2.4, PIER+7.2, PIER+12.0]
for a in STOOLS:
    stool(m, a, 20.05)
m.build(col, uv_scale=1.0, smooth_angle=52)
R['stools']=len(STOOLS)

# ---- stock the shelves ------------------------------------------------------
placed=0
for k in range(4):
    z0 = Z + 0.62 + k*0.44 + 0.04
    for i in range(9):
        a=A0+3.0+i*((A1-A0-6.0)/8.0)
        if (k+i)%4==3:
            L.place('brass_goblets','Bar - Shelf Glass %d-%d'%(k+1,i+1),
                    L.P(a, 22.24, z0), col=col)
        else:
            inc=['alsace'] if i%3==0 else (['bordeaux'] if i%3==1 else ['burgundy'])
            L.place('wine_bottles_01','Bar - Shelf Bottles %d-%d'%(k+1,i+1),
                    L.P(a, 22.24, z0), yaw=L.yaw_center(a)+0.6*i, col=col, include=inc)
        placed+=1
for i,a in enumerate((PIER-9.0, PIER+9.0)):
    L.place('brass_goblets','Bar - Counter Glasses %d'%(i+1), L.P(a, 21.25, TOPZ), col=col)
R['shelf_items']=placed

# a soft cool wash so the LEDs read
for a in (PIER-9.0, PIER, PIER+9.0):
    L.light('Bar - LED Wash %.0f'%a, 'AREA', L.P(a, 21.6, Z+1.25), 24, col,
            color=(0.80,0.88,1.0), size=1.0)
bpy.context.view_layer.update()
with open(ROOT+'recovery_review/bar_issue16.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('BAR OK', R['stools'], R['shelf_items'])
