import unittest
from experiments.segmentation11_context_boundary_profiles import audit_context_boundary_profiles


class ContextBoundaryProfileTests(unittest.TestCase):
    def test_shared_and_context_specific_boundary_pairs_are_separated(self):
        obs={"c1":"甲山海风乙","c2":"丙山海风丁","d1":"甲山海风乙","d2":"戊山海风己"}
        ctx={"c1":"chat","c2":"chat","d1":"document","d2":"document"}
        result=audit_context_boundary_profiles(obs,ctx,min_length=3,max_length=3,
            min_occurrences=3,min_distinct_observations=2,
            min_left_context_diversity=2,min_right_context_diversity=2)
        item=next(x for x in result["candidate_profiles"] if x["surface"]=="山海风")
        self.assertEqual(item["pooled_occurrence_count"],4)
        self.assertEqual(item["active_context_count"],2)
        self.assertEqual(item["shared_pair_count"],1)
        self.assertEqual(item["shared_exact_boundary_pairs_across_all_active_contexts"],[{"left":"甲","right":"乙"}])
        chat=next(x for x in item["context_profiles"] if x["context"]=="chat")
        doc=next(x for x in item["context_profiles"] if x["context"]=="document")
        self.assertEqual(chat["occurrence_count"],2)
        self.assertEqual(doc["occurrence_count"],2)

    def test_no_shared_pair_is_not_a_negative_candidate_label(self):
        obs={"a":"甲山海风乙","b":"丙山海风丁","c":"戊山海风己","d":"庚山海风辛"}
        ctx={"a":"chat","b":"chat","c":"document","d":"document"}
        result=audit_context_boundary_profiles(obs,ctx,min_length=3,max_length=3,
            min_occurrences=3,min_distinct_observations=2,
            min_left_context_diversity=2,min_right_context_diversity=2)
        item=next(x for x in result["candidate_profiles"] if x["surface"]=="山海风")
        self.assertEqual(item["shared_pair_count"],0)
        self.assertEqual(item["interpretation"],"NO_EXACT_BOUNDARY_PAIR_SHARED_BY_ALL_ACTIVE_CONTEXTS")

    def test_occurrence_provenance_is_preserved(self):
        obs={"a":"甲山海风乙","b":"丙山海风丁","c":"甲山海风乙"}
        ctx={"a":"chat","b":"chat","c":"document"}
        result=audit_context_boundary_profiles(obs,ctx,min_length=3,max_length=3,
            min_occurrences=3,min_distinct_observations=2,
            min_left_context_diversity=2,min_right_context_diversity=2)
        item=next(x for x in result["candidate_profiles"] if x["surface"]=="山海风")
        self.assertEqual(sum(x["occurrence_count"] for x in item["context_profiles"]),3)
        self.assertEqual(sum(len(x["occurrences"]) for x in item["context_profiles"]),3)

    def test_pair_support_reports_partial_context_recurrence(self):
        obs={"c1":"甲山海风乙","c2":"丙山海风丁",
             "d1":"甲山海风乙","d2":"戊山海风己",
             "m1":"辛山海风壬","m2":"癸山海风子"}
        ctx={"c1":"chat","c2":"chat","d1":"document","d2":"document",
             "m1":"meeting","m2":"meeting"}
        result=audit_context_boundary_profiles(obs,ctx,min_length=3,max_length=3,
            min_occurrences=3,min_distinct_observations=2,
            min_left_context_diversity=2,min_right_context_diversity=2)
        item=next(x for x in result["candidate_profiles"] if x["surface"]=="山海风")
        pair=next(x for x in item["boundary_pair_context_support"]
                  if x["left"]=="甲" and x["right"]=="乙")
        self.assertEqual(pair["context_count"],2)
        self.assertEqual(pair["contexts"],[
            {"context":"chat","occurrence_count":1},
            {"context":"document","occurrence_count":1}])
        self.assertEqual(item["active_context_count"],3)

    def test_context_mapping_must_be_exact(self):
        with self.assertRaises(ValueError):
            audit_context_boundary_profiles({"a":"甲山海风乙"},{"a":"chat","b":"doc"})

    def test_overlapping_hypotheses_are_not_resolved(self):
        obs={"a":"甲山海风铃乙","b":"丙山海风景丁","c":"戊山海风吹己","d":"庚山海风来辛"}
        ctx={k:"chat" for k in obs}
        result=audit_context_boundary_profiles(obs,ctx,min_length=2,max_length=3,
            min_occurrences=3,min_distinct_observations=2,
            min_left_context_diversity=1,min_right_context_diversity=1)
        surfaces={x["surface"] for x in result["candidate_profiles"]}
        self.assertIn("山海",surfaces)
        self.assertIn("海风",surfaces)
        self.assertTrue(all(x["overlap_policy"]=="RETAIN_ALL_CANDIDATE_HYPOTHESES_NO_WINNER"
                            for x in result["candidate_profiles"]))


if __name__=="__main__": unittest.main()
