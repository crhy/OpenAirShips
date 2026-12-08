"""Kitchen props onto the main worktop (clear of the back lip / hob cut-out), then settled. Re-runnable."""
import bpy, math, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0,ROOT); exec(open(ROOT+'i25_quickfix.py').read().split('# hull BVH')[0].split("R={}")[1]) if False else None
import glb_lib as G
CX,CY=0.923723,0.925320
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
def P(a,r): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),0))
def hide(o,f):
    for m in G.hier(o):
        if m.type=='MESH': m.hide_viewport=f
def settle(o):
    hide(o,True); bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
    V=pts(o); lo=min(v.z for v in V); c=sum(V,Vector())/len(V)
    h,l,n,i,ob,_=sc.ray_cast(dg,Vector((c.x,c.y,lo+0.3)),Vector((0,0,-1)),distance=3)
    hide(o,False)
    if h: o.location.z+=l.z+0.001-lo
    bpy.context.view_layer.update(); return (ob.name[:22],round(l.z,3)) if h else None
R={}
for n,a in (('Kitchen - Prop Kettle',160.2),('Kitchen - Prop Cutting Board',162.6),('Kitchen - Prop Knife Block',165.0)):
    o=bpy.data.objects[n]; V=pts(o); c=sum(V,Vector())/len(V); t=P(a,25.15)
    o.location+=Vector((t.x-c.x,t.y-c.y,0)); bpy.context.view_layer.update(); R[n]=settle(o)
b=bpy.data.objects['Kitchen - Prop Cutting Board']; sp=bpy.data.objects['Kitchen - Prop Spoon']
BV=pts(b); bc=sum(BV,Vector())/len(BV); SV=pts(sp); sc_=sum(SV,Vector())/len(SV)
sp.location+=Vector((bc.x-sc_.x,bc.y-sc_.y,0)); bpy.context.view_layer.update(); R['spoon']=settle(sp)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend'); print('KPROPS',R)
