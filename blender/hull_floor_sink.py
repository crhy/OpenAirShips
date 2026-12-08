"""Issue #24 'Flooring inconsistent': original hull floor plating (duct feet / skirts) sits 2-9 cm ABOVE
the marble deck floors in places and shows as white wedges. Sink every upward-facing hull face in that
band to 2 cm below the deck floor so the marble covers it. Re-runnable."""
import bpy, bmesh, math
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
ex=bpy.data.objects['Airship - Complete Exterior']; mw=ex.matrix_world; inv=mw.inverted(); R3=mw.to_3x3()
bm=bmesh.new(); bm.from_mesh(ex.data)
moved=set(); faces=0
for z0 in (-15.3734,-12.209):
    for f in bm.faces:
        c=mw@f.calc_center_median()
        if not (z0+0.003<c.z<z0+0.095): continue
        if (R3@f.normal).normalized().z<0.7: continue
        if math.hypot(c.x-CX,c.y-CY)>34: continue
        faces+=1
        for v in f.verts:
            w=mw@v.co
            if z0-0.001<w.z<z0+0.1 and v.index not in moved:
                w.z=z0-0.02; v.co=inv@w; moved.add(v.index)
bm.to_mesh(ex.data); bm.free(); ex.data.update()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('SINK faces',faces,'verts',len(moved))
