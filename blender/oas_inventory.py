import bpy
import json


def rounded(values, digits=4):
    return [round(float(v), digits) for v in values]


def object_record(obj):
    record = {
        "name": obj.name,
        "type": obj.type,
        "linked": obj.name in bpy.context.scene.objects,
        "collections": [collection.name for collection in obj.users_collection],
        "parent": obj.parent.name if obj.parent else None,
        "location": rounded(obj.location),
        "rotation": rounded(obj.rotation_euler),
        "scale": rounded(obj.scale),
        "dimensions": rounded(obj.dimensions),
        "hidden_viewport": obj.hide_viewport,
        "hidden_render": obj.hide_render,
    }
    if obj.type == "MESH":
        mesh = obj.data
        record.update(
            {
                "mesh": mesh.name,
                "vertices": len(mesh.vertices),
                "edges": len(mesh.edges),
                "polygons": len(mesh.polygons),
                "materials": [slot.material.name if slot.material else None for slot in obj.material_slots],
                "modifiers": [modifier.name + ":" + modifier.type for modifier in obj.modifiers],
            }
        )
    return record


payload = {
    "blender": bpy.app.version_string,
    "file": bpy.data.filepath,
    "scene": bpy.context.scene.name,
    "collections": [
        {
            "name": collection.name,
            "objects": [obj.name for obj in collection.objects],
            "children": [child.name for child in collection.children],
        }
        for collection in bpy.data.collections
    ],
    "objects": [object_record(obj) for obj in bpy.data.objects],
}
print("OAS_INVENTORY_BEGIN")
print(json.dumps(payload, indent=2))
print("OAS_INVENTORY_END")
