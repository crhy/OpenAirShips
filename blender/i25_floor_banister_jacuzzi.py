"""Issue #25 batch 1.
 (a) 'The old banisters were better' + weight: restore the spiral stairs' stainless baluster rails from
     the pre-glass backup (cross-rails already removed there) and delete the glass balustrades.
 (b) 'Flooring goes up the thrust pipes / window sills ... The floor should be only on the floor ...
     contiguous with no white gaps': hull faces that were re-materialed to marble but are NOT flat
     floor (duct skirts, sills) get their original material back; the hull's own FLAT floor plating on
     both decks (2 cm under the marble floors) becomes marble with the same 1 tile/m planar UVs, so the
     floor reads contiguous wherever the marble floor pieces stop short (the white sawtooth edges).
 (c) 'Jacuzzi still has flooring texture on it': jacuzzi surround gets its own teak-slat finish.
"""
import bpy, bmesh, math
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320; LD=-15.3734; MF=-12.209
R={}
# ---- (a) banisters ----------------------------------------------------------------------------
names=['Central Staircase - Curved Segment A','Central Staircase - Curved Segment B','Central Staircase - Main Spiral']
with bpy.data.libraries.load(ROOT+'AirShip - Structural Complete.pre_stairglass.blend') as (src,dst):
    dst.meshes=[bpy.data.objects[n].data.name for n in names]
for n,me in zip(names,dst.meshes):
    old=bpy.data.objects[n].data
    for o in [o for o in bpy.data.objects if o.data==old]:
        o.data=me
    me.name=old.name+' (restored)'
for o in [o for o in bpy.data.objects if o.name.endswith('Glass Balustrade') and o.name.startswith('Central Staircase ')]:
    bpy.data.objects.remove(o,do_unlink=True)
R['banisters']='restored'
# ---- (b) floors -------------------------------------------------------------------------------
ex=bpy.data.objects['Airship - Complete Exterior']; mw=ex.matrix_world; R3=mw.to_3x3()
marble=bpy.data.materials['OP - Polished White Marble']
names_now=[s.material.name if s.material else '' for s in ex.material_slots]
mi=names_now.index(marble.name)
# original per-face material names from the backup taken before the skirt pass
with bpy.data.libraries.load(ROOT+'AirShip - Structural Complete.pre_ring.blend') as (src,dst):
    dst.meshes=[ex.data.name]
old_me=dst.meshes[0]
old_names=[m.name.rsplit('.',1)[0] if m and m.name not in bpy.data.materials else (m.name if m else '') for m in old_me.materials]
bm=bmesh.new(); bm.from_mesh(ex.data)
uv=bm.loops.layers.uv.active
reverted=0; floored=0
same_topo=len(old_me.polygons)==len(bm.faces)
bm.faces.ensure_lookup_table()
for f in bm.faces:
    c=mw@f.calc_center_median(); nz=(R3@f.normal).normalized().z
    rr=math.hypot(c.x-CX,c.y-CY)
    flat_floor=nz>0.985 and rr<34 and any(z0-0.05<c.z<z0+0.005 for z0 in (LD,MF))
    if flat_floor:
        if f.material_index!=mi: f.material_index=mi
        for l in f.loops:
            w=mw@l.vert.co; l[uv].uv=(w.x,w.y)
        floored+=1
    elif f.material_index==mi and same_topo:
        on=old_names[old_me.polygons[f.index].material_index] if old_me.polygons[f.index].material_index<len(old_names) else ''
        if on and on in names_now and on!=marble.name:
            f.material_index=names_now.index(on); reverted+=1
        elif on!=marble.name:
            f.material_index=names_now.index('Structure - Duct White'); reverted+=1
bm.to_mesh(ex.data); bm.free(); ex.data.update()
bpy.data.meshes.remove(old_me)
R['floor']={'same_topology':same_topo,'skirt/sill faces reverted':reverted,'flat floor plating -> marble':floored}
# ---- (c) jacuzzi ------------------------------------------------------------------------------
import sys
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import interior_lib as L
teak=L.tex_mat('Bath - Jacuzzi Teak Surround','wood_table_001',scale=1.0) if hasattr(L,'tex_mat') else None
for label in ('Forward','Aft'):
    o=bpy.data.objects['Lower Deck - Bathroom %s Fittings'%label]; mwo=o.matrix_world
    mats=[s.material.name if s.material else '' for s in o.material_slots]
    liner=[i for i,m in enumerate(mats) if 'Jacuzzi Liner' in m]
    if not liner or not teak: continue
    if teak.name not in mats: o.data.materials.append(teak); mats.append(teak.name)
    ti=mats.index(teak.name)
    LV=[mwo@o.data.vertices[v].co for p in o.data.polygons if p.material_index in liner for v in p.vertices]
    cx=sum(v.x for v in LV)/len(LV); cy=sum(v.y for v in LV)/len(LV)
    rad=max(math.hypot(v.x-cx,v.y-cy) for v in LV)+0.45
    k=0
    for p in o.data.polygons:
        c=mwo@p.center
        if 'Pale Marble' in mats[p.material_index] and math.hypot(c.x-cx,c.y-cy)<rad and c.z>LD+0.02:
            p.material_index=ti; k+=1
    R['jacuzzi '+label]=k
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('I25B1',R)
