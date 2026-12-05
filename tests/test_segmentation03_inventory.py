import unittest
from nca.segmentation03_fixture import generate_segmentation03_fixture,audit_segmentation03_fixture
from nca.segmentation03_process import evaluate_segmentation03_candidate_inventory


class Segmentation03InventoryTests(unittest.TestCase):
    def setUp(self):
        self.fixture=generate_segmentation03_fixture(321)

    def test_three_way_split_and_ambiguous_surface(self):
        audit=audit_segmentation03_fixture(self.fixture)
        self.assertTrue(audit["split_integrity"])
        self.assertEqual(audit["observation_id_overlap"],0)
        self.assertEqual(audit["context_family_overlap"],0)
        self.assertTrue(audit["surface_is_target_in_single_case"])
        self.assertTrue(audit["same_surface_crosses_gold_boundary_in_other_case"])

    def test_public_rows_contain_only_id_and_text(self):
        for data in (self.fixture.training,self.fixture.validation,self.fixture.final_heldout):
            for row in data.observations:
                self.assertEqual(set(row.to_dict()),{"observation_id","text"})

    def test_empty_candidate_inventory_is_zero(self):
        result=evaluate_segmentation03_candidate_inventory(self.fixture,[])
        self.assertEqual(result["candidate_type_count"],0)
        self.assertEqual(result["candidate_type_recall"],0.0)
        self.assertEqual(result["gold_labels_disclosed"],0)

    def test_perfect_inventory_scores_one_without_disclosing_gold(self):
        records=self.fixture.evaluator._HiddenSegmentation03Evaluator__records
        gold={next(row.text[a:b] for row in self.fixture.validation.observations
                   if row.observation_id==r.observation_id)
              for r in records if r.split=="validation" for a,b in r.target_spans}
        result=evaluate_segmentation03_candidate_inventory(self.fixture,sorted(gold))
        self.assertEqual(result["candidate_type_precision"],1.0)
        self.assertEqual(result["candidate_type_recall"],1.0)
        self.assertEqual(result["candidate_type_f1"],1.0)
        self.assertNotIn("gold_expression_surfaces",result)

    def test_extra_fragment_is_counted_as_candidate_false_positive(self):
        records=self.fixture.evaluator._HiddenSegmentation03Evaluator__records
        gold={next(row.text[a:b] for row in self.fixture.validation.observations
                   if row.observation_id==r.observation_id)
              for r in records if r.split=="validation" for a,b in r.target_spans}
        result=evaluate_segmentation03_candidate_inventory(self.fixture,list(gold)+["伪片段"])
        self.assertEqual(result["candidate_type_fp"],1)
        self.assertLess(result["candidate_type_precision"],1.0)

    def test_final_heldout_inventory_scoring_is_locked(self):
        with self.assertRaisesRegex(ValueError,"validation inventory scoring only"):
            self.fixture.evaluator.evaluate_candidates("final_heldout",[])


if __name__=="__main__":
    unittest.main()
