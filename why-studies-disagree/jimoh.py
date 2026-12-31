"""Jimoh et al. 2025, Environ. Res. Lett. 20 074053 (Tanzania, Imperial College London). Table 2 + open load files (zenodo 14946607), year 1.
Reports LCUE (cost per kWh used). s from the load files; m from LCUE and s (g = 1 if the model is generation only)."""
import json,numpy as np
D=json.load(open('data/jimoh_year1_MWh.json'))
T=[(1,'ref','Location1Reference',105,320,.55),(1,'irrigation','Location1Irrigation',360,1450,1.19),(1,'daytime','Location1coordinated',310,450,.78),(1,'two seasons','Location1bimodalcoordinated',360,330,.54),
(2,'ref','Location2Reference',110,345,.58),(2,'irrigation','Location2irrigation',350,1500,.86),(2,'daytime','Location2coordinated',350,350,.60),(2,'two seasons','Location2bimodalcoordinated',400,320,.54),
(3,'ref','Location3Reference',110,325,.57),(3,'irrigation','Location3irrigation',500,2200,1.30),(3,'daytime','Location3coordinated',460,340,.80),(3,'two seasons','Location3bimodalcoordinated',450,350,.57),
(2,'best crops','Coordinatedoptimised',650,470,.54)]
E=np.array([D[t[2]] for t in T]); pv,b,L=(np.array([t[i] for t in T],float) for i in(3,4,5)); C=E*L  # k$/yr
def fit(X):
    k=np.linalg.lstsq(X/C[:,None],np.ones(len(C)),rcond=None)[0]; return k,X@k/C
def loo(X):
    r=[]
    for i in range(len(C)):
        j=np.arange(len(C))!=i; k=np.linalg.lstsq(X[j]/C[j,None],np.ones(j.sum()),rcond=None)[0]; r.append(X[i]@k/C[i])
    return np.array(r)
ROWS=[]
for t,e in zip(T,E):
    if t[1]=='ref': continue
    r=[x for x in T if x[0]==t[0] and x[1]=='ref'][0]; e0=D[r[2]]; s=e/e0-1; ch=100*(t[5]/r[5]-1); m=((1+s)*t[5]/r[5]-1)/s; ROWS.append((f'{t[0]} {t[1]}',s,m,ch))
if __name__=='__main__':
    for n,X in(('PV + battery',np.c_[pv,b]),('PV + battery + fixed',np.c_[pv,b,np.ones(13)]),('PV + battery + energy',np.c_[pv,b,E])):
        k,q=fit(X); l=loo(X); print(n,'coef k$/yr',np.round(k,4),'rebuilt/published',np.round(q,3),'max err %.1f%%, leave-one-out max %.1f%%'%(100*abs(q-1).max(),100*abs(l-1).max()))
    for r in ROWS: print('%-14s s %.2f m %.2f change %+.1f%% limit %.1f%%'%(*r,-100*r[1]/(1+r[1])))
