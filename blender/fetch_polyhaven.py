"""Download Poly Haven (CC0) models at 2k into assets/polyhaven/models/<id>/."""
import json, os, sys, urllib.request, concurrent.futures as cf
BASE='/media/rhy/data/OpenAirShipsBlender/assets/polyhaven/models/'
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'OpenAirShipsBlender/1.0'}),timeout=300).read()
def one(mid):
    d=json.loads(get('https://api.polyhaven.com/files/'+mid))['blend']['2k']['blend']
    folder=BASE+mid+'/'; os.makedirs(folder+'textures',exist_ok=True)
    jobs=[(d['url'],folder+os.path.basename(d['url']))]+[(v['url'],folder+k) for k,v in d.get('include',{}).items()]
    for u,p in jobs:
        if not os.path.exists(p): open(p,'wb').write(get(u))
    return mid,len(jobs)
ids=sys.argv[1:]
with cf.ThreadPoolExecutor(6) as ex:
    for mid,n in ex.map(one,ids): print('PH',mid,n,'files')
