"""Persian rugs: dead matte wool. No specular sheen off the pile."""
import bpy
n=0
for m in bpy.data.materials:
    if not m.name.startswith('Persian Rug') or not m.use_nodes: continue
    for b in m.node_tree.nodes:
        if b.type!='BSDF_PRINCIPLED': continue
        for k,v in (('Roughness',1.0),('Specular IOR Level',0.0),('Coat Weight',0.0),('Sheen Weight',0.18),('Sheen Roughness',0.9)):
            if k in b.inputs: b.inputs[k].default_value=v
        n+=1
    for nd in m.node_tree.nodes:
        if nd.type=='NORMAL_MAP': nd.inputs['Strength'].default_value=0.55
print('RUGMATTE',n)
