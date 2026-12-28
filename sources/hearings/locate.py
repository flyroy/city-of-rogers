"""Find places named in agenda text using City of Rogers GIS; US Census geocoder as fallback.
Rule: a pin only for a full number + whole street name match. Anything looser says so."""
import json,re,math,difflib,urllib.request,urllib.parse,os,time
P='https://gis.rogersar.gov/gis/rest/services/Public/PublicWebServices/MapServer/'
def get(u,data=None,tries=4):
    "the city's map server sometimes times out, so try again before giving up"
    for n in range(tries):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,data=data,headers={'User-Agent':'Mozilla/5.0'}),timeout=60))
        except Exception:
            if n==tries-1: raise
            time.sleep(15*(n+1))
SUF={'ROAD':'RD','RD':'RD','STREET':'ST','ST':'ST','DRIVE':'DR','DR':'DR','BOULEVARD':'BLVD','BLVD':'BLVD','PLACE':'PL','PL':'PL','AVENUE':'AVE','AVE':'AVE','COURT':'CT','CT':'CT','CIRCLE':'CIR','CIR':'CIR','LANE':'LN','LN':'LN','TRAIL':'TRL','TRL':'TRL','PARKWAY':'PKWY','PKWY':'PKWY','TERRACE':'TER','TER':'TER','LOOP':'LOOP','WAY':'WAY','HIGHWAY':'HWY','HWY':'HWY'}
DIR={'N':'N','S':'S','E':'E','W':'W','NORTH':'N','SOUTH':'S','EAST':'E','WEST':'W','SE':'','SW':'','NE':'','NW':''}
def key(name):
    t=re.sub(r"[.'’]",'',name.upper()).split()
    t=['MT' if w=='MOUNT' else w for w in t]
    t=[{'FIRST':'1ST','SECOND':'2ND','THIRD':'3RD','FOURTH':'4TH','FIFTH':'5TH'}.get(w,w) for w in t]
    return ''.join(t)
def split(full):
    "official 'N OLD WIRE RD' -> (dir, namekey, suffix)"
    t=re.sub(r"[.'’]",'',full.upper()).split()
    d=t.pop(0) if len(t)>1 and t[0] in 'NSEW' and len(t[0])==1 else ''
    s=''
    for i in range(len(t)-1,0,-1):
        if t[i] in SUF: s=SUF[t[i]]; t=t[:i]; break
    return d,key(' '.join(t)),s
ADDRS={}; NAMES={}
for num,full,x,y in json.load(open('addresses.json')):
    f=re.sub(r'^\s*\d+\S*\s+','',full or '')
    d,n,s=split(f)
    if n: ADDRS.setdefault((str(num),d,n),[]).append((s,x,y,full)); NAMES.setdefault((d,n),set()).add(s)
ROADS={}
for name,paths in json.load(open('roads_all.json')):
    if not name: continue
    d,n,s=split(name); ROADS.setdefault((d,n,s),[]).extend(paths)
CACHE=json.load(open('lookup_cache.json')) if os.path.exists('lookup_cache.json') else {}
def cached(k,f):
    if k not in CACHE:
        CACHE[k]=f(); json.dump(CACHE,open('lookup_cache.json','w'))
    return CACHE[k]
def census(a):
    def f():
        r=get('https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?'+urllib.parse.urlencode({'address':a+', Rogers, AR','benchmark':'Public_AR_Current','format':'json'}))
        return [[x['matchedAddress'],x['coordinates']['x'],x['coordinates']['y']] for x in r['result']['addressMatches']]
    return cached('census:'+a,f)
def metres(a,b): return math.hypot((a[0]-b[0])*89600,(a[1]-b[1])*111000)
def mean(pts): return [round(sum(p[0] for p in pts)/len(pts),5),round(sum(p[1] for p in pts)/len(pts),5)]
def poly(layer,where):
    def f():
        q={'where':where,'outFields':'OBJECTID','outSR':4326,'geometryPrecision':5,'maxAllowableOffset':0.00003,'f':'json'}
        return [r for F in get(P+f'{layer}/query?'+urllib.parse.urlencode(q)).get('features',[]) for r in F['geometry']['rings']]
    return cached(f'poly:{layer}:{where}',f)
