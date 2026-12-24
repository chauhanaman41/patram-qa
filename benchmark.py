"""FinQA dev retrieval only. Never use annotations in construction or ranking."""
import hashlib,json,html,random,statistics,urllib.request
from pathlib import Path
from rank import bm25

path=Path('private/dev.json')
path.parent.mkdir(exist_ok=True)
if not path.exists():
    urllib.request.urlretrieve('https://raw.githubusercontent.com/czyssrs/FinQA/main/dataset/dev.json',path)
raw=path.read_bytes()
methods=['markdown','html','json','row','header_row','dual','fixed64','md_header','html_header']
records=[]
for ex in json.loads(raw):
    q=ex['qa']['question']
    t=ex['table']
    ids=['text_'+str(i) for i,_ in enumerate(ex['pre_text']+ex['post_text'])]
    texts=ex['pre_text']+ex['post_text']
    variants={m:texts.copy() for m in methods}
    for i,row in enumerate(t):
        ids.append('table_'+str(i))
        plain=' '.join(row)
        rich=' '.join(t[0])+' '+plain
        for m,s in zip(methods,[' | '.join(row),'<tr>'+''.join('<td>'+html.escape(v)+'</td>' for v in row)+'</tr>',json.dumps(list(zip(t[0],row))),plain,rich,rich,plain,' | '.join(t[0]+row),'<tr>'+''.join('<th>'+html.escape(h)+'</th><td>'+html.escape(v)+'</td>' for h,v in zip(t[0],row))+'</tr>']):
            variants[m].append(s)
    scores={m:bm25(q,variants[m]) for m in methods[:5]+methods[7:]}
    scores['dual']=[a+b for a,b in zip(scores['row'],scores['header_row'])]
    words=[(w,i) for i,s in enumerate(variants['fixed64']) for w in s.split()]
    windows=[words[j:j+64] for j in range(0,len(words),64)]
    scores['fixed64']=bm25(q,[' '.join(w for w,_ in win) for win in windows])
    gold=set(ex['qa']['gold_inds'])
    rec={'id':ex['id'],'gold':sorted(gold),'table':any(x.startswith('table') for x in gold)}
    for m,v in scores.items():
        top=sorted(range(len(v)),key=v.__getitem__,reverse=True)[:5]
        hits=set(ids[i] for i in top) if m!='fixed64' else {ids[i] for j in top for _,i in windows[j]}
        rec[m]=[int(gold<=hits),len(hits&gold)/max(len(gold),1),len(hits)]
    records.append(rec)
Path('results').mkdir(exist_ok=True)
Path('results/per_question.json').write_text(json.dumps(records))
summary={'sha256':hashlib.sha256(raw).hexdigest()}
for key,rows in [('all',records),('table',[r for r in records if r['table']]),('text_only',[r for r in records if not r['table']])]:
    summary[key]={'n':len(rows),**{m:[round(statistics.mean(x),5) for x in zip(*(r[m] for r in rows))] for m in methods}}
rng=random.Random(42)
for a,b in [('dual','row'),('header_row','row'),('dual','header_row')]:
    delta=[r[a][0]-r[b][0] for r in records]
    samples=sorted(sum(rng.choices(delta,k=len(delta)))/len(delta) for _ in range(5000))
    summary[a+' minus '+b]=[statistics.mean(delta),samples[125],samples[4874]]
print(json.dumps(summary))
Path('results/summary.json').write_text(json.dumps(summary,indent=2))
