import json
import numpy as np
from PIL import Image, ImageDraw
from collections import Counter
d=json.load(open('recovery_review/window_bay_mesh.json'))
ids=list(map(int,d['vertices']))
lookup={v:i for i,v in enumerate(ids)}
v=np.array(list(d['vertices'].values()))
f=np.array([[lookup[i] for i in p] for p in d['faces']])
r=np.hypot(v[:,0],v[:,2]); y=v[:,1]; t=np.degrees(np.arctan2(v[:,2],v[:,0]))
expected=13.976*np.sqrt(1-((y+1.4885)/8.6585)**2)
depth=expected-r
print('vertices',len(v),'faces',len(f),'depth histogram',Counter(np.round(depth,3)).most_common(25))
im=Image.new('RGB',(1500,1000),'white'); draw=ImageDraw.Draw(im)
for a in range(46):
    x=50+a*30; draw.line((x,40,x,950),fill='#dddddd');draw.text((x,20),str(a),fill='black')
for yy in np.arange(-7.5,-4.4,.1):
    py=50+(-4.5-yy)*280;draw.line((45,py,1450,py),fill='#dddddd');draw.text((5,py),f'{yy:.1f}',fill='black')
for i in np.argsort(depth)[::-1]:
    x=50+t[i]*30; py=50+(-4.5-y[i])*280
    color='blue' if depth[i]<.01 else 'green' if depth[i]<.03 else 'orange' if depth[i]<.1 else 'red'
    draw.ellipse((x-1,py-1,x+1,py+1),fill=color)
im.save('recovery_review/contour_mesh_depth.png')
