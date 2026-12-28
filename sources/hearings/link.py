# Run inside parse.py. Joins each council rezoning to its Planning Commission case (who asked, where, how much land),
# finds the parcel owner for plats, and keeps private names out.
import urllib.request,urllib.parse
from owners import owner_of
LAST={}                                             # case -> last planning item
for x in sorted((x for x in items if x['body'][0]=='P'),key=lambda x:x['date']): LAST[x['ref']]=x
def hw(s): return {w for w in re.findall(r'[a-z0-9]{3,}',s.lower()) if w not in ('the','street','road','and','for','rezone','wel')}
def final(x):
    m=(x.get('det') or {}).get('motion',''); z=zones(m)
    if z and re.search(r'rezone (?:request )?to|rezone to',m): return set(z)
    return set(x['to'])
used=set()
C=[x for x in items if x['body']=='City Council' and x['ref'].startswith('ORD') and re.search(r're-?zoning certain lands',x['title'],re.I)]
for x in sorted(C,key=lambda x:x['date']):
    m=re.search(r'From (.*?) To (.*)$',re.sub(r'I- 1','I-1',x['title'])); fr,to=(set(zones(m.group(1))),set(zones(m.group(2)))) if m else (set(),set())
    best=[]
    for c,p in LAST.items():
        if not c.startswith('RZ'): continue
        P1=[q for q in items if q['ref']==c and q['date']<=x['date']]
        if not P1 or P1[-1]['outcome'] in ('Tabled','Denied','Withdrawn'): continue
        k=CASE[c]; q=P1[-1]; days=(int(x['date'][:4])*372+int(x['date'][5:7])*31+int(x['date'][8:]))-(int(q['date'][:4])*372+int(q['date'][5:7])*31+int(q['date'][8:]))
        tz=final(q) or set(k['rto']); zok=(to==tz or to==set(k['rto']))
        h=hw(x.get('hint') or ''); n=hw(' '.join([k['who'],k['proj'],k['rname'],q['desc'],' '.join(k['secret']).replace('\\','')]+[a+' '+b for a,b in k['rep']]))
        hs=len(h&n)/len(h) if h else 0
        if not zok and hs<1: continue
        best.append((hs*4+(3 if zok else 0)+(1 if fr==set(k['from']) else 0)-days/60-(6 if c in used and not any(y.get('case')==c and y['outcome'] in('Tabled','Denied') for y in C) else 0),c))
    best.sort(reverse=True)
    if best and best[0][0]>=2.5 and (len(best)<2 or best[0][0]-best[1][0]>.3):
        c=best[0][1]; x['case']=c
        if x['outcome'] in ('Adopted','Approved',None): used.add(c)
    else: print('NO CASE for',x['date'],x['ref'],x['title'][-60:],x.get('hint'),best[:3])
for x in items:
    c=x.get('case')
    if not c: continue
    p=LAST[c]
    for k in ('who','priv','via','rep','ac','rac','from','to'): x[k]=p[k]
    x['from']=x['from'] or []; x['place']=re.sub(r'^Request(?: originally seeking)? (?:to rezone |for )?','',p['desc'])
for c,p in LAST.items():
    r=[[x['date'],x['outcome'] or 'minutes not posted yet'+(f' (not official: a transcript of the meeting video says {x["unofficial"]["r"]})' if x.get('unofficial') else ''),x['ref'],(x.get('det') or {}).get('vote',''),x['file']] for x in sorted(C,key=lambda x:x['date']) if x.get('case')==c]
    for q in items:
        if q['ref']==c: q['council']=r; q['nocouncil']=bool(c.startswith('RZ') and not r and p['outcome'] and re.match('Approved|Recomm',p['outcome']))
# ---- plats, easements, vacations, annexations: council papers name no applicant, so look up the parcel owner
PK={}
for r in idx:
    if r['body']=='City Council':
        import glob
        f=glob.glob(f"{r['date']}_packet_*.txt")
        if f: PK[r['date']]=re.sub(r'\s+',' ',read(f[0]))
DEV=re.compile(r'\b(Townhomes|Creek|Farms|Grove|Church|School|Academy|Mix|Phase|Place|Street|Park|Subdivision|Plaza|Apartments|Hills|Boardwalk|Center)\b',re.I)
for x in items:
    if x['body']!='City Council': continue
    t=x['title']
    if (m:=re.search(r'Private Club Application For (.+)$',t)): x.update(who=re.sub(r'^The ','',m.group(1)).strip(),priv=False,via=[],rep=[]); continue
    if re.search(r'Easement Agreement With (.+?)(?: Of [A-Z]\w+,| For )',t) and x['ref'].startswith('RES'): x.update(who=re.search(r'Agreement With (.+?)(?:,? Of [A-Z]\w+,| For |$)',t).group(1).strip(' ,'),priv=False,via=[],rep=[]); continue
    if not re.search(r'\bplat\b|Vacat|Annexation|Dedication Of A',t,re.I) or 'case' in x: continue
    h=x.get('hint') or ''
    if h and DEV.search(h) and h.lower() not in t.lower(): x['title']=t+f' ({h})'
    if (x.get('det') or {}).get('council_rep'): x['rep']=[[x['det']['council_rep'],'']]
    s=PK.get(x['date'],''); pid=re.findall(r'\b\d\d-\s?\d{5}-\s?\d{3}\b',t)
    key=re.sub(r'\s+',' ',re.sub(r'(?i)^.*?plat (?:of|for) (?:lot split plat )?|,? (?:rogers|located).*$','',t)).upper().strip()
    if not pid and len(key)>4:
        i=s.find(key) if re.search(r'\bplat\b',t,re.I) else -1
        while i>=0 and not pid:                      # first parcel number printed under that ordinance
            seg=s[i:i+2500]; seg=re.split(r'ORDINANCE NO\. 26',seg)[0]
            pid=re.findall(r'\b\d\d-\s?\d{5}-\s?\d{3}\b',seg)[:1]; i=s.find(key,i+10)
    o=owner_of([p.replace(' ','') for p in pid],t)
    if o: x['own']=o
# ---- private names out of council titles
for x in items:
    if x['body']=='City Council': x.pop('hint',None)
