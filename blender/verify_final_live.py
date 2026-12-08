import bpy, math, json, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
h=bpy.data.objects['Airship - Complete Exterior']
mw=h.matrix_world
co=[mw@v.co for v in h.data.vertices]
bvh=BVHTree.FromPolygons(co,[list(p.vertices) for p in h.data.polygons])
SLABS={'main_floor':(-12.2289,-12.3344,[8.30,8.70,9.10,9.28]),
       'main_floor_ceiling':(-9.06,-9.17,[8.20,8.30,8.70,9.10,9.28]),
       'sun_deck':(18.049,17.78,[8.45,8.70,9.00,9.30])}
OUT={'openings':{}}
for name,(ztop,zbot,RAD) in SLABS.items():
    absent=[]
    for i in range(1440):
        b=i*0.25; a=math.radians(b)
        if all(bvh.ray_cast(Vector((CX+r*math.cos(a),CY+r*math.sin(a),ztop+0.10)),
                            Vector((0,0,-1)),abs(ztop-zbot)+0.30)[0] is None for r in RAD):
            absent.append(b)
    runs=[]
    if absent:
        s=prev=absent[0]
        for b in absent[1:]:
            if b-prev>0.375: runs.append((s,prev)); s=b
            prev=b
        runs.append((s,prev))
        if len(runs)>1 and runs[0][0]==0.0 and runs[-1][1]>=359.6:
            runs[0]=(runs[-1][0]-360.0,runs[0][1]); runs.pop()
    OUT['openings'][name]=[{'from':round(a,2),'to':round(b,2),'width':round(b-a+0.25,2),
                            'centre':round(((a+b)/2)%360,2)} for a,b in runs if b-a>=1.0]
# render the sun deck from above
OUTD=ROOT+'recovery_review/second_stair/'; os.makedirs(OUTD,exist_ok=True)
scn=bpy.context.scene
cam=bpy.data.objects.get('Hull Review Cam'); scn.camera=cam
scn.render.resolution_x=1500; scn.render.resolution_y=1000
scn.render.image_settings.file_format='PNG'
cam.data.lens=80
cam.location=(CX,CY,60.0)
cam.rotation_euler=(Vector((CX,CY,17.0))-Vector(cam.location)).to_track_quat('-Z','Y').to_euler()
scn.render.filepath=OUTD+'sun_deck_openings.png'
bpy.ops.render.opengl(write_still=True, view_context=False)
dst=ROOT+'AirShip - Double Stairwell.blend'
bpy.ops.wm.save_as_mainfile(filepath=dst)
OUT['saved']=[dst,os.path.getsize(dst)]
with open(ROOT+'recovery_review/final_verify.json','w') as f: json.dump(OUT,f,indent=1)
print('FINAL OK')
