"""Builds items.json (every 2026 council / Planning Commission / Board of Adjustment item).
Run:  python3 -I -c "import sys;sys.path.insert(0,'.');exec(open('parse.py').read())"   then geo.py the same way.
Planning items come from pcmin.py (minutes, incl. minutes printed inside later packets) and who.py (who is asking)."""
import json,re,difflib,os
from collections import Counter,defaultdict
from rules import TOPICS,WRONG_NUMBER,IGNORE_REPS,FIRM_OF
import pcmin as P, who as W
TODAY=open('asof.txt').read().strip() if os.path.exists('asof.txt') else '2026-12-27'
idx=json.load(open('index.json')); items=[]
def clean(s): return re.sub(r'\s+',' ',s).strip()
def read(f): return open(f,errors='ignore').read().replace('\f','\n')
ZC=r'(?<![\w.])(T\d(?:\.\d)?|HC|I-\d)(?![\w])'
def zones(s): return list(dict.fromkeys(x.upper() for x in re.findall(ZC,re.sub(r'\bt(\d)',r'T\1',s))))

# ================= Planning Commission and Board of Adjustment =================
MIN=P.all_minutes(idx); REP=P.reports(idx)
HL=json.load(open('hearinglist.json')) if os.path.exists('hearinglist.json') else {}
ag={}                                            # (date,code) -> agenda segment
for r in idx:
    if not r['body'].startswith('Planning') or not r.get('agenda_txt') or r['date']>TODAY: continue
    t=P.body(read(r['agenda_txt']))
    for c,ti,seg,i,L in P.cases(t,r['date']): ag.setdefault((r['date'],c),(ti,seg,r['agenda']))
mt={}                                            # (date,code) -> list of minutes segments
for (d,k),(t,f,s) in MIN.items():
    if d<'2026': continue
    for c,ti,seg,i,L in P.cases(t,d): mt.setdefault((d,c),[]).append((ti,seg,P.outcome(L,i,seg),f,s,k))
DIR=Counter()                                    # representative -> firm, learned from every document
def learn(reps):
    for n,f in reps:
        if n and f: DIR[(n,f)]+=1
src=defaultdict(list)                            # code -> [(date, title, request, agenda reps, owner, minutes reps)]
for (d,c) in sorted(set(ag)|set(mt)):
    ti=sg='';ar=[];ow='';mr=[];req=''
    if (d,c) in ag:
        ti,sg,_=ag[(d,c)]; ar,ow=W.from_agenda(sg); req=P.request(sg); src[c].append((d,ti,req,ar,ow,[]))
    for ti2,seg,o,f,s,k in mt.get((d,c),[]): mr=W.from_minutes(seg); src[c].append((d,ti2,P.request(seg),[],'',mr)); learn(mr)
    learn(ar)
for r in REP: r['reps']=W.split_rep(r['rep']); learn(r['reps'])
FIRMOF={}
for (n,f),k in DIR.most_common(): FIRMOF.setdefault(n,f)
FIRMOF.update(FIRM_OF)
# staff report <-> case
def words(s): return {w for w in re.findall(r'[a-z]{4,}|\d{3,5}',s.lower()) if w not in ('rezone','street','road','drive','sign','variance','request','from','zoning','district','rogers','with','unified','development','code','neighborhood','city','intensity','medium','high','case','that','acres','rural','lane','west','south','north','east','plan','common','signage')}
REPOF={}
for r in REP:
    best=(0,None)
    for (d,c) in ag:
        if d!=r['date'] or (r['type']=='Rezone')!=c.startswith('RZ') or (r['type'].startswith('Common'))!=c.startswith('SGN') or (r['type']=='Cellular Tower')!=c.startswith('SDP'): continue
        ti,sg,_=ag[(d,c)]; a=words(ti+' '+P.flat(sg)); n=words(r['name'])
        q=5*len(a&n)+len(a&words(r['text'][:700]))+(3 if set(r['to'])&set(zones(sg)) else 0)+(99 if r['code']==c else 0)
        if q>best[0]: best=(q,c)
    if best[1]: REPOF.setdefault((r['date'],best[1]),r)
