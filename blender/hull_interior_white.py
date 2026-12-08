"""Hull faces that are visible inside the living decks (duct flanks, fairings) get the
white duct finish instead of the grey exterior neutral - kills the sawtooth where the two
materials met on the ducts. Material assignment only; hull geometry untouched."""
import bpy, math, sys
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import interior_lib as L
CX,CY=0.923723,0.925320
ex=bpy.data.objects['Airship - Complete Exterior']; me=ex.data; mw=ex.matrix_world
names=[s.material.name if s.material else '' for s in ex.material_slots]
grey=[i for i,n in enumerate(names) if n.startswith('Exterior - Original Neutral Finish')]
white=names.index('Structure - Duct White')
BANDS=[(-15.41,-12.32),(-12.23,-8.40)]
n=0
for p in me.polygons:
    if p.material_index not in grey: continue
    c=mw@p.center; r=math.hypot(c.x-CX,c.y-CY)
    if r<8.3: continue                                   # never touch the central intake column
    for z0,z1 in BANDS:
        if z0<=c.z<=z1 and r<L.glass_radius(c.z)-0.15:
            p.material_index=white; n+=1; break
me.update()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('HULLWHITE',n,'faces; grey slots',[names[i] for i in grey])
