"""Give every main-floor zone a clear purpose and enough furniture to read as a
room: an enormous curved television on the core column facing the master suite,
a proper dressing room, a working entry, a finished kitchen, a dressed dining
room and a reading room."""
import bpy, math, json, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
import openplan_lib as O
CX,CY=0.923723,0.925320
Z=O.FIN                       # main floor finished level
CEIL=-9.17
R={'added':[]}

def M(name, fallback=(0.7,0.7,0.7,1), rough=0.5, metal=0.0, coat=0.0):
    m=bpy.data.materials.get(name)
    return m if m else L.solid_mat(name, fallback, roughness=rough, metallic=metal, coat=coat)
walnut=M('OP - Walnut'); black=M('OP - Matte Black',(0.04,0.04,0.045,1),0.62)
steel=M('OP - Brushed Stainless Steel',(0.74,0.75,0.77,1),0.26,1.0)
marble=M('OP - White Marble Tile'); screen=M('OP - Screen (off)',(0.03,0.03,0.035,1),0.28)
brass=M('OP - Bar Brass',(0.72,0.57,0.34,1),0.30,1.0)
glass=L.solid_mat('OP - Clear Panel',(0.86,0.90,0.92,1),roughness=0.05,coat=1.0)

def zone(nameend):
    for c in bpy.data.collections:
        if c.name.endswith(nameend): return c
    return bpy.context.scene.collection

def put(col, model, name, deg, r, z=None, yaw=None, **kw):
    ob=L.place(model, name, L.P(deg, r, Z if z is None else z),
               yaw=L.yaw_center(deg) if yaw is None else yaw, col=col, **kw)
    R['added'].append(name); return ob

# ---------------------------------------------------- A. the enormous television
# The brief puts the kitchen facing the master suite, which faces an enormous
# screen; mounting it on the central column satisfies both sightlines at once.
col=zone('Master Suite')
m=L.Mesh('Main Floor - Enormous Television')
m.sector(357.0, 48.0, 8.30, 8.42, Z+0.55, Z+3.05, black, step_deg=0.5)
m.sector(358.5, 46.5, 8.42, 8.46, Z+0.70, Z+2.90, screen, step_deg=0.5)
m.sector(357.0, 48.0, 8.24, 8.32, Z+0.42, Z+0.58, black, step_deg=0.5)
m.build(col, uv_scale=1.0, smooth_angle=40)
R['television']='core column, 357-48 deg, 2.35 m tall'

# ---------------------------------------------------- B. dressing room (67.5)
col=zone('Dressing and Vanity'); C=67.5
m=L.Mesh('Main Floor - Dressing Joinery')
# vanity desk with a lit mirror, backed to the core side
p=L.P(C, 23.4, Z)
m.box((1.70,0.56,0.06),(p[0],p[1],Z+0.74), walnut, yaw=math.radians(C), bevel=0.02)
for s in (-1,1):
    q=L.P(C+s*1.9, 23.4, Z)
    m.box((0.08,0.50,0.74),(q[0],q[1],Z+0.37), walnut, yaw=math.radians(C))
m.sector(C-2.6, C+2.6, 23.16, 23.20, Z+0.86, Z+2.06, M('OP - Mirror',(0.95,0.96,0.97,1),0.02,1.0), step_deg=0.5)
m.sector(C-2.8, C+2.8, 23.12, 23.16, Z+0.82, Z+2.10, brass, step_deg=0.5)
# island of drawers, and a full length mirror further round
q=L.P(C-7.0, 25.4, Z)
m.box((1.20,0.70,0.90),(q[0],q[1],Z+0.45), walnut, yaw=math.radians(C-7.0), bevel=0.02)
m.sector(C+6.0, C+9.0, 27.55, 27.60, Z+0.05, Z+2.15, M('OP - Mirror'), step_deg=0.5)
m.build(col, uv_scale=1.0, smooth_angle=40)
put(col,'Ottoman_01','Dressing - Bench', C, 24.6)
put(col,'ceramic_vase_02','Dressing - Vanity Vase', C+1.4, 23.4, Z+0.80)
put(col,'potted_plant_02','Dressing - Palm', C+11.0, 26.6)
put(col,'ArmChair_01','Dressing - Chair', C-10.5, 24.2, yaw=L.yaw_out(C-10.5))

# ---------------------------------------------------- C. arrival hall (112.5)
col=zone('Arrival'); C=112.5
m=L.Mesh('Main Floor - Arrival Joinery')
p=L.P(C, 26.9, Z)
m.box((2.40,0.50,0.06),(p[0],p[1],Z+0.86), walnut, yaw=math.radians(C), bevel=0.02)
for s in (-1,1):
    q=L.P(C+s*2.4, 26.9, Z)
    m.box((0.10,0.46,0.86),(q[0],q[1],Z+0.43), walnut, yaw=math.radians(C))
