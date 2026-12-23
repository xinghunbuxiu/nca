"""Run the SEG-11 candidate path-lattice projection on the adjudicated fixture."""
import json
from pathlib import Path

from experiments.run_segmentation11_raw_proposal_revision_chain import build_result as build_adjudicated_fixture
from experiments.run_segmentation11_raw_candidate_proposal import TARGETS
from experiments.segmentation11_candidate_path_lattice import build_candidate_path_lattice
from experiments.segmentation11_path_evidence_projection import build_path_evidence_projection


def build_result():
    adjudicated = build_adjudicated_fixture()
    materialized = adjudicated["proposal_materialization"]
    lifecycle = adjudicated["adjudication_lifecycle"]["lifecycle"]
    result = build_candidate_path_lattice(
        materialized["occurrences"], lifecycle["links"], TARGETS
    )
    path_evidence = build_path_evidence_projection(result, materialized["occurrences"])
    checks = {
        "all_source_observations_included": result["totals"]["source_count"] == len(TARGETS),
        "all_materialized_occurrences_preserved": result["totals"]["occurrence_count"] == len(materialized["occurrences"]),
        "all_lifecycle_links_preserved": result["totals"]["support_link_count"] == len(lifecycle["links"]),
        "abstention_remains_without_candidate_arc": all(
            not next(x for x in result["lattices"] if x["observation_id"] == row["observation_id"])["candidate_arcs"]
            for row in materialized["abstentions"]),
        "all_lattice_invariants_hold": all(result["invariants"].values()),
        "all_path_evidence_invariants_hold": all(path_evidence["invariants"].values()),
        "no_unique_segmentation_selected": all(x["selection"] == "NONE_NO_WINNER_NO_PREFERRED_PATH" for x in result["lattices"]),
    }
    if not all(checks.values()):
        raise AssertionError(f"candidate path-lattice integration failed: {checks}")
    return {"schema": "NCA-SEG11-CANDIDATE-PATH-LATTICE-RUN-01",
            "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
            "adjudication_fixture_invariants": adjudicated["invariants"],
            "path_lattice": result, "path_evidence": path_evidence, "checks": checks,
            "claim_boundary": "CONTROLLED_CANDIDATE_COVERAGE_GRAPH_ONLY_NOT_NATURAL_LANGUAGE_VALIDITY"}


def main():
    result = build_result()
    out = Path("experiments/results")
    out.mkdir(parents=True, exist_ok=True)
    (out / "seg11_candidate_path_lattice_01.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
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
              "This fixture validates graph and lifecycle projection mechanics only."]
    (out / "seg11_candidate_path_lattice_01.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"checks": result["checks"], "totals": result["path_lattice"]["totals"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
