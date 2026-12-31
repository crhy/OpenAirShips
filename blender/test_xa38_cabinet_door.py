"""xa38 gate for the cabinet-door pilot: run the builder twice, at two widths, and check the spec.

The issue's own test is the width change: change just the width in the source, reimport, and the
placed instance keeps its position and its material overrides. So this runs the builder at 48 cm
and again at 42 cm and asserts:

  * the recorded width follows the parameter,
  * the hinge pivot world point is unchanged (the placement did not move),
  * the material slots are the same two, in the same order (overrides survive a width change),
  * the slab thickness/height/pull are unchanged,
  * triangles are counted, no ngons, two UV layers, collision and source rights recorded,
  * a GLB was written for the UE commandlet.

Fails without `blender/cabinet_door_i38.py` (no spec file is produced).

Usage: python3 blender/test_xa38_cabinet_door.py
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER = os.path.dirname(HERE)
SPEC = os.path.join(HERE, 'audit', 'out', 'cabinet_door_i38.json')
MASTER = os.environ.get('OAS_XA38_MASTER') or open(os.path.join(HERE, 'CURRENT')).read().strip()


def run(width_cm):
    env = dict(os.environ, OAS_XA38_NOSAVE='1')
    cmd = ['flatpak', 'run', 'org.blender.Blender', '-b', MASTER,
           '--python', os.path.join(HERE, 'cabinet_door_i38.py'), '--', str(width_cm)]
    r = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=900)
    if r.returncode != 0:
        print(r.stdout[-3000:])
        print(r.stderr[-3000:], file=sys.stderr)
        raise SystemExit('blender run failed at width %s' % width_cm)
    with open(SPEC) as fh:
        return json.load(fh)


fails = []


def check(name, ok, detail=''):
    print('%-46s %s %s' % (name, 'PASS' if ok else 'FAIL', detail))
    if not ok:
        fails.append(name)


a = run(48.0)
b = run(42.0)

check('width follows the parameter', a['width_cm'] == 48.0 and b['width_cm'] == 42.0,
      '%s -> %s' % (a['width_cm'], b['width_cm']))
check('hinge pivot unchanged by the width change',
      a['hinge_pivot_world_m'] == b['hinge_pivot_world_m'], str(a['hinge_pivot_world_m']))
check('material slots unchanged', a['material_slots'] == b['material_slots'], str(a['material_slots']))
check('height/thickness/pull unchanged',
      (a['height_cm'], a['thickness_cm'], a['pull_cm']) == (b['height_cm'], b['thickness_cm'], b['pull_cm']))
check('triangles counted and non-zero', a['triangles'] > 0, str(a['triangles']))
check('no ngons', a['ngons'] == 0, str(a['ngons']))
check('two UV layers', len(a['uv_layers']) == 2, str(a['uv_layers']))
check('collision recorded', 'simple box' in a['collision'], a['collision'])
check('source rights recorded', len(a['source_rights']) > 20, a['source_rights'][:60])
check('GLB written', a['glb_bytes'] > 0, '%s %d bytes' % (a['glb'], a['glb_bytes']))
check('swing clearance measured', a['swing_worst_clearance_cm'] is not None,
      str(a['swing_worst_clearance_cm']))
check('width change does not change topology', a['triangles'] == b['triangles'],
      '%s -> %s' % (a['triangles'], b['triangles']))

print('%d failure(s)' % len(fails))
sys.exit(1 if fails else 0)