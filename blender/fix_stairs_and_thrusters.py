"""Clear the stairs out of the impeller intake bore, and prepare the eight
Dyson Air Multiplier thrusters for vectored-thrust articulation."""
import bpy, bmesh, math, json, os
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
BORE_IN, COL_OUT = 7.963, 8.089
CLEAR = 8.14                      # stair inner edge must sit outside the column wall
R={}

# ---------------------------------------------------------------- 1. stairs
moved={}
seen=set()
for nm in ['Central Staircase - Main Spiral','Central Staircase - Curved Segment A',
           'Central Staircase - Curved Segment B']:
    o=bpy.data.objects[nm]
    me=o.data
    if me.name in seen:            # linked duplicates share data; fix once
        continue
    seen.add(me.name)
    mw=o.matrix_world; mi=mw.inverted()
    n=0; worst=99.0
    for v in me.vertices:
        p=mw@v.co
        r=math.hypot(p.x-CX,p.y-CY)
        worst=min(worst,r)
        if r<CLEAR and r>1e-6:
            s=CLEAR/r
            p.x=CX+(p.x-CX)*s; p.y=CY+(p.y-CY)*s
            v.co=mi@p; n+=1
    me.update()
    moved[nm]={'verts_moved':n,'r_min_before':round(worst,3)}
R['stairs']=moved
# verify
chk={}
for nm,o in [(n,bpy.data.objects[n]) for n in bpy.data.objects.keys() if 'Staircase' in n]:
    mw=o.matrix_world
    rmin=min(math.hypot((mw@v.co).x-CX,(mw@v.co).y-CY) for v in o.data.vertices)
    chk[nm]=round(rmin,3)
R['stair_r_min_after']=chk

# ------------------------------------------------- 2. thruster articulation
pivots=[]
for k in range(1,9):
    duct=bpy.data.objects['Airship - Propulsion Duct %02d'%k]
    pts=[duct.matrix_world@v.co for v in duct.data.vertices]
    bearings=[math.degrees(math.atan2(p.y-CY,p.x-CX))%360 for p in pts]
    ref=bearings[0]
    unw=[ref+math.degrees(math.atan2(math.sin(math.radians(b-ref)),math.cos(math.radians(b-ref))))
         for b in bearings]
    cdeg=((min(unw)+max(unw))/2)%360
    zmid=(min(p.z for p in pts)+max(p.z for p in pts))/2
    a=math.radians(cdeg)
    # mount sits on the hull surface, on the duct axis
    mount=Vector((CX+35.0*math.cos(a), CY+35.0*math.sin(a), zmid))
    pname='Airship - Thruster Pivot %02d'%k
    old=bpy.data.objects.get(pname)
    if old: bpy.data.objects.remove(old, do_unlink=True)
    piv=bpy.data.objects.new(pname, None)
    piv.empty_display_type='ARROWS'; piv.empty_display_size=3.0
    piv.location=mount
    piv.rotation_euler=(0.0,0.0,a)          # local X points outward along the thrust axis
    for c in duct.users_collection: c.objects.link(piv)
    piv['thruster_index']=k
    piv['vector_axis']='local Y = pitch, local Z = yaw'
    mw=duct.matrix_world.copy()
    duct.parent=piv
    duct.matrix_parent_inverse=piv.matrix_world.inverted()
    duct.matrix_world=mw
    pivots.append({'pivot':pname,'duct':duct.name,'bearing':round(cdeg,3),
                   'mount':[round(v,3) for v in mount]})
R['thruster_pivots']=pivots

# smooth shading on the shared duct mesh
dm=bpy.data.objects['Airship - Propulsion Duct 01'].data
for p in dm.polygons: p.use_smooth=True
try:
    dm.set_sharp_from_angle(angle=math.radians(35.0))
    R['duct_shading']='sharp from angle 35'
except Exception as e:
    R['duct_shading']='fallback: %s'%e
R['duct_faces']=len(dm.polygons)

with open(ROOT+'recovery_review/stairs_thrusters.json','w') as f: json.dump(R,f,indent=1)
dst=ROOT+'AirShip - Lower Deck Blockout.blend'
bpy.ops.wm.save_as_mainfile(filepath=dst)
print('STAIRS+THRUSTERS OK')
