"""Re-assign the bucky nanotube solar collector material to the visible outer hull skin.

The first pass (add_bucky_solar_skin.py) selected upward-facing faces, but the
upper hull is a two-layer shell whose visible outer layer has inward-pointing
normals.  That pass therefore coloured the hidden inner layer.  This pass keeps
the material and node tree, and instead selects faces that are visible from
outside the craft by ray casting outward against the hull itself.

Coverage: sun-deck outer rim down to just above the Dyson air multiplier
thruster mounts (whose tops sit at about z = 2.0 m).
"""
import bpy
import json
import math
from collections import Counter
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = '/media/rhy/data/OpenAirShipsBlender'
BLEND_PATH = ROOT + '/AirShip - Meadow Wedding Garden.blend'
CHECKPOINT = ROOT + '/AirShip - Before Solar Coverage Fix.blend'
REPORT_PATH = ROOT + '/recovery_review/bucky_solar_coverage_fix.json'
HULL_NAME = 'Airship - Complete Exterior'
MAT_NAME = 'Exterior - Bucky Nanotube Solar Collectors'
NEUTRAL_INDEX = 1
CX, CY = 0.923723, 0.925320

# Measured envelope (world metres), from add_bucky_solar_skin.py.
ELLIPSE_RADIUS = 35.45
ELLIPSE_Z_CENTER = -2.52
ELLIPSE_Z_RADIUS = 23.60
INNER_RADIUS = 15.20          # sun-deck outer rim
LOWER_Z = 2.20                # just above the thruster mounts (tops at ~2.0 m)
MAX_OUTSIDE_RADIUS = 34.95    # excludes the thruster mounts themselves
SURFACE_TOLERANCE = 0.80
RAY_OFFSET = 0.03
RAY_DISTANCE = 80.0

import os
if not os.path.exists(CHECKPOINT):
    bpy.ops.wm.save_as_mainfile(filepath=CHECKPOINT, copy=True)

hull = bpy.data.objects[HULL_NAME]
mesh = hull.data
mat = bpy.data.materials[MAT_NAME]
solar_index = next(i for i, m in enumerate(mesh.materials) if m == mat)

# Viewport (solid/workbench) colour matches the near-black collector finish.
mat.diffuse_color = (0.010, 0.012, 0.030, 1.0)

# Exact lower boundary in the shader: below world z = LOWER_Z the surface
# renders as the original neutral hull finish.
nodes = mat.node_tree.nodes
links = mat.node_tree.links
for name in ('Collector Edge - Geometry', 'Collector Edge - Separate Z', 'Collector Edge - Above Line',
             'Collector Edge - Neutral Hull Finish', 'Collector Edge - Mix'):
    if name in nodes:
        nodes.remove(nodes[name])
output = nodes['Solar Material Output']
collector = nodes['Bucky Collector Surface']
geometry = nodes.new('ShaderNodeNewGeometry')
geometry.name = 'Collector Edge - Geometry'
geometry.location = (-100, -520)
separate = nodes.new('ShaderNodeSeparateXYZ')
separate.name = 'Collector Edge - Separate Z'
separate.location = (100, -520)
above = nodes.new('ShaderNodeMath')
above.name = 'Collector Edge - Above Line'
above.operation = 'GREATER_THAN'
above.inputs[1].default_value = LOWER_Z
above.location = (300, -520)
neutral = nodes.new('ShaderNodeBsdfPrincipled')
neutral.name = 'Collector Edge - Neutral Hull Finish'
neutral.inputs['Base Color'].default_value = (0.8, 0.8, 0.8, 1.0)
neutral.inputs['Roughness'].default_value = 0.5
neutral.inputs['IOR'].default_value = 1.5
neutral.location = (470, -380)
mix = nodes.new('ShaderNodeMixShader')
mix.name = 'Collector Edge - Mix'
mix.location = (760, -120)
output.location = (960, 40)
links.new(geometry.outputs['Position'], separate.inputs['Vector'])
links.new(separate.outputs['Z'], above.inputs[0])
links.new(above.outputs['Value'], mix.inputs['Fac'])
links.new(neutral.outputs['BSDF'], mix.inputs[1])
links.new(collector.outputs['BSDF'], mix.inputs[2])
links.new(mix.outputs['Shader'], output.inputs['Surface'])

world = hull.matrix_world
to_local = world.inverted()
to_local_dir = to_local.to_3x3()

verts = [v.co.copy() for v in mesh.vertices]
polys = [tuple(p.vertices) for p in mesh.polygons]
bvh = BVHTree.FromPolygons(verts, polys, all_triangles=False)
del verts, polys

restored = 0
for poly in mesh.polygons:
    if poly.material_index == solar_index:
        poly.material_index = NEUTRAL_INDEX
        restored += 1

selected = 0
radial_counts = Counter()
z_min, z_max, r_min, r_max = 1e9, -1e9, 1e9, -1e9
rejected_hidden = 0
for poly in mesh.polygons:
    if poly.material_index != NEUTRAL_INDEX:
        continue
    c = world @ poly.center
    # Take every face that reaches above the edge; the shader below trims the
    # irregular triangulation to an exact horizontal line at LOWER_Z.
    if max((world @ mesh.vertices[v].co).z for v in poly.vertices) < LOWER_Z:
        continue
    r = math.hypot(c.x - CX, c.y - CY)
    if r < INNER_RADIUS or r > MAX_OUTSIDE_RADIUS:
        continue
    expected_z = ELLIPSE_Z_CENTER + ELLIPSE_Z_RADIUS * math.sqrt(max(0.0, 1.0 - (r / ELLIPSE_RADIUS) ** 2))
    if abs(c.z - expected_z) > SURFACE_TOLERANCE:
        continue
    # Outward direction = ellipsoid gradient at the face centre.
    out_dir = Vector(((c.x - CX) / ELLIPSE_RADIUS ** 2,
                      (c.y - CY) / ELLIPSE_RADIUS ** 2,
                      (c.z - ELLIPSE_Z_CENTER) / ELLIPSE_Z_RADIUS ** 2)).normalized()
    origin_local = to_local @ (c + out_dir * RAY_OFFSET)
    dir_local = (to_local_dir @ out_dir).normalized()
    hit, _, _, _ = bvh.ray_cast(origin_local, dir_local, RAY_DISTANCE / 2.5)
    if hit is not None:
        rejected_hidden += 1
        continue
    poly.material_index = solar_index
    selected += 1
    radial_counts[int(r)] += 1
    z_min, z_max = min(z_min, c.z), max(z_max, c.z)
    r_min, r_max = min(r_min, r), max(r_max, r)

mesh.update()

report = {
    'blend_file': BLEND_PATH,
    'checkpoint': CHECKPOINT,
    'previous_inner_layer_faces_restored': restored,
    'outer_skin_faces_assigned': selected,
    'hidden_candidate_faces_rejected': rejected_hidden,
    'radius_range_m': [r_min, r_max],
    'height_range_m': [z_min, z_max],
    'radial_face_counts': dict(sorted(radial_counts.items())),
    'boundaries': {'sun_deck_outer_radius': INNER_RADIUS, 'lower_z_above_thruster_mounts': LOWER_Z},
}
with open(REPORT_PATH, 'w') as handle:
    json.dump(report, handle, indent=2)

bpy.context.scene['bucky_solar_collectors'] = (
    'Visible outer hull skin from sun-deck rim to just above the Dyson air multiplier thrusters'
)
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
