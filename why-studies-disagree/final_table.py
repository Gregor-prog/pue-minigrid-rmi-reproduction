"""Final table: one row per study, from results/all_cases.json."""
import json
R=json.load(open('results/all_cases.json'))
D=[('NREL','Model village, United States lab (Booth 2018)','maize mill','rebuilt to 0.1%','hours, months, set-up and staff cost'),('Farthing','Zambia and Kenya (Farthing 2023)','farm loads','levels within 5%','peak, set-up and staff cost'),
('Kyriakarakos','Model (Kyriakarakos 2020)','maize mill','fully rebuilt','small generation share, spare plant'),('RMI','Nigeria (RMI 2024)','six machines','fully rebuilt','small generation share, spare plant'),
('Gelchu','Ethiopia (Gelchu 2026)','flour mills','within 2%','spare plant'),('Ghana','Ghana (Afonaa-Mensah 2024)','juice factory','within 0.1%','whole plant built again'),
('Jimoh','Tanzania, 3 villages (Jimoh 2025)','irrigation','unit costs FITTED, 2.1%','hours, months'),('Kwale','Kwale Island, Tanzania (Sallemine 2026)','14 kWh a day','within 0.1%','hours'),
('Togo','Togo (Domegni 2021)','coffee processing','within 0.4%','more use of the plant; design also changed'),('Wamalwa','Nigeria, Zambia, Ethiopia (Wamalwa 2024 thesis)','irrigation','energy WORKED OUT; Ethiopia 60 and 75 ha rough','wires against energy sold'),
('Madagascar','Madagascar (Schone 2024)','rice mill, freezer','within 4.1%','hours')]
o=['| Study | Load added | Comparisons | Dearer in | Change in cost per kWh | How well rebuilt | What decides it |','|---|---|---|---|---|---|---|']; n=0
for k,a,b,c,d in D:
    v=[r['pub'] for r in R if r['study'].startswith(k)]; n+=len(v); assert v
    o.append(f"| {a} | {b} | {len(v)} | {sum(x>0 for x in v)} | {min(v):+.0f}% to {max(v):+.0f}% | {c} | {d} |" if min(v)!=max(v) else f"| {a} | {b} | {len(v)} | {sum(x>0 for x in v)} | {v[0]:+.0f}% | {c} | {d} |")
assert n==len(R)
o.append(f"\nTotal: {len(D)} studies, {n} comparisons, dearer in {sum(r['pub']>0 for r in R)}. Madagascar: the machine's own cost taken out.")
open('results/final_table.md','w').write('# Final table (made by final_table.py)\n\n'+'\n'.join(o)+'\n'); print('\n'.join(o))
