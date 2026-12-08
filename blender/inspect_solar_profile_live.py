import bpy, json, math
from collections import defaultdict

ROOT = '/media/rhy/data/OpenAirShipsBlender'
HULL = bpy.data.objects['Airship - Complete Exterior']
MESH = HULL.data
CX, CY = 0.923723, 0.925320
normal_matrix = HULL.matrix_world.to_3x3().inverted().transposed()

bins = defaultdict(lambda: {
    'faces': 0, 'z_min': 1e9, 'z_max': -1e9,
    'nz_min': 1e9, 'nz_max': -1e9, 'area': 0.0,
})
thresholds = defaultdict(int)

area_scale = abs(HULL.scale.x * HULL.scale.y)
for poly in MESH.polygons:
    center = HULL.matrix_world @ poly.center
    radius = math.hypot(center.x - CX, center.y - CY)
    normal = (normal_matrix @ poly.normal).normalized()
    if radius < 14.0 or radius > 36.0 or center.z < -2.0:
        continue
    radial_bin = math.floor(radius)
    key = (radial_bin, poly.material_index, normal.z >= 0.0)
    row = bins[key]
    row['faces'] += 1
    row['z_min'] = min(row['z_min'], center.z)
    row['z_max'] = max(row['z_max'], center.z)
    row['nz_min'] = min(row['nz_min'], normal.z)
    row['nz_max'] = max(row['nz_max'], normal.z)
    row['area'] += poly.area * area_scale
    for nz in (-0.2, -0.05, 0.0, 0.02, 0.05, 0.08, 0.15):
        if (14.8 <= radius <= 34.35 and 2.0 <= center.z <= 19.0
                and normal.z >= nz and poly.material_index == 1):
            thresholds[str(nz)] += 1

report = {
    'profile': [
        {'radius_bin': key[0], 'material': key[1], 'normal_up': key[2], **value}
        for key, value in sorted(bins.items())
    ],
    'candidate_threshold_counts': dict(thresholds),
}
with open(ROOT + '/recovery_review/solar_profile_inspection.json', 'w') as handle:
    json.dump(report, handle, indent=2)
