"""Schone et al. 2024 (Ambohimena, Madagascar; 10.3390/su16083442). Yearly costs Fig 8, energy Table A3, LCOS Fig 7.
Five homes of five kinds; three machines. Their LCOS includes the machine; here the machine is taken out, so the cost is of supplying power only."""
V=('average homes','low use','high use','low use + night light','high use + night light'); E0=(101.24,43.08,201.76,69.51,196.45)
B=[(29,60,50,0),(20,40,50,0),(44,117,51,0),(22,50,50,0),(45,110,51,0)]
P={'rice huller, usual hours':(1309.15,[(366,1218,64,295),(356,1221,64,295),(382,1221,64,295),(361,1218,64,295),(382,1218,64,295)],(1.37,1.43,1.30,1.41,1.30)),
 'rice huller, free hours':(1309.14,[(107,58,55,113),(102,40,55,111),(114,117,55,110),(105,50,55,111),(114,110,55,112)],(.24,.23,.26,.23,.26)),
 'freezer':(485.,[(128,175,51,199),(115,158,51,199),(146,218,52,199),(121,164,51,199),(147,210,52,199)],(.94,.99,.86,.96,.89))}
L0=(1.37,2.54,1.05,1.76,1.04); ROWS=[]; chk=[]
for i,b in enumerate(B): chk.append(sum(b)/E0[i]/L0[i]-1)
for k,(e,C,L) in P.items():
    for i,(b,c) in enumerate(zip(B,C)):
        s=e/E0[i]; G0,G1=b[0]+b[1],c[0]+c[1]; g=G0/(G0+b[2]); chk.append(sum(c)/(E0[i]+e)/L[i]-1)
        ROWS.append((k,V[i],s,g,(G1/G0-1)/s,(c[2]/b[2]-1)/s,100*((G1+c[2])/(E0[i]+e)/((G0+b[2])/E0[i])-1),100*(L[i]/L0[i]-1)))
if __name__=='__main__':
    print('LCOS rebuilt against printed, 20 values: worst %.1f%%'%(100*max(map(abs,chk))))
    for r in ROWS: print('%-26s%-24s s %5.1f g %.2f m %.2f f %.2f | change without machine %6.1f%%, as printed with machine %6.1f%%'%r)
