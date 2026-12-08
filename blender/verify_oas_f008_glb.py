"""Verify the oas-f008 glb before importing: every mesh primitive must carry TEXCOORD_0 and
TEXCOORD_1 (both UV layers, preserved through triangulation) plus NORMAL. Pure python, no
Blender needed. Usage: python3 blender/verify_oas_f008_glb.py [glb path]
"""
import json, struct, sys

GLB = sys.argv[1] if len(sys.argv) > 1 else '/media/rhy/data/OpenAirShipsUE/Import/airship_oas_f008_ngons.glb'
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
bad = []
for mi, m in enumerate(meshes):
    for pi, p in enumerate(m.get('primitives', [])):
        nprim += 1
        attrs = p.get('attributes', {})
        missing = [t for t in ('TEXCOORD_0', 'TEXCOORD_1') if t not in attrs]
        if missing:
            bad.append((mi, pi, missing))
        if 'NORMAL' not in attrs:
            bad.append((mi, pi, ['NORMAL']))
used_mats = sorted({p.get('material') for m in meshes for p in m.get('primitives', [])
                    if 'material' in p})
print('GLB %s: meshes=%d nodes=%d primitives=%d materials=%d used_by_prims=%d' % (
    GLB, len(meshes), len(nodes), nprim, len(mats), len(used_mats)))
if bad:
    print('FAIL: primitives missing attributes:', bad[:20])
    sys.exit(1)
print('OK: every primitive carries TEXCOORD_0, TEXCOORD_1 and NORMAL')