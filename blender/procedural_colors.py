"""Dump a representative flat colour/roughness for every material whose Base Color is driven by
procedural nodes (no image) - glTF can't carry those, so UE gets 0.8 white. Output JSON for UE."""
import bpy, json
out={}
def ramp_avg(node, seen):
    if node in seen: return None
    seen.add(node)
    if node.type=='VALTORGB':
        els=node.color_ramp.elements; return [sum(e.color[i] for e in els)/len(els) for i in range(3)]
    if node.type=='RGB': return list(node.outputs[0].default_value[:3])
    cols=[]
    for inp in node.inputs:
        if inp.is_linked:
            c=ramp_avg(inp.links[0].from_node, seen)
            if c: cols.append(c)
        elif inp.type=='RGBA' and inp.name in ('Color1','Color2','A','B','Color'):
            cols.append(list(inp.default_value[:3]))
    return [sum(c[i] for c in cols)/len(cols) for i in range(3)] if cols else None
for m in bpy.data.materials:
    if not m.use_nodes: continue
    b=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED']
    if not b: continue
    bc=b[0].inputs['Base Color']
    if not bc.is_linked: continue
    chain=set(); stack=[bc.links[0].from_node]; has_img=False
    while stack:
        n=stack.pop()
        if n in chain: continue
        chain.add(n)
        if n.type=='TEX_IMAGE' and n.image: has_img=True
        stack+=[i.links[0].from_node for i in n.inputs if i.is_linked]
    if has_img: continue
    c=ramp_avg(bc.links[0].from_node,set())
    if c: out[m.name]=dict(color=[round(x,4) for x in c],rough=round(b[0].inputs['Roughness'].default_value,3),metal=round(b[0].inputs['Metallic'].default_value,3))
json.dump(out,open('/media/rhy/data/OpenAirShipsUE/Scripts/procedural_colors.json','w'),indent=1)
print('PROCCOLS',len(out))
for k,v in list(out.items())[:60]: print('PC',k,v['color'])
