import unittest

from experiments.segmentation11_candidate_path_lattice import build_candidate_path_lattice
from experiments.segmentation11_hypothesis_identity import audit_hypothesis_identity
from experiments.segmentation11_candidate_support_link_lifecycle import audit_candidate_support_link_lifecycle
from experiments.segmentation11_versioned_path_competition import audit_versioned_path_competition


def make_fixture(assignments, versions, transitions=()):
    source = "abcdef"
    occurrences = [
        {"occurrence_id": oid, "candidate_id": cid, "observation_id": "obs",
         "source_text_snapshot": source, "start": start, "end": end,
         "surface": source[start:end]}
        for oid, cid, hid, vid, start, end in assignments
    ]
    links = [
        {"link_id": "L" + str(i), "candidate_id": cid, "occurrence_id": oid,
         "relation_type": "HYPOTHESIS_SUPPORT"}
        for i, (oid, cid, hid, vid, start, end) in enumerate(assignments, 1)
    ]
    support_events = [
        {"lifecycle_event_id": "SE" + str(i), "decision_id": "SD" + str(i),
         "link_id": "L" + str(i), "from_state": "PROPOSED", "to_state": "ACCEPTED",
         "expected_revision": 0, "reviewer_id": "support-reviewer",
         "occurred_at": "2026-12-23T09:59:" + str(i).zfill(2) + "Z",
         "rationale": "controlled support fixture", "evidence_refs": ["SR" + str(i)]}
        for i in range(1, len(assignments) + 1)
    ]
    support_audit = audit_candidate_support_link_lifecycle(occurrences, links, support_events)
    lattice = build_candidate_path_lattice(occurrences, support_audit["links"], {"obs": source})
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
    bindings = [
        {"binding_id": "B" + str(i), "association_id": "A" + str(i),
         "hypothesis_version_id": vid}
        for i, (_, _, _, vid, _, _) in enumerate(assignments, 1)
    ]
    return (lattice, identity, versions, list(transitions), bindings, support_audit)


def version(vid, hid, number=1, created="2026-12-23T09:00:00Z"):
    return {"hypothesis_version_id": vid, "hypothesis_id": hid,
            "version": number, "created_at": created}


