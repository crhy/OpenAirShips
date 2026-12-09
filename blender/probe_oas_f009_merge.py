"""oas-f009 READ-ONLY probe: does a tiny merge close the 54,052 boundary edges WITHOUT
creating any new geometry? The f009 run cleared all 386 with aggressive hole-fills, but the
fills created 2 CRITICAL interpenetrations (Water feature - Gentle cascade 01/02 vs the pond
rim) and grew zero-area faces 1562 -> 2345. Raw census is boundary 54052 / wire 0 / interior
251 over the 386 objects, and 384 of 386 have ONLY boundary edges - so if those are duplicate
verts along seams, remove_doubles welds them into 2-face edges and adds nothing.

Stages measured per unique datablock (nothing is written, the blend is never saved):
  raw            -> census, zero-area, ngons, verts, faces
  clean          -> delete degenerate/dup faces, wire edges, loose verts
  merge          -> remove_doubles(1e-4)
  merge+clean    -> the candidate pipeline
  merge+clean+tri-> + triangulate faces with >4 verts, then clean

Reports how many datablocks reach nm == 0 at each stage, the census histogram, and the
zero-area / vertex growth per stage. Shape-key datablocks are measured with merge skipped.

    flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
        --python /home/rhy/strata-fleet/repos/OpenAirShips/blender/probe_oas_f009_merge.py
"""
import bpy
import bmesh
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
IDS = '/home/rhy/strata-fleet/tasks/oas-f009-gone-ids.txt'
OUT = os.path.join(HERE, 'audit', 'out', 'oas_f009_merge_probe.json')
MERGE_T = 1e-4
DEGENERATE = 1e-12
ZA_T = 1e-10


def census(bm):
    b = w = i = 0
    for e in bm.edges:
        n = len(e.link_faces)
        if n == 1:
            b += 1
        elif n == 0:
            w += 1
        elif n > 2:
            i += 1
    return b, w, i


def nm_of(bm):
    return sum(census(bm))


def clean(bm, thresh=DEGENERATE):
    bm.verts.index_update()
    bm.faces.index_update()
    kill = []
    seen = set()
    for f in bm.faces:
        if len(f.verts) < 3 or f.calc_area() < thresh:
            kill.append(f)
            continue
        k = frozenset(v.index for v in f.verts)
        if k in seen:
            kill.append(f)
        else:
            seen.add(k)
    if kill:
        bmesh.ops.delete(bm, geom=kill, context='FACES_ONLY')
    wire = [e for e in bm.edges if not e.link_faces]
    if wire:
        bmesh.ops.delete(bm, geom=wire, context='EDGES')
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')


def count_ngons(bm):
    return sum(1 for f in bm.faces if len(f.verts) > 4)


def count_za(bm):
    return sum(1 for f in bm.faces if f.calc_area() < ZA_T)


def snap(bm):
    return {'nm': nm_of(bm), 'census': list(census(bm)), 'verts': len(bm.verts),
            'faces': len(bm.faces), 'ngons': count_ngons(bm), 'za': count_za(bm)}


names = []
for ln in open(IDS):
    ln = ln.strip()
    if ln:
        names.append(ln.split(':', 1)[1] if ln.startswith('nonmanifold:') else ln)
assert len(names) == 386, len(names)
tset = set(names)

groups = {}
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name in tset:
        groups.setdefault(o.data.as_pointer(), []).append(o)
missing = [n for n in names if bpy.data.objects.get(n) is None
           or bpy.data.objects.get(n).type != 'MESH']
assert not missing, 'missing: %s' % missing

report = {'targets': len(names), 'unique_datablocks': len(groups),
          'objects': {}, 'errors': []}
print('PROBE merge: %d objects, %d unique datablocks' % (len(names), len(groups)), flush=True)

