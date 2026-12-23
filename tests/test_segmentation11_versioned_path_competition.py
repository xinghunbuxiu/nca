import unittest

from experiments.segmentation11_candidate_path_lattice import build_candidate_path_lattice
from experiments.segmentation11_hypothesis_identity import audit_hypothesis_identity
from experiments.segmentation11_hypothesis_version_binding import audit_hypothesis_version_bindings
from experiments.segmentation11_versioned_path_competition import audit_versioned_path_competition


def make_fixture(assignments, versions):
    """assignments: (occurrence, candidate, hypothesis, version, start, end)."""
    source = "abcdef"
    occurrences = [
        {"occurrence_id": oid, "candidate_id": cid, "observation_id": "obs",
         "source_text_snapshot": source, "start": start, "end": end,
         "surface": source[start:end]}
        for oid, cid, hid, vid, start, end in assignments
    ]
    links = [
        {"link_id": "L" + str(i), "candidate_id": cid,
         "occurrence_id": oid, "lifecycle_state": "ACCEPTED"}
        for i, (oid, cid, hid, vid, start, end) in enumerate(assignments, 1)
    ]
    lattice = build_candidate_path_lattice(occurrences, links, {"obs": source})
    associations = [
        {"association_id": "A" + str(i), "candidate_id": cid,
         "hypothesis_id": hid, "occurrence_ids": [oid]}
        for i, (oid, cid, hid, vid, start, end) in enumerate(assignments, 1)
    ]
    events = [
        {"event_id": "E" + str(i), "association_id": "A" + str(i),
         "from_state": "PROPOSED", "to_state": "ACCEPTED",
         "expected_revision": 0, "reviewer_id": "reviewer",
         "occurred_at": "2026-12-23T10:00:" + str(i).zfill(2) + "Z",
         "rationale": "controlled fixture", "evidence_refs": ["R" + str(i)]}
        for i in range(1, len(assignments) + 1)
    ]
    identity = audit_hypothesis_identity(occurrences, associations, events)
    lineage = {"schema": "NCA-SEG11-HYPOTHESIS-LINEAGE-01",
               "versions": versions, "transitions": []}
    bindings = [
        {"binding_id": "B" + str(i), "association_id": "A" + str(i),
         "hypothesis_version_id": vid}
        for i, (_, _, _, vid, _, _) in enumerate(assignments, 1)
    ]
    binding_audit = audit_hypothesis_version_bindings(identity, lineage, bindings)
    return lattice, identity, lineage, binding_audit


def version(vid, hid, active):
    return {"hypothesis_version_id": vid, "hypothesis_id": hid,
            "active_leaf": active}


class VersionedPathCompetitionTests(unittest.TestCase):
    def test_revision_versions_of_same_logical_hypothesis_do_not_compete(self):
        fixture = make_fixture([
            ("o1", "C1", "H1", "H1-v1", 0, 3),
            ("o2", "C2", "H1", "H1-v2", 2, 5),
        ], [version("H1-v1", "H1", False), version("H1-v2", "H1", True)])
        result = audit_versioned_path_competition(*fixture)
        self.assertEqual(result["totals"]["historical_accepted_association_count"], 1)
        self.assertEqual(result["totals"]["current_accepted_association_count"], 1)
        self.assertEqual(result["current_projection"]["totals"]["competition_edge_count"], 0)
        self.assertEqual(result["historical_assignments"][0]["hypothesis_version_id"], "H1-v1")

    def test_split_targets_do_not_inherit_parent_occurrence_assignments(self):
        fixture = make_fixture([
            ("o1", "C1", "PARENT", "P-v1", 0, 3),
        ], [version("P-v1", "PARENT", False),
            version("LEFT-v1", "LEFT", True), version("RIGHT-v1", "RIGHT", True)])
        result = audit_versioned_path_competition(*fixture)
        self.assertEqual(result["current_projection"]["observations"][0]["accepted_hypothesis_ids"], [])
        self.assertEqual(result["totals"]["historical_accepted_association_count"], 1)
        self.assertEqual(result["totals"]["lineage_assignment_inheritance_count"], 0)

    def test_merge_target_does_not_inherit_either_parent_assignment(self):
        fixture = make_fixture([
            ("o1", "C1", "P1", "P1-v1", 0, 2),
            ("o2", "C2", "P2", "P2-v1", 2, 4),
        ], [version("P1-v1", "P1", False), version("P2-v1", "P2", False),
            version("M-v1", "MERGED", True)])
        result = audit_versioned_path_competition(*fixture)
        self.assertEqual(result["current_projection"]["observations"][0]["accepted_hypothesis_ids"], [])
        self.assertEqual(result["totals"]["historical_accepted_association_count"], 2)

    def test_current_leaf_versions_compete_and_emit_version_ids(self):
        fixture = make_fixture([
            ("o1", "C1", "H1", "H1-v1", 0, 3),
            ("o2", "C2", "H2", "H2-v1", 2, 5),
        ], [version("H1-v1", "H1", True), version("H2-v1", "H2", True)])
        result = audit_versioned_path_competition(*fixture)
        edge = result["current_projection"]["observations"][0]["competition_edges"][0]
        self.assertEqual(edge["left_hypothesis_version_ids"], ["H1-v1"])
        self.assertEqual(edge["right_hypothesis_version_ids"], ["H2-v1"])
        self.assertEqual(edge["joint_complete_path_count"], 0)

    def test_forged_binding_projection_is_rejected(self):
        fixture = list(make_fixture([
            ("o1", "C1", "H1", "H1-v1", 0, 3),
        ], [version("H1-v1", "H1", True)]))
        fixture[3]["version_occurrence_projection"] = {"H1-v1": ["forged"]}
        with self.assertRaisesRegex(ValueError, "does not match its explicit rows"):
            audit_versioned_path_competition(*fixture)


if __name__ == "__main__":
    unittest.main()