class VersionedPathCompetitionTests(unittest.TestCase):
    def test_revision_versions_of_same_logical_hypothesis_do_not_compete(self):
        versions = [version("H1-v1", "H1", 1, "2026-12-23T09:00:00Z"),
                    version("H1-v2", "H1", 2, "2026-12-23T10:00:00Z")]
        transitions = [{"transition_id": "REV1", "kind": "REVISION",
                        "from_version_ids": ["H1-v1"], "to_version_ids": ["H1-v2"],
                        "timestamp": "2026-12-23T09:30:00Z"}]
        fixture = make_fixture([
            ("o1", "C1", "H1", "H1-v1", 0, 3),
            ("o2", "C2", "H1", "H1-v2", 2, 5),
        ], versions, transitions)
        result = audit_versioned_path_competition(*fixture)
        self.assertEqual(result["totals"]["historical_accepted_association_count"], 1)
        self.assertEqual(result["totals"]["current_accepted_association_count"], 1)
        self.assertEqual(result["current_projection"]["totals"]["competition_edge_count"], 0)

    def test_split_targets_do_not_inherit_parent_occurrence_assignments(self):
        versions = [version("P-v1", "PARENT", 1, "2026-12-23T09:00:00Z"),
                    version("L-v1", "LEFT", 1, "2026-12-23T10:00:00Z"),
                    version("R-v1", "RIGHT", 1, "2026-12-23T10:00:00Z")]
        transitions = [{"transition_id": "SPLIT1", "kind": "SPLIT",
                        "from_version_ids": ["P-v1"], "to_version_ids": ["L-v1", "R-v1"],
                        "timestamp": "2026-12-23T09:30:00Z"}]
        fixture = make_fixture([("o1", "C1", "PARENT", "P-v1", 0, 3)], versions, transitions)
        result = audit_versioned_path_competition(*fixture)
        self.assertEqual(result["current_projection"]["observations"][0]["accepted_hypothesis_ids"], [])
        self.assertEqual(result["totals"]["historical_accepted_association_count"], 1)

    def test_merge_target_does_not_inherit_either_parent_assignment(self):
        versions = [version("P1-v1", "P1", 1, "2026-12-23T09:00:00Z"),
                    version("P2-v1", "P2", 1, "2026-12-23T09:00:00Z"),
                    version("M-v1", "MERGED", 1, "2026-12-23T10:00:00Z")]
        transitions = [{"transition_id": "MERGE1", "kind": "MERGE",
                        "from_version_ids": ["P1-v1", "P2-v1"], "to_version_ids": ["M-v1"],
                        "timestamp": "2026-12-23T09:30:00Z"}]
        fixture = make_fixture([
            ("o1", "C1", "P1", "P1-v1", 0, 2),
            ("o2", "C2", "P2", "P2-v1", 2, 4),
        ], versions, transitions)
        result = audit_versioned_path_competition(*fixture)
        self.assertEqual(result["current_projection"]["observations"][0]["accepted_hypothesis_ids"], [])
        self.assertEqual(result["totals"]["historical_accepted_association_count"], 2)

    def test_current_leaf_versions_compete_and_emit_version_ids(self):
        versions = [version("H1-v1", "H1"), version("H2-v1", "H2")]
        fixture = make_fixture([
            ("o1", "C1", "H1", "H1-v1", 0, 3),
            ("o2", "C2", "H2", "H2-v1", 2, 5),
        ], versions)
        result = audit_versioned_path_competition(*fixture)
        edge = result["current_projection"]["observations"][0]["competition_edges"][0]
        self.assertEqual(edge["left_hypothesis_version_ids"], ["H1-v1"])
        self.assertEqual(edge["right_hypothesis_version_ids"], ["H2-v1"])
        self.assertEqual(edge["joint_complete_path_count"], 0)

    def test_forged_active_leaf_field_is_not_accepted_as_input(self):
        versions = [version("H1-v1", "H1")]
        fixture = list(make_fixture([("o1", "C1", "H1", "H1-v1", 0, 3)], versions))
        fixture[2][0]["active_leaf"] = False
        result = audit_versioned_path_competition(*fixture)
        self.assertEqual(result["current_hypothesis_versions"], ["H1-v1"])

    def test_retracted_assignment_is_excluded_but_preserved_in_history(self):
        fixture = list(make_fixture(
            [("o1", "C1", "H1", "H1-v1", 0, 3)],
            [version("H1-v1", "H1")]))
        identity = fixture[1]
        association = identity["associations"][0]
        association["lifecycle_history"].append({
            "event_id": "E2", "association_id": "A1",
            "from_state": "ACCEPTED", "to_state": "RETRACTED",
            "expected_revision": 1, "reviewer_id": "reviewer-2",
            "occurred_at": "2026-12-23T10:01:00+00:00",
            "rationale": "explicit withdrawal", "evidence_refs": ["R2"]})
        association["lifecycle_state"] = "RETRACTED"
        association["revision"] = 2
        identity["semantic_hypothesis_projection"] = {}
        result = audit_versioned_path_competition(*fixture)
        self.assertEqual(result["totals"]["current_accepted_association_count"], 0)
        self.assertEqual(result["current_projection"]["observations"][0]["accepted_hypothesis_ids"], [])
        archived = result["historical_assignments"][0]
        self.assertEqual(archived["lifecycle_state"], "RETRACTED")
        self.assertEqual(len(archived["lifecycle_history"]), 2)

    def test_forged_effective_state_without_matching_history_is_rejected(self):
        fixture = list(make_fixture(
            [("o1", "C1", "H1", "H1-v1", 0, 3)],
            [version("H1-v1", "H1")]))
        fixture[1]["associations"][0]["lifecycle_state"] = "RETRACTED"
        with self.assertRaisesRegex(ValueError, "effective lifecycle state"):
            audit_versioned_path_competition(*fixture)


    def test_retracted_support_link_removes_arc_even_when_identity_remains_accepted(self):
        fixture = list(make_fixture(
            [("o1", "C1", "H1", "H1-v1", 0, 3)],
            [version("H1-v1", "H1")]))
        support = fixture[5]
        link = support["links"][0]
        event = {
            "lifecycle_event_id": "SE2", "decision_id": "SD2", "link_id": link["link_id"],
            "from_state": "ACCEPTED", "to_state": "RETRACTED", "expected_revision": 1,
            "reviewer_id": "support-reviewer-2", "occurred_at": "2026-12-23T10:02:00Z",
            "rationale": "withdraw support", "evidence_refs": ["SR2"]}
        link["lifecycle_history"].append(event)
        link["lifecycle_state"] = "RETRACTED"
        link["revision"] = 2
        result = audit_versioned_path_competition(*fixture)
        self.assertEqual(result["totals"]["current_accepted_association_count"], 1)
        self.assertEqual(result["totals"]["active_support_link_count"], 0)
        self.assertEqual(result["current_projection"]["observations"][0]["accepted_hypothesis_ids"], [])
        self.assertEqual(result["current_projection"]["totals"]["competition_edge_count"], 0)


    def test_support_and_path_occurrence_snapshots_must_match_exactly(self):
        fixture = list(make_fixture(
            [("o1", "C1", "H1", "H1-v1", 0, 3)],
            [version("H1-v1", "H1")]))
        fixture[5]["occurrences"][0]["candidate_id"] = "FORGED-CANDIDATE"
        with self.assertRaisesRegex(ValueError, "full occurrence provenance snapshot"):
            audit_versioned_path_competition(*fixture)

    def test_support_and_path_full_occurrence_provenance_must_match(self):
        for field, forged in (("start", 1), ("surface", "forged"),
                              ("source_text_snapshot", "forged-source"),
                              ("event_id", "forged-event"),
                              ("source_node_id", "forged-source-node")):
            with self.subTest(field=field):
                fixture = list(make_fixture(
                    [("o1", "C1", "H1", "H1-v1", 0, 3)],
                    [version("H1-v1", "H1")]))
                fixture[5]["occurrences"][0][field] = forged
                with self.assertRaisesRegex(ValueError, "full occurrence provenance snapshot"):
                    audit_versioned_path_competition(*fixture)

    def test_support_lifecycle_history_is_required(self):
        fixture = list(make_fixture(
            [("o1", "C1", "H1", "H1-v1", 0, 3)],
            [version("H1-v1", "H1")]))
        fixture[5]["links"][0].pop("lifecycle_history")
        with self.assertRaisesRegex(ValueError, "support link lifecycle history"):
            audit_versioned_path_competition(*fixture)

    def test_timestamp_and_context_provenance_are_compared(self):
        fixture = list(make_fixture(
            [("o1", "C1", "H1", "H1-v1", 0, 3)],
            [version("H1-v1", "H1")]))
        arc = fixture[0]["lattices"][0]["candidate_arcs"][0]
        occurrence = fixture[5]["occurrences"][0]
        arc["timestamp"] = occurrence["timestamp"] = "2026-12-23T08:00:00Z"
        arc["context"] = occurrence["context"] = {"thread": "ctx-1", "turn": 4}
        self.assertTrue(all(audit_versioned_path_competition(*fixture)["invariants"].values()))
        for field, forged in (("timestamp", "2026-12-23T09:00:00Z"),
                              ("context", {"thread": "ctx-2", "turn": 4})):
            with self.subTest(field=field):
                changed = list(fixture)
                changed[5] = dict(fixture[5])
                changed[5]["occurrences"] = [dict(occurrence, **{field: forged})]
                with self.assertRaisesRegex(ValueError, "full occurrence provenance snapshot"):
                    audit_versioned_path_competition(*changed)

    def test_missing_version_binding_fails_closed(self):
        fixture = list(make_fixture([("o1", "C1", "H1", "H1-v1", 0, 3)],
                                    [version("H1-v1", "H1")]))
        fixture[4] = []
        with self.assertRaisesRegex(ValueError, "require explicit version binding"):
            audit_versioned_path_competition(*fixture)


    def test_mixed_bound_and_unbound_historical_assignments_sort_safely(self):
        fixture = list(make_fixture(
            [
                ("o1", "C1", "H1", "H1-v1", 0, 2),
                ("o2", "C2", "H2", "H2-v1", 2, 4),
            ],
            [version("H1-v1", "H1"), version("H2-v1", "H2")],
        ))
        identity = fixture[1]
        bound, unbound = identity["associations"]
        bound["lifecycle_history"].append({
            "event_id": "E3", "association_id": "A1",
            "from_state": "ACCEPTED", "to_state": "RETRACTED",
            "expected_revision": 1, "reviewer_id": "reviewer-2",
            "occurred_at": "2026-12-23T10:01:00+00:00",
            "rationale": "explicit withdrawal", "evidence_refs": ["R3"],
        })
        bound["lifecycle_state"] = "RETRACTED"
        bound["revision"] = 2
        unbound["lifecycle_history"] = []
        unbound["lifecycle_state"] = "PROPOSED"
        unbound["revision"] = 0
        identity["semantic_hypothesis_projection"] = {}
        fixture[4] = fixture[4][:1]
        result = audit_versioned_path_competition(*fixture)
        self.assertEqual(result["totals"]["historical_accepted_association_count"], 2)
        self.assertEqual(
            [row["hypothesis_version_id"] for row in result["historical_assignments"]],
            [None, "H1-v1"],
        )


if __name__ == "__main__":
    unittest.main()