CASE={}
for c,L in src.items():
    asks=[];via=[];reps=[];owner='';proj='';acres=None;to=[];frm=[]
    rs=[REPOF[k] for k in sorted(REPOF) if k[1]==c]
    for d,ti,req,ar,ow,mr in L:
        a,b,rp=W.asked(req); reps+=ar+mr+rp; owner=owner or ow; proj=proj or W.project(ti)
        for x,isb in ((b,1),(a,0)):
            if not x: continue
            z=re.match(r'^(.*?),? of ([A-Z].*)$',x) if W.is_person(x.split(' of ')[0]) and not re.match('City of',x) else None
            o=re.match(r'^(.*?), owner of (.*)$',x)
            if o and isb: asks.append((3,f'{o.group(2)} ({o.group(1)})')); continue
            if o: reps.append((W.person(o.group(1)),W.firm(o.group(2)))); continue
            if z: reps.append((W.person(z.group(1)),W.firm(z.group(2)))); continue
            n=W.clean(x)
            if not isb and W.person(n) in FIRMOF and n not in proj: reps.append((W.person(n),FIRMOF[W.person(n)])); continue
            if isb: asks.append((3,n))
            elif b: via.append(n)
            else: asks.append((2,n))
        m=re.search(r'rezone (?:a combined |approximately |±)*([\d.]+)[ -]acre',req) or re.match(r'±?([\d.]+) acres\b(?! surr)',ti)
        if m and not acres and ti.count(' acre')<2: acres=float(m.group(1))
        z=re.search(r'from\s+(?:the )?(.*?) to (?:the |a mix)?(.*)',req)
        if z and not to: frm,to=zones(z.group(1)),zones(z.group(2).split('STAFF')[0])
    for r in rs: reps+=r['reps']
    reps=[(n,FIRMOF.get(n) or f) for n,f in reps if (c,n) not in IGNORE_REPS and (c,f) not in IGNORE_REPS or n and (c,n) not in IGNORE_REPS]
    asks.sort(key=lambda x:-x[0]); ask=asks[0][1] if asks else ''
    others=[n for _,n in asks[1:] if n!=ask and not W.is_person(n)]
    if asks and asks[0][0]==2 and proj and W.is_person(ask) and not W.private(c,ask,acres or 0,to) and proj.split()[0] not in ask and not (proj in ask): pass
    if not ask: ask=proj or next((f for n,f in reps if f),'') or owner
    ask=W.firm(ask)
    ra=float(rs[0]['ac']) if rs and rs[0].get('ac') else None
    pv=W.private(c,ask,acres or ra or 0,to)
    if owner and not pv and W.is_person(owner) and owner.split()[-1] not in ask and not W.private(c,owner,acres or ra or 0,to): reps.append((W.person(owner),''))
    reps=W.merge(reps)
    if pv:
        sur={w for n in [ask,owner,proj]+[x for _,x in asks] for w in re.findall(r"[A-Z][a-z]{3,}",n)}
        reps=[('' if n and sur&set(re.findall(r'[A-Z][a-z]{3,}',n)) else n,f) for n,f in reps]; reps=[x for x in reps if x[0] or x[1]]
        reps=[x for i,x in enumerate(reps) if x[0] or not any(x[1]==y[1] and y[0] for y in reps)]
        from rules import BUSINESS_PEOPLE
        reps=[(n,f) for n,f in reps if f or n in BUSINESS_PEOPLE or not W.is_person(n)]
    names=sorted({re.escape(w) for w in ([ask,owner]+[x for _,x in asks] if pv else []) if w},key=len,reverse=True)
    if any('City of Rogers' in (r['rep'] or '') for r in rs): via,ask=[ask],'City of Rogers'
    V=[W.firm(x) for x in dict.fromkeys(via+(others if any(k==3 for k,_ in asks)==False else []))]
    V=[v for v in dict.fromkeys(V) if v!=ask and v.lower() not in ask.lower() and ask.lower() not in v.lower() and v not in [n for n,_ in reps] and v not in [f for _,f in reps] and not (W.is_person(v) and (pv or v in FIRMOF))]
    CASE[c]={'who':'Property owner (private individual)' if pv else ask,'priv':pv,'via':V,'rep':[list(x) for x in reps if x[0]!=ask and (x[0] or not W.same(x[1],ask))],'proj':'' if pv else proj,'ac':acres,'rac':ra,'from':frm,'to':to,'secret':names,'rto':rs[0]['to'] if rs else [],'rname':rs[0]['name'] if rs else ''}
