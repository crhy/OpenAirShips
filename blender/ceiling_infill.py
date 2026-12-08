"""Lower-deck ceiling infill where the hull deck plate went missing (the early coarse stair cut
removed whole radial strips): flush gloss-white ceiling 2 mm above the wall tops, only over room
space (never over a thrust-duct shaft) and never inside the stairwell openings."""
import bpy, bmesh, math, json
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320; Z=-12.332
SECT=[(61.0,122.2),(241.0,302.2)]
scn=bpy.context.scene
old=bpy.data.objects.get('Lower Deck - Ceiling Infill')
if old: bpy.data.objects.remove(old,do_unlink=True)
dg=bpy.context.evaluated_depsgraph_get()
DA,DR=0.25,0.2
cells=set()
for a4 in range(0,int(360/DA)):
    a=a4*DA
    for ri in range(int(8.1/DR),int(26.6/DR)+1):
        r=ri*DR
        if 8.10<r<9.62 and any(0<=(a-a0)%360<=(a1-a0) for a0,a1 in SECT): continue
        p=Vector((CX+r*math.cos(math.radians(a)),CY+r*math.sin(math.radians(a)),-12.9))
        h,l,n,i,ob,_=scn.ray_cast(dg,p,Vector((0,0,1)),distance=1.0)
        if not (h and ob.name=='Main Floor - Marble Deck' and abs(l.z+12.229)<0.01): continue
        # inside a duct shaft? horizontal rays from inside hit the duct shell's back side
        q=Vector((p.x,p.y,-12.40)); inside=0
        for k in range(6):
            t=math.radians(a+k*60.0+15.0); d=Vector((math.cos(t),math.sin(t),0))
            h2,l2,n2,i2,ob2,_=scn.ray_cast(dg,q,d,distance=6.0)
            if h2 and ob2.name=='Airship - Complete Exterior' and n2.dot(d)>0.05: inside+=1
        if inside>=4: continue
        cells.add((a4,ri))
bm=bmesh.new(); vmap={}
def V(ia,ir):
    k=(ia,ir)
    if k not in vmap:
        a=math.radians((ia-0.5)*DA); r=(ir-0.5)*DR
        vmap[k]=bm.verts.new((CX+r*math.cos(a),CY+r*math.sin(a),Z))
    return vmap[k]
for ia,ir in cells:
    try: bm.faces.new((V(ia,ir),V(ia,ir+1),V(ia+1,ir+1),V(ia+1,ir)))
    except ValueError: pass
bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
for f in bm.faces:
    if f.normal.z>0: f.normal_flip()
me=bpy.data.meshes.new('Lower Deck - Ceiling Infill'); bm.to_mesh(me); bm.free()
me.materials.append(bpy.data.materials['Ceiling - Gloss White'])
ob=bpy.data.objects.new('Lower Deck - Ceiling Infill',me)
(bpy.data.collections.get('Lower Deck') or scn.collection).objects.link(ob)
# verify: wall tops now meet a ceiling everywhere in front of the walls
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); gaps=0; tot=0
for bay in range(0,360,45):
    for da in range(-18,19,3):
        a=math.radians(bay+22.5+da); p=Vector((CX+13.75*math.cos(a),CY+13.75*math.sin(a),-12.9))
        h,l,*_=scn.ray_cast(dg,p,Vector((0,0,1)),distance=2); tot+=1
        if h and l.z>-12.30: gaps+=1
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('INFILL cells',len(cells),'core-wall samples still open',gaps,'of',tot)
