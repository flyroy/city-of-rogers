#!/usr/bin/env python3
# Builds site/index.html from data/ and sources/.  Run: python3 build.py
import json, html, math, re, urllib.request, urllib.parse, os
import sys; sys.path.insert(0,os.path.dirname(os.path.abspath(globals().get('__file__','build.py'))))
import org
e=html.escape
A=json.load(open('data/adopted.json'))
Y=['2021','2022','2023','2024','2025']
# Audits, General and Street funds: (amended budget, actual)
G={'rev':[(51265876,60627074),(57741338,67885136),(62853796,77495489),(69216712,79799992),(86048204,82807773)],
 'exp':[(69372326,47503523),(86343257,45764336),(93369229,66982152),(91900912,73381073),(114845864,70368327)],
 'out':[(4744328,4487435),(4869038,4260038),(5154962,4996847),(25754420,25553534),(10272119,10053794)],
 'cap':[(3173238,1551862),(16764949,4006731),(22456388,12582205),(17917133,10588279),(30017793,5394849)],
 'gen':[(27447947,11296364),(24700982,11821901),(22700307,9788797),(23601122,15914270),(20892655,13840867)],
 'end':[(35598500,64538223),(31427098,82734409),(47452734,88550090),(40522661,69763931),(31054286,72438280)]}
S={'rev':[(12219800,12404816),(10321079,13115155),(9425000,14256256),(9137900,12186923),(13513711,12538055)],
 'exp':[(16095739,7620125),(17188958,7584999),(21790287,9267811),(14774960,9742072),(34965564,11948263)],
 'out':[(543250,536159),(528497,521088),(589043,580043),(608068,599068),(573091,564092)],
 'end':[(3232726,11852589),(4795264,16861657),(3907327,21270059),(15024931,23115842),(1090898,23515876)]}
