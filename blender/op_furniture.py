import math
from mathutils import Vector

C = Vector((0.923723, 0.925320, 0.0))


def P(angle_deg, r, z):
    """Return a Vector at polar angle (degrees, 0=+X) and radius r from C, at height z."""
    rad = math.radians(angle_deg)
    return Vector((C.x + r * math.cos(rad), C.y + r * math.sin(rad), z))


def plinth(m, mats, a0, a1, r0, r1, z_floor, height=0.30, step_deg=1.0):
    """Annular sector platform with top 20mm in plinth_top material, body in plinth_side."""
    m.sector(a0, a1, r0, r1, z_floor, z_floor + height - 0.02, mats['plinth_side'], step_deg)
    m.sector(a0, a1, r0, r1, z_floor + height - 0.02, z_floor + height, mats['plinth_top'], step_deg)


def rug(m, mats, a0, a1, r0, r1, z_floor):
    """12mm thick annular-sector rug on z_floor, material rug."""
    m.sector(a0, a1, r0, r1, z_floor, z_floor + 0.012, mats['rug'], step_deg=1.0)


def low_sofa(m, mats, center, yaw, length=3.2, depth=1.05, seat_h=0.38, back_h=0.62):
    """Low modular sofa: base, seat cushion, back cushion; all rotated by yaw about center."""
    cx, cy, cz = center
    c, s = math.cos(yaw), math.sin(yaw)

    # Base box: stands on the floor, so its centre sits half a height up
    m.box((length, depth, seat_h), (cx, cy, cz + seat_h * 0.5), mats['sofa_base'], yaw=yaw)

    # Seat cushion: inset 40mm, 60mm thick, on top of base
    cushion_len = length - 0.08
    cushion_dep = depth - 0.08
    cushion_z = cz + seat_h + 0.03
    m.box((cushion_len, cushion_dep, 0.06), (cx, cy, cushion_z), mats['sofa_fabric'],
          yaw=yaw, bevel=0.04)

    # Back cushion: along +Y local edge, thickness 0.18, height back_h
    back_z = cz + seat_h + 0.06 + back_h * 0.5
    back_y_local = depth * 0.5 - 0.09
    back_x, back_y = cx, cy
    back_x += -back_y_local * s
    back_y += back_y_local * c
    m.box((cushion_len, 0.18, back_h), (back_x, back_y, back_z), mats['sofa_fabric'],
          yaw=yaw, bevel=0.04)


def low_table(m, mats, center, size=(1.4, 0.8), height=0.32, yaw=0.0):
    """Rectangular low table: 40mm top slab on central 0.30x0.30 pedestal from floor to underside."""
    cx, cy, cz = center
    w, d = size
    top_z = cz + height
    # Top slab
    m.box((w, d, 0.04), (cx, cy, top_z - 0.02), mats['table_top'], yaw=yaw)
    # Pedestal: floor to underside of top
    ped_h = height - 0.04
    ped_z = cz + ped_h * 0.5
    m.box((0.30, 0.30, ped_h), (cx, cy, ped_z), mats['table_base'], yaw=yaw)


def platform_bed(m, mats, center, yaw, width=2.0, length=2.1):
    """King bed platform: base 0.24 high, mattress 0.28 thick inset 80mm, two pillows at head."""
    cx, cy, cz = center
    c, s = math.cos(yaw), math.sin(yaw)

    # Base: stands on the floor
    m.box((width, length, 0.24), (cx, cy, cz + 0.12), mats['bed_base'], yaw=yaw)

    # Mattress: inset 80mm, 0.28 thick, bevel 0.05
    mat_w = width - 0.16
    mat_l = length - 0.16
    mat_z = cz + 0.24 + 0.14
    m.box((mat_w, mat_l, 0.28), (cx, cy, mat_z), mats['bed_mattress'], yaw=yaw, bevel=0.05)

    # Pillows: 0.70 x 0.45 x 0.16 at head end (+Y local), bevel 0.06
    pillow_w, pillow_d, pillow_h = 0.70, 0.45, 0.16
    head_y_local = length * 0.5 - pillow_d * 0.5 - 0.08
    for i in (-1, 1):
        px_local = i * (pillow_w * 0.5 + 0.05)
        py_local = head_y_local
        px = cx + px_local * c - py_local * s
        py = cy + px_local * s + py_local * c
        pz = cz + 0.24 + 0.28 + pillow_h * 0.5
        m.box((pillow_w, pillow_d, pillow_h), (px, py, pz), mats['bed_linen'], yaw=yaw, bevel=0.06)


def clothes_rail(m, mats, center, yaw, length=2.4, height=1.85):
    """Two 60mm square posts at ends, horizontal 20mm radius cylinder between them at height."""
    cx, cy, cz = center
    c, s = math.cos(yaw), math.sin(yaw)
    half = length * 0.5

    # Posts at each end (local X axis)
    for sign in (-1, 1):
        px_local = sign * half
        py_local = 0.0
        px = cx + px_local * c - py_local * s
        py = cy + px_local * s + py_local * c
        pz = cz + height * 0.5
        m.box((0.06, 0.06, height), (px, py, pz), mats['rail_metal'], yaw=yaw)

    # Horizontal rail cylinder along local X, radius 0.02
    rail_z = cz + height
    rx = cx
    ry = cy
    m.cylinder(0.02, length, (rx, ry, rail_z), mats['rail_metal'],
               axis=(c, s, 0.0))