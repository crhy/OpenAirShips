"""Issue #25: 'The jungle valley really looks atrocious. It's supposed to look like this' (Wailau photos:
steep fluted cliffs, dense forest, cloud on the tops, ribbon waterfalls).
 - amphitheatre wall subdivided (x2) and carved with vertical fluting: sharp crests / rounded gullies
   (~120 m apart, deeper toward the top, noise-jittered)
 - vegetation colours to lush deep greens
 - jungle trees scattered on every gentle ledge of the cliffs and across the valley floor
Run once (tagged)."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, noise
ROOT='/media/rhy/data/OpenAirShipsBlender/'
random.seed(1825)
wall=bpy.data.objects['Wailau - Amphitheatre Wall']
R={}
if not wall.get('i25_fluted'):
    bm=bmesh.new(); bm.from_mesh(wall.data)
    bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=1,use_grid_fill=True)
    bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=1,use_grid_fill=True)
    bm.normal_update()
    CXV,CYV=4.0,617.0; Rm=2000.0; LAM=120.0
    for v in bm.verts:
        p=v.co
        n=Vector((v.normal.x,v.normal.y,0))
        if n.length<0.2: continue
        n.normalize()
        u=math.atan2(p.y-CYV,p.x-CXV)*Rm
        jit=noise.noise(Vector((p.x*0.004,p.y*0.004,p.z*0.002)))*0.9
        s=abs(math.sin(math.pi*u/LAM+jit))
        ridge=1.0-s**0.55                                   # sharp crests, round gullies
        k=max(0.0,min(1.0,(p.z+380.0)/900.0))
        A=34.0*k*k
        d=A*(ridge-0.45)+6.0*noise.noise(Vector((p.x*0.02,p.y*0.02,p.z*0.02)))*k
        v.co=p+n*d
    bm.normal_update(); bm.to_mesh(wall.data); bm.free(); wall.data.update()
    for p in wall.data.polygons: p.use_smooth=True
    wall['i25_fluted']=True
    R['wall polys']=len(wall.data.polygons)
# lush greens
for name,col in (('Wailau - Vegetation (gully)',(0.018,0.075,0.012)),('Wailau - Vegetation (slope)',(0.03,0.11,0.02)),
                 ('Wailau - Vegetation (sunlit)',(0.07,0.2,0.03)),('Wailau - Valley Floor',(0.035,0.12,0.02)),
                 ('Wailau - Basalt Scar',(0.05,0.055,0.045))):
    m=bpy.data.materials.get(name)
    if not m or not m.use_nodes: continue
    b=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED']
    if not b: continue
    b=b[0]
    for l in list(b.inputs['Base Color'].links): m.node_tree.links.remove(l)
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=0.9
# trees on the cliff ledges + valley floor
env=bpy.data.collections['90 - Environment (Wailau Valley)']
T=[bpy.data.objects[n] for n in ('JT Template - Jungletree','JT Template - Island Tree 1','JT Template - Island Tree 2') if n in bpy.data.objects]
for o in [o for o in bpy.data.objects if o.name.startswith('Jungle - Slope ')]: bpy.data.objects.remove(o,do_unlink=True)
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
ground=('Wailau - Amphitheatre Wall','Wailau - Valley Floor','Wailau - Plateau')
n=0; tries=0
while n<1600 and tries<20000:
    tries+=1
    x=random.uniform(-1950,1950); y=random.uniform(-1700,4200)
    if math.hypot(x,y)<330: continue
    h,l,nn,i,ob,_=sc.ray_cast(dg,Vector((x,y,900)),Vector((0,0,-1)),distance=2000)
    while h and ob.name not in ground and not ob.name.startswith('Wailau - Pacific'):
        h,l,nn,i,ob,_=sc.ray_cast(dg,l-Vector((0,0,0.1)),Vector((0,0,-1)),distance=2000)
    if not h or ob.name.startswith('Wailau - Pacific') or l.z<-413: continue
    if abs(nn.z)<0.6: continue                              # only ledges / gentle ground
    if ob.name=='Wailau - Plateau' and l.z>560 and random.random()<0.6: continue
    t=random.choice(T); hgt=random.uniform(16,32) if t.name.endswith('Jungletree') else random.uniform(10,18)
    s=hgt/t['h']
    o=bpy.data.objects.new('Jungle - Slope %04d'%n,t.data); env.objects.link(o)
    o.matrix_world=Matrix.Translation((x,y,l.z-0.5))@Matrix.Rotation(random.uniform(0,6.28),4,'Z')@Matrix.Scale(s,4)
    n+=1
R['slope trees']=n
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('VALLEY25',R)
