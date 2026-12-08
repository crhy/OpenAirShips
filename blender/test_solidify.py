import bpy, bmesh

# Lone triangle sheet, then solidify with a tiny thickness.
bm = bmesh.new()
vs = [bm.verts.new(c) for c in [(0, 0, 0), (1, 0, 0), (1, 1, 0)]]
f = bm.faces.new(vs)
b = sum(1 for e in bm.edges if len(e.link_faces) == 1)
print('sheet before: faces=%d edges=%d boundary=%d' % (len(bm.faces), len(bm.edges), b))
try:
    ret = bmesh.ops.solidify(bm, geom=[f], thickness=0.0001)
    err = None
except Exception as ex:
    err = str(ex)
print('solidify error:', err)
b = sum(1 for e in bm.edges if len(e.link_faces) == 1)
w = sum(1 for e in bm.edges if len(e.link_faces) == 2)
i = sum(1 for e in bm.edges if len(e.link_faces) > 2)
print('after solidify: faces=%d verts=%d (b,w,i)=%s' % (len(bm.faces), len(bm.verts), (b, w, i)))
bm.free()

# Two disconnected lone sheets + solidify both at once.
bm2 = bmesh.new()
a = [bm2.verts.new(c) for c in [(0, 0, 0), (1, 0, 0), (1, 1, 0)]]
d = [bm2.verts.new(c) for c in [(5, 0, 0), (6, 0, 0), (6, 1, 0)]]
fa = bm2.faces.new(a)
fd = bm2.faces.new(d)
bmesh.ops.solidify(bm2, geom=[fa, fd], thickness=0.0001)
b = sum(1 for e in bm2.edges if len(e.link_faces) == 1)
w = sum(1 for e in bm2.edges if len(e.link_faces) == 2)
i = sum(1 for e in bm2.edges if len(e.link_faces) > 2)
print('two sheets solidified: faces=%d (b,w,i)=%s' % (len(bm2.faces), (b, w, i)))
bm2.free()
print('done')