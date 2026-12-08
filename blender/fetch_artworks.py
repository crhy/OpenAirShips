"""Pull 16 high-resolution scans of famous paintings from Wikimedia Commons.

Four of the works in the original list are still in copyright (Guernica, The
Persistence of Memory, Nighthawks, Escher's Waterfall), so no high-resolution
file is lawfully available; public-domain masterpieces of the same stature are
substituted in their place and flagged in the manifest.
"""
import json, os, sys, urllib.parse, urllib.request, io
from PIL import Image

ROOT='/media/rhy/data/OpenAirShipsBlender/'
OUT=ROOT+'textures/art/'
UA='OpenAirShipsBlender/1.0 (https://openairships.com; rhy@leperkhanz.com)'
WIDTH=2600

WORKS=[
 ('mona_lisa','Mona Lisa','Mona Lisa, by Leonardo da Vinci, from C2RMF retouched.jpg',None),
 ('starry_night','The Starry Night','Van Gogh - Starry Night - Google Art Project.jpg',None),
 ('the_scream','The Scream','Edvard Munch, 1893, The Scream, oil, tempera and pastel on cardboard, 91 x 73 cm, National Gallery of Norway.jpg',None),
 ('girl_pearl','Girl with a Pearl Earring','Meisje met de parel.jpg',None),
 ('the_kiss','The Kiss','The Kiss - Gustav Klimt - Google Cultural Institute.jpg',None),
 ('birth_of_venus','The Birth of Venus','Sandro Botticelli - La nascita di Venere - Google Art Project - edited.jpg',None),
 ('great_wave','The Great Wave off Kanagawa','Tsunami by hokusai 19th century.jpg',None),
 ('night_watch','The Night Watch','The Night Watch - HD.jpg',None),
 ('las_meninas','Las Meninas','Las Meninas, by Diego Velazquez, from Prado in Google Earth.jpg',None),
 ('water_lilies','Water Lilies','Claude Monet - Water Lilies - 1906, Ryerson.jpg',None),
 ('creation_of_adam','The Creation of Adam','Michelangelo - Creation of Adam (cropped).jpg',None),
 ('american_gothic','American Gothic','Grant Wood - American Gothic - Google Art Project.jpg',None),
 ('impression_sunrise','Impression, Sunrise','Monet - Impression, Sunrise.jpg','replaces The Persistence of Memory (Dali, in copyright)'),
 ('garden_delights','The Garden of Earthly Delights','The Garden of earthly delights.jpg','replaces Guernica (Picasso, in copyright)'),
 ('grande_jatte','A Sunday on La Grande Jatte','A Sunday on La Grande Jatte, Georges Seurat, 1884.jpg','replaces Nighthawks (Hopper, in copyright)'),
 ('lady_of_shalott','The Lady of Shalott','John William Waterhouse - The Lady of Shalott - Google Art Project.jpg',"replaces Escher's Waterfall (in copyright)"),
]

def api(params):
    url='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(params)
    req=urllib.request.Request(url, headers={'User-Agent':UA})
    return json.load(urllib.request.urlopen(req, timeout=60))

def resolve(title):
    d=api({'action':'query','titles':'File:'+title,'prop':'imageinfo',
           'iiprop':'url|size','iiurlwidth':WIDTH,'format':'json'})
    for pid,page in d['query']['pages'].items():
        if pid!='-1' and page.get('imageinfo'):
            return page['imageinfo'][0]
    # fall back to a search when the exact file name has moved
    d=api({'action':'query','generator':'search','gsrsearch':'filetype:bitmap '+title,
           'gsrnamespace':6,'gsrlimit':1,'prop':'imageinfo','iiprop':'url|size',
           'iiurlwidth':WIDTH,'format':'json'})
    for pid,page in d.get('query',{}).get('pages',{}).items():
        if page.get('imageinfo'): return page['imageinfo'][0]
    return None

man=[]
for pid, title, fname, note in WORKS:
    info=resolve(fname)
    if not info:
        print('MISS', pid, fname); man.append({'id':pid,'ok':False}); continue
    url=info.get('thumburl') or info['url']
    req=urllib.request.Request(url, headers={'User-Agent':UA})
    data=urllib.request.urlopen(req, timeout=180).read()
    im=Image.open(io.BytesIO(data)).convert('RGB')
    im.save(OUT+pid+'.png', 'PNG', optimize=True)
    man.append({'id':pid,'title':title,'ok':True,'w':im.width,'h':im.height,
                'aspect':round(im.width/im.height,4),
                'orientation':'landscape' if im.width>=im.height else 'portrait',
                'source':info['descriptionurl'] if 'descriptionurl' in info else url,
                'note':note})
    print('OK %-22s %5dx%-5d %s' % (pid, im.width, im.height, man[-1]['orientation']))

json.dump(man, open(ROOT+'recovery_review/artworks.json','w'), indent=1)
print('DONE', sum(1 for m in man if m.get('ok')), 'of', len(WORKS))
