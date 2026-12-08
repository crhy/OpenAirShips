import bpy, sys
def inspect(tag, targets, gardens=False):
    import os
    vl=bpy.context.view_layer; ex={lc.name:lc.exclude for lc in vl.layer_collection.children}
    old=[o.name for o in bpy.data.objects]; cam0=bpy.context.scene.camera
    if gardens: os.environ['INSPECT_GARDENS']='1'
    else: os.environ.pop('INSPECT_GARDENS',None)
    sys.argv=['blender','--',tag]+list(targets)
    try: exec(compile(open('/media/rhy/data/OpenAirShipsBlender/render_inspect.py').read(),'render_inspect','exec'),{'__name__':'ri'})
    finally:
        for lc in vl.layer_collection.children:
            if lc.name in ex: lc.exclude=ex[lc.name]
        for o in list(bpy.data.objects):
            if o.name not in old: bpy.data.objects.remove(o)
        bpy.context.scene.camera=cam0
