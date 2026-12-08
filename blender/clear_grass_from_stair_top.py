"""Pull the meadow back from the stair opening.

The original stair landing clearance ended only ~0.2 m past the opening, so grass
touched the top step and the railing corner.  This pass removes grass within
CLEARANCE of the stair opening footprint, so the meadow edge curves back to
meet the sun deck's interior wall a few feet beyond each end of the opening.
Knoll heights fade to ground level approaching the new edge (no floating slab
edge), and grass blades are removed or lowered to match.
"""
import bpy
import bmesh
import json
import math
import os
from mathutils import Vector

ROOT = '/media/rhy/data/OpenAirShipsBlender'
BLEND_PATH = ROOT + '/AirShip - Meadow Wedding Garden.blend'
CHECKPOINT = ROOT + '/AirShip - Before Stair Grass Clearance.blend'
REPORT_PATH = ROOT + '/recovery_review/stair_grass_clearance.json'
Z = 18.0170498
C = Vector((.923723, .925320))

# Stair opening footprint: flush cutout angles (flush_cutout_report.json), interior
# wall radius, and the existing tile landing radius from build_meadow_garden.py.
A0, A1 = math.radians(-78.23756553783225), math.radians(-47.49446591481433)
R_WALL, R_LANDING = 8.34, 9.85
CLEARANCE = 1.0      # metres of tile between the opening and the grass
FADE = 0.65          # same soft-edge distance the meadow uses at the walls

scene = bpy.context.scene
assert not scene.get('stair_grass_clearance_v1'), 'Already applied'
if not os.path.exists(CHECKPOINT):
    bpy.ops.wm.save_as_mainfile(filepath=CHECKPOINT, copy=True)


def polar(angle_deg, radius):
    a = math.radians(angle_deg)
    return Vector((C.x + radius*math.cos(a), C.y + radius*math.sin(a)))


route = [polar(-62, 9.20), polar(-84, 10.25), polar(-116, 10.95), polar(-151, 10.20),
         polar(-179, 11.05), polar(151, 10.75), polar(121, 11.05), polar(93, 10.65),
         polar(63, 11.50), polar(34, 10.95), polar(4, 11.35), polar(-27, 11.05),
         polar(-49, 9.90), polar(-62, 9.20)]


def segment_distance(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p-a).dot(ab) / max(ab.length_squared, 1e-9)))
    return (p - (a + ab*t)).length


def route_distance(p):
    return min(segment_distance(p, route[i], route[i+1]) for i in range(len(route)-1))


def opening_distance(p):
    """2D distance from p to the stair opening footprint (annular sector)."""
    rel = p - C
    r = rel.length
    a = math.atan2(rel.y, rel.x)
    if A0 <= a <= A1:
        return max(0.0, r - R_LANDING, R_WALL - r)
    ends = []
    for ang in (A0, A1):
        d = Vector((math.cos(ang), math.sin(ang)))
        ends.append(segment_distance(p, C + d*R_WALL, C + d*R_LANDING))
    return min(ends)


def stair_fade(p):
    return max(0.0, min(1.0, (opening_distance(p) - CLEARANCE) / FADE))


def knoll_height(p, fade_stairs):
    """Height above the deck, exactly as build_meadow_garden.py generated it."""
    rel = p - C
    r = rel.length
    a = math.atan2(rel.y, rel.x) % (2*math.pi)
    r0, r1 = 8.46, 14.82
    edge_fade = min((r-r0)/.65, (r1-r)/.65, 1.0)
    path_fade = max(0.0, min(1.0, (route_distance(p)-.78)/1.32))
    wave = .028*math.sin(a*5.0 + r*.72) + .018*math.sin(a*9.0 - r*1.15)
    fade = min(edge_fade, path_fade, stair_fade(p) if fade_stairs else 1.0)
    return .025 + max(0.0, (.17 + wave) * fade)


