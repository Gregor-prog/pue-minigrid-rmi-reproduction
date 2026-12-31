"""Main figure: every comparison on one line per site. Static, print."""
import json, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
R=json.load(open('results/all_cases.json'))
part={'NREL hybrid':('10kW Nov-Apr','10kW Dec-Feb','10kW harvest'),'NREL PV-battery':('10kW Nov-Apr','10kW Dec-Feb','10kW harvest'),
 'Jimoh 2025':('1 irrigation','1 daytime','2 irrigation','2 daytime','3 irrigation','3 daytime'),'Kwale 2026':('evening +14 kWh/d',)}
def row(r):
    s=r['study']
    return s+' '+r['case'][0] if s=='Jimoh 2025' else s
name={'Jimoh 2025 3':'Tanzania, Simiyu: irrigation','Jimoh 2025 1':'Tanzania, Dodoma: irrigation','Jimoh 2025 2':'Tanzania, Katavi: irrigation','Wamalwa 2024 Ethiopia':'Ethiopia, Awi: irrigation','Wamalwa 2024 Zambia':'Zambia, Nchelenge: irrigation','Wamalwa 2024 Nigeria':'Nigeria, Zuru: irrigation','NREL hybrid':'NREL model, with diesel: mill','NREL PV-battery':'NREL model, no diesel: mill','Farthing 2023 Kenya':'Kenya: farm loads','Farthing 2023 Zambia':'Zambia: farm loads','Kwale 2026':'Tanzania, Kwale Island: 14 kWh a day','RMI 2024':'Nigeria, RMI model: six machines','Ghana 2024':'Ghana: juice factory','Gelchu 2026':'Ethiopia: flour mills','Madagascar 2024 huller':'Madagascar: rice mill','Madagascar 2024 freezer':'Madagascar: freezer','Togo 2021':'Togo: coffee processing','Kyriakarakos 2020':'Kyriakarakos model: maize mill'}
G={}
for r in R: G.setdefault(row(r),[]).append(r)
assert set(G)==set(name), set(G)^set(name)
O=sorted(G,key=lambda k:max(r['pub'] for r in G[k]))
B,V,I,M='#0072B2','#D55E00','#222222','#6b6b6b'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8.5,'pdf.fonttype':42})
fig,ax=plt.subplots(figsize=(7.1,6.1)); n=0
for y,k in enumerate(O):
    v=[r['pub'] for r in G[k]]; ax.plot([min(v),max(v)],[y,y],color='#cfcfcf',lw=1.2,zorder=1)
    for r in G[k]:
        p=r['study'].startswith('Wamalwa') or r['case'] in part.get(r['study'],()); n+=1
        ax.scatter(r['pub'],y,s=34,marker='D' if p else 'o',color=V if p else B,edgecolor='white',linewidth=.8,zorder=3)
assert n==len(R)
ax.axvline(0,color=I,lw=1,zorder=2); ax.set_yticks(range(len(O)),[name[k] for k in O]); ax.set_ylim(-.7,len(O)-.3); ax.set_xlim(-100,140)
ax.set_xticks(range(-80,121,40),[f'{x:+d}%' if x else '0' for x in range(-80,121,40)]); ax.grid(axis='x',color='#ececec',lw=.7); ax.set_axisbelow(True)
ax.set_xlabel('Change in cost per kWh after the load is added'); ax.tick_params(length=0,colors=I)
for s in('top','right','left'): ax.spines[s].set_visible(False)
ax.text(-2,len(O)-.35,'cheaper',ha='right',color=M,style='italic'); ax.text(2,len(O)-.35,'dearer',ha='left',color=M,style='italic')
y=O.index('Jimoh 2025 1')
for x,t in((116.4,'morning and night'),(41.8,'same energy, daytime')): ax.annotate(t,(x,y),xytext=(0,-7),textcoords='offset points',ha='center',va='top',fontsize=7,color=M)
ax.annotate('two seasons,\ndaytime',(-1.8,y),xytext=(-7,0),textcoords='offset points',ha='right',va='center',fontsize=7,color=M)
y=O.index('Wamalwa 2024 Ethiopia'); ax.annotate('far farms, little pumping',(23.9,y),xytext=(7,0),textcoords='offset points',va='center',fontsize=7,color=M)
y=O.index('Madagascar 2024 huller'); ax.annotate('free to follow the sun',(-86,y),xytext=(0,-7),textcoords='offset points',ha='center',va='top',fontsize=7,color=M); ax.annotate('usual hours',(5.5,y),xytext=(8,0),textcoords='offset points',va='center',fontsize=7,color=M)
ax.legend(handles=[Line2D([],[],marker='D',ls='',color=V,markeredgecolor='white',ms=6.5,label='Runs only part of the year, or at night'),Line2D([],[],marker='o',ls='',color=B,markeredgecolor='white',ms=6.5,label='Other loads')],loc='lower right',frameon=False,handletextpad=.1,fontsize=7.8,borderaxespad=0)
fig.tight_layout(); fig.savefig('figures/main_figure.pdf'); fig.savefig('figures/main_figure.png',dpi=200); print(n,'points',sum(r['pub']>0 for r in R),'rises')
col=lambda r:r['study'].startswith('Wamalwa') or r['case'] in part.get(r['study'],())
print('part-year or night: rises',sum(col(r) and r['pub']>0 for r in R),'not rises',sum(col(r) and r['pub']<=0 for r in R),'| other: rises',sum(not col(r) and r['pub']>0 for r in R),'not rises',sum(not col(r) and r['pub']<=0 for r in R))
