import bpy
from array import array
from collections import defaultdict


obj = bpy.data.objects["Airship - Complete Exterior"]
mesh = obj.data

edge_faces = array("B", [0]) * len(mesh.edges)
# edge_keys are vertex pairs, so create a compact lookup once.
edge_lookup = {tuple(sorted(edge.vertices)): edge.index for edge in mesh.edges}
for poly in mesh.polygons:
    count = len(poly.vertices)
    for index in range(count):
        key = tuple(sorted((poly.vertices[index], poly.vertices[(index + 1) % count])))
        edge_faces[edge_lookup[key]] = min(255, edge_faces[edge_lookup[key]] + 1)

boundary_edges = [edge for edge in mesh.edges if edge_faces[edge.index] == 1]
print("BOUNDARY edge_count", len(boundary_edges))

adjacency = defaultdict(list)
for edge in boundary_edges:
    a, b = edge.vertices
    adjacency[a].append(b)
    adjacency[b].append(a)

unseen = set(adjacency)
loops = []
while unseen:
    seed = unseen.pop()
    stack = [seed]
    indices = [seed]
    while stack:
        current = stack.pop()
        for neighbor in adjacency[current]:
            if neighbor in unseen:
                unseen.remove(neighbor)
                stack.append(neighbor)
                indices.append(neighbor)
    loops.append(indices)

summaries = []
for indices in loops:
    coords = [mesh.vertices[index].co for index in indices]
    low = tuple(min(co[axis] for co in coords) for axis in range(3))
    high = tuple(max(co[axis] for co in coords) for axis in range(3))
    center = tuple((low[axis] + high[axis]) / 2 for axis in range(3))
    size = tuple(high[axis] - low[axis] for axis in range(3))
    radius = (center[0] ** 2 + center[2] ** 2) ** 0.5
    summaries.append((len(indices), radius, center, size, low, high))

summaries.sort(reverse=True)
print("BOUNDARY groups", len(summaries))
for count, radius, center, size, low, high in summaries[:200]:
    print(
        "BOUNDARY", count,
        "radius", round(radius, 3),
        "center", tuple(round(value, 3) for value in center),
        "size", tuple(round(value, 3) for value in size),
        "bounds", tuple(round(value, 3) for value in low), tuple(round(value, 3) for value in high),
    )
