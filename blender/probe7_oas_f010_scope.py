"""READ-ONLY probe #7 - scope of the base-vs-evaluated blind spot, and the knolls' hole shape.

Probe6 proved two things on the f009 master: the knolls' EVALUATED mesh (SUBSURF ->
SOLIDIFY -> BEVEL) is already watertight (nm 0) while its BASE mesh carries all 918
boundary edges, and closing that base alone turns all 8 pairs into criticals. Two things
decide what to do about it:

1. How many of the 133 gone objects are in the same situation - base nm > 0 but evaluated
   nm == 0 because a modifier closes the sheet? Those findings are artefacts of auditing
   the mesh UE never receives.
2. What shape are the knolls' boundary loops? Blind holes_fill bridges whatever loop it
   meets; trap (3) caps it at ~16 edges. Large loops mean the fill is inventing ground.

Run on the f009 master:
  flatpak run org.blender.Blender -b <f009.blend> --python <abs>/probe7_oas_f010_scope.py
Writes blender/audit/out/oas_f010_scope.json
"""
import json
import sys
import os

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'audit', 'out', 'oas_f010_scope.json')
GONE = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else \
    os.path.join(HERE, '..', '..', '..', 'tasks', 'oas-f010-gone-ids.txt')
KNOLL = 'Meandering meadow knolls - tile path reveal'


def census(me):
    b = w = i = 0
    bm = bmesh.new()
    bm.from_mesh(me)
    for e in bm.edges:
        n = len(e.link_faces)
        if n == 1:
            b += 1
        elif n == 0:
            w += 1
        elif n > 2:
            i += 1
    bm.free()
    return {'boundary': b, 'wire': w, 'interior': i, 'nm': b + w + i}


def loops(bm):
    beds = [e for e in bm.edges if len(e.link_faces) == 1]
    seen = set()
    sizes = []
    for e in beds:
        if e.index in seen:
            continue
        stack = [e]
        vis = set()
        while stack:
            ed = stack.pop()
            if ed.index in vis:
                continue
            vis.add(ed.index)
            for v in ed.verts:
                for e2 in v.link_edges:
                    if len(e2.link_faces) == 1 and e2.index not in vis:
                        stack.append(e2)
        for ed in vis:
            seen.add(ed)
        sizes.append(len(vis))
    return sizes


names = []
if os.path.exists(GONE):
    with open(GONE) as f:
        for line in f:
            line = line.strip()
            if line.startswith('nonmanifold:'):
                names.append(line[len('nonmanifold:'):])

dg = bpy.context.evaluated_depsgraph_get()
report = {'master': os.path.basename(bpy.data.filepath or '(unsaved)'), 'gone_count': len(names),
          'objects': {}, 'knoll_loops': None}

for n in names:
    o = bpy.data.objects.get(n)
    if o is None:
        report['objects'][n] = {'missing': True}
        continue
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    report['objects'][n] = {'base': census(o.data), 'evaluated': census(me),
                            'mods': [m.type for m in o.modifiers],
                            'shared': o.data.users}
    if me.users == 0:
        pass
    ev.to_mesh_clear()

knoll = bpy.data.objects.get(KNOLL)
if knoll is not None:
    bm = bmesh.new()
    bm.from_mesh(knoll.data)
    sz = sorted(loops(bm), reverse=True)
    report['knoll_loops'] = {'loops': len(sz), 'max': sz[0] if sz else 0,
                             'over16': sum(1 for s in sz if s > 16),
                             'sizes_top20': sz[:20], 'total_edges': sum(sz)}
    bm.free()

with open(OUT, 'w') as f:
    json.dump(report, f, indent=1)
print('PROBE7 WROTE', OUT)
print('gone objects:', report['gone_count'])
both = ev0 = base_only = 0
rows = []
for n, r in report['objects'].items():
    if r.get('missing'):
        continue
    b, e = r['base']['nm'], r['evaluated']['nm']
    if b > 0 and e == 0:
        ev0 += 1
    if b > 0:
        base_only += 1
    rows.append((n, b, e, r['mods'], r['shared']))
print('base nm>0: %d   of those evaluated nm==0: %d' % (base_only, ev0))
for n, b, e, mods, sh in sorted(rows, key=lambda x: -x[1]):
    print('  %-52s base_nm=%7d ev_nm=%7d shared=%d mods=%s' % (n[:52], b, e, sh, mods))
print('KNOLL LOOPS', report['knoll_loops'])