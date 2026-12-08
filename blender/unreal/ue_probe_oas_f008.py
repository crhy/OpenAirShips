"""READ-ONLY UE probe for oas-f008: which actors in Lvl_AirShip carry the 200 ngon objects
this task triangulates, and under which labels. Does NOT save. Run via commandlet:
  UnrealEditor-Cmd <uproject> -ExecCmds="py <abs>/ue_probe_oas_f008.py" -nullrhi -unattended -nosplash -log

Same matching as ue_probe_oas_f006.py: labels matched exactly (Blender name -> label:
spaces/commas/dots -> '_'), with a canon() fallback and a '___<child>' suffix count. The
full actor dump (ue_actors_oas_f008.json) reflects the level as it is now (post-f007 parked
import state; f007 was parked, its level changes were never merged).
"""
import json
import os
import re
import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
LEVEL = '/Game/AirShip/Lvl_AirShip'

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

log = lambda *a: unreal.log_warning('OAS_F008_PROBE ' + ' '.join(str(x) for x in a))


def canon(s):
    return re.sub(r'[^0-9A-Za-z]+', '_', str(s)).strip('_')


def label(s):
    return re.sub(r'[ ,.]', '_', str(s))


eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
unreal.EditorLoadingAndSavingUtils.load_map(LEVEL)
actors = eas.get_all_level_actors()
log('total actors %d' % len(actors))

rows = []
for a in actors:
    lbl = a.get_actor_label()
    sm = None
    for comp in a.get_components_by_class(unreal.StaticMeshComponent):
        m = comp.get_editor_property('static_mesh')
        if m:
            sm = m.get_path_name()
            break
    rows.append({'label': lbl, 'folder': str(a.get_folder_path()), 'mesh': sm,
                 'cls': a.get_class().get_name()})

with open(os.path.join(OUT, 'ue_actors_oas_f008.json'), 'w') as fp:
    json.dump(rows, fp, indent=1)
log('wrote %d actors to ue_actors_oas_f008.json' % len(rows))

by_label = {r['label']: r for r in rows}
by_canon = {}
for r in rows:
    by_canon.setdefault(canon(r['label']), []).append(r)

present, absent = [], []
for n in NAMES:
    L = label(n)
    roots = [by_label[L]] if L in by_label else []
    kids = [r for r in rows if r['label'].startswith(L + '___')]
    if not roots:
        roots = by_canon.get(canon(n), [])
    if roots or kids:
        present.append({'name': n, 'label': L,
                        'roots': [r['label'] for r in roots], 'kids': [r['label'] for r in kids]})
    else:
        absent.append(n)
log('present %d of %d; absent %d' % (len(present), len(NAMES), len(absent)))
for p in present:
    log('  %-60s roots=%s kids=%s' % (p['name'], p['roots'], p['kids']))
with open(os.path.join(OUT, 'ue_present_oas_f008.json'), 'w') as fp:
    json.dump({'present': present, 'absent': absent}, fp, indent=1)
log('PROBE DONE (no save)')
unreal.SystemLibrary.quit_editor()