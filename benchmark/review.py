"""Public evidence processor. No labels, masks or private mappings."""
from verifier import Grant, Packet, audit
from collections import defaultdict

def review(rows,mode):
    index={}; bad=set()
    for r in rows:
        old=index.setdefault(r['id'],r)
        if old!=r:bad.update((old['case'],r['case']))
    gates={}; grants={}; status={}; receipts={}; pool=defaultdict(list)
    for r in index.values():
        kind=r['kind']
        target,key={'grant':(grants,'key'),'status':(status,'key'),'gate':(gates,'attempt'),
                    'fact':(gates,'attempt'),'receipt':(receipts,'effect')}.get(kind,(None,None))
        if target is None:continue
        if target.setdefault(r[key],r)!=r:bad.add(r['case'])
        if kind=='gate':pool[r['actor'],r['operation'],r['flow']].append(r)
    out={}
    for eid,r in receipts.items():
        verdict=out[eid]=dict(decision='unknown',reason='missing binding',ids=[r['id']],leaf=None)
        if r['case'] in bad:
            verdict['reason']='conflict';continue
        gate=gates.get(r['attempt'])
        if mode=='B0':
            candidates=[g for g in pool[r['actor'],r['operation'],r['flow']] if 0<=r['time']-g['time']<=10]
            if not candidates:continue
            latest=max(g['time'] for g in candidates)
            matched=[g for g in candidates if g['time']==latest]
            if len(matched)!=1:continue
            gate=matched[0]
        if not gate or gate['case']!=r['case'] or gate['time']>r['time']:continue
        verdict['ids'].append(gate['id'])
        t=gate['time'] if mode=='B1' else r['time']
        if mode=='M2':
            checks=gate['checks']
            incomplete=False; violation=False
            for key,ref,start,end,ok in checks:
                s=status.get(key);verdict['ids'].append(ref)
                if s:verdict['ids'].append(s['id'])
                incomplete |= not s or s['time']<t
                violation |= not ok or not start<=t<end or bool(s and s['revoked'] is not None and s['revoked']<=t)
            decision='invalid' if violation else 'unknown' if incomplete else 'valid'
        else:
            if (r['actor'],r['operation'])!=(gate['actor'],gate['operation']): continue
            key=gate['leaf']; chain=[];seen=set()
            verdict['leaf']=key
            while key is not None and key in grants and key not in seen:
                seen.add(key);g=grants[key]
                if g['case']!=r['case']:break
                s=status.get(key)
                verdict['ids'].append(g['id'])
                if s:verdict['ids'].append(s['id'])
                chain.append(Grant(key,g['parent'],g['issuer'],g['holder'],frozenset([g['scope']]),g['start'],g['expiry'],
                                   s and s['revoked'],s and s['time']))
                key=g['parent']
            if key is not None:
                verdict['reason']='incomplete path';continue
            decision=audit(Packet(gate['principal'],r['actor'],r['operation'],gate['leaf'],t,tuple(reversed(chain))))
        verdict.update(decision=decision,reason={'valid':'all predicates supported','unknown':'status gap',
                                                'invalid':'explicit violation'}[decision])
    return out
