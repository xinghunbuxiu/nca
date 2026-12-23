"""Run the SEG-11 candidate path-lattice projection on the adjudicated fixture."""
import json
from pathlib import Path

from experiments.run_segmentation11_raw_proposal_revision_chain import build_result as build_adjudicated_fixture
from experiments.run_segmentation11_raw_candidate_proposal import TARGETS
from experiments.segmentation11_candidate_path_lattice import build_candidate_path_lattice
from experiments.segmentation11_path_evidence_projection import build_path_evidence_projection
from experiments.segmentation11_path_level_evidence import build_path_level_evidence
from experiments.segmentation11_hypothesis_identity import audit_hypothesis_identity_with_revision_chain
from experiments.segmentation11_revision_chained_adjudication import _conflict_id


def build_result():
    adjudicated = build_adjudicated_fixture()
    materialized = adjudicated["proposal_materialization"]
    lifecycle = adjudicated["adjudication_lifecycle"]["lifecycle"]
    result = build_candidate_path_lattice(
        materialized["occurrences"], lifecycle["links"], TARGETS
    )
    path_evidence = build_path_evidence_projection(result, materialized["occurrences"])

    # Explicit project-authored fixture only: choose one occurrence from each of
    # two observations and adjudicate them to one shared hypothesis. This is not
    # a linguistic claim and is never inferred from equal surface strings.
    selected_occurrences = []
    for observation_id in ("target-01", "target-02"):
        selected_occurrences.append(next(
            row for row in materialized["occurrences"]
            if row["observation_id"] == observation_id
        ))
    associations = [
        {"association_id": "fixture-association-" + str(index),
         "candidate_id": row["candidate_id"],
         "hypothesis_id": "fixture-hypothesis-shared",
         "occurrence_ids": [row["occurrence_id"]]}
        for index, row in enumerate(selected_occurrences, start=1)
    ]
    submissions = []
    resolutions = []
    for index, association in enumerate(associations, start=1):
        aid = association["association_id"]
        first, second = f"fixture-review-{index}-A", f"fixture-review-{index}-B"
        submissions.extend([
            {"submission_id": first, "link_id": aid, "expected_revision": 0,
             "reviewer_id": f"fixture-reviewer-{index}-A",
             "submitted_at": f"2026-12-23T11:0{index}:00Z",
             "proposed_state": "ACCEPTED", "rationale": "controlled fixture position A",
             "evidence_refs": ["controlled-fixture-only"]},
            {"submission_id": second, "link_id": aid, "expected_revision": 0,
             "reviewer_id": f"fixture-reviewer-{index}-B",
             "submitted_at": f"2026-12-23T11:0{index}:15Z",
             "proposed_state": "REJECTED", "rationale": "controlled fixture position B",
             "evidence_refs": ["controlled-fixture-only"]},
        ])
        resolutions.append({
            "resolution_id": f"fixture-resolution-{index}",
            "conflict_id": _conflict_id(aid, 0, [first, second]),
            "adjudicator_id": "fixture-senior-reviewer",
            "resolved_at": f"2026-12-23T11:0{index}:30Z",
            "expected_revision": 0, "selected_state": "ACCEPTED",
            "rationale": "explicit controlled fixture resolution",
            "evidence_refs": ["controlled-fixture-only"],
            "submission_ids": [first, second],
        })
    hypothesis_identity = audit_hypothesis_identity_with_revision_chain(
        materialized["occurrences"], associations, submissions, resolutions
    )
    path_level_evidence = build_path_level_evidence(
        result, path_evidence, hypothesis_identity=hypothesis_identity
    )
    checks = {
        "all_source_observations_included": result["totals"]["source_count"] == len(TARGETS),
        "all_materialized_occurrences_preserved": result["totals"]["occurrence_count"] == len(materialized["occurrences"]),
        "all_lifecycle_links_preserved": result["totals"]["support_link_count"] == len(lifecycle["links"]),
        "abstention_remains_without_candidate_arc": all(
            not next(x for x in result["lattices"] if x["observation_id"] == row["observation_id"])["candidate_arcs"]
            for row in materialized["abstentions"]),
        "all_lattice_invariants_hold": all(result["invariants"].values()),
        "all_path_evidence_invariants_hold": all(path_evidence["invariants"].values()),
        "hypothesis_identity_revision_chain_invariants_hold": all(
            hypothesis_identity["review_ledger"]["invariants"].values()
        ),
        "hypothesis_identity_has_no_unresolved_fixture_conflicts": (
            hypothesis_identity["review_ledger"]["totals"]["unresolved_conflict_count"] == 0
            and hypothesis_identity["review_ledger"]["totals"]["resolved_conflict_count"] == len(associations)
        ),
        "explicit_hypothesis_identity_fixture_is_present": (
            hypothesis_identity["semantic_hypothesis_projection"]["fixture-hypothesis-shared"]["occurrence_ids"]
            == sorted(row["occurrence_id"] for row in selected_occurrences)
        ),
        "semantic_pooling_uses_explicit_accepted_occurrence_assignments": (
            path_level_evidence["semantic_hypothesis_pooling_status"]
            == "EXPLICIT_ACCEPTED_OCCURRENCE_ASSIGNMENTS_ONLY"
            and {"target-01", "target-02"}.issubset(
                path_level_evidence["cross_observation_semantic_hypothesis_pooled"]["fixture-hypothesis-shared"]
            )
            and all(
                summary["supporting_observation_ids"] if "supporting_observation_ids" in summary else True
                for observation_modes in path_level_evidence["cross_observation_semantic_hypothesis_pooled"]["fixture-hypothesis-shared"].values()
                for summary in observation_modes.values()
            )
        ),
        "path_level_evidence_has_explicit_exact_or_limit_status": all(
            mode["status"] in {"EXACT", "STATE_LIMIT_EXCEEDED"}
            for observation in path_level_evidence["observations"].values()
            for mode in observation.values()),
        "observation_local_signatures_do_not_claim_foreign_support_observations": all(
            set(signature["supporting_observation_ids"]).issubset({observation_id})
            for observation_id, modes in path_level_evidence["observations"].items()
            for mode in modes.values() for signature in mode["signatures"]),
        "path_level_evidence_never_emits_partial_result_on_limit": all(
            mode["complete_path_count"] is None and mode["signatures"] == []
            if mode["status"] == "STATE_LIMIT_EXCEEDED" else True
            for observation in path_level_evidence["observations"].values()
            for mode in observation.values()),
        "no_unique_segmentation_selected": all(x["selection"] == "NONE_NO_WINNER_NO_PREFERRED_PATH" for x in result["lattices"]),
    }
    if not all(checks.values()):
        raise AssertionError(f"candidate path-lattice integration failed: {checks}")
    return {"schema": "NCA-SEG11-CANDIDATE-PATH-LATTICE-RUN-01",
            "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
            "adjudication_fixture_invariants": adjudicated["invariants"],
            "path_lattice": result, "path_evidence": path_evidence,
            "hypothesis_identity": hypothesis_identity,
            "path_level_evidence": path_level_evidence, "checks": checks,
            "claim_boundary": "CONTROLLED_CANDIDATE_COVERAGE_GRAPH_ONLY_NOT_NATURAL_LANGUAGE_VALIDITY"}


