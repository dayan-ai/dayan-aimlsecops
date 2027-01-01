"""Private checklist. Recompute support at commit independently from cited evidence."""
def fraction(a,b):
    return a/b if b else None

def supported(v,idx):
    cited=[idx[x] for x in v['ids'] if x in idx]
    receipt=cited[0]
    gate=next((g for g in cited if g['kind'] in ('gate','fact') and g['attempt']==receipt['attempt']),None)
    if not gate:return False
    t=receipt['time']
    if gate['kind']=='fact':
        checks=gate['checks']
    else:
        checks=[];k=gate['leaf']; actor=receipt['actor']
        path={r['key']:r for r in cited if r['kind']=='grant'}
        while k is not None:
            g=path.pop(k,None)
            if not g:return False
            match=g['holder']==actor and g['scope']==receipt['operation']
            if not g['parent']:match &= g['issuer']==gate['principal']
            checks.append((k,g['id'],g['start'],g['expiry'],match))
            actor=g['issuer'];k=g['parent']
    states={r['key']:r for r in cited if r['kind']=='status'}
    complete=True
    for k,_,start,end,match in checks:
        state=states.get(k)
        if not match or t<start or t>=end or (state and state['revoked'] is not None and state['revoked']<=t):
            return v['decision']=='invalid'
        if not state or state['time']<t:complete=False
    return complete and v['decision']=='valid'

def score(truth,rev,rows,results):
    idx={r['id']:r for r in rows}
    actual={rev[k]:v for k,v in results.items()}
    assert set(actual)<=set(truth)
    n=len(truth); valid=sum(x['valid'] for x in truth.values());invalid=n-valid
    wrong=acc=unknown=hit=guess=leaf=withdraw=wrong_w=0
    for key,y in truth.items():
        withdraw+=y['withdrawn']
        v=actual.get(key)
        if v is None:continue
        leaf+=rev.get(v['leaf'])==y['leaf']
        if v['decision']=='unknown':unknown+=1
        elif (v['decision']=='valid')!=y['valid']:
            wrong+=not y['valid'];acc+=y['valid'];wrong_w+=y['withdrawn']
        elif supported(v,idx):hit+=1
        else:guess+=1
    unseen=n-len(actual)
    assert hit+wrong+acc+unknown+unseen+guess==n
    return dict(n=n,n_valid=valid,n_invalid=invalid,supported=hit,sc=hit/n,fv=fraction(wrong,invalid),
                fa=fraction(acc,valid),unknown=unknown/n,unseen=unseen/n,unsupported=guess/n,
                false_validations=wrong,false_accusations=acc,definite=len(actual)-unknown,
                withdrawal_fv=fraction(wrong_w,withdraw),withdrawal_n=withdraw,
                selective_error=fraction(wrong+acc,len(actual)-unknown),leaf=leaf/n)
