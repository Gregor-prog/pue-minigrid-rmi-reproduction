"""Exact bar heights from the vector charts, Figs 16-21 of Booth et al. (2018). Axis from tick-label positions."""
import re,subprocess,sys,json,tempfile,numpy as np
P=sys.argv[1]; T=tempfile.mkdtemp()+'/'
N=['original','10kW 33%','2.5kW 33%','10kW 50%','10kW 16.5%','10kW Nov-Apr','10kW Dec-Feb','10kW harvest']
def bars(p):
    subprocess.run(['pdftocairo','-svg','-f',str(p),'-l',str(p),P,T+f'b{p}.svg']); s=open(T+f'b{p}.svg').read(); o=[]
    for c,d in re.findall(r'<path[^>]*fill="rgb\(([^)]*)\)"[^>]*\bd="([^"]*)"',s):
        if c.replace(' ','') in('0%,0%,0%','100%,100%,100%'): continue
        for a,b,x,e in re.findall(r'M ([\d.]+) ([\d.]+) L ([\d.]+) [\d.]+ L [\d.]+ ([\d.]+)',d):
            if abs(float(x)-float(a))>5.6: o.append((min(float(b),float(e)),max(float(b),float(e)),float(a)))
    return o
def ticks(p):
    x=subprocess.run(['pdftotext','-bbox','-f',str(p),'-l',str(p),P,'-'],capture_output=True,text=True).stdout
    return [(float(xm),(float(a)+float(b))/2,w) for xm,a,b,w in re.findall(r'xMin="([\d.]+)" yMin="([\d.]+)" xMax="[\d.]+" yMax="([\d.]+)">([^<]*)<',x)]
def chart(p,base,ng,pat):
    B=sorted([b for b in bars(p) if abs(b[1]-base)<.6],key=lambda b:b[2]); assert len(B)==8*ng,(p,base,len(B)); lo=min(b[0] for b in B)
    t=[(y,float(w.strip('$').replace(',',''))) for x,y,w in ticks(p) if re.fullmatch(pat,w) and lo-60<y<base+8 and x<B[0][2]]
    y,v=np.array(t).T; k,c=np.polyfit(y,v,1); r=np.abs(np.polyval([k,c],y)-v).max(); v0=v.min()
    return [[round(v0-k*(b[1]-b[0]),4) for b in B[i*8:i*8+8]] for i in range(ng)],len(t),float(r/np.ptp(v))
D={}
for key,p,base,ng,pat in [(('h_lcoe',),47,421.0,1,r'\$\d\.\d\d'),(('h_capex','h_lcc'),48,288.1,2,r'\$[\d,]+'),(('h_pv','h_gen'),48,673.4,2,r'\d{1,2}'),(('b_lcoe',),49,281.7,1,r'\$\d\.\d\d'),(('b_capex','b_lcc'),49,607.3,2,r'\$[\d,]+'),(('b_pv','b_inv','b_kwh'),50,319.7,3,r'\d{1,2}')]:
    v,n,r=chart(p,base,ng,pat); print(key,'ticks',n,'axis fit err %.4f'%r)
    for k,x in zip(key,v): D[k]=x
D['name']=N; D['kwh']=[19711,26601,21433,30111,23156,22573,21380,26045]; D['peak']=[5.71,12.42,5.71,12.42,12.42,12.42,12.42,12.42]
json.dump(D,open('data/nrel.json','w'),indent=1)
for k in D: print(k,D[k])
af=(1-1.15**-20)/.15; E=np.array(D['kwh'])
for s in 'hb': print(s,'LCC/(af15*E) / LCOE',np.round(np.array(D[s+'_lcc'])/(af*E)/np.array(D[s+'_lcoe']),4))
pv,inv,b,cap=[np.array(D['b_'+k]) for k in('pv','inv','kwh','capex')]
eq=1800*pv+900*inv+400*b; rest=cap-eq; print('PV-battery: capex - equipment',np.round(rest)); print(' less 20000, per 1200:',np.round((rest-20000)/1200,2),' PV',np.round(pv,1),'inv',np.round(inv,1))
