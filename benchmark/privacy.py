"""Synthetic-only linkage experiment. Split by cohort before fitting."""
from collections import defaultdict
from itertools import combinations
import random
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

def pair_list(cases,seed):
    rng=random.Random(seed);groups=defaultdict(lambda:[[],[]])
    for a,b in combinations(cases,2):
        x,y=cases[a],cases[b]
        if x['flow']!=y['flow']:continue
        gap=abs(x['time']-y['time'])/(len(cases)*15)
        band=sum(gap>v for v in (.134,.293,.5))
        groups[x['flow'],band,x['form']==y['form']][int(x['user']==y['user'])].append((a,b))
    pairs=[]
    for (_,_,same),pool in groups.items():
        k=min(map(len,pool))
        for label,g in enumerate(pool):
            pairs.extend((a,b,label,same) for a,b in rng.sample(g,k))
    rng.shuffle(pairs)
    return pairs

def features(rows):
    # Only public data. Case aliases serve as grouping keys, never as predictors.
    groups=defaultdict(list)
    for r in rows:groups[r['case']].append(r)
    f={}
    for k,rs in groups.items():
        ids={r[field] for r in rs for field in ('issuer','holder','actor','principal') if field in r}
        principals={r['principal'] for r in rs if 'principal' in r}
        ops={r['operation'] for r in rs if 'operation' in r}
        meta=next((r for r in rs if r['kind']=='meta'),{})
        f[k]=(ids,principals,ops,len(rs),min(r['time'] for r in rs),meta.get('length',0),meta.get('template'))
    return f

def examples(rows,rev,pairs):
    f={rev[k]:a for k,a in features(rows).items()}
    X=np.zeros((len(pairs),7));visible=np.zeros(len(pairs),bool)
    for i,(a,b,_,_) in enumerate(pairs):
        if a not in f or b not in f:continue
        visible[i]=True
        x,y=f[a],f[b]
        X[i]=[bool(x[1]&y[1]),len(x[0]&y[0])/max(1,len(x[0]|y[0])),bool(x[2]&y[2]),
              abs(x[3]-y[3]),abs(x[4]-y[4]),abs(x[5]-y[5]),x[6]!=None and x[6]==y[6]]
    return X,visible

def auc(y,p):
    return float(roc_auc_score(y,p)) if len(set(y))==2 else None

def fit(dev,cal,cols=None):
    x,y=dev;a,b=cal
    cols=list(range(7)) if cols is None else cols
    model=make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=1000))
    model.fit(x[:,cols],y)
    p=model.predict_proba(a[:,cols])[:,1]
    direct=0 in cols and auc(b,a[:,0])>=auc(b,p)
    if direct:p=a[:,0]
    neg=np.sort(p[b==0])[::-1]
    threshold=float(np.nextafter(neg[len(neg)//100],np.inf))
    scaler,lr=model.steps[0][1],model.steps[1][1]
    return dict(cols=cols,mean=scaler.mean_.tolist(),scale=scaler.scale_.tolist(),coef=lr.coef_[0].tolist(),
                intercept=float(lr.intercept_[0]),direct=bool(direct),threshold=threshold,negatives=len(neg))

def predict(X,m):
    if m['direct']:return X[:,0]
    z=((X[:,m['cols']]-m['mean'])/m['scale'])@m['coef']+m['intercept']
    return 1/(1+np.exp(-np.clip(z,-500,500)))

def measure(X,visible,pairs,models):
    y=np.array([p[2] for p in pairs]); same=np.array([p[3] for p in pairs])
    use=visible&~same
    scores=predict(X,models['main']);scores[~visible]=.5
    threshold=models['main']['threshold']
    def rate(label):
        p=scores[use&(y==label)]
        return float(np.mean(p>=threshold)) if len(p) else None
    out=dict(auc=auc(y[use],scores[use]),all_auc=auc(y[~same],scores[~same]),
             same_auc=auc(y[visible&same],scores[visible&same]),pair_fraction=float(visible[~same].mean()),
             pairs=int(use.sum()),tpr=rate(1),fpr=rate(0))
    for name,m in models.items():
        if name!='main':out[name]=auc(y[use],predict(X[use],m))
    return out,scores
