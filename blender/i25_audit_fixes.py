"""Issue #25: 'furniture and pillows going right through each other', 'things protruding through walls'
- fixes from the overlap/float audit (recovery_review/audit_of.json). Run once (tagged)."""
import bpy, math, sys
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import glb_lib as G
CX,CY=0.923723,0.925320
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
def cen(o): V=pts(o); return sum(V,Vector())/len(V)
def inward(o,d):
    c=cen(o); v=Vector((CX-c.x,CY-c.y,0)).normalized(); o.location+=v*d
def outward(o,d): inward(o,-d)
def tang(o,d,ref=None):
    c=cen(ref or o); a=math.atan2(c.y-CY,c.x-CX); o.location+=Vector((-math.sin(a),math.cos(a),0))*d
R={}
once=bpy.context.scene.get('i25_audit_done')
if not once:
    for n in ('Library - Pillows','Lounge - Pillows','Media - Pillows'):
        o=bpy.data.objects.get(n)
        if o: o.location.z+=0.10; R[n]='+10cm'
    # armchairs spread off the side table
    for tag in ('Bedroom One','Bedroom Two','Master Suite'):
        a1=bpy.data.objects.get(tag+' - Armchair 1'); a2=bpy.data.objects.get(tag+' - Armchair 2'); tb=bpy.data.objects.get(tag+' - Side Table')
        if a1 and a2 and tb:
            tc=cen(tb)
            for a_ in (a1,a2):
                c=cen(a_); d=Vector((c.x-tc.x,c.y-tc.y,0)).normalized(); a_.location+=d*0.14
            R[tag+' chairs']='spread 14cm'
    for n,d in (('Workshop - Extra Sledgehammer',0.1),('Workshop - Extra Pipe Wrench',0.06),('Hub - Skateboards',0.08)):
        o=bpy.data.objects.get(n)
        if o:
            c=cen(o)
            # these lean on walls: move away from the nearest wall = toward the hub/room centre line
            if n.startswith('Hub'): inward(o,d)
            else: outward(o,d)
            R[n]='moved %.2f'%d
    ns=bpy.data.objects.get('Bedroom One - Nightstand 2')
    if ns: tang(ns,-0.07); R['nightstand']='7cm off the pipe'
    for n in ('Lounge - Drinks Table','Lounge - Bottles','Lounge - Goblets'):
        o=bpy.data.objects.get(n)
        if o: tang(o,-0.12,bpy.data.objects['Lounge - Drinks Table'])
    pw=bpy.data.objects.get('Library - Plant West')
    if pw: inward(pw,0.35)
    ap=bpy.data.objects.get('Kitchen - Prop Apple')
    if ap: tang(ap,0.05)
    for n in ('Library - Console',):
        if n in bpy.data.objects: G.remove_tree(n); R[n]='removed'
    bpy.context.scene['i25_audit_done']=True
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('AUDITFIX',R)
