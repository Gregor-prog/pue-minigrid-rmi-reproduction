"""One table for the first five studies; tests of the idea in PLAN.md."""
import json,numpy as np
R=json.load(open('results/nrel.json')); T=json.load(open('../shared-costs/results/t9.json')); t1=json.load(open('../shared-costs/results/t1.json')); t7=json.load(open('../shared-costs/results/t7_disc.json'))
ch=lambda s,g,m,f:100*s*(g*m+(1-g)*f-1)/(1+s)
def add(study,case,s,g,m,f,pub,f0=None): R.append(dict(study=study,case=case,s=s,g=g,m=m,f=f,pub=pub,reb=ch(s,g,m,f),f0=ch(s,g,m,0) if f0 is None else f0,m0=ch(s,g,0,f),limit=-100*s/(1+s)))
for c in('Zambia','Kenya'):
    for k,n in((2,'all farm loads'),(3,'peak not raised')):
        r=T[f'{c}{k}']; add('Farthing 2023 '+c,n,r['s'],r['g'],r['m'],r['f'],r['their_change'])
# Kyriakarakos 2020, Tables 6-8, cases 1.1 -> 2.1. O&M is 1% of capital; annuity from their NPC, CAPEX, OPEX
an=(43335-40921)/449; N=33500*(1+.01*an); G0,G1=43335-N,44320-N; s=(44320/1.811)/(43335/3.164)-1
add('Kyriakarakos 2020','maize mill',s,G0/43335,(G1/G0-1)/s,0.,100*(1.811/3.164-1))
g=.132
for r in t1:
  if r['rmi'] is not None: s=-r['free']/(100+r['free']); add('RMI 2024',r['load'],s,g,r['disc']['m_spare'],0.,r['rmi'])
# Gelchu 2026 (fixed plant, spare capacity; generation 75% of cost) and Ghana 2024 (generation only, so f does not apply; f=0 is a placeholder and is left out of the f test)
for n,e,p in(('10 mills',1065,.35/.42),('2 mills',936,.41/.42)): add('Gelchu 2026',n,e/887-1,.75,0.,0.,100*(p-1))
from ghana import C as GH
sg=GH[3]['E']/GH[1]['E']-1
for n,a,b in(('50% solar',.435,.415),('70% solar',.377,.336),('90% solar',.308,.262)): add('Ghana 2024','factory, '+n[:3],sg,1.,((1+sg)*b/a-1)/sg if n[0]!='5' else (GH[3]['npc']/GH[1]['npc']-1)/sg,0.,100*(b/a-1))
# Jimoh 2025 (generation-type costs only as far as published; f does not apply, placeholder 0)
from jimoh import ROWS
for n,sj,mj,c in ROWS: add('Jimoh 2025',n,sj,1.,mj,0.,c)
from kwale_togo import ROWS as KT
for st,n,sk,mk,c,_ in KT: add(st,n,sk,1.,mk,0.,c)
# Wamalwa thesis 2024: energy worked out from cost shares; the two larger Ethiopian cases are flagged (two routes to the energy differ by 18% and 32%)
from wamalwa import ROWS as WM
for c,n,sw,gw,mw,fw,p_,_,_B in WM: add('Wamalwa 2024 '+c,n,sw,gw,mw,fw,p_)
from madagascar import ROWS as MG
for k_,v_,sg_,gg_,mg_,fg_,p_,_ in MG: add('Madagascar 2024 '+k_.split(',')[0].replace('rice ',''),(k_.split(', ')[-1]+', '+v_).replace('freezer, ',''),sg_,gg_,mg_,fg_,p_)
json.dump(R,open('results/all_cases.json','w'),indent=1)
print(f"{'study':24s}{'case':16s}{'s':>6s}{'g':>6s}{'m':>6s}{'f':>6s}{'gen':>6s}{'other':>6s}{'publ':>7s}{'rebuilt':>8s}{'f=0':>7s}{'limit':>7s}")
for r in R: print(f"{r['study']:24s}{r['case']:16s}{r['s']:6.2f}{r['g']:6.2f}{r['m']:6.2f}{r['f']:6.2f}{r['g']*r['m']:6.2f}{(1-r['g'])*r['f']:6.2f}{r['pub']:7.1f}{r['reb']:8.1f}{r['f0']:7.1f}{r['limit']:7.1f}")
def auc(x,y): a,b=x[y],x[~y]; return np.mean([(p>q)+.5*(p==q) for p in a for q in b])
A={k:np.array([r[k] for r in R]) for k in('s','g','m','f','pub','reb','f0','m0','limit')}; up=A['pub']>0
cl=np.array([r['study'].split()[0] for r in R]); print('\ncases',len(up),'published rises',up.sum())
for lab,mask in(('all',cl!=''),('only studies where f applies',~np.isin(cl,('Ghana','Jimoh','Kwale','Togo'))),('NREL report only',cl=='NREL'),('NREL+Farthing',(cl=='NREL')|(cl=='Farthing'))):
    print(lab,'how well each one alone separates rises from falls (0.5 = no better than a coin, 1 = perfect):',{k:round(float(auc(v[mask],up[mask])),2) for k,v in dict(f=A['f'],m=A['m'],g=A['g'],gen=A['g']*A['m'],other=(1-A['g'])*A['f']).items()})
