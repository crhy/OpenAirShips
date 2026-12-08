"""Issue #24: 'Jacuzzi textures not consistent.' The jacuzzi surround / liner (and the pale marble in the
bathroom fittings) had mixed, partly degenerate UVs, so panels alternated between tiled stone and flat
colour. World-space box projection at 1 tile/m on every face using those materials. Re-runnable."""
import bpy, bmesh
ROOT='/media/rhy/data/OpenAirShipsBlender/'
KEYS=('Pale Marble','Jacuzzi','Stone','Travertine','Tile')
R={}
for o in bpy.data.objects:
    if o.type!='MESH' or not any(k in o.name for k in ('Bathroom','Jacuzzi','Hot Tub','Spa')): continue
    mats=[s.material.name if s.material else '' for s in o.material_slots]
    target={i for i,m in enumerate(mats) if any(k in m for k in KEYS) and 'Water' not in m}
    if not target: continue
    mw=o.matrix_world; R3=mw.to_3x3()
    bm=bmesh.new(); bm.from_mesh(o.data)
    uv=bm.loops.layers.uv.active or bm.loops.layers.uv.new('UVMap')
    n=0
    for f in bm.faces:
        if f.material_index not in target: continue
        nn=(R3@f.normal); ax=max(range(3),key=lambda i:abs(nn[i]))
        for l in f.loops:
            w=mw@l.vert.co
            l[uv].uv=((w.y,w.z) if ax==0 else (w.x,w.z) if ax==1 else (w.x,w.y))
        n+=1
    bm.to_mesh(o.data); bm.free(); o.data.update()
    R[o.name]=n
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('JACUZZI UV',R)
