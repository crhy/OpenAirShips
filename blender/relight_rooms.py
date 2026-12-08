import bpy, math, json, sys
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
import openplan_lib as O
FIN=-15.3934+0.020
CEIL=-12.3344
R={'added':[], 'existing':{}}
ROOMS=[('Laundry and Utility',337.5,FIN,CEIL),('Kitchen',157.5,FIN,CEIL),
       ('Bedroom One',67.5,FIN,CEIL),('Bedroom Two',247.5,FIN,CEIL),
       ('Library and Media',292.5,FIN,CEIL),('Lounge',112.5,FIN,CEIL),
       ('Bathroom Forward',22.5,FIN,CEIL),('Bathroom Aft',202.5,FIN,CEIL)]
for room,C,z0,ceil in ROOMS:
    col=bpy.data.collections.get(room)
    if not col: continue
    lights=[o for o in col.objects if o.type=='LIGHT']
    R['existing'][room]=len(lights)
    if lights: continue
    for i,(dr,e) in enumerate(((16.6,210),(21.4,150),(24.6,110))):
        L.light('LD %s Ambient %d'%(room,i+1), 'AREA', L.P(C, dr, ceil-0.25), e, col,
                color=(1.0,0.90,0.78), size=3.0)
        R['added'].append('%s %d'%(room,i+1))
    for b in (C-10.0, C+10.0):
        L.light('LD %s Wash %.0f'%(room,b*10), 'AREA', L.P(b, 19.4, ceil-0.30), 60, col,
                color=(1.0,0.88,0.74), size=1.4)
        R['added'].append('%s wash'%room)
# main floor zones that were rebuilt
Z=O.FIN; MC=-9.17
for zone,C in (('Master Suite',22.5),('Kitchen',157.5)):
    col=None
    for c in bpy.data.collections:
        if c.name.endswith(zone): col=c; break
    if not col: continue
    lights=[o for o in col.objects if o.type=='LIGHT']
    R['existing']['main '+zone]=len(lights)
    if lights: continue
    for i,dr in enumerate((23.0,26.8)):
        L.light('MF %s Ambient %d'%(zone,i+1),'AREA', L.P(C,dr,MC-0.30), 260, col,
                color=(1.0,0.90,0.78), size=3.4)
        R['added'].append('main %s %d'%(zone,i+1))
bpy.context.view_layer.update()
with open(ROOT+'recovery_review/relight.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('RELIGHT OK added',len(R['added']))
