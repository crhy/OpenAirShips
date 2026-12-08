"""Second batch of geometry builders for the open-plan main floor.

Same conventions as op_furniture.py: no bpy, metres, Z up, and `m` is an accumulator
exposing only box / cylinder / prism / sector. Remember that m.box centres the box on
`center`, so anything standing on a floor at z has its centre at z + height / 2.
"""
import math

from mathutils import Vector

C = Vector((0.923723, 0.925320, 0.0))


def _local(center, yaw, dx, dy):
    """World point for a local offset (dx along local X, dy along local Y) about center."""
    c, s = math.cos(yaw), math.sin(yaw)
    return (center[0] + dx * c - dy * s, center[1] + dx * s + dy * c)


def dining_table(m, mats, center, yaw, length=4.8, width=1.25, height=0.74):
    """Long table: 60 mm top slab on two inset slab legs."""
    cz = center[2]
    m.box((length, width, 0.06), (center[0], center[1], cz + height - 0.03), mats['table_top'],
          yaw=yaw, bevel=0.02)
    leg_h = height - 0.06
    for sign in (-1, 1):
        x, y = _local(center, yaw, sign * (length * 0.5 - 0.6), 0.0)
        m.box((0.08, width, leg_h), (x, y, cz + leg_h * 0.5), mats['table_base'], yaw=yaw)


def bench(m, mats, center, yaw, length=3.0, depth=0.42, height=0.45):
    """Backless bench: a 70 mm seat slab on two inset slab legs."""
    cz = center[2]
    m.box((length, depth, 0.07), (center[0], center[1], cz + height - 0.035), mats['bench_top'],
          yaw=yaw, bevel=0.012)
    leg_h = height - 0.07
    for sign in (-1, 1):
        x, y = _local(center, yaw, sign * (length * 0.5 - 0.35), 0.0)
        m.box((0.06, depth, leg_h), (x, y, cz + leg_h * 0.5), mats['bench_base'], yaw=yaw)


def _counter(m, mats, center, yaw, length, depth, height):
    """Shared body for the kitchen island and the bar: inset carcass, stone top, toe-kick."""
    cz = center[2]
    body_h = height - 0.04
    m.box((length - 0.12, depth - 0.12, body_h), (center[0], center[1], cz + body_h * 0.5),
          mats['cabinet'], yaw=yaw)
    m.box((length, depth, 0.04), (center[0], center[1], cz + height - 0.02), mats['stone'],
          yaw=yaw, bevel=0.01)
    m.box((length - 0.4, depth - 0.4, 0.10), (center[0], center[1], cz + 0.05), mats['shadow'], yaw=yaw)


def kitchen_island(m, mats, center, yaw, length=4.2, depth=1.15, height=0.92):
    """Monolithic kitchen island: inset carcass under a stone worktop, with a toe-kick."""
    _counter(m, mats, center, yaw, length, depth, height)


def bar_counter(m, mats, center, yaw, length=3.6, depth=0.70, height=1.06):
    """Bar counter built like the island, plus a foot rail on the approach side."""
    _counter(m, mats, center, yaw, length, depth, height)
    cz = center[2]
    x, y = _local(center, yaw, 0.0, -(depth * 0.5 + 0.16))
    m.cylinder(0.025, length, (x, y, cz + 0.18), mats['rail_metal'],
               segments=16, axis=(math.cos(yaw), math.sin(yaw), 0.0))


def media_slab(m, mats, center, yaw, width=3.4, screen_diag_in=110, lift=0.55):
    """Freestanding television: low console, 16:9 screen lifted clear of it, slim surround."""
    cz = center[2]
    diag_m = screen_diag_in * 0.0254
    screen_w = diag_m * 16 / math.sqrt(16 ** 2 + 9 ** 2)
    screen_h = screen_w * 9 / 16
    m.box((width, 0.42, 0.34), (center[0], center[1], cz + 0.17), mats['cabinet'], yaw=yaw)
    m.box((screen_w, 0.04, screen_h), (center[0], center[1], cz + lift + screen_h * 0.5),
          mats['screen'], yaw=yaw)
    x, y = _local(center, yaw, 0.0, 0.03)
    m.box((screen_w + 0.04, 0.02, screen_h + 0.04), (x, y, cz + lift + screen_h * 0.5),
          mats['rail_metal'], yaw=yaw)


def vanity(m, mats, center, yaw, width=1.8, depth=0.55, height=0.78):
    """Wall-less makeup vanity: desk slab on two slab legs, with a standing mirror behind."""
    cz = center[2]
    m.box((width, depth, 0.04), (center[0], center[1], cz + height - 0.02), mats['table_top'],
          yaw=yaw, bevel=0.01)
    leg_h = height - 0.04
    for sign in (-1, 1):
        x, y = _local(center, yaw, sign * (width * 0.5 - 0.12), 0.0)
        m.box((0.04, depth, leg_h), (x, y, cz + leg_h * 0.5), mats['table_base'], yaw=yaw)
    mx, my = _local(center, yaw, 0.0, depth * 0.5 - 0.06)
    m.box((width * 0.55, 0.03, 1.0), (mx, my, cz + height + 0.02 + 0.5), mats['mirror'], yaw=yaw)


def planter(m, mats, center, radius=0.55, height=0.62):
    """Cylindrical planter with a recessed soil disc below the rim."""
    cz = center[2]
    m.cylinder(radius, height, (center[0], center[1], cz + height * 0.5), mats['cabinet'], segments=28)
    m.cylinder(radius - 0.05, 0.04, (center[0], center[1], cz + height - 0.06 - 0.02),
               mats['shadow'], segments=28)
