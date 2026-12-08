import bpy, math, json, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
CX,CY=0.923723,0.925320
R={'seated':[], 'spaced':[]}

def parts(name):
    o=bpy.data.objects.get(name)
    if not o: return None,[]
    pts=[]; st=list(o.children) or [o]
    while st:
        c=st.pop(); st.extend(c.children)
        if c.type=='MESH' and c.data.vertices: pts.extend(c.matrix_world@v.co for v in c.data.vertices)
    return o, pts

def top_of(name):
    o,pts=parts(name)
    return max(p.z for p in pts) if pts else None

def foot_radius(name):
    o,pts=parts(name)
    if not pts: return None
    cx=sum(p.x for p in pts)/len(pts); cy=sum(p.y for p in pts)/len(pts)
    return max(math.hypot(p.x-cx,p.y-cy) for p in pts)

def sit_on(prop, support, clearance=0.004):
    po,ppts=parts(prop)
    t=top_of(support)
    if po is None or t is None or not ppts: return False
    base=min(p.z for p in ppts)
    po.location.z += (t + clearance) - base
    bpy.context.view_layer.update()
    R['seated'].append({'prop':prop,'on':support,'top':round(t,3)})
    return True

def put_at(name, ang, r):
    o=bpy.data.objects.get(name)
    if not o: return False
    o.location = L.P(ang, r, o.location.z)
    bpy.context.view_layer.update()
    R['spaced'].append({'obj':name,'deg':ang,'r':r})
    return True

# --- bedrooms ---------------------------------------------------------------
for tag,C in (('Bedroom One',67.5), ('Bedroom Two',247.5)):
    put_at('%s - Chair'%tag,      C+6.6, 21.6)
    put_at('%s - Side Table'%tag, C+9.8, 22.6)
    put_at('%s - Plant'%tag,      C+13.4, 23.8)
    for lab in ('L','R'):
        sit_on('%s - Lamp %s'%(tag,lab), '%s - Nightstand %s'%(tag,lab))

# --- lounge -----------------------------------------------------------------
sit_on('Lounge - Tea', 'Lounge - Coffee Table')
sit_on('Lounge - Gamepad', 'Lounge - Coffee Table')

# --- bar lounge: open the seating group out ---------------------------------
put_at('Bar - Coffee Table', 247.5, 21.5)
put_at('Bar - Ottoman',      252.0, 21.0)
put_at('Bar - Green Chair',  243.0, 21.4)
put_at('Bar - Sofa',         247.5, 23.6)

# --- library / media props ---------------------------------------------------
sit_on('Library - Tea Set', 'Library - Coffee Table')
sit_on('Library - Table Books', 'Library - Coffee Table')
sit_on('Library - Gamepad', 'Library - Coffee Table')
sit_on('Library - Chess Set', 'Library - Chess Table')
sit_on('Library - Reading Vase West', 'Library - Reading Table West')
sit_on('Kitchen - Fruit - Pomegranate', 'Kitchen - Fruit Bowl') or None

R['measured']={'nightstand_top':top_of('Bedroom One - Nightstand L'),
               'coffee_table_top':top_of('Lounge - Coffee Table'),
               'bar_sofa_radius':foot_radius('Bar - Sofa')}
bpy.context.view_layer.update()
with open(ROOT+'recovery_review/props_fix.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('PROPS OK seated',len(R['seated']),'spaced',len(R['spaced']))
