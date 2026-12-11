import importlib.util
import unittest


@unittest.skipUnless(all(importlib.util.find_spec(p) for p in ("duckdb","mwparserfromhell","scipy","gensim")), "Requires the study dependencies")
class ExpansionTests(unittest.TestCase):
    def test_link_order_follows_formatted_text_and_skips_citations(self):
        from wikinav.vi_expansion_data import ordered_links
        text = "[[Hà Nội]] ''[[Nam_Định#Lịch sử]]'' [[Huế]] <ref>[[X]]</ref> {{Hộp|[[Y]]}}\n== [[Đà Nẵng]] ==\n[[Huế]]"
        self.assertEqual(list(ordered_links(text)), ["Hà Nội","Nam Định","Huế","Đà Nẵng","Huế"])

    def test_changing_support_preserves_order_of_common_destinations(self):
        from wikinav.vi_expansion import MODELS,ranks
        features={str(i):dict(core=i%2==0,position=i,train=i%3,popularity=i*5,ppr=i/200) for i in range(1,15)}
        for model in MODELS:
            ranking=ranks("99",features,model,10.)
            self.assertEqual([t for t in ranking["expanded"] if features[t]["core"]],ranking["core"])

    def test_permutation_uses_same_values_and_zeroes_no_candidates(self):
        from wikinav.vi_expansion import model_scores
        f={str(i):dict(position=i,train=0,popularity=0) for i in range(1,10)}
        original=model_scores("source",f,"click_position",100.)
        shuffled=model_scores("source",f,"click_shuffled_position",100.)
        self.assertEqual(sorted(original.values()),sorted(shuffled.values()))
        self.assertNotEqual(original,shuffled)
