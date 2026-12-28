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
            f'<b>{e(r["title"])}</b><span>{e(r["who"])}</span></button>')

def section():
    h='<h2>Who runs the city</h2>'
    h+='<div class="tile"><h3>Who is the comptroller, and who do they report to?</h3>'+''.join(f'<p>{e(p)}</p>' for p in O['comptroller'])+f'<p class="note">{_src(["code","d28","d46"])}</p></div>'
    h+=f'<h2>Org chart</h2><p class="note">Layout follows the city’s own 2027 chart ({_src(["book"])}). Tap a box for the role.</p>'
    h+='<div class="org"><div class="ob top"><b>Citizens (voters)</b></div><p class="ol">elect</p>'
    h+='<div class="row">'+''.join(_box(i) for i in O['elected'])+'</div>'
    h+='<p class="ol">Departments under the Mayor</p><div class="row dep">'+''.join(_box(i) for i in O['departments'])+'</div></div>'
    h+='<h2>City Council</h2><div class="scroll"><table><thead><tr><th>Ward</th><th>Position</th><th>Through 31 Dec 2026</th><th>From 1 Jan 2027</th></tr></thead><tbody>'
    h+=''.join('<tr>'+''.join(f'<td>{e(str(c))}</td>' for c in row)+'</tr>' for row in O['council'])
    h+=f'</tbody></table></div><p class="note">{_src(["book"])}</p>'
    h+='<h2>Roles</h2>'
    for i in O['elected']+O['departments']+O['other']:
        r=R[i]
        h+=(f'<details id="r-{i}"><summary>{e(r["title"])}: {e(r["who"])}</summary>'
            f'<p><b>Answers to:</b> {e(r["to"])}</p>'+(f'<p><b>What the role does:</b> {e(r["does"])}</p>' if r.get('does') else '')
            +f'<p class="note">{_src(r["src"])}</p></details>')
    h+=f'<p class="note">Names checked {e(O["checked"])}. This tab does not update on the weekly refresh.</p>'
    return h
