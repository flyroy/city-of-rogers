"""Planning Commission / Board of Adjustment cases: reads minutes (posted, or printed inside the NEXT meeting's agenda
packet), agendas and staff-report cover pages. Used by parse.py."""
import re,json,glob
from rules import WRONG_NUMBER
MONTHS={m:i+1 for i,m in enumerate('January February March April May June July August September October November December'.split())}
CODE=r'(?:RZ|VAR|SGN|SDP|CUP|PPL|FNP|MP|SUP|VAC|ANX|WVR)\d{2}-?\d{3,5}'
def read(f): return open(f,errors='ignore').read()
def flat(s): return re.sub(r'\s+',' ',s).strip()
NOISE=re.compile(r'(MINUTES\s*[–-]\s*PAGE|COMMUNITY DEVELOPMENT\s*$|^\s*DEVELOPMENT\s*$|PLANNING DIVISION|301 W\. CHESTNUT\s*$|@rogersar\.gov\s*$|621-1186|986-6896|^\s*Page \d+ of \d+)')
def body(t): return '\n'.join(l for l in t.replace('\f','\n').split('\n') if not NOISE.search(l))
START=re.compile(r'The Rogers (Planning Commission|Board of Adjustment)\s+met\s+for\s+a\s+public\s+meeting\s+at.{0,120}?on\s+([A-Z][a-z]+)\s+(\d{1,2}),?\s+(\d{4})',re.S)
def blocks(text):
    "every set of minutes printed in a document -> [(date, 'PC' or 'BOA', text)]"
    t=body(text); out=[]; hits=list(START.finditer(t))
    for i,m in enumerate(hits):
        e=hits[i+1].start() if i+1<len(hits) else len(t)
        s=t[m.start():e]; a=re.search(r'adjourned\s+the\s+meeting',s)
        if not a: continue
        out.append((f"{m.group(4)}-{MONTHS[m.group(2)]:02d}-{int(m.group(3)):02d}",'PC' if 'Planning' in m.group(1) else 'BOA',s[:a.end()]))
    return out
def all_minutes(idx):
    """{(date,kind): (text,fileId,source)}; the posted minutes win over the copy in a later packet"""
    out={}
    for f in sorted(glob.glob('*_packet_*.txt')):
        d,_,i=f[:-4].split('_')
        for date,k,s in blocks(read(f)): out.setdefault((date,k),(s,int(i),f'Minutes, printed in the packet for {d}'))
    for r in idx:
        if r['body'].startswith('Planning') and r.get('minutes_txt'):
            for date,k,s in blocks(read(r['minutes_txt'])): out[(date,k)]=(s,r['minutes'],'Minutes')
    return out
HEAD=re.compile(r'^\s*(?:[a-z0-9]{1,3}\.\s+)?(?:('+CODE+r')\s*[–—-]+\s*(.*)|(.*?)\(?(?:Case\s*#?\s*[:;]?\s*)?('+CODE+r')\)\s*(.*))$')
m0=re.compile(r'(At |In Vicinity|±?[\d.]+\s|South|North)')
def cases(text,date):
    "[(code, title, text of that item, position)]"
    L=text.split('\n'); hits=[]
    for i,l in enumerate(L):
        m=HEAD.match(l)
        if not m: continue
        code=m.group(1) or m.group(4); title=m.group(2) if m.group(1) else m.group(3)
        if re.match(r'\s*(A request|[a-z])',title or '') and not m.group(1): continue      # number repeated inside a sentence
        code=WRONG_NUMBER.get((code,date),code)
        hits.append((i,code,re.sub(r'^\s*[a-z0-9]{1,3}\.\s+','',title or '').strip(' (')))
    out=[]
    for k,(i,c,t) in enumerate(hits):
        e=hits[k+1][0] if k+1<len(hits) else len(L)
        j=i+1
        while m0.match(t) and j<min(e,i+3) and L[j].strip() and not re.match(r'\s*(-|A request|Request|The requested|STAFF|OWNER|REPRES|Planner|The )',L[j]): t+=' '+L[j].strip(); j+=1      # address that runs on to the next line
        seg='\n'.join(L[j:e])
        if any(re.match(r'\s*(REPORTS|Reports)\s*:?\s*$',l) for l in L[max(0,i-12):i]): continue          # only mentioned in staff reports at the end
        seg=re.split(r'\n\s*(?:REPORTS?\s*:?|Reports|ADJOURN|Cancellation of [^\n]*)\s*\n',seg)[0]
        out.append((c,t,seg,i,L))
    return out
