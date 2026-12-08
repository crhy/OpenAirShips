"""Set a useful unsaved viewport inspection of the refined meadow."""
import bpy
from mathutils import Quaternion, Vector

hull = bpy.data.objects.get("Airship - Complete Exterior")
if hull:
    hull.hide_set(True)

focus = Vector((-6.3, -6.1, 18.20))
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            region = area.spaces.active.region_3d
            region.view_location = focus
            # Near-plan view makes tile/planting boundaries unambiguous.
            region.view_rotation = Quaternion((1.0, 0.0, 0.0, 0.0))
            region.view_distance = 12.0
            region.view_perspective = "ORTHO"
            area.spaces.active.shading.type = "MATERIAL"
            area.spaces.active.overlay.show_overlays = False
            area.tag_redraw()

print("GRASS_INSPECTION_VIEW_READY")
