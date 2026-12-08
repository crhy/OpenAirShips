"""Persian rugs that actually show their pattern.

A MULTIPLY tint at full strength crushes the weave to a flat colour. Duotone
mapping across the texture's real luminance range keeps the pattern readable.
"""
import bpy, json, sys
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
R={'made':[], 'assigned':[]}

SCHEMES=[('Persian Rug (madder red)',   'floral_jacquard',            (0.34,0.045,0.035,1),(0.88,0.74,0.52,1)),
         ('Persian Rug (indigo medallion)','floral_jacquard',          (0.05,0.08,0.24,1), (0.84,0.76,0.60,1)),
         ('Persian Rug (heriz rust)',   'floral_jacquard',            (0.46,0.16,0.06,1), (0.86,0.78,0.60,1)),
         ('Persian Rug (library crimson)','floral_jacquard',          (0.38,0.05,0.07,1), (0.82,0.72,0.52,1)),
         ('Persian Rug (sage kerman)',  'quatrefoil_jacquard_fabric', (0.10,0.20,0.16,1), (0.84,0.78,0.63,1)),
         ('Persian Rug (ochre tabriz)', 'quatrefoil_jacquard_fabric', (0.42,0.26,0.05,1), (0.88,0.80,0.60,1))]
new={}
for name, tex, dark, light in SCHEMES:
    m = L.tex_mat('OP - '+name, tex, scale=1.35, duotone=(dark, light),
                  duotone_range=(0.10, 0.86), rough_mult=1.35, sheen=0.14,
                  normal_strength=0.7, rebuild=True)
    new[name]=m; R['made'].append(m.name)

# every material that is a rug gets one of these, cycling so rooms differ
targets=[]
for mat in bpy.data.materials:
    n=mat.name.lower()
    if 'rug' in n and 'persian' not in n: targets.append(mat.name)
    elif 'persian' in n: targets.append(mat.name)
order=[new[s[0]] for s in SCHEMES]
mapping={}
for i,t in enumerate(sorted(set(targets))):
    mapping[t]=order[i % len(order)]
for o in bpy.data.objects:
    if o.type!='MESH' or not o.data.materials: continue
    for i,m in enumerate(o.data.materials):
        if m and m.name in mapping and m.name not in [x.name for x in order]:
            o.data.materials[i]=mapping[m.name]
            R['assigned'].append(o.name)
R['assigned']=sorted(set(R['assigned']))
R['mapping']={k:v.name for k,v in mapping.items()}
with open(ROOT+'recovery_review/persian_rugs.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('RUGS OK made',len(R['made']),'objects',len(R['assigned']))