W=r"(?:[A-Z0-9][A-Za-z0-9'’.]*)"
TYPES=r'(?:Road|Rd|Street|St|Drive|Dr|Boulevard|Blvd|Place|Pl|Loop|Avenue|Ave|Court|Ct|Circle|Cir|Way|Lane|Ln|Trail|Parkway|Pkwy|Terrace|Ter|Highway|Hwy)\b\.?'
DIRS=r'(?:(?:[NSEW]|[NS][EW]|North|South|East|West)\b\.?\s+){0,2}'
NUM=re.compile(r'(?<![$\d,.#-])\b(\d{1,5})(?:\s*(?:&|and)\s*\d{1,5})?\s+('+DIRS+r')((?:(?!and\b)'+W+r'\s+){0,3}?(?:(?!and\b)'+W+r'))\s+('+TYPES+')')
STREET=re.compile(r'\b((?:[NSEW]\b\.?|North|South|East|West)\s+)((?:'+W+r'\s+){0,3}?'+W+r')\s+('+TYPES+')')
BARE=re.compile(r"\b((?:[A-Z][a-z'’]+\s+){1,3}?)("+TYPES+')')
def dirof(s):
    for w in re.sub(r'\.','',s.upper()).split():
        if DIR.get(w): return DIR[w]
    return ''
def shown(s): return s.rstrip('.')
def Z(t,how,ll,n,hl=None): return {'t':t,'how':how,'ll':ll,'n':n,'hl':hl or []}
def numbered(m):
    num,d,name,suf=m.group(1),dirof(m.group(2)),key(m.group(3)),SUF[m.group(4).upper().rstrip('.')]
    label=shown(m.group(0))
    dirs=[d] if d else ['','N','S','E','W']
    names=[name]
    alt=difflib.get_close_matches(name,[n for (dd,n) in NAMES if dd in dirs],n=1,cutoff=0.9)
    if alt and alt[0]!=name and not any((x,name) in NAMES for x in dirs) and not name[0].isdigit(): names.append(alt[0])
    for nm in names:
        hits=[(dd,h) for dd in dirs for h in ADDRS.get((num,dd,nm),[])]
        best=[x for x in hits if x[1][0]==suf]
        note='City address point'
        if not best and len({x[1][0] for x in hits})==1: best=hits; note=f'City address point. The city lists it as {hits[0][1][3]}'
        if best and len({x[0] for x in best})==1:
            if nm!=name: note=f'City address point. The city spells it {best[0][1][3]}'
            return Z(label,'exact',mean([[h[1],h[2]] for _,h in best]),note+'.')
    d2=d; a=f'{num} {d2} {m.group(3)} {suf}'
    where="UPPER(PH_ADD)='%s'"%re.sub(r"\s+",' ',f'{num} {d} {m.group(3)} {suf}'.upper().replace('.','').replace("'",'')).strip()
    rings=poly(55,where)
    if rings: return Z(label,'parcel',mean(rings[0]),'Outline of the county parcel carrying this street address.',rings)
    for hit in census(a):
        hn,hd=hit[0].split(',')[0].split(' ',1); cd,cn,cs=split(hd)
        if hn==num and cn==name and (not d or cd==d) and cs in (suf,''):
            return Z(label,'census',[round(hit[1],5),round(hit[2],5)],'Not in the city address file. Position from the US Census address lookup, which estimates along the street.')
    near=[(abs(int(k[0])-int(num)),k[0],h) for dd in dirs for k,v in ADDRS.items() if k[1]==dd and k[2]==name and k[0].isdigit() for h in v if h[0]==suf and int(k[0])%2==int(num)%2]
    if near:
        diff,k,h=min(near,key=lambda x:x[0])
        if diff<=100: return Z(label,'approx',[h[1],h[2]],f'APPROXIMATE. {num} is not in the city or Census files; the pin is at number {k} on the same street.')
    return street(d,m.group(3),suf,label,'This number is not in the city or Census address files.')
def roads(d,name,suf):
    n=key(name); ks=[k for k in ROADS if k[1]==n and (not d or k[0]==d) and (not suf or k[2]==suf)]
    if not ks: ks=[k for k in ROADS if k[1]==n and (not d or k[0]==d)]
    return [p for k in ks for p in ROADS[k]]
def street(d,name,suf,label,why=''):
    ps=roads(d,name,suf)
    if not ps: return None
    pts=[p for path in ps for p in path]; c=mean(pts); c=min(pts,key=lambda p:metres(p,c))
    return Z(label,'street',c,(why+' ' if why else '')+'The whole street is highlighted; the record does not give an exact spot.',ps)
