import bpy, json, sys
ROOT='/media/rhy/data/OpenAirShipsBlender/'
R={'reverted':[]}
rep=json.load(open(ROOT+'recovery_review/gravity.json'))
STRUCTURAL=('Core Segment','Propulsion Duct','Thruster')
ZONES={'Master Suite','Dressing and Vanity','Arrival','Kitchen','Dining',
       'Bar Lounge','Media Lounge','Quiet Lounge'}
for item in rep['dropped']:
    nm=item['obj']
    o=bpy.data.objects.get(nm)
    if o is None: continue
    if any(k in nm for k in STRUCTURAL) or nm in ZONES:
        o.location.z += (item['gap']-0.003)     # undo the drop exactly
        R['reverted'].append({'obj':nm,'restored_by':round(item['gap']-0.003,4)})
bpy.context.view_layer.update()
R['count']=len(R['reverted'])
with open(ROOT+'recovery_review/revert_drop.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('REVERT OK', R['count'])
