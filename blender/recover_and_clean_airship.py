import bpy
from pathlib import Path

OUTPUT = Path("/media/rhy/data/OpenAirShipsBlender/AirShip - Recovered Clean.blend")


def rename_object(old_name, new_name, mesh_name=None):
    obj = bpy.data.objects.get(old_name)
    if obj is None:
        raise RuntimeError(f"Expected object not found: {old_name}")
    obj.name = new_name
    if mesh_name and obj.data:
        obj.data.name = mesh_name
    return obj


def new_child(parent, name, color_tag):
    collection = bpy.data.collections.get(name)
    if collection is None:
        collection = bpy.data.collections.new(name)
    if collection.name not in parent.children:
        parent.children.link(collection)
    collection.color_tag = color_tag
    return collection


def move_to(obj, target):
    for collection in list(obj.users_collection):
        collection.objects.unlink(obj)
    target.objects.link(obj)


scene = bpy.context.scene
root = scene.collection

# Reuse the existing AirShip collection as the clean hierarchy root.
airship = bpy.data.collections.get("AirShip")
if airship is None:
    raise RuntimeError("Expected AirShip collection not found")
airship.name = "Airship"
airship.color_tag = "COLOR_05"

exterior = new_child(airship, "01 - Exterior Assembly", "COLOR_01")
architecture = new_child(airship, "02 - Interior Architecture", "COLOR_02")
furnishings = new_child(airship, "03 - Furnishings", "COLOR_03")
characters = new_child(airship, "04 - Characters", "COLOR_04")
lighting = new_child(airship, "05 - Lighting", "COLOR_06")

reference = new_child(root, "Reference & Construction", "COLOR_08")
procedural = new_child(reference, "Procedural Stair Studies", "COLOR_07")
placeholders = new_child(reference, "Empty Placeholders", "COLOR_08")

# Complete airship and the three visible central stair assemblies.
complete = rename_object("Cylinder", "Airship - Complete Exterior", "Airship - Complete Exterior Mesh")
stair_main = rename_object("Cylinder.009", "Central Staircase - Main Spiral", "Central Staircase - Main Spiral Mesh")
stair_a = rename_object("Cylinder.008", "Central Staircase - Curved Segment A", "Central Staircase - Curved Segment A Mesh")
stair_b = rename_object("Cylinder.010", "Central Staircase - Curved Segment B", "Central Staircase - Curved Segment B Mesh")
move_to(complete, exterior)
for obj in (stair_main, stair_a, stair_b):
    move_to(obj, architecture)

# Furnishings: normalize imported/vendor-style names without changing geometry.
furniture_names = {
    "Sofa_01": ("Sofa", "Sofa Mesh"),
    "Deck Chair": ("Deck Chair 01", "Deck Chair 01 Mesh"),
    "Deck Chair.001": ("Deck Chair 02", "Deck Chair 02 Mesh"),
    "Deck Chair.002": ("Deck Chair 03", "Deck Chair 03 Mesh"),
    "treasure_chest_bottom": ("Treasure Chest", "Treasure Chest Mesh"),
    "Chandelier_03": ("Chandelier", "Chandelier Mesh"),
    "GothicBed_01": ("Gothic Bed", "Gothic Bed Mesh"),
    "CoffeeTable_01": ("Coffee Table", "Coffee Table Mesh"),
}
for old, (new, mesh) in furniture_names.items():
    move_to(rename_object(old, new, mesh), furnishings)

# Character labels now use one predictable Character - Name (Placement) pattern.
character_names = {
    "Mei Statue": "Character - Mei (Statue)",
    "Sophia Bedroom": "Character - Sophia (Bedroom)",
    "Sophia Sun Deck": "Character - Sophia (Sun Deck)",
    "Deck Aya": "Character - Aya (Sun Deck)",
    "Aya Bedroom": "Character - Aya (Bedroom)",
    "Nathan on Bed": "Character - Nathan (On Bed)",
}
for old, new in character_names.items():
    move_to(rename_object(old, new, f"{new} Mesh"), characters)

move_to(rename_object("Sun", "Light - Sun"), lighting)
move_to(rename_object("Point", "Light - Sun Deck Point"), lighting)

# Keep the zero-geometry mesh, but make its status explicit.
move_to(rename_object("Circle", "Placeholder - Empty Mesh", "Placeholder - Empty Mesh Data"), placeholders)

# These two 384-element arrays and their object-offset controllers are preserved
# as construction studies. Their transforms and modifier relationships are untouched.
study_a = rename_object("Circle.006", "Stair Study - Procedural Helix A", "Stair Study - Source Block A")
study_b = rename_object("Circle.008", "Stair Study - Procedural Helix B", "Stair Study - Source Block B")
controller_a = rename_object("Empty.004", "Stair Study - Array Controller A")
controller_b = rename_object("Empty.005", "Stair Study - Array Controller B")
for obj in (study_a, study_b, controller_a, controller_b):
    move_to(obj, procedural)

# The imported spiral-stair source asset is ~2.3 km from the airship, so retain it
# under Reference rather than treating it as installed architecture.
stair_asset = bpy.data.collections.get("Modern Spiral Stairs #04")
if stair_asset is None:
    raise RuntimeError("Expected spiral-stair source collection not found")
stair_asset.name = "Reference - Modern Spiral Stair Asset"
stair_asset.color_tag = "COLOR_07"
for parent in (root, airship, reference):
    if stair_asset.name in parent.children:
        parent.children.unlink(stair_asset)
reference.children.link(stair_asset)
rename_object("stairs.004", "Modern Spiral Stair - Mesh", "Modern Spiral Stair - Mesh Data")
rename_object("Modern Spiral Stairs #04", "Modern Spiral Stair - Asset Root")

export = bpy.data.collections.get("Export")
if export is not None:
    export.name = "Export - Empty"
    export.color_tag = "COLOR_08"

# Embed recovery provenance in the file itself.
scene["recovery_source"] = "air ship 30-11-24.blend"
scene["recovery_date"] = "2026-09-14"
scene["recovery_note"] = "Recovered after crash; hierarchy and labels cleaned without deleting or transforming model data."

notes = bpy.data.texts.get("RECOVERY_NOTES") or bpy.data.texts.new("RECOVERY_NOTES")
notes.clear()
notes.write(
    "Recovered 2026-09-14 from air ship 30-11-24.blend.\n"
    "The prior work session ended before any model edit was saved.\n"
    "This copy reorganizes linked scene objects and applies conservative labels only.\n"
    "No geometry, transforms, modifiers, materials, or unlinked datablocks were deleted.\n"
    "Saved by Blender 5.2 LTS; the untouched source remains in Blender 4.02 format.\n"
)

# The source has automatic packing enabled but also contains missing external image
# paths. Disable auto-pack for this copy so saving does not disturb those references.
bpy.data.use_autopack = False

# Blender normally drops unused material datablocks on save. The source contains two,
# so retain them explicitly as part of the non-destructive recovery.
for material in bpy.data.materials:
    if material.users == 0:
        material.use_fake_user = True

bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT), check_existing=False)
print(f"OAS_SAVED {OUTPUT}")
