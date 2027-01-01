"""Post hoc check. Run from the directory containing benchmark."""
from pathlib import Path
import sys,math,csv
sys.path.insert(0,'benchmark')
from simulation import generate,masks
with open('benchmark/heldout/metrics.csv') as f:
 obs={(int(r['seed']),r['loss']):int(r['supported']) for r in csv.DictReader(f) if r['split']=='test' and r['arm']=='M1' and r['packing']=='priority' and r['budget']=='100'}
out=[]
for seed in range(270141,270201):
 cases,rows,truth,_=generate(seed)
 R=len(rows)
 index={(r['kind'],r.get('key') or r.get('effect') or r.get('attempt')):i for i,r in enumerate(rows)}
 req=[]
 for key,x in truth.items():
  ids={index['receipt',key],index['gate',x['attempt']]}
  g=x['leaf']
  while g:
   i=index['grant',g]
   ids.add(i)
   parent=rows[i]['parent']
   if x['valid'] or (x['withdrawn'] and parent is None): ids.add(index['status',g])
   g=parent
  req.append(ids)
 for loss,m in masks(rows,seed):
  if not loss.startswith('random'):continue
  K=len(m)
  expected=sum(math.prod((R-K-j)/(R-j) for j in range(len(s))) for s in req)
  n=sum(s.isdisjoint(m) for s in req)
  assert n==obs[seed,loss]
  out.append([seed,loss,R,K,expected,n])
with open('survival.csv','w') as f:
 w=csv.writer(f);w.writerow(['seed','loss','rows','deleted','expected_count','observed_count']);w.writerows(out)
for key in ('random5','random10','random20'):
 print(key,*[sum(x[i] for x in out if x[1]==key)/216 for i in (-2,-1)])
