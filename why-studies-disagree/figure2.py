"""Figure 2: what an added kWh costs, as a share of what a present kWh costs, for chosen cases (one or two per study)."""
import json, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
R={(r['study'],r['case']):r for r in json.load(open('results/all_cases.json'))}
C=[(('Jimoh 2025','1 irrigation'),'Tanzania, Dodoma: pumping morning and night'),(('Jimoh 2025','1 daytime'),'Same pumps, daytime'),(('Wamalwa 2024 Ethiopia','75 ha'),'Ethiopia: far farms, little pumping'),(('Wamalwa 2024 Nigeria','75 ha'),'Nigeria: equally far, much pumping'),
(('NREL hybrid','10kW Dec-Feb'),'NREL model: mill, three months a year'),(('NREL hybrid','10kW 50%'),'Same mill, all year, well used'),(('Madagascar 2024 huller','usual hours, high use'),'Madagascar: rice mill, usual hours'),(('Madagascar 2024 huller','free hours, high use'),'Same mill, free to follow the sun'),
(('Kwale 2026','evening +14 kWh/d'),'Tanzania, Kwale Island: evening load'),(('Kwale 2026','day +14 kWh/d'),'Same load, daytime'),(('Ghana 2024','factory, 50%'),'Ghana: factory, mostly new equipment'),(('Gelchu 2026','10 mills'),'Ethiopia: flour mills, spare capacity'),(('RMI 2024','oil_palm'),'Nigeria, RMI model: oil palm, spare capacity')]
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8.5,'pdf.fonttype':42}); I,M='#222222','#6b6b6b'
fig,ax=plt.subplots(figsize=(7.1,4.6)); n=len(C)
for i,(k,l) in enumerate(C):
    r=R[k]; a=r['g']*r['m']; b=(1-r['g'])*r['f']; y=n-1-i; t=a+b
    ax.barh(y,a,.62,color='#0072B2',edgecolor='white',lw=1); ax.barh(y,b,.62,left=a,color='#E69F00',edgecolor='white',lw=1); ax.text(max(t,0)+.05,y,f'{t:.2f}',va='center',color=I,bbox=dict(fc='white',ec='none',pad=.6))
ax.axvline(1,color=I,lw=1); ax.text(1.03,n-.35,'above 1: power gets dearer',color=M,style='italic',va='bottom'); ax.text(.97,n-.35,'below 1: cheaper',color=M,style='italic',ha='right',va='bottom')
ax.set_yticks(range(n),[l for _,l in C][::-1]); ax.set_ylim(-.6,n+.1); ax.set_xlim(0,4.5); ax.set_xlabel('Cost of a kWh for the new load ÷ cost of a kWh before'); ax.tick_params(length=0,colors=I)
for s in('top','right','left'): ax.spines[s].set_visible(False)
ax.legend(handles=[plt.Rectangle((0,0),1,1,color='#0072B2',label='Making the power (panels, battery, fuel)'),plt.Rectangle((0,0),1,1,color='#E69F00',label='Other costs (wires, set-up, staff)')],loc='lower right',frameon=False)
fig.tight_layout(); fig.savefig('figures/figure2.pdf'); fig.savefig('figures/figure2.png',dpi=220)
for k,l in C: r=R[k]; print(l,round(r['g']*r['m'],2),round((1-r['g'])*r['f'],2),'published %.1f'%r['pub'])
