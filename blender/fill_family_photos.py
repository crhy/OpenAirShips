"""rhY's own family photos into every frame of the Family Photograph Wall.
Each photo canvas (a loose part carrying a 'Family Photo' material) gets its own photo,
matched by orientation and centre-cropped via UVs to the canvas's exact aspect."""
import bpy, bmesh, math, json
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
PH=json.load(open(ROOT+'textures/photos/family/photos.json'))
o=bpy.data.objects['Family Photograph Wall']; me=o.data; mw=o.matrix_world; R3=mw.to_3x3()
slots=[s.material for s in o.material_slots]
is_photo=lambda mi: mi<len(slots) and slots[mi] is not None and slots[mi].name.startswith('Family Photo')
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
uvl=bm.loops.layers.uv.active or bm.loops.layers.uv.new('UVMap')
seen=set(); parts=[]
for f0 in bm.faces:
    if f0.index in seen or not is_photo(f0.material_index): continue
    st=[f0]; seen.add(f0.index); fs=[]
    while st:
        f=st.pop(); fs.append(f)
        for e in f.edges:
            for g in e.link_faces:
                if g.index not in seen and is_photo(g.material_index): seen.add(g.index); st.append(g)
    front=max(fs,key=lambda f:f.calc_area())
    n=(R3@front.normal).normalized()
    right=Vector((-n.y,n.x,0)).normalized() if abs(n.z)<0.9 else Vector((1,0,0))
    up=n.cross(right).normalized()
    if up.z<0: up=-up; right=-right
    W=[mw@v.co for v in front.verts]
    us=[w.dot(right) for w in W]; vs=[w.dot(up) for w in W]
    parts.append({'faces':fs,'right':right,'up':up,'u0':min(us),'u1':max(us),'v0':min(vs),'v1':max(vs),
                  'aspect':(max(us)-min(us))/max(1e-6,(max(vs)-min(vs))),'area':front.calc_area()})
parts.sort(key=lambda p:-p['area'])
# largest canvases get the widest-matching photos; each photo used once while they last
free=list(range(len(PH))); assign=[]
for p in parts:
    pool=free if free else list(range(len(PH)))
    k=min(pool,key=lambda i: abs(math.log(PH[i]['aspect']/p['aspect'])))
    if k in free: free.remove(k)
    assign.append(k)
mats={}
for p,k in zip(parts,assign):
    ph=PH[k]
    if k not in mats:
        nm='Family Photo - %s'%ph['src']; m=bpy.data.materials.get(nm) or bpy.data.materials.new(nm)
        m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
        out=nt.nodes.new('ShaderNodeOutputMaterial'); b=nt.nodes.new('ShaderNodeBsdfPrincipled'); t=nt.nodes.new('ShaderNodeTexImage')
        t.image=bpy.data.images.load(ROOT+ph['file'],check_existing=True); t.extension='CLIP'
        mix=nt.nodes.new('ShaderNodeMix'); mix.data_type='RGBA'
        mix.inputs['A'].default_value=(0.94,0.93,0.90,1)            # the white mat
        nt.links.new(t.outputs['Alpha'],mix.inputs['Factor']); nt.links.new(t.outputs['Color'],mix.inputs['B'])
        b.inputs['Roughness'].default_value=0.45
        nt.links.new(mix.outputs['Result'],b.inputs['Base Color']); nt.links.new(b.outputs['BSDF'],out.inputs['Surface'])
        if m.name not in [s.name for s in me.materials if s]: me.materials.append(m)
        mats[k]=[i for i,s in enumerate(me.materials) if s and s.name==m.name][0]
    mi=mats[k]
    # whole photo, never cropped: fitted inside a white mat
    Wc=p['u1']-p['u0']; Hc=p['v1']-p['v0']; mat_m=0.09*min(Wc,Hc)
    Wi,Hi=Wc-2*mat_m,Hc-2*mat_m; pa=ph['aspect']
    if pa>Wi/Hi: wimg,himg=Wi,Wi/pa
    else: wimg,himg=Hi*pa,Hi
    for f in p['faces']:
        f.material_index=mi
        for l in f.loops:
            w=mw@l.vert.co
            u=(w.dot(p['right'])-p['u0'])/max(1e-6,Wc); v=(w.dot(p['up'])-p['v0'])/max(1e-6,Hc)
            l[uvl].uv=(0.5+(u-0.5)*Wc/wimg, 0.5+(v-0.5)*Hc/himg)
bm.to_mesh(me); bm.free(); me.update()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('PHOTOS OK canvases',len(parts),'distinct photos',len(set(assign)))
