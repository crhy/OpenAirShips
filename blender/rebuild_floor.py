"""Rebuild the main-floor finished deck so it runs out to the exact edge of each
stair opening (under the railings), and put polished white marble everywhere."""
import bpy, math, json, sys
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
CX,CY=0.923723,0.925320
R={}

# ---- polished white marble, large format ----------------------------------
marble = L.tex_mat('OP - Polished White Marble', 'marble_01', scale=1.80,
                   desaturate=True, value=1.30, rough_mult=0.10, rough_add=0.0,
                   coat=0.85, rebuild=True)
R['material']=marble.name

# ---- rebuild the main floor deck with exact holes --------------------------
Z_TOP=-12.209; Z_BOT=-12.229
R_CORE=8.09; R_EDGE=29.85
HOLE_R=9.32                       # measured edge of the slab opening
OPEN=[(90.0,120.5),(270.0,300.0)]
old=bpy.data.objects.get('Main Floor - Bleached Oak Deck')
coll=old.users_collection[0] if (old and old.users_collection) else bpy.context.scene.collection
if old:
    mn=old.data.name if old.data else None
    bpy.data.objects.remove(old, do_unlink=True)
    if mn:
        mm=bpy.data.meshes.get(mn)
        if mm and mm.users==0: bpy.data.meshes.remove(mm)
m=L.Mesh('Main Floor - Marble Deck')
# solid arcs between the openings
m.sector(120.5, 270.0, R_CORE, R_EDGE, Z_BOT, Z_TOP, marble, step_deg=0.5)
m.sector(300.0, 450.0, R_CORE, R_EDGE, Z_BOT, Z_TOP, marble, step_deg=0.5)
# across each opening the floor starts at the hole edge, so it reaches the rail
for b0,b1 in OPEN:
    m.sector(b0, b1, HOLE_R, R_EDGE, Z_BOT, Z_TOP, marble, step_deg=0.5)
deck=m.build(coll, uv_scale=1.0, smooth_angle=20)
R['deck_faces']=len(deck.data.polygons)

# ---- every other floor surface gets the same marble ------------------------
swapped=[]
for o in bpy.data.objects:
    if o.type!='MESH' or not o.data.materials: continue
    for i,mm in enumerate(o.data.materials):
        if mm and ('White Marble Tile' in mm.name or 'Marble Tile' in mm.name
                   or 'Bleached Oak' in mm.name or 'Terrazzo' in mm.name
                   or 'Marble Mosaic' in mm.name or 'Herringbone' in mm.name):
            o.data.materials[i]=marble; swapped.append(o.name)
R['floors_swapped']=sorted(set(swapped))

bpy.context.view_layer.update()
from mathutils import Vector
dg=bpy.context.evaluated_depsgraph_get(); scn=bpy.context.scene
blocked={}
for tag,b0,b1 in (('A',90.0,120.5),('B',270.0,300.0)):
    hits={}
    for i in range(0,24):
        b=b0+(b1-b0)*i/23.0
        for r in (8.4,8.8,9.2):
            a=math.radians(b)
            o=Vector((CX+r*math.cos(a), CY+r*math.sin(a), -11.60))
            ok,loc,n_,i_,ob,m_=scn.ray_cast(dg,o,Vector((0,0,-1)),distance=1.6)
            if ok: hits[ob.name]=hits.get(ob.name,0)+1
    blocked[tag]=hits
R['openings']=blocked
R['openings_clear']=all(all('Staircase' in k for k in v) for v in blocked.values())
with open(ROOT+'recovery_review/floor_rebuild.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('FLOOR OK faces',R['deck_faces'],'clear',R['openings_clear'])
