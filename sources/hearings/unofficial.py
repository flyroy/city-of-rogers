"""Results read by an independent site (OpenArkansas) from a computer transcript of the city's own meeting video.
NOT official: shown with that label only while the city's minutes are missing. -> unofficial.json"""
import json,re,urllib.request,os
PAGES={'2026-12-08':'https://rogers.myopenarkansas.org/meetings/2026-12-08-city-council-dec-8-2026-f94f3da4-11aa-4a6f-804a-8ba05eeb5954'}
O=json.load(open('unofficial.json')) if os.path.exists('unofficial.json') else {}
for d,u in PAGES.items():
    t=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=60).read().decode('utf8','ignore').replace('\\"','"')
    L=[]
    for m in re.finditer(r'"title":"((?:RES|ORD)\. Re: [^"]+)"(.{0,1500}?)"outcome":"(\w+)"(.{0,200}?)"vote_count":"([\d-]+)"',t,re.S):
        if '"title"' in m.group(2): continue
        L.append({'title':re.sub(r'^(RES|ORD)\. Re: (Resolution Of Intent)?',lambda g:g.group(2) or '',m.group(1)).replace('$$','$'),'result':m.group(3)+' '+m.group(5).replace('-','–')})
    if L: O[d]={'url':u,'items':L}
    print(d,len(L))
json.dump(O,open('unofficial.json','w'),indent=1)
