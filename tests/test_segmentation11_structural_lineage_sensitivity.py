import unittest

from experiments.segmentation11_structural_lineage_sensitivity import (
    audit_structural_lineage_sensitivity,
)


def triad(observation, timestamp, event_id="event-root", source="source-root",
          context="fixture", candidates=("A", "B", "C")):
    surfaces = {
        "A": "云舟海港", "B": "海港山川", "C": "山川湖泊",
        "G": "云天星海", "H": "星海月桥", "I": "月桥远山",
    }
    rows = []
    for index, candidate in enumerate(candidates):
        rows.append({
            "occurrence_id": f"{observation}-{candidate}",
            "candidate_id": candidate, "surface": surfaces[candidate],
            "start": (0, 2, 4)[index], "end": (4, 6, 8)[index],
            "observation_id": observation, "event_id": event_id,
            "source_node_id": source, "timestamp": timestamp, "context": context,
        })
    return rows


class StructuralLineageSensitivityTests(unittest.TestCase):
    def fixture(self):
        return (triad("s0", "2026-12-01T00:00:00Z")
                + triad("s1", "2026-12-02T00:00:00Z"))

    def test_all_predeclared_scenarios_and_invariants(self):
        result = audit_structural_lineage_sensitivity(self.fixture())
        self.assertEqual(result["scenario_count"], 9)
        self.assertTrue(result["all_invariants_pass"])

    def test_same_event_replay_does_not_inflate_root_evidence(self):
        result = audit_structural_lineage_sensitivity(self.fixture())
        self.assertEqual(result["contrasts"]["same_event_replay_root_delta"], 0)
        self.assertEqual(result["scenario_summaries"]["same_event_replay"]["snapshot_count"], 3)

    def test_independent_event_adds_one_root_not_a_new_structure_rule(self):
        result = audit_structural_lineage_sensitivity(self.fixture())
        self.assertEqual(result["contrasts"]["independent_event_root_delta"], 1)
        self.assertEqual(
            result["scenario_summaries"]["independent_event"]["candidate_overlap_edge_count"], 2)

    def test_source_identity_and_event_independence_are_separate_dimensions(self):
        result = audit_structural_lineage_sensitivity(self.fixture())
        invariants = result["invariants"]
        self.assertTrue(invariants["independent_event_from_same_source_increases_root_not_source_count"])
        self.assertTrue(invariants["same_event_second_source_marks_root_source_identity_ambiguous"])
        self.assertTrue(invariants["derived_event_does_not_create_new_root_or_source"])

    def test_context_change_does_not_create_root_evidence(self):
        result = audit_structural_lineage_sensitivity(self.fixture())
        self.assertEqual(result["contrasts"]["context_stratification_root_delta"], 0)

    def test_disjoint_candidate_motif_remains_unlinked_and_adds_one_root(self):
        result = audit_structural_lineage_sensitivity(self.fixture())
        self.assertTrue(result["invariants"]["unrelated_candidate_motif_is_retained_as_unlinked_seed"])
        self.assertTrue(result["invariants"]["unrelated_candidate_motif_adds_exactly_one_new_event_root"])
        self.assertEqual(
            result["scenario_summaries"]["unrelated_candidate_motif"]["motif_node_count"], 3)
        self.assertEqual(
            result["scenario_summaries"]["unrelated_candidate_motif"]["independent_root_event_count"], 2)

    def test_occurrence_ablation_does_not_invent_replacement(self):
        result = audit_structural_lineage_sensitivity(self.fixture())
        self.assertTrue(result["invariants"]["occurrence_ablation_does_not_invent_a_replacement_motif"])

    def test_requires_multiple_timestamps(self):
        with self.assertRaises(ValueError):
            audit_structural_lineage_sensitivity(triad("only", "2026-12-01T00:00:00Z"))


if __name__ == "__main__":
    unittest.main()
