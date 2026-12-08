import bpy, bmesh

# Build a synthetic k>2 edge: three faces sharing edge A-B.
bm = bmesh.new()
A = bm.verts.new((0, 0, 0))
B = bm.verts.new((1, 0, 0))
C = bm.verts.new((0.5, 1, 0))
D = bm.verts.new((0.5, 0, 1))
E = bm.verts.new((0.5, -1, 0))
f1 = bm.faces.new((A, B, C))
f2 = bm.faces.new((A, B, D))
f3 = bm.faces.new((A, B, E))
ab = bm.edges.get((A, B))
print('k>2 built: faces on AB =', len(ab.link_faces), 'total faces =', len(bm.faces))

# census
b = sum(1 for e in bm.edges if len(e.link_faces) == 1)
w = sum(1 for e in bm.edges if len(e.link_faces) == 2)
i = sum(1 for e in bm.edges if len(e.link_faces) > 2)
print('before (b,w,i):', b, w, i)

# try split_edges on the interior edge
interior = [e for e in bm.edges if len(e.link_faces) > 2]
err = None
try:
    ret = bmesh.ops.split_edges(bm, edges=interior)
except Exception as ex:
    err = str(ex)
print('split_edges error:', err)
b = sum(1 for e in bm.edges if len(e.link_faces) == 1)
w = sum(1 for e in bm.edges if len(e.link_faces) == 2)
i = sum(1 for e in bm.edges if len(e.link_faces) > 2)
print('after split (b,w,i):', b, w, i, 'faces:', len(bm.faces), 'verts:', len(bm.verts))
bm.free()

# T2: can we build k>2 at all via faces.new with distinct loops? (already shown yes above)
# T3: dedup of faces sharing an edge - does removing one face fix k>2?
bm2 = bmesh.new()
A2 = bm2.verts.new((0, 0, 0))
B2 = bm2.verts.new((1, 0, 0))
C2 = bm2.verts.new((0.5, 1, 0))
D2 = bm2.verts.new((0.5, 0, 1))
bm2.faces.new((A2, B2, C2))
bm2.faces.new((A2, B2, D2))
ab2 = bm2.edges.get((A2, B2))
print('T3 k on AB:', len(ab2.link_faces))
# remove one of the two faces -> AB becomes boundary (1 face)
faces = list(bm2.faces)
bmesh.ops.delete(bm2, geom=[faces[1]], context='FACES_ONLY')
b = sum(1 for e in bm2.edges if len(e.link_faces) == 1)
w = sum(1 for e in bm2.edges if len(e.link_faces) == 2)
i = sum(1 for e in bm2.edges if len(e.link_faces) > 2)
print('T3 after deleting one face (b,w,i):', b, w, i)
bm2.free()
print('done')