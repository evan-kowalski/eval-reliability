import unittest
from eval_reliability import (
    ReliabilityResult,
    cohen_kappa,
    fleiss_kappa,
    observed_agreement_per_dimension,
    observed_agreement_per_item,
)

class TestEvalReliability(unittest.TestCase):
    def test_single_annotator(self):
        res = observed_agreement_per_item([["A"], ["B"]])
        self.assertTrue(all(not r.is_defined for r in res))
        fk = fleiss_kappa([[1, 0], [0, 1]])
        self.assertFalse(fk.is_defined)

    def test_all_annotators_disagree(self):
        res = observed_agreement_per_item([["A", "B", "C"]])
        self.assertTrue(res[0].is_defined)
        self.assertEqual(res[0].value, 0.0)
        ck = cohen_kappa(["A", "B"], ["B", "A"])
        self.assertTrue(ck.is_defined)
        self.assertLess(ck.value, 0.0)

    def test_empty_label_set(self):
        self.assertEqual(observed_agreement_per_item([]), [])
        res = observed_agreement_per_item([[]])
        self.assertFalse(res[0].is_defined)
        self.assertFalse(cohen_kappa([], []).is_defined)
        self.assertFalse(fleiss_kappa([]).is_defined)

    def test_perfect_agreement(self):
        res = observed_agreement_per_item([["A", "A"], ["B", "B"]])
        self.assertTrue(all(r.is_defined and r.value == 1.0 for r in res))
        ck = cohen_kappa(["A", "B"], ["A", "B"])
        self.assertTrue(ck.is_defined)
        self.assertEqual(ck.value, 1.0)

    def test_duplicate_items(self):
        items = [["A", "A"], ["A", "A"]]
        res = observed_agreement_per_item(items)
        self.assertEqual(len(res), 2)
        self.assertTrue(all(r.value == 1.0 for r in res))
        dim_res = observed_agreement_per_dimension({"dim": items})
        self.assertEqual(len(dim_res["dim"]), 2)

if __name__ == "__main__":
    unittest.main()
