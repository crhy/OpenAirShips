import bpy, bmesh, math, json, os, time
ROOT = '/media/rhy/data/OpenAirShipsBlender/'
LOG = ROOT + 'recovery_review/structural_cleanup.json'
R = {'stages': []}
t0 = time.time()

def stage(name, **kw):
    kw['stage'] = name
    kw['t'] = round(time.time() - t0, 1)
    R['stages'].append(kw)
    with open(ROOT + 'recovery_review/_cleanup_progress.json', 'w') as f:
        json.dump(R, f, indent=1)

# ---------------------------------------------------------------- 1. checkpoint
ckpt = ROOT + 'AirShip - Pre-Structural-Cleanup.blend'
bpy.ops.wm.save_as_mainfile(filepath=ckpt, copy=True)
stage('checkpoint', path=ckpt, bytes=os.path.getsize(ckpt))

hull = bpy.data.objects['Airship - Complete Exterior']

# --------------------------------------------- 2. retire PieSlice224 (archived)
ps = bpy.data.objects.get('PieSlice224-Full Airship')
if ps:
    me = ps.data
    bpy.data.objects.remove(ps, do_unlink=True)
    if me.users == 0:
        bpy.data.meshes.remove(me)
    stage('removed_pieslice', ok=True)
else:
    stage('removed_pieslice', ok=False, note='not present')

purged = bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True,
                                        do_recursive=True)
stage('purge', result=str(purged))

# ------------------------------------------------------- 3. hull mesh cleanup
me = hull.data
before = {'verts': len(me.vertices), 'edges': len(me.edges), 'faces': len(me.polygons)}

bm = bmesh.new()
bm.from_mesh(me)
scale = max(abs(v) for v in hull.scale)
tol = 0.001 / scale

bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=tol)
stage('remove_doubles', tol_local=round(tol, 6), verts_now=len(bm.verts))

bmesh.ops.dissolve_degenerate(bm, dist=tol * 0.5, edges=bm.edges)
stage('dissolve_degenerate', faces_now=len(bm.faces))

loose_v = [v for v in bm.verts if not v.link_edges]
loose_e = [e for e in bm.edges if not e.link_faces]
if loose_v:
    bmesh.ops.delete(bm, geom=loose_v, context='VERTS')
if loose_e:
    bmesh.ops.delete(bm, geom=loose_e, context='EDGES')
stage('delete_loose', verts=len(loose_v), edges=len(loose_e))

bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
stage('recalc_normals', faces=len(bm.faces))

bm.to_mesh(me)
bm.free()
me.update()

after = {'verts': len(me.vertices), 'edges': len(me.edges), 'faces': len(me.polygons)}
R['hull_before'] = before
R['hull_after'] = after
stage('written_back', before=before, after=after)

# ------------------------------------------- 4. bake angle-based smooth shading
for ob in bpy.context.selected_objects:
    ob.select_set(False)
hull.select_set(True)
bpy.context.view_layer.objects.active = hull
try:
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(30.0))
    R['shading'] = 'shade_smooth_by_angle 30deg'
except Exception as exc:                      # fall back to manual sharp edges
    for p in me.polygons:
        p.use_smooth = True
    bm = bmesh.new(); bm.from_mesh(me)
    n = 0
    for e in bm.edges:
        if len(e.link_faces) == 2 and \
           e.link_faces[0].normal.angle(e.link_faces[1].normal) > math.radians(30.0):
            e.smooth = False; n += 1
    bm.to_mesh(me); bm.free(); me.update()
    R['shading'] = 'manual sharp edges (%d) after %s' % (n, exc)
R['smooth_faces_now'] = sum(1 for p in me.polygons if p.use_smooth)
R['sharp_edges_now'] = sum(1 for e in me.edges if e.use_edge_sharp)
stage('shading', mode=R['shading'], smooth_faces=R['smooth_faces_now'],
      sharp_edges=R['sharp_edges_now'])

with open(LOG, 'w') as f:
    json.dump(R, f, indent=1)
print('CLEANUP OK')
