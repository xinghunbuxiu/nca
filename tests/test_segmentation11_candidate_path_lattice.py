import unittest

from experiments.segmentation11_candidate_path_lattice import build_candidate_path_lattice


def occ(oid, cid, source, start, end, obs="o1"):
    return {"occurrence_id": oid, "candidate_id": cid, "observation_id": obs,
            "source_text_snapshot": source, "start": start, "end": end,
            "surface": source[start:end], "source_text_digest": "fixture-digest"}


def link(lid, oid, cid, state="PROPOSED", revision=0):
    return {"link_id": lid, "occurrence_id": oid, "candidate_id": cid,
            "lifecycle_state": state, "revision": revision}


class CandidatePathLatticeTests(unittest.TestCase):
    def test_adjacent_candidates_form_a_complete_path_without_selecting_it(self):
        rows = [occ("a", "A", "abcd", 0, 2), occ("b", "B", "abcd", 2, 4)]
        links = [link("la", "a", "A"), link("lb", "b", "B")]
        result = build_candidate_path_lattice(rows, links, {"o1": "abcd"})
        lattice = result["lattices"][0]
        self.assertEqual(lattice["path_counts"]["complete_candidate_paths_proposed_or_accepted"], 1)
        self.assertEqual(lattice["selection"], "NONE_NO_WINNER_NO_PREFERRED_PATH")
        self.assertTrue(all(result["invariants"].values()))

    def test_overlapping_candidates_remain_parallel_competing_arcs(self):
        rows = [occ("a", "A", "abcd", 0, 3), occ("b", "B", "abcd", 2, 4)]
        links = [link("la", "a", "A"), link("lb", "b", "B")]
        result = build_candidate_path_lattice(rows, links, {"o1": "abcd"})
        self.assertEqual(len(result["lattices"][0]["candidate_arcs"]), 2)
        self.assertEqual(result["totals"]["overlap_relation_count"], 1)
        self.assertEqual(result["lattices"][0]["path_counts"]["complete_candidate_paths_proposed_or_accepted"], 0)

    def test_only_accepted_arcs_enter_accepted_only_path_count(self):
        rows = [occ("a", "A", "abcd", 0, 2), occ("b", "B", "abcd", 2, 4)]
        links = [link("la", "a", "A", "ACCEPTED", 1), link("lb", "b", "B", "PROPOSED", 0)]
        lattice = build_candidate_path_lattice(rows, links, {"o1": "abcd"})["lattices"][0]
        self.assertEqual(lattice["path_counts"]["complete_candidate_paths_accepted_only"], 0)
        self.assertEqual(lattice["path_counts"]["complete_candidate_paths_proposed_or_accepted"], 1)

    def test_abstention_source_has_unresolved_coverage_but_no_candidate_path(self):
        result = build_candidate_path_lattice([], [], {"abstain": "未知"})
        lattice = result["lattices"][0]
        self.assertEqual(lattice["candidate_arcs"], [])
        self.assertEqual(lattice["path_counts"]["complete_candidate_paths_proposed_or_accepted"], 0)
        self.assertEqual(lattice["path_counts"]["complete_coverage_paths_with_unresolved_edges"], 1)
        self.assertTrue(all(not x["token_claim"] for x in lattice["unresolved_coverage_edges"]))

    def test_rejected_arcs_are_retained_but_not_path_eligible(self):
        rows = [occ("a", "A", "ab", 0, 2)]
        result = build_candidate_path_lattice(rows, [link("la", "a", "A", "REJECTED", 1)], {"o1": "ab"})
        arc = result["lattices"][0]["candidate_arcs"][0]
        self.assertFalse(arc["eligible_in_proposed_or_accepted_lattice"])
        self.assertEqual(result["lattices"][0]["path_counts"]["complete_candidate_paths_proposed_or_accepted"], 0)
        self.assertEqual(result["totals"]["occurrence_count"], 1)

    def test_multiple_links_for_one_occurrence_are_preserved(self):
        rows = [occ("a", "A", "ab", 0, 2)]
        links = [link("la", "a", "A", "PROPOSED"), link("lb", "a", "A", "ACCEPTED", 1)]
        result = build_candidate_path_lattice(rows, links, {"o1": "ab"})
        arc = result["lattices"][0]["candidate_arcs"][0]
        self.assertEqual(arc["support_link_ids"], ["la", "lb"])
        self.assertEqual(arc["lifecycle_states"], ["ACCEPTED", "PROPOSED"])
        self.assertEqual(result["totals"]["support_link_count"], 2)

    def test_exact_source_offsets_and_link_identity_are_enforced(self):
        row = occ("a", "A", "ab", 0, 2)
        with self.assertRaisesRegex(ValueError, "exact source offsets"):
            build_candidate_path_lattice([dict(row, surface="xx")], [link("la", "a", "A")], {"o1": "ab"})
        with self.assertRaisesRegex(ValueError, "does not match"):
            build_candidate_path_lattice([row], [link("la", "a", "OTHER")], {"o1": "ab"})

    def test_source_snapshot_required_for_each_occurrence(self):
        with self.assertRaisesRegex(ValueError, "exact supplied source"):
            build_candidate_path_lattice([occ("a", "A", "ab", 0, 2)], [link("la", "a", "A")], {"o1": "ba"})


if __name__ == "__main__":
    unittest.main()
