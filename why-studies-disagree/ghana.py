"""Afonaa-Mensah et al. 2024, Energy Convers. Manag. X 21, 100525 (Mankramso, Ghana). Tables 4, 5, 8.
Discount 10%, inflation 10% -> real rate 0, so LCOE = NPC / (25 x yearly energy). Generation only: g = 1, f does not apply."""
C={1:dict(pv=65,dg=72,b=130,c=55,E=104850,L=18550,h=2051,npc=1139042,lc=.435,op=38599,cap=147063,fuel=23317),
   2:dict(pv=140,dg=65,b=500,c=59,E=340399,L=54900,h=5222,npc=3233244,lc=.380,op=114676,cap=366355,fuel=69009),
   3:dict(pv=185,dg=140,b=600,c=103,E=445180,L=73368,h=4978,npc=4614018,lc=.415,op=164317.6,cap=506079,fuel=73368)}
if __name__=='__main__':
    for k,c in C.items():
        parts=c['pv']*1100+c['dg']*525+c['b']*310+c['c']*392
        print(f"case {k}: LCOE rebuilt {c['npc']/25/c['E']:.4f} paper {c['lc']} | capital from parts {parts:.0f}, with pump at 2776 {parts+2776*(k!=2):.0f}, table {c['cap']}, NPC-25*operating {c['npc']-25*c['op']:.0f} | fuel L*1.257 {c['L']*1.257:.0f} table {c['fuel']} | L/kWh sold {c['L']/c['E']:.3f} | fuel share of NPC {25*1.257*c['L']/c['npc']:.2f}")
    s=C[3]['E']/C[1]['E']-1; print(f's {s:.3f} limit {-100*s/(1+s):.1f}%')
    m=(C[3]['npc']/C[1]['npc']-1)/s; print(f"50% solar: change {100*(C[3]['npc']/C[3]['E']/(C[1]['npc']/C[1]['E'])-1):.1f}% m {m:.3f}")
    for n,a,b in(('50% solar',.435,.415),('70% solar',.377,.336),('90% solar',.308,.262)): print(n,f'change {100*(b/a-1):.1f}% m {((1+s)*b/a-1)/s:.3f} part of limit reached {(1-b/a)/(s/(1+s)):.2f}')
    two=C[1]['npc']+C[2]['npc']; E=C[1]['E']+C[2]['E']; print(f"village and factory apart: NPC {two}, joined {C[3]['npc']} ({100*(C[3]['npc']/two-1):+.1f}%); energy {E} vs {C[3]['E']}; LCOE apart, averaged {two/25/E:.4f}, change from village {100*(two/25/E/(C[1]['npc']/25/C[1]['E'])-1):.1f}%")
