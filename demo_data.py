"""Regenerate the public demo from the frozen verifier. Run from repository root."""
import json
import sys
from pathlib import Path
from collections import Counter
sys.path.insert(0, 'benchmark')
from simulation import generate, masks, tokenize
from review import review
from scoring import score

totals = {}
for seed in range(270141, 270201):
    cases, raw, truth, _ = generate(seed)
    rows, reverse = tokenize(raw, seed, True)
    for name, lost in masks(raw, seed):
        if name.endswith('Off'):
            continue
        evidence = [r for i, r in enumerate(rows) if i not in lost]
        answers = review(evidence, 'M1')
        result = score(truth, reverse, evidence, answers)
        assert result['unsupported'] == result['false_validations'] == result['false_accusations'] == 0
        counts = totals.setdefault(name, Counter())
        counts.update(supported=result['supported'], unknown=round(result['unknown']*360),
                      unseen=360-len(answers), removed=len(lost))
assert all(x['supported']+x['unknown']+x['unseen']==21600 for x in totals.values())
assert totals['random10']['supported'] == 12251
# Select two real two-grant paths with the same event structure.
# These are distinct matched scenarios, not repeated observations of one write.
cases, raw, truth, _ = generate(270141)
rows, reverse = tokenize(raw, 270141, True)
variants = []
for scenario in (1, 3):
    case = next(k for k,v in cases.items() if v['scenario']==scenario and v['depth']==2 and v['flow']=='calendar')
    batch = [r for r in rows if reverse[r['case']]==case and r['kind']!='meta']
    assert [r['kind'] for r in batch] == ['grant','grant','gate','receipt','status','status']
    outcomes = []
    for mask in range(64):
        evidence = [r for i,r in enumerate(batch) if mask & (1<<i)]
        def decision(arm):
            return next(iter(review(evidence,arm).values()), {'decision':'unseen'})['decision']
        outcomes.append([decision('B1'),decision('M1')])
    variants.append(dict(case=case,outcomes=outcomes))
assert variants[0]['outcomes'][63]==['valid','invalid']
assert variants[1]['outcomes'][63]==['valid','valid']
assert variants[0]['outcomes'][47]==variants[1]['outcomes'][47]==['unknown','unknown']
Path('demo-data.json').write_text(json.dumps(dict(totals=totals,variants=variants),indent=1)+'\n')
print(totals)
