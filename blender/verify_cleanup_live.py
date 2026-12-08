import bpy, bmesh, math, json, os
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
h=bpy.data.objects['Airship - Complete Exterior']
me=h.data
OUT={'verts':len(me.vertices),'faces':len(me.polygons),
     'smooth_faces':sum(1 for p in me.polygons if p.use_smooth),
     'sharp_edges':sum(1 for e in me.edges if e.use_edge_sharp),
     'pieslice_present': 'PieSlice224-Full Airship' in bpy.data.objects}
bm=bmesh.new(); bm.from_mesh(me)
OUT['non_manifold_edges']=sum(1 for e in bm.edges if not e.is_manifold)
OUT['ngons']=sum(1 for f in bm.faces if len(f.verts)>4)
OUT['degenerate']=sum(1 for f in bm.faces if f.calc_area()<1e-8)
bm.free()
prof={}
for v in me.vertices:
    p=h.matrix_world@v.co
    zb=round(p.z,0); r=math.hypot(p.x-CX,p.y-CY)
    if r>prof.get(zb,0): prof[zb]=r
OUT['radius_by_z']={str(int(k)):round(v,2) for k,v in sorted(prof.items())}

# ---- quick exterior look, viewport render from outside and slightly above ----
scn=bpy.context.scene
cam_data=bpy.data.cameras.get('Hull Review Cam') or bpy.data.cameras.new('Hull Review Cam')
cam=bpy.data.objects.get('Hull Review Cam')
if cam is None:
    cam=bpy.data.objects.new('Hull Review Cam',cam_data)
    scn.collection.objects.link(cam)
cam.location=(140.0,-150.0,42.0)
import mathutils
d=(mathutils.Vector((0.9,0.9,-2.0))-cam.location)
cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
cam_data.lens=70
scn.camera=cam
scn.render.resolution_x=1280; scn.render.resolution_y=720
scn.render.resolution_percentage=100
scn.render.filepath=ROOT+'recovery_review/cleanup_hull_view.png'
scn.render.image_settings.file_format='PNG'
bpy.ops.render.opengl(write_still=True)
OUT['render']=scn.render.filepath
with open(ROOT+'recovery_review/cleanup_verify.json','w') as f: json.dump(OUT,f,indent=1)
print('VERIFY OK')
