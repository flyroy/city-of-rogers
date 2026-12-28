import json,subprocess,glob,csv,io
for r in json.load(open('index.json')):
    t=r.get('minutes_txt')
    if not t: continue
    b=t[:-4]; pgs=sorted(glob.glob(b+'_pg*.png'))
    if not pgs: continue
    out=''
    for p in pgs:
        tsv=subprocess.run(['tesseract',p,'-','--psm','4','tsv'],capture_output=True,text=True).stdout
        W=None; lines={}
        for x in csv.DictReader(io.StringIO(tsv),delimiter='\t',quoting=csv.QUOTE_NONE):
            if x['level']=='1': W=int(x['width'])
            if x['level']=='5' and x['text'].strip():
                lines.setdefault((x['block_num'],x['par_num'],x['line_num']),[]).append((int(x['left']),int(x['top']),x['text']))
        rows=[]
        for w in sorted((w for v in lines.values() for w in v),key=lambda w:w[1]):
            if rows and w[1]-rows[-1][0]<18: rows[-1][1].append(w)
            else: rows.append((w[1],[w]))
        for _,ws in rows:
            s=''
            for left,_,tx in sorted(ws):
                col=int(left/W*110)
                s+=' '*max(1 if s else 0,col-len(s))+tx
            out+=s+'\n'
        out+='\f'
    open(t,'w').write(out); print(t,flush=True)
