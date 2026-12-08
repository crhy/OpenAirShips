exec(open('analyze_contour_mesh.py').read().split('im=')[0])
c=v[f].mean(axis=1)
n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
area=np.linalg.norm(n,axis=1)
n/=np.maximum(area[:,None],1e-12)
g=c/13.976**2; g[:,1]=(c[:,1]+1.4885)/8.6585**2
g/=np.linalg.norm(g,axis=1)[:,None]
dot=abs((n*g).sum(axis=1))
skin=(dot>.999)&(depth[f].max(axis=1)<.2)&(area>1e-9)
edges=Counter(tuple(sorted((a,b))) for face in f[skin] for a,b in zip(face,np.roll(face,-1)))
boundary=[e for e,count in edges.items() if count==1]
im=Image.new('RGB',(1500,1000),'white');draw=ImageDraw.Draw(im)
def pt(i):return (50+t[i]*30,50+(-4.5-y[i])*280)
for face in f[skin]:
    draw.polygon([pt(i) for i in face],fill='#dddddd')
for a,b in boundary:draw.line((pt(a),pt(b)),fill='red',width=2)
im.save('recovery_review/skin_boundary.png')
print('skin faces',skin.sum(),'edges',len(boundary))
json.dump({'vertices':v.tolist(),'edges':boundary},open('recovery_review/skin_boundary.json','w'),default=int)
adj={}
for a,b in boundary:
    adj.setdefault(a,set()).add(b);adj.setdefault(b,set()).add(a)
unseen=set(adj); comps=[]
while unseen:
    seed=unseen.pop(); comp={seed}; stack=[seed]
    while stack:
        for b in adj[stack.pop()]:
            if b in unseen: unseen.remove(b);comp.add(b);stack.append(b)
    comps.append(comp)
loops=[]
for comp in comps:
    ix=list(comp)
    if len(ix)>180 and t[ix].min()>1 and t[ix].max()<44:
        print('candidate',len(ix),'y',y[ix].min(),y[ix].max(),'depth',np.quantile(depth[ix],[0,.5,1]))
        if len(ix) not in (199,201): continue
        order=[ix[0]];prev=None;curr=ix[0]
        while True:
            nxt=next(b for b in adj[curr] if b!=prev)
            if nxt==order[0]:break
            order.append(nxt);prev,curr=curr,nxt
        loops.append({'points':v[order].tolist(),'depth':float(np.median(depth[ix])),'top':float(y[ix].max())})
upper=min((l for l in loops if l['top']>-5),key=lambda l:l['depth'])
lower=min((l for l in loops if l['top']<-6),key=lambda l:l['depth'])
json.dump({'upper':upper,'lower':lower},open('recovery_review/exact_window_loops.json','w'))
