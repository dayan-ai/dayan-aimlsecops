"""Run a synthetic pilot, calibration stage or locked benchmark."""
import os
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[k]='1'
import argparse, csv, json, platform, sys, time, statistics, hashlib
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import sklearn
import simulation as sim
import privacy
from review import review
from scoring import score

ARMS=['B0','B1','B2','M1','M2']
COLS={'main':list(range(7)),'blind':[3,4,5,6],'no_time':[0,1,2,3,5,6],
      'no_count':[0,1,2,4,5,6],'no_template':[0,1,2,3,4,5]}
def js(path,data):
    path.write_text(json.dumps(data,indent=2,allow_nan=False),encoding='utf8')
def lines(path,items):
    with path.open('wb') as f:
        for item in items:f.write(sim.enc(item))
def savecsv(path,items):
    with path.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(items[0]));w.writeheader();w.writerows(items)

def inputs(seed,transfer=False,stress=False):
    cases,rows,truth,events=sim.generate(seed,transfer,stress)
    pairs=privacy.pair_list(cases,seed)
    stable,rev=sim.tokenize(rows,seed,False); scoped,srev=sim.tokenize(rows,seed,True)
    full=len(sim.HEADER)+sum(len(sim.enc(r)) for r in stable)
    return cases,rows,truth,events,pairs,stable,rev,scoped,srev,full

def training(seeds,stress=False):
    buckets={k:[] for k in ['B2','M1','M2']}
    for seed in seeds:
        cases,raw,truth,_,pairs,st,rev,sc,srev,cap=inputs(seed,stress=stress)
        mask=dict(sim.masks(raw,seed))['random10']
        for arm in buckets:
            records=[r for i,r in enumerate(st if arm=='B2' else sc) if i not in mask]
            if arm=='M2':records=sim.facts(records)
            export,_=sim.pack(sim.prepare(records,seed),cap)
            X,vis=privacy.examples(export,rev if arm=='B2' else srev,pairs)
            choose=vis&np.array([not p[3] for p in pairs])
            buckets[arm].append((X[choose],np.array([p[2] for p in pairs])[choose]))
    return {arm:tuple(np.concatenate(p) for p in zip(*data)) for arm,data in buckets.items()}

def train(dev,cal,stress=False):
    a=training(dev,stress);b=training(cal,stress)
    return {k:{name:privacy.fit(a[k],b[k],cols) for name,cols in COLS.items()} for k in a}

def measured(released,arm,repeat):
    result=review(released,arm)
    if not repeat or not result:return result,None,None
    samples=[]
    for _ in range(5):
        t=time.perf_counter_ns();review(released,arm)
        samples.append((time.perf_counter_ns()-t)/1e6/len(result))
    return result,statistics.median(samples),float(np.percentile(samples,95))

