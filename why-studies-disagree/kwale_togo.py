"""Kwale Island, Tanzania (Sallemine et al. 2026, TU Berlin, 10.1109/EEM68581.2026.11589913) and Azafi, Togo (Domegni et al. 2021, 10.46411/jpsoaphys.2021.01.10). Generation only: g = 1."""
af=lambda r,n:(1-(1+r)**-n)/r
def ch(n0,e0,n1,e1): s=e1/e0-1; return s,(n1/n0-1)/s,100*((n1/e1)/(n0/e0)-1)
r=1.10/1.035-1; K={'base':(195560,119130,.132),'day +14 kWh/d':(200074,128469,.125),'evening +14 kWh/d':(215204,127058,.136),'desalination flexible':(190313,None,.128)}
q=1.10/1.02-1; G={'households':(67.3e6,12751,488),'households + coffee':(77.6e6,18235,394),'coffee alone':(25.5e6,2905,814)}
ROWS=[('Kwale 2026',k,*ch(*K['base'][:2],*K[k][:2]),100*(K[k][2]/.132-1)) for k in('day +14 kWh/d','evening +14 kWh/d')]+[('Togo 2021','coffee processing',*ch(*G['households'][:2],*G['households + coffee'][:2]),100*(394/488-1))]
if __name__=='__main__':
    for n,(N,E,L) in K.items():
        if E: print('Kwale',n,'LCOE rebuilt %.4f published %.3f'%(N/af(r,25)/E,L))
    for n,(N,E,L) in G.items(): print('Togo',n,'rebuilt %.0f published %d'%(N/af(q,25)/E,L))
    for x in ROWS: print('%s, %s: s %.3f m %.2f change rebuilt %.1f%% from rounded published %.1f%% limit %.1f%%'%(*x,-100*x[2]/(1+x[2])))
    print('Kwale marginal NPC per yearly kWh: day %.2f evening %.2f'%((200074-195560)/(128469-119130),(215204-195560)/(127058-119130)))
    print('Togo: full household demand 100 x 0.42 x 365 =',100*.42*365,'+ 2905 =',100*.42*365+2905,'(served with coffee 18235); households-only system served 12751, i.e. %.0f%%'%(12751/153.3))
