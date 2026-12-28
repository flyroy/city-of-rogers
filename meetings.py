# Meetings tab. Data: sources/hearings/items.json (see PLAN.md for the monthly steps).
import json,re,html,os
from collections import Counter,defaultdict
e=html.escape
H='sources/hearings/'
PORTAL='https://rogersar.portal.civicclerk.com/'; HLURL='https://www.rogersar.gov/1181/Public-Hearing-Items'
MON=['','Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
def dm(d): return f'{int(d[8:])} {MON[int(d[5:7])]}'
def dmy(d): return dm(d)+' '+d[:4]
def many(n,s): return f'{n} {s}'+('' if n==1 else 's')
def grouped(x):
    "representatives, one entry per firm: [['Ali Karr and Kris Gifford','Crafton Tull']]"
    G={}
    for p,f in x.get('rep') or []: G.setdefault(f or p,[f,[]])[1].append(p)
    out=[]
    for k,(f,L) in G.items():
        L=[p for p in L if p]; out.append([(', '.join(L[:-1])+' and ' if len(L)>1 else '')+(L[-1] if L else ''),f])
    return out
def reps(x): return [p+(', '+f if p and f else f) for p,f in grouped(x)]
def load(): return json.load(open(H+'items.json'))
def acres(x):
    a=x.get('ac') or x.get('rac'); return f'{a:g} acre'+('' if a==1 else 's') if a else ''
def spoke(p):
    if not p: return ''
    f,a,o=p
    if not f+a+o: return 'nobody spoke at the hearing'
    return 'spoke at the hearing: '+', '.join(q for q in (f'{f} in favor' if f else '',f'{a} against or with concerns' if a else '',f'{o} with questions' if o else '') if q)
def facts(x,variance=False):
    "one compact line: zones, land, staff view, speakers"
    d=x.get('det') or {}; L=[]
    if x.get('to') and not variance and x['body'].startswith('Planning'): L.append((', '.join(x['from'])+' → ' if x.get('from') else 'to ')+', '.join(x['to']))
    if acres(x) and not variance: L.append(acres(x))
    if x['body'].startswith('Planning'):
        if d.get('staff') and not variance: L.append('staff recommended '+d['staff'] if not d['staff'].startswith('no yes') else 'staff asked for it to be considered, without a yes or no'+(', and suggested conditions' if 'conditions' in d['staff'] else ''))
        if d.get('pub'): L.append(spoke(d['pub']))
        if d.get('consent') and x['src']=='minutes' and (x['outcome'] or '').startswith('Approved'): L.append('passed as part of a group with no separate discussion (consent agenda)')
    s=' · '.join(L); return s[:1].upper()+s[1:] if s and not re.match(r'(T\d|HC|I-)',s) else s
def result(x):
    o=x['outcome'] or 'Minutes not posted'; d=x.get('det') or {}
    if x['ref'].startswith('RZ') and o.startswith('Approved'): o=o.replace('Approved','Recommended to City Council',1)
    if d.get('vote') and not d.get('consent') and x['outcome'] and not o.startswith(('On the','No action','Dropped')): o+=', '+(d['vote'] if d['vote'].startswith('unan') else 'vote '+d['vote'])
    return o
PLAIN=re.compile(r'^(approve[d]?|recommend)?\s*(the )?(rezone |variance |variances )?(request|as presented|the request as presented|variance as presented|Common Sign(age)? Plan as presented|rezone as presented|consent agenda.*|rezone request as presented to City Council|request as presented to City Council|rezone request to City Council for approval)( as presented)?$',re.I)
def motion(x):
    m=(x.get('det') or {}).get('motion','')
    m=re.sub(r'\s*The applicant agreed.*$','',m)
    return '' if not m or PLAIN.match(m) or re.match(r'table|deny',m) else m
def council(x):
    if x.get('nocouncil'): return ['City Council: no vote found yet in agendas or minutes']
    return [f"City Council, {dmy(d)}: {o}"+(f", {v if v.startswith('unan') else 'vote '+v}" if v else '')+(f' ({r.replace("ORD","Ordinance")})' if r!='ORD' else '') for d,o,r,v,f in x.get('council') or []]
def asof():
    import datetime,os
    d=open(H+'asof.txt').read().strip() if os.path.exists(H+'asof.txt') else '2026-12-27'
    d=datetime.date.fromisoformat(d); return f'{d.day} {d:%B %Y}'
def keys(x):
    k=[x['who']] if x.get('who') else []
    k+=x.get('via') or []; k+=[f or p for p,f in x.get('rep') or []]
    return list(dict.fromkeys(k))
def build(a,F,table):
    I=load(); zones=json.load(open(H+'zones.json')); roads=json.load(open(H+'roads_all.json'))
    ns={}; exec(open(H+'variances.py').read(),ns); V=ns['V']; exec(open(H+'requests.py').read(),ns); R=ns['R']
    HL=json.load(open(H+'hearinglist.json')); U=lambda f:f if isinstance(f,str) else F(f)
    today=max(max(x['date'] for x in I),(open(H+'asof.txt').read().strip() if __import__('os').path.exists(H+'asof.txt') else '')); rows=[]; addr={}
    WHO=defaultdict(set); REP=defaultdict(set); OWN=defaultdict(set)
    for x in sorted(I,key=lambda x:(x['date'],x['ref']),reverse=True):
        pc=x['body'].startswith('Planning'); case=x.get('case') or (x['ref'] if pc else x['date']+x['ref']+x['title'])
        text=x['desc'] if pc and x['desc'] else x['title'] or x['desc']
        if x.get('place'): text='Rezone '+x['place']
        text=re.sub(r'(\d\d)- (\d{5})',r'\1-\2',text); text=re.sub(r'\bintensity\b','Intensity',re.sub(r'(High|Low|Medium)- ',r'\1-',text)); text=re.sub(r'\bt(\d\.\d)',r'T\1',text)
        for z in x['addr']: addr[z['t']]=z
        var=x['ref'].startswith('VAR')
        r={'d':x['date'],'b':'Planning' if pc else 'Council','r':x['ref'].rstrip(' -'),'t':text,'o':result(x),'c':x['topic'],'u':x.get('url') or U(x['file']),'s':x.get('srcname') or 'Agenda'}
        extra=[z['t'] for z in x['addr'] if z['t'] not in text]
        if extra: r['pl']=extra[:6]
        if x.get('who'):
            r['w']=x['who']; WHO[x['who']].add(case)
            if x.get('via'): r['y']=x['via']
        if x.get('rep'):
            r['p']=grouped(x)
            for k in keys(x)[1 if x.get('who') else 0:]:
                if k!=x.get('who'): REP[k].add(case)
        k=keys(x)
        if x.get('own'):
            o=x['own']; r['ow']=(' and '.join(o['n'])+(' and a private individual' if o['p'] and o['n'] else '')) or 'a private individual'; k+=o['n']
            for n in o['n']: OWN[n].add(case)
        if k: r['k']=k
        kid=x.get('case') or x['ref']
        if kid in R: r['f']=R[kid]
        fa=facts(x,var)
        if fa: r['h']=fa
        if motion(x) and not var: r['m']=motion(x)
        if x.get('notes'): r['n']=x['notes']
        if pc and council(x): r['cl']=council(x)
        if x.get('case'): r['cs']=x['case']
        if x.get('unofficial'): r['uo']=[x['unofficial']['r'],x['unofficial']['u']]
        rows.append(r)
    P={x['ref']:x for x in sorted(I,key=lambda x:x['date']) if x['body'].startswith('Planning')}
    for r in rows:
        if not r['r'].startswith('VAR'): continue
        for x in V:
            if x['c']==r['r'] and r['d'] in x['d']: r['v']={'w':x['w'],'a':x['a'],'s':x['s'],'r':x['r'],'u':U(x['f']),'k':x['k']}
    def asks(x):
        if not x or not x.get('who'): return ''
        s=e(x['who'])+(' (request made by '+e(', '.join(x['via']))+')' if x.get('via') else '')
        return s+('; represented by '+e('; '.join(reps(x))) if x.get('rep') else '')
    build.asks=asks
    def what(x):
        "plain-language line(s) for a planning case"
        v=[q for y in V if y['c']==x['ref'] and x['date'] in y['d'] for q in y['a']]
        return v or ([R[x['ref']]] if x['ref'] in R else [])
    build.what=what
    vh=f'<h2>Variances since January 2026: who asked, and for what ({len({x["c"] for x in V})})</h2><p class="note">A variance is permission to break a specific rule in the development code. Written in plain language from city minutes, agendas and agenda packets; open the source for exact wording.</p>'
    for x in sorted(V,key=lambda x:x['d'][-1],reverse=True):
        p=P.get(x['c']); w=(p or {}).get('who','')
        vh+=f'<details><summary>{e(w)+": " if w and not p["priv"] else ""}{x["w"]}. {x["r"]}</summary><p><b>Asking:</b> {asks(p)}</p><p class="addrs">{x["c"]}, {x["d"][-1]}, {x["w"]}</p><ul>'+''.join(f'<li class="addrs">{q}</li>' for q in x['a'])+f'</ul><p class="addrs"><b>Staff:</b> {x["s"]}</p><p><b>Result:</b> {x["r"]} {a(U(x["f"]),x["k"])}</p></details>'
    build.variances=vh
    last=P.values()
    open_=[x for x in last if x['outcome']=='Tabled']
    nom=[x for x in I if not x['outcome']]
    # ---- coming up
    S='https://www.rogersar.gov/DocumentCenter/View/46975/2027-Public-Hearing-Schedule'
    h='<h2>Coming up</h2>'
    nxt=[(v['date'],k,v) for k,v in HL.items() if v['date']>today and not v['outcome']]
    if nxt: h+='<p>Cases the city lists for the next hearings ('+a(HLURL,'city hearing list')+'). Checked '+asof()+'.</p>'+table(['Hearing','Case','Where','Before'],[[dmy(d),e(v['name'].replace('Telsa','Tesla'))+f'<br><small>{k}</small>','<span class="addrs">'+e(v['place'])+'</span>',e(v['body'])] for d,k,v in sorted(nxt)],'wrap')
    h+='<details><summary>Scheduled meeting dates, January to April 2027</summary>'+table(['Planning Commission / Board of Adjustment','City Council hearing'],[['5 Jan 2027','12 Jan 2027*'],['2 Feb 2027','9 Feb 2027'],['16 Feb 2027','23 Feb 2027'],['2 Mar 2027','9 Mar 2027'],['16 Mar 2027','23 Mar 2027'],['6 Apr 2027','13 Apr 2027'],['20 Apr 2027','27 Apr 2027']])
    h+='<p class="note">* Worked out from the second-and-fourth-Tuesday rule, not from a posted schedule. 5 January is from the city meeting calendar; later dates are from the '+a(S,'2027 public hearing schedule')+'. New agendas appear on the '+a(PORTAL,'meeting portal')+'.</p></details>'
    h+='<p>Also pending with no hearing date: 2026 changes to the Future Land Use Map, Master Street Plan and development code ('+a('https://www.rogersar.gov/1594/Planning-Projects-and-Reports','city page')+').</p>'
    if open_: h+='<h3>Tabled and not heard again in these records</h3><ul>'+''.join(f'<li class="addrs">{dmy(x["date"])}: {x["ref"]}, {e(x["who"])}. {e(x["desc"])}</li>' for x in open_)+'</ul>'
    # ---- what is still missing, by meeting
    if nom:
        c=Counter((x['date'],x['body']) for x in nom); un=Counter(x['date'] for x in nom if x.get('unofficial'))
        ag={}
        for r in json.load(open(H+'index.json')):
            if r['body']=='City Council' and r.get('agenda_txt'):
                t=open(H+r['agenda_txt'],errors='ignore').read()
                for m in re.finditer(r'\n\s*\d+\.\s+([A-Z][a-z]+) (\d+), (\d{4}) Minutes',t): ag[(MON.index(m.group(1)[:3]),int(m.group(2)))]=r['date']
        h+=f'<h3>Minutes not posted yet ({len(nom)} items)</h3><p class="note">The city posts minutes some time after the next meeting approves them. Planning results also appear earlier, inside the next agenda packet, and are already included here.</p><ul>'
        for (d,b),n in sorted(c.items()):
            z=ag.get((int(d[5:7]),int(d[8:])))
            h+=f'<li>{b}, {dmy(d)}: {many(n,"item")}. '+(f'These minutes were on the {dm(z)} agenda for approval, but are not on the portal.' if z else 'No later agenda has been posted, so these minutes have not come up for approval yet.')+(f' An unofficial result is shown for {un[d]} of them.' if un[d] else '')+'</li>'
        h+='</ul>'
    # ---- who is asking
    def opts(D): return ''.join(f'<option value="{e(k,True)}">{e(k)} ({len(v)})</option>' for k,v in sorted(D.items(),key=lambda t:(-len(t[1]),t[0].lower())))
    def chips(D,n=99): return '<p class="chips">'+' '.join(f'<button type="button" class="who" data-w="{e(k,True)}">{e(k)}&nbsp;({len(v)})</button>' for k,v in sorted(D.items(),key=lambda t:(-len(t[1]),t[0].lower()))[:n])+'</p>'
    firms={k:v for k,v in REP.items() if k not in WHO}
    h+='<h2>Who is asking</h2><p class="note">The people, companies and institutions behind the planning requests since January 2026, from agendas, minutes and staff reports. The number is how many separate requests. Tap a name to see them. People asking about their own home are shown as “Property owner (private individual)”.</p>'
    h+=f'<details open><summary>Represent applicants in two or more requests</summary>{chips({k:v for k,v in firms.items() if len(v)>1})}</details><details><summary>Represent an applicant once ({sum(len(v)==1 for v in firms.values())})</summary>{chips({k:v for k,v in firms.items() if len(v)==1})}</details><details><summary>Applicants ({len(WHO)})</summary>{chips(WHO)}</details><details><summary>Owners of land being platted ({len(OWN)})</summary><p class="note">Council papers for plats name no applicant. These are the parcel owners in the county parcel layer.</p>{chips(OWN)}</details>'
    h+='<h2 id="items">Agenda items by topic, since January 2026</h2><p class="note">City Council and Planning Commission / Board of Adjustment, since January 2026. Topics are assigned by keyword rules, so check the linked document if an item matters to you. Some text was read from scans. Tap an underlined address for a map, or a name to see everything they asked for.</p>'
    h+='<div class="filters"><input id="q" type="search" placeholder="Search street, name, firm, word or case number" aria-label="Search"><select id="fw" aria-label="Who is asking"><option value="">Everyone who is asking</option><optgroup label="Firms and representatives">'+opts(firms)+'</optgroup><optgroup label="Applicants">'+opts(WHO)+'</optgroup><optgroup label="Owners of platted land">'+opts({k:v for k,v in OWN.items() if k not in WHO and k not in firms})+'</optgroup></select><select id="fb" aria-label="Body"><option value="">Council and Planning</option><option value="Council">City Council</option><option value="Planning">Planning / Adjustment</option></select><label><input type="checkbox" id="fm"> Only items without minutes</label></div><p class="note" id="count"></p><div id="list"></div>'
    build.stats={'items':len(I),'nominutes':len(nom),'unofficial':sum(1 for x in nom if x.get('unofficial')),'planning':sum(x['body'].startswith('Planning') for x in I),'planning_who':sum(bool(x['body'].startswith('Planning') and x.get('who')) for x in I),'council_who':sum(bool(x['body']=='City Council' and x.get('who')) for x in I),'owner':sum(bool(x.get('own')) for x in I),'applicants':len(WHO),'firms':len(firms)}
    def inside(p,rings):
        c=False
        for r in rings:
            for (x1,y1),(x2,y2) in zip(r,r[1:]+r[:1]):
                if (y1>p[1])!=(y2>p[1]) and p[0]<(x2-x1)*(p[1]-y1)/(y2-y1)+x1: c=not c
        return c
    places={}; boxes=[]
    for v in [v for v in HL.values() if v['date']>today]:     # map links for the coming hearings
        for z in build.extra.get(v['place'],[]): addr.setdefault(z['t'],z)
    for t,z in addr.items():
        lon,lat=z['ll']
        zone=None if z['how'] in ('street','corner') else next((c for c,rs in zones.items() if inside(z['ll'],rs)),None)
        places[t]={'p':z['ll'],'h':z['how'],'n':z['n'],'z':zone,'l':z['hl']}
        if z['how']!='street': boxes.append((lon-0.0075,lat-0.006,lon+0.0075,lat+0.006))
    def bb(path): xs=[p[0] for p in path]; ys=[p[1] for p in path]; return min(xs),min(ys),max(xs),max(ys)
    streets=[]
    for nm,paths in roads:
        if any(x0<=c and x1>=a_ and y0<=d and y1>=b for x0,y0,x1,y1 in map(bb,paths) for a_,b,c,d in boxes): streets.append([nm or '',paths])
    data={'items':rows,'addr':places,'streets':streets,'zones':zones,'major':[l for f in json.load(open('sources/gis/context_roads.json'))['features'] for l in f['geometry']['paths']]}
    return h,json.dumps(data,separators=(',',':'),ensure_ascii=False).replace('</','<\\/')
build.extra=json.load(open(H+'extra_places.json')) if os.path.exists(H+'extra_places.json') else {}
def submittals(a):
    S=json.load(open(H+'submittals.json')); K=defaultdict(list)
    for k,v in S.items(): K[v['k']].append((k,v))
    s=''
    for t,L in sorted(K.items(),key=lambda t:-len(t[1])):
        s+=f'<details><summary>{t} ({len(L)})</summary><ul>'+''.join(f'<li>{a(v["u"],v["n"])} <small>{k}, on the list of {v["w"]}</small></li>' for k,v in sorted(L,key=lambda q:q[0],reverse=True))+'</ul></details>'
    return s
