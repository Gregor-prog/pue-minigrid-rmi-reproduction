"""Wamalwa thesis 2024, chapter 4 (300 homes, plus 30, 60 or 75 ha of irrigation). Energy is not printed, so it is worked out:
total cost = known sizes x known prices (Tables 4.4, C.5) / their share (Fig 4.7); energy = yearly cost / LCOE (Fig 4.6).
Second route for energy: the solar sizing rule, eq 4.1 (PV x 0.77 x sun hours)."""
import numpy as np
crf=lambda r,n=20:r/(1-(1+r)**-n)
S={'Nigeria':(.17,5.39,[(30,16,90),(154,41,120),(176,44,140),(185,48,140)],[.73,.39,.38,.41],[(20,4,12,7,42,16),(38,4,5,8,33,13),(40,4,6,8,30,13),(35,3,5,7,37,13)]),
 'Zambia':(.19,5.61,[(27,16,90),(112,39,127),(150,45,130),(155,47,130)],[.80,.49,.42,.48],[(19,4,11,6,42,18),(31,4,6,7,38,14),(31,3,5,7,34,20),(31,4,7,5,40,13)]),
 'Ethiopia':(.16,6.10,[(26,16,90),(36,16,127),(45,20,142),(50,23,142)],[.67,.65,.72,.83],[(18,4,12,7,43,15),(18,3,10,4,51,13),(19,3,10,5,48,13),(20,3,8,4,52,12)])}
N=('homes','30 ha','60 ha','75 ha')
def case(c,i,w=None):
    r,sun,size,L,sh=S[c]; pv,gen,bat=size[i]; a=sh[i] if w is None else w; l=L[i] if w is None else w[6]
    T=(pv*(631+514)+gen*400)/((a[0]+a[1])/100); E=T*crf(r)/l; G=sum(a[:4]); net=a[4]; g=G/(G+net)
    return dict(T=T,E=E,g=g,gen=T*g,net=T*(1-g),Epv=pv*.77*sun*365,L=l,k=T*crf(r))
def pair(a,b): s=b['E']/a['E']-1; return s,a['g'],(b['gen']/a['gen']-1)/s,(b['net']/a['net']-1)/s
ROWS=[]; rng=np.random.default_rng(1)
for c in S:
    A=case(c,0); r=S[c]
    for i in(1,2,3):
        B=case(c,i); s,g,m,f=pair(A,B); D=[]
        for _ in range(4000):   # every printed number can be off by its rounding
            q=[np.r_[np.array(r[4][j])+rng.uniform(-.5,.5,6),r[3][j]+rng.uniform(-.005,.005)] for j in(0,i)]; D.append(pair(case(c,0,q[0]),case(c,i,q[1])))
        ROWS.append((c,N[i],s,g,m,f,100*(r[3][i]/r[3][0]-1),np.percentile(D,[5,95],axis=0),B))
if __name__=='__main__':
    for c in S:
        for i in range(4): d=case(c,i); print(f"{c:9s}{N[i]:6s} total ${d['T']:8.0f} energy {d['E']/1e3:6.1f} MWh, from solar size {d['Epv']/1e3:6.1f} | network ${d['net']:7.0f} | LCOE {d['L']}")
    for c,n,s,g,m,f,p,R,B in ROWS: print(f"{c:9s}{n:6s} s {s:5.2f} [{R[0,0]:.2f},{R[1,0]:.2f}] g {g:.2f} m {m:5.2f} [{R[0,2]:.2f},{R[1,2]:.2f}] f {f:5.2f} [{R[0,3]:.2f},{R[1,3]:.2f}] published {p:6.1f}% if other costs fixed {100*s*(g*m-1)/(1+s):6.1f}%")
    print('last step 60 -> 75 ha:',{c:round(100*(S[c][3][3]/S[c][3][2]-1),1) for c in S})
