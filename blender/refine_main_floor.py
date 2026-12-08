"""Main-floor refinements: white marble flooring, Persian rugs, a stocked bar,
and a fruit bowl that is actually hollow so the fruit sits inside it."""
import bpy, bmesh, math, json, sys
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
import openplan_lib as O
R={}
CX,CY=0.923723,0.925320
Z=O.FIN                      # main floor finished level

# ---------------------------------------------------------------- 1. flooring
marble = L.tex_mat('OP - White Marble Tile', 'marble_01', scale=1.15, saturation=0.28,
                   value=1.22, rough_mult=0.32, coat=0.45)
swapped=[]
for o in bpy.data.objects:
    if o.type!='MESH' or not o.data.materials: continue
    for i,m in enumerate(o.data.materials):
        if m and ('Bleached Oak' in m.name or 'Honey Oak' in m.name and 'Deck' in o.name):
            o.data.materials[i]=marble; swapped.append(o.name)
R['floor_swapped']=sorted(set(swapped))

# ---------------------------------------------------------------- 2. persian rugs
PERSIAN=[('OP - Rug (indigo & cream)',   (0.24,0.32,0.62,1)),
         ('OP - Rug (terracotta & sand)',(0.72,0.40,0.22,1)),
         ('OP - Rug (sage & chalk)',     (0.30,0.42,0.34,1)),
         ('OP - Rug (rust & charcoal)',  (0.70,0.30,0.20,1)),
         ('OP - Rug (ochre & ivory)',    (0.74,0.52,0.20,1)),
         ('OP - Rug (denim stripe)',     (0.28,0.36,0.58,1))]
made={}
for name,tint in PERSIAN:
    new = L.tex_mat('OP - Persian ' + name.split('(')[-1].rstrip(')'), 'floral_jacquard',
                    scale=1.5, saturation=1.85, value=0.62, tint=tint,
                    rough_mult=1.35, sheen=0.12, normal_strength=0.6)
    made[name]=new
hits=[]
for o in bpy.data.objects:
    if o.type!='MESH' or not o.data.materials: continue
    for i,m in enumerate(o.data.materials):
        if m and m.name in made:
            o.data.materials[i]=made[m.name]; hits.append(o.name)
R['rug_objects']=sorted(set(hits))

# ---------------------------------------------------------------- 3. fruit bowl
BOWL = L.P(159.6, 24.9, Z + 0.92)
kit = bpy.data.objects.get('Kitchen')
removed=0
if kit:
    bm=bmesh.new(); bm.from_mesh(kit.data); bm.faces.ensure_lookup_table()
    doomed=[]
    for f in bm.faces:
        c = kit.matrix_world @ f.calc_center_median()
        if (Vector((c.x-BOWL[0], c.y-BOWL[1], 0)).length < 0.34
                and BOWL[2]-0.02 < c.z < BOWL[2]+0.30):
            doomed.append(f)
    removed=len(doomed)
    if doomed:
        bmesh.ops.delete(bm, geom=doomed, context='FACES')
        bm.to_mesh(kit.data); kit.data.update()
    bm.free()
R['old_bowl_faces_removed']=removed

PROF=[(0.001,0.000),(0.070,0.004),(0.140,0.040),(0.190,0.098),(0.206,0.128),
      (0.196,0.131),(0.182,0.100),(0.132,0.048),(0.062,0.016),(0.001,0.013)]
N=48
verts=[];faces=[]
for i in range(N):
    a=2*math.pi*i/N
    ca,sa=math.cos(a),math.sin(a)
    for r,z in PROF:
        verts.append((BOWL[0]+r*ca, BOWL[1]+r*sa, BOWL[2]+z))
M=len(PROF)
for i in range(N):
    j=(i+1)%N
    for k in range(M):
        l=(k+1)%M
        faces.append([i*M+k, j*M+k, j*M+l, i*M+l])
me=bpy.data.meshes.new('Kitchen - Fruit Bowl Mesh')
me.from_pydata(verts,[],faces)
bowl_mat = L.solid_mat('OP - Bowl (glazed bone)', (0.93,0.91,0.86,1), roughness=0.14, coat=0.6)
me.materials.append(bowl_mat)
for p in me.polygons: p.use_smooth=True
me.update()
bm=bmesh.new(); bm.from_mesh(me)
bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
bm.to_mesh(me); bm.free(); me.update()
try: me.set_sharp_from_angle(angle=math.radians(50.0))
except Exception: pass
col = O.zone('Furnishings','04 - Kitchen') if hasattr(O,'zone') else bpy.context.scene.collection
old=bpy.data.objects.get('Kitchen - Fruit Bowl')
if old: bpy.data.objects.remove(old, do_unlink=True)
ob=bpy.data.objects.new('Kitchen - Fruit Bowl', me)
col.objects.link(ob)
R['bowl_rim_r']=0.206

