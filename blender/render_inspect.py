import os
"""Close-up inspection renders: frame each named object (or 'x,y,z>tx,ty,tz' eye>target)
from the room side. Usage: blender -b file --python render_inspect.py -- tag "Obj A" "Obj B" ..."""
import bpy, sys, math, time
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
argv=sys.argv[sys.argv.index('--')+1:]
tag,targets=argv[0],argv[1:]
scn=bpy.context.scene
scn.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'; prefs.get_devices()
for d in prefs.devices: d.use=(d.type=='OPTIX')
scn.cycles.device='GPU'; scn.cycles.samples=48; scn.cycles.use_denoising=True
scn.cycles.max_bounces=8; scn.render.use_simplify=True; scn.cycles.texture_limit_render='2048'
scn.render.resolution_x=960; scn.render.resolution_y=600; scn.render.resolution_percentage=100
for _lc in bpy.context.view_layer.layer_collection.children:
    if _lc.name.startswith(('90 - Environment','07 - Edible Wedding','09 - Meadow')) and not os.environ.get('INSPECT_GARDENS'): _lc.exclude=True
scn.cycles.texture_limit_render='1024'
cd=bpy.data.cameras.new('Inspect'); cd.clip_end=20000; cam=bpy.data.objects.new('Inspect Cam',cd); scn.collection.objects.link(cam)
scn.camera=cam; cd.clip_start=0.02
def hier_pts(o):
    st=[o]; P=[]
    while st:
        c=st.pop(); st.extend(c.children)
        if c.type=='MESH': P.extend(c.matrix_world@Vector(b) for b in c.bound_box)
    return P
for k,t in enumerate(targets):
    if t.startswith('plan:'):
        parts=t.split(':'); ang=float(parts[1]); deck=parts[2]
        zc={'L':-12.40,'M':-9.25,'S':21.5,'X':1500.0}[deck]; rr=float(parts[3]) if len(parts)>3 else 20.5
        a=math.radians(ang); eye=Vector((CX+rr*math.cos(a),CY+rr*math.sin(a),zc))
        cd.type='ORTHO'; cd.ortho_scale=float(parts[4]) if len(parts)>4 else 17.0; cam.location=eye
        # up in the image = outboard (toward the glass)
        cam.rotation_euler=(0,0,a-math.pi/2)
        scn.render.resolution_x=900; scn.render.resolution_y=900
        scn.render.filepath=ROOT+'renders/inspect/%s_%02d.png'%(tag,k)
        bpy.ops.render.render(write_still=True); print('>>> R',k,t); sys.stdout.flush()
        cd.type='PERSP'; scn.render.resolution_x=960; scn.render.resolution_y=600
        continue
    if '>' in t:
        e,g=t.split('>'); eye=Vector([float(x) for x in e.split(',')]); tgt=Vector([float(x) for x in g.split(',')]); lens=20
    else:
        mode='std'
        if ':' in t and t.split(':')[0] in ('low','wide','top'): mode,t=t.split(':',1)
        o=bpy.data.objects.get(t)
        if o is None: print('MISSING',t); continue
        P=hier_pts(o); lo=Vector([min(p[i] for p in P) for i in range(3)]); hi=Vector([max(p[i] for p in P) for i in range(3)])
        tgt=(lo+hi)/2; size=max((hi-lo).length,0.4)
        rad=Vector((tgt.x-CX,tgt.y-CY,0)).normalized()
        side=Vector((-rad.y,rad.x,0))
        d=(-rad*0.75+side*0.45).normalized()   # from the core side, a little off-axis
        eye=tgt+d*size*1.25+Vector((0,0,size*0.55)); lens=28
        if mode=='low':
            eye=tgt+d*size*1.1; eye.z=lo.z+0.12; tgt=Vector((tgt.x,tgt.y,lo.z+0.10)); lens=35
        elif mode=='wide':
            eye=tgt+d*max(size*2.2,3.5)+Vector((0,0,1.3)); lens=22
        elif mode=='top':
            eye=tgt+Vector((0.01,0,max(size*1.6,2.5))); lens=30
    cd.lens=lens; cam.location=eye
    cam.rotation_euler=(tgt-eye).to_track_quat('-Z','Y').to_euler()
    scn.render.filepath=ROOT+'renders/inspect/%s_%02d.png'%(tag,k)
    t0=time.time(); bpy.ops.render.render(write_still=True)
    print('>>> R',k,t,'%.1fs'%(time.time()-t0)); sys.stdout.flush()
