import bpy, os
ROOT = '/media/rhy/data/OpenAirShipsBlender/'
dst = ROOT + 'archive/PieSlice224-Full-Airship.blend'
os.makedirs(os.path.dirname(dst), exist_ok=True)
o = bpy.data.objects['PieSlice224-Full Airship']
data = {o, o.data}
if o.modifiers and o.modifiers[0].type == 'NODES' and o.modifiers[0].node_group:
    data.add(o.modifiers[0].node_group)
bpy.data.libraries.write(dst, data, fake_user=True, compress=True)
with open(ROOT + 'recovery_review/pieslice_export.txt', 'w') as f:
    f.write('wrote %s  bytes=%d\n' % (dst, os.path.getsize(dst)))
print('EXPORT OK')
