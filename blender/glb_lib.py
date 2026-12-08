"""Import helpers for downloaded .glb assets."""
import bpy
from mathutils import Vector, Matrix
def hier(o):
    st=[o]; out=[]
    while st: c=st.pop(); st.extend(c.children); out.append(c)
    return out
def import_parts(path, keep, name, col, credit=''):
    """Import a glb, keep only top-level nodes whose name is in `keep` (all if None) with their
    subtrees, re-root under a new empty `name` with the kept geometry's base-centre at the origin."""
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new=[o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    kept=set()
    if keep is None: kept=set(new)
    else:
        for o in new:
            if o.name in keep or any(o.name.startswith(k) for k in keep): kept.update(hier(o))
    for o in new:
        if o not in kept: bpy.data.objects.remove(o, do_unlink=True)
    kept=[o for o in kept if o.name in bpy.data.objects]
    meshes=[o for o in kept if o.type=='MESH']
    P=[o.matrix_world@v.co for o in meshes for v in o.data.vertices]
    lo=Vector([min(p[i] for p in P) for i in range(3)]); hi=Vector([max(p[i] for p in P) for i in range(3)])
    root=bpy.data.objects.new(name,None); col.objects.link(root); root['credit']=credit
    for o in kept:
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o)
    base=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z))
    for o in meshes:
        mw=o.matrix_world.copy(); o.parent=None; o.matrix_world=Matrix.Translation(-base)@mw
        o.parent=root; o.matrix_parent_inverse=Matrix.Identity(4)
        o.name=name+' | '+o.name
    for o in kept:
        if o.type!='MESH' and o.name in bpy.data.objects: bpy.data.objects.remove(o, do_unlink=True)
    return root, hi-lo
def remove_tree(name):
    o=bpy.data.objects.get(name)
    if o is None: return
    for c in hier(o)[::-1]: bpy.data.objects.remove(c, do_unlink=True)
