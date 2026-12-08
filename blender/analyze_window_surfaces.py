import bpy
import math
from collections import Counter, defaultdict, deque


mesh = bpy.data.objects["Airship - Complete Exterior"].data
RADIUS = 13.976
CENTER_Y = -1.4885
HALF_HEIGHT = 8.6585


def expected_radius(y):
    value = (y - CENTER_Y) / HALF_HEIGHT
    return RADIUS * math.sqrt(max(0.0, 1.0 - value * value))


def angle_delta(angle, target):
    return (angle - target + math.pi) % (2.0 * math.pi) - math.pi


for label, low_y, high_y in (("UPPER", -6.15, -4.55), ("LOWER", -7.55, -5.95)):
    histogram = Counter()
    candidates = set()
    face_depth = {}
    for polygon in mesh.polygons:
        center = polygon.center
        if not (low_y <= center.y <= high_y):
            continue
        angle = math.atan2(center.z, center.x) % (2.0 * math.pi)
        if abs(angle_delta(angle, math.radians(22.5))) > math.radians(22.0):
            continue
        radius = math.hypot(center.x, center.z)
        depth = expected_radius(center.y) - radius
        histogram[round(depth / 0.02) * 0.02] += 1
        radial = center.copy()
        radial.y = 0.0
        alignment = polygon.normal.dot(radial.normalized()) if radial.length else -1.0
        if 0.025 < depth < 1.5 and alignment > 0.75:
            candidates.add(polygon.index)
            face_depth[polygon.index] = depth

    print(label, "DEPTH_HIST")
    for depth, count in histogram.most_common(30):
        print(" BIN", round(depth, 3), count)

    vertex_faces = defaultdict(list)
    for index in candidates:
        for vertex in mesh.polygons[index].vertices:
            vertex_faces[vertex].append(index)
    adjacency = defaultdict(set)
    for faces in vertex_faces.values():
        for face in faces:
            adjacency[face].update(faces)

    unseen = set(candidates)
    groups = []
    while unseen:
        seed = unseen.pop()
        stack = [seed]
        group = [seed]
        while stack:
            current = stack.pop()
            for neighbor in adjacency[current]:
                if neighbor in unseen:
                    unseen.remove(neighbor)
                    stack.append(neighbor)
                    group.append(neighbor)
        groups.append(group)

    groups.sort(key=len, reverse=True)
    print(label, "CANDIDATE_GROUPS", len(groups))
    for group in groups[:20]:
        centers = [mesh.polygons[index].center for index in group]
        angles = [math.degrees(math.atan2(center.z, center.x) % (2.0 * math.pi)) for center in centers]
        depths = [face_depth[index] for index in group]
        print(
            " GROUP faces", len(group),
            "y", round(min(center.y for center in centers), 4), round(max(center.y for center in centers), 4),
            "angle", round(min(angles), 3), round(max(angles), 3),
            "depth", round(min(depths), 4), round(max(depths), 4), round(sum(depths) / len(depths), 4),
        )
