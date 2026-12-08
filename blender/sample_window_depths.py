import bpy
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

obj = bpy.data.objects["Airship - Complete Exterior"]
depsgraph = bpy.context.evaluated_depsgraph_get()
bvh = BVHTree.FromObject(obj, depsgraph)

RADIUS = 13.976
CENTER_Y = -1.4885
HALF_HEIGHT = 8.6585

def expected_radius(y):
    q = (y - CENTER_Y) / HALF_HEIGHT
    return RADIUS * math.sqrt(max(0.0, 1.0 - q*q))

def depth(theta, y):
    radial = Vector((math.cos(theta), 0.0, math.sin(theta)))
    expected = expected_radius(y)
    origin = radial * (expected + 1.0)
    origin.y = y
    hit, _normal, _face, distance = bvh.ray_cast(origin, -radial, 30.0)
    if hit is None:
        return 30.0
    return distance - 1.0

for label, low, high in (("UPPER", -6.15, -4.45), ("LOWER", -7.60, -5.85)):
    print("\n" + label)
    rows = 35
    cols = 90
    for row in range(rows):
        y = high + (low-high) * row/(rows-1)
        values = []
        for col in range(cols):
            theta = math.radians(45.0 * col/(cols-1))
            d = depth(theta, y)
            values.append("#" if d > 0.45 else ("+" if d > 0.18 else "."))
        print(f"{y:7.3f} {''.join(values)}")

print("\nUPPER MID SIDE DEPTHS")
for degrees in [x * 0.25 for x in range(0, 25)]:
    print(f"{degrees:5.2f} {depth(math.radians(degrees), -5.35):.6f}")
print("\nUPPER VERTICAL DEPTHS AT CENTER")
for y_index in range(0, 41):
    y = -4.70 - 0.04 * y_index
    print(f"{y:7.3f} {depth(math.radians(22.5), y):.6f}")
