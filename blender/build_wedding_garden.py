"""Original editable edible garden, meter-scale, deterministic geometry."""
import bpy, math, random, json
from mathutils import Vector, Matrix
from math import sin,cos,pi
ROOT='/media/rhy/data/OpenAirShipsBlender'
assert not bpy.data.collections.get('07 - Edible Wedding Garden')
random.seed(472)
col=bpy.data.collections.new('07 - Edible Wedding Garden');bpy.context.scene.collection.children.link(col)
Z=18.0170498; C=Vector((.923723,.925320,Z))
def mat(name,color,rough=.5,noise=0):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
 n=m.node_tree.nodes;p=n.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough
 if noise:
  t=n.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=noise
  ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(*(v*.55 for v in color),1);ramp.color_ramp.elements[1].color=(*color,1)
  m.node_tree.links.new(t.outputs['Fac'],ramp.inputs[0]);m.node_tree.links.new(ramp.outputs[0],p.inputs['Base Color'])
  b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=.17;b.inputs['Distance'].default_value=.018
  m.node_tree.links.new(t.outputs['Fac'],b.inputs['Height']);m.node_tree.links.new(b.outputs[0],p.inputs['Normal'])
 return m
mats=[mat('Garden - Ivory mineral planters',(.72,.65,.51),.72,65),mat('Garden - Moist potting soil',(.052,.027,.012),.95,45),mat('Garden - Warm bark',(.19,.095,.035),.85,18),mat('Garden - Deep living foliage',(.038,.16,.021),.43,7),mat('Garden - Fresh foliage',(.12,.29,.035),.45,9),mat('Garden - Leaf highlights',(.22,.36,.06),.47),mat('Garden - Ripe orange',(.95,.245,.008),.38,65),mat('Garden - Red apple',(.52,.025,.013),.27,5),mat('Garden - Peach blush',(.85,.30,.085),.67,6),mat('Garden - Golden pear',(.52,.48,.07),.44,30),mat('Garden - Purple plum',(.115,.025,.17),.32,5),mat('Garden - Ripe dates',(.32,.12,.025),.42),mat('Garden - Purple table grapes',(.13,.028,.21),.3),mat('Garden - Green table grapes',(.39,.53,.11),.31),mat('Garden - Oiled pergola oak',(.32,.18,.075),.43,8),mat('Garden - Champagne fittings',(.53,.37,.14),.28),mat('Garden - Strawberry red',(.65,.025,.014),.4),mat('Garden - White strawberry blossoms',(.92,.88,.74),.58)]
mats[15].node_tree.nodes.get('Principled BSDF').inputs['Metallic'].default_value=.78
class Mesh:
 def __init__(self):self.v=[];self.f=[];self.mi=[]
 def face(self,vs,mi):self.f.append(vs);self.mi.append(mi)
 def tube(self,a,b,r1,r2,mi,n=9):
  a,b=Vector(a),Vector(b);d=b-a
  if d.length<1e-6:return
  q=d.to_track_quat('Z','Y');i=len(self.v)
  for p,r in [(a,r1),(b,r2)]:
   for j in range(n):self.v.append(p+q@Vector((r*cos(j*2*pi/n),r*sin(j*2*pi/n),0)))
  for j in range(n):self.face([i+j,i+(j+1)%n,i+(j+1)%n+n,i+j+n],mi)
  self.face([i+j for j in reversed(range(n))],mi);self.face([i+n+j for j in range(n)],mi)
 def ball(self,p,r,mi,n=10,k=7,pear=False):
  p=Vector(p);r=Vector(r);i=len(self.v)
  for row in range(k+1):
   t=pi*row/k;w=(.66-.30*cos(t)) if pear else 1
   for j in range(n):
    a=2*pi*j/n;self.v.append(p+Vector((r.x*sin(t)*cos(a)*w,r.y*sin(t)*sin(a)*w,r.z*cos(t))))
  for row in range(k):
   for j in range(n):self.face([i+row*n+j,i+row*n+(j+1)%n,i+(row+1)*n+(j+1)%n,i+(row+1)*n+j],mi)
 def leaf(self,p,d,L,W,mi,lobed=False):
  p=Vector(p);d=Vector(d).normalized();q=d.to_track_quat('X','Z');i=len(self.v)
  if not lobed:
   pts=[(0,0,0),(.38*L,W,0),(.52*L,0,.13*L),(.38*L,-W,0),(L,0,-.12*L)]
   self.v.extend([p+q@Vector(v) for v in pts]);self.face([i,i+1,i+2],mi);self.face([i,i+2,i+3],mi);self.face([i+1,i+4,i+2],mi);self.face([i+2,i+4,i+3],mi)
  else:
   pts=[(0,0,0),(.12*L,.42*L,0),(.32*L,.29*L,0),(.43*L,.55*L,0),(.58*L,.3*L,0),(L,0,.04*L),(.58*L,-.3*L,0),(.43*L,-.55*L,0),(.32*L,-.29*L,0),(.12*L,-.42*L,0),(.45*L,0,.08*L)]
   self.v.extend([p+q@Vector(v) for v in pts])
   for j in range(10):self.face([i+j,i+(j+1)%10,i+10],mi)
 def lathe(self,p,profile,mi,n=48):
  p=Vector(p);i=len(self.v)
  for r,z in profile:
   for j in range(n):self.v.append(p+Vector((r*cos(j*2*pi/n),r*sin(j*2*pi/n),z)))
  for row in range(len(profile)-1):
   for j in range(n):self.face([i+row*n+j,i+row*n+(j+1)%n,i+(row+1)*n+(j+1)%n,i+(row+1)*n+j],mi)
 def box(self,p,d,mi):
  p=Vector(p);i=len(self.v);self.v.extend([p+Vector((x*d[0]/2,y*d[1]/2,z*d[2]/2)) for x,y,z in [(-1,-1,-1),(-1,-1,1),(-1,1,-1),(-1,1,1),(1,-1,-1),(1,-1,1),(1,1,-1),(1,1,1)]])
  for f in [(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)]:self.face([i+j for j in f],mi)
 def done(self,name):
  me=bpy.data.meshes.new(name);me.from_pydata(self.v,[],self.f);me.update();o=bpy.data.objects.new(name,me);col.objects.link(o)
  for m in mats:me.materials.append(m)
  for p,mi in zip(me.polygons,self.mi):p.material_index=mi;p.use_smooth=len(p.vertices)==4
  return o
