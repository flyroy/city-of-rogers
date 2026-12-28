"""Who is asking: the applicant, who they ask for, and the firm that represents them. Read from agendas, minutes and
staff-report cover pages by rule; names and spellings are settled in rules.py. City staff are never the answer."""
import re,difflib
from rules import FIRMS,PEOPLE,BUSINESS_PEOPLE,PRIVATE_CASES
import pcmin as P
COMPANY=re.compile(r"\b(LLC|Inc|Ltd|PLLC|Company|Co|Group|Bank|School|Schools|Academy|Church|Design|Studio|Homes|Townhomes|Holdings|Properties|Partners|Investments|Development|Developments|Engineering|Construction|Consulting|Insurance|Capital|Retail|Facility|Resort|Health|Healthcare|Hotel|City|Tull|Olsson|Praedium|Zuru|Sign|Signs|Plaza|Commons|Industrial|Center|Supply|Fitness|Wellness|Chiropractic|Lifetime|Life Time|Park 5|Pier 6|Reserve|Springs|Grove|Dixieland|USA|Thread|Urban|Sky|Associates|Towers|Attorney|Communities|Lot|Drive|Counsel|Authority|Utilities|Theater|Lounge|Bricks|Blew|Ventures|Caf[eé])\b",re.I)
def is_person(n): return not COMPANY.search(n) and len(n.split())<=4 and '/' not in n
def firm(n):
    n=n.strip(' ,.')
    k=re.sub(r"[.,]",'',n.lower()); k=re.sub(r'\s+(inc|llc|pllc)\b','',k).strip()
    return FIRMS.get(k,n)
def person(n):
    n=re.sub(r'^(Mr|Ms|Mrs|Dr)\.?\s+','',n.strip(' ,.'))
    return PEOPLE.get(n,n)
NM=r"(?:Dr\. )?[A-Z][\w’'.-]+(?: \"?[A-Z][\w’'.-]*\"?){0,2}(?: Mac[A-Z]\w+)?"
FM=r"[A-Z][\w&’'.,-]*(?: (?:&|and|of|the|[A-Z][\w&’'.-]*,?))*"
ROLES=re.compile(r',?\s*\b(?:an? )?(?:attorney|engineer|architect on the project|architect|property owner|owner|Design Manager)\b.*$')
def split_rep(s):
    "'Matt Loos, Olsson' / 'Jessica Hester (Verdent Studio)' -> [(person, firm)]"
    out=[]; s=s.strip(' ,.')
    if not s: return out
    s=re.sub(r'(Bill Watkins) (Watkins, Boyer, Gray & Curry) - PLLC',r'\1, \2 PLLC',s)
    m=re.match(r'^(.+?) / (.+?) \((.+)\)$',s)
    if m and is_person(m.group(3)): return [(person(m.group(3)),firm(m.group(1))),('',firm(m.group(2)))]
    s=re.sub(r' / ',', ',s)
    m=re.match(r'^(.+?) \(([^)]*)\)$',s)
    if m and not COMPANY.search(m.group(1)): return [(person(m.group(1)),firm(m.group(2)))]
    if re.search(r', \w+.* and [A-Z]\w+ [A-Z]\w+, ',s):
        a,b=re.split(r' and (?=[A-Z]\w+ [A-Z]\w+, )',s,1); return split_rep(a)+split_rep(b)
    p=s.split(',',1); names=re.split(r' & | and ',p[0]) if len(p)==2 and is_person(re.split(r' & | and ',p[0])[0]) else [p[0]]
    f=firm(p[1]) if len(p)==2 else ''
    for n in names: out.append((person(n),f) if is_person(n) else ('',firm(s)))
    return out
