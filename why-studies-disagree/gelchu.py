"""Gelchu et al. 2026, Energy Policy 210, 115058 (Koftu, Ethiopia). Tariff = total present cost / (lifetime x energy). System fixed, spare capacity."""
TPC=2.56e6+.85e6
for T in (20,25):
    print('lifetime',T,{k:(round(TPC/(T*12)/(e*30),3),'paper',p) for k,(e,p) in dict(S1=(887,.42),S2=(1065,.35),S3=(936,.41)).items()})
print('energy check: base 430 + 225 x 2 =',430+450,'| S2 +10 mills x 18, -1 household =',887+180-2,'| S3 +2 mills x 26, -1 household =',887+52-2)
for n,e in(('10 daily mills',1065),('2 non-daily mills',936)): s=e/887-1; print(n,'added energy %.1f%%, limit %.1f%%, paper text %s'%(100*s,-100*s/(1+s),'-17%' if e==1065 else '(0.42 to 0.41)'))
