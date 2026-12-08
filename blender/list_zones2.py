import bpy
WANT = ['09 - Music Studio', '10 - Work Out Bay', 'Laundry and Utility',
        '06 - Bar Lounge', '01 - Master Suite', '03 - Arrival']

def walk(lc, depth):
    star = '===' if lc.name in WANT else None
    if star and depth <= 2:
        print('\n[%s]' % lc.name)
        for o in lc.objects:
            print('   - ' + o.name + ('' if o.visible_get() else ' (hidden)'))
    for ch in lc.children:
        walk(ch, depth + 1)

walk(bpy.context.scene.view_layers[0].layer_collection, 0)
print('ZONES LISTED')
