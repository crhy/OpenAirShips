import bpy, sys, math
from mathutils import Vector
sys.path.insert(0,'/media/rhy/data/OpenAirShipsBlender/'); import glb_lib as G
root=bpy.data.objects['Workshop - Bench Vice']
bench=bpy.data.objects['Workshop - Workbench']
b=math.radians(bench['wall_bearing']); rad=Vector((math.cos(b),math.sin(b),0))
BV=[m.matrix_world@v.co for m in G.hier(bench) if m.type=='MESH' for v in m.data.vertices]; bc=sum(BV,Vector())/len(BV)
print('VP bench front along rad',round(max((v-bc).dot(rad) for v in BV),3))
for m in G.hier(root):
    if m.type!='MESH': continue
    P=[m.matrix_world@v.co for v in m.data.vertices]; c=sum(P,Vector())/len(P)
    print('VP',m.name.split(' | ')[-1],'centre rad %.3f'%(c-bc).dot(rad),'rad range %.3f..%.3f'%(min((p-bc).dot(rad) for p in P),max((p-bc).dot(rad) for p in P)),'z %.3f..%.3f'%(min(p.z for p in P),max(p.z for p in P)))
