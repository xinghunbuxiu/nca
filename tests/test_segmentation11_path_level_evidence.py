import unittest

from experiments.segmentation11_candidate_path_lattice import build_candidate_path_lattice
from experiments.segmentation11_path_evidence_projection import build_path_evidence_projection
from experiments.segmentation11_path_level_evidence import build_path_level_evidence
from experiments.segmentation11_hypothesis_identity import audit_hypothesis_identity


def occ(oid, cid, event, source, start, end):
    return {"occurrence_id": oid, "candidate_id": cid, "observation_id": "o1",
            "event_id": event, "source_node_id": source,
            "source_text_snapshot": "abcd", "start": start, "end": end,
            "surface": "abcd"[start:end]}


def build(rows, states=None, cap=1000, source="abcd"):
    states = states or {}
    links = [{"link_id": "L-" + row["occurrence_id"],
              "candidate_id": row["candidate_id"],
              "occurrence_id": row["occurrence_id"],
              "lifecycle_state": states.get(row["occurrence_id"], "PROPOSED"),
              "revision": 0} for row in rows]
    lattice = build_candidate_path_lattice(rows, links, {"o1": source})
    evidence = build_path_evidence_projection(lattice, rows)
    return build_path_level_evidence(lattice, evidence, cap)


def valid_two_version_lineage(identity):
    from experiments.segmentation11_hypothesis_lineage import audit_hypothesis_lineage
    return audit_hypothesis_lineage([
        {"hypothesis_version_id":"hyp-A-v1","hypothesis_id":"hyp-A","version":1,
         "created_at":"2026-12-23T09:00:00Z"},
        {"hypothesis_version_id":"hyp-A-v2","hypothesis_id":"hyp-A","version":2,
         "created_at":"2026-12-23T09:30:00Z"}],
        [{"transition_id":"T1","kind":"REVISION","from_version_ids":["hyp-A-v1"],
          "to_version_ids":["hyp-A-v2"],"timestamp":"2026-12-23T09:15:00Z",
          "rationale":"controlled test revision"}], identity_audit=identity)


