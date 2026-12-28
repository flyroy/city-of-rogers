# Zoning polygons from the city map layer (Public/PublicWebServices layer 70)
import json,urllib.parse,sys,os
sys.path.insert(0,os.path.abspath('.')); import locate as L
ids=L.get(L.P+'70/query?where=1%3D1&returnIdsOnly=true&f=json'); k=ids['objectIdFieldName']; ids=sorted(ids['objectIds']); Z={}
for i in range(0,len(ids),100):
    q={'objectIds':','.join(map(str,ids[i:i+100])),'outFields':'LAYER','outSR':4326,'geometryPrecision':5,'maxAllowableOffset':0.00006,'f':'json'}
    for f in L.get(L.P+'70/query',urllib.parse.urlencode(q).encode())['features']:
        Z.setdefault(f['attributes']['LAYER'],[]).extend(f['geometry']['rings'])
json.dump(Z,open('zones.json','w'),separators=(',',':'))
print({k:len(v) for k,v in Z.items()},os.path.getsize('zones.json'))
