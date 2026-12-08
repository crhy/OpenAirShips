"""Give every stair a solid landing to step onto, at each deck it serves."""
import bpy, math, json, sys
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
CX,CY=0.923723,0.925320
R={'landings':[]}
oak=bpy.data.materials.get('Stair Treads - Polished Warm Oak')
steel=bpy.data.materials.get('Banisters - Satin Polished Stainless Steel')
if oak is None: oak=L.solid_mat('Stair Landing Oak',(0.55,0.38,0.22,1),roughness=0.42)
if steel is None: steel=L.solid_mat('Stair Landing Rail',(0.78,0.79,0.81,1),roughness=0.2,metallic=1.0)

col=None
for c in bpy.data.collections:
    if c.name.endswith('Interior Architecture'): col=c; break
if col is None: col=bpy.context.scene.collection

# arrival bearing, deck top level, name  (measured from the stair geometry)
# offset clear of the flight itself so you step sideways off the top tread
LANDINGS=[(104.5, -12.2289, 'Main Floor A'),
          (284.5, -12.2289, 'Main Floor B'),
          (190.5,  -9.0600, 'Ceiling A'),
          ( 10.5,  -9.0600, 'Ceiling B'),
          (305.0,  18.0490, 'Sun Deck A'),
          (125.0,  18.0490, 'Sun Deck B')]
R_IN, R_OUT, HALF = 8.10, 9.48, 4.2
for deg, z, tag in LANDINGS:
    name='Stair Landing - %s'%tag
    old=bpy.data.objects.get(name)
    if old:
        mn=old.data.name if old.data else None
        bpy.data.objects.remove(old, do_unlink=True)
        if mn:
            mm=bpy.data.meshes.get(mn)
            if mm and mm.users==0: bpy.data.meshes.remove(mm)
    m=L.Mesh(name)
    m.sector(deg-HALF, deg+HALF, R_IN, R_OUT, z-0.12, z, oak, step_deg=0.5)
    # a rail along the open outer edge so the landing reads as usable
    for a in [deg-HALF+i*(2*HALF/8.0) for i in range(9)]:
        p=L.P(a, R_OUT-0.06, z)
        m.cylinder(0.022, 1.02, (p[0],p[1], z+0.51), steel, segments=10)
    p0=L.P(deg-HALF, R_OUT-0.06, z); p1=L.P(deg+HALF, R_OUT-0.06, z)
    m.sector(deg-HALF, deg+HALF, R_OUT-0.09, R_OUT-0.03, z+1.00, z+1.05, steel, step_deg=0.5)
    m.build(col, uv_scale=1.0, smooth_angle=35)
    R['landings'].append({'name':name,'deg':deg,'z':z})
bpy.context.view_layer.update()
with open(ROOT+'recovery_review/landings.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('LANDINGS OK', len(R['landings']))
