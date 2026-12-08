import bpy
import math
from mathutils import Matrix


WORKING_FILE = "/media/rhy/data/OpenAirShipsBlender/AirShip - Recovered Clean.blend"
HULL_NAME = "Airship - Complete Exterior"
GLAZING_COLLECTION = "03 - Aerodynamic Glazing"
MATERIAL_NAME = "Airship Glass - Structural Blue"

# Ellipsoid fitted to the hull's outer skin in the model's native coordinates.
HULL_RADIUS = 13.976
HULL_CENTER_Y = -1.4885
HULL_HALF_HEIGHT = 8.6585
PANE_CENTER_ANGLE = math.radians(22.65)
PANE_HALF_ANGLE = math.radians(18.75)


def remove_previous_glazing():
    collection = bpy.data.collections.get(GLAZING_COLLECTION)
    if collection is None:
        return
    meshes = {obj.data for obj in collection.all_objects if obj.type == "MESH"}
    for obj in list(collection.all_objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.collections.remove(collection)
    for mesh in meshes:
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)


def make_glass_material():
    material = bpy.data.materials.get(MATERIAL_NAME) or bpy.data.materials.new(MATERIAL_NAME)
    material.use_nodes = True
    material.diffuse_color = (0.025, 0.16, 0.26, 0.42)
    material.metallic = 0.08
    material.roughness = 0.08
    node = material.node_tree.nodes.get("Principled BSDF")
    if node:
        values = {
            "Base Color": (0.018, 0.085, 0.16, 1.0),
            "Metallic": 0.08,
            "Roughness": 0.07,
            "IOR": 1.46,
            "Alpha": 0.34,
            "Transmission Weight": 0.94,
            "Coat Weight": 0.3,
            "Coat Roughness": 0.05,
        }
        for name, value in values.items():
            if node.inputs.get(name):
                node.inputs[name].default_value = value
    if hasattr(material, "surface_render_method"):
        material.surface_render_method = "DITHERED"
    material["description"] = "Low-drag structural glazing, flush with the fitted hull ellipsoid"
    return material


def ellipsoid_radius(y):
    normalized = (y - HULL_CENTER_Y) / HULL_HALF_HEIGHT
    return HULL_RADIUS * math.sqrt(max(0.0, 1.0 - normalized * normalized))


def smoothstep(value):
    return value * value * (3.0 - 2.0 * value)


def create_master_mesh(name, y_top, y_bottom, vertical_segments=16, angular_segments=48):
    vertices = []
    faces = []
    corner_fraction = 0.22
    corner_inset = math.radians(1.05)

    for row in range(vertical_segments + 1):
        fraction = row / vertical_segments
        y = y_top + (y_bottom - y_top) * fraction
        edge_factor = min(fraction / corner_fraction, (1.0 - fraction) / corner_fraction, 1.0)
        usable_half_angle = PANE_HALF_ANGLE - corner_inset * (1.0 - smoothstep(edge_factor))
        radius = ellipsoid_radius(y)
        for column in range(angular_segments + 1):
            across = column / angular_segments
            theta = PANE_CENTER_ANGLE + (across * 2.0 - 1.0) * usable_half_angle
            vertices.append((radius * math.cos(theta), y, radius * math.sin(theta)))

    row_size = angular_segments + 1
    for row in range(vertical_segments):
        for column in range(angular_segments):
            a = row * row_size + column
            b = a + 1
            d = (row + 1) * row_size + column
            c = d + 1
            # Winding points away from the hull axis.
            # Counter-clockwise from outside the hull, so Solidify offset -1
            # places the pane thickness inward and preserves the outer envelope.
            faces.append((a, b, c, d))

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    return mesh


def add_ring(collection, hull, material, label, y_top, y_bottom):
    mesh = create_master_mesh(f"{label} Window - Master Geometry", y_top, y_bottom)
    mesh.materials.append(material)
    objects = []
    for index in range(8):
        obj = bpy.data.objects.new(f"{label} Window {index + 1:02d}", mesh)
        collection.objects.link(obj)
        obj.matrix_world = hull.matrix_world @ Matrix.Rotation(math.radians(45.0 * index), 4, "Y")
        obj["system"] = label
        obj["pane_index"] = index + 1
        obj["construction"] = "Linked master pane; ellipsoid-conforming; inward structural thickness"
        solidify = obj.modifiers.new("Structural Glass Thickness", "SOLIDIFY")
        solidify.thickness = 0.04
        solidify.offset = -1.0
        solidify.use_even_offset = True
        objects.append(obj)
    return objects


remove_previous_glazing()
hull = bpy.data.objects.get(HULL_NAME)
if hull is None:
    raise RuntimeError(f"Hull not found: {HULL_NAME}")

airship_collection = bpy.data.collections.get("Airship")
if airship_collection is None:
    raise RuntimeError("Airship collection not found")
glazing_collection = bpy.data.collections.new(GLAZING_COLLECTION)
glazing_collection.color_tag = "COLOR_05"
airship_collection.children.link(glazing_collection)

material = make_glass_material()
upper = add_ring(glazing_collection, hull, material, "Upper Deck Glass", -4.83, -5.96)
lower = add_ring(glazing_collection, hull, material, "Lower Deck Glass", -6.11, -7.18)

glazing_collection["design"] = "Eight identical linked panes per deck, fitted to the hull ellipsoid"
glazing_collection["aerodynamics"] = "Outer pane surfaces follow the continuous hull envelope"
bpy.context.scene["glazing_status"] = "16 curved aerodynamic panes installed"
bpy.ops.wm.save_as_mainfile(filepath=WORKING_FILE)

print("GLAZING upper", len(upper), "shared_mesh", len({obj.data.name for obj in upper}))
print("GLAZING lower", len(lower), "shared_mesh", len({obj.data.name for obj in lower}))
print("GLAZING total", len(glazing_collection.objects))
