"""Parcel owner from the county parcel layer on the city map server. Companies and institutions are named; people are not."""
import json,os,re,urllib.request,urllib.parse
U='https://gis.rogersar.gov/gis/rest/services/Public/PublicWebServices/MapServer/55/query?'
F='owners_cache.json'; K=json.load(open(F)) if os.path.exists(F) else {}
ORG=re.compile(r"\b(LLC|L L C|INC|CORP|CO|COMPANY|LP|LLP|LTD|BANK|CHURCH|SCHOOLS?|DISTRICT|CITY|COUNTY|STATE|UNIVERSITY|ACADEMY|HOLDINGS|PROPERTIES|PARTNERS|PARTNERSHIP|DEVELOPMENT|HOMES|INVESTMENTS|ASSOCIATION|FOUNDATION|MINISTRIES|COOPERATIVE|UTILITIES|HOSPITAL|POA|GROUP)\b")
def ask(where):
    if where not in K:
        q={'where':where,'outFields':'PARCELID,PH_ADD,OW_NAME,ACRE_AREA','returnGeometry':'false','f':'json'}
        r=json.load(urllib.request.urlopen(urllib.request.Request(U+urllib.parse.urlencode(q),headers={'User-Agent':'Mozilla/5.0'}),timeout=60))
        L=[f['attributes'] for f in r.get('features',[])]
        # people's names are never written to disk
        K[where]=[{'id':a['PARCELID'],'add':a['PH_ADD'],'owner':a['OW_NAME'].strip() if a['OW_NAME'] and ORG.search(a['OW_NAME'].upper()) else 'PRIVATE' if a['OW_NAME'] else ''} for a in L]
        json.dump(K,open(F,'w'),indent=1)
    return K[where]
def nice(n):
    n=' '.join(w if re.fullmatch(r'LLC|LP|LLP|POA|NWA|JW|XNA|II|III|IV|USA|DG|JB|[A-Z]&[A-Z]|[B-DF-HJ-NP-TV-Z]{2,4}',w) else w.capitalize() for w in n.split())
    return n.replace('Mcl','McL')
def owner_of(pids,title):
    L=[]
    for p in pids: L+=ask(f"PARCELID='{p}'")
    if not L:
        for m in re.finditer(r'\b(\d{2,5})(?: And \d+)? ([NSEW]\.?|North|South|East|West)?\s*([A-Z0-9][\w ]*?) (Street|St|Road|Rd|Drive|Dr|Boulevard|Blvd|Pkwy|Parkway|Avenue|Ave|Lane|Ln)\b',title):
            d=(m.group(2) or '')[:1]; s={'STREET':'ST','ROAD':'RD','DRIVE':'DR','BOULEVARD':'BLVD','PARKWAY':'PKWY','AVENUE':'AVE','LANE':'LN'}.get(m.group(4).upper(),m.group(4).upper())
            a=re.sub(r'\s+',' ',f'{m.group(1)} {d} {m.group(3)} {s}').upper()
            L+=ask(f"UPPER(PH_ADD)='{a}'")
    o=[a for a in L if a['owner']]
    if not o: return None
    n=list(dict.fromkeys(nice(a['owner']) for a in o if a['owner']!='PRIVATE'))
    return {'n':n[:3],'p':any(a['owner']=='PRIVATE' for a in o),'id':o[0]['id']}
