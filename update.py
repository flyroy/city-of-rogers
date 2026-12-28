#!/usr/bin/env python3
"""Fetch the city's latest records and rebuild site/index.html.  Run from anywhere:  python3 update.py
A source that fails is skipped (last good data is kept) and listed in health.md. A failed build stops the run."""
import datetime,glob,json,os,subprocess,sys,zoneinfo
ROOT=os.path.dirname(os.path.abspath(__file__)); H=os.path.join(ROOT,'sources','hearings')
health=[]
def script(name,cwd=H,timeout=1500,fatal=False):
    print('==',name,flush=True)
    code="import sys;sys.path.insert(0,'.');exec(compile(open(%r).read(),%r,'exec'),{'__name__':'__main__'})"%(name,name)
    r=subprocess.run([sys.executable,'-c',code],cwd=cwd,capture_output=True,text=True,timeout=timeout)
    print(r.stdout[-1500:],r.stderr[-2000:],flush=True)
    if r.returncode:
        health.append(f'`{name}` failed: {(r.stderr.strip().splitlines() or r.stdout.strip().splitlines() or ["no message"])[-1][:200]}')
        if fatal: report(); sys.exit(f'{name} failed')
    return r.stdout
def report():
    p=os.path.join(ROOT,'health.md')
    if health: open(p,'w').write('\n'.join('- '+h for h in health)+'\n')
    elif os.path.exists(p): os.remove(p)
def ocr_scans():
    "council minutes that are page images: make page pictures, then ocr2.py reads them"
    todo=[]
    for r in json.load(open(os.path.join(H,'index.json'))):
        t=r.get('minutes_txt')
        if t and os.path.getsize(os.path.join(H,t))<400 and os.path.exists(os.path.join(H,t[:-4]+'.pdf')):
            todo.append(t[:-4])
            subprocess.run(['pdftoppm','-r','200','-gray','-png',t[:-4]+'.pdf',t[:-4]+'_pg'],cwd=H,timeout=600)
    if todo: script('ocr2.py')
    for f in glob.glob(os.path.join(H,'*_pg*.png')): os.remove(f)
today=datetime.datetime.now(zoneinfo.ZoneInfo('America/Chicago')).date().isoformat()
open(os.path.join(H,'asof.txt'),'w').write(today)
script('list.py',fatal=True)
script('dl.py')
ocr_scans()
for _ in range(30):
    out=script('getpackets.py')
    if 'all packets present' in out: break
else: health.append('some agenda packets could not be downloaded')
for f in ('hearinglist.py','unofficial.py','submittals.py','zones.py'): script(f)
script('parse.py',fatal=True)
script('geo.py',fatal=True)
script('test_locate.py')
script('build.py',cwd=ROOT,fatal=True)
out=script(os.path.join('sources','hearings','check.py'),cwd=ROOT,fatal=True)
todo=[l.strip() for l in out.splitlines() if l.startswith('FAIL') or 'no plain-language line yet' in l and not l.rstrip().endswith('[]')]
if todo: health.append('Needs a person:\n'+'\n'.join('    '+l for l in todo))
I=json.load(open(os.path.join(H,'items.json')))
cp=os.path.join(H,'count.json')                  # never publish a page that has lost records
before=json.load(open(cp)) if os.path.exists(cp) else 0
if len(I)<before*0.97: health.append(f'items fell from {before} to {len(I)}; page not published'); report(); sys.exit('too few items')
json.dump(max(before,len(I)),open(cp,'w'))
for f in glob.glob(os.path.join(H,'*.pdf')): os.remove(f)          # downloaded copies; the text is cached
report(); print('done',today,len(I),'items')
