# topic rules, first match wins; edit here and rebuild
TOPICS=[
 ('Property clean-up liens', r'clean-?up lien|nuisance structure'),
 ('Bond and elections', r'\bbonds?\b|special election|sales and use tax'),
 ('Signs', r'\bSGN\d|sign(age)? plan|\bsigns?\b'),
 ('Variances and appeals', r'\bVAR\d|variance|appeal|\bwaiver'),
 ('Conditional uses and special permits', r'\bCUP\d|conditional use|special use|temporary use'),
 ('Rezoning', r'\bRZ\d|re-?zon'),
 ('Annexation, plats and easements', r'annex|\bplat\b|right[- ]of[- ]way|easement|vacat|abandon|lot split'),
 ('Code, plans and development rules', r'code of ordinances|development code|comprehensive plan|land use map|street plan|\bUDC\b|amending (chapter|section|sec\.)|engineering manual'),
 ('Streets, drainage and transportation', r'street|road|drain|storm|sidewalk|trail|traffic|transportation|bridge|transit|airport'),
 ('Police, fire, court and animal services', r'police|fire|court|animal|criminal|911|emergency management'),
 ('Parks, library and museum', r'park|recreation|library|museum|adult wellness|activity center|cemetery'),
 ('Water and sewer', r'water|sewer|wastewater'),
 ('Budget, grants and purchases', r'budget|appropriat|grant|purchase|contract|agreement|bid|millage|levy|lien|surplus|reimburse'),
 ('Other city business', r'.'),
]
# ---------- who is asking (used by who.py and pcmin.py) ----------
# The city printed these case numbers wrongly on an agenda; (printed number, hearing date) -> number the city uses elsewhere.
WRONG_NUMBER={('VAR25-0069','2026-01-20'):'VAR25-0669',('VAR26-0404','2026-08-18'):'VAR26-0408',('SGN26016','2026-11-17'):'SGN26-0616',('VAR26-0587','2026-11-17'):'VAR26-0613'}
# Firm names as printed -> one name for counting. Matched on the whole name, lower case, without "Inc", "LLC" and punctuation.
FIRMS={'gss':'GSS, Inc.','crafton tull':'Crafton Tull','crafton & tull':'Crafton Tull','cta':'Crafton Tull','olsson':'Olsson','olsson engineering':'Olsson','best sign':'Best Sign Group','best sign group':'Best Sign Group','best sign studio':'Sign Studio','donohew - dixieland':'Donohew-Dixieland','pwx, llc / grove lot 4':'PWX, LLC / Grove Lot 4',
 'bates & associates':'Bates & Associates','bates and associates':'Bates & Associates','swope engineering':'Swope Consulting','swope consulting':'Swope Consulting','sage partners':'Sage Partners','burckart construction incorporated':'Burckart Construction',
 'pinnacle spring group':'Pinnacle Sign Group','lemons engineering consulting':'Lemons Engineering Consulting','ace sign company':'Ace Sign Company','watkins boyer gray & curry pllc':'Watkins, Boyer, Gray & Curry','watkins boyer gray & curry':'Watkins, Boyer, Gray & Curry',
 'schmelzle & associates':'Schmelzle & Associates','lifetime fitness':'Life Time','first national bank-pinnacle':'First National Bank','first national bank-dixieland':'First National Bank','first national bank downtown rogers':'First National Bank','generations bank':'Generations Bank','lifetime':'Life Time','blew':'Blew & Associates','ken signs':'Ken’s Signs','ken’s signs':'Ken’s Signs','urban threads':'Urban Thread','the grove retail partners':'Grove Retail Partners','engineering services':'Engineering Services, Inc.','verdent studio':'Verdent Studio','wireless edge towers iii':'Wireless EDGE Towers III'}
# Spelling variants of the same representative
PEOPLE={'Caleb Lebow':'Caleb LeBow','Heather MacLeod':'Heather Macleod','Evan MacMahon':'Evan McMahon','Evan McMahon':'Evan McMahon','Allie Karr':'Ali Karr','Kendall Boyce':'Kendele Boyce','Tonya Hewlett':'Tonya Hulett','JJ Jones':'Josh "JJ" Jones','Josh Jones':'Josh "JJ" Jones','Bill Burckart':'William Burckart','Josh Haley':'Joshua Haley','Matt Robinson':'Matthew Robinson'}
# People asking in a business or development capacity (named), with the reason. Everyone else who looks like a person and
# asks about a small residential site is shown as "Property owner (private individual)".
BUSINESS_PEOPLE={'Caleb Lebow':'Caleb LeBow','Heather MacLeod':'Heather Macleod','Louis Froud':'warehouse project','April Hamm':'21-acre development with an engineer','David Allen Dowers':'41-acre site for a home builder','Darrel Donohew':'parcel held by a company','Margarita Fontana':'owner of Anime Cafe','Sunil Panchal':'industrial land to City Low-Intensity','Dustin McLeod':'to City Low-Intensity, with a design firm','Aurelian Cimuca':'to mixed-use zoning, with an engineering firm','John Schmelzle':'principal of Schmelzle & Associates','Phil Swope':'engineer','Matt Loos':'engineer','Shaun Hemsted':'tower company','Panchal-Olrich':'industrial land, same applicant','Nguyen':'9 acres to Highway Commercial'}
PRIVATE_CASES={'RZ25-00699':'two private owners; the address may be a home','RZ25-00682':'0.34-acre residential lot','RZ25-00662':'0.33-acre residential lot','RZ26-00108':'homeowner, backyard unit','VAR25-0722':'homeowner, RV building','VAR26-0023':'homeowner, backyard unit'}
# Representatives printed by mistake: (case, name) -> why it is left out
IGNORE_REPS={('VAR26-0613','Heather Macleod'):'she works for Generations Bank, the report before this one; the agenda names Best Sign Group',('VAR26-0365','Sign Studio'):'the minutes and the request line both name Best Sign Group'}
# Firm of a representative when documents disagree
FIRM_OF={'Mike Jones':'Best Sign Group'}      # the 18 Aug 2026 minutes say the agenda's "Sign Studio" was corrected at the meeting
