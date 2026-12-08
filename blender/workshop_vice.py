"""Bench vice: re-placed with its parts bound to its own armature (rest pose, sitting on its base),
screw handle turned out to the room and hanging off the bench's front edge."""
import bpy, math, sys
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT); import interior_lib as L, glb_lib as G
def pts(o,only=None): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' and (only is None or only in m.name) for v in m.data.vertices]
col=bpy.data.collections['Laundry and Utility']
G.remove_tree('Workshop - Bench Vice')
root=L.place('bench_vice_01','Workshop - Bench Vice',(0,0,0),col=col)
arm=next((o for o in G.hier(root) if o.type=='ARMATURE'),None)
fixed=0
for o in G.hier(root):
    if o.type=='MESH' and o.parent_bone:
        t=bpy.data.objects.get(o.name.split(' | ')[-1])
        o.parent=arm; o.parent_type='BONE'; o.parent_bone=t.parent_bone if t else o.parent_bone
        if t: o.matrix_parent_inverse=t.matrix_parent_inverse.copy(); o.matrix_basis=t.matrix_basis.copy()
        fixed+=1
bpy.context.view_layer.update()
# which way does the handle stick out, and which way is up?
allp=pts(root); c=sum(allp,Vector())/len(allp)
hb=pts(root,'bench_vice_bar'); hc=sum(hb,Vector())/len(hb)
fr=pts(root,'bench_vice_frame'); fc=sum(fr,Vector())/len(fr)
dz=max(p.z for p in fr)-min(p.z for p in fr)
bench=bpy.data.objects['Workshop - Workbench']
b=math.radians(bench.get('wall_bearing',337.5)); rad=Vector((math.cos(b),math.sin(b),0)); tan=Vector((-rad.y,rad.x,0))
hdir=Vector((hc.x-fc.x,hc.y-fc.y,0)).normalized()
ang=math.atan2(rad.y,rad.x)-math.atan2(hdir.y,hdir.x)
root.matrix_world=Matrix.Rotation(ang,4,'Z')@root.matrix_world
bpy.context.view_layer.update()
BV=[m.matrix_world@v.co for m in G.hier(bench) if m.type=='MESH' for v in m.data.vertices]
bc=sum(BV,Vector())/len(BV); top=max(p.z for p in BV); front=max((v-bc).dot(rad) for v in BV); half=max((v-bc).dot(tan) for v in BV)
fr=pts(root,'bench_vice_frame'); fz=min(p.z for p in fr)
frf=max((p-bc).dot(rad) for p in fr)                     # frame's front, toward the handle
fcen=sum(fr,Vector())/len(fr)
# frame front 3 cm back from the bench edge (handle and moving jaw overhang), near the left end
tgt_t=-(half-0.35)
d=rad*(front-0.03-frf)+tan*(tgt_t-(fcen-bc).dot(tan))
root.location+=Vector((d.x,d.y,top-fz+0.001))
bpy.context.view_layer.update()
allp=pts(root)
print('VICE OK parts rebound',fixed,'lowest',round(min(p.z for p in allp)-top,3),'frame base',round(min(p.z for p in pts(root,'bench_vice_frame'))-top,3))
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
# the swivel-lock 'dial' part floats off in the rest pose: drop it; nudge the vice so jaw + handle overhang
for m in [m for m in G.hier(root) if m.type=='MESH' and 'bench_vice_dial' in m.name]:
    bpy.data.objects.remove(m, do_unlink=True)
root.location+=rad*0.06
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('VICE2 dial removed, nudged 6 cm')
