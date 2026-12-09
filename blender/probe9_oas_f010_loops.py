"""READ-ONLY probe #9 - how many of the 133 can trap (3)'s conservative fill actually close?

Trap (3) caps hole-filling at boundary loops under ~16 edges. This measures, for every one of
the 133 gone objects on the f009 master, the size of every boundary loop, so we know which
objects a conservative fill can close at all and which would need a blind lid.

Run on the f009 master:
  flatpak run org.blender.Blender -b <f009.blend> --python <abs>/probe9_oas_f010_loops.py -- <gone-ids>
Writes blender/audit/out/oas_f010_loops.json
"""
import json
import os
import sys

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'audit', 'out', 'oas_f010_loops.json')
GONE = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else \
    os.path.join(HERE, '..', '..', '..', 'tasks', 'oas-f010-gone-ids.txt')
CAP = 16


def boundary_loops(bm):
    bm.verts.index_update()
    beds = [e for e in bm.edges if len(e.link_faces) == 1]
    seen = set()
    loops = []
    for e in beds:
        if id(e) in seen:
            continue
        stack = [e]
        comp = []
        vis = set()
        while stack:
            ed = stack.pop()
            if id(ed) in vis:
                continue
            vis.add(id(ed))
            comp.append(ed)
            for v in ed.verts:
                for e2 in v.link_edges:
                    if len(e2.link_faces) == 1 and id(e2) not in vis:
                        stack.append(e2)
        for ed in comp:
            seen.add(id(ed))
        deg = {}
        for ed in comp:
            for v in ed.verts:
                deg[v.index] = deg.get(v.index, 0) + 1
        closed = all(d == 2 for d in deg.values())
        loops.append({'edges': len(comp), 'closed': closed})
    return loops


names = []
with open(GONE) as f:
    for line in f:
        line = line.strip()
        if line.startswith('nonmanifold:'):
            names.append(line[len('nonmanifold:'):])

report = {'master': os.path.basename(bpy.data.filepath or '(unsaved)'), 'objects': {}}
for n in names:
    o = bpy.data.objects.get(n)
    if o is None:
        report['objects'][n] = {'missing': True}
        continue
    bm = bmesh.new()
    bm.from_mesh(o.data)
    lp = boundary_loops(bm)
    bm.free()
    sizes = sorted((x['edges'] for x in lp), reverse=True)
    over = [s for s in sizes if s > CAP]
    report['objects'][n] = {
        'loops': len(lp), 'max_loop': sizes[0] if sizes else 0,
        'loops_over_cap': len(over), 'over_cap_edges': sum(over),
        'total_boundary_edges': sum(sizes),
        'closable_by_cap': (sum(over) == 0),
        'top_sizes': sizes[:8],
    }

with open(OUT, 'w') as f:
    json.dump(report, f, indent=1)
print('PROBE9 WROTE', OUT)
ok = [n for n, r in report['objects'].items() if not r.get('missing') and r['closable_by_cap']]
bad = [n for n, r in report['objects'].items() if not r.get('missing') and not r['closable_by_cap']]
print('objects: %d   closable by the %d-edge cap: %d   needing a blind lid: %d'
      % (len(report['objects']), CAP, len(ok), len(bad)))
for n in sorted(bad, key=lambda x: -report['objects'][x]['over_cap_edges']):
    r = report['objects'][n]
    print('  BLIND %-52s loops=%3d over=%3d edges=%7d top=%s'
          % (n[:52], r['loops'], r['loops_over_cap'], r['over_cap_edges'], r['top_sizes']))