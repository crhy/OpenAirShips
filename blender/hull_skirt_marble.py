"""Issue #24 'Flooring inconsistent' / 'walls don't conform to thrust pipes': the hull's gently sloped
skirt faces rising from each deck floor to the thrust ducts (up to ~30 cm) render as white wedges.
Give them the deck marble with the same world-planar 1 tile/m UVs as the floors. Re-runnable."""
import bpy, bmesh, math
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
ex=bpy.data.objects['Airship - Complete Exterior']; mw=ex.matrix_world; R3=mw.to_3x3()
marble=bpy.data.materials['OP - Polished White Marble']
names=[s.material.name if s.material else '' for s in ex.material_slots]
if marble.name not in names:
    ex.data.materials.append(marble); names.append(marble.name)
mi=names.index(marble.name)
bm=bmesh.new(); bm.from_mesh(ex.data)
uv=bm.loops.layers.uv.active or bm.loops.layers.uv.new('UVMap')
n=0; area=0
for z0 in (-15.3734,-12.209):
    for f in bm.faces:
        c=mw@f.calc_center_median()
        if not (z0-0.005<c.z<z0+0.30): continue
        nz=(R3@f.normal).normalized().z
        if nz<0.7: continue
        if math.hypot(c.x-CX,c.y-CY)>34: continue
        if f.material_index==mi: continue
        f.material_index=mi; n+=1; area+=f.calc_area()
        for l in f.loops:
            w=mw@l.vert.co; l[uv].uv=(w.x,w.y)
bm.to_mesh(ex.data); bm.free(); ex.data.update()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('SKIRT faces',n,'area %.1f m2'%area)
