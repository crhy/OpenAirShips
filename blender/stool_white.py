import bpy
ROOT='/media/rhy/data/OpenAirShipsBlender/'
white=bpy.data.materials.get('Bar Stool - White Leather')
n=0
for o in bpy.data.objects:
    if ' - Bar Stool ' not in o.name or o.type!='MESH': continue
    for s in o.material_slots:
        m=s.material
        if m is None or m==white: continue
        col=None
        if m.use_nodes:
            b=next((x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'),None)
            if b:
                inp=b.inputs['Base Color']
                col=inp.default_value if not inp.is_linked else None
                if inp.is_linked:
                    t=inp.links[0].from_node
                    if t.type=='TEX_IMAGE' and t.image: 
                        px=t.image.pixels[:4000]; col=(sum(px[0::4])/1000,sum(px[1::4])/1000,sum(px[2::4])/1000)
        if col and col[0]>0.25 and col[0]>2.0*col[1] and col[0]>2.0*col[2]:
            s.link='OBJECT'; s.material=white; n+=1
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('STOOLWHITE',n)
