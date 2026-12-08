import bpy
n = 0
def walk(lc, depth):
    global n
    objs = [o.name for o in lc.collection.objects]
    if depth <= 3 or objs:
        print('%s%s (%d objs)%s' % ('  ' * depth, lc.name, len(objs),
              (' -> ' + ', '.join(objs[:8]) + (' ...' if len(objs) > 8 else '')) if objs else ''))
    n += 1
    for ch in lc.children:
        walk(ch, depth + 1)
walk(bpy.context.scene.view_layers[0].layer_collection, 0)
print('TREE DONE', n)