def from_agenda(seg):
    r=[]; owner=''
    s=P.flat(seg)
    m=re.search(r'(?:OWNER )?REPRE?SE?NTED BY:\s*(.*?)(?= (?:[a-z]{1,3}\.|REPORTS|OLD|NEW|PUBLIC|ADJOURN|BOARD|CONSENT|DEPT)\b|$)',s)
    if m: r=split_rep(m.group(1))
    m=re.search(r'OWNER:\s*(.*?)(?= (?:[a-z]{1,3}\.|REPORTS|OLD|NEW|PUBLIC|ADJOURN|BOARD)\b|$)',s)
    if m: owner=m.group(1).strip()
    return r,owner
def from_minutes(seg):
    "people the minutes say represented the request"
    s=P.flat(seg); out=[]
    for m in re.finditer(r"(?:^|[.] |, )((?:(?:owner )?"+NM+r")(?:,? (?:with|of|attorney with) "+FM+r")?(?:(?:,)? and (?:owner )?(?:"+NM+r")(?:,? (?:with|of) "+FM+r")?)*)(?:,)? (?:represented the request|appeared on behalf)",s):
        x=m.group(1)
        for q in re.split(r',? and (?=(?:Dr\. |owner )?[A-Z][\w.]+ [A-Z])',x):
            z=re.match(r'^(.*?),? (?:attorney )?(?:with|of) (.*)$',q)
            q=re.sub('^owner ','',q); out.append((person(z.group(1)),firm(z.group(2))) if z else (person(ROLES.sub('',q)),''))
    return [(a,b) for a,b in out if not re.search(r'Planner|Director|Staff|Commissioner|Chair|Moore|Birdsong|Rexwinkle|Deputy|City',a)]
def asked(req):
    "(who made the request, on whose behalf, represented by)"
    m=re.match(r'A request (?:by )?(?!originally|to rezone)(?:the )?(.+?)(?: \(Case[^)]*\))?,? (?:to (?:rezone|construct|allow)\b|for (?:a|an)\b|for variances?\b|rezone\b|(?=\d+ [NSEW]\. ))',req)
    if not m: return ('City of Rogers','',[]) if 'owned by the City of Rogers' in req else ('','',[])
    a=re.sub(r'\s*\((?:listed on|Downtown)[^)]*\)','',m.group(1)); rep=[]
    if 'represented by' in a:
        a,r=re.split(r',? represented by ',a,1); z=re.match(r'(.*?) of (.*)$',r); rep=[(person(z.group(1)),firm(z.group(2)))] if z else split_rep(r)
    b=''
    if ' on behalf of ' in a: a,b=[x.strip(' ,') for x in a.split(' on behalf of ',1)]
    return a.strip(' ,'),b,rep
def clean(n):
    n=re.sub(r'\s*/\s*',' / ',n)
    n=re.sub(r',?\s*owner of .*$','',n); n=re.sub(r'\s+s$','',n)
    return firm(re.sub(r'^the ','',n)).strip()
def project(title):
    "'Arisa Health Sign Variance' -> 'Arisa Health'; addresses give nothing"
    t=re.sub(r'^CSP\s+','',title); t=re.sub(r'\s*\(?Case\s*#.*$','',t); t=re.sub(r'(\s+(Rezone|Sign Variance|Variance))+$','',t).strip()
    return '' if re.match(r'(At |In Vicinity|±?[\d.]+\s|South|North|Parcel)',t) or not t else t
def same(a,b): z=lambda s:re.sub(r'\W|llc|inc','',s.lower()); return z(a)==z(b)
def merge(reps):
    out=[]
    for n,f in reps:
        if re.search(r'City of Rogers',n+f): continue
        for i,(a,b) in enumerate(out):
            if n and same(n,a): out[i]=(a,b or f); break
            if not n and same(f,b): break
            if n and not a and f==b: out[i]=(n,f); break
        else:
            if n or f: out.append((n,f))
    return out
def private(code,name,acres,to):
    if code in PRIVATE_CASES: return True
    # Strict default for unattended runs: a person is named only once listed in rules.BUSINESS_PEOPLE.
    return bool(name) and is_person(name) and name not in BUSINESS_PEOPLE
