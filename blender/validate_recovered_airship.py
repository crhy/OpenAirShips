import bpy
import os


def print_collection(collection, depth=0):
    print("  " * depth + f"COLLECTION {collection.name} ({len(collection.objects)} direct objects)")
    for obj in collection.objects:
        print("  " * (depth + 1) + f"{obj.type}: {obj.name}")
    for child in collection.children:
        print_collection(child, depth + 1)


print(f"VALIDATE counts objects={len(bpy.data.objects)} meshes={len(bpy.data.meshes)} materials={len(bpy.data.materials)}")
print_collection(bpy.context.scene.collection)

missing = []
for image in bpy.data.images:
    if image.source == "FILE" and image.packed_file is None:
        absolute = bpy.path.abspath(image.filepath, library=image.library)
        if not os.path.exists(absolute):
            missing.append((image.name, image.filepath))
print(f"VALIDATE missing_external_images={len(missing)}")
for name, path in missing:
    print(f"MISSING {name}: {path}")

print(f"VALIDATE recovery_note={bpy.context.scene.get('recovery_note')}")
