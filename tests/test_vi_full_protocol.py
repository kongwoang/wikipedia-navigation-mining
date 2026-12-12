"""Preflight checks for the frozen design, without reading any validation or test labels."""
import importlib.util
import unittest

from wikinav.evaluation import evaluate_source
from wikinav.ranking import rank_candidates


class BoundaryTests(unittest.TestCase):
    def test_source_absent_vs_no_label(self):
        no_source = evaluate_source("1", [], [], {"oov:unmapped": 15})
        self.assertEqual(no_source.all_metrics["ndcg@10"], 0)
        self.assertEqual(no_source.status, "empty_candidates")
        no_label = evaluate_source("1", ["2"], ["2"], {})
        self.assertIsNone(no_label.all_metrics["ndcg@10"])

    def test_mask_before_top_k_and_preserve_order(self):
        scores = {str(i): float(i // 4) for i in range(2,32)}
        valid = [str(i) for i in range(2,8)]
        full = rank_candidates("1", list(scores), scores, k=30)
        closed = rank_candidates("1", valid, {i:scores[i] for i in valid}, k=20)
        self.assertEqual([i for i in full if i in valid], closed)
        self.assertFalse(set(full[:20]) & set(closed))
        labels = {closed[0]:15, "oov:other":60}
        d = evaluate_source("1",valid,closed,labels).all_metrics["ndcg@10"]
        o = evaluate_source("1",list(scores),full[:20],labels).all_metrics["ndcg@10"]
        self.assertTrue(0 < d < 1)
        self.assertLess(o-d, 0)
        for fetched in [False,True]:
            opened = o if fetched else 0
            restricted = d if fetched else 0
            self.assertAlmostEqual(o-restricted, (o-opened)+(opened-restricted))


@unittest.skipUnless(importlib.util.find_spec("duckdb"), "Study dependencies")
class PanelTests(unittest.TestCase):
    def test_disjoint_and_invariant_to_order(self):
        from scripts.freeze_vi_full import partition
        cfg = dict(degree=[5,500],lower=[0,1,100,1000],names=['zero','low','medium','high'],
                   dev=[1]*4,evaluation=[1]*4,salt='panel-test')
        rows = [(i,5,n) for i,n in enumerate([0,0,1,99,100,999,1000,2000],1)]
        selected, stats = partition(rows,cfg)
        self.assertEqual((selected,stats),partition(reversed(rows),cfg))
        self.assertEqual([row[1] for row in selected], [s for s in cfg['names'] for _ in range(2)])
        self.assertEqual(len({r[2] for r in selected}),8)
        with self.assertRaises(ValueError):
            partition(rows[:-1],cfg)
        with self.assertRaises(ValueError):
            partition(rows+[rows[0]],cfg)

    def test_bad_config_rejected(self):
        import tomllib
        from scripts.freeze_vi_full import CONFIG, validate
        cfg=tomllib.loads(CONFIG.read_text())
        validate(cfg)
        cfg['validation']=cfg['primary']
        with self.assertRaises(ValueError):
            validate(cfg)


@unittest.skipUnless(importlib.util.find_spec("scipy"), "Study dependencies")
class NeighborhoodTests(unittest.TestCase):
    def test_unloaded_rows_are_dangling(self):
        import numpy as np
        from scipy.sparse import csr_matrix
        from wikinav.sparse_models import normalize, solve_ppr
        for available in [False, True]:
            # Two direct targets. The second one points to the first only when its row is available.
            graph = csr_matrix([[0,1,1], [0,0,0], [0,int(available),0]])
            scores, diag = solve_ppr(normalize(graph),0,damping=.5,tolerance=1e-10)
            self.assertLessEqual(diag['residual'],1e-10)
            normalized = scores[1:]/scores[1:].sum()
            np.testing.assert_allclose(normalized, [.6,.4] if available else [.5,.5],atol=1e-9)
