"""Placeholder canvases for issue #19 - one per famous work, palette-matched.
These are stand-ins sized and framed correctly; swap in real scans later."""
import os, numpy as np
from PIL import Image
OUT='/media/rhy/data/OpenAirShipsBlender/textures/art'
os.makedirs(OUT, exist_ok=True)
rng=np.random.default_rng(3)
WORKS=[
 ('mona_lisa',        (74,58,34),(126,98,60),(38,30,18), 'portrait'),
 ('starry_night',     (22,36,92),(226,206,96),(40,68,132),'swirl'),
 ('the_scream',       (196,96,36),(140,60,90),(40,54,110),'swirl'),
 ('girl_pearl',       (18,18,22),(210,178,120),(96,54,140),'portrait'),
 ('the_kiss',         (176,142,48),(226,196,96),(90,66,30), 'gold'),
 ('birth_of_venus',   (150,168,154),(226,212,186),(92,110,104),'portrait'),
 ('guernica',         (28,28,30),(210,210,208),(120,120,122),'cubist'),
 ('persistence',      (140,116,70),(70,96,120),(30,28,26),'surreal'),
 ('american_gothic',  (120,110,86),(60,58,52),(190,180,150),'portrait'),
 ('night_watch',      (40,30,18),(190,150,60),(20,16,12),'portrait'),
 ('las_meninas',      (70,58,46),(178,160,132),(36,30,26),'portrait'),
 ('great_wave',       (18,52,92),(232,236,238),(96,140,176),'wave'),
 ('water_lilies',     (60,96,110),(150,180,150),(196,160,180),'soft'),
 ('creation_of_adam', (150,138,112),(198,176,140),(96,84,66),'soft'),
 ('nighthawks',       (28,52,66),(212,186,96),(120,60,44),'geometric'),
 ('escher_waterfall', (120,124,118),(198,200,194),(64,68,64),'geometric'),
]
W,H=900,1150
def canvas(a,b,c,kind):
    y,x=np.mgrid[0:H,0:W].astype(np.float32)
    u,v=x/W,y/H
    img=np.zeros((H,W,3),np.float32)
    A,B,Cc=[np.array(k,np.float32) for k in (a,b,c)]
    if kind=='swirl':
        t=np.sin(8*np.pi*(u+0.3*np.sin(4*np.pi*v)))*0.5+0.5
        s=np.sin(6*np.pi*(v+0.25*np.cos(5*np.pi*u)))*0.5+0.5
        img=A[None,None]*(1-t)[...,None]+B[None,None]*t[...,None]
        img=img*(1-0.4*s)[...,None]+Cc[None,None]*(0.4*s)[...,None]
    elif kind=='wave':
        t=np.clip(np.sin(5*np.pi*u+2.5*np.sin(3*np.pi*v))*0.5+0.5,0,1)
        img=A[None,None]*(1-t)[...,None]+B[None,None]*t[...,None]
        img+=Cc[None,None]*(0.25*np.clip(np.sin(9*np.pi*v),0,1))[...,None]
    elif kind in ('cubist','geometric'):
        gx=np.floor(u*7); gy=np.floor(v*9)
        k=((gx*3+gy*5)%3)
        img=np.where(k[...,None]==0,A,np.where(k[...,None]==1,B,Cc)).astype(np.float32)
        img*= (0.85+0.3*np.clip(np.sin(11*np.pi*u)*np.sin(9*np.pi*v),0,1))[...,None]
    elif kind=='gold':
        t=(np.sin(20*np.pi*u)*np.sin(16*np.pi*v)*0.5+0.5)
        img=B[None,None]*(0.55+0.45*t)[...,None]
        img=img*(1-0.35*np.clip(v-0.55,0,1))[...,None]+A[None,None]*(0.35*np.clip(v-0.55,0,1))[...,None]
    elif kind=='surreal':
        d=np.hypot(u-0.5,(v-0.55)*1.3)
        t=np.clip(1.4-2.2*d,0,1)
        img=A[None,None]*(1-t)[...,None]+B[None,None]*t[...,None]
        img+=Cc[None,None]*(0.3*np.clip(np.sin(7*np.pi*u),0,1))[...,None]
    elif kind=='soft':
        t=np.clip(0.5+0.5*np.sin(3*np.pi*v+1.5*np.sin(2*np.pi*u)),0,1)
        img=A[None,None]*(1-t)[...,None]+B[None,None]*t[...,None]
        img=0.7*img+0.3*Cc[None,None]
    else:                                   # portrait: vignette figure
        d=np.hypot((u-0.5)*1.5,(v-0.45)*1.1)
        t=np.clip(1.25-2.0*d,0,1)
        img=A[None,None]*(1-t)[...,None]+B[None,None]*t[...,None]
        img=img*(1-0.45*np.clip(d-0.35,0,1))[...,None]+Cc[None,None]*(0.45*np.clip(d-0.35,0,1))[...,None]
    img+=rng.normal(0,3.0,img.shape)
    vig=1.0-0.30*(((u-0.5)*2)**2+((v-0.5)*2)**2)/2.0
    img*=vig[...,None]
    return Image.fromarray(np.clip(img,0,255).astype(np.uint8))
for nm,a,b,c,k in WORKS:
    p=os.path.join(OUT,nm+'.png'); canvas(a,b,c,k).save(p)
print('wrote', len(WORKS), 'canvases to', OUT)
