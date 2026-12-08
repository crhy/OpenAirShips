import bpy
import math


COLLECTION = "03 - Aerodynamic Glazing"
RADIUS = 13.976
CENTER_Y = -1.4885
HALF_HEIGHT = 8.6585

collection = bpy.data.collections.get(COLLECTION)
assert collection is not None, "Glazing collection is missing"
objects = list(collection.objects)
upper = sorted((obj for obj in objects if obj.name.startswith("Upper Deck Glass")), key=lambda obj: obj.name)
lower = sorted((obj for obj in objects if obj.name.startswith("Lower Deck Glass")), key=lambda obj: obj.name)
assert len(upper) == 8, f"Expected 8 upper panes, found {len(upper)}"
assert len(lower) == 8, f"Expected 8 lower panes, found {len(lower)}"
assert len({obj.data.as_pointer() for obj in upper}) == 1, "Upper panes do not share one master mesh"
assert len({obj.data.as_pointer() for obj in lower}) == 1, "Lower panes do not share one master mesh"

maximum_surface_error = 0.0
minimum_normal_alignment = 1.0
for obj in upper + lower:
    modifiers = [modifier for modifier in obj.modifiers if modifier.type == "SOLIDIFY"]
    assert len(modifiers) == 1
    assert math.isclose(modifiers[0].thickness, 0.04, abs_tol=1e-6)
    assert math.isclose(modifiers[0].offset, -1.0, abs_tol=1e-6)

for mesh in {upper[0].data, lower[0].data}:
    for vertex in mesh.vertices:
        x, y, z = vertex.co
        normalized = (x * x + z * z) / (RADIUS * RADIUS) + ((y - CENTER_Y) ** 2) / (HALF_HEIGHT * HALF_HEIGHT)
        maximum_surface_error = max(maximum_surface_error, abs(normalized - 1.0))
    for polygon in mesh.polygons:
        center = polygon.center
        # The outward normal of an ellipsoid follows its gradient rather than
        # the simple radial direction used for a sphere.
        expected = center.copy()
        expected.x = center.x / (RADIUS * RADIUS)
        expected.y = (center.y - CENTER_Y) / (HALF_HEIGHT * HALF_HEIGHT)
        expected.z = center.z / (RADIUS * RADIUS)
        if expected.length:
            minimum_normal_alignment = min(minimum_normal_alignment, polygon.normal.dot(expected.normalized()))

assert maximum_surface_error < 1e-5, maximum_surface_error
assert minimum_normal_alignment > 0.99, minimum_normal_alignment
assert bpy.context.scene.get("glazing_status") == "16 curved aerodynamic panes installed"

print("VALIDATION pane_count", len(objects))
print("VALIDATION scene_objects", len(bpy.context.scene.objects))
print("VALIDATION total_objects", len(bpy.data.objects))
print("VALIDATION total_meshes", len(bpy.data.meshes))
print("VALIDATION total_materials", len(bpy.data.materials))
print("VALIDATION upper_shared_mesh", upper[0].data.name)
print("VALIDATION lower_shared_mesh", lower[0].data.name)
print("VALIDATION max_ellipsoid_error", f"{maximum_surface_error:.9g}")
print("VALIDATION min_outward_normal_alignment", f"{minimum_normal_alignment:.6f}")
print("VALIDATION result PASS")
