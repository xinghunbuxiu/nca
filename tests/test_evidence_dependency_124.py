import unittest
from experiments.evidence_dependency_124 import EvidenceRecord, assess_evidence_dependencies

def ev(identifier, **overrides):
    values = dict(evidence_id=identifier, outcome="supports", source_id=f"source-{identifier}",
        event_id=f"event-{identifier}", environment_id=f"place-{identifier}")
    values.update(overrides)
    return EvidenceRecord(**values)

class EvidenceDependency124Tests(unittest.TestCase):
    def test_distinct_metadata_without_independence_declaration_remains_unknown(self):
        report = assess_evidence_dependencies((ev("a"), ev("b")))
        self.assertEqual(report.assessments[0].relation, "unknown_dependency")

    def test_same_source_is_dependent_even_with_different_event(self):
        row = assess_evidence_dependencies((ev("a", source_id="shared"), ev("b", source_id="shared"))).assessments[0]
        self.assertEqual(row.relation, "dependent")
        self.assertIn("same_source", row.dependency_reasons)

    def test_same_event_is_dependent_even_with_different_sources(self):
        row = assess_evidence_dependencies((ev("a", event_id="same"), ev("b", event_id="same"))).assessments[0]
        self.assertIn("same_event", row.dependency_reasons)

    def test_same_environment_is_flagged_as_possible_shared_context(self):
        row = assess_evidence_dependencies((ev("a", environment_id="lab"), ev("b", environment_id="lab"))).assessments[0]
        self.assertIn("same_environment", row.dependency_reasons)

    def test_shared_cause_links_distinct_events_and_sources(self):
        row = assess_evidence_dependencies((ev("a", shared_cause_ids=("storm",)), ev("b", shared_cause_ids=("storm",)))).assessments[0]
        self.assertIn("shared_cause", row.dependency_reasons)

    def test_direct_dependency_is_preserved(self):
        row = assess_evidence_dependencies((ev("a", depends_on_ids=("b",)), ev("b"))).assessments[0]
        self.assertEqual(row.relation, "dependent")
        self.assertIn("declared_dependency", row.dependency_reasons)

    def test_mutual_explicit_independence_is_pairwise_only(self):
        row = assess_evidence_dependencies((ev("a", independent_of_ids=("b",)), ev("b", independent_of_ids=("a",)))).assessments[0]
        self.assertEqual(row.relation, "explicitly_independent")

    def test_one_sided_independence_declaration_is_not_enough(self):
        row = assess_evidence_dependencies((ev("a", independent_of_ids=("b",)), ev("b"))).assessments[0]
        self.assertEqual(row.relation, "unknown_dependency")

    def test_dependency_overrides_conflicting_independence_declaration(self):
        row = assess_evidence_dependencies((ev("a", source_id="same", independent_of_ids=("b",)), ev("b", source_id="same", independent_of_ids=("a",)))).assessments[0]
        self.assertEqual(row.relation, "dependent")

    def test_outcome_agreement_is_separate_from_dependency(self):
        rows = (ev("a", outcome="supports"), ev("b", outcome="refutes"))
        row = assess_evidence_dependencies(rows).assessments[0]
        self.assertFalse(row.outcomes_match)
        self.assertEqual(row.relation, "unknown_dependency")

    def test_all_pairs_and_counts_are_reported_without_majority_vote(self):
        report = assess_evidence_dependencies((ev("a"), ev("b"), ev("c")))
        self.assertEqual(len(report.assessments), 3)
        self.assertEqual(report.unknown_dependency_pair_count, 3)
        self.assertEqual(report.dependent_pair_count, 0)

    def test_invalid_references_duplicates_and_empty_input_rejected(self):
        with self.assertRaises(ValueError): assess_evidence_dependencies(())
        with self.assertRaises(ValueError): assess_evidence_dependencies((ev("a"), ev("a")))
        with self.assertRaises(ValueError): assess_evidence_dependencies((ev("a", depends_on_ids=("missing",)),))

if __name__ == "__main__":
    unittest.main()
