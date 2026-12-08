import bpy
import math
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


HULL_NAME = "Airship - Complete Exterior"
COLLECTION_NAME = "03 - Aerodynamic Glazing"
MATERIAL_NAME = "Airship Glass - Structural Blue"
RADIUS = 13.976
CENTER_Y = -1.4885
HALF_HEIGHT = 8.6585
# Rays crossing the rounded frame remain within roughly 0--2.1 local units of
# the exterior skin. At the actual window aperture they jump discontinuously to
# the far interior/back surface at roughly 7.8--9.6 units. Classifying between
# those disjoint ranges extracts the exact inner edge of the modeled frame,
# rather than an arbitrary contour somewhere across its broad bevel.
DEPTH_THRESHOLD = 4.0
# The visible lateral edge lies on the rounded shoulder of the frame, not at
# the far-side ray discontinuity used for the horizontal top/bottom cuts.
# Solve it independently.  This value lands near the centre of that shoulder
# in both decks and removes the conspicuous strip left beside the glass.
SIDE_DEPTH_THRESHOLD = 0.65
# The upper ray discontinuity is slightly hidden beneath the modeled lip in
# the viewport.  Pull only the top of the pane down; the confirmed-good lower
# edge remains numerically unchanged.
TOP_EDGE_INSET = 0.055


def fitted_radius(y):
    q = (y - CENTER_Y) / HALF_HEIGHT
    return RADIUS * math.sqrt(max(0.0, 1.0 - q * q))


hull = bpy.data.objects[HULL_NAME]
bvh = BVHTree.FromObject(hull, bpy.context.evaluated_depsgraph_get())


def ray_distance(theta, y):
    radial = Vector((math.cos(theta), 0.0, math.sin(theta)))
    origin_radius = fitted_radius(y) + 1.0
    origin = radial * origin_radius
    origin.y = y
    hit, _normal, _face, distance = bvh.ray_cast(origin, -radial, 30.0)
    return distance if hit is not None else 30.0


def skin_distance(y):
    # These angles lie on the structural mullions bordering each 45-degree bay.
    return min(ray_distance(math.radians(a), y) for a in (0.0, 0.8, 44.2, 45.0))


def opening_depth(theta, y):
    return ray_distance(theta, y) - skin_distance(y)


def bisect_transition(axis, fixed, outside, inside, threshold=DEPTH_THRESHOLD):
    """Return the threshold boundary, preserving which endpoint is inside."""
    outside_value = outside
    inside_value = inside
    for _ in range(22):
        middle = (outside_value + inside_value) * 0.5
        theta, y = (middle, fixed) if axis == "theta" else (fixed, middle)
        if opening_depth(theta, y) > threshold:
            inside_value = middle
        else:
            outside_value = middle
    return (outside_value + inside_value) * 0.5


def theta_limits(mid_y, threshold=DEPTH_THRESHOLD):
    samples = 361
    values = [math.radians(45.0 * i / (samples - 1)) for i in range(samples)]
    flags = [opening_depth(theta, mid_y) > threshold for theta in values]
    indices = [i for i, flag in enumerate(flags) if flag]
    first, last = min(indices), max(indices)
    left = bisect_transition("theta", mid_y, values[first - 1], values[first], threshold)
    right = bisect_transition("theta", mid_y, values[last + 1], values[last], threshold)
    return left, right


def y_limits(theta, high, low):
    samples = 321
    values = [high + (low - high) * i / (samples - 1) for i in range(samples)]
    flags = [opening_depth(theta, y) > DEPTH_THRESHOLD for y in values]
    indices = [i for i, flag in enumerate(flags) if flag]
    if not indices:
        return None
    first, last = min(indices), max(indices)
    if first == 0 or last == samples - 1:
        return None
    top = bisect_transition("y", theta, values[first - 1], values[first])
    bottom = bisect_transition("y", theta, values[last + 1], values[last])
    return top, bottom


