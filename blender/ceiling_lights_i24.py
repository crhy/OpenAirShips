"""Issue #24: 'Drop ceiling lights throughout the airship.' Poly Haven modern_ceiling_lamp_01 (CC0)
pendants hung from the ceiling along every bay's centre line on both decks and round the lower hub,
each with a warm point light in the shade. A position is skipped if anything stands within ~1.05 m of
the ceiling under the shade (bookcases, tall plants...). Re-runnable."""
import bpy, math, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320
LOWER_CEIL=-12.334; MAIN_CEIL=-9.20
col=bpy.data.collections.get('05 - Lighting')
for o in [o for o in bpy.data.objects if o.parent is None and o.name.startswith('Ceiling Pendant')]:
    G.remove_tree(o.name)
for o in [o for o in bpy.data.objects if o.name.startswith('Ceiling Pendant') and o.type=='LIGHT']:
    bpy.data.objects.remove(o,do_unlink=True)
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
def P(a,r,z): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
def clear_below(p,ceil,drop=1.05):
    for dx,dy in ((0,0),(0.25,0),(-0.25,0),(0,0.25),(0,-0.25)):
        h,l,n,i,ob,_=sc.ray_cast(dg,Vector((p.x+dx,p.y+dy,ceil-0.02)),Vector((0,0,-1)),distance=4)
        if h and l.z>ceil-drop: return False
    # and nothing right up against the ceiling (lamp canopy)
    h,l,n,i,ob,_=sc.ray_cast(dg,Vector((p.x,p.y,ceil-0.3)),Vector((0,0,1)),distance=0.35)
    return h
spots=[]
for k in range(8):
    bay=22.5+45*k
    for r in (17.2,21.6): spots.append(('L',bay,r,LOWER_CEIL))
    for r in (15.5,20.5,25.0): spots.append(('M',bay,r,MAIN_CEIL))
for k in range(8): spots.append(('L',22.5+45*k,11.9,LOWER_CEIL))       # lower hub ring, in front of each door
placed=0; skipped=[]
for deck,a,r,ceil in spots:
    p=P(a,r,ceil)
    ok=clear_below(p,ceil)
    if not ok:
        # try sliding along the bay centre line
        for dr in (0.8,-0.8,1.6,-1.6):
            q=P(a,r+dr,ceil)
            if clear_below(q,ceil): p=q; ok=True; break
    if not ok: skipped.append((deck,a,r)); continue
    placed+=1
    nm='Ceiling Pendant %02d'%placed
    root=L.place('modern_ceiling_lamp_01',nm,(p.x,p.y,ceil),col=col)
    bpy.context.view_layer.update()
    V=[m.matrix_world@v.co for m in G.hier(root) if m.type=='MESH' for v in m.data.vertices]
    root.location.z+=ceil-max(v.z for v in V)
    ld=bpy.data.lights.new(nm+' - Light','POINT'); ld.energy=45; ld.color=(1.0,0.84,0.66); ld.shadow_soft_size=0.12
    lo=bpy.data.objects.new(nm+' - Light',ld); lo.location=(p.x,p.y,ceil-0.80); col.objects.link(lo)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('PENDANTS placed',placed,'skipped',skipped)
