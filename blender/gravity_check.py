"""Global gravity check: drop every loose prop onto whatever is beneath it."""
import bpy, math, json, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
CX,CY=0.923723,0.925320
dg=bpy.context.evaluated_depsgraph_get(); scn=bpy.context.scene
SKIP=('Photo','Frame','Art','Mirror','Screen','Television','Cam','Light','Pivot',
      'Duct','Thruster','Staircase','Window','Exterior','Wailau','Cloud','Meadow',
      'Wedding','Grape','Carpet','Floor','Wall','Joinery','Fittings','Shelving')
R={'dropped':[], 'checked':0}
for o in list(bpy.data.objects):
    if o.type not in ('MESH','EMPTY') or o.parent is not None or not o.users_collection: continue
    if any(k in o.name for k in SKIP): continue
    pts=[]; st=[o]+list(o.children); seen=set()
    while st:
        c=st.pop()
        if c.name in seen: continue
        seen.add(c.name); st.extend(c.children)
        if c.type=='MESH' and c.data.vertices: pts.extend(c.matrix_world@v.co for v in c.data.vertices)
    if len(pts)<8: continue
    span=max(p.z for p in pts)-min(p.z for p in pts)
    if span>3.5: continue                      # architecture, not a prop
    R['checked']+=1
    base=min(p.z for p in pts)
    bx=sum(p.x for p in pts)/len(pts); by=sum(p.y for p in pts)/len(pts)
    hit=scn.ray_cast(dg, Vector((bx,by,base+0.04)), Vector((0,0,-1)), distance=2.5)
    if not hit[0]: continue
    gap=base-hit[1].z
    if abs(gap)>0.010:
        o.location.z -= gap-0.003
        R['dropped'].append({'obj':o.name,'gap':round(gap,3)})
bpy.context.view_layer.update()
R['dropped_count']=len(R['dropped'])
with open(ROOT+'recovery_review/gravity.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('GRAVITY OK checked',R['checked'],'dropped',len(R['dropped']))
