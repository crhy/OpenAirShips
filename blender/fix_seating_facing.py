"""Turn every couch and lounge chair to face the glass.

Facing is judged from the geometry itself - the backrest is the tall part, so a
seat faces the glass when its backrest points in toward the core.
"""
import bpy, math, json
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
FLIP={'sofa_02','sofa_03','Sofa_01','ArmChair_01','GreenChair_01',
      'mid_century_lounge_chair','modern_arm_chair_01','CoffeeTable_01'}
FLIP.discard('CoffeeTable_01')

def facing(root):
    pts=[]
    stack=list(root.children)
    while stack:
        c=stack.pop(); stack.extend(c.children)
        if c.type=='MESH' and c.data.vertices:
            pts.extend(c.matrix_world@v.co for v in c.data.vertices)
    if len(pts)<16: return None
    zmin=min(p.z for p in pts); zmax=max(p.z for p in pts)
    if zmax-zmin<0.35: return None
    cut=zmin+(zmax-zmin)*0.62
    hi=[p for p in pts if p.z>=cut]
    if len(hi)<8: return None
    call=Vector((sum(p.x for p in pts)/len(pts), sum(p.y for p in pts)/len(pts),0))
    chi=Vector((sum(p.x for p in hi)/len(hi), sum(p.y for p in hi)/len(hi),0))
    back=chi-call
    radial=Vector((call.x-CX, call.y-CY,0))
    if back.length<1e-4 or radial.length<1e-4: return None
    return back.normalized().dot(radial.normalized())

R={'flipped':[], 'left_alone':[]}
for o in list(bpy.data.objects):
    aid=o.get('polyhaven_asset')
    if not aid or aid not in FLIP: continue
    d=facing(o)
    if d is None: continue
    if d > 0.15:                       # backrest points outward => seat faces the core
        o.rotation_euler.z += math.pi
        bpy.context.view_layer.update()
        R['flipped'].append({'obj':o.name,'asset':aid,'was':round(d,3),'now':round(facing(o),3)})
    else:
        R['left_alone'].append({'obj':o.name,'asset':aid,'dot':round(d,3)})
bpy.context.view_layer.update()
after={'GLASS':0,'CORE':0,'sideways':0}
for o in bpy.data.objects:
    aid=o.get('polyhaven_asset')
    if not aid or aid not in FLIP: continue
    d=facing(o)
    if d is None: continue
    after['GLASS' if d<-0.15 else ('CORE' if d>0.15 else 'sideways')]+=1
R['after']=after
R['flipped_count']=len(R['flipped'])
with open(ROOT+'recovery_review/seating_fix.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('SEATING FIX OK flipped',len(R['flipped']),'after',after)