def cohort(job):
    seed,split,models,root,save,stress=job
    cases,raw,truth,events,pairs,st,rev,sc,srev,full=inputs(seed,split=='transfer',stress)
    if save:
        folder=Path(root)/'evidence'/str(seed);private=folder/'private'
        private.mkdir(parents=True)
        lines(private/'events.jsonl',events);lines(private/'capture.jsonl',raw)
        lines(private/'oracle.jsonl',[dict(effect=e,**y) for e,y in truth.items()])
        lines(private/'alias_map.jsonl',[{'scheme':k,'alias':a,'original':b}
                                         for k,m in [('stable',rev),('scoped',srev)] for a,b in m.items()])
        lines(private/'mask.jsonl',[{'loss':name,'indices':sorted(mask)} for name,mask in sim.masks(raw,seed)])
    internal=sum(len(sim.enc(r)) for r in raw)
    results=[]
    for loss,mask in sim.masks(raw,seed):
        stable=[r for i,r in enumerate(st) if i not in mask]
        scoped=[r for i,r in enumerate(sc) if i not in mask]
        facts=sim.facts(scoped)
        for bundle in ([False,True] if loss=='random10' else [False]):
            prepared={k:sim.prepare(v,seed,bundle) for k,v in [('B2',stable),('M1',scoped),('M2',facts)]}
            for budget in (100,75,50,25):
                cap=full*budget//100
                primary=loss=='random10' and budget==100 and not bundle
                released={k:sim.pack(v,cap) for k,v in prepared.items()}
                assert released['B2'][1]==released['M1'][1]
                private_metrics={}
                for kind,(rows,used) in released.items():
                    mapping=rev if kind=='B2' else srev
                    X,vis=privacy.examples(rows,mapping,pairs)
                    if kind=='B2':common=vis
                    if kind=='M1':assert np.array_equal(common,vis)
                    pm,scores=privacy.measure(X,vis,pairs,models[kind])
                    private_metrics[kind]=(pm,scores,vis)
                for arm in ARMS:
                    kind=arm if arm in ('M1','M2') else 'B2'
                    mapping=rev if kind=='B2' else srev
                    rows,used=released[kind]
                    pm,scores,vis=private_metrics[kind]
                    out,median,p95=measured(rows,arm,primary)
                    m=score(truth,mapping,rows,out)
                    if arm=='M2':m['leaf']=None
                    if arm=='B2': matched_support=m['supported']
                    if arm=='M1': assert m['supported']==matched_support
                    if arm in ('B2','M1','M2'): assert not (m['false_validations']+m['false_accusations'])
                    if loss=='none' and budget==100 and arm in ('B2','M1'):
                        assert m['sc']==1, (arm,m)
                    if loss=='toolOff':assert m['unseen']==1
                    if save and primary:
                        path=folder/arm;path.mkdir()
                        data=sim.HEADER+b''.join(map(sim.enc,rows));assert len(data)==used
                        (path/'export.jsonl').write_bytes(data)
                        lines(path/'verdicts.jsonl',[dict(effect=e,policy='through-commit',**v) for e,v in out.items()])
                        savecsv(private/(arm+'_pair_scores.csv'),[dict(left=a,right=b,label=y,same_input=int(s),
                            visible=int(vis[i]),score=scores[i]) for i,(a,b,y,s) in enumerate(pairs)])
                    assert used<=cap
                    results.append(dict(split=split,seed=seed,arm=arm,loss=loss,budget=budget,
                        packing='bundle' if bundle else 'priority',cases=len(cases),lost=len(mask),records=len(raw),
                        cap=cap,used=used,bytes_effect=used/len(truth),capture_bytes_effect=internal/len(truth),
                        median_ms=median,p95_ms=p95,**m,**pm))
    return results

def summarize(rows):
    groups={}
    for r in rows:
        key=tuple(r[k] for k in ('split','arm','loss','budget','packing'))
        groups.setdefault(key,[]).append(r)
    result=[]
    for key,group in groups.items():
        x=dict(zip(('split','arm','loss','budget','packing'),key));x['cohorts']=len(group)
        for k in group[0]:
            if k in x or k=='seed':continue
            vals=[r[k] for r in group if r[k] is not None]
            x[k]=round(statistics.mean(vals),7) if vals else None
            if k=='auc':x['auc_cohorts']=len(vals)
        result.append(x)
    return result

def contrasts(rows,confirm):
    ix={(r['seed'],r['arm'],r['loss'],r['budget']):r for r in rows if r['packing']=='priority'}
    rng=np.random.default_rng(270299);stats=[]
    for label,metric,l,r,margin in [
        ('H1','withdrawal_fv',('B1','random10',100),('B2','random10',100),.05),
        ('H2 privacy','auc',('B2','random10',100),('M1','random10',100),.05),
        ('H2 coverage','sc',('M1','random10',100),('B2','random10',100),-.02),
        ('H3','sc',('M1','random10',100),('M1','authority10',100),.03),
        ('H4','sc',('M1','random10',50),('M1','random10',100),-.05)]:
        dif=[]
        for seed in sorted(set(k[0] for k in ix)):
            a,b=ix[(seed,)+l][metric],ix[(seed,)+r][metric]
            if a is not None and b is not None:dif.append(a-b)
        res=dict(label=label,n=len(dif),margin=margin,delta=None,lo=None,hi=None,lower=None,status='inconclusive')
        if dif:
            res['delta']=statistics.mean(dif)
            if confirm and len(dif)>=50:
                draws=rng.choice(dif,(10000,len(dif))).mean(axis=1)
                lo,hi,lower=np.quantile(draws,[.025,.975,.05 if label.startswith('H2') else .05/3])
                res.update(lo=float(lo),hi=float(hi),lower=float(lower),status='clears margin' if lower>margin else 'does not clear')
            elif not confirm:res['status']='descriptive'
        stats.append(res)
    return stats

