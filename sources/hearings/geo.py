# Places for every item. Run after parse.py (same way).
import json,re,sys,os
sys.path.insert(0,os.path.abspath('.'))
import locate as L
I=json.load(open('items.json'))
for x in I:
    P=x['body'].startswith('Planning')
    x['addr']=L.locate(x['desc'] if P and x['desc'] else x.get('place') or x['title'] or x['desc'])
# A request that names only a street gets the outline of its parcel when the staff report gives the parcel number.
PID={}
for x in I:
    for p in x.get('pids') or []: PID.setdefault(x['ref'],[]).append(p)
# staff reports sometimes carry a parcel number over from another case: use a shared number only where its street fits the request
import owners
from collections import Counter
C=Counter(p for c in PID for p in set(PID[c]))
def fits(p,c):
    a=owners.ask(f"PARCELID='{p}'"); st=re.sub(r'^\d+ |\b[NSEW]\b','',(a[0]['add'] or '') if a else '').split()
    return C[p]==1 or bool(st) and any(st[0].lower() in (x['desc'] or '').lower() for x in I if x['ref']==c)
PID={c:[p for p in v if fits(p,c)] for c,v in PID.items()}
for x in I:
    if x['body'].startswith('Planning') and PID.get(x['ref']) and all(z['how'] in ('street','corner') for z in x['addr']):
        z=[q for p in dict.fromkeys(PID[x['ref']]) for q in L.locate('Parcel '+p) if q['how']=='parcel']
        if z: x['addr']=z+x['addr']
BY={}
for x in I:
    if x['addr'] and x['body'].startswith('Planning'): BY.setdefault(x['ref'],x['addr'])
for x in I:
    k=x.get('case') or x['ref']
    if k in BY and (not x['addr'] or x.get('case')): x['addr']=BY[k]
ns={}; exec(open('variances.py').read(),ns)
for x in I:
    for e in ns['V']:
        if e['c']==x['ref'] and x['date'] in e['d']:
            w=L.locate(e['w'])
            if w: x['addr']=x['addr']+[z for z in w if z['t'] not in [q['t'] for q in x['addr']]]
for x in I:                                             # agenda says only "west of N. 24th Street"; use the parcel from the staff report or council papers
    if x.get('own') and not any(z['how'] in ('exact','parcel','subdivision') for z in x['addr']): x['addr']=L.locate('Parcel '+x['own']['id'])+x['addr']
json.dump(I,open('items.json','w'),indent=1)
print('no place:',[(x['date'],x['ref'],(x['desc'] or x['title'])[:70]) for x in I if not x['addr'] and x['body'].startswith('Planning')])
HL=json.load(open('hearinglist.json')) if os.path.exists('hearinglist.json') else {}
json.dump({v['place']:L.locate('At '+v['place']) for v in HL.values()},open('extra_places.json','w'))
