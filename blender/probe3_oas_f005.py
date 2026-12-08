"""oas-f005 probe 3: parents of the patio parts / cabinet / bust / tea, floor top near the
cabinet, bust support z, tea cone bottom z. READ-ONLY, prints JSON."""
import bpy, json
from mathutils import Vector

dg = bpy.context.evaluated_depsgraph_get()
scn = bpy.context.scene
out = {}
targets = ['Patio Table - Round Molded Top', 'Patio Table - Underside Apron',
           'Patio Table - Splayed Leg 01', 'Patio Table - Splayed Leg 02',
           'Patio Table - Splayed Leg 03', 'Patio Table - Splayed Leg 04',
           'Library - Cabinet', 'Library - Bust',
           'Library - Cabinet | vintage_cabinet_01_body',
           'Drink - Ice Cube 04', 'Drink - Iced Tea',
           'Second Drink - Ice Cube 04', 'Second Drink - Iced Tea',
           'Pergola - Festoon cable -1', 'Pergola - Festoon cable 1',
           'Pergola - Warm bulb -1 00',
           'Lower Deck - Library Floor', 'Lower Deck - Library Rug', 'Quiet Lounge',
           'Kitchen - Herbs', 'Kitchen - Herb Plant']
for t in targets:
    o = bpy.data.objects.get(t)
    if o is None:
        out[t] = 'MISSING'
        continue
    out[t] = {'type': o.type, 'parent': o.parent.name if o.parent else None,
              'cols': [c.name for c in o.users_collection],
              'loc': [round(x, 4) for x in o.location]}

cx, cy = (7.209 + 9.276) / 2, (-12.706 + -11.17) / 2
for probe in [(cx, cy - 1.2, -14.0), (cx - 1.5, cy, -14.0), (cx, cy + 1.2, -14.0),
              (cx + 1.5, cy, -14.0)]:
    h, l, n, i, ob, mw = scn.ray_cast(dg, Vector(probe), Vector((0, 0, -1)), distance=5.0)
    out['floorprobe_%s' % (probe,)] = {'hit': ob.name if h else None,
                                       'z': round(l.z, 4) if h else None}

h, l, n, i, ob, mw = scn.ray_cast(dg, Vector((7.9, -11.9, -13.0)), Vector((0, 0, -1)), distance=5.0)
out['bust_support'] = {'hit': ob.name if h else None, 'z': round(l.z, 4) if h else None}

h, l, n, i, ob, mw = scn.ray_cast(dg, Vector((-8.266, -2.654, 18.60)), Vector((0, 0, -1)), distance=2.0)
out['tea_down'] = {'hit': ob.name if h else None, 'z': round(l.z, 4) if h else None}

print(json.dumps(out, indent=1))