def fingerprint():
    return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(__file__).parent.glob('*.py'))}

def power_screen(rows):
    # Center the paired cohort differences at the alternatives declared in Phase 2.
    per=np.array([[c["delta"] for c in contrasts([r for r in rows if r["seed"]==seed],False)]
                  for seed in sorted({r["seed"] for r in rows})],dtype=float)
    if not np.isfinite(per).all():return dict(status="insufficient calibration data")
    means=np.array([.08,.08,0,.06,0])
    margins=np.array([.05,.05,-.02,.03,-.05])
    z=np.array([2.128,1.645,1.645,2.128,2.128])
    rng=np.random.default_rng(270301)
    simulated=means+(per-per.mean(axis=0))[rng.integers(len(per),size=(5000,60))]
    passed=simulated.mean(axis=1)-z*simulated.std(axis=1,ddof=1)/np.sqrt(60)>margins
    return dict(status="Planning approximation only. Inspect zero-variance endpoints before test.",
                draws=5000,contrasts=["H1","H2 privacy","H2 coverage","H3","H4"],
                calibration_sd=per.std(axis=0,ddof=1).tolist(),approx_power=passed.mean(axis=0).tolist(),
                joint_primary=float((passed[:,1]&passed[:,2]).mean()))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--mode',choices=['pilot','calibrate','test','stress'],default='pilot')
    parser.add_argument('--out',default='out');parser.add_argument('--jobs',type=int,default=1)
    parser.add_argument('--lock',type=Path);parser.add_argument('--save-all',action='store_true')
    args=parser.parse_args()
    root=Path(args.out)
    if root.exists() and any(root.iterdir()):parser.error('Choose an empty output directory with --out')
    root.mkdir(exist_ok=True,parents=True)
    mode=args.mode
    if mode=='test':
        if not args.lock:parser.error('Supply --lock calibration/lock.json after power review')
        lock=json.loads(args.lock.read_text())
        if lock['code']!=fingerprint() or lock['stage']!='calibrate':parser.error('Requires matching calibration code')
        runs=[('test',range(270141,270201)),('transfer',range(270201,270211))]
    else:
        dev,cal=(range(270101,270121),range(270121,270141)) if mode=='calibrate' else (range(81001,81005),range(81005,81009))
        runs=[('calibration',cal)] if mode=='calibrate' else [(mode,range(81009,81013))]
        lock=dict(stage=mode,dev=list(dev),cal=list(cal),code=fingerprint(),models=train(dev,cal,mode=="stress"))
    js(root/'lock.json',lock)
    manifest=dict(mode=mode,python=sys.version,numpy=np.__version__,sklearn=sklearn.__version__,
                  host=platform.platform(),runs={name:list(ids) for name,ids in runs},code=fingerprint(),exclusions=[])
    js(root/'manifest.json',manifest)
    jobs=[(seed,name,lock['models'],str(root),args.save_all or seed==ids[0],mode=='stress') for name,ids in runs for seed in ids]
    data=[]
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for group in pool.map(cohort,jobs):
            data+=group;print(group[0]['seed'],len(group),'cells',flush=True)
    savecsv(root/'metrics.csv',data)
    summary=summarize(data);savecsv(root/'summary.csv',summary)
    stats={name:contrasts([r for r in data if r['split']==name],name=='test') for name,_ in runs}
    js(root/'contrasts.json',stats)
    if mode=='calibrate': js(root/'power.json',power_screen(data))
    from dashboard import build
    build(root,summary,stats,manifest)
    print('Complete',root/'dashboard.html')

if __name__=='__main__':main()
