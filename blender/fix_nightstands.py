import bpy, math, json, sys
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
CX,CY=0.923723,0.925320
R={'pairs':[]}
def top_of(name):
    o=bpy.data.objects.get(name)
    if not o: return None
    pts=[]; st=[o]+list(o.children); seen=set()
    while st:
        c=st.pop()
        if c.name in seen: continue
        seen.add(c.name); st.extend(c.children)
        if c.type=='MESH' and c.data.vertices: pts.extend(c.matrix_world@v.co for v in c.data.vertices)
    return max(p.z for p in pts) if pts else None
def base_of(name):
    o=bpy.data.objects.get(name)
    if not o: return None
    pts=[]; st=[o]+list(o.children); seen=set()
    while st:
        c=st.pop()
        if c.name in seen: continue
        seen.add(c.name); st.extend(c.children)
        if c.type=='MESH' and c.data.vertices: pts.extend(c.matrix_world@v.co for v in c.data.vertices)
    return min(p.z for p in pts) if pts else None

# the bed sits 6.2 degrees off the bay centreline, so its furniture mirrors about that
for tag, C in (('Bedroom One', 67.5), ('Bedroom Two', 247.5)):
    B = C - 6.2
    for lab, sgn in (('L', -1), ('R', +1)):
        ns = bpy.data.objects.get('%s - Nightstand %s' % (tag, lab))
        if not ns: continue
        ang = B + sgn * 4.6
        ns.location = L.P(ang, 16.6, ns.location.z)
        ns.rotation_euler.z = L.yaw_out(ang)      # front faces into the room
        bpy.context.view_layer.update()
        lamp = bpy.data.objects.get('%s - Lamp %s' % (tag, lab))
        if lamp:
            lamp.location = L.P(ang, 16.6, lamp.location.z)
            bpy.context.view_layer.update()
            t = top_of('%s - Nightstand %s' % (tag, lab)); b = base_of('%s - Lamp %s' % (tag, lab))
            if t is not None and b is not None:
                lamp.location.z += (t + 0.004) - b
        bpy.context.view_layer.update()
        R['pairs'].append({'obj': ns.name, 'bearing': round(ang, 2), 'mirrored_about': round(B, 2)})
bpy.context.view_layer.update()
with open(ROOT+'recovery_review/nightstands.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('NIGHTSTANDS OK', len(R['pairs']))
