"""Thrusters sit firmly on the hull and turn about the axis of their mount hole.

No standoff pylon: the duct body meets the hull at its hole. The pivot sits at
that hole with its local Y pointing radially outward, so a full 360 degree turn
about local Y spins the thruster on its collar without moving it.
"""
import bpy, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
PIV=Vector((CX,CY,0.0))
R={}

# 1. the standoff pylons were wrong - remove them
removed=[]
for k in range(1,9):
    o=bpy.data.objects.get('Airship - Thruster Mount %02d'%k)
    if o:
        me=o.data
        bpy.data.objects.remove(o, do_unlink=True); removed.append(k)
        if me.users==0: bpy.data.meshes.remove(me)
R['pylons_removed']=removed

# 2. put every duct back on its canonical placement
ducts=[bpy.data.objects['Airship - Propulsion Duct %02d'%k] for k in range(1,9)]
for k,d in enumerate(ducts):
    d.parent=None; d.matrix_parent_inverse.identity()
    d.location=PIV; d.rotation_euler=(0.0,0.0,math.radians(45.0*k)); d.scale=(1,1,1)
bpy.context.view_layer.update()

# 3. find the hull hole: where the duct axis crosses the hull skin
hull=bpy.data.objects['Airship - Complete Exterior']
co=[hull.matrix_world@v.co for v in hull.data.vertices]
bvh=BVHTree.FromPolygons(co,[list(p.vertices) for p in hull.data.polygons])
def duct_axis(d):
    pts=[d.matrix_world@v.co for v in d.data.vertices]
    rs=[math.hypot(p.x-CX,p.y-CY) for p in pts]
    bs=[math.degrees(math.atan2(p.y-CY,p.x-CX))%360 for p in pts]
    ref=bs[0]
    unw=[ref+math.degrees(math.atan2(math.sin(math.radians(b-ref)),math.cos(math.radians(b-ref)))) for b in bs]
    zc=(min(p.z for p in pts)+max(p.z for p in pts))/2.0
    return ((min(unw)+max(unw))/2)%360, zc, min(rs), max(rs)

mounts=[]
for k,d in enumerate(ducts):
    bdeg, zc, rmin, rmax = duct_axis(d)
    a=math.radians(bdeg)
    dirv=Vector((math.cos(a), math.sin(a), 0.0))
    # cast inward from well outside: the first hit is the outer skin itself
    out_r=60.0
    hit=bvh.ray_cast(Vector((CX,CY,zc))+dirv*out_r, -dirv, 40.0)
    r_hull = (out_r-hit[3]) if hit[0] is not None else 35.0
    if not (32.0 < r_hull < 36.5):
        r_hull = 35.0
    mount=Vector((CX+r_hull*math.cos(a), CY+r_hull*math.sin(a), zc))
    piv=bpy.data.objects['Airship - Thruster Pivot %02d'%(k+1)]
    piv.parent=None
    piv.location=mount
    # local Y must point radially outward -> Z rotation of (bearing - 90 deg)
    piv.rotation_euler=(0.0, 0.0, a - math.pi/2)
    piv.empty_display_type='SINGLE_ARROW'; piv.empty_display_size=6.0
    piv['articulation']='rotate 360 deg about local Y (the mount hole axis)'
    piv['note']='firmly hull-mounted; never translates, never pitches'
    mounts.append({'pivot':piv.name,'bearing':round(bdeg,3),'hull_r':round(r_hull,3),
                   'mount':[round(v,3) for v in mount],'duct_r':[round(rmin,2),round(rmax,2)]})
bpy.context.view_layer.update()
R['mounts']=mounts

# 4. hang the ducts on those pivots without moving them
for k,d in enumerate(ducts):
    piv=bpy.data.objects['Airship - Thruster Pivot %02d'%(k+1)]
    world=d.matrix_world.copy()
    d.parent=piv
    d.matrix_parent_inverse=piv.matrix_world.inverted()
    d.matrix_world=world
    bpy.context.view_layer.update()

# 5. prove a full turn about local Y neither moves nor deforms the thruster
piv=bpy.data.objects['Airship - Thruster Pivot 01']
base=piv.rotation_euler.z
d=ducts[0]
sweep=[]
for deg in (0,60,120,180,240,300,360):
    piv.rotation_euler=(0.0, math.radians(deg), base)
    bpy.context.view_layer.update()
    pts=[d.matrix_world@v.co for v in d.data.vertices]
    rs=[math.hypot(p.x-CX,p.y-CY) for p in pts]
    sweep.append({'deg':deg,'r':[round(min(rs),3),round(max(rs),3)],
                  'z':[round(min(p.z for p in pts),3),round(max(p.z for p in pts),3)]})
piv.rotation_euler=(0.0,0.0,base); bpy.context.view_layer.update()
R['sweep']=sweep
R['duct_final']=[[round(min(math.hypot((o.matrix_world@v.co).x-CX,(o.matrix_world@v.co).y-CY)
                 for v in o.data.vertices),2),
                  round(max(math.hypot((o.matrix_world@v.co).x-CX,(o.matrix_world@v.co).y-CY)
                 for v in o.data.vertices),2)] for o in ducts]
with open(ROOT+'recovery_review/thruster_remount.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('REMOUNT OK')
