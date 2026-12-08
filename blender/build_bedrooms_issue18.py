"""Issue #18 - three bedrooms, all white.

Short headboard only so the occupant faces the window, bed centred radially and
set toward the glass, sleek white couches either side also facing out, a thick
fluffy white carpet, and a standing desk wrapped round the thrust pipe carrying
a laptop, large monitor, keyboard, mouse and mouse pad.
"""
import bpy, bmesh, math, json, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
import openplan_lib as O
CX,CY=0.923723,0.925320
R={'bedrooms':[]}

white = L.solid_mat('Bed - Solid White', (0.95,0.95,0.94,1), roughness=0.20, coat=0.5)
linen = L.solid_mat('Bed - White Linen', (0.96,0.96,0.95,1), roughness=0.78)
fluff = L.solid_mat('Bed - Fluffy White Rug', (0.94,0.94,0.93,1), roughness=0.95, sheen=0.6)
deskw = L.solid_mat('Bed - Desk White', (0.96,0.96,0.95,1), roughness=0.10, coat=0.85)
screen= L.solid_mat('Bed - Screen', (0.04,0.04,0.05,1), roughness=0.18, coat=0.7)
alu   = L.solid_mat('Bed - Aluminium', (0.80,0.81,0.83,1), roughness=0.25, metallic=1.0)

hull=bpy.data.objects['Airship - Complete Exterior']
co=[hull.matrix_world@v.co for v in hull.data.vertices]
bvh=BVHTree.FromPolygons(co,[list(p.vertices) for p in hull.data.polygons])
def face_r(b, z, rmin=10.0, rmax=30.0):
    a=math.radians(b); d=Vector((math.cos(a),math.sin(a),0.0))
    hit=bvh.ray_cast(Vector((CX,CY,z))+d*rmin, d, rmax-rmin)
    return None if hit[0] is None else rmin+hit[3]

def band(mesh, prof, off_far, off_near, z0, z1, mat):
    before=mesh._begin(); rings=[]
    for b, rf in prof:
        a=math.radians(b); ca,sa=math.cos(a),math.sin(a)
        r_o, r_i = rf-off_far, rf-off_near
        rings.append([mesh.bm.verts.new((CX+r*ca, CY+r*sa, z))
                      for r,z in ((r_o,z0),(r_i,z0),(r_i,z1),(r_o,z1))])
    for i in range(len(rings)-1):
        a2,b2=rings[i],rings[i+1]
        for k in range(4):
            j=(k+1)%4
            try: mesh.bm.faces.new((a2[k],b2[k],b2[j],a2[j]))
            except ValueError: pass
    for cap,rev in ((rings[0],True),(rings[-1],False)):
        try: mesh.bm.faces.new(tuple(reversed(cap)) if rev else tuple(cap))
        except ValueError: pass
    return mesh._finish(before, mat)

def sofa(m, deg, r, Z, yaw_extra=0.0):
    p=L.P(deg, r, Z); a=math.radians(deg)+yaw_extra
    m.box((0.92,2.05,0.36),(p[0],p[1],Z+0.20), white, yaw=a, bevel=0.05)
    m.box((0.86,1.95,0.16),(p[0],p[1],Z+0.46), linen, yaw=a, bevel=0.06)
    bx=p[0]-0.40*math.cos(a); by=p[1]-0.40*math.sin(a)
    m.box((0.14,2.05,0.52),(bx,by,Z+0.60), white, yaw=a, bevel=0.05)
    for s in (-1,1):
        ax=p[0]-0.96*math.sin(a)*s; ay=p[1]+0.96*math.cos(a)*s
        m.box((0.90,0.14,0.44),(ax,ay,Z+0.50), white, yaw=a, bevel=0.05)

