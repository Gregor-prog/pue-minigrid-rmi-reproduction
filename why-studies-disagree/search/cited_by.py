import json,urllib.request,urllib.parse,time,re
from concurrent.futures import ThreadPoolExecutor
def J(u):
    for k in range(4):
        try: return json.load(urllib.request.urlopen(u,timeout=25))
        except urllib.error.HTTPError as e: err=e; time.sleep(4 if e.code==429 else 1)
        except Exception as e: err=e; time.sleep(1)
    print('failed',u[:110],err); return {}
R=json.load(open('search/openalex.json')); B='https://api.openalex.org/works'
ids={'Farthing':R[91]['id'].split('/')[-1],'Jimoh':R[120]['id'].split('/')[-1],'Wu':R[128]['id'].split('/')[-1],'Gelchu':R[136]['id'].split('/')[-1],'Bangladesh2018':R[28]['id'].split('/')[-1]}
for n,q in (('Kyriakarakos','Kyriakarakos maize flour mill rural Rwanda mini-grid productive'),('Booth','Productive Use of Energy in African Micro-Grids: Technical and Business Considerations')):
    d=J(B+'?'+urllib.parse.urlencode({'search':q,'per-page':3,'select':'id,title,publication_year,cited_by_count'})).get('results',[])
    if d: ids[n]=d[0]['id'].split('/')[-1]; print(n,'->',d[0]['title'],d[0]['publication_year'],d[0]['cited_by_count'])
def cb(x):
    n,w=x; return n,J(B+'?'+urllib.parse.urlencode({'filter':'cites:'+w,'per-page':100,'select':'id,doi,title,publication_year,open_access,abstract_inverted_index'})).get('results',[])
seen={r['id'] for r in R}|{r['id'] for r in json.load(open('search/citing.json'))}; out={}
for n,o in ThreadPoolExecutor(2).map(cb,ids.items()):
    print(n,len(o))
    for r in o:
        if r['id'] in seen or r['id'] in out: continue
        a=r.pop('abstract_inverted_index') or {}; r['abs']=' '.join(w for _,w in sorted((p,w) for w,ps in a.items() for p in ps)); out[r['id']]=r
json.dump(list(out.values()),open('search/citing2.json','w')); print('new unique',len(out))
for r in out.values():
    t=(r['title'] or '')+' '+r['abs']
    if re.search(r'productive|irrigat|mill|agro|cold|industr|e-mobil|electric vehicle|load profile|demand',t,re.I) and re.search(r'mini-?grid|micro-?grid|off-grid',t,re.I) and (re.search(r'LCOE|levelli?[sz]ed|cost of e|tariff|unit cost',t) or not r['abs']):
        S=[x for x in re.split(r'(?<=[.;])\s',r['abs']) if re.search(r'LCOE|levelli?[sz]ed|cost of e|tariff|unit cost',x)]
        print('-',r['publication_year'],'OA' if r['open_access']['is_oa'] else '--',(r['title'] or '')[:120],r['doi'],'>>',' '.join(S)[:260])
