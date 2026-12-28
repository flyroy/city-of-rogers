# Download every Planning Commission and City Council agenda packet and keep its TEXT (packets carry staff reports,
# application letters and usually the minutes of the previous meeting). The PDFs are large, so only the text is kept;
# add "keep" on the command line to keep the PDF too. Run again until it prints "all packets present".
import json,urllib.request,subprocess,os,sys,time,tempfile
def fetch(i,out):
    r=urllib.request.urlopen(urllib.request.Request(f"https://rogersar.api.civicclerk.com/v1/Meetings/GetMeetingFileStream(fileId={i},plainText=false)",headers={'User-Agent':'Mozilla/5.0'}),timeout=60)
    with open(out,'wb') as f:
        while b:=r.read(1<<20): f.write(b)
if __name__=='__main__':
    t0=time.time(); left=0
    for e in json.load(open('events2026.json')):
        nm=e['eventName']; d=e['startDateTime'][:10]
        if not (nm.startswith('Planning Commission/') or 'City Council Meeting' in nm): continue
        f={x['type']:x['fileId'] for x in e['publishedFiles']}.get('Agenda Packet')
        if not f: continue
        p=f"{d}_packet_{f}"
        if os.path.exists(p+'.txt'): continue
        if time.time()-t0>100: left+=1; continue
        pdf=p+'.pdf' if 'keep' in sys.argv or os.path.exists(p+'.pdf') else tempfile.gettempdir()+'/'+p+'.pdf'
        try: fetch(f,pdf); subprocess.run(['pdftotext','-layout',pdf,p+'.txt'],timeout=60)
        except Exception as x: print(d,f,'FAILED',x); left+=1; continue
        print(d,f,os.path.getsize(pdf),os.path.getsize(p+'.txt'),flush=True)
    print('all packets present' if not left else f'{left} left: run again')
