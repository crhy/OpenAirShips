"""Read-only scene validation for the meadow grounding and lawn refinement."""
import bpy
import json
import os

ROOT = "/media/rhy/data/OpenAirShipsBlender"
OUT = os.path.join(ROOT, "recovery_review", "grass_refinement_validation.json")

beds = bpy.data.objects.get("Meadow - Organic tree and vine planting beds")
blades = bpy.data.objects.get("Meadow - Dense fine grass blade clusters")
grass = bpy.data.materials.get("Meadow - Layered fine lawn")
blade_material = bpy.data.materials.get("Meadow - Fresh grass blades")

checks = {
    "organic_beds_exist": beds is not None,
    "organic_bed_faces": len(beds.data.polygons) if beds and beds.type == "MESH" else 0,
    "dense_blades_exist": blades is not None,
    "dense_blade_faces": len(blades.data.polygons) if blades and blades.type == "MESH" else 0,
    "old_sparse_blades_removed": bpy.data.objects.get("Meadow - Fine grass blade clusters") is None,
    "grass_material_exists": grass is not None and grass.use_nodes,
    "blade_material_exists": blade_material is not None and blade_material.use_nodes,
    "grass_node_types": sorted({n.bl_idname for n in grass.node_tree.nodes}) if grass and grass.use_nodes else [],
    "saved_scene_flag": bool(bpy.context.scene.get("grass_refinement_v1", False)),
    "current_file": bpy.data.filepath,
}

checks["passed"] = all((
    checks["organic_beds_exist"],
    checks["organic_bed_faces"] == 33 * 28,
    checks["dense_blades_exist"],
    checks["dense_blade_faces"] >= 16000,
    checks["old_sparse_blades_removed"],
    checks["grass_material_exists"],
    "ShaderNodeTexNoise" in checks["grass_node_types"],
    "ShaderNodeTexWave" in checks["grass_node_types"],
    "ShaderNodeBump" in checks["grass_node_types"],
    checks["saved_scene_flag"],
))

with open(OUT, "w", encoding="utf-8") as handle:
    json.dump(checks, handle, indent=2)

# Leave the live viewport focused on the tile bend and grounded orchard trees.
from mathutils import Vector
focus = Vector((-6.3, -6.1, 18.52))
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            region = area.spaces.active.region_3d
            region.view_location = focus
            region.view_rotation = Vector((-.9, -1.0, .85)).to_track_quat("Z", "Y")
            region.view_distance = 11.5
            region.view_perspective = "PERSP"
            area.spaces.active.shading.type = "MATERIAL"
            area.tag_redraw()

print("GRASS_REFINEMENT_VALIDATED", json.dumps(checks))
