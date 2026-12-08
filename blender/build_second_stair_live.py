import bpy, math, json, os
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
PIV=Vector((CX,CY,0.0))
R={}

R['checkpoint']='AirShip - Symmetric Ducts.blend (pre-existing)'

# ---------------------------------------------- 1. duplicate the stair, 180 deg
ROT = Matrix.Translation(PIV) @ Matrix.Rotation(math.pi,4,'Z') @ Matrix.Translation(-PIV)
src=['Central Staircase - Curved Segment B',
     'Central Staircase - Curved Segment A',
     'Central Staircase - Main Spiral']
made=[]
for name in src:
    o=bpy.data.objects[name]
    new_name=name.replace('Central Staircase - ','Central Staircase 02 - ')
    ex=bpy.data.objects.get(new_name)
    if ex: bpy.data.objects.remove(ex, do_unlink=True)
    nb=bpy.data.objects.new(new_name, o.data)          # linked duplicate, shared mesh
    for c in o.users_collection: c.objects.link(nb)
    nb.matrix_world = ROT @ o.matrix_world
    pts=[nb.matrix_world@v.co for v in nb.data.vertices]
    bs=[math.degrees(math.atan2(p.y-CY,p.x-CX))%360 for p in pts]
    made.append({'name':new_name,'source':name,'shared_mesh':nb.data.name,
                 'z':[round(min(p.z for p in pts),3),round(max(p.z for p in pts),3)],
                 'r':[round(min(math.hypot(p.x-CX,p.y-CY) for p in pts),2),
                      round(max(math.hypot(p.x-CX,p.y-CY) for p in pts),2)]})
R['stairs_created']=made

# ------------------------------------- 2. radial extent of each slab opening --
h=bpy.data.objects['Airship - Complete Exterior']
mw=h.matrix_world
co=[mw@v.co for v in h.data.vertices]
bvh=BVHTree.FromPolygons(co,[list(p.vertices) for p in h.data.polygons])
SLABS={'main_floor':(-12.2289,-12.3344,105.12),
       'main_floor_ceiling':(-9.06,-9.17,182.38),
       'sun_deck':(18.049,17.78,297.25)}
rad={}
for name,(ztop,zbot,bear) in SLABS.items():
    a=math.radians(bear); absent=[]
    for k in range(0,140):
        r=7.80+k*0.02
        o=Vector((CX+r*math.cos(a),CY+r*math.sin(a),ztop+0.10))
        if bvh.ray_cast(o,Vector((0,0,-1)),abs(ztop-zbot)+0.25)[0] is None:
            absent.append(round(r,2))
    rad[name]={'z':[ztop,zbot],'bearing':bear,
               'r_absent':[min(absent),max(absent)] if absent else None,
               'count':len(absent)}
R['opening_radii']=rad
with open(ROOT+'recovery_review/second_stair.json','w') as f: json.dump(R,f,indent=1)
print('SECOND STAIR OK')