for gi, (ptr, objs) in enumerate(sorted(groups.items(), key=lambda kv: kv[1][0].name)):
    o0 = objs[0]
    me = o0.data
    has_sk = bool(me.shape_keys)
    rec = {'mesh': me.name, 'instances': len(objs), 'shape_keys': has_sk,
           'verts': len(me.vertices), 'faces': len(me.polygons),
           'uv_layers': [u.name for u in me.uv_layers], 'materials': len(me.materials)}

    bm = bmesh.new()
    bm.from_mesh(me)
    rec['raw'] = snap(bm)

    clean(bm)
    rec['clean'] = snap(bm)

    if has_sk:
        rec['merge'] = None
        rec['merge_clean'] = None
        rec['merge_clean_tri'] = None
    else:
        bm2 = bm.copy()
        bmesh.ops.remove_doubles(bm2, verts=bm2.verts[:], dist=MERGE_T)
        rec['merge'] = snap(bm2)
        bm2.free()

        bm3 = bm.copy()
        bmesh.ops.remove_doubles(bm3, verts=bm3.verts[:], dist=MERGE_T)
        clean(bm3)
        rec['merge_clean'] = snap(bm3)

        bm4 = bm3.copy()
        big = [f for f in bm4.faces if len(f.verts) > 4]
        if big:
            try:
                bmesh.ops.triangulate(bm4, faces=big)
            except Exception:
                pass
        clean(bm4)
        rec['merge_clean_tri'] = snap(bm4)
        bm4.free()
        bm3.free()

    bm.free()
    report['objects'][o0.name] = rec

    if gi % 40 == 0 or rec['merge_clean_tri'] and rec['merge_clean_tri']['nm'] > 0:
        mc = rec['merge_clean']
        print('[%d/%d] %-50s raw %5d -> clean %5d -> merge %5s -> m+c %5s%s' % (
            gi + 1, len(groups), o0.name[:50], rec['raw']['nm'], rec['clean']['nm'],
            rec['merge']['nm'] if rec['merge'] else 'sk',
            mc['nm'] if mc else 'sk',
            ' za %d->%d' % (rec['raw']['za'], mc['za']) if mc else ''), flush=True)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w') as f:
    json.dump(report, f, indent=1)


def tally(key):
    zs = 0
    hist = {}
    for r in report['objects'].values():
        s = r.get(key)
        if s is None:
            continue
        if s['nm'] == 0:
            zs += 1
        c = tuple(s['census'])
        hist[c] = hist.get(c, 0) + 1
    return zs, hist


print('--- stage results over %d objects ---' % len(report['objects']), flush=True)
for key in ('raw', 'clean', 'merge', 'merge_clean', 'merge_clean_tri'):
    zs, hist = tally(key)
    top = sorted(hist.items(), key=lambda kv: -kv[1])[:6]
    print('%-16s nm==0: %3d   census hist: %s' % (key, zs, top), flush=True)

tot_raw = sum(r['raw']['nm'] for r in report['objects'].values())
tot_mc = sum(r['merge_clean']['nm'] for r in report['objects'].values()
             if r['merge_clean'])
za_raw = sum(r['raw']['za'] for r in report['objects'].values())
za_mc = sum(r['merge_clean']['za'] for r in report['objects'].values()
            if r['merge_clean'])
v_raw = sum(r['raw']['verts'] for r in report['objects'].values())
v_mc = sum(r['merge_clean']['verts'] for r in report['objects'].values()
           if r['merge_clean'])
print('boundary/wire/interior total: raw nm %d -> merge+clean nm %d' % (tot_raw, tot_mc), flush=True)
print('zero-area faces: raw %d -> merge+clean %d (delta %+d)' % (za_raw, za_mc, za_mc - za_raw), flush=True)
print('verts: raw %d -> merge+clean %d (delta %+d)' % (v_raw, v_mc, v_mc - v_raw), flush=True)

resid = sorted((n, r['merge_clean']['nm'], r['merge_clean']['census'])
               for n, r in report['objects'].items()
               if r['merge_clean'] and r['merge_clean']['nm'] > 0)
print('residual after merge+clean: %d' % len(resid), flush=True)
for n, nm, c in resid[:40]:
    print('   %-52s nm=%4d census=%s' % (n[:52], nm, c), flush=True)
print('probe done -> %s' % OUT, flush=True)