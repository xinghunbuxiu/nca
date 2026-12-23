import unittest

from experiments.segmentation11_candidate_path_lattice import build_candidate_path_lattice
from experiments.segmentation11_path_evidence_projection import build_path_evidence_projection


def occurrence(oid, event, source, parent=None, candidate="C"):
    row = {
        "occurrence_id": oid, "candidate_id": candidate, "observation_id": "o1",
        "event_id": event, "source_node_id": source,
        "source_text_snapshot": "ab", "start": 0, "end": 2, "surface": "ab",
    }
    if parent is not None:
        row["derived_from_event_id"] = parent
    return row


def lattice(rows):
    links = [{"link_id": "L-" + row["occurrence_id"],
              "candidate_id": row["candidate_id"],
              "occurrence_id": row["occurrence_id"],
              "lifecycle_state": "PROPOSED", "revision": 0} for row in rows]
    return build_candidate_path_lattice(rows, links, {"o1": "ab"})


class PathEvidenceProjectionTests(unittest.TestCase):
    def test_repeated_occurrences_do_not_inflate_root_event_count(self):
        rows = [occurrence("a", "E1", "S1"), occurrence("b", "E1", "S1")]
        projection = build_path_evidence_projection(lattice(rows), rows)
        support = projection["candidate_support"]["C"]
        self.assertEqual(support["occurrence_count"], 2)
        self.assertEqual(support["independent_root_event_count"], 1)
        self.assertEqual(support["independent_source_node_count"], 1)
        self.assertTrue(all(projection["invariants"].values()))

    def test_derived_event_source_is_not_an_independent_root_source(self):
        rows = [occurrence("a", "E1", "S1"),
                occurrence("b", "E2", "S2", parent="E1")]
        support = build_path_evidence_projection(lattice(rows), rows)["candidate_support"]["C"]
        self.assertEqual(support["independent_root_event_count"], 1)
        self.assertEqual(support["independent_source_node_ids"], ["S1"])
        self.assertEqual(support["derived_event_source_node_ids"], ["S2"])

    def test_distinct_roots_from_same_source_remain_two_events_one_source(self):
        rows = [occurrence("a", "E1", "S1"), occurrence("b", "E2", "S1")]
        support = build_path_evidence_projection(lattice(rows), rows)["candidate_support"]["C"]
        self.assertEqual(support["independent_root_event_count"], 2)
        self.assertEqual(support["independent_source_node_count"], 1)

    def test_root_evidence_can_be_owned_by_a_different_candidate(self):
        rows = [occurrence("root", "E1", "S1", candidate="ROOT"),
                occurrence("derived", "E2", "S2", parent="E1", candidate="C")]
        projection = build_path_evidence_projection(lattice(rows), rows)
        support = projection["candidate_support"]["C"]
        self.assertEqual(support["independent_root_event_count"], 1)
        self.assertEqual(support["independent_source_node_ids"], ["S1"])
        self.assertTrue(all(projection["invariants"].values()))

    def test_one_occurrence_can_trace_to_multiple_independent_roots(self):
        rows = [occurrence("root-a", "E1", "S1", candidate="ROOT"),
                occurrence("root-b", "E2", "S2", candidate="ROOT"),
                occurrence("derived", "E3", "S3", parent=None, candidate="C")]
        rows[-1]["derived_from_event_ids"] = ["E1", "E2"]
        support = build_path_evidence_projection(lattice(rows), rows)["candidate_support"]["C"]
        self.assertEqual(support["occurrence_count"], 1)
        self.assertEqual(support["independent_root_event_count"], 2)
        self.assertEqual(support["independent_source_node_ids"], ["S1", "S2"])

    def test_missing_root_source_remains_unresolved(self):
        rows = [occurrence("a", "E1", None)]
        support = build_path_evidence_projection(lattice(rows), rows)["candidate_support"]["C"]
        self.assertEqual(support["independent_root_event_count"], 1)
        self.assertEqual(support["independent_source_node_count"], 0)
        self.assertEqual(support["independent_source_identity_unresolved_root_event_ids"], ["E1"])

    def test_path_counts_and_evidence_counts_are_separate(self):
        rows = [occurrence("a", "E1", "S1"), occurrence("b", "E1", "S1")]
        graph = lattice(rows)
        before = graph["lattices"][0]["path_counts"].copy()
        projection = build_path_evidence_projection(graph, rows)
        self.assertEqual(projection["path_counts_by_observation"]["o1"], before)
        self.assertIn("independent_root_event_count", projection["candidate_support"]["C"])
        self.assertIn("path_count", projection["metric_separation"])
        self.assertNotEqual(before["complete_candidate_paths_proposed_or_accepted"],
                            projection["candidate_support"]["C"]["independent_root_event_count"])

    def test_negative_path_count_fails_closed(self):
        rows = [occurrence("a", "E1", "S1")]
        graph = lattice(rows)
        graph["lattices"][0]["path_counts"]["complete_candidate_paths_proposed_or_accepted"] = -1
        with self.assertRaisesRegex(ValueError, "non-negative integers"):
            build_path_evidence_projection(graph, rows)

    def test_path_count_boolean_fails_closed(self):
        rows = [occurrence("a", "E1", "S1")]
        graph = lattice(rows)
        graph["lattices"][0]["path_counts"]["complete_candidate_paths_proposed_or_accepted"] = True
        with self.assertRaisesRegex(ValueError, "non-negative integers"):
            build_path_evidence_projection(graph, rows)

    def test_abstention_only_observation_keeps_its_path_counts(self):
        rows = [occurrence("a", "E1", "S1")]
        links = [{"link_id": "L-a", "candidate_id": "C", "occurrence_id": "a",
                  "lifecycle_state": "PROPOSED", "revision": 0}]
        graph = build_candidate_path_lattice(rows, links, {"o1": "ab", "o2": "xy"})
        projection = build_path_evidence_projection(graph, rows)
        self.assertIn("o2", projection["path_counts_by_observation"])
        self.assertEqual(
            projection["path_counts_by_observation"]["o2"]
            ["complete_candidate_paths_proposed_or_accepted"], 0)
        self.assertEqual(
            projection["path_counts_by_observation"]["o2"]
            ["complete_coverage_paths_with_unresolved_edges"], 1)
        self.assertTrue(all(projection["invariants"].values()))

    def test_full_event_and_source_provenance_mismatch_fails_closed(self):
        base = occurrence("a", "E1", "S1")
        base.update({
            "timestamp": "2026-12-23T10:00:00+08:00",
            "context": "ctx-original",
        })
        graph = lattice([base])
        for field, value in (
            ("event_id", "E-forged"),
            ("source_node_id", "S-forged"),
            ("timestamp", "2026-12-23T11:00:00+08:00"),
            ("context", "ctx-forged"),
            ("source_text_digest", "0" * 64),
        ):
            with self.subTest(field=field):
                tampered = dict(base)
                tampered[field] = value
                with self.assertRaisesRegex(ValueError, "provenance differs"):
                    build_path_evidence_projection(graph, [tampered])

    def test_optional_provenance_null_is_compared_exactly(self):
        base = occurrence("a", "E1", "S1")
        graph = lattice([base])
        tampered = dict(base, timestamp="2026-12-23T10:00:00Z")
        with self.assertRaisesRegex(ValueError, "provenance differs"):
            build_path_evidence_projection(graph, [tampered])

    def test_provenance_mismatch_fails_closed(self):
        rows = [occurrence("a", "E1", "S1")]
        with self.assertRaisesRegex(ValueError, "provenance differs"):
            build_path_evidence_projection(lattice(rows), [dict(rows[0], surface="xx")])


if __name__ == "__main__":
    unittest.main()
