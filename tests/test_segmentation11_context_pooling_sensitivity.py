import unittest
from experiments.segmentation11_context_pooling_sensitivity import audit_context_pooling_sensitivity


class ContextPoolingSensitivityTests(unittest.TestCase):
    def fixture(self):
        obs={"c1":"甲山海风乙","c2":"丙山海风丁","d1":"戊山海风己","d2":"庚山海风辛"}
        return obs,{"c1":"chat","c2":"chat","d1":"document","d2":"document"}

    def test_pooled_only_candidate_is_not_claimed_as_local_transfer(self):
        obs,ctx=self.fixture()
        result=audit_context_pooling_sensitivity(obs,ctx,min_length=2,max_length=3,min_occurrences=3,
            min_distinct_observations=2,min_left_context_diversity=2,min_right_context_diversity=2)
        profile=next(x for x in result["candidate_profiles"] if x["surface"]=="山海风")
        self.assertEqual(profile["discovery_mode"],"POOLED_ONLY")
        self.assertEqual(profile["pooled_occurrence_count"],4)
        self.assertEqual(profile["local_qualifying_contexts"],[])
        self.assertGreater(result["pooled_only_candidate_count"],0)

    def test_local_candidates_are_in_pooled_inventory(self):
        obs={"a":"甲山海风乙","b":"丙山海风丁","c":"戊山海风己","d":"庚山海风辛"}
        ctx={"a":"chat","b":"chat","c":"chat","d":"document"}
        result=audit_context_pooling_sensitivity(obs,ctx,min_length=2,max_length=3,min_occurrences=3,
            min_distinct_observations=2,min_left_context_diversity=2,min_right_context_diversity=2)
        self.assertEqual(result["local_union_not_pooled_count"],0)
        self.assertTrue(result["invariants"]["local_qualified_candidates_are_in_pooled_inventory"])

    def test_overlapping_candidates_are_not_resolved(self):
        obs={"a":"甲山海风铃乙","b":"丙山海风景丁","c":"戊山海风吹己","d":"庚山海风来辛"}
        ctx={key:"chat" for key in obs}
        result=audit_context_pooling_sensitivity(obs,ctx,min_length=2,max_length=3,min_occurrences=3,
            min_distinct_observations=2,min_left_context_diversity=1,min_right_context_diversity=1)
        surfaces={x["surface"] for x in result["candidate_profiles"]}
        self.assertIn("山海",surfaces); self.assertIn("海风",surfaces)
        self.assertTrue(all(x["overlap_policy"]=="RETAIN_ALL_CANDIDATE_HYPOTHESES_NO_WINNER"
                            for x in result["candidate_profiles"]))

    def test_context_mapping_must_be_exact(self):
        obs,_=self.fixture()
        with self.assertRaises(ValueError): audit_context_pooling_sensitivity(obs,{"c1":"chat"})

    def test_input_order_invariant(self):
        obs,ctx=self.fixture()
        a=audit_context_pooling_sensitivity(obs,ctx)
        b=audit_context_pooling_sensitivity(dict(reversed(list(obs.items()))),ctx)
        self.assertEqual(a["pooled_input_digest"],b["pooled_input_digest"])
        self.assertEqual(a["candidate_profiles"],b["candidate_profiles"])


if __name__=="__main__": unittest.main()
