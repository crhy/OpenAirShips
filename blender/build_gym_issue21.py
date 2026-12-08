"""Issue #21 - workout bay on the main floor: blue tumbling pad, heavy bag,
weight station, pull-up bars, free weights, and a one-lane lap pool spanning
most of the bay."""
import bpy, math, json, sys
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
import openplan_lib as O
CX,CY=0.923723,0.925320
Z=O.FIN; MC=-9.17
C=67.5
R={}
white = L.solid_mat('Gym - White', (0.95,0.95,0.94,1), roughness=0.20, coat=0.5)
steel = L.solid_mat('Gym - Steel', (0.78,0.79,0.81,1), roughness=0.22, metallic=1.0)
blue  = L.solid_mat('Gym - Tumbling Pad', (0.10,0.30,0.62,1), roughness=0.72)
dark  = L.solid_mat('Gym - Matte Black', (0.08,0.08,0.09,1), roughness=0.60)
water = L.solid_mat('Gym - Pool Water', (0.05,0.34,0.44,1), roughness=0.03, coat=1.0,
                    emission=(0.05,0.30,0.40,1), strength=0.18)
tile  = L.solid_mat('Gym - Pool Tile', (0.90,0.93,0.94,1), roughness=0.14, coat=0.7)
leather=L.solid_mat('Gym - Bag Leather', (0.14,0.14,0.15,1), roughness=0.55)

col=None
for c in bpy.data.collections:
    if c.name.endswith('Dressing and Vanity'): col=c; break
if col is None: col=bpy.context.scene.collection
for nm in list(bpy.data.objects.keys()):
    o=bpy.data.objects.get(nm)
    if o is None or o.parent is not None: continue
    if nm.startswith('Dressing - ') or nm=='Dressing and Vanity' or 'Dressing Joinery' in nm:
        if o.get('polyhaven_asset'): L.remove_hierarchy(nm)
        else: bpy.data.objects.remove(o, do_unlink=True)
col.name='10 - Work Out Bay'
def P(a,r,z=Z): return L.P(a,r,z)

m=L.Mesh('Gym - Build')
# ---- one lane lap pool along most of the bay, raised with a tiled surround --
PA0, PA1 = C-12.5, C+12.5
m.sector(PA0, PA1, 26.30, 28.60, Z, Z+1.05, tile, step_deg=0.5)
m.sector(PA0+0.5, PA1-0.5, 26.60, 28.30, Z+0.18, Z+0.98, dark, step_deg=0.5)
m.sector(PA0+0.5, PA1-0.5, 26.62, 28.28, Z+0.92, Z+0.95, water, step_deg=0.5)
for a in (PA0+0.4, PA1-0.4):
    q=P(a, 27.45)
    m.box((0.10,1.80,0.10),(q[0],q[1],Z+1.14), steel, yaw=math.radians(a))
    for s in (-1,1):
        qq=P(a, 27.45+s*0.80)
        m.cylinder(0.035,0.36,(qq[0],qq[1],Z+1.05+0.18), steel, segments=12)
# lane rope
for i in range(22):
    a=PA0+0.8+i*((PA1-PA0-1.6)/21.0)
    q=P(a, 27.45)
    m.cylinder(0.05,0.05,(q[0],q[1],Z+0.96), blue if i%2 else white, segments=14)

# ---- blue tumbling pad ------------------------------------------------------
m.sector(C-9.0, C+9.0, 21.8, 24.6, Z, Z+0.09, blue, step_deg=0.5)

# ---- weight station ---------------------------------------------------------
wa, wr = C+8.5, 23.4
q=P(wa,wr); yy=math.radians(wa)
for s in (-1,1):
    qq=P(wa+s*1.3, wr)
    m.box((0.10,0.10,2.30),(qq[0],qq[1],Z+1.15), steel, yaw=yy)
m.box((2.60,0.10,0.10),(q[0],q[1],Z+2.28), steel, yaw=yy)          # pull-up bar
m.box((1.40,0.10,0.10),(q[0],q[1],Z+2.05), steel, yaw=yy)
bq=P(wa, wr+0.55)
m.box((1.10,0.46,0.16),(bq[0],bq[1],Z+0.46), dark, yaw=yy, bevel=0.03)   # bench
for u in (-0.38,0.38):
    bb=P(wa+u*2.0, wr+0.55)
    m.box((0.12,0.40,0.42),(bb[0],bb[1],Z+0.21), steel, yaw=yy)
for i in range(6):                                                  # weight stack
    sq=P(wa-0.9, wr-0.30)
    m.box((0.52,0.34,0.06),(sq[0],sq[1],Z+0.20+i*0.075), dark, yaw=yy)

# ---- free weights rack ------------------------------------------------------
ra, rr = C-8.5, 23.2
m.sector(ra-1.8, ra+1.8, rr-0.32, rr+0.32, Z, Z+0.10, steel, step_deg=0.5)
m.sector(ra-1.8, ra+1.8, rr-0.30, rr+0.30, Z+0.52, Z+0.60, steel, step_deg=0.5)
for i in range(7):
    a=ra-1.5+i*0.5
    for lvl,rad in ((0.72,0.11),(0.20,0.14)):
        q=P(a, rr)
        m.cylinder(rad,0.07,(q[0],q[1],Z+lvl), dark, segments=18,
                   axis=(math.cos(math.radians(a)),math.sin(math.radians(a)),0))
        m.cylinder(0.022,0.34,(q[0],q[1],Z+lvl), steel, segments=10,
                   axis=(math.cos(math.radians(a)),math.sin(math.radians(a)),0))

# ---- heavy bag hanging from the ceiling ------------------------------------
ha, hr = C, 22.6
q=P(ha,hr)
m.cylinder(0.02,MC-Z-1.45,(q[0],q[1],Z+1.45+(MC-Z-1.45)/2), steel, segments=10)
m.cylinder(0.185,1.20,(q[0],q[1],Z+1.00), leather, segments=26)
m.cylinder(0.19,0.06,(q[0],q[1],Z+1.60), dark, segments=26)
m.build(col, uv_scale=1.0, smooth_angle=38)

for i,dr in enumerate((23.0,27.4)):
    L.light('MF Gym Ambient %d'%(i+1),'AREA', P(C,dr,MC-0.30), 250, col,
            color=(1.0,0.94,0.88), size=3.2)
R['gym']={'bay':C,'pool_arc':[PA0,PA1],'pad':[C-9.0,C+9.0]}
bpy.context.view_layer.update()
with open(ROOT+'recovery_review/gym.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('GYM OK', R['gym'])
