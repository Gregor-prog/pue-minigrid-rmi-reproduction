"""Numbers quoted in the new paper that are not already in combine.py."""
import json,numpy as np
from wamalwa import S,N,case,crf
from main_figure import col
R=json.load(open('results/all_cases.json')); st=lambda r:r['study'].split()[0]
ch=lambda r,m=None,f=None:100*r['s']*(r['g']*(r['m'] if m is None else m)+(1-r['g'])*(r['f'] if f is None else f)-1)/(1+r['s'])
up=[r for r in R if r['pub']>0]; NOF=('Ghana','Jimoh','Kwale','Togo'); eps=1e-9
print('rises',len(up),'by study',{k:sum(st(r)==k for r in up) for k in dict.fromkeys(map(st,R))})
print('if added power cost no more than present power (m<=1): rises that stop being rises',sum(ch(r,m=min(r['m'],1))<=eps for r in up),'of',len(up)); print('  remaining:',[(r['study'],r['case'],round(ch(r,m=min(r['m'],1)),1)) for r in up if ch(r,m=min(r['m'],1))>eps])
a=[r for r in up if st(r) not in NOF]; print('where other costs are counted: rises',len(a),'stop with f=0:',sum(ch(r,f=0)<=eps for r in a),'stop with m<=1:',sum(ch(r,m=min(r['m'],1))<=eps for r in a),'remaining with f=0:',[(r['study'],r['case'],round(ch(r,f=0),1)) for r in a if ch(r,f=0)>eps])
for lab,k in(('part-year or night',True),('other',False)):
    v=[r for r in R if col(r)==k]; m=[r['m'] for r in v]; print(lab,'n',len(v),'rises',sum(r['pub']>0 for r in v),'m median %.2f, quartiles %.2f-%.2f'%(np.median(m),*np.percentile(m,[25,75])))
    print('   studies:',sorted(set(map(st,v))))
print('per study: median m, g, f'); 
for k in dict.fromkeys(map(st,R)): v=[r for r in R if st(r)==k]; print('  %-13s n %2d  g %.2f  m %.2f (%.2f to %.2f)  f %.2f (%.2f to %.2f)'%(k,len(v),np.median([r['g'] for r in v]),np.median([r['m'] for r in v]),min(r['m'] for r in v),max(r['m'] for r in v),np.median([r['f'] for r in v]),min(r['f'] for r in v),max(r['f'] for r in v)))
print('\nWires: yearly cost of the added network (with its O&M) per added kWh')
for c in S:
    A=case(c,0); r=S[c][0]
    for i in(1,2,3):
        B=case(c,i); print('  %-9s%-6s $%.2f/kWh against present LCOE %.2f; added energy %.0f MWh; added network $%.0fk; using solar-size energy $%.2f'%(c,N[i],(B['net']-A['net'])*crf(r)/(B['E']-A['E']),A['L'],(B['E']-A['E'])/1e3,(B['net']-A['net'])/1e3,(B['net']-A['net'])*crf(r)/(B['Epv']-A['Epv'])))
print('\nleave one study out: AUC of m over all'); 
for k in dict.fromkeys(map(st,R)):
    v=[r for r in R if st(r)!=k]; u=[r['m'] for r in v if r['pub']>0]; d=[r['m'] for r in v if r['pub']<=0]; print('  without',k,round(np.mean([(p>q)+.5*(p==q) for p in u for q in d]),2),'rises',len(u))
