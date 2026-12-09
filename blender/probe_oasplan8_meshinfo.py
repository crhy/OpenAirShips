import bpy
NAMES = ['book_hardcover_01_cover62', 'catalogue_hardcover_01_cover60']
placements = {}
for obj in bpy.data.objects:
    if obj.type != 'MESH':
        continue
    for n in NAMES:
        if obj.name == n or obj.name.endswith('| ' + n):
            placements.setdefault(n, []).append(obj)
for n, objs in placements.items():
    ptrs = {}
    for o in objs:
        me = o.data
        sk = me.shape_keys
        ptrs.setdefault(me.as_pointer(), []).append(o.name)
        print(f'{o.name[:60]:60s} mesh={me.name[:40]:40s} verts={len(me.vertices)} shapekeys={"YES:"+sk.name if sk else "no"}')
    print(f'  -> {n}: {len(objs)} placements, {len(ptrs)} unique mesh(es)')