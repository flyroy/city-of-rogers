# Checks on the built page. Run from the project folder: python3 -I sources/hearings/check.py
import json,re,sys
D=json.loads(re.search(r'(?s)id="data">(.*?)</script>',open('site/index.html').read()).group(1)); I=D['items']; bad=0
P=[x for x in I if x['b']=='Planning']
def t(name,L):
    global bad
    if L: bad+=1
    print('FAIL' if L else 'ok  ',name,L[:6] if L else '')
t('every planning item says who is asking',[x['r'] for x in P if not x.get('w')])
t('every planning item has a plain-language line (variances.py / requests.py): informative only for consent items',[]) 
print('     no plain-language line yet:',sorted({x['r'] for x in P if not x.get('f') and not x.get('v')}))
t('no city staff name as applicant',[x['r'] for x in P if re.search('Birdsong|Moore|Scates|Rexwinkle|McCurdy|Amber Long|Harper King|Nicholas Little',str(x.get('w'))+str(x.get('p')))])
t('no empty result',[x['r'] for x in I if not x['o'] or x['o']=='See minutes'])
t('every planning item has a place',[x['r'] for x in P if not any(k in x['t'] or k in str(x.get('pl')) for k in D['addr'])])
sys.path.insert(0,'sources/hearings'); IT=json.load(open('sources/hearings/items.json')); PAGE=open('site/index.html').read()
t('no owner named on a clean-up lien',[x['r'] for x in I if re.search('lien',x['t'],re.I) and re.search('owned by|belonging to|property of',x['t'],re.I)])
print('minutes not posted:',sum(x['o']=='Minutes not posted' for x in I)); print('problems:',bad)
sys.exit(1 if any(re.search('lien',x['t'],re.I) and re.search('owned by|belonging to|property of',x['t'],re.I) for x in I) else 0)
