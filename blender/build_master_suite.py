"""Master Suite (270-360 deg): palace walls and doors, king bedroom with 120" media wall and sitting area,
boutique dressing room with wardrobes, shoe wall, jewelry island and Hollywood vanity."""
import bpy
import importlib
import math
import sys

ROOT = '/media/rhy/data/OpenAirShipsBlender'
sys.path.insert(0, ROOT)
import interior_lib as L  # noqa: E402
import furniture_lib as F  # noqa: E402
importlib.reload(L)
importlib.reload(F)
from mathutils import Vector  # noqa: E402

M = L.palette()
H = L.CEIL - L.FIN
walls = L.zone('Master Suite', 'Walls & Doors')
bed_col = L.zone('Master Suite', 'Bedroom')
dress_col = L.zone('Master Suite', 'Dressing & Vanity')
light_col = L.zone('Master Suite', 'Lighting')
for c in (walls, bed_col, dress_col, light_col):
    L.clear_collection(c)

R0 = L.CORE_R - 0.05
DOOR_H = 2.7
w1, f1 = F.palace_wall(M, 'Suite Wall - Media Room Side (270)', walls, 270, R0)
w2, f2 = F.palace_wall(M, 'Suite Wall - Bedroom to Dressing (315)', walls, 315, R0, openings=[(3.0, 4.9, DOOR_H)])
w3, f3 = F.palace_wall(M, 'Suite Wall - Family Lounge Entry (360)', walls, 0, R0, openings=[(3.2, 5.2, DOOR_H)])
F.double_door(M, 'Suite Door - Bedroom to Dressing', walls, f2, 3.0, 4.9, DOOR_H, open_deg=78)
F.double_door(M, 'Suite Door - Grand Entry', walls, f3, 3.2, 5.2, DOOR_H, open_deg=12)

# ----------------------------------------------------------------------------- bedroom (frame f1: v>0 = bedroom)
BED_U, HEAD_V = 7.4, 0.12
F.rug(M, 'Bedroom - Imperial Silk Rug', bed_col, f1, BED_U - 3.0, BED_U + 3.0, 0.35, 5.6, M['rug_imperial'],
      border_mat=M['velvet_oxblood'])
F.king_bed(M, 'Bedroom - Eastern King Bed (blush velvet, pearl silk)', bed_col, f1, BED_U, HEAD_V, M['velvet_blush'],
           M['silk_sheet'], M['damask_gold'])
F.bench(M, 'Bedroom - Velvet Foot Bench', bed_col, f1, BED_U, 3.18, 1.9, 0.52, M['velvet_oxblood'])
for side, du in (('Left', -2.2), ('Right', 2.2)):
    pos = f1.p(BED_U + du, HEAD_V + 0.3)
    L.place('ClassicNightstand_01', f'Bedroom - Nightstand {side}', pos, yaw=L.yaw_facing(pos, pos + f1.v), scale=1.08,
            col=bed_col)
    lamp = L.Mesh(f'Bedroom - Crystal Table Lamp {side}')
    base = f1.p(BED_U + du, HEAD_V + 0.3, 0.756)
    lamp.cylinder(0.09, 0.03, base + Vector((0, 0, 0.015)), M['gold'], segments=24)
    lamp.cylinder(0.035, 0.42, base + Vector((0, 0, 0.24)), M['glass'], segments=16, radius_top=0.05)
    lamp.cylinder(0.012, 0.12, base + Vector((0, 0, 0.5)), M['gold'], segments=10)
    lamp.cylinder(0.24, 0.3, base + Vector((0, 0, 0.66)), M['silk_sheet'], segments=32, radius_top=0.16)
    lamp.build(bed_col, smooth_angle=50)
    L.light(f'Bedroom Lamp {side}', 'POINT', base + Vector((0, 0, 0.62)), 18, light_col, size=0.1)