# --- Meadow knolls: drop faces inside the clearance, fade heights near it -----
knolls = bpy.data.objects['Meandering meadow knolls - tile path reveal']
mw = knolls.matrix_world
inv = mw.inverted()
bm = bmesh.new()
bm.from_mesh(knolls.data)
formula_error = 0.0
lowered_verts = 0
for v in bm.verts:
    w = mw @ v.co
    p = w.xy
    if opening_distance(p) > CLEARANCE + FADE + 0.3:
        continue
    formula_error = max(formula_error, abs((w.z - Z) - knoll_height(p, False)))
    new_z = Z + knoll_height(p, True)
    if new_z < w.z - 1e-6:
        v.co = inv @ Vector((w.x, w.y, new_z))
        lowered_verts += 1
assert formula_error < 0.002, f'Knoll mesh no longer matches its generator ({formula_error:.4f} m)'
doomed = [f for f in bm.faces if opening_distance((mw @ f.calc_center_median()).xy) < CLEARANCE]
removed_knoll_faces = len(doomed)
bmesh.ops.delete(bm, geom=doomed, context='FACES')
loose = [v for v in bm.verts if not v.link_faces]
bmesh.ops.delete(bm, geom=loose, context='VERTS')
bm.to_mesh(knolls.data)
bm.free()
knolls.data.update()

# --- Grass blades: remove inside clearance, settle the rest onto the knolls ---
blades = bpy.data.objects['Meadow - Dense fine grass blade clusters']
bw = blades.matrix_world
binv = bw.inverted()
bm = bmesh.new()
bm.from_mesh(blades.data)
doomed = []
settled = 0
for f in bm.faces:
    base = (bw @ ((f.verts[0].co + f.verts[1].co) / 2)).xy
    d = opening_distance(base)
    if d < CLEARANCE + 0.08:
        doomed.append(f)
    elif d < CLEARANCE + FADE:
        drop = knoll_height(base, False) - knoll_height(base, True)
        if drop > 1e-6:
            for v in f.verts:
                w = bw @ v.co
                w.z -= drop
                v.co = binv @ w
            settled += 1
removed_blades = len(doomed)
bmesh.ops.delete(bm, geom=doomed, context='FACES')
loose = [v for v in bm.verts if not v.link_faces]
bmesh.ops.delete(bm, geom=loose, context='VERTS')
bm.to_mesh(blades.data)
bm.free()
blades.data.update()

# --- Report any other landscaping that sits inside the new clearance ---------
nearby = []
for ob in bpy.data.collections['09 - Meadow Garden and Water Feature'].all_objects:
    if ob in (knolls, blades) or ob.type != 'MESH':
        continue
    for poly in ob.data.polygons:
        if opening_distance((ob.matrix_world @ poly.center).xy) < CLEARANCE:
            nearby.append(ob.name)
            break

remaining_knoll = sum(1 for p in knolls.data.polygons
                      if opening_distance((mw @ p.center).xy) < CLEARANCE)
report = {
    'clearance_m': CLEARANCE,
    'fade_m': FADE,
    'opening_angles_deg': [math.degrees(A0), math.degrees(A1)],
    'grass_meets_wall_at_angles_deg': [math.degrees(A0 - CLEARANCE / R_WALL), math.degrees(A1 + CLEARANCE / R_WALL)],
    'knoll_generator_max_error_m': formula_error,
    'knoll_faces_removed': removed_knoll_faces,
    'knoll_vertices_lowered': lowered_verts,
    'knoll_faces_remaining_inside_clearance': remaining_knoll,
    'grass_blades_removed': removed_blades,
    'grass_blades_settled': settled,
    'other_meadow_objects_inside_clearance': nearby,
    'checkpoint': CHECKPOINT,
}
with open(REPORT_PATH, 'w') as handle:
    json.dump(report, handle, indent=2)

scene['stair_grass_clearance_v1'] = True
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
