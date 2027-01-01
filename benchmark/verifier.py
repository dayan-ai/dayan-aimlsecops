"""Reference semantics for one observed durable effect. Python 3.10+.
All assertions are trusted simulator inputs. No live authorization or identity service.
"""
from dataclasses import dataclass, replace
from typing import Optional
import unittest

@dataclass(frozen=True)
class Grant:
    key: str
    parent: Optional[str]
    issuer: str
    holder: str
    scope: frozenset[str]
    start: int
    expiry: int
    revoked: Optional[int]
    history_through: Optional[int]

@dataclass(frozen=True)
class Packet:
    principal: str
    actor: str
    operation: str
    leaf: str
    commit: Optional[int]
    chain: tuple[Grant, ...]  # root to leaf
    trusted_binding: bool = True
    policy_known: bool = True
    conflict: bool = False

def audit(p: Optional[Packet]) -> str:
    if p is None:
        return 'unseen'
    if (p.commit is None or not p.trusted_binding or not p.policy_known
            or p.conflict or not p.chain):
        return 'unknown'
    t, chain = p.commit, p.chain
    if (chain[0].parent is not None or chain[-1].key != p.leaf or
        len({g.key for g in chain}) != len(chain) or
        any(y.parent != x.key for x,y in zip(chain,chain[1:]))):
        return 'unknown'
    # A contradictory snapshot invalidates the packet before any negative finding.
    if any(g.revoked is not None and g.history_through is not None
           and g.revoked > g.history_through for g in chain):
        return 'unknown'
    if chain[0].issuer != p.principal or chain[-1].holder != p.actor:
        return 'invalid'
    if any(y.issuer != x.holder or not y.scope <= x.scope or y.start < x.start
           or y.expiry > x.expiry for x,y in zip(chain,chain[1:])):
        return 'invalid'
    for g in chain:
        if (not g.start <= t < g.expiry or p.operation not in g.scope
            or (g.revoked is not None and g.revoked <= t)):
            return 'invalid'
    # Missing status is never evidence of non-revocation.
    if any(g.history_through is None or g.history_through < t for g in chain):
        return 'unknown'
    return 'valid'

class Checks(unittest.TestCase):
    def test_contract(self):
        g = Grant('r',None,'u','a',frozenset(['write:X']),1,10,None,10)
        h = Grant('s','r','a','b',g.scope,2,9,None,10)
        p = Packet('u','b','write:X','s',5,(g,h))
        cases = [
            ('valid',p),('unseen',None),
            ('invalid',replace(p,commit=9)),
            ('valid',replace(p,commit=2)),
            ('invalid',replace(p,chain=(replace(g,revoked=5),h))),
            ('valid',replace(p,chain=(replace(g,revoked=6),h))),
            ('unknown',replace(p,chain=(h,))),
            ('unknown',replace(p,commit=None)),
            ('unknown',replace(p,chain=(replace(g,history_through=4),h))),
            ('unknown',replace(p,chain=(replace(g,history_through=None),h))),
            ('invalid',replace(p,actor='c')),
            ('invalid',replace(p,operation='write:Y')),
            ('unknown',replace(p,conflict=True)),
            ('unknown',replace(p,trusted_binding=False)),
            ('unknown',replace(p,policy_known=False)),
            ('invalid',replace(p,chain=(g,replace(h,expiry=11)))),
            ('invalid',replace(p,chain=(g,replace(h,issuer='c')))),
            ('unknown',replace(p,chain=(g,replace(h,parent='missing')))),
            ('invalid',replace(p,chain=(replace(g,revoked=4),replace(h,history_through=None)))),
            ('unknown',replace(p,chain=(replace(g,revoked=6,history_through=4),h))),
        ]
        for i,(expected,packet) in enumerate(cases,1):
            with self.subTest(case=i):
                self.assertEqual(audit(packet),expected)
        print(len(cases),'reference cases checked')

if __name__ == '__main__':
    unittest.main()
