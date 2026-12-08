import bpy
import math
from collections import Counter, defaultdict


mesh = bpy.data.objects["Airship - Complete Exterior"].data

y_counts = Counter()
samples = defaultdict(list)
angle_counts = Counter()
for vertex in mesh.vertices:
    x, y, z = vertex.co
    radius = math.hypot(x, z)
    if radius < 8.0 or not (-10.5 < y < 0.5):
        continue
    y_key = round(y, 3)
    y_counts[y_key] += 1
    samples[y_key].append(radius)
    angle = math.degrees(math.atan2(z, x)) % 360.0
    angle_counts[round(angle, 1)] += 1

print("Y_LEVELS")
for y, count in y_counts.most_common(120):
    radii = samples[y]
    print("Y", y, "count", count, "rmin", round(min(radii), 3), "rmax", round(max(radii), 3), "ravg", round(sum(radii) / len(radii), 3))

print("ANGLES")
for angle, count in angle_counts.most_common(80):
    print("ANGLE", angle, "count", count)

# Radial envelope in 0.25-local-unit vertical bins.
envelope = defaultdict(list)
for vertex in mesh.vertices:
    x, y, z = vertex.co
    radius = math.hypot(x, z)
    if radius >= 8.0 and -10.5 <= y <= 0.5:
        envelope[round(y * 4) / 4].append(radius)
print("ENVELOPE")
for y in sorted(envelope):
    values = sorted(envelope[y])
    print("ENV", y, "n", len(values), "p50", round(values[len(values)//2], 3), "p95", round(values[int(len(values)*.95)], 3), "max", round(values[-1], 3))
