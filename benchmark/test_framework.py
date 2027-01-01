import unittest
import simulation as sim
from review import review
from scoring import score
from privacy import pair_list,features
from verifier import Checks

class Pipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases,cls.rows,cls.truth,_=sim.generate(82000)
        cls.sc,cls.rev=sim.tokenize(cls.rows,82000,True)

    def test_known_answers(self):
        self.assertEqual((len(self.cases),len(self.truth)),(320,360))
        self.assertEqual(sum(t['valid'] for t in self.truth.values()),160)
        for arm,rows in [('B2',self.sc),('M1',self.sc),('M2',sim.facts(self.sc))]:
            out=review(rows,arm)
            self.assertEqual(score(self.truth,self.rev,rows,out)['sc'],1)
        self.assertGreater(score(self.truth,self.rev,self.sc,review(self.sc,'B1'))['fv'],0)

    def test_budgets_and_alias_invariance(self):
        st,rev=sim.tokenize(self.rows,82000,False)
        masks=dict(sim.masks(self.rows,82000))
        self.assertEqual(len(masks['authority10']),len(masks['random10']))
        for bundle in (False,True):
            prior=[]
            for rows,mapping in [(st,rev),(self.sc,self.rev)]:
                b=sim.prepare([r for i,r in enumerate(rows) if i not in masks['random10']],82000,bundle)
                results=[]
                for cap in (100000,250000,450000):
                    released,n=sim.pack(b,cap)
                    self.assertEqual(n,len(sim.HEADER)+sum(len(sim.enc(r)) for r in released))
                    self.assertLessEqual(n,cap)
                    results.append((n,score(self.truth,mapping,released,review(released,'M1'))['sc']))
                if prior:self.assertEqual(prior,results)
                prior=results
    def test_twins(self):
        c=next(k for k,v in self.cases.items() if v['scenario']==1)
        rows=[r for r in self.sc if self.rev[r['case']]==c]
        modified=[dict(r,revoked=r['time']-1) if r['kind']=='status' and r['revoked'] else r for r in rows]
        label=lambda rs:next(iter(review(rs,'M1').values()))['decision']
        self.assertEqual((label(rows),label(modified)),('invalid','valid'))
        hidden=lambda rs:[r for r in rs if r['kind']!='status']
        self.assertEqual(hidden(rows),hidden(modified))
        self.assertEqual(label(hidden(rows)),'unknown')
    def test_duplicates(self):
        r=next(x for x in self.sc if x['kind']=='receipt')
        out=review(self.sc,'M1')
        self.assertEqual(out,review(self.sc+[r],'M1'))
        self.assertEqual(review(self.sc+[dict(r,time=r['time']+1)],'M1')[r['effect']]['decision'],'unknown')
    def test_source_outage(self):
        x=[r for r in self.sc if r['kind']!='receipt']
        self.assertEqual(review(x,'M1'),{})
        self.assertEqual(score(self.truth,self.rev,x,{})['unseen'],1)
    def test_no_direct_labels(self):
        restricted={'scenario','valid','withdrawn','depth','user','seed'}
        for r in self.sc:self.assertFalse(restricted.intersection(r))
        f=features(self.sc);self.assertEqual(len(f),320)
        self.assertEqual(len(set.union(*(v[1] for v in f.values()))),320)
        pairs=pair_list(self.cases,82000)
        for same in (True,False):
            counts=[sum(s==same and y==j for _,_,y,s in pairs) for j in range(2)]
            self.assertGreater(counts[0],0);self.assertEqual(*counts)
    def test_transfer(self):
        cases,rows,truth,_=sim.generate(82001,transfer=True)
        self.assertEqual(len(cases),160)
        self.assertEqual({v['flow'] for v in cases.values()},{'inventory'})
        self.assertEqual(len(truth),180)
if __name__=='__main__': unittest.main()
