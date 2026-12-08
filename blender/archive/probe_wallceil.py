import bpy, math, collections
from mathutils import Vector
CX,CY=0.923723,0.925320; LD=-15.3734
def rr(v): return math.hypot(v.x-CX,v.y-CY)
dg=bpy.context.evaluated_depsgraph_get(); scn=bpy.context.scene
walls=[o for o in bpy.data.objects if o.type=='MESH' and (o.name.startswith('Lower Deck - Pipe Partition') or o.name=='Lower Deck - Circular Interior Wall')]
for o in walls:
    V=[o.matrix_world@v.co for v in o.data.vertices]
    print('WC wall %-40s z %.3f..%.3f'%(o.name,min(v.z for v in V),max(v.z for v in V)))
# ceiling height just in front of the walls, both sides
res=collections.Counter(); gaps=[]
for bay in range(0,360,45):
    C=bay+22.5
    # core wall: sample in front of it (room side) along the bay
    for da in range(-18,19,3):
        a=math.radians(C+da)
        for r in (13.75,):
            o=Vector((CX+r*math.cos(a),CY+r*math.sin(a),-12.9))
            h,l,n,i,ob,_=scn.ray_cast(dg,o,Vector((0,0,1)),distance=2)
            z=round(l.z,3) if h else None
            res[('core',ob.name[:26] if h else None,z)]+=1
    # partitions: sample beside each flank
    for side in (-1,1):
        for r in (14.5,16,17.5,19):
            a=math.radians(bay+side*1.2)
            o=Vector((CX+r*math.cos(a),CY+r*math.sin(a),-12.9))
            h,l,n,i,ob,_=scn.ray_cast(dg,o,Vector((0,0,1)),distance=2)
            z=round(l.z,3) if h else None
            res[('partition',ob.name[:26] if h else None,z)]+=1
for k,v in sorted(res.items(),key=lambda x:-x[1])[:20]: print('WC',k,v)
