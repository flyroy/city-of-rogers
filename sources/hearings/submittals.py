"""New development applications with plan drawings, from the city page 'Development Review' -> submittals.json.
Rows are added and never removed (the city takes old ones down). Private people's names are left out."""
import json,re,html,urllib.request,os
from who import COMPANY
U='https://www.rogersar.gov/974/Development-Review'
T={'FNP':'Plats and lot splits','MP':'Master plans','SDP':'Site development plans','DP':'Development permits','PPL':'Preliminary plats','PIP':'Public improvement plans'}
WORDS=re.compile(r'\b(Lot Split|Lot Combo|Lot Line Adj|Easement (?:Release|Reduction|Vacation|Plat)|Replat|Final Plat|Master Plan|Plat|PLA)\b.*$')
PLACE=re.compile(r'\b(Townhomes?|Estates|Pines|Canopy|Acres|Place|Village|Point|Street|St|Ct|Court|Blvd|Permit|Pavilion|Lot|Storage|Dealership|Dermatology|Carwash|Car|CrossFit|Yard|Addition|Parks|Dixieland|Pleasant|Park|Time|Carmel|Supercharger|Target|Retail|Sewer|\d+)\b',re.I)
S=json.load(open('submittals.json')) if os.path.exists('submittals.json') else {}
t=urllib.request.urlopen(urllib.request.Request(U,headers={'User-Agent':'Mozilla/5.0'}),timeout=60).read().decode('utf8','ignore')
when=''
for m in re.finditer(r'New Submittals as of ([A-Z][a-z]+ \d+, \d{4})|href="(/DocumentCenter/View/(\d+))[^"]*"[^>]*>(.*?)</a>',t,re.S):
    if m.group(1): when=m.group(1); continue
    n=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>','',m.group(4)))).strip()
    c=re.match(r'((FNP|MP|SDP|DP|PPL|PIP)\d\d-\d+)[ _]+(.*)$',n)
    if not c: continue
    name=c.group(3); kind=WORDS.search(name); core=WORDS.sub('',name).strip()
    if (not COMPANY.search(core) and not PLACE.search(core)) or re.search('Family Trust',name): name=(kind.group(1) if kind else 'Application')+' (private name left out)'
    S[c.group(1)]={'n':name,'k':T[c.group(2)],'u':'https://www.rogersar.gov'+m.group(2),'w':when or S.get(c.group(1),{}).get('w','')}
json.dump(S,open('submittals.json','w'),indent=1)
for k,v in S.items(): print(k,v['w'],v['n'])
