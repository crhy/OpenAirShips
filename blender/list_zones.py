import bpy
TOPS = ['09 - Music Studio', '10 - Work Out Bay', 'Laundry and Utility',
        '06 - Bar Lounge', 'Furnishings', 'Lower Deck']
def walk(c, depth=0):
    print('  '*depth + '[%s] %d objs' % (c.name, len(c.objects)))
    for o in c.objects:
        print('  '*(depth+1) + '- ' + o.name + ('' if o.visible_get() else ' (hidden)'))
    for ch in c.children:
        walk(ch, depth+1)
scn = bpy.context.scene
for vl in bpy.context.scene.view_layers:
    for lc in vl.layer_collection.children:
        if lc.name in TOPS:
            print('='*20, lc.name, '='*20)
            walk(lc)
print('ZONES LISTED')
