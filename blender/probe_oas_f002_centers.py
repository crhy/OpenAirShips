"""READ-ONLY probe v5: exact world bbox of each of the 40 targets, to compare against the UE
actor centres in out/probe_f002_run.log before re-importing (positions must not move).
No saving."""
import bpy

targets = [o for o in bpy.data.objects
           if o.type == 'MESH' and o.name.startswith('Airship - ')
           and ('Core Segment' in o.name or 'Propulsion Duct' in o.name)]
for o in sorted(targets, key=lambda x: x.name):
    mw = o.matrix_world
    pts = [mw @ v.co for v in o.data.vertices]
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    c = [(lo[i] + hi[i]) / 2 for i in range(3)]
    print('BB %r lo=%s hi=%s centre=%s' % (
        o.name, [round(x, 3) for x in lo], [round(x, 3) for x in hi],
        [round(x, 3) for x in c]))
print('PROBE5 DONE')