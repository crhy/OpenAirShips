"""oas-f008 surgical ngon triangulation: the 200 `ngon` minor findings ("N face(s) with >4
verts"), rhY #25: "now they're jagged in places". bmesh.ops.triangulate per object; no topology
beyond triangulation. Materials and BOTH UV layers (UVMap + the f006 Lightmap layer) are
preserved: a shared mesh datablock is copied per object before editing (f006 pattern), so no
other object's mesh changes.

Run ONCE from CURRENT (the oas-f006 master); re-running from the output is refused:
    flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" --python <abs>/blender/fix_oas_f008_ngons.py

Saves next to CURRENT as "AirShip - oas-f008 ngons.blend" (never overwrites the master) and
points blender/CURRENT at it. Per-object report in blender/audit/out/oas_f008_ngons_report.json.
"""
import bmesh
import bpy
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CURRENT = os.path.join(HERE, 'CURRENT')
OUT_NAME = 'AirShip - oas-f008 ngons.blend'
REPORT = os.path.join(HERE, 'audit', 'out', 'oas_f008_ngons_report.json')

NAMES = [
    'Airship - Complete Exterior',
    'Airship - Lower Core Segment 1-01',
    'Airship - Lower Core Segment 1-02',
    'Airship - Lower Core Segment 1-03',
    'Airship - Lower Core Segment 1-04',
    'Airship - Lower Core Segment 1-05',
    'Airship - Lower Core Segment 1-06',
    'Airship - Lower Core Segment 1-07',
    'Airship - Lower Core Segment 1-08',
    'Airship - Lower Core Segment 2-01',
    'Airship - Lower Core Segment 2-02',
    'Airship - Lower Core Segment 2-03',
    'Airship - Lower Core Segment 2-04',
    'Airship - Lower Core Segment 2-05',
    'Airship - Lower Core Segment 2-06',
    'Airship - Lower Core Segment 2-07',
    'Airship - Lower Core Segment 2-08',
    'Airship - Propulsion Duct 01',
    'Airship - Propulsion Duct 02',
    'Airship - Propulsion Duct 03',
    'Airship - Propulsion Duct 04',
    'Airship - Propulsion Duct 05',
    'Airship - Propulsion Duct 06',
    'Airship - Propulsion Duct 07',
    'Airship - Propulsion Duct 08',
    'Airship - Sun Deck Core Segment 1-01',
    'Airship - Sun Deck Core Segment 1-02',
    'Airship - Sun Deck Core Segment 1-03',
    'Airship - Sun Deck Core Segment 1-04',
    'Airship - Sun Deck Core Segment 1-05',
    'Airship - Sun Deck Core Segment 1-06',
    'Airship - Sun Deck Core Segment 1-07',
    'Airship - Sun Deck Core Segment 1-08',
    'Airship - Sun Deck Core Segment 2-01',
    'Airship - Sun Deck Core Segment 2-02',
    'Airship - Sun Deck Core Segment 2-03',
    'Airship - Sun Deck Core Segment 2-04',
    'Airship - Sun Deck Core Segment 2-05',
    'Airship - Sun Deck Core Segment 2-06',
    'Airship - Sun Deck Core Segment 2-07',
    'Airship - Sun Deck Core Segment 2-08',
    'Arrival',
    'Bar - Stool 1 | bar_chair_round_01',
    'Bar - Stool 2 | bar_chair_round_01',
    'Bar - Stool 3 | bar_chair_round_01',
    'Bar Lounge',
    'Bedroom One - Books | catalogue_softcover_01_cover10',
    'Bedroom One - Books | catalogue_softcover_01_cover26',
    'Bedroom One - Books | catalogue_softcover_01_cover57',
    'Bedroom One - Plant | pachira_aquatica_01_bark_a',
    'Bedroom Two - Books | catalogue_softcover_01_cover10',
    'Bedroom Two - Books | catalogue_softcover_01_cover26',
    'Bedroom Two - Books | catalogue_softcover_01_cover57',
    'Bedroom Two - Plant | pachira_aquatica_01_bark_a',
    'Central Staircase - Curved Segment A',
    'Central Staircase 02 - Curved Segment A',
    'Cylinder.001',
    'Cylinder.002',
    'Cylinder.003',
    'Cylinder.004',
    'Cylinder.005',
    'Cylinder.006',
    'Cylinder.007',
    'Date palm 01 - Potted edible Phoenix',
    'Date palm 02 - Potted edible Phoenix',
    'Date palm 03 - Potted edible Phoenix',
    'Date palm 04 - Potted edible Phoenix',
    'Date palm 05 - Potted edible Phoenix',
    'Date palm 06 - Potted edible Phoenix',
    'Date palm 07 - Potted edible Phoenix',
    'Date palm 08 - Potted edible Phoenix',
    'Dining - Chair E1 | dining_chair_02',
    'Dining - Chair E2 | dining_chair_02',
    'Dining - Chair E3 | dining_chair_02',
    'Dining - Chair E4 | dining_chair_02',
    'Dining - Chair W1 | dining_chair_02',
    'Dining - Chair W2 | dining_chair_02',
    'Dining - Chair W3 | dining_chair_02',
    'Dining - Chair W4 | dining_chair_02',
    'Dressing - Tall Table | side_table_tall_01',
    'Dressing and Vanity',
    'Drink - Cork Coaster',
    'Drink - Iced Tea',
    'Drink - Paper Straw',
    'Grape vines - Grounded lower stems',
    'Kitchen',
    'Kitchen - Chair N1 | dining_chair_02',
    'Kitchen - Chair N2 | dining_chair_02',
    'Kitchen - Chair N3 | dining_chair_02',
    'Kitchen - Chair S1 | dining_chair_02',
    'Kitchen - Chair S2 | dining_chair_02',
    'Kitchen - Chair S3 | dining_chair_02',
    'Kitchen - Stool 1 | bar_chair_round_01',
    'Kitchen - Stool 2 | bar_chair_round_01',
    'Kitchen - Stool 3 | bar_chair_round_01',
    'Kitchen - Stool 4 | bar_chair_round_01',
    'Kitchen - Tea Set | tea_set_01_plate_large_square_01',
    'Kitchen - Tea Set | tea_set_01_teapot_01',
    'Kitchen Light Fittings',
    'Library - Cabinet | vintage_cabinet_01_body',
    'Library - Chess Set | piece_bishop_black_01',
    'Library - Chess Set | piece_bishop_black_02',
    'Library - Chess Set | piece_bishop_white_01',
    'Library - Chess Set | piece_bishop_white_02',
    'Library - Chess Set | piece_knight_black_01',
    'Library - Chess Set | piece_knight_black_02',
    'Library - Chess Set | piece_knight_white_01',
    'Library - Chess Set | piece_knight_white_02',
    'Library - Chess Table | side_table_tall_01',
    'Library - Clock | vintage_grandfather_clock_01_HourHand',
    'Library - Gamepad | gamepad',
    'Library - Lounge Chair | mid_century_lounge_chair',
    'Library - Main Sofa | sofa_03',
    'Library - Plant East | pachira_aquatica_01_bark_a',
    'Library - Table Books | catalogue_softcover_01_cover10',
    'Library - Table Books | catalogue_softcover_01_cover26',
    'Library - Table Books | catalogue_softcover_01_cover57',
    'Library - Tea Set | tea_set_01_plate_large_square_01',
    'Library - Tea Set | tea_set_01_teapot_01',
    'Lounge - Chair B | mid_century_lounge_chair',
    'Lounge - Drinks Table | side_table_tall_01',
    'Lounge - Gamepad | gamepad',
    'Lounge - Sofa | sofa_03',
    'Lounge - Tea | tea_set_01_plate_large_square_01',
    'Lounge - Tea | tea_set_01_teapot_01',
    'Lower Deck - Bathroom Aft Fittings',
    'Lower Deck - Bathroom Forward Fittings',
    'Lower Deck - Laundry and Utility Joinery',
    'Lower Deck - Library Ladder',
    'Lower Deck - Library Projector',
    'Media - Gamepad | gamepad',
    'Media - Lounge Chair | mid_century_lounge_chair',
    'Media - Main Sofa | sofa_03',
    'Natural root flares - orchard and palms',
    'Orchard 01 - Orange tree and planter',
    'Orchard 02 - Apple tree and planter',
    'Orchard 03 - Peach tree and planter',
    'Orchard 04 - Pear tree and planter',
    'Orchard 05 - Plum tree and planter',
    'Orchard 06 - Orange tree and planter',
    'Orchard 07 - Apple tree and planter',
    'Orchard 08 - Peach tree and planter',
    'Orchard 09 - Pear tree and planter',
    'Orchard 10 - Plum tree and planter',
    'Orchard 11 - Orange tree and planter',
    'Orchard 12 - Apple tree and planter',
    'Orchard 13 - Peach tree and planter',
    'Orchard 14 - Pear tree and planter',
    'Orchard 15 - Plum tree and planter',
    'Patio Pitcher - Clear glass with handle and pouring spout',
    'Patio Table - Round Molded Top',
    'Patio Table - Underside Apron',
    'Quiet - Books | catalogue_softcover_01_cover10',
    'Quiet - Books | catalogue_softcover_01_cover26',
    'Quiet - Books | catalogue_softcover_01_cover57',
    'Quiet - Chess | piece_bishop_black_01',
    'Quiet - Chess | piece_bishop_black_02',
    'Quiet - Chess | piece_bishop_white_01',
    'Quiet - Chess | piece_bishop_white_02',
    'Quiet - Chess | piece_knight_black_01',
    'Quiet - Chess | piece_knight_black_02',
    'Quiet - Chess | piece_knight_white_01',
    'Quiet - Chess | piece_knight_white_02',
    'Quiet - Lounge Chair | mid_century_lounge_chair',
    'Second Drink - Cork Coaster',
    'Second Drink - Iced Tea',
    'Second Drink - Paper Straw',
    'Wailau - Mist 01',
    'Wailau - Mist 02',
    'Wailau - Mist 03',
    'Wailau - Mist 04',
    'Wailau - Mist 05',
    'Wailau - Mist 06',
    'Wailau - Mist 07',
    'Wailau - Mist 08',
    'Wailau - Mist 09',
    'Wailau - Mist 10',
    'Wedding arbor - Trained grape vines, lobed leaves and hanging fruit',
    'bar_chair_round_01',
    'catalogue_softcover_01_cover10',
    'catalogue_softcover_01_cover26',
    'catalogue_softcover_01_cover57',
    'dining_chair_02',
    'gamepad',
    'mid_century_lounge_chair',
    'pachira_aquatica_01_bark_a',
    'piece_bishop_black_01',
    'piece_bishop_black_02',
    'piece_bishop_white_01',
    'piece_bishop_white_02',
    'piece_knight_black_01',
    'piece_knight_black_02',
    'piece_knight_white_01',
    'piece_knight_white_02',
    'side_table_tall_01',
    'sofa_03',
    'tea_set_01_plate_large_square_01',
    'tea_set_01_teapot_01',
    'vintage_cabinet_01_body',
    'vintage_grandfather_clock_01_HourHand',
]

