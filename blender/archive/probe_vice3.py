import bpy
for o in bpy.data.objects:
    if 'vice' in o.name.lower(): print('VV',o.name,o.type,'parent',o.parent.name if o.parent else None,o.parent_bone,[round(x,2) for x in o.matrix_world.translation])