def bedroom(tag, col, C, Z, r_window, pipe_bearing):
    m=L.Mesh('%s - Bedroom Build'%tag)
    BED_R = r_window - 4.10                       # centred radially, toward the glass
    # thick fluffy carpet under the sleeping and sitting area
    m.sector(C-11.0, C+11.0, BED_R-3.0, BED_R+2.6, Z, Z+0.075, fluff, step_deg=0.5)
    # platform bed, short headboard at the core side so you face the window
    p=L.P(C, BED_R, Z); a=math.radians(C)
    m.box((2.15,2.00,0.30),(p[0],p[1],Z+0.225), white, yaw=a, bevel=0.03)
    m.box((2.02,1.90,0.30),(p[0],p[1],Z+0.52), linen, yaw=a, bevel=0.06)
    hb=L.P(C, BED_R-1.16, Z)
    m.box((0.10,2.00,0.46),(hb[0],hb[1],Z+0.46), white, yaw=a, bevel=0.03)
    for s in (-1,1):
        pl=L.P(C+s*2.6, BED_R-0.62, Z)
        m.box((0.58,0.34,0.13),(pl[0],pl[1],Z+0.74), linen, yaw=a, bevel=0.05)
        ns=L.P(C+s*4.6, BED_R-0.95, Z)
        m.box((0.46,0.46,0.42),(ns[0],ns[1],Z+0.21), white, yaw=a, bevel=0.02)
    # sleek white couches either side, also facing the window
    sofa(m, C-9.0, BED_R+0.4, Z)
    sofa(m, C+9.0, BED_R+0.4, Z)
    m.build(col, uv_scale=1.0, smooth_angle=35)

    # ---- standing desk wrapped round the thrust pipe -----------------------
    prof=[]
    for i in range(0,33):
        b=pipe_bearing-4.0+i*0.25
        rf=face_r(b, Z+1.05)
        if rf and rf<r_window: prof.append((b, rf))
    if len(prof)>3:
        m=L.Mesh('%s - Standing Desk'%tag)
        band(m, prof, 0.05, 0.78, Z+1.02, Z+1.08, deskw)
        band(m, prof, 0.06, 0.74, Z+0.97, Z+1.02, deskw)
        mid=prof[len(prof)//2]
        b,rf=mid; a=math.radians(b)
        def at(off, dz):
            return (CX+(rf-off)*math.cos(a), CY+(rf-off)*math.sin(a), Z+dz)
        mon=at(0.52, 1.08)
        m.box((0.05,1.10,0.60),(mon[0],mon[1],mon[2]+0.34), screen, yaw=a, bevel=0.01)
        m.box((0.10,0.26,0.03),(mon[0],mon[1],mon[2]+0.02), alu, yaw=a)
        lap=at(0.40, 1.08)
        m.box((0.26,0.36,0.015),(lap[0],lap[1],lap[2]+0.01), alu, yaw=a+0.5)
        m.box((0.24,0.34,0.012),(lap[0]-0.10*math.cos(a),lap[1]-0.10*math.sin(a),lap[2]+0.12),
              screen, yaw=a+0.5, pitch=-0.35)
        kb=at(0.30, 1.08)
        m.box((0.14,0.44,0.015),(kb[0],kb[1],kb[2]+0.01), white, yaw=a, bevel=0.004)
        mp=at(0.30, 1.08)
        mx=mp[0]-0.30*math.sin(a); my=mp[1]+0.30*math.cos(a)
        m.box((0.20,0.26,0.004),(mx,my,mp[2]+0.004), screen, yaw=a)
        m.box((0.06,0.10,0.03),(mx,my,mp[2]+0.022), white, yaw=a, bevel=0.012)
        m.build(col, uv_scale=1.0, smooth_angle=35)
    R['bedrooms'].append({'tag':tag,'bay':C,'bed_r':round(BED_R,2),
                          'desk_stations':len(prof),'pipe':pipe_bearing})

def clear(keys):
    for nm in list(bpy.data.objects.keys()):
        o=bpy.data.objects.get(nm)
        if o is None or o.parent is not None: continue
        if any(k in nm for k in keys):
            if o.get('polyhaven_asset'): L.remove_hierarchy(nm)
            else: bpy.data.objects.remove(o, do_unlink=True)

FIN=-15.3934+0.020
for tag, colname, C, pipe in (('Bedroom One','Bedroom One',67.5,89.87),
                              ('Bedroom Two','Bedroom Two',247.5,269.87)):
    col=bpy.data.collections.get(colname)
    if not col: continue
    clear(('%s - '%tag,))
    for nm in ('Lower Deck - %s Joinery'%tag,):
        o=bpy.data.objects.get(nm)
        if o: bpy.data.objects.remove(o, do_unlink=True)
    bedroom(tag, col, C, FIN, 26.08, pipe)

Z=O.FIN
col=None
for c in bpy.data.collections:
    if c.name.endswith('Master Suite'): col=c; break
if col:
    clear(('Suite - ',))
    zm=bpy.data.objects.get('Master Suite')
    if zm and zm.type=='MESH':
        bm=bmesh.new(); bm.from_mesh(zm.data); bm.faces.ensure_lookup_table()
        mw=zm.matrix_world
        doomed=[f for f in bm.faces if Z-0.05 < (mw@f.calc_center_median()).z < Z+2.2]
        if doomed:
            bmesh.ops.delete(bm, geom=doomed, context='FACES')
            bm.to_mesh(zm.data); zm.data.update()
        bm.free()
    bedroom('Master Suite', col, 22.5, Z, 29.30, 44.87)

bpy.context.view_layer.update()
with open(ROOT+'recovery_review/bedrooms.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('BEDROOMS OK', R['bedrooms'])
