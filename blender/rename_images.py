"""Give every generically named image (Image_0.009 ...) a unique name from its material + role, so the
glTF->Unreal import stops collapsing different models' textures onto one 'Image_0' asset."""
import bpy, re
ROOT='/media/rhy/data/OpenAirShipsBlender/'
G=re.compile(r'^(Image|image|Texture|texture|Material|tex)[_ ]?\d*(\.\d+)?$')
use={}
for m in bpy.data.materials:
    if not m.use_nodes or not m.node_tree: continue
    for n in m.node_tree.nodes:
        if n.type=='TEX_IMAGE' and n.image and n.image.name not in use:
            role='tex'
            for l in n.outputs[0].links+n.outputs[1].links if len(n.outputs)>1 else n.outputs[0].links:
                s=l.to_socket.name.lower(); t=l.to_node.type
                role={'base color':'diff','alpha':'alpha'}.get(s, 'nor' if t=='NORMAL_MAP' else ('orm' if t in ('SEPRGB','SEPARATE_COLOR') else ('rough' if 'rough' in s else role)))
                break
            use[n.image.name]=(m.name,role)
names={im.name for im in bpy.data.images}; k=0
for im in list(bpy.data.images):
    if not G.match(im.name): continue
    mat,role=use.get(im.name,('unused','tex'))
    base=re.sub(r'[^A-Za-z0-9]+','_',mat).strip('_')[:40]+'_'+role
    nm=base; i=2
    while nm in names: nm='%s%d'%(base,i); i+=1
    names.add(nm); im.name=nm; k+=1
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend'); print('RENAMED',k)
