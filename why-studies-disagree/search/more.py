import json,urllib.request,urllib.parse,time
src=open('search/run.py').read().split('def get')[0]; exec(src)
R={r['id']:r for r in json.load(open('search/openalex.json'))}
f=f'title_and_abstract.search:{A} AND {B[1]} AND {C},from_publication_date:2010-01-01,to_publication_date:2026-12-31'
new=0
for pg in range(1,9):
    q=urllib.parse.urlencode({'filter':f,'per-page':100,'page':pg,'select':'id,doi,title,publication_year,language,type,open_access,authorships,abstract_inverted_index'})
    for k in range(3):
        try: d=json.load(urllib.request.urlopen('https://api.openalex.org/works?'+q,timeout=25)); break
        except urllib.error.HTTPError as e: print(pg,e.code,e.read()[:200]); time.sleep(3)
        except Exception as e: print(pg,e); time.sleep(2)
    else: break
    print('page',pg,'of',d['meta']['count'],len(d['results']))
    for r in d['results']:
        a=r.pop('abstract_inverted_index') or {}; r['abs']=' '.join(w for _,w in sorted((p,w) for w,ps in a.items() for p in ps)); o=R.get(r['id']); r['q']=sorted(set((o or {}).get('q',[])+[2])); new+=o is None; R[r['id']]=r
    if len(d['results'])<100: break
json.dump(list(R.values()),open('search/openalex.json','w')); print('new',new,'unique',len(R))
