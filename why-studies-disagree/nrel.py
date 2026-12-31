"""NREL (Booth et al. 2018): split published life cycle cost into generation and the rest, check it, compute s g m f, hold set-up cost fixed."""
import json,numpy as np
D=json.load(open('data/nrel.json')); af=(1-1.15**-20)/.15; E=np.array(D['kwh'],float); pk=np.array(D['peak'])
lab=3800*af; other=20000+1200*pk+lab
pv,b,cap,lcc=[np.array(D['b_'+k]) for k in('pv','kwh','capex','lcc')]
X=(lcc-cap-(36*pv+25*b)*af-lab-20000)/1200
print('Which kW is the $1,200/kW charged on? kW implied by PV-battery cases:',np.round(X,2)); print('  peak load:',pk)
reb=cap+(36*pv+25*b)*af+other; print('PV-battery LCC rebuilt/published:',np.round(reb/lcc,4))
out=[]
for s_,lab_ in(('h','hybrid'),('b','PV-battery')):
    L=np.array(D[s_+'_lcoe']); C=np.array(D[s_+'_lcc']); G=C-other; g=G[0]/C[0]
    print(lab_,'g=%.2f'%g); print(f"{'case':14s}{'s':>6s}{'m':>7s}{'f':>7s}{'gm':>7s}{'(1-g)f':>8s}{'publ%':>8s}{'rebuilt%':>9s}{'f=0 %':>8s}{'m=0 %':>8s}{'limit%':>8s}")
    for i in range(1,8):
        s=E[i]/E[0]-1; m=(G[i]/G[0]-1)/s; f=(other[i]/other[0]-1)/s; q=lambda m,f:100*s*(g*m+(1-g)*f-1)/(1+s)
        r=dict(study='NREL '+lab_,case=D['name'][i],s=s,g=g,m=m,f=f,pub=100*(L[i]/L[0]-1),reb=q(m,f),f0=q(m,0),m0=q(0,f),limit=-100*s/(1+s)); out.append(r)
        print(f"{r['case']:14s}{s:6.2f}{m:7.2f}{f:7.2f}{g*m:7.2f}{(1-g)*f:8.2f}{r['pub']:8.1f}{r['reb']:9.1f}{r['f0']:8.1f}{r['m0']:8.1f}{r['limit']:8.1f}")
json.dump(out,open('results/nrel.json','w'),indent=1)
