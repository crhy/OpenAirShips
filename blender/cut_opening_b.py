"""Cut the oak deck out of stair opening B, then re-verify both openings with
downward rays - the test that actually catches an occlusion."""
import bpy, bmesh, math, json, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
R={}
deck=bpy.data.objects.get('Main Floor - Bleached Oak Deck')
removed=0
if deck:
    mw=deck.matrix_world
    bm=bmesh.new(); bm.from_mesh(deck.data); bm.faces.ensure_lookup_table()
    doomed=[]
    for f in bm.faces:
        c=mw@f.calc_center_median()
        r=math.hypot(c.x-CX,c.y-CY)
        if not (8.02<r<9.58): continue
        b=math.degrees(math.atan2(c.y-CY,c.x-CX))%360
        # both stair openings, with a little margin beyond the measured arcs
        if (88.5<=b<=122.0) or (268.5<=b<=301.5):
            doomed.append(f)
    removed=len(doomed)
    if doomed:
        bmesh.ops.delete(bm, geom=doomed, context='FACES')
        bm.to_mesh(deck.data); deck.data.update()
    bm.free()
R['deck_faces_removed']=removed
bpy.context.view_layer.update()

dg=bpy.context.evaluated_depsgraph_get(); scn=bpy.context.scene
blocked={}
for tag,b0,b1 in (('A',90.0,120.5),('B',270.0,300.0)):
    hits={}
    for i in range(0,24):
        b=b0+(b1-b0)*i/23.0
        for r in (8.4,8.8,9.2):
            a=math.radians(b)
            o=Vector((CX+r*math.cos(a), CY+r*math.sin(a), -11.60))
            ok,loc,n_,i_,ob,m_=scn.ray_cast(dg,o,Vector((0,0,-1)),distance=1.6)
            if ok:
                hits[ob.name]=hits.get(ob.name,0)+1
    blocked[tag]=hits
R['downward_hits']=blocked
R['clear']= all(all('Staircase' in k for k in v) for v in blocked.values())
with open(ROOT+'recovery_review/opening_b.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('CUT B OK removed',removed,'clear',R['clear'])
