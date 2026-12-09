"""READ-ONLY probe #5 for the 8 NEW critical interpenetrations.

Probe3 showed the knolls hierarchy's EVALUATED mesh changed between the f009 and f010
masters (152,672 -> 158,194 verts, bbox x/y shrinking ~0.15 m), while the fix report says
the knolls' BASE mesh only gained 4 fill faces and lost 26 welded verts. That gap can only
come from a modifier (or from mesh children the report never saw). This probe dumps, for
every target root, the whole member tree with each member's modifiers, base and evaluated
counts/bboxes, so the cause is measured instead of guessed.

Run once per master:
  flatpak run org.blender.Blender -b <master.blend> --python <abs>/probe5_oas_f010_knolls_stack.py
Writes blender/audit/out/oas_f010_stack_<masterstem>.json
"""
import json
import os

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
_mstem = os.path.splitext(os.path.basename(bpy.data.filepath or 'none'))[0]
OUT = os.path.join(HERE, 'audit', 'out', 'oas_f010_stack_%s.json' % _mstem.replace(' ', '_'))

EXCL_COL = ('_Asset Templates', 'PH Template', '90 - Environment', 'Hero Cameras', 'Tour Cameras')

TARGETS = [
    'Meandering meadow knolls - tile path reveal',
    'Edible wedding border - Strawberries -4.25 -1.3',
    'Patio Table - Round Molded Top',
    'Sophia - Standing friend - Renderpeople',
    'Water feature - Lily pads and blossoms',
    'Water feature - River stone pond rim and cascade',
]


def excluded(o):
    cs = o.users_collection
    return (not cs) or all(any(c.name.startswith(e) for e in EXCL_COL) for c in cs)


def bb_of(pts):
    if not pts:
        return None
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    zs = [p[2] for p in pts]
    return [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3),
            round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)]


dg = bpy.context.evaluated_depsgraph_get()
report = {'master': os.path.basename(bpy.data.filepath or '(unsaved)'), 'roots': {}}

for name in TARGETS:
    o = bpy.data.objects.get(name)
    if o is None:
        report['roots'][name] = {'missing': True}
        continue
    rec = {'type': o.type, 'excluded': excluded(o),
           'parent': o.parent.name if o.parent else None,
           'matrix_scale': [round(s, 4) for s in o.matrix_world.to_scale()],
           'members': []}
    st = [o]
    order = []
    while st:
        c = st.pop()
        order.append(c)
        st.extend(c.children)
    for c in order:
        if c.type != 'MESH':
            rec['members'].append({'name': c.name, 'type': c.type,
                                   'children': [k.name for k in c.children]})
            continue
        ev = c.evaluated_get(dg)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        mw = c.matrix_world
        epts = [tuple(mw @ v.co) for v in me.vertices]
        bpts = [tuple(mw @ v.co) for v in c.data.vertices]
        bm = bmesh.new()
        bm.from_mesh(c.data)
        beds = sum(1 for e in bm.edges if len(e.link_faces) == 1)
        bm.free()
        rec['members'].append({
            'name': c.name, 'type': 'MESH', 'mesh': c.data.name,
            'mods': [{'name': m.name, 'type': m.type,
                      'show_render': m.show_render, 'show_viewport': m.show_viewport}
                     for m in c.modifiers],
            'base_verts': len(c.data.vertices), 'base_faces': len(c.data.polygons),
            'base_boundary': beds,
            'ev_verts': len(me.vertices), 'ev_tris': len(me.loop_triangles),
            'base_bbox': bb_of(bpts), 'ev_bbox': bb_of(epts),
        })
        ev.to_mesh_clear()
    report['roots'][name] = rec

with open(OUT, 'w') as f:
    json.dump(report, f, indent=1)
print('PROBE5 WROTE', OUT)
for name, rec in report['roots'].items():
    if rec.get('missing'):
        print('MISSING', name)
        continue
    print('== %s  type=%s parent=%s scale=%s' % (name, rec['type'], rec['parent'],
                                                 rec['matrix_scale']))
    for m in rec['members']:
        if m['type'] != 'MESH':
            print('   %-6s %-46s children=%s' % (m['type'], m['name'][:46], m['children']))
            continue
        print('   MESH %-44s mesh=%-34s bv=%6d bf=%6d bed=%5d ev=%7d evtri=%7d' %
              (m['name'][:44], m['mesh'][:34], m['base_verts'], m['base_faces'],
               m['base_boundary'], m['ev_verts'], m['ev_tris']))
        print('        base_bb=%s' % (m['base_bbox'],))
        print('        ev_bb  =%s' % (m['ev_bbox'],))
        for md in m['mods']:
            print('        mod %-30s %-22s vp=%s rn=%s' %
                  (md['name'][:30], md['type'], md['show_viewport'], md['show_render']))