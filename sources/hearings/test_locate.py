import locate as L, math
def m(a,b): return math.hypot((a[0]-b[0])*89600,(a[1]-b[1])*111000)
def one(t):
    r=L.locate(t); assert r, 'nothing found: '+t; return r[0]
def check(t,how,near=None,label=None):
    z=one(t); bad=z['how']!=how or (near and m(z['ll'],near)>250) or (label and z['t']!=label)
    print('FAIL' if bad else 'ok  ',t,'->',z['t'],z['how'],z['ll'],z['n'])
    return bool(bad)
f=0
f+=check('rezone at 801 N. 7th Street from','exact',[-94.1242,36.3420])      # was 17th St
f+=check('Lien at 1029 S. B Street, Rogers','exact',[-94.1144,36.3226])
f+=check('Lien Located At 800 N. 7th Street In','exact',[-94.1245,36.3420])
f+=check('At 1406 SERVI W. Beech Drive Rogers','exact')
f+=check('Property Identified As Parcel Number 02-04608-000 Located At W. Hendrix','parcel')
f+=check('intersection of W. Pleasant Grove Road and S. 28th Place from','corner')
f+=check('rezone 13.47 acres off of S. Pope Road from','street')
f+=check('Final Plat Of Crescent View Phase 3 Subdivision, Rogers','subdivision')
assert not L.locate('Amending The 2026 Budget To Appropriate $15,794.00 From General Fund Reserves')
assert not L.locate('a wall sign of approximately 81 square feet, exceeding the 30 square foot limit')
print('failures',f)
g=0
g+=check('Final Plat Of Lot 5 Stoney Brook Place, Rogers, Benton','subdivision')
g+=check('Certain Territory On South First Street Into The City','street')
g+=check('building near the corner of Walnut Creek Parkway and Oak Street, roughly','corner')
print('new failures',g)
