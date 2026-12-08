import bpy
for o in bpy.data.objects:
    if 'Bench Vice' in o.name or 'Tool Chest' in o.name or 'Extra Hand Drill' in o.name:
        print('VC',o.name,o.type,'parent',o.parent.name if o.parent else None,o.parent_type,'bone',o.parent_bone, 'mods',[m.type for m in o.modifiers])
