import importlib.util
import unittest
from types import SimpleNamespace


@unittest.skipUnless(all(importlib.util.find_spec(name) for name in
                         ['duckdb','scipy','numpy','mwparserfromhell','gensim']), 'Study dependencies')
class CourseTests(unittest.TestCase):
    def test_walk_bias_and_nonuniform_edge_weights(self):
        import numpy as np
        from scipy.sparse import csr_matrix
        from wikinav.course_walks import draw, walks
        # After 0->1 the next article can return to 0, reach 2 (2->0), or leave for 3.
        a = csr_matrix([[0,1,0,0],[1,0,1,1],[1,0,0,0],[0,0,0,0]])
        rng = np.random.default_rng(42)
        for cdf, expected in [(None,[2,1,.5]), (np.array([1.,1.2,1.8,2.,3.]),[.4,.6,.1])]:
            sampled = draw(a,np.ones(50000,int),np.zeros(50000,int),rng,.5,2,cdf)
            np.testing.assert_allclose(np.bincount(sampled, minlength=4)[[0,2,3]]/len(sampled),
                                       np.array(expected)/sum(expected),atol=.01)
        sample = walks(a,42,6,1.,2.)
        self.assertEqual(sorted(sample[:,0]),[0,1,2,3])
        self.assertTrue(np.all(sample[sample[:,0]==3,1:]==-1))
        np.testing.assert_array_equal(sample,walks(a,42,6,1.,2.))

    def test_hits_root_expands_incoming_and_cycles_agree(self):
        import numpy as np
        from scipy.sparse import csr_matrix
        from wikinav.course_graph import local_scores, authorities
        from wikinav.extension_models import cycle_scores
        from wikinav.sparse_models import hits_scores
        # 3 links into the source but is not a candidate. Node 4 is outside the base.
        a = csr_matrix([[0,1,1,0,0],[1,0,0,1,0],[0,1,0,0,0],[1,1,0,0,0],[0,0,1,0,0]])
        index = np.full(5,-1)
        targets = np.array([1,2])
        hits, cycles, record = local_scores(a,a.T.tocsr(),0,targets,index)
        self.assertEqual(record[0],4)
        self.assertTrue(np.all(index==-1))
        data = SimpleNamespace(adjacency=a,queries=[0],candidates=lambda u: targets,ids=np.arange(5))
        np.testing.assert_allclose(cycles,cycle_scores(data)[0][0])
        data.adjacency = a[:4,:4]
        np.testing.assert_allclose(hits,hits_scores(data)[0][0],atol=1e-8)
        with self.assertRaises(ArithmeticError):
            authorities(lambda x: np.array([1.,0.]),2,limit=1)

    def test_prestige_with_dangling_node(self):
        import numpy as np
        from scipy.sparse import csr_matrix
        from wikinav.course_graph import prestige
        from scripts.vi_full_eda import pagerank
        graph = csr_matrix([[0,1,1],[0,0,1],[0,0,0]])
        actual, _, _ = prestige(graph)
        np.testing.assert_allclose(actual,pagerank(graph)[0],atol=1e-11)
        self.assertAlmostEqual(actual.sum(),1.)

    def test_full_ap_and_empty_places(self):
        import numpy as np
        from wikinav.course_evaluate import retrieval
        from wikinav.full_evaluate import Scoring
        p = dict(src=np.array([1,2]), ptr=np.array([0,3,5]), weight=np.ones(2),
                 group=np.array([0,0,0,1,1]), dst=np.array([6,7,8,6,7]), train=np.zeros(5))
        sc = Scoring(p,{1:{'6':11,'7':20,'oov:x':99}, 2:{'9':30}}, {})
        values = retrieval(sc,np.array([3,1]))
        np.testing.assert_allclose(values['map'],[(1+2/3)/3,0])
        np.testing.assert_allclose(values['precision10'],[.2,0])
        np.testing.assert_allclose(values['f1_10'],[4/13,0])

    def test_backoff(self):
        import numpy as np
        from wikinav.course_predict import backoff
        np.testing.assert_allclose(backoff(np.zeros(2),np.array([2,0]),0,0),[.75,.25])
        np.testing.assert_allclose(backoff(np.array([2,8]),np.array([2,0]),10,1),[.475,.525])
