import unittest
from nca.sensory_associative_recall import AssociativeRecallCandidate, SensoryAssociativeRecall
from nca.sensory_recall_competition import (CandidateRelation, CandidateRelationType,
    RecallCompetitionStatus, analyze_recall_competition)

def recall(*rows):
    return SensoryAssociativeRecall(10, ("current",), ("linked",),
        tuple(AssociativeRecallCandidate(e, s, .8, (), ("linked",), (f"frame-{e}",))
              for e, s in rows))

class RecallCompetition92Tests(unittest.TestCase):
    def test_clear_advantage_keeps_runner_up(self):
        r = analyze_recall_competition(recall(("a", .9), ("b", .4)))
        self.assertEqual(r.status, RecallCompetitionStatus.DOMINANT)
        self.assertEqual([x.event_id for x in r.candidates], ["a", "b"])
        self.assertEqual(r.candidates[1].relative_score, .4/.9)
    def test_close_scores_remain_ambiguous(self):
        r = analyze_recall_competition(recall(("a", .81), ("b", .78)))
        self.assertEqual(r.status, RecallCompetitionStatus.AMBIGUOUS)
        self.assertEqual(len(r.candidates), 2)
    def test_explicit_support_marks_coactivation(self):
        rel = CandidateRelation("a", "b", CandidateRelationType.SUPPORTS, ("e1",))
        r = analyze_recall_competition(recall(("a", .81), ("b", .78)), (rel,))
        self.assertEqual(r.status, RecallCompetitionStatus.CO_ACTIVATED)
        self.assertEqual(r.support_relations, (rel,))
    def test_explicit_conflict_preserves_both_candidates(self):
        rel = CandidateRelation("a", "b", CandidateRelationType.CONFLICTS, ("e1",))
        r = analyze_recall_competition(recall(("a", .81), ("b", .78)), (rel,))
        self.assertEqual(r.status, RecallCompetitionStatus.AMBIGUOUS)
        self.assertEqual(r.conflict_relations, (rel,))
        self.assertEqual({x.event_id for x in r.candidates}, {"a", "b"})
    def test_equal_scores_do_not_force_choice(self):
        r = analyze_recall_competition(recall(("a", .7), ("b", .7)))
        self.assertEqual(r.status, RecallCompetitionStatus.AMBIGUOUS)
        self.assertEqual(len(r.candidates), 2)
    def test_empty_candidates_are_unresolved(self):
        r = analyze_recall_competition(recall())
        self.assertEqual(r.status, RecallCompetitionStatus.UNRESOLVED)
        self.assertIsNone(r.top_score_gap)
    def test_unstated_relations_remain_unresolved(self):
        r = analyze_recall_competition(recall(("a", .8), ("b", .79), ("c", .78)))
        self.assertEqual(r.unresolved_relation_pairs, (("a", "b"), ("a", "c"), ("b", "c")))
    def test_relation_requires_candidate_and_evidence(self):
        with self.assertRaises(ValueError):
            analyze_recall_competition(recall(("a", .8)),
                (CandidateRelation("a", "missing", CandidateRelationType.CONFLICTS, ("e",)),))
        with self.assertRaises(ValueError):
            analyze_recall_competition(recall(("a", .8), ("b", .7)),
                (CandidateRelation("a", "b", CandidateRelationType.CONFLICTS, ()),))
    def test_invalid_threshold_and_duplicate_candidates_rejected(self):
        with self.assertRaises(ValueError):
            analyze_recall_competition(recall(("a", .8)), dominance_margin=1.1)
        duplicate = SensoryAssociativeRecall(1, (), (), (
            AssociativeRecallCandidate("a", .5, .5, (), (), ()),
            AssociativeRecallCandidate("a", .4, .5, (), (), ())))
        with self.assertRaises(ValueError):
            analyze_recall_competition(duplicate)

if __name__ == "__main__":
    unittest.main()
