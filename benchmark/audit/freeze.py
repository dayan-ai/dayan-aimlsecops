"""Create a local protocol lock after calibration and before test execution."""
from pathlib import Path
import json,hashlib,datetime,csv,statistics
import numpy as np
here=Path('.')
assert not Path('heldout').exists() and not Path('freeze.json').exists()
p=json.load(open('calibration/power.json'));lock=json.load(open('calibration/lock.json'))
assert p['joint_primary']>=.8 and p['calibration_sd'][2]==0
assert all(m['main']['negatives']>=1000 for m in lock['models'].values())
rows=list(csv.DictReader(open('calibration/metrics.csv')))
assert len(rows)==5600 and {int(r['seed']) for r in rows}==set(range(270121,270141))
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
assert all(digest(k)==v for k,v in lock['code'].items())
# External sensitivity to between-cohort SD, not a change to the primary planning screen.
from scipy.stats import norm
grid=[]
for sd in [.01,.03,.05,.075,.10,.15]:
    a,b=[float(norm.cdf(d*np.sqrt(60)/sd-norm.ppf(.95))) for d in (.03,.02)]
    grid.append(dict(sd=sd,privacy=a,coverage=b,joint_lower_bound=max(0,a+b-1)))
freeze=dict(time_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),stage='After calibration, before test',type='Local record only. No external preregistration.',
    sha256={f:digest(f) for f in [*lock['code'],'calibration/lock.json','calibration/power.json','calibration/metrics.csv','protocol.html','source_manifest.txt','audit/freeze.py']},
    assumed_alternatives=[.08,.08,0,.06,0],power_screen=p,power_sensitivity=grid,
    decision='Proceed with 60 main test cohorts. The 80% planning gate clears under the scripted design. Equal supported coverage is enforced by construction and is a software invariant, not independent evidence of general noninferiority. H2 is a synthetic control. No claims of real-world power.',
    primary='10% uniform loss, 100% export cap, priority packing. Joint H2 requires lower 95% one-sided limits above 0.05 for B2 minus M1 AUC and above -0.02 for M1 minus B2 supported coverage.',
    secondary='One-sided alpha 0.05/3. H1 B1 minus B2 false validation given withdrawal >0.05. H3 M1 random minus authority-burst coverage >0.03. H4 M1 half minus full cap coverage >-0.05.',
    inference='Equal cohort weights. 10000 paired cohort bootstrap draws, seed 270299. At least 50 eligible test cohorts. Two-sided percentile intervals descriptive. Retain all grid cells, report unsupported hypotheses.',
    sensitivity='Supplementary 1000 replicates of principal resampling within fixed cohorts using pair multiplicity weights, excluding artificial duplicates. Focus primary B2 minus M1 AUC. Conditional on locked models. Also report blind AUC, packing effects, hidden receipts and H1 changes in abstention.',
    implementation='Unmodified Phase 3. Calibration-selected primary model and threshold per export type frozen over all conditions. Gap strata are fixed bands. No transfer data used for tuning. Inventory is a separate synthetic scenario on the same adapter.',
    test=[270141,270200],transfer=[270201,270210],extra='Transfer is descriptive. Timing is warmed batch time per visible write.',
    lock_arms={k:dict(model='overlap' if v['main']['direct'] else 'logistic',threshold=v['main']['threshold'],negatives=v['main']['negatives']) for k,v in lock['models'].items()})
with open('freeze.json','x') as f:json.dump(freeze,f,indent=2)
Path('freeze.sha256').write_text(digest('freeze.json')+'  freeze.json\n')
