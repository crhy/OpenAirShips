import bpy, math, json
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
PIV=Vector((CX,CY,0.0))
R={'before':[],'after':[]}
def stats(o):
    pts=[o.matrix_world@v.co for v in o.data.vertices]
    rs=[math.hypot(p.x-CX,p.y-CY) for p in pts]
    bs=[math.degrees(math.atan2(p.y-CY,p.x-CX))%360 for p in pts]
    ref=bs[0]
    unw=[ref+math.degrees(math.atan2(math.sin(math.radians(b-ref)),math.cos(math.radians(b-ref)))) for b in bs]
    return {'name':o.name,'r':[round(min(rs),2),round(max(rs),2)],
            'z':[round(min(p.z for p in pts),2),round(max(p.z for p in pts),2)],
            'centre':round(((min(unw)+max(unw))/2)%360,2)}
ducts=[bpy.data.objects['Airship - Propulsion Duct %02d'%k] for k in range(1,9)]
for o in ducts: R['before'].append(stats(o))

# 1. detach and restore the canonical placement built by the duct swap
for k,o in enumerate(ducts):
    o.parent=None
    o.matrix_parent_inverse.identity()
    o.location=PIV
    o.rotation_euler=(0.0,0.0,math.radians(45.0*k))
    o.scale=(1.0,1.0,1.0)
bpy.context.view_layer.update()
R['detached']=[stats(o) for o in ducts]

# 2. re-parent, this time reading the pivot transform only after evaluation
for k,o in enumerate(ducts):
    piv=bpy.data.objects['Airship - Thruster Pivot %02d'%(k+1)]
    bpy.context.view_layer.update()
    world=o.matrix_world.copy()
    o.parent=piv
    o.matrix_parent_inverse=piv.matrix_world.inverted()
    o.matrix_world=world
    bpy.context.view_layer.update()
for o in ducts: R['after'].append(stats(o))
R['ok']=all(abs(a['r'][0]-32.80)<0.05 and abs(a['r'][1]-49.52)<0.05 for a in R['after'])
with open(ROOT+'recovery_review/duct_repair.json','w') as f: json.dump(R,f,indent=1)
if R['ok']:
    bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
    print('DUCT REPAIR OK saved')
else:
    print('DUCT REPAIR FAILED', R['after'][:2])
