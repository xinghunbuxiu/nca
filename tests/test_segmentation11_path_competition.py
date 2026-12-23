import unittest

from experiments.segmentation11_candidate_path_lattice import build_candidate_path_lattice
from experiments.segmentation11_hypothesis_identity import audit_hypothesis_identity
from experiments.segmentation11_path_competition import audit_path_competition


class PathCompetitionTests(unittest.TestCase):
    def _fixture(self, spans):
        source = "abcdef"
        rows = [
            {"occurrence_id": oid, "candidate_id": cid, "observation_id": "obs",
             "source_text_snapshot": source, "start": start, "end": end,
             "surface": source[start:end]}
            for oid, cid, hid, start, end in spans
        ]
        links = [
            {"link_id": "L" + str(i), "candidate_id": cid, "occurrence_id": oid,
             "lifecycle_state": "ACCEPTED"}
            for i, (oid, cid, hid, start, end) in enumerate(spans, 1)
        ]
        lattice = build_candidate_path_lattice(rows, links, {"obs": source})
        associations = [
            {"association_id": "A" + str(i), "candidate_id": cid,
             "hypothesis_id": hid, "occurrence_ids": [oid]}
            for i, (oid, cid, hid, start, end) in enumerate(spans, 1)
        ]
        events = [
            {"event_id": "E" + str(i), "association_id": "A" + str(i),
             "from_state": "PROPOSED", "to_state": "ACCEPTED",
             "expected_revision": 0, "reviewer_id": "reviewer",
             "occurred_at": "2026-12-23T10:00:0" + str(i) + "Z",
             "rationale": "explicit controlled fixture", "evidence_refs": ["review-" + str(i)]}
            for i in range(1, len(spans) + 1)
        ]
        identity = audit_hypothesis_identity(rows, associations, events)
        return lattice, identity

    def test_overlapping_hypotheses_are_mutually_exclusive_on_paths(self):
        lattice, identity = self._fixture([
            ("o1", "C1", "H1", 0, 3),
            ("o2", "C2", "H2", 2, 5),
        ])
        result = audit_path_competition(lattice, identity)
        row = result["observations"][0]
        self.assertEqual(row["competition_edges"][0]["joint_complete_path_count"], 0)
        self.assertEqual(row["competition_edges"][0]["left_arc_complete_path_count"], 1)
        self.assertEqual(row["competition_edges"][0]["right_arc_complete_path_count"], 1)
        self.assertEqual(row["complete_accepted_coverage_path_count"], 3)
        self.assertIn("MUTUALLY_EXCLUSIVE_OVERLAPPING_SPANS", row["hypothesis_relations"][0]["relation_types"])

    def test_unassigned_accepted_arc_still_contributes_to_path_space(self):
        lattice, identity = self._fixture([("o1", "C1", "H1", 0, 3)])
        source = "abcdef"
        extra = {"arc_id": "o2", "occurrence_id": "o2", "candidate_id": "C2",
                 "start": 3, "end": 5, "surface": "de", "lifecycle_states": ["ACCEPTED"],
                 "support_link_ids": ["L2"], "support_link_revisions": {"L2": 0},
                 "eligible_in_proposed_or_accepted_lattice": True,
                 "eligible_in_accepted_only_lattice": True, "source_text_snapshot": source,
                 "source_text_digest": None, "event_id": "E2", "source_node_id": "S2",
                 "coordinate_system": "UNICODE_CODEPOINT_ZERO_BASED_HALF_OPEN"}
        lattice["lattices"][0]["candidate_arcs"].append(extra)
        result = audit_path_competition(lattice, identity)
        # Unknown-only, H1, unassigned arc, and H1 followed by unassigned arc
        # are not all possible: H1 overlaps the extra arc only if spans do.
        # Here [0,3) and [3,5) are adjacent and can coexist.
        self.assertEqual(result["observations"][0]["complete_accepted_coverage_path_count"], 4)
        self.assertIn("COEXISTENCE_POSSIBLE_FOR_DISJOINT_SPANS", result["observations"][0]["hypothesis_relations"][0]["relation_types"])
        self.assertEqual(result["totals"]["competition_edge_count"], 0)

    def test_non_overlapping_hypotheses_can_coexist_on_a_complete_path(self):
        lattice, identity = self._fixture([
            ("o1", "C1", "H1", 0, 2),
            ("o2", "C2", "H2", 2, 4),
        ])
        result = audit_path_competition(lattice, identity)
        self.assertEqual(result["observations"][0]["competition_edges"], [])
        self.assertEqual(result["observations"][0]["complete_accepted_coverage_path_count"], 4)

    def test_proposed_only_assignment_is_not_in_accepted_path_competition(self):
        lattice, identity = self._fixture([
            ("o1", "C1", "H1", 0, 3),
            ("o2", "C2", "H2", 2, 5),
        ])
        # Keep the hypothesis identity accepted but remove ACCEPTED eligibility from one arc.
        lattice["lattices"][0]["candidate_arcs"][1]["lifecycle_states"] = ["PROPOSED"]
        result = audit_path_competition(lattice, identity)
        self.assertEqual(result["observations"][0]["competition_edges"], [])

    def test_one_occurrence_shared_by_two_hypotheses_is_not_a_path_conflict(self):
        source = "abcdef"
        rows = [{"occurrence_id": "o1", "candidate_id": "C1", "observation_id": "obs",
                 "source_text_snapshot": source, "start": 0, "end": 3, "surface": "abc"}]
        links = [{"link_id": "L1", "candidate_id": "C1", "occurrence_id": "o1", "lifecycle_state": "ACCEPTED"}]
        lattice = build_candidate_path_lattice(rows, links, {"obs": source})
        associations = [
            {"association_id": "A1", "candidate_id": "C1", "hypothesis_id": "H1", "occurrence_ids": ["o1"]},
            {"association_id": "A2", "candidate_id": "C1", "hypothesis_id": "H2", "occurrence_ids": ["o1"]},
        ]
        events = [
            {"event_id": "E1", "association_id": "A1", "from_state": "PROPOSED", "to_state": "ACCEPTED",
             "expected_revision": 0, "reviewer_id": "reviewer", "occurred_at": "2026-12-23T10:00:01Z",
             "rationale": "fixture", "evidence_refs": ["r1"]},
            {"event_id": "E2", "association_id": "A2", "from_state": "PROPOSED", "to_state": "ACCEPTED",
             "expected_revision": 0, "reviewer_id": "reviewer", "occurred_at": "2026-12-23T10:00:02Z",
             "rationale": "fixture", "evidence_refs": ["r2"]},
        ]
        identity = audit_hypothesis_identity(rows, associations, events)
        result = audit_path_competition(lattice, identity)
        self.assertEqual(result["totals"]["competition_edge_count"], 0)

    def test_mutated_candidate_arc_surface_is_rejected(self):
        lattice, identity = self._fixture([("o1", "C1", "H1", 0, 3)])
        lattice["lattices"][0]["candidate_arcs"][0]["surface"] = "zzz"
        with self.assertRaisesRegex(ValueError, "does not match exact source"):
            audit_path_competition(lattice, identity)

    def test_distinct_observations_are_not_cross_compared(self):
        source = "abcdef"
        rows = [
            {"occurrence_id": "o1", "candidate_id": "C1", "observation_id": "obs1",
             "source_text_snapshot": source, "start": 0, "end": 3, "surface": "abc"},
            {"occurrence_id": "o2", "candidate_id": "C2", "observation_id": "obs2",
             "source_text_snapshot": source, "start": 0, "end": 3, "surface": "abc"},
        ]
        links = [
            {"link_id": "L1", "candidate_id": "C1", "occurrence_id": "o1", "lifecycle_state": "ACCEPTED"},
            {"link_id": "L2", "candidate_id": "C2", "occurrence_id": "o2", "lifecycle_state": "ACCEPTED"},
        ]
        lattice = build_candidate_path_lattice(rows, links, {"obs1": source, "obs2": source})
        associations = [
            {"association_id": "A1", "candidate_id": "C1", "hypothesis_id": "H1", "occurrence_ids": ["o1"]},
            {"association_id": "A2", "candidate_id": "C2", "hypothesis_id": "H2", "occurrence_ids": ["o2"]},
        ]
        events = [
            {"event_id": "E1", "association_id": "A1", "from_state": "PROPOSED", "to_state": "ACCEPTED",
             "expected_revision": 0, "reviewer_id": "reviewer", "occurred_at": "2026-12-23T10:00:01Z",
             "rationale": "fixture", "evidence_refs": ["r1"]},
            {"event_id": "E2", "association_id": "A2", "from_state": "PROPOSED", "to_state": "ACCEPTED",
             "expected_revision": 0, "reviewer_id": "reviewer", "occurred_at": "2026-12-23T10:00:02Z",
             "rationale": "fixture", "evidence_refs": ["r2"]},
        ]
        identity = audit_hypothesis_identity(rows, associations, events)
        result = audit_path_competition(lattice, identity)
        self.assertEqual(len(result["observations"]), 2)
        self.assertEqual(result["totals"]["competition_edge_count"], 0)


if __name__ == "__main__":
    unittest.main()
