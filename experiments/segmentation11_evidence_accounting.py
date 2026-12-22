"""Evidence accounting kept separate from occurrence archival and graph topology."""
from __future__ import annotations

from collections import defaultdict
from copy import deepcopy


def _parents_for(row: dict) -> tuple[str, ...]:
    if "derived_from_event_id" in row and "derived_from_event_ids" in row:
        raise ValueError("use either derived_from_event_id or derived_from_event_ids, not both")
    if "derived_from_event_ids" in row:
        values = row["derived_from_event_ids"]
        if not isinstance(values, list) or any(not isinstance(value, str) or not value for value in values):
            raise ValueError("derived_from_event_ids must be a list of non-empty strings")
        if len(values) != len(set(values)):
            raise ValueError("derived_from_event_ids must not contain duplicates")
        return tuple(sorted(values))
    parent = row.get("derived_from_event_id")
    return (parent,) if parent else ()


def account_independent_evidence(occurrences: list[dict]) -> dict:
    """Preserve occurrences and resolve event roots without inventing source identity.

    Missing source IDs remain explicit unresolved provenance. They never become
    synthetic source IDs and never increase independent-source counts.
    """
    required = {"occurrence_id", "candidate_id", "observation_id", "event_id"}
    rows = []
    occurrence_ids = set()
    event_rows: dict[str, list[dict]] = defaultdict(list)
    parents_by_event: dict[str, tuple[str, ...]] = {}
    conflicting_parent_events: set[str] = set()

    for original in occurrences:
        row = deepcopy(original)
        missing = required - row.keys()
        if missing:
            raise ValueError(f"occurrence missing fields: {sorted(missing)}")
        for field in ("occurrence_id", "candidate_id", "observation_id", "event_id"):
            if not isinstance(row[field], str) or not row[field]:
                raise ValueError(f"{field} must be a non-empty string")
        source = row.get("source_node_id")
        if source is not None and (not isinstance(source, str) or not source):
            raise ValueError("source_node_id must be a non-empty string or null")
        row["source_node_id"] = source
        if row["occurrence_id"] in occurrence_ids:
            raise ValueError("occurrence_id must be unique")
        occurrence_ids.add(row["occurrence_id"])
        parents = _parents_for(row)
        if row["event_id"] in parents:
            raise ValueError("event cannot derive from itself")
        if row["event_id"] in parents_by_event and parents_by_event[row["event_id"]] != parents:
            conflicting_parent_events.add(row["event_id"])
        else:
            parents_by_event.setdefault(row["event_id"], parents)
        rows.append(row)
        event_rows[row["event_id"]].append(row)

    roots_by_event: dict[str, tuple[str, ...]] = {}
    unresolved_by_event: dict[str, bool] = {}
    statuses: dict[str, str] = {}

    cycle_events: set[str] = set()
    visit_state: dict[str, int] = {}
    visit_stack: list[str] = []

    def detect_cycles(event_id: str) -> None:
        state = visit_state.get(event_id, 0)
        if state == 2:
            return
        if state == 1:
            if event_id in visit_stack:
                cycle_events.update(visit_stack[visit_stack.index(event_id):])
            return
        visit_state[event_id] = 1
        visit_stack.append(event_id)
        for parent in parents_by_event[event_id]:
            if parent in parents_by_event:
                detect_cycles(parent)
        visit_stack.pop()
        visit_state[event_id] = 2

    for event_id in sorted(parents_by_event):
        detect_cycles(event_id)

    def resolve(event_id: str) -> tuple[str, ...]:
        if event_id in roots_by_event:
            return roots_by_event[event_id]
        if event_id in conflicting_parent_events:
            roots_by_event[event_id] = ()
            unresolved_by_event[event_id] = True
            statuses[event_id] = "CONFLICTING_PARENT_DECLARATIONS"
            return ()
        if event_id in cycle_events:
            roots_by_event[event_id] = ()
            unresolved_by_event[event_id] = True
            statuses[event_id] = "CYCLIC_LINEAGE"
            return ()
        parents = parents_by_event[event_id]
        if not parents:
            roots_by_event[event_id] = (event_id,)
            unresolved_by_event[event_id] = False
            statuses[event_id] = "ROOT_EVENT"
            return roots_by_event[event_id]

        known_roots = set()
        unresolved = False
        known_unresolved_parent = False
        missing_parent = False
        for parent in parents:
            if parent not in parents_by_event:
                unresolved = True
                missing_parent = True
                continue
            known_roots.update(resolve(parent))
            if unresolved_by_event[parent]:
                unresolved = True
                known_unresolved_parent = True
        roots_by_event[event_id] = tuple(sorted(known_roots))
        unresolved_by_event[event_id] = unresolved
        if unresolved:
            statuses[event_id] = (
                "PARTIALLY_UNRESOLVED_LINEAGE"
                if known_roots or known_unresolved_parent
                else "UNRESOLVED_MISSING_PARENT"
            )
        else:
            statuses[event_id] = "DERIVED_FROM_ROOTS"
        return roots_by_event[event_id]

    for event_id in sorted(parents_by_event):
        resolve(event_id)

    lineage = {}
    for event_id in sorted(event_rows):
        group = event_rows[event_id]
        known_sources = sorted({row["source_node_id"] for row in group if row["source_node_id"] is not None})
        missing_source_occurrences = sorted(row["occurrence_id"] for row in group if row["source_node_id"] is None)
        source_status = (
            "UNRESOLVED_MISSING_SOURCE" if not known_sources else
            "AMBIGUOUS_MULTIPLE_SOURCES" if len(known_sources) > 1 else
            "PARTIALLY_UNRESOLVED_SOURCE" if missing_source_occurrences else
            "KNOWN_SINGLE_SOURCE"
        )
        lineage[event_id] = {
            "parent_event_ids": list(parents_by_event[event_id]),
            "root_event_ids": list(roots_by_event[event_id]),
            "status": statuses[event_id],
            "occurrence_ids": sorted(row["occurrence_id"] for row in group),
            "observation_ids": sorted({row["observation_id"] for row in group}),
            "source_node_ids": known_sources,
            "missing_source_occurrence_ids": missing_source_occurrences,
            "source_identity_status": source_status,
            "candidate_ids": sorted({row["candidate_id"] for row in group}),
        }

    by_candidate: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        by_candidate[row["candidate_id"]].append(row)

    candidate_support = {}
    for candidate_id, group in sorted(by_candidate.items()):
        event_ids = sorted({row["event_id"] for row in group})
        root_ids = sorted({
            root
            for event_id in event_ids
            for root in roots_by_event[event_id]
        })
        unresolved = sorted(event_id for event_id in event_ids if unresolved_by_event[event_id])
        ambiguous_root_sources = sorted(
            root_id for root_id in root_ids
            if lineage[root_id]["source_identity_status"] == "AMBIGUOUS_MULTIPLE_SOURCES"
        )
        unresolved_root_sources = sorted(
            root_id for root_id in root_ids
            if lineage[root_id]["source_identity_status"] in {
                "UNRESOLVED_MISSING_SOURCE", "PARTIALLY_UNRESOLVED_SOURCE"
            }
        )
        root_sources = sorted({
            lineage[root_id]["source_node_ids"][0]
            for root_id in root_ids
            if lineage[root_id]["source_identity_status"] == "KNOWN_SINGLE_SOURCE"
        })
        observed_sources = sorted({row["source_node_id"] for row in group if row["source_node_id"] is not None})
        derived_event_sources = sorted({
            source
            for event_id in event_ids
            if parents_by_event[event_id]
            for source in lineage[event_id]["source_node_ids"]
        })
        candidate_support[candidate_id] = {
            "occurrence_count": len(group),
            "unique_event_count": len(event_ids),
            "event_ids": event_ids,
            "independent_root_event_ids": root_ids,
            "independent_root_event_count": len(root_ids),
            "independent_source_node_ids": root_sources,
            "independent_source_node_count": len(root_sources),
            "observed_source_node_ids": observed_sources,
            "observed_source_node_count": len(observed_sources),
            "derived_event_source_node_ids": derived_event_sources,
            "derived_event_source_node_count": len(derived_event_sources),
            "independent_source_identity_ambiguous_root_event_ids": ambiguous_root_sources,
            "independent_source_identity_unresolved_root_event_ids": unresolved_root_sources,
            "unresolved_event_ids": unresolved,
        }

    return {
        "schema": "NCA-SEG11-INDEPENDENT-EVIDENCE-ACCOUNTING-05",
        "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "archival_policy": "ALL_OCCURRENCES_PRESERVED_NO_ARCHIVE_DEDUPLICATION",
        "independence_policy": "UNIQUE_ROOT_EVENT_LINEAGE_DAG_NOT_OCCURRENCE_OR_EDGE_COUNT",
        "source_identity_policy": "MISSING_OR_AMBIGUOUS_SOURCE_IDENTITY_REMAINS_EXPLICIT_NEVER_SYNTHESIZED",
        "source_count_policy": "ROOT_SOURCE_IDENTITY_SEPARATE_FROM_ALL_OBSERVED_AND_DERIVED_EVENT_SOURCES",
        "occurrences": rows,
        "event_lineage": lineage,
        "candidate_support": candidate_support,
        "totals": {
            "occurrence_count": len(rows),
            "unique_event_count": len(event_rows),
            "independent_root_event_count": sum(status == "ROOT_EVENT" for status in statuses.values()),
            "unresolved_event_count": sum(unresolved_by_event.values()),
            "cyclic_event_count": len(cycle_events),
            "conflicting_parent_declaration_event_count": len(conflicting_parent_events),
            "events_with_unresolved_source_identity_count": sum(
                item["source_identity_status"] in {"UNRESOLVED_MISSING_SOURCE", "PARTIALLY_UNRESOLVED_SOURCE"}
                for item in lineage.values()
            ),
        },
        "claim_boundary": "LINEAGE_AWARE_EVIDENCE_ACCOUNTING_ONLY_NOT_LINGUISTIC_VALIDITY",
    }