def create_opening_mesh(name, high, low, mid_y, columns=256, rows=48):
    theta_left, theta_right = theta_limits(mid_y)
    # Stay microscopically inside the aperture so the pane never overlaps the
    # frame at the exact bevel-to-opening discontinuity.
    epsilon = math.radians(0.0002)
    theta_left += epsilon
    theta_right -= epsilon

    columns_data = []
    for column in range(columns + 1):
        fraction = column / columns
        theta = theta_left + (theta_right - theta_left) * fraction
        limits = y_limits(theta, high, low)
        if limits is None:
            raise RuntimeError(f"No opening interval for {name} at {math.degrees(theta):.4f} degrees")
        columns_data.append((theta, limits[0], limits[1]))

    # Unlike the nearly horizontal upper/lower edges, the side edges flare as
    # they follow the rounded corners.  Measure a separate left/right pair at
    # every mesh row instead of extruding the centre-height limits vertically.
    center_limits = y_limits((theta_left + theta_right) * 0.5, high, low)
    row_theta_limits = []
    for row in range(rows + 1):
        fraction = row / rows
        nominal_y = center_limits[0] + (center_limits[1] - center_limits[0]) * fraction
        left, right = theta_limits(nominal_y, SIDE_DEPTH_THRESHOLD)
        row_theta_limits.append((left + epsilon, right - epsilon))

    vertices = []
    faces = []
    for column, (_theta, top, bottom) in enumerate(columns_data):
        horizontal_fraction = column / columns
        for row in range(rows + 1):
            vertical_fraction = row / rows
            left, right = row_theta_limits[row]
            theta = left + (right - left) * horizontal_fraction
            radial = Vector((math.cos(theta), 0.0, math.sin(theta)))
            y = top + (bottom - top) * vertical_fraction
            y -= TOP_EDGE_INSET * (1.0 - vertical_fraction) ** 2
            origin_radius = fitted_radius(y) + 1.0
            actual_skin_radius = origin_radius - skin_distance(y)
            # The pane occupies the aperture rather than overlapping the hull,
            # so its exterior can share the exact skin radius. Solidify extends
            # inward only, preserving a continuous aerodynamic outer surface.
            radius = actual_skin_radius
            vertices.append((radius * radial.x, y, radius * radial.z))

    stride = rows + 1
    for column in range(columns):
        for row in range(rows):
            a = column * stride + row
            b = (column + 1) * stride + row
            c = b + 1
            d = a + 1
            faces.append((a, b, c, d))

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    mesh["source"] = "Edge-specific opening silhouette ray-cast from Airship - Complete Exterior"
    mesh["theta_bounds_degrees"] = (
        math.degrees(min(pair[0] for pair in row_theta_limits)),
        math.degrees(max(pair[1] for pair in row_theta_limits)),
    )
    mesh["side_depth_threshold"] = SIDE_DEPTH_THRESHOLD
    mesh["top_edge_inset"] = TOP_EDGE_INSET
    return mesh


old = bpy.data.collections.get(COLLECTION_NAME)
if old:
    old_meshes = {obj.data for obj in old.all_objects if obj.type == "MESH"}
    for obj in list(old.all_objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.collections.remove(old)
    for mesh in old_meshes:
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)

collection = bpy.data.collections.new(COLLECTION_NAME)
collection.color_tag = "COLOR_05"
bpy.data.collections["Airship"].children.link(collection)

material = bpy.data.materials.get(MATERIAL_NAME) or bpy.data.materials.new(MATERIAL_NAME)
material.use_nodes = True
material.diffuse_color = (0.018, 0.12, 0.22, 0.38)
material.metallic = 0.05
material.roughness = 0.06
node = material.node_tree.nodes.get("Principled BSDF")
if node:
    for socket, value in {
        "Base Color": (0.012, 0.055, 0.12, 1.0),
        "Metallic": 0.05,
        "Roughness": 0.06,
        "IOR": 1.46,
        "Alpha": 0.32,
        "Transmission Weight": 0.96,
        "Coat Weight": 0.35,
        "Coat Roughness": 0.04,
    }.items():
        if node.inputs.get(socket):
            node.inputs[socket].default_value = value
if hasattr(material, "surface_render_method"):
    material.surface_render_method = "DITHERED"
material["description"] = "Flush, hull-conforming structural glazing derived from exact modeled openings"


def add_ring(label, mesh):
    mesh.materials.append(material)
    result = []
    for index in range(8):
        obj = bpy.data.objects.new(f"{label} Window {index + 1:02d}", mesh)
        collection.objects.link(obj)
        obj.matrix_world = hull.matrix_world @ Matrix.Rotation(math.radians(45.0 * index), 4, "Y")
        obj["pane_index"] = index + 1
        obj["construction"] = "Linked master; exact ray-cast opening outline; flush hull surface"
        modifier = obj.modifiers.new("Structural Glass Thickness", "SOLIDIFY")
        modifier.thickness = 0.04
        modifier.offset = -1.0
        modifier.use_even_offset = True
        result.append(obj)
    return result


upper_mesh = create_opening_mesh("Upper Deck Glass - Exact Opening Master", -4.70, -6.08, -5.35)
lower_mesh = create_opening_mesh("Lower Deck Glass - Exact Opening Master", -6.02, -7.34, -6.70)
upper = add_ring("Upper Deck Glass", upper_mesh)
lower = add_ring("Lower Deck Glass", lower_mesh)

collection["design"] = "Eight identical linked panes per deck"
collection["fit"] = "Perimeters ray-cast from the actual hull openings; surface follows actual outer skin profile"
bpy.context.scene["glazing_status"] = "16 exact-opening aerodynamic panes installed"

bpy.ops.object.select_all(action="DESELECT")
for obj in (upper[0], lower[0]):
    obj.select_set(True)
bpy.context.view_layer.objects.active = upper[0]
for area in bpy.context.screen.areas if bpy.context.screen else []:
    area.tag_redraw()

print("REBUILT EXACT GLAZING", len(upper), len(lower), len(upper_mesh.vertices), len(lower_mesh.vertices))
