import json, numpy as np
from PIL import Image, ImageDraw
d=json.load(open('recovery_review/lower_interior.json'))
v={int(k):np.array(p) for k,p in d['vertices'].items()}
im=Image.new('RGB',(1200,1200),'white');dr=ImageDraw.Draw(im)
colors=['#000000','#c0392b','#2874a6']
for z,col in zip([-15.38,-14,-12.35],colors):
 for f in d['faces']:
  p=[v[i] for i in f]; hits=[]
  for a,b in zip(p,p[1:]+p[:1]):
   if (a[2]<z)<(b[2]<z) or (b[2]<z)<(a[2]<z):
    t=(z-a[2])/(b[2]-a[2]);q=a+t*(b-a);hits.append((600+(q[0]-.923723)*19,600-(q[1]-.92532)*19))
  if len(hits)==2:dr.line(hits,fill=col,width=1)
dr.text((20,20),'Lower interior horizontal sections: floor black / mid red / ceiling blue',fill='black')
im.save('recovery_review/lower_sections.png')
