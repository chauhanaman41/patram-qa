import math,re
from collections import Counter

def tokens(x):
    return re.findall(r"[a-z]+|\d+(?:\.\d+)?",x.lower())

def bm25(q,items):
    bags=[Counter(tokens(x)) for x in items]
    df=Counter(k for b in bags for k in b)
    mean=sum(map(lambda b:sum(b.values()),bags))/max(len(items),1) or 1
    weights={k:math.log((len(items)+1)/(df[k]+.5)) for k in tokens(q)}
    def score(b):
        norm=.3+.9*sum(b.values())/mean
        return sum(w*2.2*b[k]/(b[k]+norm) for k,w in weights.items() if k in b)
    return list(map(score,bags))
