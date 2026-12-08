"""Issue #19 - a large famous work on each flat downstairs wall panel.

Eight bays, two flat panels either side of each doorway, sixteen works.
Frames are slim and understated so the paintings carry the wall.
"""
import bpy, math, json, sys
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
CX,CY=0.923723,0.925320
FIN=-15.3934+0.020
CEIL=-12.3344
R_WALL=13.63
R={'hung':[]}

WORKS=[('Mona Lisa','mona_lisa'),('The Starry Night','starry_night'),
       ('The Scream','the_scream'),('Girl with a Pearl Earring','girl_pearl'),
       ('The Kiss','the_kiss'),('The Birth of Venus','birth_of_venus'),
       ('Guernica','guernica'),('The Persistence of Memory','persistence'),
       ('American Gothic','american_gothic'),('The Night Watch','night_watch'),
       ('Las Meninas','las_meninas'),('The Great Wave off Kanagawa','great_wave'),
       ('Water Lilies','water_lilies'),('The Creation of Adam','creation_of_adam'),
       ('Nighthawks','nighthawks'),('Waterfall (M.C. Escher)','escher_waterfall')]

def art_mat(name, png):
    m=bpy.data.materials.get(name)
    if m: bpy.data.materials.remove(m)
    m=bpy.data.materials.new(name); m.use_nodes=True
    nt=m.node_tree; nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial'); b=nt.nodes.new('ShaderNodeBsdfPrincipled')
    t=nt.nodes.new('ShaderNodeTexImage')
    t.image=bpy.data.images.load(ROOT+'textures/art/'+png+'.png', check_existing=True)
    b.inputs['Roughness'].default_value=0.62
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    return m
frame_mat=L.solid_mat('Art - Understated Frame', (0.22,0.19,0.16,1), roughness=0.34, coat=0.25)

BAYS=[(22.5,'Bathroom Forward'),(67.5,'Bedroom One'),(112.5,'Lounge'),(157.5,'Kitchen'),
      (202.5,'Bathroom Aft'),(247.5,'Bedroom Two'),(292.5,'Library and Media'),
      (337.5,'Laundry and Utility')]
DOOR_HALF=3.6; HALF=15.5
idx=0
for C,room in BAYS:
    col=bpy.data.collections.get(room) or bpy.context.scene.collection
    for side in (-1, 1):
        if idx>=len(WORKS): break
        title, png = WORKS[idx]
        # centre of the flat panel either side of the doorway
        lo = C-HALF if side<0 else C+DOOR_HALF
        hi = C-DOOR_HALF if side<0 else C+HALF
        mid = (lo+hi)/2.0
        half_w = min(5.0, (hi-lo)/2.0 - 1.0)
        z0, z1 = FIN+0.95, FIN+2.72
        nm='Art - %s'%title
        old=bpy.data.objects.get(nm)
        if old:
            mn=old.data.name if old.data else None
            bpy.data.objects.remove(old, do_unlink=True)
            if mn:
                mm=bpy.data.meshes.get(mn)
                if mm and mm.users==0: bpy.data.meshes.remove(mm)
        m=L.Mesh(nm)
        m.sector(mid-half_w-0.10, mid+half_w+0.10, R_WALL+0.030, R_WALL+0.075,
                 z0-0.09, z1+0.09, frame_mat, step_deg=0.5)
        m.sector(mid-half_w, mid+half_w, R_WALL+0.070, R_WALL+0.082,
                 z0, z1, art_mat('Art Canvas - '+title, png), step_deg=0.5)
        m.build(col, uv_scale=1.0, smooth_angle=30)
        R['hung'].append({'work':title,'room':room,'bearing':round(mid,2),
                          'width_deg':round(half_w*2,2)})
        idx+=1
bpy.context.view_layer.update()
with open(ROOT+'recovery_review/art.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('ART OK', len(R['hung']))
