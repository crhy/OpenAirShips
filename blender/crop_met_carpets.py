"""Segment each Met carpet photo from its backdrop, fit the four pile edges,
warp to a clean rectangle and write colour + derived pile height maps."""
import glob, os, json, numpy as np
from PIL import Image, ImageFilter
D='/media/rhy/data/OpenAirShipsBlender/textures/persian_met/'
MAXW=4096
def edge_line(coords, vals):
    # robust line fit vals = a*coords + b, two passes rejecting outliers
    m=np.isfinite(vals); c,v=coords[m],vals[m]
    for _ in range(3):
        a,b=np.polyfit(c,v,1); r=np.abs(v-(a*c+b)); k=r<max(3.0,np.percentile(r,70)*2)
        c,v=c[k],v[k]
    return a,b
out={}
for p in sorted(glob.glob(D+'raw_*.jpg')):
    oid=os.path.basename(p)[4:-4]
    im=Image.open(p).convert('RGB'); s=1000/max(im.size); sm=im.resize((int(im.width*s),int(im.height*s)))
    a=np.asarray(sm).astype(np.float32)
    h,w,_=a.shape
    strip=np.concatenate([a[:8].reshape(-1,3),a[-8:].reshape(-1,3),a[:,:8].reshape(-1,3),a[:,-8:].reshape(-1,3)])
    bg=np.median(strip,0)
    dist=np.linalg.norm(a-bg,axis=2)
    # Otsu threshold on the distance-from-backdrop histogram
    hist,edges=np.histogram(dist,256); cen=(edges[:-1]+edges[1:])/2; best=(0,30.0)
    for k in range(1,255):
        w0,w1=hist[:k].sum(),hist[k:].sum()
        if w0==0 or w1==0: continue
        m0=(hist[:k]*cen[:k]).sum()/w0; m1=(hist[k:]*cen[k:]).sum()/w1
        v=w0*w1*(m0-m1)**2
        if v>best[0]: best=(v,cen[k])
    thr=best[1]
    mask=np.asarray(Image.fromarray((dist>thr).astype(np.uint8)*255).filter(ImageFilter.MedianFilter(9)))>127
    rows=np.arange(h); cols=np.arange(w)
    # per-row left/right extents inside the central 80% of height
    L=np.full(h,np.nan); R=np.full(h,np.nan); T=np.full(w,np.nan); B=np.full(w,np.nan)
    for y in range(h):
        xs=np.nonzero(mask[y])[0]
        if len(xs)>w*0.3: L[y],R[y]=xs[0],xs[-1]
    for x in range(w):
        ys=np.nonzero(mask[:,x])[0]
        if len(ys)>h*0.3: T[x],B[x]=ys[0],ys[-1]
    ry=slice(int(h*.12),int(h*.88)); cx=slice(int(w*.12),int(w*.88))
    if np.isfinite(L[ry]).sum()<20 or np.isfinite(T[cx]).sum()<20:
        print('SEGMENT FAIL',oid); continue
    lA,lB=edge_line(rows[ry],L[ry]); rA,rB=edge_line(rows[ry],R[ry])
    tA,tB=edge_line(cols[cx],T[cx]); bA,bB=edge_line(cols[cx],B[cx])
    def inter(ax,bx,ay,by):   # x=ax*y+bx, y=ay*x+by
        y=(ay*bx+by)/(1-ay*ax); return ax*y+bx, y
    tl=inter(lA,lB,tA,tB); tr=inter(rA,rB,tA,tB); br=inter(rA,rB,bA,bB); bl=inter(lA,lB,bA,bB)
    # inset slightly so no backdrop or ragged selvedge survives
    c=np.mean([tl,tr,br,bl],0); q=[tuple(c+(np.array(v)-c)*0.975) for v in (tl,bl,br,tr)]
    W=np.hypot(*(np.array(tr)-tl)); H=np.hypot(*(np.array(bl)-tl))
    asp=W/H
    ow=min(MAXW,int(im.width*0.975*(W/(w*1.0)))); oh=int(ow/asp)
    if oh>MAXW: oh=MAXW; ow=int(oh*asp)
    quad=[v/s for pt in q for v in pt]
    flat=im.transform((ow,oh),Image.QUAD,quad,Image.BICUBIC)
    # gentle restoration: lift faded museum pieces toward a lived-in, cared-for rug
    f=np.asarray(flat).astype(np.float32)/255.0
    lo,hi=np.percentile(f,1,axis=(0,1)),np.percentile(f,99.5,axis=(0,1))
    f=np.clip((f-lo)/(hi-lo),0,1)
    g=f.mean(2,keepdims=True); f=np.clip(g+(f-g)*1.18,0,1)
    col=Image.fromarray((f*255).astype(np.uint8))
    col.save(D+'rug_%s.jpg'%oid,quality=93)
    # pile height: knot-scale luminance detail (high-pass), for a bump map
    lum=Image.fromarray((g[...,0]*255).astype(np.uint8))
    hp=np.asarray(lum).astype(np.float32)-np.asarray(lum.filter(ImageFilter.GaussianBlur(6))).astype(np.float32)
    hp=np.clip(128+hp*2.0,0,255).astype(np.uint8)
    Image.fromarray(hp).save(D+'rug_%s_bump.jpg'%oid,quality=90)
    out[oid]={'w':ow,'h':oh,'aspect':round(ow/oh,4)}
    print(oid,ow,oh,round(ow/oh,3))
json.dump(out,open(D+'rugs.json','w'),indent=1)
# contact sheet
ims=[Image.open(D+'rug_%s.jpg'%k) for k in out]
for i in ims: i.thumbnail((220,300))
sh=Image.new('RGB',(230*len(ims),310),'white')
for k,i in enumerate(ims): sh.paste(i,(k*230+5,5))
sh.save('/tmp/claude-1001/-media-rhy-data-OpenAirShipsBlender/df04414b-87eb-524a-89b0-a944cecbc152/scratchpad/rugs_cropped.jpg',quality=85)
