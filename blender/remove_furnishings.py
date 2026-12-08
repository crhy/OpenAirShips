import bpy


WORKING_FILE = "/media/rhy/data/OpenAirShipsBlender/AirShip - Recovered Clean.blend"
COLLECTION_NAME = "03 - Furnishings"

collection = bpy.data.collections.get(COLLECTION_NAME)
if collection is None:
    raise RuntimeError(f"Collection not found: {COLLECTION_NAME}")

objects = list(collection.all_objects)
removed_names = [obj.name for obj in objects]
object_data = [obj.data for obj in objects if getattr(obj, "data", None) is not None]

for obj in objects:
    bpy.data.objects.remove(obj, do_unlink=True)

# Remove only datablocks that belonged to the deleted furniture and now have no users.
for data in object_data:
    if data.users != 0:
        continue
    if isinstance(data, bpy.types.Mesh):
        bpy.data.meshes.remove(data)
    elif isinstance(data, bpy.types.Curve):
        bpy.data.curves.remove(data)
    elif isinstance(data, bpy.types.Light):
        bpy.data.lights.remove(data)

bpy.data.collections.remove(collection)
bpy.context.scene["furnishings_status"] = "Removed from working model on 2026-09-14"
bpy.ops.wm.save_as_mainfile(filepath=WORKING_FILE)

print("FURNISHINGS removed", len(removed_names), sorted(removed_names))