STAT=re.compile(r'^\s*(APPROVED(?: AS AMENDED)?(?:\s*\([^)]*\))?|DENIED|TABLED|WITHDRAWN)\.?\s*(?:\(.*\))?\.?\s*$')
def request(seg):
    "the request paragraph"
    m=re.search(r'(A request\b|Request(?:ing|\b))',seg)
    if not m: return ''
    s=seg[m.start():]
    s=re.split(r'\n\s*(?:STAFF:|(?:OWNER )?REPRE?SE?NTED BY|OWNER:|City Planner|Planner |Planning Deputy|Deputy |Staff presented|Stormwater|WITHDRAWN|The (?:Vice )?Chair |Chairman|Best asked|\d\.\s|[a-z]\.\s|Motion|Old Business|New Business|REPORTS)|\n\s*\n\s*(?=[A-Z])',s)[0]
    return flat(s)
def names_before(s,verb):
    "count the people named in a sentence like 'A (addr), B (addr), and C spoke in opposition'"
    ms=list(re.finditer(r'([^.•]*(?:\([^)]*\)[^.•]*)*)\s'+verb,s))
    if len(ms)>1: return sum(names_before(m.group(0),verb) for m in ms)
    if not ms: return 0
    m=ms[0]; x=re.sub(r'\([^)]*\)','',m.group(1)); x=re.split(r'(?:comments\.|closed\.)',x)[-1]
    if re.search(r'\b[Nn]o one\b|There were no',x): return 0
    if re.search(r'\band [A-Z]',x) and x.count(',')>=2: return len([p for p in re.split(r',(?: and)?| and ',x) if re.match(r'\s*[A-Z][a-z]+ [A-Z]',p)])
    return 1
def details(seg):
    s=flat(seg); d={}
    # staff recommendation
    r=[x for x in re.findall(r'[^.]*\b[Ss]taff\b[^.]*?\b(?:recommend|could support)[^.]*\.',re.sub(r'(\d)\.(\d)',r'\1·\2',s)) if not re.search(r'recommend\w* to City Council',x)]
    if r:
        x=r[-1].replace('·','.')
        i=x.rfind('recommend'); y=x[i:]
        d['staff']=('approval with conditions' if re.search(r'\bcondition|modification|\brevised\b',x) else 'approval') if re.search(r'recommend\w*\s+(?:for\s+)?(?:\w+\s+)?approval|recommending\s+approval',x) else 'denial' if re.search(r'recommend\w*\s+denial',x) else 'no yes or no; asked for the request to be considered'+(' with conditions' if re.search('condition|modification',s[s.find(x[:40]):][:900]) else '') if 'consideration' in y else 'postponing' if re.search(r'tabl',y) else None
        if d['staff']=='approval' and re.search(r'approval of the 140|subject to the conditions|under the condition|either a rezone',x): d['staff']='approval with conditions'
        if (z:=re.search(r'either a rezone to (T\d\.\d)',x)): d['staff']=z.group(1)+' instead, or postponing'
        if not d['staff']: d['staff_text']=x.strip()
    # speakers in the public hearing: counted, never named
    h=re.search(r'(?:opened|re-?opened) the public hearing(.*?)(?:public hearing\s+was\s+(?:declared\s+)?(?:closed)|declared closed)',s)
    if h:
        z=h.group(1); f=a=o=0
        b=z.split('•')[1:]
        opp='Opposed' in z.split('•')[0]
        for x in b:
            x=re.split(r'(?:There were no|No one else|No one spoke|In favor:)',x)[0]
            if opp: a+=1
            elif re.search(r'\b(?:in|is in) favor\b|support(?:s|ed)? (?:the|this) (?:re|var)|spoke in support',x): f+=1
            elif re.search(r'\bneed|concern|against|oppos|not (?:sufficient|a viable|being compatible)|discrepanc|delay|does not want|asked that|too vague|property values|expand|flood|traffic|buffer|trees',x): a+=1
            else: o+=1
        if not b or re.search(r'spoke in (?:favor|support|opposition)',z):
            f+=names_before(z,r'spoke in (?:favor|support)'); a+=names_before(z,r'spoke in opposition') if not b else 0
        if (m:=re.search(r'In favor: ([A-Z][^.]*)\.',z)): f+=len(re.split(r',| and ',m.group(1)))
        d['pub']=[f,a,o]
    m=re.findall(r'Motion by [^.]*?,?\s*second by \w+,?\s*(?:to )?(.*?)(?:(?:Voice|Roll)\s+[Vv]ote|Roll [Cc]all|\bCommissioner \w+ stated|$)',re.sub(r'(\d)\.(\d)',r'\1·\2',s))
    if m: d['motion']=m[-1].replace('·','.').strip(' .')[:420]
    v=re.findall(r'(?:Voice [Vv]ote|Roll [Cc]all)\s*:?\s*([^.]{0,90}(?:\.\s*(?=\d+\s*[–-]))?)',s)
    if v:
        x=v[-1]; q=re.search(r'(\d+)\s*[–—-]+\s*Yes,?\s*(\d+)\s*[–—-]+\s*No(?:,?\s*(\d+)\s*[–—-]+\s*Abstain)?',x)
        if q: d['vote']=f'{q.group(1)}–{q.group(2)}'+(f', {q.group(3)} abstained' if q.group(3) else '')
        elif re.search('Unanimous',x): d['vote']='unanimous'+(', 1 abstained' if 'abstain' in x else '')
    c=re.sub(r'\s+',' ',seg)
    d['consent']=('staff' not in d and 'staff_text' not in d and 'represented the request' not in c and (not d.get('motion') or 'consent agenda' in d['motion']) and 'WITHDRAWN' not in c and not re.search(r'table (?:the|until)',c) and 'did not meet the proper mailing' not in c)
    return d
