"""READ-ONLY probe #8 - is "measure nonmanifold on the evaluated mesh" safe?

Probe7 found exactly 2 of the 133 gone ids whose EVALUATED mesh is already watertight while
the BASE mesh is not, because a SOLIDIFY modifier closes the open sheet:
  Meadow - Organic tree and vine planting beds   (BEVEL, SOLIDIFY)   base 924 -> ev 0
  Meandering meadow knolls - tile path reveal    (SUBSURF, SOLIDIFY, BEVEL) base 918 -> ev 0
UE receives the evaluated mesh, so those two findings measure geometry the level never
ships. Closing the base instead is forbidden by trap (3) (the knolls' 4 loops are
512/260/82/64 edges) and probe6 proved it creates 8 critical interpenetrations.

Before proposing that switch, this measures it over the WHOLE scene: for every non-excluded
visible MESH object, base nm vs evaluated nm. The switch is only safe if it can clear
findings and never add one - i.e. no object has evaluated nm > base nm.

Run on the f009 master:
  flatpak run org.blender.Blender -b <f009.blend> --python <abs>/probe8_oas_f010_evsafe.py
Writes blender/audit/out/oas_f010_evsafe.json
"""
import json
import os

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'audit', 'out', 'oas_f010_evsafe.json')
EXCL_COL = ('_Asset Templates', 'PH Template', '90 - Environment', 'Hero Cameras', 'Tour Cameras')


def nm_of(me):
    bm = bmesh.new()
    bm.from_mesh(me)
    n = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    bm.free()
    return n


def excluded(o):
    cs = o.users_collection
    return (not cs) or all(any(c.name.startswith(e) for e in EXCL_COL) for c in cs)


dg = bpy.context.evaluated_depsgraph_get()
report = {'master': os.path.basename(bpy.data.filepath or '(unsaved)'),
          'objects': {}, 'cleared': [], 'added': [], 'changed': []}

for o in bpy.data.objects:
    if o.type != 'MESH' or excluded(o) or not o.visible_get():
        continue
    base = nm_of(o.data)
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    evn = nm_of(me)
    ev.to_mesh_clear()
    rec = {'base': base, 'evaluated': evn, 'mods': [m.type for m in o.modifiers],
           'users': o.data.users}
    report['objects'][o.name] = rec
    if base > 0 and evn == 0:
        report['cleared'].append((o.name, base, rec['mods']))
    elif evn > base:
        report['added'].append((o.name, base, evn, rec['mods']))
    elif base != evn:
        report['changed'].append((o.name, base, evn, rec['mods']))

with open(OUT, 'w') as f:
    json.dump(report, f, indent=1)
print('PROBE8 WROTE', OUT)
print('mesh objects measured: %d' % len(report['objects']))
print('CLEARED (base>0, evaluated==0): %d' % len(report['cleared']))
for n, b, mods in report['cleared']:
    print('   %-56s base=%7d mods=%s' % (n[:56], b, mods))
print('ADDED (evaluated > base): %d' % len(report['added']))
for n, b, e, mods in report['added']:
    print('   %-56s base=%7d ev=%7d mods=%s' % (n[:56], b, e, mods))
print('CHANGED (both >0, different): %d' % len(report['changed']))
for n, b, e, mods in report['changed'][:40]:
    print('   %-56s base=%7d ev=%7d mods=%s' % (n[:56], b, e, mods))