# 120" media wall facing the bed (freestanding, full height)
TVW_V0, TVW_V1, TVW_U0, TVW_U1 = 6.2, 6.42, BED_U - 3.0, BED_U + 3.0
tvw = L.Mesh('Bedroom - Media Wall Core')
f1.box(tvw, TVW_U0, TVW_U1, TVW_V0, TVW_V1, 0.0, H, M['plaster'])
f1.box(tvw, TVW_U0 - 0.04, TVW_U1 + 0.04, TVW_V0 - 0.04, TVW_V1 + 0.04, 0.0, 0.12, M['ebony'])
f1.box(tvw, TVW_U0 - 0.04, TVW_U1 + 0.04, TVW_V0 - 0.05, TVW_V1 + 0.05, H - 0.22, H, M['plaster'])
f1.box(tvw, TVW_U0 - 0.05, TVW_U1 + 0.05, TVW_V0 - 0.055, TVW_V1 + 0.055, H - 0.25, H - 0.22, M['gold'])
tvw.build(bed_col)
F.fluted_panel(M, 'Bedroom - Media Wall Fluted Walnut', bed_col, f1, TVW_U0 + 0.1, TVW_U1 - 0.1, TVW_V0, -1, 0.12,
               H - 0.25, M['walnut'])
F.tv(M, 'Bedroom - 120in OLED Television', bed_col, f1, BED_U, TVW_V0 - 0.05, 1.52, 120, facing=-1)
F.media_console(M, 'Bedroom - Floating Ebony Console', bed_col, f1, BED_U, TVW_V0 - 0.05, -1, 3.4, depth=0.45,
                height=0.34, lift=0.3)
F.fluted_panel(M, 'Bedroom - Media Wall Rear Silk', bed_col, f1, TVW_U0 + 0.1, TVW_U1 - 0.1, TVW_V1, 1, 0.12, H - 0.25,
               M['silk'], flute=0.5)
pos = f1.p(BED_U, TVW_V1 + 0.32)
L.place('ClassicConsole_01', 'Bedroom - Classic Console (sitting side)', pos, yaw=L.yaw_facing(pos, pos + f1.v),
        col=bed_col)
for du, mid in ((-0.5, 'brass_vase_01'), (0.45, 'antique_ceramic_vase_01')):
    L.place(mid, f'Bedroom - Console {mid}', f1.p(BED_U + du, TVW_V1 + 0.3, 0.95), col=bed_col)

# Chandelier over the bed
ch = L.place('Chandelier_01', 'Bedroom - Crystal Chandelier', f1.p(BED_U, 1.7, H - 0.02), scale=1.45, col=bed_col)
L.light('Bedroom Chandelier Glow', 'POINT', f1.p(BED_U, 1.7, H - 0.75), 45, light_col, size=0.3)

# Sitting area by the windows (beyond the media wall)
SIT_U, SIT_V = 12.6, 9.6
F.rug(M, 'Bedroom Sitting - Ivory Rug', bed_col, f1, SIT_U - 2.1, SIT_U + 2.1, SIT_V - 2.3, SIT_V + 2.3, M['rug_cream'],
      border_mat=M['damask_gold'])
pos = f1.p(SIT_U - 1.25, SIT_V)
L.place('sofa_03', 'Bedroom Sitting - Sofa', pos, yaw=L.yaw_facing(pos, pos + f1.u), col=bed_col)
L.place('CoffeeTable_01', 'Bedroom Sitting - Coffee Table', f1.p(SIT_U, SIT_V),
        yaw=L.yaw_facing(f1.p(SIT_U, SIT_V), f1.p(SIT_U + 1, SIT_V)), col=bed_col)
for dv, nm in ((-1.55, 'A'), (1.55, 'B')):
    pos = f1.p(SIT_U + 0.4, SIT_V + dv)
    L.place('ArmChair_01', f'Bedroom Sitting - Armchair {nm}', pos, yaw=L.yaw_facing(pos, f1.p(SIT_U - 0.2, SIT_V)),
            col=bed_col)
L.place('tea_set_01', 'Bedroom Sitting - Tea Service', f1.p(SIT_U, SIT_V, 0.53), yaw=f1.yaw, scale=0.8, col=bed_col)
for u, v, mid in ((4.2, 0.5, 'potted_plant_01'), (10.6, 0.5, 'potted_plant_01'), (SIT_U - 2.6, SIT_V - 2.6, 'potted_plant_02')):
    L.place(mid, f'Bedroom - {mid} {u:.0f}', f1.p(u, v), yaw=u, scale=1.3, col=bed_col, materials={'_pot': M['brass']})

# ----------------------------------------------------------------------------- dressing (f2: v>0; f3: v<0)
F.wardrobe_run(M, 'Dressing - Wardrobe Run A (gowns & couture)', dress_col, f2, 5.5, 12.9, 0.1, 1, seed=21,
               gowns=(8.6, 10.8))
