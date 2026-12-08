"""Verify the oas-f005 glb before importing. Pure python, no Blender needed.

f005 is a POSITION-only change (61 floating props settled onto their supports), so unlike
verify_oas_f004_glb.py this does not gate on TEXCOORD_1: it reports the hierarchy shape and the
attribute coverage as information, and only fails when a primitive carries no NORMAL at all.
Usage: python3 blender/verify_oas_f005_glb.py [glb path]
"""
import json, struct, sys

GLB = sys.argv[1] if len(sys.argv) > 1 else '/media/rhy/data/OpenAirShipsUE/Import/airship_oas_f005.glb'
with open(GLB, 'rb') as f:
    data = f.read()
magic, version, length = struct.unpack('<III', data[:12])
assert magic == 0x46546C67, 'not a GLB'
off = 12
js = None
while off < length:
    clen, ctype = struct.unpack('<II', data[off:off + 8])
    chunk = data[off + 8:off + 8 + clen]
    if ctype == 0x4E4F534A:
        js = json.loads(chunk.decode('utf-8'))
    off += 8 + clen
assert js is not None, 'no JSON chunk'

meshes = js.get('meshes', [])
nodes = js.get('nodes', [])
mats = js.get('materials', [])
nprim = 0
no_normal = []
uv0 = uv1 = 0
for mi, m in enumerate(meshes):
    for pi, p in enumerate(m.get('primitives', [])):
        nprim += 1
        attrs = p.get('attributes', {})
        if 'NORMAL' not in attrs:
            no_normal.append((mi, pi))
        uv0 += 'TEXCOORD_0' in attrs
        uv1 += 'TEXCOORD_1' in attrs

children = [i for i, nd in enumerate(nodes) if nd.get('children')]
roots = [i for i in range(len(nodes)) if not any(i in nd.get('children', []) for nd in nodes)]
used_mats = sorted({p.get('material') for m in meshes for p in m.get('primitives', [])
                    if 'material' in p})
print('GLB %s: meshes=%d nodes=%d primitives=%d materials=%d used_by_prims=%d' % (
    GLB, len(meshes), len(nodes), nprim, len(mats), len(used_mats)))
print('  hierarchy: %d nodes with children, %d root nodes (expect 35 roots)' % (
    len(children), len(roots)))
print('  attributes: NORMAL %d/%d, TEXCOORD_0 %d/%d, TEXCOORD_1 %d/%d primitives' % (
    nprim - len(no_normal), nprim, uv0, nprim, uv1, nprim))
if no_normal:
    print('FAIL: primitives with no NORMAL:', no_normal[:20])
    sys.exit(1)
print('OK: every primitive carries NORMAL')