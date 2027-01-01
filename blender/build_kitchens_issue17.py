"""Issue #17 - upstairs and downstairs kitchens, identical.

All white with stainless accents. Counter with sink and hob runs two thirds
across the bay facing the window; no backsplash, no upper cabinetry. A curved
white bar toward the central bore follows the window curve with egress gaps and
round supports every 4 ft. Fridge at the end of the run, facing the bore.
"""
import bpy, bmesh, math, json, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
import openplan_lib as O
CX,CY=0.923723,0.925320
R={'kitchens':[]}
BUILT=[]

white  = L.solid_mat('Kitchen - Solid White', (0.95,0.95,0.94,1), roughness=0.16, coat=0.7)
worktop= L.solid_mat('Kitchen - White Worktop', (0.96,0.96,0.95,1), roughness=0.07, coat=0.9)
steel  = L.solid_mat('Kitchen - Stainless', (0.76,0.77,0.79,1), roughness=0.22, metallic=1.0)
dark   = L.solid_mat('Kitchen - Hob Glass', (0.05,0.05,0.06,1), roughness=0.12, coat=0.8)
led    = L.solid_mat('Kitchen - LED', (0.88,0.93,1.0,1), roughness=0.4,
                     emission=(0.75,0.86,1.0,1), strength=6.0)

def clear(names, col):
    for nm in list(bpy.data.objects.keys()):
        o=bpy.data.objects.get(nm)
        if o is None or o.parent is not None: continue
        if any(k in nm for k in names):
            if o.get('polyhaven_asset'): L.remove_hierarchy(nm)
            else: bpy.data.objects.remove(o, do_unlink=True)

def mesh_health(objs):
    """Per-object B-rep-style health: verts/faces, non-manifold edges, zero-area faces, loose verts."""
    rep={}
    for o in objs:
        bm=bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
        nm_e=sum(1 for e in bm.edges if not e.is_manifold)
        za=sum(1 for f in bm.faces if f.calc_area()<1e-9)
        loose=sum(1 for v in bm.verts if not v.link_faces)
        rep[o.name]={'verts':len(bm.verts),'faces':len(bm.faces),
                     'nonmanifold_edges':nm_e,'zero_area_faces':za,'loose_verts':loose}
        bm.free()
    return rep

def kitchen(tag, col, C, Z, r_window, half_bay):
    """r_window = radius of the glass; half_bay = usable half arc."""
    RUN_R  = r_window - 1.45            # counter run sits just off the glass
    BAR_R  = r_window - 5.60            # bar toward the central bore
    span   = half_bay * 2.0 * (2.0/3.0) # two thirds across the bay
    a0, a1 = C - span/2.0, C + span/2.0
    m=L.Mesh('%s - Counter Run'%tag)
    # cabinetry below, continuous except at the appliance bays
    APPL=[(C-7.0,C-4.6),(C-1.2,C+1.2),(C+4.6,C+7.0)]   # dishwasher, sink, wine fridge
    seg=[a0]
    for s,e in APPL: seg += [s,e]
    seg.append(a1)
    for i in range(0,len(seg)-1,2):
        if seg[i+1]-seg[i] > 0.3:
            m.sector(seg[i], seg[i+1], RUN_R-0.35, RUN_R+0.35, Z+0.06, Z+0.90, white, step_deg=0.5)
    m.sector(a0, a1, RUN_R-0.38, RUN_R+0.38, Z, Z+0.06, white, step_deg=0.5)          # plinth
    m.sector(a0, a1, RUN_R-0.40, RUN_R+0.40, Z+0.90, Z+0.96, worktop, step_deg=0.5)   # worktop
    m.sector(a0, a1, RUN_R-0.42, RUN_R-0.38, Z+0.02, Z+0.05, led, step_deg=0.5)       # toe glow
    # appliances, stainless
    m.sector(C-7.0, C-4.6, RUN_R-0.34, RUN_R+0.30, Z+0.08, Z+0.88, steel, step_deg=0.5)   # dishwasher
    m.sector(C+4.6, C+7.0, RUN_R-0.34, RUN_R+0.30, Z+0.08, Z+0.88, steel, step_deg=0.5)   # wine fridge
    sp=L.P(C, RUN_R, Z)
    m.box((0.86,0.52,0.04),(sp[0],sp[1],Z+0.94), steel, yaw=math.radians(C))            # sink
    m.cylinder(0.022,0.32,(sp[0],sp[1]+0.0,Z+1.12), steel, segments=14)
    hp=L.P(C-10.5, RUN_R, Z)
    m.box((0.82,0.54,0.02),(hp[0],hp[1],Z+0.97), dark, yaw=math.radians(C-10.5))        # hob
    # fridge at the end of the run, facing the central bore
    fa=a0-1.9
    m.sector(fa-1.9, fa+1.9, RUN_R-0.40, RUN_R+0.40, Z, Z+2.05, steel, step_deg=0.5)
    fp=L.P(fa, RUN_R-0.42, Z)
    m.box((0.04,0.05,1.20),(fp[0],fp[1],Z+1.20), steel, yaw=math.radians(fa))
    BUILT.append(m.build(col, uv_scale=1.0, smooth_angle=35))

    # ---- the bar: follows the window curve, gaps for egress, round supports
    m=L.Mesh('%s - Bar'%tag)
    GAPS=[(C-4.2,C-1.8),(C+1.8,C+4.2)]
    segs=[a0-2.0]
    for s,e in GAPS: segs += [s,e]
    segs.append(a1+2.0)
    supports=[]
    for i in range(0,len(segs)-1,2):
        s0,s1=segs[i],segs[i+1]
        if s1-s0 < 0.3: continue
        m.sector(s0, s1, BAR_R-0.34, BAR_R+0.34, Z+1.00, Z+1.08, worktop, step_deg=0.5)
        m.sector(s0, s1, BAR_R-0.36, BAR_R-0.30, Z+0.94, Z+0.99, led, step_deg=0.5)
        arc_len=math.radians(s1-s0)*BAR_R
        n=max(2,int(arc_len/1.22)+1)
        for k in range(n):
            a=s0+(s1-s0)*k/max(1,n-1)
            supports.append(a)
            p=L.P(a, BAR_R, Z)
            m.cylinder(0.055, 1.00, (p[0],p[1], Z+0.50), white, segments=20)
    BUILT.append(m.build(col, uv_scale=1.0, smooth_angle=35))
    R['kitchens'].append({'tag':tag,'bay':C,'run_r':round(RUN_R,2),'bar_r':round(BAR_R,2),
                          'arc':[round(a0,1),round(a1,1)],'supports':len(supports)})

