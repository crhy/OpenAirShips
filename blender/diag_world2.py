import bpy, sys, os, json, math
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
scn=bpy.context.scene
scn.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'; prefs.get_devices()
for d in prefs.devices: d.use=(d.type=='OPTIX')
scn.cycles.device='GPU'; scn.cycles.samples=32; scn.cycles.use_denoising=True
scn.render.resolution_x=1280; scn.render.resolution_y=720
OUTD=ROOT+'recovery_review/world_test/'; os.makedirs(OUTD,exist_ok=True)
C=292.5; FIN=-15.3734
col=L.zone('Lower Deck','Library and Media')
w=scn.world; nt=w.node_tree
vol=[n for n in nt.nodes if n.type=='VOLUME_SCATTER']
env=[n for n in nt.nodes if n.type=='TEX_ENVIRONMENT'][0]
if env.image: env.image.reload(); print('img size', list(env.image.size), env.image.has_data)
report={'volume_nodes':[n.name for n in vol],
        'volume_density':[n.inputs['Density'].default_value for n in vol]}
def shoot(tag):
    for name,loc,tgt,lens in [('ext_'+tag, L.P(C,120.0,FIN+1.6), L.P(C,600.0,FIN+6.0), 24.0),
                              ('win_'+tag, L.P(C,22.0,FIN+1.6), L.P(C,60.0,FIN+1.6), 24.0)]:
        cam=L.camera('WT Cam',loc,tgt,col,lens=lens); scn.camera=cam
        scn.render.filepath=OUTD+name+'.png'
        bpy.ops.render.render(write_still=True); print('RENDERED',name); sys.stdout.flush()
shoot('before')
# disconnect the world volume scatter
removed=[]
for lnk in list(nt.links):
    if lnk.to_socket.name=='Volume':
        removed.append((lnk.from_node.name, lnk.to_node.name)); nt.links.remove(lnk)
report['removed_links']=removed
shoot('novolume')
with open(ROOT+'recovery_review/world_test.json','w') as f: json.dump(report,f,indent=1)
print('WT OK', report)
