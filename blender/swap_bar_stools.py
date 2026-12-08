"""All bar/island seating -> rhY's chosen chrome pedestal bar stool, seat in white leather,
scaled to a 0.77 m seat height, footrest facing the counter."""
import bpy, math, sys
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import interior_lib as L, glb_lib as G
GLB=ROOT+'assets/sketchfab/incoming/bar_stool.glb'
seat=L.solid_mat('Bar Stool - White Leather',(0.92,0.91,0.88,1),roughness=0.42,coat=0.25)
spots=[]
for o in [o for o in bpy.data.objects if o.parent is None and (' - Bar Chair ' in o.name or o.name.startswith('Kitchen - Island Stool ') or ' - Bar Stool ' in o.name)]:
    P=[m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
    c=sum(P,Vector())/len(P); z=min(p.z for p in P)
    pre=o.name.split(' - ')[0]
    spots.append((pre,o.users_collection[0],Vector((c.x,c.y,z)),Vector(o['face_target']) if 'face_target' in o.keys() else None))
    G.remove_tree(o.name)
tmpl,ext=G.import_parts(GLB,None,'_Bar Stool Template',bpy.context.scene.collection,'Bar stool by Mr.N0b0dy (Sketchfab), CC-BY-4.0')
S=0.77/ext.z
for m in G.hier(tmpl):
    if m.type=='MESH' and 'Cube_0' in m.name:
        for i in range(len(m.material_slots)): m.material_slots[i].link='OBJECT'; m.material_slots[i].material=seat
count={}
for pre,col,p,tgt in spots:
    k=count.get(pre,0)+1; count[pre]=k
    root=bpy.data.objects.new('%s - Bar Stool %d'%(pre,k),None); col.objects.link(root)
    root['credit']=tmpl['credit']
    for m in G.hier(tmpl):
        if m.type!='MESH': continue
        d=m.copy(); col.objects.link(d); d.parent=root; d.matrix_parent_inverse=Matrix.Identity(4); d.matrix_basis=m.matrix_basis.copy()
        d.name='%s | %s'%(root.name,m.name.split(' | ')[-1])
    yaw=0.0
    if tgt is not None:
        d2=(tgt-p.xy); yaw=math.atan2(d2.y,d2.x)-math.pi/2      # footrest (+y) toward the counter
    root.matrix_world=Matrix.Translation(p)@Matrix.Rotation(yaw,4,'Z')@Matrix.Scale(S,4)
    if tgt is not None: root['face_target']=list(tgt)
G.remove_tree('_Bar Stool Template')
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('STOOLS OK',count,'scale %.3f'%S)
