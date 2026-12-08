import bpy
from collections import Counter, defaultdict, deque


obj = bpy.data.objects["Airship - Complete Exterior"]
mesh = obj.data
print("HULL transform", tuple(round(x, 6) for x in obj.location), tuple(round(x, 6) for x in obj.rotation_euler), tuple(round(x, 6) for x in obj.scale))
print("HULL counts", len(mesh.vertices), len(mesh.edges), len(mesh.polygons), "materials", len(obj.material_slots))
for index, slot in enumerate(obj.material_slots):
    mat = slot.material
    print("MATERIAL", index, mat.name if mat else None, tuple(round(v, 3) for v in mat.diffuse_color) if mat else None)

material_faces = Counter(poly.material_index for poly in mesh.polygons)
print("MATERIAL_FACES", sorted(material_faces.items()))

# Find connected mesh islands via edges, then summarize each island in local space.
adjacency = defaultdict(list)
for edge in mesh.edges:
    a, b = edge.vertices
    adjacency[a].append(b)
    adjacency[b].append(a)

unseen = set(range(len(mesh.vertices)))
components = []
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
    components.append(indices)

vertex_component = {}
for component_index, indices in enumerate(components):
    for index in indices:
        vertex_component[index] = component_index

component_faces = Counter()
component_materials = defaultdict(Counter)
for poly in mesh.polygons:
    component_index = vertex_component[poly.vertices[0]]
    component_faces[component_index] += 1
    component_materials[component_index][poly.material_index] += 1

summaries = []
for component_index, indices in enumerate(components):
    coords = [mesh.vertices[index].co for index in indices]
    low = tuple(min(co[axis] for co in coords) for axis in range(3))
    high = tuple(max(co[axis] for co in coords) for axis in range(3))
    center = tuple((low[axis] + high[axis]) / 2 for axis in range(3))
    size = tuple(high[axis] - low[axis] for axis in range(3))
    summaries.append((len(indices), component_faces[component_index], component_index, center, size, low, high, dict(component_materials[component_index])))

summaries.sort(reverse=True)
print("COMPONENT_COUNT", len(summaries))
for vertex_count, face_count, component_index, center, size, low, high, materials in summaries[:100]:
    print(
        "COMPONENT", component_index,
        "verts", vertex_count,
        "faces", face_count,
        "center", tuple(round(x, 3) for x in center),
        "size", tuple(round(x, 3) for x in size),
        "bounds", tuple(round(x, 3) for x in low), tuple(round(x, 3) for x in high),
        "mats", materials,
    )
