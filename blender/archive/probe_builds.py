import bpy, bmesh, math, json
CX,CY=0.923723,0.925320
NAMES=['Bedroom One - Bedroom Build','Master Suite - Bedroom Build','Studio - Room','Gym - Build',
       'Laundry - Appliances and Workshop','Laundry - Stools and Baskets','Laundry - Folding Table',
       'Lower Deck - Bathroom Forward Fittings','Upper Kitchen - Counter Run','Upper Kitchen - Bar','Arrival','Main Floor - Arrival Joinery']
out={}
for n in NAMES:
    o=bpy.data.objects.get(n)
    if not o: continue
    bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    mats=[s.material.name if s.material else '-' for s in o.material_slots]
    seen=set(); parts=[]
    for f0 in bm.faces:
        if f0.index in seen: continue
        st=[f0]; seen.add(f0.index); fs=[]
        while st:
            f=st.pop(); fs.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen: seen.add(g.index); st.append(g)
        vs=[o.matrix_world@v.co for f in fs for v in f.verts]
        lo=[min(p[i] for p in vs) for i in range(3)]; hi=[max(p[i] for p in vs) for i in range(3)]
        c=((lo[0]+hi[0])/2,(lo[1]+hi[1])/2)
        mc={}
        for f in fs: mc[mats[f.material_index]]=mc.get(mats[f.material_index],0)+1
        parts.append({'n':len(fs),'size':[round(hi[i]-lo[i],2) for i in range(3)],'z0':round(lo[2],3),
                      'a':round(math.degrees(math.atan2(c[1]-CY,c[0]-CX))%360,1),'r':round(math.hypot(c[0]-CX,c[1]-CY),2),
                      'mat':max(mc,key=mc.get)})
    parts.sort(key=lambda p:-p['size'][0]*p['size'][1])
    out[n]=parts; bm.free()
json.dump(out,open('/media/rhy/data/OpenAirShipsBlender/recovery_review/build_parts.json','w'),indent=0)
for n,ps in out.items():
    print('BP ==',n,len(ps),'parts')
    for p in ps[:14]: print('BP   ',p['size'],'z0',p['z0'],'a',p['a'],'r',p['r'],p['mat'][:30],p['n'])