# fruit resting on the inside of the bowl
INNER_BASE = BOWL[2] + 0.016
for nm, model, dx, dy, sc in (('Fruit - Pomegranate','food_pomegranate_01', 0.00, 0.00, 1.0),
                              ('Fruit - Lemon A','lemon', 0.075, 0.035, 1.0),
                              ('Fruit - Lemon B','lemon',-0.060, 0.070, 1.0),
                              ('Fruit - Lemon C','lemon', 0.020,-0.080, 1.0)):
    L.place(model, 'Kitchen - '+nm, (BOWL[0]+dx, BOWL[1]+dy, INNER_BASE),
            yaw=math.radians(37.0), scale=sc, col=col)

# ---------------------------------------------------------------- 4. the bar
barcol = O.zone('Furnishings','06 - Bar Lounge')
TOP = Z + 1.06
placed=[]
for i,(a,r) in enumerate(((243.4,27.15),(244.9,27.15),(250.4,27.15),(251.8,27.15),
                          (245.9,27.55),(249.3,27.55))):
    L.place('wine_bottles_01', 'Bar - Bottles %02d'%(i+1), L.P(a,r,TOP),
            yaw=L.yaw_center(a)+0.4*i, col=barcol); placed.append(a)
for i,(a,r) in enumerate(((246.6,27.1),(248.6,27.1))):
    L.place('brass_goblets', 'Bar - Glasses %02d'%(i+1), L.P(a,r,TOP), col=barcol)
# back bar shelving with a second tier of bottles
m=L.Mesh('Bar - Back Bar Shelving')
walnut=bpy.data.materials.get('OP - Walnut')
brass=L.solid_mat('OP - Bar Brass', (0.72,0.57,0.34,1), roughness=0.3, metallic=1.0)
m.sector(242.0, 253.0, 28.30, 28.62, Z, Z+0.06, walnut, step_deg=0.5)
for k in range(3):
    m.sector(242.0, 253.0, 28.30, 28.62, Z+0.55+k*0.42, Z+0.59+k*0.42, walnut, step_deg=0.5)
for a in (242.2, 247.5, 252.8):
    p=L.P(a, 28.46, Z)
    m.box((0.32,0.06,1.85), (p[0],p[1],Z+0.93), walnut, yaw=math.radians(a))
m.build(barcol, uv_scale=1.0, smooth_angle=40)
for k in range(3):
    for i in range(7):
        a=243.0+i*1.6
        L.place('wine_bottles_01', 'Bar - Back Bottles %d-%d'%(k+1,i+1),
                L.P(a, 28.46, Z+0.59+k*0.42), yaw=L.yaw_center(a)+0.9*i,
                col=barcol, include=['alsace'] if i%3==0 else (['bordeaux'] if i%3==1 else ['burgundy']))
# a cocktail shaker
sh=L.Mesh('Bar - Cocktail Shaker')
steel=L.solid_mat('OP - Shaker Steel', (0.80,0.81,0.83,1), roughness=0.18, metallic=1.0)
sp=L.P(247.9, 27.1, TOP)
sh.cylinder(0.046, 0.150, (sp[0],sp[1],TOP+0.075), steel, segments=28)
sh.cylinder(0.046, 0.050, (sp[0],sp[1],TOP+0.172), steel, segments=28, radius_top=0.036)
sh.cylinder(0.030, 0.032, (sp[0],sp[1],TOP+0.208), steel, segments=24, radius_top=0.026)
sh.cylinder(0.016, 0.016, (sp[0],sp[1],TOP+0.230), steel, segments=16)
sh.build(barcol, smooth_angle=40)
R['bar_bottle_sets']=6+21
R['bar_extras']=['back bar shelving','cocktail shaker','2 goblet sets']

with open(ROOT+'recovery_review/refine_main.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('REFINE MAIN OK', {k:(v if not isinstance(v,list) else len(v)) for k,v in R.items()})