cur = open(CURRENT).read().strip()
if os.path.basename(cur) == OUT_NAME:
    raise SystemExit('refusing to re-run: CURRENT already points at the f008 output')
OUT_BLEND = os.path.join(os.path.dirname(cur), OUT_NAME)

report = {'targets': len(NAMES), 'triangulated': [], 'skipped': [], 'missing': [],
          'shared_copies': 0, 'ngons_before': 0, 'ngons_after': 0,
          'tris_before': 0, 'tris_after': 0,
          'uv_layer_changed': [], 'material_changed': []}

for n in NAMES:
    o = bpy.data.objects.get(n)
    if o is None:
        report['missing'].append(n)
        continue
    if o.type != 'MESH' or o.data is None:
        report['skipped'].append({'name': n, 'type': o.type})
        continue
    mesh = o.data
    ng_before = sum(1 for p in mesh.polygons if len(p.vertices) > 4)
    tri_before = sum(len(p.vertices) - 2 for p in mesh.polygons)
    uv_before = [uv.name for uv in mesh.uv_layers]
    mat_before = [s.material.name if s.material else None for s in o.material_slots]
    if mesh.users > 1:
        mesh = mesh.copy()
        o.data = mesh
        report['shared_copies'] += 1
    bm = bmesh.new()
    bm.from_mesh(mesh)
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons, quad_method='BEAUTY', ngon_method='BEAUTY')
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    ng_after = sum(1 for p in mesh.polygons if len(p.vertices) > 4)
    tri_after = sum(len(p.vertices) - 2 for p in mesh.polygons)
    uv_after = [uv.name for uv in mesh.uv_layers]
    mat_after = [s.material.name if s.material else None for s in o.material_slots]
    if uv_after != uv_before:
        report['uv_layer_changed'].append({'name': n, 'before': uv_before, 'after': uv_after})
    if mat_after != mat_before:
        report['material_changed'].append({'name': n, 'before': mat_before, 'after': mat_after})
    report['ngons_before'] += ng_before
    report['ngons_after'] += ng_after
    report['tris_before'] += tri_before
    report['tris_after'] += tri_after
    report['triangulated'].append({'name': n, 'ngons_before': ng_before, 'ngons_after': ng_after,
                                   'tris_before': tri_before, 'tris_after': tri_after,
                                   'uv_layers': uv_after})

assert not report['missing'], 'names not in the blend: %r' % report['missing'][:5]
assert report['ngons_after'] == 0, 'ngons remain: %d' % report['ngons_after']
assert not report['uv_layer_changed'], 'UV layers changed: %r' % report['uv_layer_changed'][:3]
assert not report['material_changed'], 'materials changed: %r' % report['material_changed'][:3]

os.makedirs(os.path.dirname(REPORT), exist_ok=True)
with open(REPORT, 'w') as f:
    json.dump(report, f, indent=1)

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
with open(CURRENT, 'w') as fh:
    fh.write(OUT_BLEND + '\n')

print('FIX OK: %d objects triangulated (%d shared copies), ngons %d -> %d, '
      'loop-tris %d -> %d' % (len(report['triangulated']), report['shared_copies'],
                              report['ngons_before'], report['ngons_after'],
                              report['tris_before'], report['tris_after']))
print('saved %s; CURRENT -> it; skipped %r; report %s'
      % (OUT_BLEND, report['skipped'], REPORT))