def tidy(c,d):
    d=re.sub(r'\s*\(Case\s*#?\s*[:;]?\s*[A-Z]+\d\d-\d+\)','',d)
    d=re.split(r'\s+(?:STAFF|OWNER|REPRESENTED)\b',d)[0]
    d=re.sub(r'^A request (?!to |originally)(?:by )?.+?(?:,? on behalf of .+?)?(?:\s\([^)]*\))?,?\s(?=(?:to (?:rezone|construct|allow)|for (?:a|an|variances?)\b|rezone\b))','Request ',d)
    d=re.sub(r'^Requesting a variance','Request for a variance',d); d=re.sub(r'^A request (to|originally)',r'Request \1',d)
    d=re.sub(r'^A request by Urban Thread (?=739)','Request to rezone ',d)
    d=re.sub(r'(?<=[a-z)]\.) (?:[^.]|\.(?! [A-Z])|(?<= [A-Z])\.)*?(?:appeared on behalf|represented the|removed from the consent|item was tabled)[^.]*(?:\.(?! )[^.]*)*\.?.*$','',d)
    d=re.split(r'(?<=[a-z])\.? (?=The property (?:is|at) )',d)[0]
    if c.startswith('RZ'): d=re.sub(r'(zoning districts?)\. .*$',r'\1.',d)
    return clean(re.sub(r'\s*\((?:TABLED [^)]*|Case[^)]*)\)','',d))
def place(ti):
    return '' if W.project(ti) else re.sub(r'^At ','',re.sub(r'\s*\((?:tabled|APPLICANT)[^)]*\)?.*$','',ti)).strip()
for (d,c) in sorted(set(ag)|set(mt)):
    A=ag.get((d,c)); M=mt.get((d,c),[]); K=CASE[c]
    ti=next((x for x in [A[0] if A else '']+[m[0] for m in M] if x),''); body='Planning Commission / Board of Adjustment'
    ra=tidy(c,P.request(A[1])) if A else ''; rm=max((tidy(c,P.request(m[1])) for m in M),key=len,default='')
    desc=rm if len(rm)>len(ra)*1.15 or not ra else ra
    pl=place(ti); ab=lambda z:{re.sub(r'^(road|street|drive|parkway|pkwy|rd|st|dr|boulevard|blvd)$','',w) for w in re.findall(r'[a-z]{3,}|\d+(?:\.\d+)?',z.lower())}-{'','the','acres'}
    if pl and len(ab(pl)&ab(desc))>=.7*len(ab(pl)): pl=''
    if pl and pl.lower()[:14] not in desc.lower() and pl.split(',')[0][:9] not in desc: desc=(desc.rstrip('.')+f' ({pl}).') if desc else pl
    x={'date':d,'body':body,'ref':c,'title':'','desc':desc,'outcome':None,'src':'agenda','file':A[2] if A else None,'srcname':'Agenda'}
    if M:
        ti2,seg,o,f,s,k=M[-1]; x.update(src='minutes',file=f,srcname=s,outcome=o)
        D=P.details(seg)
        if D.get('consent') and D.get('pub')!=[0,0,0]: D.pop('pub',None)
        x['det']={k:v for k,v in D.items() if v not in (None,False)}
    h=HL.get(c)
    if not x['outcome'] and h and h.get('outcome') and h['date']==d: x.update(outcome=h['outcome'],src='hearing list',srcname='City hearing list',url='https://www.rogersar.gov/1181/Public-Hearing-Items')
    r=REPOF.get((d,c)); x['report']=None
    if r:
        f=next((q['agenda_packet'] for q in idx if q.get('agenda_packet') and q['date']==d and q['body'].startswith('Planning')),r['file']); x['report']=f
        x['pids']=list(dict.fromkeys(re.findall(r'\b\d\d-\d{5}-\d{3}\b',r['text'])))[:8]
        if r.get('staff'): x.setdefault('det',{}).setdefault('staff',{'approval':'approval','denial':'denial','consideration':'no yes or no; asked for the request to be considered'}[r['staff']])
    x.update({k:K[k] for k in ('who','priv','via','rep','ac','rac','from','to')}); x['proj']=K['proj'] or ('' if K['priv'] else K['rname'])
    n=[]
    if c.startswith('RZ') and K['rto'] and K['to'] and set(K['rto'])!=set(K['to']) and r and r['date']==min(q for q,z in REPOF if z==c): n.append(f"The agenda and minutes say {', '.join(K['to'])}; the staff report says {', '.join(K['rto'])}.")
    if K['ac'] and K['rac'] and abs(K['ac']-K['rac'])/max(K['ac'],K['rac'])>.03: n.append(f"The agenda says {K['ac']:g} acres; the staff report says {K['rac']:g}.")
    if r and re.search('city.initiated',r['text']): n.append('The staff report calls this a city-initiated rezoning.')
    for (bad,dd),good in WRONG_NUMBER.items():
        if good==c and dd==d: n.append(f'The agenda printed this case as {bad}.')
    x['notes']=n; items.append(x)

