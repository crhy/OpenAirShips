"""Find public-domain (CC0) Persian carpets in the Met's Open Access collection."""
import json, urllib.request, urllib.parse, concurrent.futures as cf
API='https://collectionapi.metmuseum.org/public/collection/v1/'
def get(u):
    return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'OpenAirShipsBlender/1.0'}),timeout=60))
ids=set()
for q in ('carpet Iran','Persian carpet','carpet Safavid','carpet Kashan','carpet Tabriz','carpet Isfahan','rug Iran','medallion carpet'):
    d=get(API+'search?'+urllib.parse.urlencode({'hasImages':'true','departmentId':14,'q':q}))
    ids.update(d.get('objectIDs') or [])
def one(i):
    try: return get(API+'objects/%d'%i)
    except Exception: return None
out=[]
with cf.ThreadPoolExecutor(8) as ex:
    for o in ex.map(one, sorted(ids)):
        if not o or not o.get('isPublicDomain') or not o.get('primaryImage'): continue
        cls=(o.get('classification') or '')+' '+(o.get('objectName') or '')
        if not any(k in cls.lower() for k in ('carpet','rug')): continue
        if 'fragment' in (o.get('title','')+o.get('objectName','')).lower(): continue
        out.append({k:o.get(k) for k in ('objectID','title','objectName','culture','country','objectDate','dimensions','primaryImage','primaryImageSmall','objectURL')})
json.dump(out,open('/media/rhy/data/OpenAirShipsBlender/textures/persian_met/candidates.json','w'),indent=1)
print(len(ids),'searched',len(out),'candidates')
for c in out: print(c['objectID'],'|',c['title'][:60],'|',c['culture'],'|',c['objectDate'],'|',(c['dimensions'] or '')[:70].replace('\n',' '))