F.shoe_wall(M, 'Dressing - Illuminated Shoe Wall', dress_col, f2, 13.2, 15.4, 0.1, 1)
F.wardrobe_run(M, 'Dressing - Wardrobe Run B (tailoring)', dress_col, f3, 5.8, 10.3, -0.1, -1, seed=5)
F.vanity(M, 'Dressing - Hollywood Vanity', dress_col, f3, 12.2, -0.1, facing=-1, width=2.0)
stool = f3.p(12.2, -1.05)
L.place('Ottoman_01', 'Dressing - Vanity Stool', stool, yaw=L.yaw_facing(stool, f3.p(12.2, 0)), scale=0.72,
        col=dress_col)
for du in (-0.75, 0.75):
    L.light(f'Vanity Mirror Light {du:+.2f}', 'POINT', f3.p(12.2 + du, -0.45, 1.5), 15, light_col, size=0.08,
            color=(1.0, 0.9, 0.78), specular=0.0)
mirror_pos = f3.p(14.7, -0.12, 1.33)
L.place('ornate_mirror_01', 'Dressing - Full-length Gilded Mirror', mirror_pos,
        yaw=L.yaw_facing(mirror_pos, mirror_pos - f3.v), scale=3.0, col=dress_col)

ISL_R, ISL_A = 15.4, 337.5
isl = F.Frame(L.P(ISL_A, ISL_R), math.radians(ISL_A))
F.rug(M, 'Dressing - Ivory Rug', dress_col, isl, -2.6, 2.6, -2.0, 2.0, M['rug_cream'], border_mat=M['damask_gold'])
F.jewelry_island(M, 'Dressing - Jewelry Island', dress_col, isl, 0.0, 0.0, length=2.6, depth=1.1)
L.place('Chandelier_03', 'Dressing - Chandelier', isl.p(0, 0, H - 0.02), scale=1.25, col=dress_col)
L.light('Dressing Chandelier Glow', 'POINT', isl.p(0, 0, H - 0.8), 45, light_col, size=0.3)
win = F.Frame(L.P(ISL_A, 24.2), math.radians(ISL_A))
for dv, nm in ((-0.9, 'A'), (0.9, 'B')):
    pos = win.p(0.0, dv)
    L.place('GreenChair_01', f'Dressing - Window Chair {nm}', pos, yaw=L.yaw_facing(pos, win.p(-0.8, 0)), col=dress_col)
L.place('side_table_tall_01', 'Dressing - Window Side Table', win.p(0.25, 0), col=dress_col)
L.place('brass_vase_02', 'Dressing - Side Table Vase', win.p(0.25, 0, 0.762), col=dress_col)
L.place('potted_plant_02', 'Dressing - Plant', L.P(ISL_A + 7, 13.0), scale=1.3, col=dress_col,
        materials={'_pot': M['brass']})

# ----------------------------------------------------------------------------- drapes
for a_c, nm in ((292.5, 'Bedroom'), (337.5, 'Dressing')):
    F.drapes(M, f'{nm} - Emerald Velvet Drapes', bed_col if nm == 'Bedroom' else dress_col, a_c, 14.5,
             M['velvet_emerald'])

# ----------------------------------------------------------------------------- tour cameras
cams = L.zone('Tour Cameras')
EYE = 1.62
L.camera('Tour - Master Bedroom', f1.p(13.0, 4.6, EYE), f1.p(BED_U, 1.2, 0.9), cams, lens=18)
L.camera('Tour - Master Bedroom from Bed', f1.p(BED_U + 0.4, 1.2, 1.25), f1.p(BED_U, TVW_V0, 1.45), cams, lens=20)
L.camera('Tour - Master Sitting Area', f1.p(8.0, 11.5, EYE), f1.p(SIT_U + 1.5, SIT_V - 0.5, 0.8), cams, lens=18)
L.camera('Tour - Dressing Room', f2.p(4.4, 2.2, EYE), f2.p(11.0, 7.5, 1.1), cams, lens=16)
L.camera('Tour - Hollywood Vanity', f3.p(12.2, -3.4, 1.45), f3.p(12.2, -0.2, 1.25), cams, lens=24)

bpy.context.scene['master_suite_v1'] = True
bpy.ops.wm.save_as_mainfile(filepath=ROOT + '/AirShip - Meadow Wedding Garden.blend')