# ================= City Council =================
def council_min(r,f):
    t=read(f); out=[]
    parts=re.split(r'\(Agenda\s+Item\s*#?\s*\d+\.?\)',t)[1:]
    for p in parts:
        whole=p
        p=re.split(r'\n\s*(?:OLD\s+BUSINESS|NEW\s+BUSINESS|APPOINTMENTS|ANNOUNCEMENTS|ATTEST|PUBLIC FORUM)\b',p)[0]
        L=p.split('\n')
        cuts=[m.start() for l in L if (m:=re.search(r'The\s+(ordinance|resolution)\s+(?:was|introduced|\s)',l)) and m.start()>15]
        if not cuts: print('SKIPPED BLOCK',r['date'],clean(p)[:120]); continue
        cut=cuts[0]-1; left=[];right=[]
        for l in L:
            if re.search(r'RCCM|^\s*PAGE|PAGE\s+\d{3,}',l): continue
            ind=len(l)-len(l.lstrip())
            if ind<cut-6: left.append(l[:cut].strip()); right.append(l[cut:].strip())
            else: right.append(l.strip())
        title=clean(' '.join(left)); rt=clean(' '.join(right)); raw=clean(p)
        m=re.search(r'\b(RES|ORD)\b\.?\s*#?\s*([R]?\d\d-(?:\d{2,3})?)?',title)
        if not m: print('NO REF',r['date'],title[:90]); continue
        num=m.group(2) or ''
        if num and not re.search(r'-\d',num):                      # "R26-" on one line, "104" at the start of the next
            z=next((q for l in left[1:6] if (q:=re.match(r'^\W*(?:\w{1,2}\s+)?(\d{2,3})\b\s+\D',l))),None)
            z=z or re.search(r'(?:R26-|#26-)\W*(\d{2,3})\b',' '.join(left)[:60])
            num=num+z.group(1) if z else ''
        if not num and (z:=re.search(r'#?\s*(R?26-\d{2,3})\b',title[:70])): num=z.group(1); title=title.replace(z.group(0),' ',1)
        ref=(m.group(1)+' '+num).strip(' -')
        title=clean(re.sub(r'\b(RES|ORD)\b\.?\s*(Re:)?\s*#?\s*([R]?\d\d-[\d_]*)?',' ',title,count=1))
        o=re.search(r'(?:ordinance|resolution|appeal|item)\s+(?:is|was|has been)\s+(adopted|approved|denied|tabled|defeated|withdrawn|pulled)',rt,re.I)
        o=o.group(1).capitalize() if o else ('Tabled' if re.search(r'to table\b',rt,re.I) else None)
        if not o and (z:=re.search(r'No action taken[^.]*\.',rt)): o='No action taken'
        if not o and re.search(r'(?:resolution|ordinance) is\s+dissolved',rt): o='Dropped (council voted to take no action)'
        if not o and re.search(r'(?:Voice vote|Roll call)\s*:\s*Unanimous',raw,re.I) and (z:=re.search(r'\b(adopted|[a4]pproved|denied|tabled)\b\W*(?:\S+\W*){0,3}$|(?:The (?:resolution|ordinance) is.{0,80}?)\b(adopted|[a4]pproved|denied|tabled)\b',raw,re.I)): o=(z.group(1) or z.group(2)).replace('4p','ap').capitalize()
        det={}
        q=re.search(r'Roll\s+call:\s*([^.]*?)\s*[-–—]+\s*(Yes|No)\.\s*([^.]*?)\s*[-–—]+\s*(Yes|No)\.',rt,re.I)
        if q:
            n=lambda s:len([w for w in re.split(r',| and ',s) if w.strip()])
            v={q.group(2).lower():n(q.group(1)),q.group(4).lower():n(q.group(3))}
            if set(v)=={'yes','no'}: det['vote']=f"{v['yes']}–{v['no']}"
        elif re.search(r'(?:Roll\s+call|Voice\s+vote)\s*:\s*Unanimous',rt+' '+raw,re.I): det['vote']='unanimous'
        if (q:=re.search(r'recognized (?:Representative|Developer) (?:Mr\. )?([A-Z][a-z]+ [A-Z][a-z]+)',rt)): det['council_rep']=q.group(1)
        out.append({'date':r['date'],'body':'City Council','ref':ref,'title':title,'desc':'','outcome':o or 'See minutes','det':det})
    return out
