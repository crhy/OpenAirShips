"""Thrusters spin in place: the pivot belongs at the centre of each duct
assembly, with a full 360 degree rotation about the pivot's local Y axis."""
import bpy, math, json
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
R={'thrusters':[]}

def stats(o):
    pts=[o.matrix_world@v.co for v in o.data.vertices]
    rs=[math.hypot(p.x-CX,p.y-CY) for p in pts]
    return {'r':[round(min(rs),3),round(max(rs),3)],
            'z':[round(min(p.z for p in pts),3),round(max(p.z for p in pts),3)]}

ducts=[bpy.data.objects['Airship - Propulsion Duct %02d'%k] for k in range(1,9)]
for k,duct in enumerate(ducts):
    # geometric centre of the duct assembly, in world space
    pts=[duct.matrix_world@v.co for v in duct.data.vertices]
    ctr=Vector((sum(p.x for p in pts)/len(pts),
                sum(p.y for p in pts)/len(pts),
                sum(p.z for p in pts)/len(pts)))
    bearing=math.atan2(ctr.y-CY, ctr.x-CX)
    world=duct.matrix_world.copy()
    piv=bpy.data.objects['Airship - Thruster Pivot %02d'%(k+1)]
    duct.parent=None
    duct.matrix_parent_inverse.identity()
    duct.matrix_world=world
    bpy.context.view_layer.update()
    # pivot sits at the duct centre, local X radial (thrust axis), local Y tangential
    piv.location=ctr
    piv.rotation_euler=(0.0,0.0,bearing)
    piv.empty_display_type='SPHERE'
    piv.empty_display_size=2.0
    piv['articulation']='rotate 360 deg about local Y; never translates'
    piv['rotation_axis']='local Y (tangential)'
    bpy.context.view_layer.update()
    duct.parent=piv
    duct.matrix_parent_inverse=piv.matrix_world.inverted()
    duct.matrix_world=world
    bpy.context.view_layer.update()
    R['thrusters'].append({'duct':duct.name,'pivot':piv.name,
                           'pivot_world':[round(v,3) for v in ctr],
                           'pivot_r':round(math.hypot(ctr.x-CX,ctr.y-CY),3),
                           'rest':stats(duct)})

# prove it spins in place: sweep pivot 01 through a full turn and check the
# duct centre never moves
piv=bpy.data.objects['Airship - Thruster Pivot 01']
duct=ducts[0]
base=piv.rotation_euler.z
drift=[]
for deg in (0,45,90,135,180,225,270,315,360):
    piv.rotation_euler=(0.0, math.radians(deg), base)
    bpy.context.view_layer.update()
    pts=[duct.matrix_world@v.co for v in duct.data.vertices]
    c=Vector((sum(p.x for p in pts)/len(pts),sum(p.y for p in pts)/len(pts),
              sum(p.z for p in pts)/len(pts)))
    drift.append({'deg':deg,'centre_offset_mm':round((c-Vector(R['thrusters'][0]['pivot_world'])).length*1000,3)})
piv.rotation_euler=(0.0,0.0,base)
bpy.context.view_layer.update()
R['spin_test']=drift
R['max_centre_drift_mm']=round(max(d['centre_offset_mm'] for d in drift),3)
with open(ROOT+'recovery_review/thruster_pivots.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('REPIVOT OK max centre drift mm', R['max_centre_drift_mm'])