def main():
    result = build_result()
    out = Path("experiments/results")
    out.mkdir(parents=True, exist_ok=True)
    (out / "seg11_candidate_path_lattice_01.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "seg11_path_level_evidence_01.json").write_text(
        json.dumps(result["path_level_evidence"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# SEG-11 Candidate Path Lattice 01", "",
        "Status: CONTROLLED FIXTURE PASS; NOT A NATURAL-LANGUAGE RESULT.", "",
        "- Source observations: " + str(result["path_lattice"]["totals"]["source_count"]),
        "- Candidate arcs: " + str(result["path_lattice"]["totals"]["candidate_arc_count"]),
        "- Overlap relations: " + str(result["path_lattice"]["totals"]["overlap_relation_count"]),
        "- Unresolved coverage edges: " + str(result["path_lattice"]["totals"]["unresolved_coverage_edge_count"]),
        "", "Per-source path counts:", "",
        "| Observation | Accepted candidate paths | Proposed/accepted candidate paths | Coverage paths |",
        "|---|---:|---:|---:|",
    ]
    for lattice in result["path_lattice"]["lattices"]:
        counts = lattice["path_counts"]
        lines.append("| " + lattice["observation_id"] + " | "
                     + str(counts["complete_candidate_paths_accepted_only"]) + " | "
                     + str(counts["complete_candidate_paths_proposed_or_accepted"]) + " | "
                     + str(counts["complete_coverage_paths_with_unresolved_edges"]) + " |")
    lines += ["", "Paths are counted by dynamic programming, not enumerated. Unresolved coverage edges do not claim token boundaries.",
              "No winner or preferred segmentation path is selected.",
              "This fixture validates graph and lifecycle projection mechanics only.",
              "", "## Path-level evidence signature summary", "",
              "| Observation | Mode | Status | Complete paths | Unique evidence signatures |",
              "|---|---|---|---:|---:|"]
    for observation_id, modes in result["path_level_evidence"]["observations"].items():
        for mode_name, summary in modes.items():
            lines.append("| " + observation_id + " | " + mode_name + " | " + summary["status"] + " | "
                         + str(summary["complete_path_count"]) + " | "
                         + str(summary["unique_evidence_signature_count"]) + " |")
    lines += ["", "Cross-observation pooled comparison (explicit; not the default evidence scope):", "",
              "| Observation | Mode | Status | Complete paths | Unique evidence signatures |",
              "|---|---|---|---:|---:|"]
    for observation_id, modes in result["path_level_evidence"]["cross_observation_pooled"].items():
        for mode_name, summary in modes.items():
            lines.append("| " + observation_id + " | " + mode_name + " | " + summary["status"] + " | "
                         + str(summary["complete_path_count"]) + " | "
                         + str(summary["unique_evidence_signature_count"]) + " |")
    (out / "seg11_candidate_path_lattice_01.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"checks": result["checks"], "totals": result["path_lattice"]["totals"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
