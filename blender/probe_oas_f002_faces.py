"""READ-ONLY probe v3: which faces of the 40 targets use the Stone Tile slot (0) and how
they are oriented — decides the tile-UV projection. No saving."""
import bpy

fam = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or not o.name.startswith('Airship - '):
        continue
    if not ('Core Segment' in o.name or 'Propulsion Duct' in o.name):
        continue
    me = o.data
    key = me.name
    if key not in fam:
        fam[key] = {'objects': 0, 'slots': {}, 'slot0_nz': [], 'slot0_area': 0.0, 'faces': 0}
    f = fam[key]
    f['objects'] += 1
    f['faces'] += len(me.polygons)
    for p in me.polygons:
        mi = p.material_index
        f['slots'][mi] = f['slots'].get(mi, 0) + 1
        if mi == 0:
            f['slot0_nz'].append(abs(p.normal.z))
            f['slot0_area'] += p.area

for key, f in sorted(fam.items()):
    nz = f['slot0_nz']
    horiz = sum(1 for z in nz if z > 0.9)
    vert = sum(1 for z in nz if z < 0.1)
    mid = len(nz) - horiz - vert
    print('MESH %r objects=%d faces=%d slots=%s' % (key, f['objects'], f['faces'], sorted(f['slots'].items())))
    print('   slot0 faces=%d area=%.2f m2  nz>0.9:%d  nz<0.1:%d  mid:%d' %
          (len(nz), f['slot0_area'], horiz, vert, mid))
print('PROBE3 DONE')