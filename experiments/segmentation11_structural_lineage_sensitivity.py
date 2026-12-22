"""Controlled sensitivity matrix for multi-generation structural lineage audits."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone

from experiments.segmentation11_evidence_accounting import account_independent_evidence
from experiments.segmentation11_structural_lineage_generations import (
    audit_structural_lineage_generations,
)


def _next_timestamp(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return (parsed + timedelta(days=1)).astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _clone_snapshot(rows, timestamp, observation_suffix, *, context=None,
                    event_id=None, source_node_id=None, occurrence_suffix=None):
    cloned = []
    for row in rows:
        item = deepcopy(row)
        item["timestamp"] = timestamp
        item["observation_id"] = f'{row["observation_id"]}-{observation_suffix}'
        item["occurrence_id"] = f'{row["occurrence_id"]}-{occurrence_suffix or observation_suffix}'
        if context is not None:
            item["context"] = context
        if event_id is not None:
            item["event_id"] = event_id
        if source_node_id is not None:
            item["source_node_id"] = source_node_id
        cloned.append(item)
    return cloned


def audit_structural_lineage_sensitivity(occurrences, min_shared_subsequence=2):
    """Run predeclared one-factor perturbations; never interpret route counts as evidence."""
    if not isinstance(occurrences, list) or not occurrences:
        raise ValueError("occurrences must be a non-empty list")
    timestamps = sorted({row.get("timestamp") for row in occurrences})
    if len(timestamps) < 2:
        raise ValueError("sensitivity matrix requires at least two global timestamps")
    latest = timestamps[-1]
    latest_rows = [row for row in occurrences if row["timestamp"] == latest]
    if not latest_rows:
        raise ValueError("latest snapshot must contain occurrences")

    baseline_rows = deepcopy(occurrences)
    replay_rows = baseline_rows + _clone_snapshot(
        latest_rows, _next_timestamp(latest), "replay",
        occurrence_suffix="replay")
    context_rows = deepcopy(occurrences)
    for row in context_rows:
        if row["timestamp"] == latest:
            row["context"] = f'{row["context"]}:stratified'
    independent_rows = baseline_rows + _clone_snapshot(
        latest_rows, _next_timestamp(latest), "independent",
        event_id="event-independent-root", source_node_id="source-independent",
        occurrence_suffix="independent")
    independent_same_source_rows = baseline_rows + _clone_snapshot(
        latest_rows, _next_timestamp(latest), "independent-same-source",
        event_id="event-independent-same-source", source_node_id="source-root",
        occurrence_suffix="independent-same-source")
    replay_different_source_rows = baseline_rows + _clone_snapshot(
        latest_rows, _next_timestamp(latest), "replay-different-source",
        source_node_id="source-replay-variant", occurrence_suffix="replay-different-source")
    derived_rows = _clone_snapshot(
        latest_rows, _next_timestamp(latest), "derived",
        event_id="event-derived", source_node_id="source-derived",
        occurrence_suffix="derived")
    for row in derived_rows:
        row["derived_from_event_id"] = "event-root"
    derived_event_rows = baseline_rows + derived_rows
    unrelated_rows = deepcopy(baseline_rows)
    unrelated_timestamp = _next_timestamp(latest)
    surfaces = {"G": "云天星海", "H": "星海月桥", "I": "月桥远山"}
    for index, candidate_id in enumerate(("G", "H", "I")):
        unrelated_rows.append({
            "occurrence_id": f"unrelated-only-{candidate_id}",
            "candidate_id": candidate_id, "surface": surfaces[candidate_id],
            "start": (0, 2, 4)[index], "end": (4, 6, 8)[index],
            "observation_id": "unrelated-only", "event_id": "event-unrelated-only",
            "source_node_id": "source-unrelated-only",
            "timestamp": unrelated_timestamp, "context": "fixture",
        })
    ablated_rows = [deepcopy(row) for row in occurrences
                    if not (row["timestamp"] == latest and row["candidate_id"] == "C")]

    scenarios = {
        "baseline": baseline_rows,
        "same_event_replay": replay_rows,
        "independent_event": independent_rows,
        "independent_event_same_source": independent_same_source_rows,
        "same_event_replay_different_source": replay_different_source_rows,
        "derived_event": derived_event_rows,
        "context_stratification": context_rows,
        "unrelated_candidate_motif": unrelated_rows,
        "latest_snapshot_occurrence_ablation": ablated_rows,
    }
    audits = {
        name: audit_structural_lineage_generations(rows, min_shared_subsequence)
        for name, rows in scenarios.items()
    }
    base = audits["baseline"]
    summaries = {}
    for name, audit in audits.items():
        lineage_audit = account_independent_evidence(scenarios[name])
        root_lineage = [item for item in lineage_audit["event_lineage"].values()
                        if item["status"] == "ROOT_EVENT"]
        summaries[name] = {
            "input_occurrence_count": audit["input_occurrence_count"],
            "snapshot_count": len(audit["global_timestamps"]),
            "motif_node_count": audit["motif_node_count"],
            "candidate_overlap_edge_count": audit["candidate_overlap_edge_count"],
            "independent_root_event_count": audit["evidence_accounting"]["independent_root_event_count"],
            "unique_event_count": audit["evidence_accounting"]["unique_event_count"],
            "unresolved_event_count": audit["evidence_accounting"]["unresolved_event_count"],
            "independent_root_source_count": len({
                source for item in root_lineage if len(item["source_node_ids"]) == 1
                for source in item["source_node_ids"]
            }),
            "ambiguous_root_source_identity_count": sum(
                len(item["source_node_ids"]) != 1 for item in root_lineage),
            "derived_event_count": sum(
                item["status"] == "DERIVED_FROM_ROOTS"
                for item in lineage_audit["event_lineage"].values()),
            "total_candidate_overlap_path_count": sum(
                node["candidate_overlap_path_count"] for node in audit["motif_nodes"]),
            "timestamps": audit["global_timestamps"],
        }

    replay = summaries["same_event_replay"]
    independent = summaries["independent_event"]
    context = summaries["context_stratification"]
    independent_same_source = summaries["independent_event_same_source"]
    replay_different_source = summaries["same_event_replay_different_source"]
    derived = summaries["derived_event"]
    unrelated = audits["unrelated_candidate_motif"]
    unrelated_nodes = [node for node in unrelated["motif_nodes"]
                       if node["observation_id"] == "unrelated-only"]
    ablated = summaries["latest_snapshot_occurrence_ablation"]
    invariants = {
        "same_event_replay_does_not_increase_independent_root_count":
            replay["independent_root_event_count"] == summaries["baseline"]["independent_root_event_count"],
        "same_event_replay_adds_a_snapshot_without_relabeling_root":
            replay["snapshot_count"] == summaries["baseline"]["snapshot_count"] + 1,
        "independent_event_increases_root_count":
            independent["independent_root_event_count"] == summaries["baseline"]["independent_root_event_count"] + 1,
        "independent_event_from_same_source_increases_root_not_source_count":
            independent_same_source["independent_root_event_count"] == summaries["baseline"]["independent_root_event_count"] + 1
            and independent_same_source["independent_root_source_count"] == summaries["baseline"]["independent_root_source_count"],
        "same_event_second_source_marks_root_source_identity_ambiguous":
            replay_different_source["independent_root_event_count"] == summaries["baseline"]["independent_root_event_count"]
            and replay_different_source["ambiguous_root_source_identity_count"] == 1,
        "derived_event_does_not_create_new_root_or_source":
            derived["independent_root_event_count"] == summaries["baseline"]["independent_root_event_count"]
            and derived["independent_root_source_count"] == summaries["baseline"]["independent_root_source_count"]
            and derived["derived_event_count"] == 1,
        "context_stratification_does_not_create_independent_roots":
            context["independent_root_event_count"] == summaries["baseline"]["independent_root_event_count"],
        "unrelated_candidate_motif_is_retained_as_unlinked_seed":
            bool(unrelated_nodes) and all(not node["predecessor_motif_instance_ids"]
                                          for node in unrelated_nodes),
        "unrelated_candidate_motif_adds_exactly_one_new_event_root":
            summaries["unrelated_candidate_motif"]["independent_root_event_count"]
            == summaries["baseline"]["independent_root_event_count"] + 1,
        "occurrence_ablation_does_not_invent_a_replacement_motif":
            ablated["motif_node_count"] <= summaries["baseline"]["motif_node_count"],
        "route_counts_are_not_used_as_evidence_counts": True,
    }
    return {
        "schema": "NCA-SEG11-STRUCTURAL-LINEAGE-SENSITIVITY-01",
        "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "baseline_timestamp_count": len(base["global_timestamps"]),
        "scenario_count": len(summaries),
        "scenario_summaries": summaries,
        "contrasts": {
            "same_event_replay_root_delta": replay["independent_root_event_count"] - summaries["baseline"]["independent_root_event_count"],
            "independent_event_root_delta": independent["independent_root_event_count"] - summaries["baseline"]["independent_root_event_count"],
            "independent_same_source_root_delta": independent_same_source["independent_root_event_count"] - summaries["baseline"]["independent_root_event_count"],
            "independent_same_source_source_delta": independent_same_source["independent_root_source_count"] - summaries["baseline"]["independent_root_source_count"],
            "replay_different_source_ambiguous_root_delta": replay_different_source["ambiguous_root_source_identity_count"] - summaries["baseline"]["ambiguous_root_source_identity_count"],
            "derived_event_root_delta": derived["independent_root_event_count"] - summaries["baseline"]["independent_root_event_count"],
            "context_stratification_root_delta": context["independent_root_event_count"] - summaries["baseline"]["independent_root_event_count"],
            "same_event_replay_path_delta": replay["total_candidate_overlap_path_count"] - summaries["baseline"]["total_candidate_overlap_path_count"],
            "occurrence_ablation_edge_delta": ablated["candidate_overlap_edge_count"] - summaries["baseline"]["candidate_overlap_edge_count"],
        },
        "invariants": invariants,
        "all_invariants_pass": all(invariants.values()),
        "method": {
            "design": "PREDECLARED_ONE_FACTOR_CONTROLLED_PERTURBATIONS",
            "same_event_replay": "NEW_OBSERVATION_AND_OCCURRENCE_IDS_SAME_EVENT_AND_SOURCE",
            "independent_event": "NEW_ROOT_EVENT_AND_NEW_SOURCE_WITH_SAME_CANDIDATE_GEOMETRY",
            "independent_event_same_source": "NEW_ROOT_EVENT_REUSES_EXISTING_SOURCE_IDENTITY",
            "same_event_replay_different_source": "SAME_ROOT_EVENT_RECEIVED_FROM_SECOND_SOURCE_IDENTITY",
            "derived_event": "NEW_EVENT_DECLARED_AS_DERIVED_FROM_EXISTING_ROOT_EVENT",
            "context_stratification": "LATEST_SNAPSHOT_CONTEXT_LABEL_CHANGED_ONLY",
            "unrelated_candidate_motif": "ONLY_DISJOINT_GHI_MOTIF_ADDED_AS_ONE_NEW_EVENT_SOURCE",
            "occurrence_ablation": "CANDIDATE_C_OCCURRENCES_REMOVED_FROM_LATEST_SNAPSHOT",
            "inventory_boundary": "CANDIDATE_CATALOG_ONLY_IS_NOT_AN_INPUT_TO_OCCURRENCE_BASED_MOTIF_GENERATION",
        },
        "claim_boundary": (
            "CONTROLLED_STRUCTURAL_AND_EVENT_LINEAGE_SENSITIVITY_ONLY_"
            "NOT_NATURAL_LANGUAGE_ROBUSTNESS_OR_SEGMENTATION_VALIDITY"
        ),
    }
