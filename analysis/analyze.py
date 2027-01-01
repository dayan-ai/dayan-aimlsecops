from pathlib import Path
import os,hashlib,csv,json,sys,zipfile
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,pandas as pd
from scipy.stats import rankdata
root=Path('benchmark')
T=Path('tables');T.mkdir(exist_ok=True)
def load(f):return json.loads((root/f).read_bytes())
def sha(f):return hashlib.sha256((root/f).read_bytes()).hexdigest()
F=load('freeze.json')
assert sha('freeze.json')==(root/'freeze.sha256').read_text().split()[0]
for f,digest in F["sha256"].items():
    if f == "calibration/metrics.csv": continue  # Original per-run timings are not distributed.
    assert sha(f.removeprefix("calibration/"))==digest,f
assert sha("lock.json")==sha("heldout/lock.json")
assert load("heldout/contrasts.json")==json.loads(Path("results/contrasts.json").read_text())
df=pd.read_csv(root/'heldout/metrics.csv',float_precision='round_trip')
assert len(df)==19600 and not df.duplicated(['seed','loss','arm','packing','budget']).any()
assert (df.used<=df.cap).all()
assert np.allclose(df.sc+df.unknown+df.unseen+df.unsupported+(df.false_validations+df.false_accusations)/df.n,1)
arms=['B0','B1','B2','M1','M2']
def cell(arm='M1',loss='random10',budget=100,packing='priority',split='test'):
    r=df[(df.arm==arm)&(df.loss==loss)&(df.budget==budget)&(df.packing==packing)&(df.split==split)].sort_values('seed')
    assert len(r)==(60 if split=='test' else 10)
    return r
def arr(*args,k='sc'):return cell(*args)[k].to_numpy()
rng=np.random.default_rng(270299);result=[]
frozen=load('heldout/contrasts.json')['test']
diffs=[arr('B1',k='withdrawal_fv')-arr('B2',k='withdrawal_fv'),arr('B2',k='auc')-arr(k='auc'),arr()-arr('B2'),arr()-arr('M1','authority10'),arr('M1','random10',50)-arr()]
for i,(x,m,ref) in enumerate(zip(diffs,[.05,.05,-.02,.03,-.05],frozen)):
    alpha=.05 if i in [1,2] else .05/3
    draws=rng.choice(x,(10000,len(x))).mean(axis=1)
    lo,hi,bound=np.quantile(draws,[.025,.975,alpha])
    assert np.allclose([x.mean(),lo,hi,bound,m],[ref[k] for k in ['delta','lo','hi','lower','margin']],atol=1e-12,rtol=0)
    loo=(x.sum()-x)/(len(x)-1)
    result.append(dict(contrast=ref['label'],n=len(x),effect=x.mean(),ci_low=lo,ci_high=hi,one_sided_lower=bound,alpha=alpha,margin=m,clears=bool(bound>m),cohort_sd=x.std(ddof=1),loo_min=loo.min(),loo_max=loo.max(),cohorts_over_margin=int((x>m).sum())))
pd.DataFrame(result).to_csv(T/'frozen.csv',index=False)
pd.DataFrame(dict(seed=cell().seed,**{r['contrast']:x for r,x in zip(result,diffs)})).to_csv(T/'paired_differences.csv',index=False)
W={n:np.random.default_rng(6000+n).multinomial(n,np.ones(n)/n,10000)/n for n in (10,60)}
def est(x):
    x=np.asarray(x,dtype=float)
    if not np.isfinite(x).all():return [np.nan]*3
    return [x.mean(),*np.quantile(W[len(x)]@x,[.025,.975])]
stats=[]
for keys,r in df.groupby(['split','arm','loss','budget','packing']):
    r=r.sort_values('seed')
    for k in ['sc','fv','fa','unknown','unseen','unsupported','leaf','auc','all_auc','same_auc','pair_fraction','blind','no_count','no_template','no_time','tpr','fpr','bytes_effect','withdrawal_fv','selective_error','median_ms','p95_ms']:
        x=r[k].to_numpy()
        if np.isfinite(x).any():stats.append([*keys,k,int(np.isfinite(x).sum()),*est(x)])
