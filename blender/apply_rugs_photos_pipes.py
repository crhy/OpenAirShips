"""Apply the Persian carpets, fill the photo frames, make the thrust pipes one
colour, and report anything still covering the stair openings."""
import bpy, bmesh, math, json, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
CX,CY=0.923723,0.925320
R={}

# ---------------------------------------------------------------- 1. carpets
def rug_mat(name, png):
    m=bpy.data.materials.get(name)
    if m: bpy.data.materials.remove(m)
    m=bpy.data.materials.new(name); m.use_nodes=True
    nt=m.node_tree; nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf=nt.nodes.new('ShaderNodeBsdfPrincipled')
    tex=nt.nodes.new('ShaderNodeTexImage')
    tex.image=bpy.data.images.load(ROOT+'textures/persian/'+png, check_existing=True)
    bsdf.inputs['Roughness'].default_value=0.92
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return m
RUGS={'madder':rug_mat('Persian Carpet (madder)','persian_madder.png'),
      'indigo':rug_mat('Persian Carpet (indigo)','persian_indigo.png'),
      'ivory' :rug_mat('Persian Carpet (ivory)','persian_ivory.png')}

def rug_quad(name, bearing, r_centre, width, length, mat, coll, z):
    """Rectangular carpet, long axis tangential, UVs mapped 0..1 across it."""
    a=math.radians(bearing)
    ux,uy=math.cos(a),math.sin(a)             # radial
    tx,ty=-math.sin(a),math.cos(a)            # tangential
    cx=CX+r_centre*ux; cy=CY+r_centre*uy
    hw,hl=width/2.0,length/2.0
    corners=[(-hw,-hl),(hw,-hl),(hw,hl),(-hw,hl)]
    verts=[(cx+u*ux+v*tx, cy+u*uy+v*ty, z) for u,v in corners]
    old=bpy.data.objects.get(name)
    if old:
        me_n=old.data.name if old.data else None
        bpy.data.objects.remove(old, do_unlink=True)
        me_o=bpy.data.meshes.get(me_n) if me_n else None
        if me_o and me_o.users==0: bpy.data.meshes.remove(me_o)
    me=bpy.data.meshes.new(name+' Mesh')
    me.from_pydata(verts,[],[[0,1,2,3]])
    me.materials.append(mat); me.update()
    uv=me.uv_layers.new(name='UVMap')
    for i,co in enumerate([(0,0),(1,0),(1,1),(0,1)]): uv.data[i].uv=co
    ob=bpy.data.objects.new(name, me); coll.objects.link(ob)
    return ob

FIN=-15.3934+0.020
LOWER=[('Library and Media',292.5,19.6,6.2,9.0,'madder'),
       ('Bedroom One',67.5-6.2,17.8,5.4,7.6,'indigo'),
       ('Bedroom Two',247.5-6.2,17.8,5.4,7.6,'madder'),
       ('Lounge',112.5,18.6,5.8,8.4,'ivory')]
made=[]
for room,b,rc,wdt,lng,key in LOWER:
    col=bpy.data.collections.get(room)
    if not col: continue
    # delete the old banded rug geometry
    for o in list(col.objects):
        if 'Rug' in o.name:
            bpy.data.objects.remove(o, do_unlink=True)
    rug_quad('Lower Deck - %s Carpet'%room, b, rc, wdt, lng, RUGS[key], col, FIN+0.012)
    made.append(room)

MAIN_Z=-12.209
MAIN=[('01 - Master Suite',22.5,25.0,6.0,9.0,'indigo'),
      ('03 - Arrival',112.5,25.4,5.6,8.4,'ivory'),
      ('05 - Dining',202.5,25.2,6.0,9.6,'madder'),
      ('06 - Bar Lounge',247.5,23.6,5.4,8.0,'indigo'),
      ('07 - Media Lounge',292.5,24.4,6.0,9.0,'madder'),
      ('08 - Quiet Lounge',337.5,25.0,5.4,8.0,'ivory')]
for zone,b,rc,wdt,lng,key in MAIN:
    col=bpy.data.collections.get(zone)
    if not col:
        cands=[c for c in bpy.data.collections if c.name.endswith(zone.split(' - ')[-1])]
        col=cands[0] if cands else None
    if not col: continue
    rug_quad('Main Floor - %s Carpet'%zone.split(' - ')[-1], b, rc, wdt, lng, RUGS[key], col, MAIN_Z+0.012)
    made.append(zone)
R['carpets']=made

# strip the old flat rug materials off the zone meshes so they stop showing
stripped=[]
plain=L.solid_mat('OP - Floor Under Rug', (0.86,0.84,0.80,1), roughness=0.35, coat=0.3)
for o in bpy.data.objects:
    if o.type!='MESH' or not o.data.materials: continue
    for i,m in enumerate(o.data.materials):
        if m and ('Rug' in m.name or 'Persian Rug' in m.name) and 'Carpet' not in m.name:
            o.data.materials[i]=plain; stripped.append(o.name)
R['rug_material_stripped']=sorted(set(stripped))