def pot(p,r=.49,h=.69):
 m=Mesh();m.lathe(p,[(0,0),(r*.77,0),(r*.8,.055),(r,h-.075),(r+.018,h-.06),(r+.018,h-.015),(r-.035,h),(r-.07,h-.025),(r-.07,h-.10)],0)
 m.lathe(p,[(0,h-.085),(r-.07,h-.085)],1)
 # Restrained brass bands.
 for zz in [.07,h-.12]:m.lathe(p,[(r*.8 if zz<.1 else r*.99,zz),(r*.81 if zz<.1 else r*.995,zz+.012)],15)
 return m
def label(p,title):
 # Small radial-facing nursery plaque; individual species remain identifiable.
 v=(Vector(p)-C);v.z=0;v.normalize();pos=Vector(p)-v*.505+Vector((0,0,.43))
 cu=bpy.data.curves.new(title+' plaque','FONT');cu.body=title.upper();cu.align_x='CENTER';cu.size=.065;cu.extrude=.0008
 o=bpy.data.objects.new('Botanical plaque - '+title,cu);col.objects.link(o);o.location=pos;o.rotation_mode='QUATERNION';o.rotation_quaternion=(-v).to_track_quat('Z','Y');cu.materials.append(mats[15])
species=['Orange','Apple','Peach','Pear','Plum'];manifest=[]
def tree(p,sp,num):
 p=Vector(p);m=pot(p);top=p+Vector((0,0,2.12+random.uniform(-.1,.14)));m.tube(p+Vector((0,0,.60)),top,.071,.023,2,12)
 for b in range(11):
  a=b*2.399;cluster=top+Vector((cos(a)*random.uniform(.37,.63),sin(a)*random.uniform(.37,.63),random.uniform(-.32,.47)))
  start=p+Vector((0,0,random.uniform(1.15,1.70)));m.tube(start,cluster,.027,.006,2)
  for k in range(68):
   off=Vector((random.uniform(-.38,.38),random.uniform(-.38,.38),random.uniform(-.3,.34)))
   leafp=cluster+off;d=Vector((off.x,off.y,random.uniform(-.15,.15)))
   m.leaf(leafp,d,random.uniform(.12,.23),random.uniform(.03,.065),random.choices([3,4,5],[.5,.4,.1])[0])
  for k in range(5):
   f=cluster+Vector((random.uniform(-.28,.28),random.uniform(-.28,.28),random.uniform(-.31,.08)))
   r=[(.055,.055,.055),(.053,.052,.050),(.053,.051,.05),(.061,.058,.081),(.033,.033,.044)][sp]
   m.ball(f,r,6+sp,12,8,sp==3);m.tube(f+Vector((0,0,r[2]*.85)),f+Vector((.006,0,r[2]+.025)),.003,.002,2,5)
   if sp in (1,2):m.ball(f+Vector((0,0,r[2]*.9)),(.011,.01,.005),2,8,4)
 m.done('Orchard %02d - %s tree and planter'%(num,species[sp]));label(p,species[sp]);manifest.append({'kind':species[sp],'position':list(p),'pot_diameter':.98,'approx_height':2.85})
