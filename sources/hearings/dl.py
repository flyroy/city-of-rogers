import json,urllib.request,subprocess,os,sys,time
FAILED=[]
ev=json.load(open('events2026.json'))
idx=[]
for e in ev:
    nm=e['eventName']
    body='Planning Commission / Board of Adjustment' if nm.startswith('Planning Commission/') else 'City Council' if 'City Council' in nm else 'Policy Committee' if 'Policy Committee' in nm else None
    if not body: continue
    f={x['type']:x['fileId'] for x in e['publishedFiles']}
    r={'date':e['startDateTime'][:10],'body':body,'name':nm,'agenda':f.get('Agenda'),'minutes':f.get('Minutes')}
    for k in ('agenda','minutes'):
        if not r[k]: continue
        p=f"{r['date']}_{k}_{r[k]}"
        if not os.path.exists(p+'.txt'):
            try:
                b=urllib.request.urlopen(urllib.request.Request(f"https://rogersar.api.civicclerk.com/v1/Meetings/GetMeetingFileStream(fileId={r[k]},plainText=false)",headers={'User-Agent':'Mozilla/5.0'}),timeout=120).read()
                open(p+'.pdf','wb').write(b); subprocess.run(['pdftotext','-layout',p+'.pdf',p+'.txt'],check=True,timeout=120)
            except Exception as x: print('FAILED',p,x,file=sys.stderr); FAILED.append(p); continue
        r[k+'_txt']=p+'.txt'; r[k+'_len']=os.path.getsize(p+'.txt') if os.path.exists(p+'.txt') else 0
    idx.append(r)
json.dump(idx,open('index.json','w'),indent=1)
for r in idx: print(r['date'],r['body'][:8],r.get('minutes_len'),r.get('agenda_len'))
if FAILED: sys.exit(f'{len(FAILED)} downloads failed: {FAILED}')
