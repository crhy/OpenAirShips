"""Issue #22 repair: the dress step removed the vice's armature, which orphaned its parts to the
world origin (audit: bench_vice_bar/frame floating at z=0, 15 m below the bay). Re-place the vice on
the workbench the way workshop_vice.py intends - parts bound to its own armature, rest pose, dial
removed, handle turned out to the room - and pull the tape measure off the 3D printer (audit:
interpenetration 0.015 m). Re-runnable."""
import bpy, math, sys, json
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT); import interior_lib as L, glb_lib as G
def pts(o,only=None): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' and (only is None or only in m.name) for v in m.data.vertices]
col=bpy.data.collections['Laundry and Utility']
R={}
# ---- vice back on the bench ---------------------------------------------------------
for o in [o for o in bpy.data.objects if o.parent is None and o.name.startswith('Workshop - Bench Vice')]:
    G.remove_tree(o.name)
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
hb=pts(root,'bench_vice_bar'); hc=sum(hb,Vector())/len(hb)
fr=pts(root,'bench_vice_frame'); fc=sum(fr,Vector())/len(fr)
bench=bpy.data.objects['Workshop - Workbench']
b=math.radians(bench.get('wall_bearing',337.5)); rad=Vector((math.cos(b),math.sin(b),0)); tan=Vector((-rad.y,rad.x,0))
hdir=Vector((hc.x-fc.x,hc.y-fc.y,0)).normalized()
ang=math.atan2(rad.y,rad.x)-math.atan2(hdir.y,hdir.x)
root.matrix_world=Matrix.Rotation(ang,4,'Z')@root.matrix_world
bpy.context.view_layer.update()
BV=pts(bench); bc=sum(BV,Vector())/len(BV); top=max(p.z for p in BV)
front=max((v-bc).dot(rad) for v in BV); half=max((v-bc).dot(tan) for v in BV)
fr=pts(root,'bench_vice_frame'); fz=min(p.z for p in fr)
frf=max((p-bc).dot(rad) for p in fr); fcen=sum(fr,Vector())/len(fr)
tgt_t=-(half-0.35)
d=rad*(front-0.03-frf)+tan*(tgt_t-(fcen-bc).dot(tan))
root.location+=Vector((d.x,d.y,top-fz+0.001))
for m in [m for m in G.hier(root) if m.type=='MESH' and 'bench_vice_dial' in m.name]:
    bpy.data.objects.remove(m, do_unlink=True)
root.location+=rad*0.06
bpy.context.view_layer.update()
allp=pts(root)
R['vice']={'parts_rebound':fixed,'lowest_above_bench':round(min(p.z for p in allp)-top,3),
           'frame_base_above_bench':round(min(p.z for p in pts(root,'bench_vice_frame'))-top,3)}
# ---- tape measure off the 3D printer -------------------------------------------------
tape=bpy.data.objects['Workshop - Tape Measure']; printer=bpy.data.objects['Workshop - 3D Printer']
TP=pts(tape); PP=pts(printer)
tc=sum(TP,Vector())/len(TP); pc=sum(PP,Vector())/len(PP)
# slide the tape along the bench away from the printer centre until the two are 2 cm apart
def gap_m():
    return min((q-p).length for q in TP for p in PP)
for _ in range(8):
    if gap_m()>=0.02: break
    tape.location+=tan*(1 if (tc-pc).dot(tan)>=0 else -1)*0.03
    bpy.context.view_layer.update()
    TP=pts(tape); tc=sum(TP,Vector())/len(TP)
R['tape_printer_gap_m']=round(gap_m(),3)
json.dump(R,open(ROOT+'recovery_review/vice_fix_xa22.json','w'),indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('VICE FIX OK',R)