angles=[-178,-155,-132,-109,-86,-35,-12,11,34,139,162]
for i,a in enumerate(angles):tree(C+Vector((13.35*cos(math.radians(a)),13.35*sin(math.radians(a)),0)),i%5,i+1)
for i,a in enumerate([5,39,137,173]):tree(C+Vector((9.65*cos(math.radians(a)),9.65*sin(math.radians(a)),0)),(i+1)%5,12+i)
def palm(p,num):
 p=Vector(p);m=pot(p,.54,.76);crown=p+Vector((.08,0,2.72));m.tube(p+Vector((0,0,.68)),crown,.115,.085,2,14)
 for j in range(24):
  z=.78+j*.078;m.lathe(p+Vector((.08*(z-.68)/2.04,0,0)),[(.105,z),(.123,z+.028),(.106,z+.052)],2,14)
 for j in range(13):
  a=2*pi*j/13;dr=Vector((cos(a),sin(a),0));side=Vector((-sin(a),cos(a),0));L=random.uniform(1.12,1.48)
  prev=crown
  for k in range(1,19):
   t=k/18;point=crown+dr*(L*t)+Vector((0,0,.75*sin(t*pi*.9)-.42*t))
   m.tube(prev,point,.017*(1-t)+.003,.014*(1-t)+.002,4,6);prev=point
   for sign in [-1,1]:m.leaf(point,(side*sign*.85+dr*.5+Vector((0,0,-.32))),.46*sin(pi*t)**.55+.035,.021,3 if j%3 else 4)
 for j in range(5):
  a=j*2*pi/5;center=crown+Vector((.23*cos(a),.23*sin(a),-.30))
  m.tube(crown,center,.012,.008,4)
  for k in range(33):
   t=random.random();m.ball(center+Vector((random.uniform(-.09,.09)*(1-t*.6),random.uniform(-.09,.09)*(1-t*.6),-.35*t)),(.018,.019,.031),11,8,5)
 m.done('Date palm %02d - Potted edible Phoenix'%num);manifest.append({'kind':'Date palm','position':list(p),'approx_height':3.2})
for i,a in enumerate([-118,-25,72,112,155]):palm(C+Vector((10*cos(math.radians(a)),10*sin(math.radians(a)),0)),i+1)
for i,a in enumerate([-58,57,123]):palm(C+Vector((13.35*cos(math.radians(a)),13.35*sin(math.radians(a)),0)),i+6)
# Seven-meter wedding pergola on the far deck; 2.25m clear width, 2.55m beam clearance.
origin=C+Vector((0,11.75,0));m=Mesh()
for x in [-3.5,0,3.5]:
 for y in [-1.2,1.2]:
  p=origin+Vector((x,y,0));m.box(p+Vector((0,0,1.32)),(.13,.13,2.64),14);m.box(p+Vector((0,0,.09)),(.17,.17,.18),15)
  for sign in [-1,1]:m.tube(p+Vector((0,0,2.08)),p+Vector((sign*.47,0,2.58)),.045,.045,14,4)
