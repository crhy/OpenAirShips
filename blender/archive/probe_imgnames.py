import bpy, re
from collections import Counter
c=Counter()
bad=[im for im in bpy.data.images if re.match(r'^(Image|image|Texture|texture|Material|tex)[_ ]?\d*(\.\d+)?$',im.name)]
base=Counter(re.sub(r'\.\d+$','',im.name) for im in bpy.data.images)
dup=[k for k,v in base.items() if v>1]
print('PI generic',len(bad),'dup basenames',len(dup),dup[:40])