# ---------------------------------------------------------------- 2. photos
photos=[]
for i in range(8):
    m=bpy.data.materials.new('Family Photo %02d'%(i+1)); m.use_nodes=True
    nt=m.node_tree; nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial'); b=nt.nodes.new('ShaderNodeBsdfPrincipled')
    t=nt.nodes.new('ShaderNodeTexImage')
    t.image=bpy.data.images.load(ROOT+'textures/photos/family_%02d.png'%(i+1), check_existing=True)
    b.inputs['Roughness'].default_value=0.35
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    photos.append(m)
filled=0
for o in bpy.data.objects:
    if 'Photo' not in o.name and 'Frame' not in o.name and 'picture_frame' not in o.name: continue
    tgt=[o]+list(o.children)
    for c in tgt:
        if c.type!='MESH' or not c.data.materials: continue
        for i,m in enumerate(c.data.materials):
            if m and any(k in m.name.lower() for k in ('picture','frame','photo','canvas','mat')):
                if 'Family Photo' in m.name: continue
                c.data.materials[i]=photos[filled % 8]; filled+=1
R['frames_filled']=filled

# ---------------------------------------------------------------- 3. pipes
white=L.solid_mat('Structure - Duct White', (0.90,0.90,0.89,1), roughness=0.36, coat=0.15)
n=0
for k in range(1,9):
    o=bpy.data.objects.get('Lower Deck - Pipe Partition %02d'%k)
    if o and o.data.materials:
        for i in range(len(o.data.materials)): o.data.materials[i]=white
        n+=1
hull=bpy.data.objects['Airship - Complete Exterior']
if white.name not in [m.name for m in hull.data.materials if m]:
    hull.data.materials.append(white)
wi=[i for i,m in enumerate(hull.data.materials) if m and m.name==white.name][0]
cnt=0
for p in hull.data.polygons:
    c=hull.matrix_world@p.center
    r=math.hypot(c.x-CX,c.y-CY)
    if -15.42<c.z<-12.30 and 13.4<r<22.2:
        p.material_index=wi; cnt+=1
hull.data.update()
R['pipes_uniform']={'partitions':n,'hull_faces':cnt}

# ---------------------------------------------------------------- 3b. the bar
import openplan_lib as O
Z=O.FIN
bar_col=None
for c in bpy.data.collections:
    if c.name.endswith('Bar Lounge'): bar_col=c; break
if bar_col is not None:
    doomed=[o.name for o in bar_col.objects if 'Back Bar' in o.name or 'Back Bottles' in o.name]
    for nm in doomed:
        ob=bpy.data.objects.get(nm)
        if ob is None: continue
        if ob.get('polyhaven_asset'):
            L.remove_hierarchy(nm)
        else:
            bpy.data.objects.remove(ob, do_unlink=True)
    walnut=bpy.data.materials.get('OP - Walnut')
    R_BACK=27.62                      # right up against the back of the counter
    m=L.Mesh('Bar - Back Bar Shelving')
    m.sector(243.0, 252.0, R_BACK, R_BACK+0.34, Z, Z+0.06, walnut, step_deg=0.5)
    for k in range(4):
        m.sector(243.0, 252.0, R_BACK, R_BACK+0.34, Z+0.50+k*0.40, Z+0.54+k*0.40, walnut, step_deg=0.5)
    for a in (243.1, 247.5, 251.9):
        p=L.P(a, R_BACK+0.17, Z)
        m.box((0.36,0.06,2.06), (p[0],p[1],Z+1.03), walnut, yaw=math.radians(a))
    m.build(bar_col, uv_scale=1.0, smooth_angle=40)
    placed=0
    for k in range(4):
        zt=Z+0.54+k*0.40
        for i in range(9):
            a=243.5+i*0.95
            if (k+i)%4==3:
                L.place('brass_goblets','Bar - Shelf Glass %d-%d'%(k+1,i+1),
                        L.P(a,R_BACK+0.17,zt), col=bar_col)
            else:
                inc=['alsace'] if i%3==0 else (['bordeaux'] if i%3==1 else ['burgundy'])
                L.place('wine_bottles_01','Bar - Shelf Bottles %d-%d'%(k+1,i+1),
                        L.P(a,R_BACK+0.17,zt), yaw=L.yaw_center(a)+0.7*i,
                        col=bar_col, include=inc)
            placed+=1
    R['bar_shelf_items']=placed

# ---------------------------------------------------------------- 4. stairwell
cover=[]
OPEN=[(90.0,120.5,-12.40,-12.05),(270.0,300.0,-12.40,-12.05),
      (102.5,132.0,17.70,18.20),(282.0,312.0,17.70,18.20)]
for o in bpy.data.objects:
    if o.type!='MESH' or not o.users_collection or not o.data.polygons: continue
    if 'Staircase' in o.name: continue
    if len(o.data.polygons)>400000: continue
    mw=o.matrix_world
    for b0,b1,z0,z1 in OPEN:
        k=0
        for p in o.data.polygons:
            c=mw@p.center
            r=math.hypot(c.x-CX,c.y-CY)
            if not (8.05<r<9.55) or not (z0<c.z<z1): continue
            b=math.degrees(math.atan2(c.y-CY,c.x-CX))%360
            bb=b+360 if b1>360 and b<b1-360 else b
            if b0<=bb<=b1: k+=1
        if k: cover.append({'obj':o.name,'arc':[b0,b1],'faces':k})
R['still_covering_openings']=cover
with open(ROOT+'recovery_review/rugs_photos_pipes.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('APPLY OK')