VOC=re.compile(r'(?:(?:Public|Safety|Works|Committee|Finance|Transportation|Resources?|and|&|Policy|Community|Environment|Welfare|Services)(?:\s+|$))+',re.I)
def tail(l,lo):
    "start of the committee name printed in the right-hand column, or None"
    for m in re.finditer(r'\S+',l):
        if m.start()>=lo and VOC.fullmatch(l[m.start():].rstrip()+' '): return m.start()
def council_ag(r,f):
    t=read(f); m=re.search(r'ROGERS CITY COUNCIL\s+\*?\s*(?:AMENDED|SPECIAL)?\s*\*?\s*AGENDA',t)
    if not m: print('NO AGENDA HEAD',r['date']); return []
    t=t[m.end():]; t=re.split(r'\n\s*(?:APPOINTMENTS|ANNOUNCEMENTS)',t)[0]
    b=re.search(r'REPORTS OF BOARDS[^\n]*',t); t=t[b.end():] if b else t          # skips the list of public hearings, which repeats items
    xs=sorted(p for l in t.split('\n') if (p:=tail(l,30)) and re.search(r'\s{2,}$',l[:p])); X=xs[len(xs)//2] if xs else 999
    out=[]
    for p in re.split(r'\n\s*(?=\d{1,2}\.\s+(?:ORD|RES|An Ordinance|A Resolution)\b)',t)[1:]:
        p=re.split(r'\n\s*(?:OLD BUSINESS|NEW BUSINESS|CONSENT|PUBLIC HEARING)',p)[0]; L=[]
        for l in p.split('\n'):
            if re.search(r'RCCM|PAGE|Page \d+ of',l): continue
            c=tail(l,X-7); L.append(l[:c] if c is not None else l)
        title=clean(' '.join(L))
        m=re.match(r'\d+\.\s+(ORD|RES|An Ordinance|A Resolution)\.?\s*(Re:)?\s*#?\s*([R]?\d\d-[\d_]+)?\s*(.*)',title)
        if not m: continue
        out.append({'date':r['date'],'body':'City Council','ref':({'An Ordinance':'ORD','A Resolution':'RES'}.get(m.group(1),m.group(1))+' '+(m.group(3) or '')).strip(' _'),'title':clean(re.sub(r'\b(?:FINANCE|COMMITTEE|COMMUNITY|ENVIRONMENT|TRANSPORTATION|WELFARE|RESOURCES|POLICY|PUBLIC|WORKS|SAFETY|SERVICES)\b(?: (?:&|AND)(?= ))?',' ',re.sub(r'^Re\.? ','',m.group(4)))),'desc':'','outcome':None})
    return out
def norm(z): return re.sub(r'[^a-z0-9 ]','',z.lower())
def digits(z): return set(re.findall(r'\d{2,}',z.replace(',','')))
UN=json.load(open('unofficial.json')) if os.path.exists('unofficial.json') else {}
for r in idx:
    if r['body']!='City Council' or r['date']>TODAY: continue
    A=council_ag(r,r['agenda_txt']) if r.get('agenda_txt') else []
    if r.get('minutes_txt'):
        got=council_min(r,r['minutes_txt'])
        # The agenda has clean text; the minutes are often scans. Use the agenda wording of the SAME meeting only, one to one.
        pairs=sorted(((difflib.SequenceMatcher(None,norm(m['title']),norm(a['title']),autojunk=False).ratio()+(.1 if digits(m['title'])&digits(a['title']) else 0)-(.3 if digits(m['title']) and digits(a['title']) and not digits(m['title'])&digits(a['title']) else 0),i,j) for i,m in enumerate(got) for j,a in enumerate(A)),reverse=True)
        um={};ua={}
        for q,i,j in pairs:
            if i in um or j in ua or q<.62: continue
            um[i]=j;ua[j]=i
        for i,m in enumerate(got):
            m.update(src='minutes',file=r['minutes'],srcname='Minutes')
            if i in um: m['title']=A[um[i]]['title']
            else: m['title']=re.sub(r'\bgD 103 |(?<=City )104 |__ | \| |^\W+|\s+[a-zA-Z©+()]{1,2}\)?$',' ',m['title']).strip(); m['notes']=['Wording from the minutes; no matching line on the agenda.'] 
        # The minutes sometimes print another item's text in a slot (copy error); say so instead of listing two half-records.
        for i,m in enumerate(got):
            if i in um or not A: continue
            np=lambda z:norm(re.sub(r'\([^)]*\)|;.*$','',z))
            twin=max((difflib.SequenceMatcher(None,np(m['title']),np(o['title']),autojunk=False).ratio() for o in [z for z in got if z is not m]+[z for z in items if z['body']=='City Council' and z['date']>=r['date'][:5]+'01']),default=0)
            j=next((j for j in range(len(A)) if j not in ua and abs(j-i)<=2),None)
            if j is not None and twin>.9: m['notes']=[f"The minutes print this wording at a spot where the agenda lists: “{A[j]['title']}”. The city's record may contain a copy error."]; ua[j]=i
        # on the agenda but not in the minutes
        for j,a in enumerate(A):
            if j not in ua: a.update(src='agenda',file=r['agenda'],srcname='Agenda',outcome='On the agenda; not in the minutes'); got.append(a)
    else:
        got=A
        for a in got:
            a.update(src='agenda',file=r['agenda'],srcname='Agenda')
            u=next((u for u in UN.get(r['date'],{}).get('items',[]) if difflib.SequenceMatcher(None,norm(u['title']),norm(a['title']),autojunk=False).ratio()>.8 and digits(u['title'])==digits(a['title'])),None)
            if u: a['unofficial']={'r':u['result'],'u':UN[r['date']]['url']}
    for x in got:
        t=re.split(r';\s*(?:Providing\s+For|And For Other|The Dedication|Directing Notice)',x['title'])[0]
        h=re.search(r'\(([^()]{2,40})\)?\s*(?:\(\d\d-\d+-\d+\)\s*)?;?\s*$',x['title']) or re.search(r'\s[–-]\s([A-Z][^–]{2,30})$',x['title'])
        if re.search(r're-?zon|\bplat\b',t,re.I):
            x['hint']=clean(h.group(1)) if h else ''
            t=re.sub(r'\s*\([^()]*\)?\s*(?:\(\d\d-\d+-\d+\)\s*)?$','',t); t=re.sub(r'\s[–-]\s(?!Utilities)[A-Z][^–]{2,30}$','',t)
        t=re.sub(r'\s+(?:AND|&)$','',t)
        if x.get('hint'): t=re.sub(r'\s*\([^()]*\)$','',t)
        t=re.sub(r'^(?:An? )?(?:Ordinance|Resolution) (?=Accepting|Amending|Authorizing|Approving|Adopting)','',t)
        x['title']=re.split(r',?\s+(?:Owned By|Belonging To'+('|Property Of' if re.search('lien',t,re.I) else '')+r')\b',t.strip(' ;,_'),flags=re.I)[0].strip(' ;,_–-')
        v=x.get('det',{}).get('vote','')
        if x['outcome']=='Denied' and re.match(r'\d+–\d+$',v) and int(v.split('–')[0])>int(v.split('–')[1]): x.setdefault('notes',[]).append(f"The minutes record {v.split('–')[0]} yes and {v.split('–')[1]} no, and say the ordinance was denied. They do not explain why.")
        x['file']=x.get('file')
    items+=got
for x in items:
    s=x['ref']+' '+x['title']+' '+x['desc']
    x['topic']=next(n for n,p in TOPICS if re.search(p,s,re.I))
exec(open('link.py').read())
dup=Counter((x['date'],x['ref']) for x in items if re.search(r'\d',x['ref']) and x['body']=='City Council')
for x in items:
    if dup[(x['date'],x['ref'])]>1 and x['body']=='City Council': x.setdefault('notes',[]).append('The minutes print this number for two different items.')
json.dump(items,open('items.json','w'),indent=1)
print(len(items),Counter(x['topic'] for x in items)); print(Counter(x['outcome'] for x in items)); print(Counter((x['date'],x['src']) for x in items if not x['outcome']))
