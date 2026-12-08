import bpy, math, json, sys
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
CX,CY=0.923723,0.925320
PIV=Vector((CX,CY,0.0))
R={'rotated':[]}
# these three zones all sat exactly +0.50 deg off their bay centreline
FIX={'05 - Dressing and Vanity':-0.50,'06 - Bar Lounge':-0.50,'08 - Quiet Lounge':-0.50}
def roots(col):
    out=[]
    def g(c):
        for o in c.objects:
            if o.parent is None: out.append(o)
        for ch in c.children: g(ch)
    g(col); return out
for name,deg in FIX.items():
    col=bpy.data.collections.get(name)
    if not col:
        cands=[c for c in bpy.data.collections if name.split(' - ')[-1] in c.name]
        col=cands[0] if cands else None
    if not col: R['rotated'].append({'zone':name,'status':'collection not found'}); continue
    rot=Matrix.Translation(PIV)@Matrix.Rotation(math.radians(deg),4,'Z')@Matrix.Translation(-PIV)
    n=0
    for o in roots(col):
        o.matrix_world = rot @ o.matrix_world
        n+=1
    bpy.context.view_layer.update()
    R['rotated'].append({'zone':col.name,'deg':deg,'objects':n})
with open(ROOT+'recovery_review/zone_centring.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('ZONES OK')
