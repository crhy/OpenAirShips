"""Measure how well each room's contents sit on their intended lines:
centred on the bay bearing, and set back a consistent distance from the wall."""
import bpy, math, json, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
CX,CY=0.923723,0.925320
R_WALL=13.63
OUT={}

def polar_extent(o):
    pts=[]
    st=[o]+list(o.children)
    seen=set()
    while st:
        c=st.pop()
        if c.name in seen: continue
        seen.add(c.name); st.extend(c.children)
        if c.type=='MESH' and c.data.vertices:
            pts.extend(c.matrix_world@v.co for v in c.data.vertices)
    if not pts: return None
    rs=[math.hypot(p.x-CX,p.y-CY) for p in pts]
    bs=[math.degrees(math.atan2(p.y-CY,p.x-CX))%360 for p in pts]
    ref=bs[0]
    unw=[ref+math.degrees(math.atan2(math.sin(math.radians(b-ref)),math.cos(math.radians(b-ref)))) for b in bs]
    return {'r_min':min(rs),'r_max':max(rs),
            'b_min':min(unw)%360,'b_max':max(unw)%360,
            'b_mid':((min(unw)+max(unw))/2)%360,
            'z_min':min(p.z for p in pts),'z_max':max(p.z for p in pts)}

ROOMS={'Bathroom Forward':22.5,'Bedroom One':67.5,'Lounge':112.5,'Kitchen':157.5,
       'Bathroom Aft':202.5,'Bedroom Two':247.5,'Library and Media':292.5,
       'Laundry and Utility':337.5}
rep={}
for room,C in ROOMS.items():
    col=bpy.data.collections.get(room)
    if not col: continue
    items=[]
    def g(c):
        for o in c.objects:
            if o.type in ('MESH','EMPTY') and (o.children or (o.type=='MESH' and o.data.vertices)):
                if o.parent: continue
                e=polar_extent(o)
                if e: items.append((o.name,e))
        for ch in c.children: g(ch)
    g(col)
    wall=[]; centred=[]
    for name,e in items:
        off=((e['b_mid']-C+180)%360)-180
        if e['r_min']<15.2:                     # sits against the inner wall
            wall.append({'obj':name,'setback':round(e['r_min']-R_WALL,3),
                         'offset_deg':round(off,2)})
        if abs(off)<1.2:
            centred.append({'obj':name,'offset_deg':round(off,2)})
    setbacks=[w['setback'] for w in wall]
    rep[room]={'items':len(items),
               'wall_items':sorted(wall,key=lambda d:d['setback'])[:10],
               'setback_spread':round(max(setbacks)-min(setbacks),3) if setbacks else None,
               'on_centreline':centred[:8]}
OUT['rooms']=rep

# main floor: is each zone centred on its bay bearing?
MAIN={'Master Suite':22.5,'Dressing and Vanity':67.5,'Arrival':112.5,'Kitchen':157.5,
      'Dining':202.5,'Bar Lounge':247.5,'Media Lounge':292.5,'Quiet Lounge':337.5}
mf={}
for name,C in MAIN.items():
    o=bpy.data.objects.get(name)
    if not o: continue
    e=polar_extent(o)
    if not e: continue
    off=((e['b_mid']-C+180)%360)-180
    mf[name]={'centre_offset_deg':round(off,2),
              'arc':[round(e['b_min'],1),round(e['b_max'],1)],
              'r':[round(e['r_min'],2),round(e['r_max'],2)]}
OUT['main_floor_zones']=mf
with open(ROOT+'recovery_review/alignment.json','w') as f: json.dump(OUT,f,indent=1)
print('ALIGNMENT OK')
