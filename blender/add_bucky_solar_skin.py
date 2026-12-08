import bpy
import json
import math
from collections import Counter

ROOT = '/media/rhy/data/OpenAirShipsBlender'
BLEND_PATH = ROOT + '/AirShip - Meadow Wedding Garden.blend'
REPORT_PATH = ROOT + '/recovery_review/bucky_solar_validation.json'
HULL_NAME = 'Airship - Complete Exterior'
MAT_NAME = 'Exterior - Bucky Nanotube Solar Collectors'
CX, CY = 0.923723, 0.925320

# The exterior is an oblate spheroid.  This is the measured upper envelope of
# that spheroid, from the sun-deck rim to the upper Dyson multiplier ring.
INNER_RADIUS = 15.20
OUTER_RADIUS = 34.35
ELLIPSE_RADIUS = 35.45
ELLIPSE_Z_CENTER = -2.52
ELLIPSE_Z_RADIUS = 23.60
SURFACE_TOLERANCE = 0.42

hull = bpy.data.objects[HULL_NAME]
mesh = hull.data

# Build a nearly black nanotube collector finish.  Voronoi distance-to-edge
# gives subtle cell boundaries without changing the aerodynamic geometry.
mat = bpy.data.materials.get(MAT_NAME)
if mat is None:
    mat = bpy.data.materials.new(MAT_NAME)
mat.use_nodes = True
mat.diffuse_color = (0.006, 0.007, 0.020, 1.0)
mat.metallic = 0.38
mat.roughness = 0.24
mat['collector_technology'] = 'Bucky nanotube ambient-light solar collector'
mat['coverage'] = 'Upper exterior: sun-deck perimeter to upper Dyson air multiplier thrusters'
mat['aerodynamic_installation'] = 'Conformal material on original hull surface; zero geometry offset'

nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

output = nodes.new('ShaderNodeOutputMaterial')
output.name = 'Solar Material Output'
output.location = (760, 40)

shader = nodes.new('ShaderNodeBsdfPrincipled')
shader.name = 'Bucky Collector Surface'
shader.location = (470, 40)
shader.inputs['Metallic'].default_value = 0.38
shader.inputs['Roughness'].default_value = 0.24
shader.inputs['IOR'].default_value = 1.48
if 'Coat Weight' in shader.inputs:
    shader.inputs['Coat Weight'].default_value = 0.28
if 'Coat Roughness' in shader.inputs:
    shader.inputs['Coat Roughness'].default_value = 0.18

coords = nodes.new('ShaderNodeTexCoord')
coords.name = 'Hull Generated Coordinates'
coords.location = (-900, 40)

voronoi = nodes.new('ShaderNodeTexVoronoi')
voronoi.name = 'Nanotube Cell Boundaries'
voronoi.location = (-650, 170)
voronoi.distance = 'EUCLIDEAN'
voronoi.feature = 'DISTANCE_TO_EDGE'
voronoi.voronoi_dimensions = '3D'
voronoi.inputs['Scale'].default_value = 62.0
voronoi.inputs['Randomness'].default_value = 0.72

seams = nodes.new('ShaderNodeValToRGB')
seams.name = 'Fine Recessed Cell Seams'
seams.location = (-390, 170)
seams.color_ramp.interpolation = 'EASE'
seams.color_ramp.elements[0].position = 0.010
seams.color_ramp.elements[0].color = (0.025, 0.025, 0.035, 1.0)
seams.color_ramp.elements[1].position = 0.038
seams.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

noise = nodes.new('ShaderNodeTexNoise')
noise.name = 'Subtle Nanotube Sheen Variation'
noise.location = (-650, -120)
noise.noise_dimensions = '3D'
noise.inputs['Scale'].default_value = 8.0
noise.inputs['Detail'].default_value = 4.0
noise.inputs['Roughness'].default_value = 0.58

dark_color = nodes.new('ShaderNodeValToRGB')
dark_color.name = 'Graphite Indigo Collector Color'
dark_color.location = (-390, -100)
dark_color.color_ramp.elements[0].position = 0.18
dark_color.color_ramp.elements[0].color = (0.0015, 0.0020, 0.0070, 1.0)
dark_color.color_ramp.elements[1].position = 0.82
dark_color.color_ramp.elements[1].color = (0.0100, 0.0120, 0.0360, 1.0)

multiply = nodes.new('ShaderNodeMixRGB')
multiply.name = 'Collector Color With Cell Seams'
multiply.location = (10, 80)
multiply.blend_type = 'MULTIPLY'
multiply.inputs[0].default_value = 1.0

