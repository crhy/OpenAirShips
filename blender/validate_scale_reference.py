import bpy


expected_visible = "Scale Reference - Aya (Seated, Sun Deck)"
expected_archived = {
    "Character - Mei (Statue)",
    "Character - Sophia (Bedroom)",
    "Character - Sophia (Sun Deck)",
    "Character - Aya (Bedroom)",
    "Character - Nathan (On Bed)",
}

scale_collection = bpy.data.collections.get("04 - Scale Reference")
archive = bpy.data.collections.get("Archived Character References (Hidden)")
reference = bpy.data.objects.get(expected_visible)
ship = bpy.data.objects.get("Airship - Complete Exterior")

assert scale_collection is not None
assert archive is not None
assert reference is not None
assert archive.hide_viewport and archive.hide_render
assert {obj.name for obj in archive.objects} == expected_archived
assert reference.name in {obj.name for obj in scale_collection.objects}
assert all(reference.name not in {obj.name for obj in col.objects} for col in [archive])
assert tuple(round(value, 3) for value in ship.dimensions) == (99.028, 43.292, 99.028)
assert bpy.context.scene.unit_settings.system == "METRIC"
assert bpy.context.scene.unit_settings.scale_length == 1.0

print("VALID scale reference", reference.name)
print("VALID reference dimensions", tuple(round(value, 3) for value in reference.dimensions))
print("VALID archived", len(archive.objects), sorted(obj.name for obj in archive.objects))
print("VALID hidden", archive.hide_viewport, archive.hide_render)
print("VALID ship dimensions", tuple(round(value, 3) for value in ship.dimensions))
