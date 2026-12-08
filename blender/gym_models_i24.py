"""Issue #24: 'Still need new ... gym models.' Replace the procedural gym stand-ins on the charcoal pad
with real equipment (Sketchfab, CC-BY): Weight Room Set 1 and 2 at the pad ends, a boxing bag hung from
the ceiling in the middle. The pad and lap pool stay. Re-runnable."""
import bpy, bmesh, math, sys
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import glb_lib as G
CX,CY=0.923723,0.925320; MF=-12.209; CEIL=-9.17
col=bpy.data.collections['10 - Work Out Bay']
gb=bpy.data.objects['Gym - Build']; mw=gb.matrix_world
bm=bmesh.new(); bm.from_mesh(gb.data); seen=set(); parts=[]
for f0 in bm.faces:
    if f0.index in seen: continue
    q=[f0]; seen.add(f0.index); fs=[]
    while q:
        f=q.pop(); fs.append(f)
        for e in f.edges:
            for g in e.link_faces:
                if g.index not in seen: seen.add(g.index); q.append(g)
    vs=[mw@v.co for f in fs for v in f.verts]
    lo=Vector([min(p[i] for p in vs) for i in range(3)]); hi=Vector([max(p[i] for p in vs) for i in range(3)])
    parts.append({'fs':fs,'lo':lo,'hi':hi,'area':(hi.x-lo.x)*(hi.y-lo.y)})
pad=max(parts,key=lambda p:p['area'])
padV=[mw@v.co for f in pad['fs'] for v in f.verts]
pad_top=max(v.z for v in padV)
A=[math.degrees(math.atan2(v.y-CY,v.x-CX))%360 for v in padV]; Rr=[math.hypot(v.x-CX,v.y-CY) for v in padV]
a0,a1,r0,r1=min(A),max(A),min(Rr),max(Rr)
if not gb.get('i24_stripped'):
    dead=[f for p in parts if p is not pad and p['hi'].z<CEIL-0.05 and p['hi'].z-p['lo'].z<2.9 for f in p['fs']]
    # keep anything that is clearly room structure (spans > 3 m)
    dead=[f for p in parts if p is not pad and max(p['hi'].x-p['lo'].x,p['hi'].y-p['lo'].y)<3.0 for f in p['fs']]
    bmesh.ops.delete(bm,geom=list(set(dead)),context='FACES'); bm.to_mesh(gb.data); gb.data.update()
    gb['i24_stripped']=True
bm.free()
def P(a,r,z): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
rm=(r0+r1)/2
out={}
for nm,path,credit,a,yaw_off in (
    ('Gym - Weight Room Set 1','weight_room_set_1.glb','Weight Room Set 1 by Tyler P Halterman (Sketchfab), CC-BY-4.0',a0+(a1-a0)*0.22,90),
    ('Gym - Weight Room Set 2','weight_room_set_2.glb','Weight Room Set 2 by Tyler P Halterman (Sketchfab), CC-BY-4.0',a0+(a1-a0)*0.80,90)):
    G.remove_tree(nm)
    root,ext=G.import_parts(ROOT+'assets/sketchfab/incoming/'+path,None,nm,col,credit)
    p=P(a,rm,pad_top+0.001)
    root.matrix_world=Matrix.Translation(p)@Matrix.Rotation(math.radians(a+yaw_off),4,'Z')
    out[nm]=[round(x,2) for x in ext]
# boxing bag hung from the ceiling at the pad centre
G.remove_tree('Gym - Boxing Bag')
root,ext=G.import_parts(ROOT+'assets/sketchfab/incoming/boxing_bag_-_3d_model.glb',None,'Gym - Boxing Bag',col,
                        'Boxing Bag - 3D Model by CarlaSan (Sketchfab), CC-BY-4.0')
s=2.25/ext.z                       # bag + chain hanging 2.25 m from the ceiling
p=P((a0+a1)/2,rm,CEIL-ext.z*s)
root.matrix_world=Matrix.Translation(p)@Matrix.Scale(s,4)
out['bag']=[round(x*s,2) for x in ext]
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('GYM pad a %.1f..%.1f r %.1f..%.1f top %.3f'%(a0,a1,r0,r1,pad_top), out)