for y in [-1.2,1.2]:m.box(origin+Vector((0,y,2.66)),(7.6,.16,.22),14)
for i in range(18):m.box(origin+Vector((-3.65+i*7.3/17,0,2.85)),(.075,2.9,.14),14)
for y in [-.8,-.4,0,.4,.8]:m.box(origin+Vector((0,y,2.95)),(7.7,.045,.045),14)
o=m.done('Wedding grape pergola - Oak frame');o['clear_width_m']=2.27;o['clear_height_m']=2.55;o['length_m']=7.0
vines=Mesh()
for j,x in enumerate([-3.5,0,3.5]):
 for y in [-1.2,1.2]:
  p=origin+Vector((x,y,0));pplan=p+Vector((0,.40*(1 if y>0 else -1),0));pm=pot(pplan,.32,.46);pm.done('Grape planter %s %s'%(x,y));prev=pplan+Vector((0,0,.40))
  for k in range(1,40):
   t=k/39;q=p+Vector((.1*cos(t*5*pi),.1*sin(t*5*pi),.4+2.55*t));vines.tube(prev,q,.025*(1-t)+.01,.023*(1-t)+.009,2);prev=q
   if k%2==0 and t>.3:vines.leaf(q,(cos(k),sin(k),.25),.22,.1,4,True)
for j in range(12):
 y=-1.20+j*2.4/11;prev=origin+Vector((-3.6,y,2.98))
 for k in range(1,55):
  x=-3.6+k*7.2/54;p=origin+Vector((x,y+.10*sin(k*.6+j),2.97+.055*sin(k*.8)));vines.tube(prev,p,.013,.011,2,6);prev=p
  for side in [-1,1]:vines.leaf(p,(random.uniform(-.8,.8),side,random.uniform(-.2,.4)),random.uniform(.22,.36),.1,3 if k%3 else 4,True)
  if k%9==j%9:
   g=p+Vector((0,0,-.20));vines.tube(p,g,.006,.004,2,5)
   for layer in range(5):
    n=6-layer
    for b in range(n):
     a=2*pi*b/n;rr=.056*(1-layer/5);vines.ball(g+Vector((rr*cos(a),rr*sin(a),-.04*layer)),(.027,.028,.031),12 if j%2 else 13,8,6)
vines.done('Wedding arbor - Trained grape vines, lobed leaves and hanging fruit')
# Low edible strawberry planters flank entrances; no planting in the walkway.
for x in [-4.25,4.25]:
 for y in [-1.3,1.3]:
  p=origin+Vector((x,y,0));m=pot(p,.38,.43)
  for k in range(70):
   a=random.random()*2*pi;r=random.random()*.32;q=p+Vector((r*cos(a),r*sin(a),random.uniform(.4,.55)))
   m.leaf(q,(cos(a),sin(a),.2),.13,.055,4)
   if k%5==0:m.ball(q+Vector((0,0,-.035)),(.026,.026,.033),16,8,6)
   if k%9==0:
    for t in range(5):m.ball(q+Vector((.018*cos(t*2*pi/5),.018*sin(t*2*pi/5),.01)),(.012,.012,.004),17,6,4)
  m.done('Edible wedding border - Strawberries %s %s'%(x,y))
with open(ROOT+'/recovery_review/wedding_garden_manifest.json','w') as f:json.dump({'trees':manifest,'pergola_clearance':{'width_m':2.27,'height_m':2.55},'note':'Original geometry. Edible crop species; botanical visualization, not engineering or growing-condition certification.'},f,indent=2)
bpy.context.scene['edible_wedding_garden_v1']=True
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/AirShip - Edible Wedding Garden.blend')
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   r=area.spaces.active.region_3d;r.view_location=C+Vector((0,0,1));r.view_rotation=Vector((0,-1,2.4)).to_track_quat('Z','Y');r.view_distance=38;r.view_perspective='ORTHO';area.spaces.active.shading.type='MATERIAL';area.tag_redraw()
