"""Numerical and denominator checks for the May snapshot analysis."""
import importlib.util
import unittest


@unittest.skipUnless(all(importlib.util.find_spec(p) for p in ("duckdb","scipy","numpy")), "Study dependencies")
class EdaTests(unittest.TestCase):
    def test_pagerank_redistributes_dangling_and_includes_isolates(self):
        import numpy as np
        from scipy.sparse import csr_matrix
        from scripts.vi_full_eda import components, pagerank
        # 0 <-> 1 -> 2. Page 3 has no incident edges.
        a = csr_matrix([[0,1,0,0],[1,0,1,0],[0,0,0,0],[0,0,0,0]])
        transition = np.array([[0,1,0,0],[.5,0,.5,0],[.25]*4,[.25]*4])
        exact = np.linalg.solve(np.eye(4) - .85*transition.T, np.full(4,.15/4))
        rank, diag = pagerank(a)
        np.testing.assert_allclose(rank,exact,atol=1e-10,rtol=0)
        self.assertLess(diag["residual_l1"],1e-11)
        weak,strong = components(a)
        self.assertEqual((weak["count"],weak["largest"],strong["count"],strong["largest"]), (2,3,3,2))

    def test_shared_support_and_distinct_monthly_denominators(self):
        import numpy as np
        from scripts.vi_full_eda import overlap, positions, relatedness
        d = overlap(np.array([10,10,0,0]),np.array([0,20,60,0]))
        self.assertAlmostEqual(d["jaccard"],1/3)
        self.assertAlmostEqual(d["weighted_jaccard"],1/9)
        self.assertAlmostEqual(d["lost_click_share"],.5)
        self.assertAlmostEqual(d["new_click_share"],.75)
        self.assertAlmostEqual(relatedness([3,3,1],[1,1,10]),-1)
        with self.assertRaises(ValueError):
            positions(np.array([1,3]),np.array([2]))
