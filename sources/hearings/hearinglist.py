"""City page 'Public Hearing Items' (case, place, date, OUTCOME) -> hearinglist.json. The page drops old rows, so rows are
added to the file and never removed. Shows results before the minutes are posted, and the cases coming next."""
import json,re,html,urllib.request,os
U='https://www.rogersar.gov/1181/Public-Hearing-Items'
t=urllib.request.urlopen(urllib.request.Request(U,headers={'User-Agent':'Mozilla/5.0'}),timeout=60).read().decode('utf8','ignore')
from who import COMPANY
KIND={'RZ':'Rezoning','VAR':'Variance','CUP':'Conditional use','SDP':'Site development','SGN':'Sign plan','COA':'Historic district'}
H=json.load(open('hearinglist.json')) if os.path.exists('hearinglist.json') else {}
for tr in re.findall(r'(?s)<tr.*?</tr>',t):
    c=[re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>','',x))).strip() for x in re.findall(r'(?s)<t[dh].*?</t[dh]>',tr)]
    if len(c)<6 or not (m:=re.match(r'(\d+)/(\d+)/(\d+)$',c[4])): continue
    o=c[5].strip(' .'); r='Approved' if re.match(r'Approved?\b',o) else 'Recommended to City Council' if o.startswith('Recommended to City Council') else 'Tabled' if re.match('Tabled',o) else 'Denied' if re.match('Den',o) else ''
    name=c[1] if COMPANY.search(c[1]) or c[0] in H and H[c[0]]['name']==c[1] else next((v for k,v in KIND.items() if c[0].startswith(k)),'Request')
    H[c[0]]={'name':name,'place':c[2],'body':c[3],'date':f'20{m.group(3)[-2:]}-{int(m.group(1)):02d}-{int(m.group(2)):02d}','outcome':r,'text':o}
json.dump(H,open('hearinglist.json','w'),indent=1); print(len(H)); [print(k,v) for k,v in H.items()]