# ---------------- downstairs kitchen (lower deck, bay 157.5) ----------------
FIN=-15.3934+0.020
col=bpy.data.collections.get('Kitchen')
lower=None
for c in bpy.data.collections:
    if c.name=='Kitchen': lower=c; break
if lower:
    clear(('Kitchen - Island','Kitchen - Stool','Kitchen - Shelves','Kitchen - Herbs',
           'Kitchen - Tea','Kitchen - Dining','Kitchen - Chair','Kitchen - Croissant',
           'Kitchen - Fruit Bowl','Kitchen - Lemons'), lower)
    # drop the old built joinery
    for nm in ('Lower Deck - Kitchen Joinery','Lower Deck - Kitchen Dining Table'):
        o=bpy.data.objects.get(nm)
        if o: bpy.data.objects.remove(o, do_unlink=True)
    kitchen('Lower Kitchen', lower, 157.5, FIN, 26.08, 16.0)

# ---------------- upstairs kitchen (main floor, bay 157.5) ------------------
Z=O.FIN
up=None
for c in bpy.data.collections:
    if c.name.endswith('04 - Kitchen') or c.name=='04 - Kitchen': up=c; break
if up is None:
    for c in bpy.data.collections:
        if c.name.endswith('Kitchen') and c is not lower: up=c; break
if up:
    clear(('Kitchen - Island Stool','Kitchen - Breakfast','Kitchen - Dresser',
            'Kitchen - Croissants','Kitchen - Dishwasher','Kitchen - Herb',
            'Kitchen - Fruit','Kitchen - Fruit Bowl'), up)
    zm=bpy.data.objects.get('Kitchen')
    if zm and zm.type=='MESH':
        bm=bmesh.new(); bm.from_mesh(zm.data); bm.faces.ensure_lookup_table()
        mw=zm.matrix_world
        doomed=[f for f in bm.faces if Z-0.05 < (mw@f.calc_center_median()).z < Z+2.20]
        if doomed:
            bmesh.ops.delete(bm, geom=doomed, context='FACES')
            bm.to_mesh(zm.data); zm.data.update()
        bm.free()
    kitchen('Upper Kitchen', up, 157.5, Z, 29.30, 16.0)

bpy.context.view_layer.update()
R['health'] = mesh_health(BUILT)
with open(ROOT+'recovery_review/kitchens_xa17.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - xa17 kitchens.blend')
print('KITCHENS XA17 OK', R['kitchens'])
print('HEALTH XA17', R['health'])
