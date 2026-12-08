"""Full vertical stack at sampled (ang, r): cast down from z=-9.0, recording
every hit (object + z) on the way to z=-17.5. Unambiguous section cut."""
import bpy, json, math

ROOT = '/media/rhy/data/OpenAirShipsBlender'
CX, CY = 0.923723, 0.925320
scn = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()

OUT = {}
for ang in (0, 45, 90, 135, 180, 225, 270, 315):
    rad = math.radians(ang)
    for r in [9, 11, 13, 15, 17, 19, 21, 23, 25, 27]:
        x, y = CX + r * math.cos(rad), CY + r * math.sin(rad)
        stacks = []
        origin = (x, y, -9.0)
        guard = 0
        while guard < 12:
            guard += 1
            res, loc, nrm, idx, ob, mat = scn.ray_cast(dg, origin, (0, 0, -1), distance=9.0)
            if not res or loc.z < -17.5:
                break
            stacks.append({'z': round(loc.z, 4), 'obj': ob.name})
            origin = (loc.x, loc.y, loc.z - 0.005)
        OUT['%d|%d' % (ang, r)] = stacks

for k in sorted(OUT, key=lambda s: (int(s.split('|')[1]), int(s.split('|')[0]))):
    print(k)
    for s in OUT[k]:
        print('   z=%8.3f  %s' % (s['z'], s['obj']))

with open(ROOT + '/recovery_review/stack_scan.json', 'w') as f:
    json.dump(OUT, f)
print('STACK DONE')