print('rises that become falls with other costs fixed:',int((up&(A['f0']<0)).sum()),'of',int(up.sum()),'; with free generation instead:',int((up&(A['m0']<0)).sum()))
print('rises: share of the lost fall due to other costs',np.round(((1-A['g'])*A['f']/(A['g']*A['m']+(1-A['g'])*A['f']))[up],2))
short=A['reb']-A['limit']; oth=A['s']/(1+A['s'])*100*(1-A['g'])*A['f']
q=(A['reb'])/A['limit']; q0=A['f0']/A['limit']
for c in dict.fromkeys(cl): k=cl==c; print(f"{c:14s} n={k.sum():2d} part of the possible fall reached: as published rule median {np.median(q[k]):.2f} (range {q[k].min():.2f} to {q[k].max():.2f}); other costs fixed {np.median(q0[k]):.2f} ({q0[k].min():.2f} to {q0[k].max():.2f})")
print('ESMAP Table 1.9 40%/22% LCOE ratios',[round(b/a,3) for a,b in((.36,.20),(.31,.17),(.27,.15),(.24,.13),(.21,.12))],'22/40 =',.55)
gen=A['g']*A['m']; ot=(1-A['g'])*A['f']; print('\nLost part of the possible fall (0 = all reached, 1 = none, >1 = a rise), median, split into generation + other costs')
for c in('NREL','Farthing','Kyriakarakos','RMI'): k=cl==c; print(f"{c:13s} total {np.median((gen+ot)[k]):.2f}  generation {np.median(gen[k]):.2f}  other {np.median(ot[k]):.2f}  | g {np.median(A['g'][k]):.2f} m {np.median(A['m'][k]):.2f} f {np.median(A['f'][k]):.2f}")
k=(cl=='NREL')|(cl=='Farthing'); print('NREL+Farthing: other costs as share of all lost fall: pooled %.2f, median case %.2f'%(ot[k].sum()/(gen+ot)[k].sum(),np.median((ot/(gen+ot))[k])))
none=np.array([r['disc']['m_none'] for r in t1 if r['rmi'] is not None]); print('RMI if every load needs new plant: m',np.round(none,2),' generation part',np.round(.132*none,2))
print('Same m as NREL hybrid (median %.2f) but with RMI g: generation part %.2f instead of %.2f'%(np.median(A['m'][:7]),.132*np.median(A['m'][:7]),np.median(gen[:7])))

no=(cl!='NREL')&(cl!='Farthing'); print('\nRises outside NREL authors:',int((up&no).sum()),'of',int(no.sum()),'| all rises have g*m + (1-g)*f > 1:',bool(((gen+ot)[up]>1).all()),'| published rises with g*m alone > 1:',int((gen[up]>1).sum()),'of',int(up.sum()))
fa=~np.isin(cl,('Ghana','Jimoh','Kwale','Togo')); print('rises where f applies that become falls with f=0:',int((up&fa&(A['f0']<0)).sum()),'of',int((up&fa).sum()))
print('m: rises median %.2f (min %.2f), falls or no change median %.2f (max %.2f)'%(np.median(A['m'][up]),A['m'][up].min(),np.median(A['m'][~up]),A['m'][~up].max()))

flag=np.array([r['study']=='Wamalwa 2024 Ethiopia' and r['case'] in('60 ha','75 ha') for r in R]); wm=cl=='Wamalwa'
for lab,k in(('f applies, all',fa),('f applies, without the two flagged Ethiopian cases',fa&~flag),('f applies, without Wamalwa',fa&~wm)):
    print(lab,'n',int(k.sum()),'rises',int((up&k).sum()),{x:round(float(auc(A[x][k],up[k])),2) for x in('m','f','g')},'rises that become falls with f=0:',int((up&k&(A['f0']<0)).sum()),'; with m=0:',int((up&k&(A['m0']<0)).sum()))
print('rises, main part of the cost added per kWh: generation larger',int((up&(gen>ot)).sum()),', other costs larger',int((up&(ot>gen)).sum()),[ (r['study'],r['case']) for r,u,x in zip(R,up,ot>gen) if u and x])
