"""Compare retrieved extracted facts to the synthetic fixture's independent values."""
from pathlib import Path
import json,sys
import pymupdf as pdf
from patram import unscale
gold={(f'Annual-{year}.pdf',i+1,name,year,metric,unit,n if not i else n*3+2)
      for year,nums in [(2023,[36,29,41]),(2024,[42,35,48]),(2025,[58,39,52])]
      for name,n in zip(['Punjab','Kerala','Assam'],nums)
      for i,(metric,unit) in enumerate([('Revenue','INR crore'),('Orders','thousand')])}
def audit(file):
    rows=json.loads(Path(file).read_text())
    hits=set()
    counts={'whole':0,'crop':0,'paired':0}
    for r in rows:
        k=tuple(r[x] for x in ['file','page','entity','year','metric','unit','value'])
        if k not in gold:continue
        hits.add(k)
        with pdf.open(Path('data')/r['file']) as doc:
            p=doc[r['page']-1]
            whole=p.get_text()
            crop=p.get_text(clip=pdf.Rect(r['box']))
            detail=[r['entity'],format(r['value'],'g')]
            context=[r['metric'],str(r['year']),r['unit'],'Excludes returns']
            for label,t in [('whole',whole),('crop',crop)]:
                counts[label]+=int(all(x in t for x in detail+context))
            counts['paired']+=int(all(x in crop for x in detail) and all(x in whole for x in context))
    return dict(correct=len(hits),predicted=len(rows),expected=len(gold),text_coverage=counts)
assert unscale([0,0,1000,1000],pdf.Rect(1,2,4,8))==[1,2,4,8]
results={f:audit(f) for f in sys.argv[1:] or ['data/facts.json']}
print(results)
if len(sys.argv)==1:Path('results/coverage.json').write_text(json.dumps(results,indent=2))
