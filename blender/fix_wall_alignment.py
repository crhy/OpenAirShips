"""Push every wall-standing piece back against the wall, and mirror the pairs
that are meant to be symmetric about their bay centreline."""
import bpy, math, json, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
CX,CY=0.923723,0.925320
WALL_FACE=13.63
TARGET=13.70                      # back of furniture sits 70 mm off the wall face
R={'snapped':[], 'mirrored':[]}

ROOMS={'Bathroom Forward':22.5,'Bedroom One':67.5,'Lounge':112.5,'Kitchen':157.5,
       'Bathroom Aft':202.5,'Bedroom Two':247.5,'Library and Media':292.5,
       'Laundry and Utility':337.5}

def pts_of(o):
    pts=[]; st=[o]+list(o.children); seen=set()
    while st:
        c=st.pop()
        if c.name in seen: continue
        seen.add(c.name); st.extend(c.children)
        if c.type=='MESH' and c.data.vertices:
            pts.extend(c.matrix_world@v.co for v in c.data.vertices)
    return pts

for room,C in ROOMS.items():
    col=bpy.data.collections.get(room)
    if not col: continue
    roots=[]
    def g(c):
        for o in c.objects:
            if o.parent: continue
            if o.get('polyhaven_asset'): roots.append(o)
        for ch in c.children: g(ch)
    g(col)
    for o in roots:
        pts=pts_of(o)
        if not pts: continue
        rmin=min(math.hypot(p.x-CX,p.y-CY) for p in pts)
        if rmin>15.2 or rmin<WALL_FACE-0.05: continue      # not a wall piece
        delta=TARGET-rmin
        if abs(delta)<0.012: continue
        loc=o.matrix_world.translation
        a=math.atan2(loc.y-CY, loc.x-CX)
        r=math.hypot(loc.x-CX, loc.y-CY)
        o.location=(CX+(r+delta)*math.cos(a), CY+(r+delta)*math.sin(a), o.location.z)
        R['snapped'].append({'obj':o.name,'was_gap':round(rmin-WALL_FACE,3),
                             'moved':round(delta,3)})
bpy.context.view_layer.update()

# mirror the pairs that should be symmetric about the bay centreline
PAIRS=[('Bedroom One - Nightstand L','Bedroom One - Nightstand R',67.5),
       ('Bedroom One - Lamp L','Bedroom One - Lamp R',67.5),
       ('Bedroom Two - Nightstand L','Bedroom Two - Nightstand R',247.5),
       ('Bedroom Two - Lamp L','Bedroom Two - Lamp R',247.5)]
for a_name,b_name,C in PAIRS:
    a=bpy.data.objects.get(a_name); b=bpy.data.objects.get(b_name)
    if not (a and b): continue
    def pol(o):
        p=o.matrix_world.translation
        return math.hypot(p.x-CX,p.y-CY), math.degrees(math.atan2(p.y-CY,p.x-CX))%360
    ra,ba=pol(a); rb,bb=pol(b)
    offa=((ba-C+180)%360)-180; offb=((bb-C+180)%360)-180
    off=(abs(offa)+abs(offb))/2.0
    rr=(ra+rb)/2.0
    for o,sgn in ((a,-1 if offa<0 else 1),(b,-1 if offb<0 else 1)):
        ang=math.radians(C+sgn*off)
        o.location=(CX+rr*math.cos(ang), CY+rr*math.sin(ang), o.location.z)
    R['mirrored'].append({'pair':[a_name,b_name],'offset_deg':round(off,3),'r':round(rr,3)})
bpy.context.view_layer.update()
R['snapped_count']=len(R['snapped'])
with open(ROOT+'recovery_review/wall_align.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('WALL ALIGN OK snapped',len(R['snapped']),'mirrored',len(R['mirrored']))
