"""READ-ONLY probe for oas-f002 (v2): hierarchy/chunk of the 40 hull objects, their material
UVMap node names, and the UV convention of adjacent hull objects. No saving."""
import bpy

def root(o):
    while o.parent:
        o = o.parent
    return o

def parents(o):
    out = []; p = o.parent
    while p:
        out.append(p.name); p = p.parent
    return out

def cols(o):
    return [c.name for c in o.users_collection]

SKIP = ('_Asset Templates', 'PH Template', 'Hero Cameras', 'Tour Cameras')

def classify(o):
    r = root(o); c = cols(r)
    if any(x.startswith(SKIP) for x in c):
        return None
    if r.name == 'Airship - Complete Exterior':
        return 'hull'
    if any(x.startswith('90 - Environment') for x in c):
        return 'valley'
    if any(x.startswith('Library') for x in c):
        return 'lower1'
    if any(x.startswith('Lounge') for x in c):
        return 'lower2'
    if any(x.startswith(('Kitchen', 'Bathroom', 'Bedroom')) for x in c):
        return 'lower3'
    if any(x.startswith(('Laundry', 'Lower Deck')) for x in c):
        return 'lower4'
    return 'main'

def uv_stats(me):
    out = []
    for u in me.uv_layers:
        n = min(len(u.data), 200000)
        us = [u.data[i].uv[0] for i in range(n)]
        vs = [u.data[i].uv[1] for i in range(n)]
        out.append((u.name, round(min(us), 3), round(max(us), 3), round(min(vs), 3), round(max(vs), 3)))
    return out

def mat_uvmap_names(o):
    names = []
    for slot in o.material_slots:
        m = slot.material
        if m is None or m.node_tree is None:
            continue
        for n in m.node_tree.nodes:
            if n.bl_idname == 'ShaderNodeUVMap':
                names.append((m.name, n.uv_map))
    return names

targets = [o for o in bpy.data.objects
           if o.type == 'MESH' and o.name.startswith('Airship - ')
           and ('Core Segment' in o.name or 'Propulsion Duct' in o.name)]
print('PROBE targets: %d' % len(targets))

fam = {}
for o in sorted(targets, key=lambda x: x.name):
    me = o.data
    key = me.name
    first = key not in fam
    fam[key] = first
    print('OBJ %r mesh=%r verts=%d faces=%d root=%r parents=%s cols=%s chunk=%s uvs=%s matuv=%s' %
          (o.name, key, len(me.vertices), len(me.polygons), root(o).name, parents(o), cols(o),
           classify(o), [u.name for u in me.uv_layers], mat_uvmap_names(o)))
    if first:
        n = max(1, len(me.vertices) // 20)
        xs = [o.matrix_world @ me.vertices[i].co for i in range(0, len(me.vertices), n)]
        bb = (min(v.x for v in xs), min(v.y for v in xs), min(v.z for v in xs),
              max(v.x for v in xs), max(v.y for v in xs), max(v.z for v in xs))
        print('   bbox=%s mats=%s' % (tuple(round(b, 3) for b in bb),
                                      [s.material.name if s.material else None for s in o.material_slots]))

ext = bpy.data.objects.get('Airship - Complete Exterior')
print('\n=== root Airship - Complete Exterior ===')
if ext is None:
    print('MISSING')
else:
    me = ext.data
    print('type=%s mesh=%r verts=%d faces=%d chunk=%s uvs=%s children=%d' %
          (ext.type, me.name if me else None, len(me.vertices) if me else -1,
           len(me.polygons) if me else -1, classify(ext),
           [u.name for u in me.uv_layers] if me else None, len(ext.children)))
    print('child_names=%s' % sorted(c.name for c in ext.children)[:60])
    if me and me.uv_layers:
        print('uv_stats=%s' % uv_stats(me))
        print('matuv=%s' % mat_uvmap_names(ext))

print('\n=== UV convention: layer-name census over all mesh objects ===')
census = {}
zero_uv = 0
for o in bpy.data.objects:
    if o.type != 'MESH' or o.data is None:
        continue
    names = tuple(u.name for u in o.data.uv_layers)
    census[names] = census.get(names, 0) + 1
    if not names:
        zero_uv += 1
print('zero-uv objects=%d' % zero_uv)
for k, v in sorted(census.items(), key=lambda kv: -kv[1]):
    print('  %d objects: uv_layers=%s' % (v, list(k)))

print('\n=== neighbors: Airship-* objects that HAVE uv layers (up to 20) ===')
neigh = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('Airship - ')
         and o.data.uv_layers and o not in targets]
print('count=%d' % len(neigh))
shown = 0
for o in sorted(neigh, key=lambda x: x.name):
    if shown >= 20:
        break
    shown += 1
    me = o.data
    print('OBJ %r mesh=%r root=%r chunk=%s uvs=%s matuv=%s' %
          (o.name, me.name, root(o).name, classify(o),
           [u.name for u in me.uv_layers], mat_uvmap_names(o)))
    print('   uv_stats=%s' % uv_stats(me))
    print('   mats=%s' % [s.material.name if s.material else None for s in o.material_slots])

print('\n=== users of Stone Tile / Exterior materials with uv range (up to 12) ===')
shown = 0
for o in bpy.data.objects:
    if o.type != 'MESH' or o.data is None or not o.data.uv_layers or shown >= 12:
        continue
    mnames = [s.material.name for s in o.material_slots if s.material]
    if any('Stone Tile' in (m or '') for m in mnames):
        shown += 1
        print('OBJ %r chunk=%s uvs=%s uv_stats=%s matuv=%s' %
              (o.name, classify(o), [u.name for u in o.data.uv_layers],
               uv_stats(o.data), mat_uvmap_names(o)))
print('PROBE DONE')