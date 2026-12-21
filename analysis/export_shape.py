from arcpop import shape_p
import os
os.makedirs('../plugin-growthv2',exist_ok=True)
with open('../plugin-growthv2/growthv2-shape-table.tsv','w') as f:
    f.write('# ageBand(0:<=17,1:<=19,2:<=21,3:<=24,4:<=27,5:27+)\tstarBand(0:<1.5,1:<2.5,2:<3.5,3:3.5+)\tp_steady\tp_riser\tp_fader\tp_late\n')
    for (ab,sb),p in sorted(shape_p.items()): f.write(f'{ab}\t{sb}\t'+'\t'.join(f'{x:.4f}' for x in p)+'\n')
print(len(shape_p),'rows')
