import bpy
seen={}
for o in bpy.data.objects:
    if o.type!='MESH': continue
    n=o.name
    if any(k in n for k in ('Sun Deck Tree','Jungle','Gym','Pillow','pillow','Bottle','bottle','Theater')):
        ms=sorted({s.material.name for s in o.material_slots if s.material})
        key=n.split('.')[0][:40]
        if key in seen: continue
        seen[key]=1; print('PM',n,'|',ms[:8])
