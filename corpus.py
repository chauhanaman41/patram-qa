"""Pool FinQA dev pages. Compare closed-page results to open-corpus difficulty."""
from collections import Counter,defaultdict
from pathlib import Path
import json,math,random,heapq
from rank import tokens

examples=json.loads(Path('private/dev.json').read_bytes())
def page(x):
    return x['id'].split('.pdf')[0]
pages={}
for x in examples:
    rows={'text_'+str(i):t for i,t in enumerate(x['pre_text']+x['post_text'])}
    rows.update({'table_'+str(i):' '.join(t) for i,t in enumerate(x['table'])})
    content=(rows,' '.join(x['table'][0]))
    if pages.setdefault(page(x),content)!=content:raise ValueError(page(x))
    assert set(x['qa']['gold_inds'])<=rows.keys()
keys=[(p,k) for p,(rows,h) in pages.items() for k in rows]
def run(header):
    index=defaultdict(list)
    lengths=[]
    for i,(p,k) in enumerate(keys):
        rows,h=pages[p]
        bag=Counter(tokens((h+' ' if header and k.startswith('table') else '')+rows[k]))
        lengths.append(sum(bag.values()))
        for word,count in bag.items():index[word].append((i,count))
    mean=sum(lengths)/len(keys)
    norms=[.3+.9*n/mean for n in lengths]
    for w,postings in index.items():
        idf=math.log((len(keys)+1)/(len(postings)+.5))
        index[w]=[(i,idf*2.2*v/(v+norms[i])) for i,v in postings]
    result=[]
    reranked=[]
    for x in examples:
        scores=defaultdict(float)
        for w in dict.fromkeys(tokens(x['qa']['question'])):
            for i,v in index.get(w,[]):scores[i]+=v
        top=[keys[i] for i in heapq.nlargest(5,scores,key=scores.get)]
        gold={(page(x),k) for k in x['qa']['gold_inds']}
        result.append([int(gold<=set(top)),int(any(p==page(x) for p,k in top)),top])
        candidates=heapq.nlargest(100,scores,key=scores.get)
        support=defaultdict(list)
        for i in candidates:
            p=keys[i][0]
            if len(support[p])<3:support[p].append(scores[i])
        ranked=sorted(candidates,key=lambda i:scores[i]+sum(support[keys[i][0]])/3,reverse=True)
        top=[keys[i] for i in ranked[:5]]
        reranked.append([int(gold<=set(top)),int(any(p==page(x) for p,k in top)),top])
    return result,reranked
raw,_=run(False)
rich,rerank=run(True)
summary={'pages':len(pages),'records':len(keys),'questions':len(examples)}
for name,a in [('row',raw),('header_row',rich),('page_support',rerank)]:
    summary[name]=[sum(r[j] for r in a)/len(a) for j in (0,1)]
closed=json.loads(Path('results/per_question.json').read_text())
rng=random.Random(42)
for name,values in [('rerank_vs_rich',[b[0]-a[0] for a,b in zip(rich,rerank)]),('pooled',[b[0]-a[0] for a,b in zip(raw,rich)]),('closed',[r['header_row'][0]-r['row'][0] for r in closed])]:
    blocks=defaultdict(list)
    for x,v in zip(examples,values):blocks[x['id'].split('/')[0]].append(v)
    pairs=[(sum(a),len(a)) for a in blocks.values()]
    draws=[]
    for _ in range(5000):
        batch=rng.choices(pairs,k=len(pairs))
        draws.append(sum(a for a,b in batch)/sum(b for a,b in batch))
    draws.sort()
    summary[name+'_company_cluster_ci']=[draws[125],draws[4874]]
print(summary)
Path('results/corpus.json').write_text(json.dumps(summary,indent=2))
Path('results/corpus_hits.json').write_text(json.dumps([[x['id'],a,b,c] for x,a,b,c in zip(examples,raw,rich,rerank)]))