pd.DataFrame(stats,columns='split arm loss budget packing metric eligible mean low high'.split()).to_csv(T/'grid_intervals.csv',index=False)
def lines(path):return [json.loads(s) for s in path.read_bytes().splitlines()]
records=[];paired=[]
for seed in range(270141,270201):
    p=root/'heldout/evidence'/str(seed);pr=p/'private'
    raw=lines(pr/'capture.jsonl');grants={r['key']:r for r in raw if r['kind']=='grant'}
    maps=lines(pr/'alias_map.jsonl');pred={}
    for a in ['B1','B2','M1']:
        rev={r['alias']:r['original'] for r in maps if r['scheme']==('scoped' if a=='M1' else 'stable')}
        pred[a]={rev[r['effect']]:r['decision'] for r in lines(p/a/'verdicts.jsonl')}
    assert pred['B2']==pred['M1']
    for r in lines(pr/'oracle.jsonl'):
        key=r['leaf'];depth=0
        while key:
            depth+=1;key=grants[key]['parent']
        a,b=[pred[k].get(r['effect'],'unseen') for k in ['B1','M1']]
        assert b in ['unknown','unseen','valid' if r['valid'] else 'invalid']
        records.append((seed,depth,r['valid'],r['withdrawn'],a,b,int(b in ('valid','invalid'))))
    for a in ['B2','M1']:
        pairs=pd.read_csv(pr/(a+'_pair_scores.csv'),float_precision='round_trip')
        t=pairs[(pairs.same_input==0)&(pairs.visible==1)]
        y=t.label.to_numpy();p1=y.sum();n1=len(y)-p1
        auc=(rankdata(t.score)[y==1].sum()-p1*(p1+1)/2)/(p1*n1)
        assert abs(auc-arr(a,k='auc')[seed-270141])<1e-12
        if a=='B2':base=t[['left','right','label']]
        else:assert base.equals(t[['left','right','label']])
        paired.append([seed,a,p1,n1,auc])
pd.DataFrame(paired,columns=['seed','arm','positive','negative','auc']).to_csv(T/'auc_check.csv',index=False)
R=pd.DataFrame(records,columns='seed depth valid withdrawn admission commit supported'.split())
assert len(R)==21600 and np.allclose(R.groupby('seed').supported.mean(),arr())
R.groupby(['withdrawn','valid','admission','commit']).size().reset_index(name='writes').to_csv(T/'transitions.csv',index=False)
groups={}
for k in [1,2,4,'valid','invalid','withdrawn','all']:
    s=R[R.depth==k] if isinstance(k,int) else {'valid':R[R.valid],'invalid':R[~R.valid],'withdrawn':R[R.withdrawn],'all':R}[k]
    v=s.groupby('seed').supported.mean().to_numpy()
    groups[k]=dict(n=len(s),supported=s.supported.sum(),pooled=s.supported.mean(),mean=est(v)[0],low=est(v)[1],high=est(v)[2])
pd.DataFrame(groups).T.to_csv(T/'subgroups.csv')
aux={}
def add(name,x):aux[name]=est(x)
for m in ['auc','same_auc','blind','no_time','no_count','no_template','all_auc','tpr','fpr']:
    add('B2 minus M1 '+m,arr('B2',k=m)-arr(k=m))
for k in ['sc','unseen','unknown','pair_fraction','bytes_effect']:
    add('bundle minus priority 50 '+k,arr('M1','random10',50,'bundle',k=k)-arr('M1','random10',50,k=k))
add('global burst minus random',arr('M1','burst10')-arr())
add('authority block minus global burst',arr('M1','authority10')-arr('M1','burst10'))
add('M1 minus B1 support',arr()-arr('B1'))
add('M1 minus M2 bytes',arr(k='bytes_effect')-arr('M2',k='bytes_effect'))
add('invalid minus valid coverage',R[~R.valid].groupby('seed').supported.mean().values-R[R.valid].groupby('seed').supported.mean().values)
add('transfer AUC gap',arr('B2','random10',100,'priority','transfer',k='auc')-arr('M1','random10',100,'priority','transfer',k='auc'))
pd.DataFrame(aux,index=['mean','low','high']).T.to_csv(T/'sensitivity.csv')
print(pd.read_csv(T/'frozen.csv').round(5).to_string(index=False))
print(pd.DataFrame(groups).T.round(5));print(pd.DataFrame(aux).T.round(5))
print(R[R.withdrawn].groupby(['admission','commit']).size())
print(pd.DataFrame([est(arr('M1',k=k)) for k in ['sc','unknown','unseen','auc','blind','tpr','fpr']]))
