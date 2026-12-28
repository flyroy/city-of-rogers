import json,urllib.request,urllib.parse
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=60).read()
base="https://rogersar.api.civicclerk.com/v1/Events?"
q=urllib.parse.urlencode({'$filter':'startDateTime ge 2026-01-01T00:00:00Z','$orderby':'startDateTime'},quote_via=urllib.parse.quote)
u=base+q; out=[]
while u:
    j=json.loads(get(u)); out+=j['value']; u=j.get('@odata.nextLink')
json.dump(out,open('events2026.json','w'))
from collections import Counter
print(len(out),Counter(e['eventName'].split('/')[0].strip() for e in out).most_common())
for e in out:
    f={x['type']:x['fileId'] for x in e['publishedFiles']}
    print(e['startDateTime'][:10],e['eventName'][:45],f.get('Agenda'),f.get('Minutes'))