m.sector(C-3.4, C+3.4, 27.30, 27.34, Z+1.00, Z+2.20, M('OP - Mirror'), step_deg=0.5)
m.sector(C-3.6, C+3.6, 27.26, 27.30, Z+0.96, Z+2.24, brass, step_deg=0.5)
m.build(col, uv_scale=1.0, smooth_angle=40)
put(col,'GreenChair_01','Arrival - Chair A', C-5.6, 25.0, yaw=L.yaw_center(C-5.6)+0.5)
put(col,'GreenChair_01','Arrival - Chair B', C+5.6, 25.0, yaw=L.yaw_center(C+5.6)-0.5)
put(col,'side_table_01','Arrival - Side Table', C, 24.6)
put(col,'brass_vase_01','Arrival - Flowers', C, 24.6, Z+0.56)
put(col,'pachira_aquatica_01','Arrival - Palm', C+9.5, 27.0)

# ---------------------------------------------------- D. kitchen (157.5)
col=zone('Kitchen'); C=157.5
for i,d in enumerate((-4.0,-1.4,1.4,4.0)):
    put(col,'bar_chair_round_01','Kitchen - Island Stool %d'%(i+1), C+d, 23.9,
        yaw=L.yaw_center(C+d))
m=L.Mesh('Main Floor - Kitchen Breakfast Table')
p=L.P(C-9.0, 25.4, Z)
m.cylinder(0.78,0.06,(p[0],p[1],Z+0.74), walnut, segments=40)
m.cylinder(0.10,0.72,(p[0],p[1],Z+0.37), walnut, segments=20)
m.cylinder(0.42,0.05,(p[0],p[1],Z+0.03), walnut, segments=32)
m.build(col, uv_scale=1.0, smooth_angle=40)
for i,d in enumerate((-12.4,-9.0,-5.6)):
    put(col,'dining_chair_02','Kitchen - Breakfast Chair %d'%(i+1), C+d, 25.4+(0.9 if i==1 else 0.0),
        yaw=L.yaw_center(C+d))
put(col,'tea_set_01','Kitchen - Breakfast Tea', C-9.0, 25.4, Z+0.80)
put(col,'wooden_display_shelves_01','Kitchen - Dresser', C+11.0, 27.4, yaw=L.yaw_center(C+11.0))
put(col,'croissant','Kitchen - Croissants', C-8.4, 25.4, Z+0.80)

# ---------------------------------------------------- E. dining (202.5)
col=zone('Dining'); C=202.5
m=L.Mesh('Main Floor - Dining Sideboard')
p=L.P(C, 27.7, Z)
m.box((3.20,0.58,0.88),(p[0],p[1],Z+0.44), walnut, yaw=math.radians(C), bevel=0.02)
m.box((3.28,0.64,0.05),(p[0],p[1],Z+0.90), marble, yaw=math.radians(C), bevel=0.01)
m.build(col, uv_scale=1.0, smooth_angle=40)
put(col,'brass_goblets','Dining - Goblets', C-1.8, 27.7, Z+0.93)
put(col,'wine_bottles_01','Dining - Wine', C+1.8, 27.7, Z+0.93)
put(col,'antique_ceramic_vase_01','Dining - Urn', C+4.6, 27.7, Z+0.93)
put(col,'Chandelier_02','Dining - Chandelier', C, 25.2, CEIL-1.35)
put(col,'potted_plant_01','Dining - Plant', C-9.0, 27.2)

# ---------------------------------------------------- F. reading room (337.5)
col=zone('Quiet Lounge'); C=337.5
for i,d in enumerate((-8.0,-5.0,5.0,8.0)):
    put(col,'wooden_display_shelves_01','Quiet - Bookcase %d'%(i+1), C+d, 27.5,
        yaw=L.yaw_center(C+d))
    put(col,'book_encyclopedia_set_01','Quiet - Shelf Books %d'%(i+1), C+d, 27.4, Z+1.06)
put(col,'mid_century_lounge_chair','Quiet - Reading Chair B', C+2.6, 24.8,
    yaw=L.yaw_out(C+2.6)-0.4)
put(col,'side_table_tall_01','Quiet - Lamp Table', C+4.4, 25.2)
put(col,'brass_vase_02','Quiet - Reading Lamp', C+4.4, 25.2, Z+0.78)
put(col,'pachira_aquatica_01','Quiet - Palm', C-11.0, 26.8)

bpy.context.view_layer.update()
with open(ROOT+'recovery_review/main_rework.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('MAIN REWORK OK', len(R['added']))
