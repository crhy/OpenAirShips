"""Turn the fridge around, move the back bar off the window, and finish the
upstairs floors in marble."""
import bpy, bmesh, math, json, sys
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
import openplan_lib as O
CX,CY=0.923723,0.925320
Z=O.FIN
R={}

# ---- 1. fridge: rotate its faces 180 deg about its own axis ----------------
kit=bpy.data.objects.get('Kitchen')
FR=L.P(150.8, 27.3, Z)
pivot=Vector((FR[0],FR[1],0.0))
if kit:
    bm=bmesh.new(); bm.from_mesh(kit.data); bm.verts.ensure_lookup_table()
    mw=kit.matrix_world; mi=mw.inverted()
    sel=set()
    for f in bm.faces:
        c=mw@f.calc_center_median()
        if Vector((c.x-FR[0], c.y-FR[1], 0)).length < 0.95 and Z-0.05 < c.z < Z+2.05:
            sel.update(f.verts)
    rot=Matrix.Rotation(math.pi,4,'Z')
    for v in sel:
        w=mw@v.co
        w=rot@(w-pivot)+pivot
        v.co=mi@w
    bm.to_mesh(kit.data); bm.free(); kit.data.update()
    R['fridge_verts_rotated']=len(sel)

# ---- 2. back bar inboard so it stops blocking the glass --------------------
bb=bpy.data.objects.get('Bar - Back Bar Shelving')
moved=[]
def shift_r(obj, dr):
    p=obj.matrix_world.translation
    r=math.hypot(p.x-CX,p.y-CY); a=math.atan2(p.y-CY,p.x-CX)
    obj.location=(CX+(r+dr)*math.cos(a), CY+(r+dr)*math.sin(a), obj.location.z)
if bb:
    bm=bmesh.new(); bm.from_mesh(bb.data)
    mw=bb.matrix_world; mi=mw.inverted()
    for v in bm.verts:
        w=mw@v.co
        r=math.hypot(w.x-CX,w.y-CY); a=math.atan2(w.y-CY,w.x-CX)
        nr=r-3.55
        v.co=mi@Vector((CX+nr*math.cos(a), CY+nr*math.sin(a), w.z))
    bm.to_mesh(bb.data); bm.free(); bb.data.update()
    R['back_bar_moved_inboard_m']=3.55
for o in bpy.data.objects:
    if o.name.startswith('Bar - Back Bottles'):
        shift_r(o, -3.55); moved.append(o.name)
R['back_bottles_moved']=len(moved)

# ---- 3. upstairs floors in marble -----------------------------------------
marble=bpy.data.materials.get('OP - White Marble Tile')
swapped=[]
if marble:
    for name in ('Master Suite','Dressing and Vanity','Arrival','Bar Lounge','Dining',
                 'Media Lounge','Quiet Lounge','Kitchen'):
        o=bpy.data.objects.get(name)
        if not o or not o.data.materials: continue
        idx={i for i,m in enumerate(o.data.materials)
             if m and ('Honey Oak' in m.name or 'Bleached Oak' in m.name)}
        if not idx: continue
        if marble.name not in [m.name for m in o.data.materials]:
            o.data.materials.append(marble)
        mi=[i for i,m in enumerate(o.data.materials) if m and m.name==marble.name][0]
        n=0
        for p in o.data.polygons:
            if p.material_index in idx:
                c=o.matrix_world@p.center
                nz=(o.matrix_world.to_3x3()@p.normal).normalized().z
                if nz>0.85 and Z-0.05 < c.z < Z+0.45:
                    p.material_index=mi; n+=1
        if n: swapped.append({'obj':name,'faces':n})
        o.data.update()
R['marble_faces']=swapped
with open(ROOT+'recovery_review/fridge_bar_floor.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('FIX OK', R.get('fridge_verts_rotated'), R.get('back_bottles_moved'), len(swapped))
