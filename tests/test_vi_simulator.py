import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec("duckdb"),"Study dependencies")
class TraversalTests(unittest.TestCase):
    def run_case(self,policy,budget=8):
        from wikinav.full_crawl import traverse
        # Initial 0 discovers 1 and 2, then 1 points to 3 and 2. 4 is the catalog restart.
        return traverse(policy,2601,[0,1,3,2,4,5,6,7],[0,2,4,5,5,6,7,7,7],
                        [1,2,3,2,5,6,7],[0,0,10,50,0,0,0,0],2,[budget])

    def test_frontiers(self):
        for policy,head in [('bfs',[0,1,2,3]),('observed_inlinks',[0,1,2,3]),
                            ('train_popularity',[0,1,3,2]),('random_frontier',None)]:
            order,log=self.run_case(policy)
            if head:
                self.assertEqual(list(order[:4]),head)
            self.assertEqual(set(order),set(range(8)))
            self.assertEqual(list(order[:5]),list(self.run_case(policy,5)[0]))
            self.assertEqual(log[0]['restarts'],1)

    def test_dynamic_priority_and_ties(self):
        from wikinav.full_crawl import traverse
        # 2 and 3 tie. 3 wins by catalog then its row promotes 4.
        order,_=traverse('observed_inlinks',1,[0,3,2,4,1],[0,3,3,3,4,4],[2,3,4,4],[0]*5,1,[5])
        self.assertEqual(list(order),[0,3,4,2,1])
