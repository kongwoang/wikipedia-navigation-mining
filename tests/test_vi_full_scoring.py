import importlib.util
import unittest


@unittest.skipUnless(all(importlib.util.find_spec(name) for name in ['duckdb','scipy','mwparserfromhell']),
                     'Requires study environment')
class FullScoringTests(unittest.TestCase):
    def test_compare_with_reference(self):
        import numpy as np
        from wikinav.full_evaluate import Scoring, ranking
        from wikinav.evaluation import evaluate_source
        rng=np.random.default_rng(24)
        n=42
        ptr=np.r_[0,np.cumsum(rng.integers(5,60,n))]
        d=np.diff(ptr)
        src=np.arange(n)+1000
        group=np.repeat(np.arange(n),d)
        p=dict(src=src,weight=np.ones(n),ptr=ptr,group=group,train=np.zeros(ptr[-1]),
               dst=np.arange(ptr[-1])+10000,place=np.arange(ptr[-1])-ptr[group]+1)
        truth={}
        for i,u in enumerate(src):
            if i%7==0:
                continue
            truth[u]={str(t):int(rng.integers(10,100)) for t in p['dst'][ptr[i]:ptr[i+1]] if rng.random()>.6}
            truth[u]['oov:other']=23
        sc=Scoring(p,truth,{})
        perm=np.concatenate([rng.permutation(np.arange(ptr[i],ptr[i+1])) for i in range(n)])
        for fraction in [0,.1,.7,1]:
            keep=rng.random(len(perm))<fraction
            ranks=ranking(p,perm,keep)
            values=sc.score(ranks[sc.indices])
            for i,u in enumerate(src):
                indices=perm[ptr[i]:ptr[i+1]]
                candidates=[str(p['dst'][j]) for j in indices if keep[j]]
                reference=evaluate_source(str(u),candidates,candidates[:20],truth.get(u,{}))
                if not sc.ok[i]:
                    self.assertIsNone(reference.all_metrics['ndcg@10'])
                    continue
                for k,ref in [('ndcg','ndcg@10'),('mrr','mrr@10'),('recall20','recall@20'),
                              ('mass10','mass_recall@10'),('unseen10','recall@10')]:
                    self.assertAlmostEqual(values[k][i],reference.all_metrics[ref])
                ideal=sorted(candidates,key=lambda t:-truth[u].get(t,0))
                self.assertAlmostEqual(values['ceiling'][i],
                    evaluate_source(str(u),candidates,ideal[:10],truth[u]).all_metrics['ndcg@10'])