roughness = nodes.new('ShaderNodeMapRange')
roughness.name = 'Microscopic Roughness Variation'
roughness.location = (5, -155)
roughness.inputs['From Min'].default_value = 0.0
roughness.inputs['From Max'].default_value = 1.0
roughness.inputs['To Min'].default_value = 0.19
roughness.inputs['To Max'].default_value = 0.31
roughness.clamp = True

bump = nodes.new('ShaderNodeBump')
bump.name = 'Optical Cell Seam Relief'
bump.location = (220, -65)
bump.inputs['Strength'].default_value = 0.10
bump.inputs['Distance'].default_value = 0.012

links.new(coords.outputs['Generated'], voronoi.inputs['Vector'])
links.new(coords.outputs['Generated'], noise.inputs['Vector'])
links.new(voronoi.outputs['Distance'], seams.inputs['Fac'])
links.new(noise.outputs['Fac'], dark_color.inputs['Fac'])
links.new(dark_color.outputs['Color'], multiply.inputs[1])
links.new(seams.outputs['Color'], multiply.inputs[2])
links.new(multiply.outputs['Color'], shader.inputs['Base Color'])
links.new(noise.outputs['Fac'], roughness.inputs['Value'])
links.new(roughness.outputs['Result'], shader.inputs['Roughness'])
links.new(seams.outputs['Color'], bump.inputs['Height'])
links.new(bump.outputs['Normal'], shader.inputs['Normal'])
links.new(shader.outputs['BSDF'], output.inputs['Surface'])

# Reuse one material slot even if this script is executed again.
solar_slot = None
for index, slot_mat in enumerate(mesh.materials):
    if slot_mat == mat or (slot_mat and slot_mat.name == MAT_NAME):
        solar_slot = index
        break
if solar_slot is None:
    mesh.materials.append(mat)
    solar_slot = len(mesh.materials) - 1

# Restore a prior run before recalculating the measured boundary.
for poly in mesh.polygons:
    if poly.material_index == solar_slot:
        poly.material_index = 1

normal_matrix = hull.matrix_world.to_3x3().inverted().transposed()
selected = []
radial_counts = Counter()
min_radius = 1e9
max_radius = -1e9
min_z = 1e9
max_z = -1e9
max_surface_error = 0.0

for poly in mesh.polygons:
    if poly.material_index != 1:
        continue
    center = hull.matrix_world @ poly.center
    radius = math.hypot(center.x - CX, center.y - CY)
    if not (INNER_RADIUS <= radius <= OUTER_RADIUS):
        continue
    root = max(0.0, 1.0 - (radius / ELLIPSE_RADIUS) ** 2)
    expected_z = ELLIPSE_Z_CENTER + ELLIPSE_Z_RADIUS * math.sqrt(root)
    error = abs(center.z - expected_z)
    if error > SURFACE_TOLERANCE:
        continue
    world_normal = (normal_matrix @ poly.normal).normalized()
    if world_normal.z <= 0.035:
        continue
    poly.material_index = solar_slot
    selected.append(poly.index)
    radial_counts[int(math.floor(radius))] += 1
    min_radius = min(min_radius, radius)
    max_radius = max(max_radius, radius)
    min_z = min(min_z, center.z)
    max_z = max(max_z, center.z)
    max_surface_error = max(max_surface_error, error)

mesh.update()

# Put the open Blender viewport in material preview so the result is visible
# immediately, without launching another Blender instance or altering the view.
for window in bpy.context.window_manager.windows:
    for area in window.screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.shading.type = 'MATERIAL'
            area.spaces.active.clip_end = 1000.0

report = {
    'blend_file': BLEND_PATH,
    'hull': HULL_NAME,
    'material': MAT_NAME,
    'material_slot': solar_slot,
    'selected_faces': len(selected),
    'radius_range_m': [min_radius, max_radius] if selected else None,
    'height_range_m': [min_z, max_z] if selected else None,
    'radial_face_counts': dict(sorted(radial_counts.items())),
    'maximum_surface_fit_error_m': max_surface_error,
    'coverage_boundaries_m': {
        'sun_deck_outer_radius': INNER_RADIUS,
        'upper_thruster_ring_radius': OUTER_RADIUS,
    },
    'geometry_offset_m': 0.0,
    'node_names': [node.name for node in nodes],
}
with open(REPORT_PATH, 'w') as handle:
    json.dump(report, handle, indent=2)

bpy.context.scene['bucky_solar_collectors'] = (
    'Conformal upper-hull coverage from sun deck to Dyson air multiplier thrusters'
)
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

