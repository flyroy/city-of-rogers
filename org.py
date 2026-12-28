# Org chart tab. Facts are kept by hand in data/org.json; re-check them after elections and each new budget book.
import json, html
e=html.escape
O=json.load(open('data/org.json'))

def _a(u,t): return f'<a href="{e(u)}" target="_blank" rel="noopener">{e(t)}</a>'
def _src(keys): return ' · '.join(_a(O['sources'][k][1],O['sources'][k][0]) for k in keys)
R={r['id']:r for r in O['roles']}
def _box(i):
    r=R[i]
    return (f'<button type="button" class="ob" onclick="var d=document.getElementById(\'r-{i}\');d.open=true;d.scrollIntoView()">'
            f'<b>{e(r["title"])}</b><span>{e(r["who"])}</span>{"".join(f"<span>{e(x)}</span>" for x in (r["box"] if isinstance(r["box"],list) else [r["box"]]))}</button>')

def _table(head,rows):
    return ('<div class="scroll"><table class="stack"><thead><tr>'+''.join(f'<th>{e(c)}</th>' for c in head)+'</tr></thead><tbody>'
            +''.join('<tr>'+''.join(f'<td data-l="{e(h)}">{e(str(c))}</td>' for h,c in zip(head,row))+'</tr>' for row in rows)+'</tbody></table></div>')

def section():
    h='<h2>Who runs the city</h2>'
    h+='<div class="tile"><h3>Who is the comptroller, and who do they report to?</h3>'+''.join(f'<p>{e(p)}</p>' for p in O['comptroller'])+f'<p class="note">{_src(["code","d28","d46"])}</p></div>'
    h+=f'<h2>Org chart</h2><p class="note">Layout follows the city’s own 2027 chart ({_src(["book"])}). Tap a box for the role.</p>'
    h+='<div class="org"><div class="ob top"><b>Citizens (voters)</b></div><p class="ol">elect</p>'
    h+='<div class="row">'+''.join(_box(i) for i in O['elected'])+'</div>'
    h+='<p class="ol">Departments under the Mayor</p><div class="row dep">'+''.join(_box(i) for i in O['departments'])+'</div></div>'
    h+=f'<p class="note">{e(O["chart_note"])}</p>'
    h+='<h2>Elected: term and pay</h2><p>'+e(O['elected_note'])+'</p>'
    h+=_table(['Office','Name','Term','Pay'],[(R[i]['title'],R[i]['who'],R[i]['term'],R[i]['pay']) for i in ['mayor','council','clerk','attorney','judge']])
    h+='<h2>City Council</h2>'+_table(['Ward','Position','To 31 Dec 2026','Time in office','From 1 Jan 2027','Term'],O['council'])
    h+=f'<p class="note">{e(O["council_note"])} {_src(O["council_src"])}</p>'
    h+='<h2>Hired and appointed: who hires, and pay</h2><p>'+e(O['pay_note'])+f' <span class="note">{_src(["law","code","raise"])}</span></p>'
    h+=_table(['Role','Name','Who hires','Pay'],[(R[i]['title'],R[i]['who'],R[i]['by'],R[i]['pay']) for i in O['departments']+O['other']])
    h+='<h2>Roles</h2>'
    for i in O['elected']+O['departments']+O['other']:
        r=R[i]
        h+=(f'<details id="r-{i}"><summary>{e(r["title"])}: {e(r["who"])}</summary>'
            f'<p><b>Answers to:</b> {e(r["to"])}</p>'+''.join(f'<p><b>{n}:</b> {e(r[k])}</p>' for k,n in (('by','Who hires'),('term','Term'),('pay','Pay')) if r.get(k))+(f'<p><b>What the role does:</b> {e(r["does"])}</p>' if r.get('does') else '')
            +f'<p class="note">{_src(r["src"])}</p></details>')
    h+=f'<p class="note">Names checked {e(O["checked"])}. This tab does not update on the weekly refresh.</p>'
    return h