def outcome(L,i,seg):
    o=None
    for l in L[i+1:]:
        m=STAT.match(l)
        if m: o=m.group(1); break
    if not o: return None
    o=flat(o); o=o[0]+o[1:].lower() if '(' not in o else o.split('(')[0].strip().capitalize()+' ('+o.split('(',1)[1]
    m=re.findall(r'Motion by [^.]*?second by \w+,?\s*to (table|deny)',flat(seg))     # the minutes sometimes stamp APPROVED on a motion to table
    if m and o.startswith('Approved'): o={'table':'Tabled','deny':'Denied'}[m[-1]]
    return o
def reports(idx):
    """staff-report cover pages in the packets -> {(date,name): {...}}"""
    out=[]
    for f in sorted(glob.glob('*_packet_*.txt')):
        d,_,i=f[:-4].split('_'); t=read(f); pages=t.split('\f')
        for n,p in enumerate(pages):
            if not re.search(r'Nature of the Request|Vicinity Map',p) or 'Staff:' not in p: continue
            s=flat(p); m=re.match(r'\W*(Rezone|Common Signage Plan|Variance|Sign Variance|Cellular Tower) (.{3,60}?) Staff:',s)
            if not m: continue
            r={'date':d,'file':int(i),'type':m.group(1),'name':m.group(2),'text':s,'page':n+1}
            a=re.search(r'rezone (?:approximately )?±?([\d.]+) acres?',s) or re.search(r'pproximately ([\d.]+) acres',s)
            if a: r['ac']=a.group(1)
            z=re.search(r'Proposed Zoning (.*?)(?:Representative|Review Type|Location)',s); r['to']=re.findall(r'(?:T\.?\d\.\d|HC|I-\d)',z.group(1).replace('T.','T')) if z else []
            rep=re.search(r'Representative (?!Vicinity)(.*?) (?:Vicinity Map|This is|Nature of)',s) or re.search(r'Vicinity Map ([A-Z][\w. ]+?) Nature of',s)
            r['rep']=rep.group(1).strip() if rep else ''
            c=re.search(r'Case Number: ('+CODE+')',s); r['code']=c.group(1) if c else None
            # recommendation on the pages of this report
            for q in pages[n:n+16]:
                x=flat(q)
                if q is not p and re.search(r'Nature of the Request',q): break
                if (y:=re.search(r'RECOMMENDATIONS?:?\s.{0,200}?[Ss]taff\s+(?:is\s+)?recommend(?:s|ing)\s+(approval|denial|consideration)',x)): r['staff']=y.group(1)
            out.append(r)
    return out
