"""Issue #24 'Flooring/Ceilings inconsistent - uniform everywhere': every downward-facing ceiling face on
both decks (hull plate, infill, main plaster ceiling, duct strips) -> one 'Ceiling - Gloss White'
(satin gloss, roughness 0.2 so UE doesn't turn it into a mirror). Re-runnable."""
import bpy, bmesh, math
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
cm=bpy.data.materials['Ceiling - Gloss White']
b=[n for n in cm.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]
b.inputs['Roughness'].default_value=0.2
if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value=0.2
BANDS=((-12.36,-12.28),(-9.23,-9.14))
R={}
for o in [bpy.data.objects[n] for n in ('Airship - Complete Exterior','Lower Deck - Ceiling Infill','Main Ceiling - Chalk Plaster') if n in bpy.data.objects]:
    mw=o.matrix_world; R3=mw.to_3x3()
    names=[s.material.name if s.material else '' for s in o.material_slots]
    if cm.name not in names: o.data.materials.append(cm); names.append(cm.name)
    mi=names.index(cm.name)
    bm=bmesh.new(); bm.from_mesh(o.data); k=0
    for f in bm.faces:
        c=mw@f.calc_center_median()
        if not any(lo<c.z<hi for lo,hi in BANDS): continue
        if (R3@f.normal).normalized().z>-0.7: continue
        if math.hypot(c.x-CX,c.y-CY)>34 or math.hypot(c.x-CX,c.y-CY)<8.1: continue
        if f.material_index!=mi: f.material_index=mi; k+=1
    bm.to_mesh(o.data); bm.free(); o.data.update(); R[o.name]=k
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('CEILUNI',R)