def corner(a,b):
    A=roads(*a); B=roads(*b)
    pa=[p for x in A for p in x]; pb=[p for x in B for p in x]
    if not pa or not pb: return None
    best=min(((metres(p,q),p,q) for p in pa for q in pb),key=lambda x:x[0])
    return mean([best[1],best[2]]) if best[0]<150 else None
def subdivisions():
    def f():
        q={'where':'1=1','outFields':'OBJECTID,NAME,CAMA_Name','returnGeometry':'false','f':'json','resultRecordCount':2000}
        out=[];off=0
        while True:
            r=get(P+'56/query?'+urllib.parse.urlencode({**q,'resultOffset':off})).get('features',[])
            out+=[x['attributes'] for x in r]; off+=len(r)
            if not r or off>=10000: return out
    return cached('subdivisions',f)
def skey(s):
    s=re.sub(r'\b(PHASE|PH)\b','PH',s.upper()); s=re.sub(r'\b(SUBDIVISION|SUB|ADDITION|ADD|ROGERS|THE)\b','',s)
    return re.sub(r'[^A-Z0-9]','',s)
def plat(seg):
    k=skey(seg); rog=[s for s in subdivisions() if (s.get('CAMA_Name') or '').endswith('-ROGERS')]
    keys=lambda s:[x for x in (skey(s.get('NAME') or ''),skey(re.sub(r'-ROGERS$','',s.get('CAMA_Name') or ''))) if x]
    hit=[s for s in rog if k in keys(s)]; note='Outline of the subdivision from the city map layer.'
    if not hit:
        base=lambda x:re.sub(r'(PH(ASE)?(\d+|I+|IV|V)|LOTS?\d.*)$','',x)
        inside={x for s in rog for x in (base(y) for y in keys(s)) if len(x)>=8 and x in k}
        if inside:
            best=max(inside,key=len); hit=[s for s in rog if best in [base(y) for y in keys(s)]]
            note='Outline of the subdivision of the same name in the city map layer. This exact phase or lot is not drawn there.'
    if not hit:
        hit=[s for s in subdivisions() if len(k)>=8 and k in [skey(re.sub(r'-[A-Z ]+$','',s.get('CAMA_Name') or ''))]]
    if not hit: return None
    rings=poly(56,'OBJECTID in (%s)'%','.join(str(s['OBJECTID']) for s in hit))
    return Z(seg,'subdivision',mean(rings[0]),note,rings) if rings else None
def locate(text):
    text=re.sub(r'\bSERVI\s+','',text); text=re.sub(r'(\d\d)-\s+(\d{5})',r'\1-\2',text)
    out=[]
    for m in NUM.finditer(text):
        if re.search(r'(?i)\b(lots?|phase|block)\s*$',text[:m.start()]): continue
        z=numbered(m)
        if z and z['t'] not in [o['t'] for o in out]: out.append(z)
    if out: return out
    for m in re.finditer(r'\b\d\d-\d{5}-\d{3}\b',text):
        rings=poly(55,f"PARCELID='{m.group(0)}'")
        if rings: out.append(Z(m.group(0),'parcel',mean(rings[0]),'Outline of this county parcel.',rings))
    if out: return out
    m=re.search(r'(?:Final|Easement) Plat (?:Of|For) (.+?)(?:, Rogers| Located| And The| \u2013| - |$)',text,re.I)
    if m:
        z=plat(m.group(1).strip(' ,'))
        if z: return [z]
    st=[(x,dirof(x.group(1)),x.group(2),SUF[x.group(3).upper().rstrip('.')]) for x in STREET.finditer(text)]
    if not st and re.search(r'(?i)intersection|corner of|abutting|between|off of',text):
        st=[(x,'',x.group(1).strip(),SUF[x.group(2).upper().rstrip('.')]) for x in BARE.finditer(text) if roads('',x.group(1).strip(),'')]
    st=[s for s in st if roads(s[1],s[2],s[3])]
    if len(st)>=2:
        c=corner(st[0][1:],st[1][1:])
        label=text[st[0][0].start():st[1][0].end()].rstrip('.')
        if c and len(label)<90 and not re.search(r'(?i)between',text[:st[0][0].start()][-40:]):
            return [Z(label,'corner',c,'Pin at the street corner; the record does not give the exact parcel.')]
    for x,d,name,suf in st:
        z=street(d,name,suf,shown(x.group(0)))
        if z and z['t'] not in [o['t'] for o in out]: out.append(z)
    return out