AUD={y:f'https://arklegaudit.gov/downloadReport.php?id=LOM10792{i+1}' for i,y in enumerate(Y)}
BOOK={y:'https://www.rogersar.gov/DocumentCenter/View/'+v for y,v in {'2021':'23548/2021-City-Budget','2022':'26342/2022-City-Budget','2023':'29084','2024':'31517/2024-Budget','2025':'33176/2025-Budget','2026':'44922/2026--Budget','2027':'47062/2027-Budget'}.items()}
def F(i): return f'https://rogersar.api.civicclerk.com/v1/Meetings/GetMeetingFileStream(fileId={i},plainText=false)'
def m(v,d=1): return '—' if v is None else f'${v/1e6:,.{d}f}M'
def d(v): return '—' if v is None else ('−' if v<0 else '')+f'${abs(v):,.0f}'
def a(u,t): return f'<a href="{e(u)}" target="_blank" rel="noopener">{e(t)}</a>'
def table(head,rows,cls=''):
    return f'<div class="scroll"><table class="{cls}"><thead><tr>'+''.join(f'<th>{h}</th>' for h in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{c}</td>' for c in r)+'</tr>' for r in rows)+'</tbody></table></div>'
def chart(title,cats,series,note=''):
    data=json.dumps({'c':cats,'s':series})
    leg=''.join(f'<span><i class="k{s["k"]}"></i>{e(s["n"])}</span>' for s in series)
    return f'<figure><figcaption>{e(title)}</figcaption><div class="legend">{leg}</div><div class="chart" data-d="{e(data)}"></div><p class="note">{note}</p></figure>'
def M(v): return round(v/1e6,2)
ser=lambda n,k,v:{'n':n,'k':k,'v':[None if x is None else M(x) for x in v]}
adoptG=[A['general'][y]['total'] for y in Y]; adoptS=[A['street'][y]['total'] for y in Y]
def plus(a_,b): return [None if x is None or z is None else x+z for x,z in zip(a_,b)]
def col(F_,k,i): return [t[i] for t in F_[k]]
amG=plus(col(G,'exp',0),col(G,'out',0)); acG=plus(col(G,'exp',1),col(G,'out',1))
amS=plus(col(S,'exp',0),col(S,'out',0)); acS=plus(col(S,'exp',1),col(S,'out',1))

# ---------- Overview
tiles=[('2027 General Fund budget (vote not yet confirmed)',m(83221378),'spending; revenue '+m(83252027)),('2027 Street Fund budget (vote not yet confirmed)',m(10139705),'spending; revenue '+m(10188000)),
 ('General Fund balance',m(72438280),'31 Dec 2025, audited; $33.9M of it unassigned'),('Street Fund balance',m(23515876),'31 Dec 2025, audited'),
 ('Bond debt',m(140625000),'sales tax bonds, 31 Dec 2025'),('New bonds approved','$457.25M','3 Nov 2026, up to; $118M refinances current debt, up to $339.25M is new')]
ov='<div class="tiles">'+''.join(f'<div class="tile"><span>{e(a_)}</span><b>{b}</b><small>{e(c)}</small></div>' for a_,b,c in tiles)+'</div>'
ov+='<h2>Five things the records show</h2><ol class="finds">'+''.join(f'<li>{x}</li>' for x in [
 'Each adopted General Fund budget from 2021 to 2025 planned a small surplus (revenue a little above spending).',
 'During each year the council raised the spending limit well above the adopted budget. In 2025 it went from $75.1M to $125.1M.',
 'Actual spending, including transfers to other funds, stayed below that raised limit every year. In 2025 it was $80.4M.',
 'General Fund actual revenue was above the amended budget in 2021–2024 and below it in 2025.',
 'The General Fund balance rose from $64.5M at the end of 2021 to $88.6M at the end of 2023, and was $72.4M at the end of 2025.'])+'</ol>'
ov+='<p class="note">A fund balance is not all free cash. The independent auditor found the statements fairly presented under the state’s accounting basis (unmodified), and not under standard US accounting rules (GAAP), which the city does not use.</p>'
ov+='<h2>Spending: planned, allowed, spent</h2>'+chart('General Fund spending and transfers out',Y,[ser('Planned (adopted)',1,adoptG),ser('Spending limit (amended)',2,amG),ser('Spent (actual)',3,acG)],'The spending limit is permission to spend, not money spent.')
def sw(k,t): return f'<i class="sw k{k}"></i>{t}'
ov+=table(['Year',sw(1,'Planned'),sw(2,'Limit'),sw(3,'Spent'),'Spent vs planned'],[[y,m(adoptG[i]),m(amG[i]),m(acG[i]),f'{(acG[i]/adoptG[i]-1)*100:+.{1 if abs(acG[i]/adoptG[i]-1)<0.01 else 0}f}%'.replace('-','−')] for i,y in enumerate(Y)],'num')
ov+='<p class="note">2024 includes $20.5M moved to a separate fund for tornado (FEMA) work; without it, spending was about 13% over plan.</p>'
ov+='<h2>Savings: money left at year end</h2>'+chart('General Fund balance at 31 December (not spending)',Y,[ser('Balance the amended budget expected',4,col(G,'end',0)),ser('Actual balance',5,col(G,'end',1))])
ov+=table(['Year',sw(4,'Expected balance'),sw(5,'Actual balance')],[[y,m(G['end'][i][0]),m(G['end'][i][1])] for i,y in enumerate(Y)],'num')

# ---------- Budget vs actual
bva='<p class="lead"><b>Planned (adopted)</b> is the budget passed before the year starts. <b>Spending limit (amended)</b> is the most the city may spend after the council changes that budget during the year. <b>Spent (actual)</b> is what the audit shows. Spending here includes transfers to other city funds, so all three compare like with like.</p>'
for name,ad,am,ac in (('General Fund',adoptG,amG,acG),('Street Fund',adoptS,amS,acS)):
    bva+=f'<h2>{name}</h2>'+chart(f'{name} spending and transfers out',Y,[ser('Planned (adopted)',1,ad),ser('Spending limit (amended)',2,am),ser('Spent (actual)',3,ac)])
    bva+=table(['Year','Planned (adopted)','Spending limit (amended)','Spent (actual)','Spent − planned','Spent − limit','Audit'],
      [[y,d(ad[i]),d(am[i]),d(ac[i]),d(None if ac[i] is None else ac[i]-ad[i]),d(None if am[i] is None else ac[i]-am[i]),a(AUD[y],'PDF')] for i,y in enumerate(Y)],'num')
bva+='<h2>Revenue and year-end balance (audits)</h2><p class="note">Amended budget against actual. Revenue excludes transfers from other funds.</p>'
for name,D_ in (('General Fund',G),('Street Fund',S)):
    bva+=f'<h3>{name}</h3>'+table(['Year','Revenue: amended','Revenue: actual','Balance: amended','Balance: actual'],[[y,d(D_['rev'][i][0]),d(D_['rev'][i][1]),d(D_['end'][i][0]),d(D_['end'][i][1])] for i,y in enumerate(Y)],'num')
bva+='<h2>What the fund balances are (31 December 2025)</h2>'+table(['Balance','Amount'],[['General Fund: committed','$32,162,318'],['General Fund: assigned','$6,295,955'],['General Fund: unassigned','$33,925,045'],['Street Fund: restricted to streets','$23,515,876'],['All other funds together','$76,485,061'],['of which restricted for pensions','$32,014,420'],['of which restricted for debt payments','$16,639,842']],'num')+'<p class="note">Source: '+a(AUD['2025'],'2025 audit')+'.</p>'
bva+='<h2>Debt</h2><p>Sales and use tax bonds owed on 31 December 2025: <b>$140,625,000</b> (2018A $1,565,000; 2018B $72,260,000; 2022 $66,800,000).</p>'+table(['Year','Principal','Interest','Total'],[['2026','$14,071,969','$6,409,242','$20,481,211'],['2027','$14,767,817','$5,722,202','$20,490,019'],['2028','$15,439,958','$5,049,511','$20,489,469'],['2029','$16,143,706','$4,345,863','$20,489,569'],['2030','$16,874,391','$3,609,778','$20,484,169'],['2031–2034','$63,327,159','$6,412,889','$69,740,048']],'num')+'<p class="note">Source: '+a(AUD['2025'],'2025 audit, Note 14')+'. The bonds approved in November 2026 had not been issued; up to $118M of them would refinance this debt.</p>'
bva+='<h2>Main General Fund income, 2025</h2><p>Sales taxes $55.0M and property taxes $7.1M, out of $82.8M revenue. For collection in 2027 the city levy is 2.4 mills general and 0.9 mills library ('+a(F(5672),'R26-113 packet, 22 Sep 2026')+').</p>'
bva+='<h2>How the budget grew during the year</h2><p>At the start of each year the council carries over money approved the year before but not yet paid out, funded from grants and reserves. That is part of the increase; other amendments during the year make up the rest.</p>'
carry=[1542967,17878902,28162354,23825722,15696588]; res=[a('https://www.rogersar.gov/AgendaCenter/ViewFile/Minutes/_03092021-1024','9 Mar 2021 minutes'),a(F(2055),'R22-21'),a(F(3574),'R23-18'),a(F(4195),'R24-16'),a(F(4652),'R25-18')]
bva+=table(['Year','Adopted','Amended','Increase','Of which carried over','Other changes','Resolution'],
 [[y,d(adoptG[i]),d(amG[i]),d(amG[i]-adoptG[i]),d(carry[i]),d(amG[i]-adoptG[i]-carry[i]),res[i]] for i,y in enumerate(Y)],'num')
bva+='<p>Large later additions include: a $12.2M energy and solar project (Nov 2021, '+a(F(1832),'R21-63')+', passed 4–4 with the mayor’s tie-breaking vote); $8.5M and $12M for tornado work (2024); and in 2025 $16.6M for capital projects (R25-71) and $4.8M for tornado rebuilding (R25-70). The “other changes” column has not been fully reconciled resolution by resolution.</p><p class="note">Do not add the yearly gaps together: the same unspent money can be carried into several years.</p>'
bva+='<p class="note">Carryover amounts are General Fund figures from the city’s year-start resolutions. The 2021 figure is from a 9 March 2021 amendment whose minutes do not call it a carryover, so read that row with caution. They cover operating and capital lines. The 2026 carryover was $37,308,704, including about $8.0M of a federal climate grant ('+a(F(5310),'R26-29')+').</p>'
gaps=[
 ('2024: $25.6M transferred out',f'The May 2024 tornado. $8.5M was moved to a grant fund for debris removal and emergency work ({a(F(4414),"R24-40")}), and a further $12M for debris was on the {a(F(4413),"25 June 2024 agenda")}; no minutes found for that item. The rest includes the yearly health insurance transfer.'),
 ('2025: $10.1M transferred out',f'$4,780,258 moved to the FEMA grant fund for rebuilding costs above insurance payments ({a(F(5029),"R25-70")}). Most of the rest matches the health insurance transfer. In May 2026 $15.9M moved back from that grant fund to the General Fund ({a(F(5519),"R26-67")}).'),
 ('Capital spending far below the amended budget (2025: $5.4M of $30.0M)','The city’s year-start resolutions say payments for some approved items will not occur until the next year, so the money is carried over. $16.6M was also added in July 2025 (R25-71), including $12.4M for Fire Station #4 and $2.5M for Olive Street Park. No statement found that names delays as the cause.'),
 ('2025: grants $2.3M against $11.3M budgeted',f'Climate Pollution Reduction Grant money was added to the 2025 budget ({a(F(4814),"R25-22")}) and budgeted again in 2026 as not received ({a(F(5310),"R26-29")}). The 2026 paper shows $8,762,272; the R25-22 minutes and the 2024 grant acceptance show $7,077,292. The 2025 audit lists no federal spending under this grant. No reason for the timing found.'),
 ('2025: Street Fund capital $3.7M of $21.2M',f'$14.2M of grant money was appropriated in February 2025, including $10.25M for the Poplar/13th Street project ({a(F(4756),"R25-24")}). About $8.3M of those contracts was still unpaid at year end (2025 audit, Note 14).'),
 ('2022: public safety $6.1M against $12.3M',f'$10M of federal ARPA money was used as revenue replacement; $8,996,703 of it paid 2022 police and fire wages that the General Fund had first paid ({a(F(3881),"R23-70")}). The audit does not itself link this to the gap.'),
 ('General government far below budget (2022: $11.8M of $24.7M)',f'Much of this is the energy and solar project: $12.2M was added in November 2021 ({a(F(1832),"R21-63")}), $14.0M was carried into 2022 and $11.8M was still being carried into 2023. No reason found for the pace of spending.'),
 ('2021: amended $69.4M, spent $47.5M',f'The same $12.2M energy project was added late in the year ({a(F(1832),"R21-63")}). The rest of the gap has no explanation found.')]
bva+='<h2>Largest gaps and the city’s stated reasons</h2>'+''.join(f'<details><summary>{e(t)}</summary><p>{x}</p></details>' for t,x in gaps)
g=A['general_departments_total_with_capital']; yrs=g['years']
bva+='<h2>Adopted budget by department, General Fund</h2><p class="note">Operating plus capital. These are plans, not actual spending; department actuals are not yet verified. Facilities first appears in 2024, Cemetery is not listed after 2025, and Administration includes transfers to other funds. The 2027 column is not yet confirmed as adopted.</p>'
bva+=table(['Department']+yrs,[[e(k)]+['—' if v is None else m(v,2) for v in vals] for k,vals in g.items() if k!='years'],'num')
bva+='<p class="note">2027 budget, health benefit fund: the summary page shows staff costs of $9,770,000 and operating of $75,000; the line items show $9,720,000 and $125,000. Both total $9,845,000.</p>'

# ---------- Planning
def gj(n):
    return json.load(open(f'sources/gis/{n}_0.geojson'))['features']
rp='sources/gis/context_roads.json'
if not os.path.exists(rp) or os.path.getsize(rp)<100:
    q=urllib.parse.urlencode({'where':"Road_Class IN ('State','Federal')",'outFields':'Road_Class','outSR':4326,'f':'json','geometryPrecision':5,'maxAllowableOffset':0.0003})
    open(rp,'wb').write(urllib.request.urlopen('https://gis.rogersar.gov/gis/rest/services/Public/PublicWebServices/MapServer/23/query?'+q,timeout=60).read())
def lines(g_):
    if not g_: return []
    t,c=g_['type'],g_['coordinates']
    return {'LineString':[c],'MultiLineString':c,'Polygon':c,'MultiPolygon':[r for p in c for r in p]}.get(t,[])
city=gj('Rogers_City_Limit_view'); pts=[p for f in city for l in lines(f['geometry']) for p in l]
x0,x1=min(p[0] for p in pts),max(p[0] for p in pts); y0,y1=min(p[1] for p in pts),max(p[1] for p in pts)
k=math.cos(math.radians((y0+y1)/2)); W=800; sc=W/((x1-x0)*k); H=(y1-y0)*sc
def P(p): return (round((p[0]-x0)*k*sc,1),round((y1-p[1])*sc,1))
def path(l,close=False): return 'M'+' L'.join(f'{x} {y}' for x,y in map(P,l))+('Z' if close else '')
svg=f'<svg viewBox="-10 -10 {W+20} {H+20:.0f}" role="img" aria-label="Map of Rogers: city limit, main highways, past bond streets and recent planning requests">'
svg+=''.join(f'<path class="city" d="{path(l,True)}"/>' for f in city for l in lines(f['geometry']))
svg+=''.join(f'<path class="road" d="{path(l)}"/>' for f in json.load(open(rp))['features'] for l in f['geometry']['paths'])
for f in gj('Rogers_Street_Bond_Projects'):
    p=f['properties']
    svg+=''.join(f'<path class="bond" d="{path(l)}"><title>{e(p["Project_Name"])} ({p["Bond_Year"]} bond)</title></path>' for l in lines(f['geometry']))
import sys; sys.path.insert(0,'.')
import meetings
mt,DATA=meetings.build(a,F,table)
# every planning request heard since 1 July, latest hearing of each (same records as the Meetings tab)
seen={}
for x in sorted(meetings.load(),key=lambda x:x['date']):
    if x['body'].startswith('Planning') and x['date']>='2026-07-01' and not x['ref'].startswith('SGN'): seen[x['ref']]=x
items=sorted(seen.values(),key=lambda x:x['date'],reverse=True); rows=[]; n=0
for x in items:
    num='—'
    if x['addr']:
        n+=1; num=str(n); px,py=P(x['addr'][0]['ll'])
        svg+=f'<g class="pin"><circle cx="{px}" cy="{py}" r="11"/><text x="{px}" y="{py+4}">{n}</text><title>{e(x["who"])}: {e(x["addr"][0]["t"])}</title></g>'
    kind={'RZ':'Rezoning','VA':'Variance','SD':'Cell tower' if 'tower' in x['desc'] else 'Site development'}.get(x['ref'][:2],'Request')
    c=meetings.council(x)
    rows.append([num,meetings.dmy(x['date']),kind,meetings.build.asks(x),'<span class="addrs">'+e(re.sub(r'(High|Low|Medium)- ',r'\1-',x['desc']))+'</span>'+(''.join(f'<p class="addrs">{e(q)}</p>' for q in meetings.build.what(x))),e(meetings.result(x))+''.join('<br>'+e(q) for q in c[-1:]),a(x.get('url') or F(x['file']),x['ref'])])
svg+='</svg>'
pl='<h2>2026 bond: $457.25M approved</h2><p>All six questions passed on 3 November 2026 (unofficial count). The existing 1% sales tax is extended to repay them.</p>'
pl+=table(['Question','Maximum','Named projects','Yes / No'],[
 ['Streets and drainage','$195.5M','Oak St. from Promenade to 2nd with Osage Creek bridge; Walnut St. from Dixieland to 8th; Olive St.; Arkansas St. from Chestnut to Union; over 200 miles of repairs','14,646 / 5,012'],
 ['Refinancing','$118M','Replaces existing bonds','10,554 / 7,763'],['Parks and recreation','$81.5M','Westside Park; Rogers Activity Center purchase and expansion; maintenance facility','13,864 / 5,679'],
 ['Fire','$32.75M','Training campus; Station 2 expansion; Station 1 renovation; alerting; trucks','14,674 / 4,893'],
 ['Police','$20.75M','Support building; station renovation; covered parking','12,050 / 7,549'],['Animal services','$8.75M','New animal services campus','13,788 / 5,850']])
pl+='<p>'+a('https://www.rogersar.gov/1601/2026-Bond-Issue','City bond page')+' · '+a('https://www.rogersar.gov/DocumentCenter/View/46510/2026-Bond-Overview-Brochure','Brochure')+' · '+a('https://talkbusiness.net/2026/11/rogers-voters-approve-457-million-bond-issue-extend-1-cent-sales-tax/','Vote counts')+'</p>'
pl+='<h2>Timeline</h2>'+table(['Project','When','Source'],[
 ['Bond projects as a group','No schedule set. A city director said a major project takes about three to five years.',a('https://www.nwahomepage.com/news/local-news/rogers-voters-approve-bond-package-what-happens-next/','KNWA, Nov 2026')],
 ['Olive St. Park renovation ($3.6M)','Estimated summer 2027',a('https://www.rogersar.gov/DocumentCenter/View/46464/Rogers-Blueprint-Summer-2026','City newsletter, summer 2026')],
 ['Fire Station 4','Under construction; completion date not published',a('https://www.rogersar.gov/DocumentCenter/View/46464/Rogers-Blueprint-Summer-2026','City newsletter')],
 ['Walnut, Oak, Olive, Arkansas St. bond work','Not published',a('https://www.rogersar.gov/1607/Streets-Improvement-Issue','Streets page')]])
pl+=f'<h2>Map</h2><div class="map">{svg}</div><p class="note">Numbers: Planning Commission and Board of Adjustment requests, July–December 2026, placed from the city address, parcel and street layers. Where a request names only streets, the number marks the corner or the street, not the parcel. Thick lines: streets from the 2003, 2011 and 2018 bonds (city map layer). The city has not published a map layer for the 2026 bond streets. Sign plans are left out.</p>'
pl+='<h2>Zoning map</h2><p class="note">Codes like T5.2 are zoning districts in the city development code. Tap a code to highlight where it applies. T5 means both T5.1 and T5.2. This is the city zoning layer as of '+meetings.asof()+'; the '+a('https://map.gridics.com/us/ar/rogers-udo','official zoning map')+' has the rules for each parcel.</p><div id="zm"></div>'
pl+='<h2>Recent requests</h2><p class="note">Each request heard since July 2026, with its latest hearing. For rezoning, the Planning Commission only recommends and the City Council decides, so a Commission yes can still be refused.</p>'+table(['Map','Meeting','Type','Who is asking','Request','Result','Record'],rows,'wrap')
pl+='<h2>Plats and new submittals</h2><p>New applications sent to the city, with their plan drawings, copied from '+a('https://www.rogersar.gov/974/Development-Review','the city’s Development Review page')+' on '+meetings.asof()+'. These are applications, not approvals. The drawing usually names the owner and the engineer.</p>'+meetings.submittals(a)+'<p>Also: '+a('https://www.rogersar.gov/1241','developments under way')+', '+a('https://www.rogersar.gov/1181','public hearings')+', '+a('https://www.rogersar.gov/DocumentCenter/View/32763','Comprehensive Plan')+'.</p>'

# ---------- Rules
ru='<h2>Budget calendar</h2>'+table(['Step','Rule','Law'],[
 ['Mayor sends proposed budget to council','By 1 December','A.C.A. § 14-58-201'],['Council adopts budget by ordinance or resolution','By 1 February','A.C.A. § 14-58-202'],
 ['Council may change the budget during the year','Tax money levied for one purpose cannot be moved to another','A.C.A. § 14-58-203']])
ru+='<p>'+a('https://static.ark.org/eeuploads/arml/2018_Finance_and_Budgeting_Workshop.pdf','Arkansas Municipal League summary (2018)')+'. Check the current statute text before relying on it.</p>'
ru+='<h2>Purchasing</h2>'+table(['Rule','Where'],[
 ['The mayor makes purchases and signs contracts. A representative of the mayor may do so below the state bidding threshold.','City code § 2-467'],
 ['The city follows state and federal competitive bidding law. The code lists services treated as professional services.','City code § 2-468'],
 ['Bills are paid from money already appropriated. A bill with no appropriation needs council approval.','City code § 2-470'],
 ['State competitive bidding threshold: $42,921 from 1 January 2025.',a('https://www.dfa.arkansas.gov/wp-content/uploads/01012025_adjustment_notice.pdf','State notice')]])
ru+='<h2>Meetings and speaking</h2><p>City Council meets on the second and fourth Tuesday; meetings start at 6:30 p.m. and can be watched online. To speak at a public hearing you must attend in person ('+a(F(5773),'8 December 2026 agenda')+').</p>'
ru+='<h2>Asking for records (Arkansas Freedom of Information Act)</h2><ul><li>Any Arkansas citizen may ask. Ark. Code 25-19-101 and following.</li><li>Records in active use or storage must be given a date within three working days.</li><li>Looking is free; copies cost what it takes to reproduce them.</li><li>The city need not create a new record, so ask for existing reports or exports.</li><li>City Clerk, 301 W. Chestnut St., 479-621-1117, cityclerk@rogersar.gov.</li></ul><p>'+a('https://media.ark.org/ag/APA-045-2026-FOIA-Handbook-22nd-Edition.pdf','Attorney General FOIA handbook, 2026')+'</p>'
ru+='<h2>Everything else</h2><ul>'+''.join(f'<li>{a(u,t)}</li>' for t,u in [
 ('City code of ordinances (May 2026 copy)','https://www.rogersar.gov/DocumentCenter/View/45559'),('Unified Development Code (zoning and subdivision)','https://codehub.gridics.com/us/ar/rogers-udo'),
 ('Council and commission agendas, minutes','https://rogersar.portal.civicclerk.com/'),('City finance page','https://www.rogersar.gov/')])+'</ul>'

# ---------- Sources
so='<h2>Budget books</h2><ul>'+''.join(f'<li>{a(u,y+" city budget (scanned)")}</li>' for y,u in BOOK.items())+'</ul><h2>Audits</h2><ul>'+''.join(f'<li>{a(u,y+" independent audit report (posted by Arkansas Legislative Audit)")}</li>' for y,u in AUD.items())+'</ul>'
so+='<h2>Hearings and requests</h2><ul><li>'+a('https://rogersar.portal.civicclerk.com/','City meeting portal')+': agendas, agenda packets, minutes. Results for October and November planning hearings come from minutes printed in the next packet.</li><li>'+a('https://www.rogersar.gov/1181/Public-Hearing-Items','City hearing list')+': results and coming cases.</li><li>'+a('https://www.rogersar.gov/974/Development-Review','Development Review')+': new applications.</li></ul>'
so+='<h2>How to read this</h2><ul><li>Audits use the state’s regulatory basis (close to cash accounting), not full accrual accounting.</li><li>Adopted figures were read from each budget book’s summary page and checked against the page image.</li><li>Water Utilities and the Advertising and Promotion Commission are not included.</li><li>Other funds are not broken out year by year; the budget books cover only some of them.</li><li>General Fund “adopted” revenue includes transfers in; audited revenue does not.</li><li>Passage of the 2027 budget at the 8 December 2026 meeting is not yet confirmed from minutes. An independent site’s computer transcript of the city’s meeting video says the council adopted it 6–0 ('+a('https://rogers.myopenarkansas.org/meetings/2026-12-08-city-council-dec-8-2026-f94f3da4-11aa-4a6f-804a-8ba05eeb5954','OpenArkansas')+'). That is not an official record.</li><li>Who is asking: applicants and representatives are read by rule from agendas, minutes and staff reports. City staff are left out. Private people asking about their own home are not named. Land owners for plats come from the county parcel layer on the city map server.</li><li>Speakers at hearings are counted from the minutes, not named. “Against or with concerns” groups both, because the minutes often do.</li></ul>'

pl=pl.replace('<h2>Recent requests</h2>',meetings.build.variances+'<h2>Recent requests</h2>')
tabs=[('overview','Overview',ov),('org','Org chart',org.section()),('budget','Budget vs Actual',bva),('planning','Planning',pl),('meetings','Meetings',mt),('rules','Rules',ru),('sources','Sources',so)]
T=open('template.html').read().replace('{{DATA}}',DATA).replace('{{ASOF}}',meetings.asof())
T=T.replace('{{NAV}}',''.join(f'<button role="tab" data-t="{i}">{n}</button>' for i,n,_ in tabs)).replace('{{BODY}}',''.join(f'<section id="s-{i}" role="tabpanel">{c}</section>' for i,n,c in tabs))
open('site/index.html','w').write(T); print(len(T),'bytes; mapped',n,'of',len(items)); print(meetings.build.stats)
