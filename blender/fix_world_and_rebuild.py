import bpy, os, json
ROOT='/media/rhy/data/OpenAirShipsBlender/'
R={}
# 1. the world volume scatter absorbs the HDRI background over infinite distance
w=bpy.context.scene.world; nt=w.node_tree
removed=[]
for lnk in list(nt.links):
    if lnk.to_socket.name=='Volume' and lnk.to_node.type=='OUTPUT_WORLD':
        removed.append(lnk.from_node.name); nt.links.remove(lnk)
for n in [n for n in nt.nodes if n.type=='VOLUME_SCATTER']:
    nt.nodes.remove(n)
R['world_volume_removed']=removed
env=[n for n in nt.nodes if n.type=='TEX_ENVIRONMENT']
if env and env[0].image:
    env[0].image.reload()
    R['hdri']={'name':env[0].image.name,'size':list(env[0].image.size)}
# 2. rebuild the library with the retuned lighting
exec(compile(open(ROOT+'lower_01_library.py').read(),'lower_01_library.py','exec'),{'__name__':'__hl__'})
dst=ROOT+'AirShip - Lower Deck Library.blend'
bpy.ops.wm.save_as_mainfile(filepath=dst)
R['saved']=[dst, os.path.getsize(dst)]
with open(ROOT+'recovery_review/world_fix.json','w') as f: json.dump(R,f,indent=1)
print('WORLD FIX OK', R)
