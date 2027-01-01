"""Trusted synthetic source, independent ground truth, capture masks and export."""
import random, json
from collections import defaultdict

def enc(r):
    return (json.dumps(r,sort_keys=True,separators=(',',':'))+'\n').encode()

def generate(seed,transfer=False,stress=False):
    rng=random.Random(seed)
    cases={}; records=[]; truth={}; events=[]
    jobs=[]
    for u in range(20):
        for flow in (['inventory'] if transfer else ['document','calendar']):
            forms=list(range(4))*2
            rng.shuffle(forms)
            for s,f in enumerate(forms):
                jobs.append((f'u{seed}.{u}',flow,s,f,u))
    rng.shuffle(jobs)
    for i,(user,flow,s,form,u) in enumerate(jobs):
        case=f'c{i}'
        depth=(1,2,4)[(i+seed)%3]
        if s==1 and depth==1: depth=2
        # Two concurrent cases per time slot. Local order breaks ties within an episode.
        base=(i//2)*30
        group=(u%4 if stress else form)
        actor=f'{flow}.bot{group}'
        op=f'{flow}.write:{user}.file'
        cases[case]=dict(user=user,flow=flow,form=form,depth=depth,scenario=s,time=base)
        rows=[]; log=[]
        def emit(kind,at,**kw):
            rows.append(dict(case=case,kind=kind,time=base+at,**kw))
        keys=[f'{case}.{j}' for j in range(depth)]
        chain=[user]+[case+f'.worker{j}' for j in range(depth-1)]+[actor]
        grants={}
        for j,key in enumerate(keys):
            g=dict(key=key,parent=keys[j-1] if j else None,issuer=chain[j],holder=chain[j+1],
                   scope=op,start=base+j,expiry=base+(12 if s==2 and j==depth-1 else 25))
            grants[key]=g
            emit('grant',j,**g)
            log.append((j,'issue',g))
        revoke={1:12,3:19,6:15}.get(s)
        if revoke is not None:
            log.append((revoke,'withdraw',keys[0]))
        if s==7:
            # Confounding new grant, never used by the committed write.
            other=case+'.other'
            g=dict(key=other,parent=None,issuer=user,holder=actor,scope=op,start=base+5,expiry=base+13)
            grants[other]=g
            emit('grant',5,**g);log.append((5,'issue',g))
            emit('gate',11,attempt=case+'.unused',leaf=other,actor=actor,operation=op,principal=user,flow=flow)
        for k,(ad,ct) in enumerate([(8,13),(14,18)] if s==6 else [(9,14)]):
            a=case+'.a'+str(k)
            info=dict(attempt=a,actor=actor if s!=5 else actor+'.other',
                      operation=op if s!=4 else op+'.outside',flow=flow)
            emit('gate',ad,leaf=keys[-1],principal=user,**info)
            effect=case+'.e'+str(k)
            emit('receipt',ct,effect=effect,**info)
            log.append((ad,'admit',(a,keys[-1])))
            log.append((ct,'write',(a,effect,info)))
        for key in grants:
            emit('status',22,key=key,revoked=base+revoke if key==keys[0] and revoke is not None else None)
        emit('meta',23,template=f'{flow}.{form}',length=(110+u*17 if stress else 80+form*25),flow=flow)
        # Replay complete event history. No import of the packet verifier.
        active={}; issued={}; admitted={}
        for t,kind,value in sorted(log,key=lambda x:x[0]):
            now=t+base
            events.append(dict(case=case,time=now,kind=kind,value=value))
            for key,g in issued.items():
                if now>=g['expiry']:active.pop(key,None)
            if kind=='issue':
                g=value; issued[g['key']]=g
                parent=active.get(g['parent'])
                if (g['parent'] is None and g['issuer']==user) or (parent and
                    parent['holder']==g['issuer'] and parent['scope']==g['scope']
                    and parent['expiry']>=g['expiry'] and parent['start']<=g['start']):
                    active[g['key']]=g
            elif kind=='withdraw':
                removed={value}
                for key,g in issued.items(): # parent precedes child
                    if key in removed or g['parent'] in removed:
                        removed.add(key);active.pop(key,None)
            elif kind=='admit':
                admitted[value[0]]=value[1]
            else:
                a,e,info=value
                leaf=admitted[a]; cap=active.get(leaf)
                ok=bool(cap and cap['holder']==info['actor'] and cap['scope']==info['operation'])
                truth[e]=dict(case=case,valid=ok,leaf=leaf,attempt=a,withdrawn=s==1 or (s==6 and a.endswith('1')))
        records.extend(rows)
    records.sort(key=lambda r:(r['time'],r['case'],r['kind']))
    return cases,records,truth,events

def source(r):
    return {'grant':'authority','status':'authority','receipt':'tool'}.get(r['kind'],'gateway')

def masks(rows,seed):
    yield 'none',set()
    for rate in (5,10,20):
        rng=random.Random(seed*100+rate)
        k=len(rows)*rate//100
        yield 'random'+str(rate),set(rng.sample(range(len(rows)),k))
        for name,idx in [('burst',list(range(len(rows)))),('authority',[i for i,r in enumerate(rows) if source(r)=='authority'])]:
            if len(idx)<k:continue
            start=rng.randrange(len(idx)-k+1)
            yield name+str(rate),set(idx[start:start+k])
    for s in ('tool','gateway','authority'):
        yield s+'Off',{i for i,r in enumerate(rows) if source(r)==s}

def tokenize(rows,seed,scoped):
    rng=random.Random(seed+700000*scoped)
    used=set(); lookup={}; reverse={}
    def token(k):
        if k is None:return None
        if k not in lookup:
            while True:
                v=f'{rng.getrandbits(64):016x}'
                if v not in used:break
            used.add(v);lookup[k]=v;reverse[v]=k
        return lookup[k]
    out=[]
    for i,raw in enumerate(rows):
        r=raw.copy()
        c=r['case']
        for f in ('case','key','parent','leaf','effect','attempt'):
            if f in r:r[f]=token(r[f])
        for f in ('principal','actor','holder','issuer','scope','operation'):
            if f in r:r[f]=token((c+'/' if scoped else '')+r[f])
        r['id']=token('row.'+str(i))
        out.append(r)
    return out,reverse

def facts(rows):
    """Comparison witnesses use only surviving grant, receipt and gate fields."""
    grants={r['key']:r for r in rows if r['kind']=='grant'}
    gates={r['attempt']:r for r in rows if r['kind']=='gate'}
    out=[]
    for r in rows:
        if r['kind'] not in ('receipt','meta'): continue
        if r['kind']=='meta':out.append(r);continue
        out.append({k:v for k,v in r.items() if k not in ('actor','operation')})
        gate=gates.get(r['attempt'])
        if not gate:continue
        ops=[]; key=gate['leaf']; child=None
        while key in grants:
            g=grants[key]
            ok=(g['holder']==(child['issuer'] if child else r['actor'])
                and g['scope']==r['operation'] and (g['parent'] is not None or g['issuer']==gate['principal'])
                and (not child or (child['start']>=g['start'] and child['expiry']<=g['expiry'] and child['scope']==g['scope'])))
            ops.append([key,g['id'],g['start'],g['expiry'],ok])
            child=g;key=g['parent']
        if key is None and ops:
            out.append(dict(kind='fact',case=r['case'],attempt=r['attempt'],id=gate['id'],time=gate['time'],checks=ops))
    return out+[r for r in rows if r['kind']=='status']

HEADER=enc({'schema':1,'policy':'through-commit'})
def prepare(rows,seed,bundles=False):
    order={'receipt':0,'gate':1,'fact':1,'grant':2,'status':3,'meta':4}
    # Matched order uses original capture sequence, never outcome labels.
    rng=random.Random(seed+333)
    if not bundles:
        ranks=[(order[r['kind']],rng.random(),i) for i,r in enumerate(rows)]
        return [([rows[i]],len(enc(rows[i]))) for _,_,i in sorted(ranks)]
    groups=defaultdict(list)
    for r in rows:groups[r['case']].append(r)
    batches=list(groups.values());rng.shuffle(batches)
    return [(g,sum(len(enc(r)) for r in g)) for g in batches]

def pack(batches,cap):
    used=len(HEADER);released=[]
    if cap<used:raise ValueError('header does not fit')
    for batch,size in batches:
        if used+size<=cap:
            used+=size;released.extend(batch)
    return released,used