class PathLevelEvidenceTests(unittest.TestCase):
    def test_distinct_occurrence_lineages_remain_distinct_signatures(self):
        rows = [
            occ("a1", "A", "E1", "S1", 0, 2),
            occ("a2", "A", "E1", "S1", 0, 2),
            occ("b", "B", "E2", "S2", 2, 4),
        ]
        result = build(rows)
        mode = result["observations"]["o1"]["proposed_or_accepted_candidate_only"]
        self.assertEqual(mode["status"], "EXACT")
        self.assertEqual(mode["complete_path_count"], 2)
        self.assertEqual(mode["unique_evidence_signature_count"], 2)
        self.assertEqual({tuple(x["independent_root_event_ids"]) for x in mode["signatures"]}, {("E1", "E2")})
        self.assertEqual({tuple(x["supporting_occurrence_ids"]) for x in mode["signatures"]}, {("a1", "b"), ("a2", "b")})
        self.assertEqual(sum(x["path_count"] for x in mode["signatures"]), 2)

    def test_competing_evidence_signatures_remain_separate(self):
        rows = [
            occ("left-a", "A", "E1", "S1", 0, 2),
            occ("left-b", "B", "E2", "S2", 0, 2),
            occ("right", "C", "E3", "S3", 2, 4),
        ]
        result = build(rows)
        mode = result["observations"]["o1"]["proposed_or_accepted_candidate_only"]
        self.assertEqual(mode["complete_path_count"], 2)
        self.assertEqual(mode["unique_evidence_signature_count"], 2)
        self.assertEqual(
            {tuple(x["independent_root_event_ids"]) for x in mode["signatures"]},
            {("E1", "E3"), ("E2", "E3")},
        )

    def test_unresolved_coverage_edges_add_no_evidence(self):
        result = build([], cap=100, source="xy")
        mode = result["observations"]["o1"]["proposed_or_accepted_with_unresolved_coverage"]
        self.assertEqual(mode["complete_path_count"], 1)
        self.assertEqual(mode["unique_evidence_signature_count"], 1)
        self.assertEqual(mode["signatures"][0]["independent_root_event_ids"], [])
        self.assertEqual(mode["signatures"][0]["path_count"], 1)

    def test_rejected_candidate_is_excluded_from_evidence_path(self):
        rows = [occ("a", "A", "E1", "S1", 0, 4)]
        result = build(rows, {"a": "REJECTED"})
        mode = result["observations"]["o1"]["proposed_or_accepted_candidate_only"]
        self.assertEqual(mode["complete_path_count"], 0)

    def test_state_limit_is_explicit_and_never_silently_truncated(self):
        rows = [
            occ("a1", "A", "E1", "S1", 0, 2),
            occ("a2", "B", "E2", "S2", 0, 2),
            occ("b", "C", "E3", "S3", 2, 4),
        ]
        result = build(rows, cap=1)
        mode = result["observations"]["o1"]["proposed_or_accepted_candidate_only"]
        self.assertEqual(mode["status"], "STATE_LIMIT_EXCEEDED")
        self.assertIsNone(mode["complete_path_count"])
        self.assertEqual(mode["signatures"], [])

    def test_candidate_signature_exposes_cross_observation_support_provenance(self):
        rows = [
            {"occurrence_id": "a-o1", "candidate_id": "SHARED", "observation_id": "o1",
             "event_id": "E1", "source_node_id": "S1", "source_text_snapshot": "ab",
             "start": 0, "end": 2, "surface": "ab"},
            {"occurrence_id": "a-o2", "candidate_id": "SHARED", "observation_id": "o2",
             "event_id": "E2", "source_node_id": "S2", "source_text_snapshot": "ab",
             "start": 0, "end": 2, "surface": "ab"},
        ]
        links = [{"link_id": "L1", "candidate_id": "SHARED", "occurrence_id": "a-o1",
                  "lifecycle_state": "PROPOSED", "revision": 0},
                 {"link_id": "L2", "candidate_id": "SHARED", "occurrence_id": "a-o2",
                  "lifecycle_state": "PROPOSED", "revision": 0}]
        lattice = build_candidate_path_lattice(rows, links, {"o1": "ab", "o2": "ab"})
        evidence = build_path_evidence_projection(lattice, rows)
        result = build_path_level_evidence(lattice, evidence)
        signature = result["observations"]["o1"]["proposed_or_accepted_candidate_only"]["signatures"][0]
        pooled = result["cross_observation_pooled"]["o1"]["proposed_or_accepted_candidate_only"]["signatures"][0]
        self.assertEqual(signature["independent_root_event_ids"], ["E1"])
        self.assertEqual(signature["supporting_occurrence_ids"], ["a-o1"])
        self.assertEqual(signature["supporting_observation_ids"], ["o1"])
        self.assertEqual(pooled["independent_root_event_ids"], ["E1", "E2"])
        self.assertEqual(pooled["supporting_occurrence_ids"], ["a-o1", "a-o2"])
        self.assertEqual(pooled["supporting_observation_ids"], ["o1", "o2"])

    def test_local_scope_excludes_other_observation_support_but_pooled_scope_exposes_it(self):
        rows = [
            {"occurrence_id": "a1", "candidate_id": "SHARED", "observation_id": "o1",
             "event_id": "E1", "source_node_id": "S1", "source_text_snapshot": "ab",
             "start": 0, "end": 2, "surface": "ab"},
            {"occurrence_id": "a2", "candidate_id": "SHARED", "observation_id": "o2",
             "event_id": "E2", "source_node_id": "S2", "source_text_snapshot": "ab",
             "start": 0, "end": 2, "surface": "ab"},
        ]
        links = [{"link_id": "L1", "candidate_id": "SHARED", "occurrence_id": "a1",
                  "lifecycle_state": "PROPOSED", "revision": 0},
                 {"link_id": "L2", "candidate_id": "SHARED", "occurrence_id": "a2",
                  "lifecycle_state": "PROPOSED", "revision": 0}]
        lattice = build_candidate_path_lattice(rows, links, {"o1": "ab", "o2": "ab"})
        evidence = build_path_evidence_projection(lattice, rows)
        result = build_path_level_evidence(lattice, evidence)
        local = result["observations"]["o1"]["proposed_or_accepted_candidate_only"]["signatures"][0]
        pooled = result["cross_observation_pooled"]["o1"]["proposed_or_accepted_candidate_only"]["signatures"][0]
        self.assertEqual(local["independent_root_event_ids"], ["E1"])
        self.assertEqual(local["supporting_occurrence_ids"], ["a1"])
        self.assertEqual(local["supporting_observation_ids"], ["o1"])
        self.assertEqual(pooled["independent_root_event_ids"], ["E1", "E2"])
        self.assertEqual(pooled["supporting_occurrence_ids"], ["a1", "a2"])
        self.assertEqual(pooled["supporting_observation_ids"], ["o1", "o2"])

    def test_path_signature_counts_only_the_occurrence_traversed(self):
        rows = [
            {"occurrence_id": "a1", "candidate_id": "SHARED", "observation_id": "o1",
             "event_id": "E1", "source_node_id": "S1", "source_text_snapshot": "ab ab",
             "start": 0, "end": 2, "surface": "ab"},
            {"occurrence_id": "a2", "candidate_id": "SHARED", "observation_id": "o1",
             "event_id": "E2", "source_node_id": "S2", "source_text_snapshot": "ab ab",
             "start": 3, "end": 5, "surface": "ab"},
        ]
        links = [{"link_id": "L1", "candidate_id": "SHARED", "occurrence_id": "a1",
                  "lifecycle_state": "PROPOSED", "revision": 0},
                 {"link_id": "L2", "candidate_id": "SHARED", "occurrence_id": "a2",
                  "lifecycle_state": "PROPOSED", "revision": 0}]
        lattice = build_candidate_path_lattice(rows, links, {"o1": "ab ab"})
        evidence = build_path_evidence_projection(lattice, rows)
        result = build_path_level_evidence(lattice, evidence)
        signatures = result["observations"]["o1"]["proposed_or_accepted_with_unresolved_coverage"]["signatures"]
        supported = [x for x in signatures if x["supporting_occurrence_ids"]]
        self.assertEqual(len(supported), 3)
        self.assertEqual({tuple(x["supporting_occurrence_ids"]) for x in supported}, {("a1",), ("a2",), ("a1", "a2")})
        self.assertEqual({tuple(x["independent_root_event_ids"]) for x in supported}, {("E1",), ("E2",), ("E1", "E2")})
        pooled = result["cross_observation_pooled"]["o1"]["proposed_or_accepted_with_unresolved_coverage"]["signatures"]
        pooled_supported = [x for x in pooled if x["supporting_occurrence_ids"]]
        self.assertEqual(len(pooled_supported), 1)
        self.assertTrue(all(x["supporting_occurrence_ids"] == ["a1", "a2"] for x in pooled_supported))
        self.assertTrue(all(x["independent_root_event_ids"] == ["E1", "E2"] for x in pooled_supported))

    def test_semantic_pooling_uses_only_explicit_occurrence_assignments(self):
        rows = [
            {"occurrence_id": "a-o1", "candidate_id": "SHARED", "observation_id": "o1",
             "event_id": "E1", "source_node_id": "S1", "source_text_snapshot": "ab",
             "start": 0, "end": 2, "surface": "ab"},
            {"occurrence_id": "a-o2", "candidate_id": "SHARED", "observation_id": "o2",
             "event_id": "E2", "source_node_id": "S2", "source_text_snapshot": "ab",
             "start": 0, "end": 2, "surface": "ab"},
        ]
        links = [{"link_id": "L1", "candidate_id": "SHARED", "occurrence_id": "a-o1",
                  "lifecycle_state": "PROPOSED", "revision": 0},
                 {"link_id": "L2", "candidate_id": "SHARED", "occurrence_id": "a-o2",
                  "lifecycle_state": "PROPOSED", "revision": 0}]
        lattice = build_candidate_path_lattice(rows, links, {"o1": "ab", "o2": "ab"})
        evidence = build_path_evidence_projection(lattice, rows)
        identity = audit_hypothesis_identity(rows, [
            {"association_id": "A1", "candidate_id": "SHARED",
             "hypothesis_id": "hyp-X", "occurrence_ids": ["a-o1"]},
            {"association_id": "A2", "candidate_id": "SHARED",
             "hypothesis_id": "hyp-Y", "occurrence_ids": ["a-o2"]},
        ], [
            {"event_id": "R1", "association_id": "A1", "from_state": "PROPOSED",
             "to_state": "ACCEPTED", "expected_revision": 0, "reviewer_id": "r1",
             "occurred_at": "2026-12-23T10:00:00Z", "rationale": "fixture",
             "evidence_refs": ["review-1"]},
            {"event_id": "R2", "association_id": "A2", "from_state": "PROPOSED",
             "to_state": "ACCEPTED", "expected_revision": 0, "reviewer_id": "r2",
             "occurred_at": "2026-12-23T10:01:00Z", "rationale": "fixture",
             "evidence_refs": ["review-2"]},
        ])
        result = build_path_level_evidence(lattice, evidence, hypothesis_identity=identity)
        semantic = result["cross_observation_semantic_hypothesis_pooled"]
        self.assertEqual(semantic["hyp-X"]["o1"]["proposed_or_accepted_candidate_only"]["signatures"][0]["independent_root_event_ids"], ["E1"])
        self.assertEqual(semantic["hyp-X"]["o2"]["proposed_or_accepted_candidate_only"]["complete_path_count"], 0)
        self.assertEqual(semantic["hyp-Y"]["o2"]["proposed_or_accepted_candidate_only"]["signatures"][0]["independent_root_event_ids"], ["E2"])
        self.assertEqual(semantic["hyp-Y"]["o1"]["proposed_or_accepted_candidate_only"]["complete_path_count"], 0)
        self.assertEqual(result["semantic_hypothesis_pooling_status"],
                         "EXPLICIT_ACCEPTED_OCCURRENCE_ASSIGNMENTS_ONLY")

    def test_forged_accepted_identity_state_fails_closed(self):
        rows = [occ("a1", "A", "E1", "S1", 0, 2)]
        links = [{"link_id":"L-a1","candidate_id":"A","occurrence_id":"a1",
                  "lifecycle_state":"PROPOSED","revision":0}]
        lattice = build_candidate_path_lattice(rows, links, {"o1":"abcd"})
        evidence = build_path_evidence_projection(lattice, rows)
        identity = audit_hypothesis_identity(rows, [
            {"association_id":"A1","candidate_id":"A","hypothesis_id":"hyp-A",
             "occurrence_ids":["a1"]}])
        identity["associations"][0]["lifecycle_state"] = "ACCEPTED"
        identity["semantic_hypothesis_projection"] = {
            "hyp-A":{"candidate_ids":["A"],"occurrence_ids":["a1"]}}
        with self.assertRaisesRegex(ValueError, "semantic hypothesis projection does not match accepted occurrence lifecycle assignments"):
            build_path_level_evidence(lattice, evidence, hypothesis_identity=identity)

    def test_semantic_hypothesis_pooling_keeps_path_evidence_observation_local(self):
        rows = [
            {"occurrence_id": "a-o1", "candidate_id": "SHARED", "observation_id": "o1",
             "event_id": "E1", "source_node_id": "S1", "source_text_snapshot": "ab",
             "start": 0, "end": 2, "surface": "ab"},
            {"occurrence_id": "a-o2", "candidate_id": "SHARED", "observation_id": "o2",
             "event_id": "E2", "source_node_id": "S2", "source_text_snapshot": "ab",
             "start": 0, "end": 2, "surface": "ab"},
        ]
        links = [
            {"link_id": "L1", "candidate_id": "SHARED", "occurrence_id": "a-o1",
             "lifecycle_state": "PROPOSED", "revision": 0},
            {"link_id": "L2", "candidate_id": "SHARED", "occurrence_id": "a-o2",
             "lifecycle_state": "PROPOSED", "revision": 0},
        ]
        lattice = build_candidate_path_lattice(rows, links, {"o1": "ab", "o2": "ab"})
        evidence = build_path_evidence_projection(lattice, rows)
        identity = audit_hypothesis_identity(rows, [
            {"association_id": "A1", "candidate_id": "SHARED",
             "hypothesis_id": "hyp-shared", "occurrence_ids": ["a-o1"]},
            {"association_id": "A2", "candidate_id": "SHARED",
             "hypothesis_id": "hyp-shared", "occurrence_ids": ["a-o2"]},
        ], [
            {"event_id": "R1", "association_id": "A1", "from_state": "PROPOSED",
             "to_state": "ACCEPTED", "expected_revision": 0, "reviewer_id": "r1",
             "occurred_at": "2026-12-23T10:00:00Z", "rationale": "fixture",
             "evidence_refs": ["review-1"]},
            {"event_id": "R2", "association_id": "A2", "from_state": "PROPOSED",
             "to_state": "ACCEPTED", "expected_revision": 0, "reviewer_id": "r2",
             "occurred_at": "2026-12-23T10:01:00Z", "rationale": "fixture",
             "evidence_refs": ["review-2"]},
        ])
        result = build_path_level_evidence(lattice, evidence, hypothesis_identity=identity)
        pooled = result["cross_observation_semantic_hypothesis_pooled"]["hyp-shared"]
        o1 = pooled["o1"]["proposed_or_accepted_candidate_only"]["signatures"][0]
        o2 = pooled["o2"]["proposed_or_accepted_candidate_only"]["signatures"][0]
        self.assertEqual(o1["independent_root_event_ids"], ["E1"])
        self.assertEqual(o1["supporting_occurrence_ids"], ["a-o1"])
        self.assertEqual(o1["supporting_observation_ids"], ["o1"])
        self.assertEqual(o2["independent_root_event_ids"], ["E2"])
        self.assertEqual(o2["supporting_occurrence_ids"], ["a-o2"])
        self.assertEqual(o2["supporting_observation_ids"], ["o2"])

    def test_multiple_surface_families_pool_only_when_explicitly_same_hypothesis(self):
        rows = [
            {"occurrence_id": "a-o1", "candidate_id": "SURFACE-A", "observation_id": "o1",
             "event_id": "E1", "source_node_id": "S1", "source_text_snapshot": "ab",
             "start": 0, "end": 2, "surface": "ab"},
            {"occurrence_id": "b-o2", "candidate_id": "SURFACE-B", "observation_id": "o2",
             "event_id": "E2", "source_node_id": "S2", "source_text_snapshot": "ab",
             "start": 0, "end": 2, "surface": "ab"},
        ]
        links = [{"link_id": "L1", "candidate_id": "SURFACE-A", "occurrence_id": "a-o1",
                  "lifecycle_state": "PROPOSED", "revision": 0},
                 {"link_id": "L2", "candidate_id": "SURFACE-B", "occurrence_id": "b-o2",
                  "lifecycle_state": "PROPOSED", "revision": 0}]
        lattice = build_candidate_path_lattice(rows, links, {"o1": "ab", "o2": "ab"})
        evidence = build_path_evidence_projection(lattice, rows)
        identity = audit_hypothesis_identity(rows, [
            {"association_id": "A1", "candidate_id": "SURFACE-A",
             "hypothesis_id": "hyp-shared", "occurrence_ids": ["a-o1"]},
            {"association_id": "A2", "candidate_id": "SURFACE-B",
             "hypothesis_id": "hyp-shared", "occurrence_ids": ["b-o2"]},
        ], [
            {"event_id": "R1", "association_id": "A1", "from_state": "PROPOSED",
             "to_state": "ACCEPTED", "expected_revision": 0, "reviewer_id": "r1",
             "occurred_at": "2026-12-23T10:00:00Z", "rationale": "fixture",
             "evidence_refs": ["review-1"]},
            {"event_id": "R2", "association_id": "A2", "from_state": "PROPOSED",
             "to_state": "ACCEPTED", "expected_revision": 0, "reviewer_id": "r2",
             "occurred_at": "2026-12-23T10:01:00Z", "rationale": "fixture",
             "evidence_refs": ["review-2"]},
        ])
        result = build_path_level_evidence(lattice, evidence, hypothesis_identity=identity)
        pooled = result["cross_observation_semantic_hypothesis_pooled"]["hyp-shared"]
        # Explicit identity links both surface families to one hypothesis, but
        # each observation's path signature remains local to its traversed span.
        o1 = pooled["o1"]["proposed_or_accepted_candidate_only"]["signatures"][0]
        o2 = pooled["o2"]["proposed_or_accepted_candidate_only"]["signatures"][0]
        self.assertEqual(o1["independent_root_event_ids"], ["E1"])
        self.assertEqual(o1["supporting_occurrence_ids"], ["a-o1"])
        self.assertEqual(o2["independent_root_event_ids"], ["E2"])
        self.assertEqual(o2["supporting_occurrence_ids"], ["b-o2"])

    def test_semantic_projection_must_match_accepted_association_rows(self):
        rows = [occ("a1", "A", "E1", "S1", 0, 4)]
        links = [{"link_id": "L1", "candidate_id": "A", "occurrence_id": "a1",
                  "lifecycle_state": "PROPOSED", "revision": 0}]
        lattice = build_candidate_path_lattice(rows, links, {"o1": "abcd"})
        evidence = build_path_evidence_projection(lattice, rows)
        identity = audit_hypothesis_identity(rows, [{
            "association_id": "A1", "candidate_id": "A",
            "hypothesis_id": "hyp-A", "occurrence_ids": ["a1"]
        }], [{
            "event_id": "R1", "association_id": "A1", "from_state": "PROPOSED",
            "to_state": "ACCEPTED", "expected_revision": 0, "reviewer_id": "r1",
            "occurred_at": "2026-12-23T10:00:00Z", "rationale": "fixture",
            "evidence_refs": ["review-1"]
        }])
        identity["semantic_hypothesis_projection"]["hyp-A"]["occurrence_ids"] = []
        with self.assertRaisesRegex(ValueError, "does not match accepted"):
            build_path_level_evidence(lattice, evidence, hypothesis_identity=identity)

    def test_semantic_pooling_is_empty_without_explicit_identity_input(self):
        result = build([], source="xy")
        self.assertEqual(result["cross_observation_semantic_hypothesis_pooled"], {})
        self.assertEqual(result["semantic_hypothesis_pooling_status"],
                         "NOT_PROVIDED_NO_SEMANTIC_HYPOTHESIS_POOLING")

    def test_forged_revision_chain_history_fails_closed(self):
        from experiments.segmentation11_hypothesis_identity import audit_hypothesis_identity_with_revision_chain
        from experiments.segmentation11_revision_chained_adjudication import _conflict_id
        rows = [occ("a", "A", "E1", "S1", 0, 4)]
        links = [{"link_id":"L-a","candidate_id":"A","occurrence_id":"a",
                  "lifecycle_state":"PROPOSED","revision":0}]
        lattice = build_candidate_path_lattice(rows, links, {"o1":"abcd"})
        evidence = build_path_evidence_projection(lattice, rows)
        associations = [{"association_id":"A1","candidate_id":"A",
                         "hypothesis_id":"hyp-A","occurrence_ids":["a"]}]
        submissions = [
            {"submission_id":"S1","link_id":"A1","expected_revision":0,
             "reviewer_id":"r1","submitted_at":"2026-12-23T10:00:00Z",
             "proposed_state":"ACCEPTED","rationale":"review one",
             "evidence_refs":["review:1"]},
            {"submission_id":"S2","link_id":"A1","expected_revision":0,
             "reviewer_id":"r2","submitted_at":"2026-12-23T10:01:00Z",
             "proposed_state":"REJECTED","rationale":"review two",
             "evidence_refs":["review:2"]},
        ]
        resolutions = [{
            "resolution_id":"RES-A1","conflict_id":_conflict_id("A1", 0, ["S1","S2"]),
            "adjudicator_id":"senior-reviewer","resolved_at":"2026-12-23T10:02:00Z",
            "expected_revision":0,"selected_state":"ACCEPTED",
            "rationale":"explicit resolution","evidence_refs":["adjudication:1"],
            "submission_ids":["S1","S2"],
        }]
        identity = audit_hypothesis_identity_with_revision_chain(
            rows, associations, submissions, resolutions)
        forged = {**identity, "review_ledger":dict(identity["review_ledger"])}
        forged["review_ledger"]["conflicts"] = [
            dict(row) for row in identity["review_ledger"]["conflicts"]]
        forged["review_ledger"]["conflicts"][0]["link_id"] = "FORGED-LINK"
        with self.assertRaisesRegex(ValueError, "review ledger differs from recomputed"):
            build_path_level_evidence(lattice, evidence, hypothesis_identity=forged)

    def test_invalid_state_budget_fails_closed(self):
        rows = [occ("a", "A", "E1", "S1", 0, 4)]
        with self.assertRaisesRegex(ValueError, "positive integer"):
            build(rows, cap=True)


    def test_retracted_historical_version_binding_is_retained_but_not_active(self):
        from experiments.segmentation11_hypothesis_version_binding import audit_hypothesis_version_bindings
        rows = [
            {"occurrence_id":"old-o1","candidate_id":"SURFACE","observation_id":"o1","event_id":"E1","source_node_id":"S1","source_text_snapshot":"ab","start":0,"end":2,"surface":"ab"},
            {"occurrence_id":"new-o2","candidate_id":"SURFACE","observation_id":"o2","event_id":"E2","source_node_id":"S2","source_text_snapshot":"ab","start":0,"end":2,"surface":"ab"},
        ]
        links = [
            {"link_id":"L1","candidate_id":"SURFACE","occurrence_id":"old-o1","lifecycle_state":"PROPOSED","revision":0},
            {"link_id":"L2","candidate_id":"SURFACE","occurrence_id":"new-o2","lifecycle_state":"PROPOSED","revision":0},
        ]
        lattice = build_candidate_path_lattice(rows, links, {"o1":"ab","o2":"ab"})
        evidence = build_path_evidence_projection(lattice, rows)
        identity = audit_hypothesis_identity(rows, [
            {"association_id":"A1","candidate_id":"SURFACE","hypothesis_id":"hyp-A","occurrence_ids":["old-o1"]},
            {"association_id":"A2","candidate_id":"SURFACE","hypothesis_id":"hyp-A","occurrence_ids":["new-o2"]}], [
            {"event_id":"R1","association_id":"A1","from_state":"PROPOSED","to_state":"ACCEPTED","expected_revision":0,"reviewer_id":"r1","occurred_at":"2026-12-23T10:00:00Z","rationale":"fixture","evidence_refs":["review-1"]},
            {"event_id":"R2","association_id":"A1","from_state":"ACCEPTED","to_state":"RETRACTED","expected_revision":1,"reviewer_id":"r2","occurred_at":"2026-12-23T10:02:00Z","rationale":"fixture retraction","evidence_refs":["review-2"]},
            {"event_id":"R3","association_id":"A2","from_state":"PROPOSED","to_state":"ACCEPTED","expected_revision":0,"reviewer_id":"r3","occurred_at":"2026-12-23T10:03:00Z","rationale":"fixture","evidence_refs":["review-3"]}])
        lineage = valid_two_version_lineage(identity)
        binding = audit_hypothesis_version_bindings(identity, lineage, [
            {"binding_id":"B1","association_id":"A1","hypothesis_version_id":"hyp-A-v1"},
            {"binding_id":"B2","association_id":"A2","hypothesis_version_id":"hyp-A-v2"}])
        result = build_path_level_evidence(
            lattice, evidence, hypothesis_identity=identity, hypothesis_version_binding=binding,
            hypothesis_lineage=lineage)
        pooled = result["cross_observation_version_exact_hypothesis_pooled"]
        self.assertNotIn("hyp-A-v1", pooled)
        self.assertEqual(
            pooled["hyp-A-v2"]["o2"]["proposed_or_accepted_candidate_only"]["signatures"][0]["supporting_occurrence_ids"],
            ["new-o2"])
        self.assertEqual(result["version_exact_hypothesis_pooling_status"],
                         "EXPLICIT_ACCEPTED_OCCURRENCE_ASSIGNMENTS_BOUND_TO_IMMUTABLE_VERSIONS")

    def test_version_exact_pooling_keeps_revisions_separate(self):
        from experiments.segmentation11_hypothesis_version_binding import audit_hypothesis_version_bindings
        rows = [
            {"occurrence_id":"old-o1","candidate_id":"SURFACE","observation_id":"o1","event_id":"E1","source_node_id":"S1","source_text_snapshot":"ab","start":0,"end":2,"surface":"ab"},
            {"occurrence_id":"new-o2","candidate_id":"SURFACE","observation_id":"o2","event_id":"E2","source_node_id":"S2","source_text_snapshot":"ab","start":0,"end":2,"surface":"ab"},
        ]
        links = [{"link_id":"L1","candidate_id":"SURFACE","occurrence_id":"old-o1","lifecycle_state":"PROPOSED","revision":0},
                 {"link_id":"L2","candidate_id":"SURFACE","occurrence_id":"new-o2","lifecycle_state":"PROPOSED","revision":0}]
        lattice = build_candidate_path_lattice(rows, links, {"o1":"ab","o2":"ab"})
        evidence = build_path_evidence_projection(lattice, rows)
        identity = audit_hypothesis_identity(rows, [
            {"association_id":"A1","candidate_id":"SURFACE","hypothesis_id":"hyp-A","occurrence_ids":["old-o1"]},
            {"association_id":"A2","candidate_id":"SURFACE","hypothesis_id":"hyp-A","occurrence_ids":["new-o2"]}], [
            {"event_id":"R1","association_id":"A1","from_state":"PROPOSED","to_state":"ACCEPTED","expected_revision":0,"reviewer_id":"r1","occurred_at":"2026-12-23T10:00:00Z","rationale":"fixture","evidence_refs":["review-1"]},
            {"event_id":"R2","association_id":"A2","from_state":"PROPOSED","to_state":"ACCEPTED","expected_revision":0,"reviewer_id":"r2","occurred_at":"2026-12-23T10:01:00Z","rationale":"fixture","evidence_refs":["review-2"]}])
        lineage = valid_two_version_lineage(identity)
        binding = audit_hypothesis_version_bindings(identity, lineage, [
            {"binding_id":"B1","association_id":"A1","hypothesis_version_id":"hyp-A-v1"},
            {"binding_id":"B2","association_id":"A2","hypothesis_version_id":"hyp-A-v2"}])
        result = build_path_level_evidence(lattice, evidence, hypothesis_identity=identity,
            hypothesis_version_binding=binding, hypothesis_lineage=lineage)
        pooled = result["cross_observation_version_exact_hypothesis_pooled"]
        self.assertEqual(pooled["hyp-A-v1"]["o1"]["proposed_or_accepted_candidate_only"]["signatures"][0]["supporting_occurrence_ids"], ["old-o1"])
        self.assertEqual(pooled["hyp-A-v1"]["o2"]["proposed_or_accepted_candidate_only"]["complete_path_count"], 0)
        self.assertEqual(pooled["hyp-A-v2"]["o2"]["proposed_or_accepted_candidate_only"]["signatures"][0]["supporting_occurrence_ids"], ["new-o2"])
        self.assertEqual(pooled["hyp-A-v2"]["o1"]["proposed_or_accepted_candidate_only"]["complete_path_count"], 0)
        self.assertEqual(result["version_exact_hypothesis_pooling_status"], "EXPLICIT_ACCEPTED_OCCURRENCE_ASSIGNMENTS_BOUND_TO_IMMUTABLE_VERSIONS")

        forged = {"schema": binding["schema"], "bindings": [dict(row) for row in binding["bindings"]]}
        forged["bindings"][0]["hypothesis_id"] = "forged-logical-hypothesis"
        with self.assertRaisesRegex(ValueError, "recomputed lineage-bound projection"):
            build_path_level_evidence(lattice, evidence, hypothesis_identity=identity,
                hypothesis_version_binding=forged, hypothesis_lineage=lineage)

        forged_version = {**binding,
            "bindings": [dict(row) for row in binding["bindings"]]}
        forged_version["bindings"][0]["hypothesis_version_id"] = "unregistered-version"
        with self.assertRaisesRegex(ValueError, "unknown hypothesis version"):
            build_path_level_evidence(lattice, evidence, hypothesis_identity=identity,
                hypothesis_version_binding=forged_version, hypothesis_lineage=lineage)

        forged_lineage = {**lineage,
            "versions": [dict(row) for row in lineage["versions"]],
            "transitions": [dict(row) for row in lineage["transitions"]]}
        forged_lineage["versions"][1]["version"] = 3
        with self.assertRaisesRegex(ValueError, "REVISION must preserve hypothesis_id and increment version by one"):
            build_path_level_evidence(lattice, evidence, hypothesis_identity=identity,
                hypothesis_version_binding=binding, hypothesis_lineage=forged_lineage)


if __name__ == "__main__":
    unittest.main()
