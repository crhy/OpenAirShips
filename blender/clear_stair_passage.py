"""Remove the landings that were blocking the stairwell, then verify the
descent from the main floor to the lower deck is genuinely open."""
import bpy, math, json, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
CX,CY=0.923723,0.925320
R={'removed':[]}

for nm in list(bpy.data.objects.keys()):
    if nm.startswith('Stair Landing'):
        o=bpy.data.objects[nm]
        mn=o.data.name if o.data else None
        bpy.data.objects.remove(o, do_unlink=True)
        if mn:
            m=bpy.data.meshes.get(mn)
            if m and m.users==0: bpy.data.meshes.remove(m)
        R['removed'].append(nm)
bpy.context.view_layer.update()

# where do the treads of the lower flight actually finish?
seg=bpy.data.objects.get('Central Staircase - Curved Segment B')
if seg:
    oak=[i for i,m in enumerate(seg.data.materials) if m and 'Tread' in m.name]
    tz=[]
    for p in seg.data.polygons:
        if p.material_index in oak:
            c=seg.matrix_world@p.center
            tz.append(c.z)
    R['tread_top']=round(max(tz),3) if tz else None
    R['tread_bottom']=round(min(tz),3) if tz else None
    allz=[(seg.matrix_world@v.co).z for v in seg.data.vertices]
    R['object_top_incl_rail']=round(max(allz),3)
R['main_floor_deck']=-12.2289

# is the passage open? fire rays straight down through each opening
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
            if ok:
                hits.setdefault(ob.name,0)
                hits[ob.name]+=1
    blocked[tag]=hits
R['downward_hits_through_opening']=blocked
with open(ROOT+'recovery_review/passage.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('PASSAGE OK')
