import json,urllib.request,urllib.parse,time,sys
from concurrent.futures import ThreadPoolExecutor
A='("mini-grid" OR minigrid OR "mini grid" OR microgrid OR "micro-grid" OR "off-grid")'
B=['("productive use" OR "productive uses" OR "productive load" OR "productive loads" OR "income-generating" OR "anchor load")','(irrigation OR "water pumping")','(mill OR milling OR "agro-processing" OR "cold storage" OR "industrial load" OR "agricultural load")']
C='(LCOE OR "levelised cost" OR "levelized cost" OR "cost of energy" OR "cost of electricity" OR tariff)'
def get(i):
    out=[];cur='*'
    while cur and len(out)<1200:
        q=urllib.parse.urlencode({'filter':f'title_and_abstract.search:{A} AND {B[i]} AND {C},from_publication_date:2010-01-01,to_publication_date:2026-12-31','per-page':100,'cursor':cur,'select':'id,doi,title,publication_year,language,type,open_access,authorships,abstract_inverted_index'})
        for k in range(4):
            try: d=json.load(urllib.request.urlopen('https://api.openalex.org/works?'+q,timeout=40)); break
            except Exception as e: err=e; time.sleep(2)
        else: print(i,'FAILED',err); return i,None,out
        out+=d['results']; cur=d['meta'].get('next_cursor'); n=d['meta']['count']
        if not d['results']: break
    return i,n,out
R={}
for i,n,o in ThreadPoolExecutor(3).map(get,range(3)):
    print('query',i+1,'count',n,'fetched',len(o))
    for r in o:
        a=r.pop('abstract_inverted_index') or {}; r['abs']=' '.join(w for _,w in sorted((p,w) for w,ps in a.items() for p in ps)); r['q']=R.get(r['id'],{}).get('q',[])+[i+1]; R[r['id']]=r
json.dump(list(R.values()),open('search/openalex.json','w')); print('unique',len(R))
