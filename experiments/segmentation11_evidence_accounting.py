"""Evidence accounting kept separate from occurrence archival and graph topology."""
from __future__ import annotations

from collections import defaultdict
from copy import deepcopy


def account_independent_evidence(occurrences: list[dict]) -> dict:
    """Preserve all occurrence rows while accounting support by event lineage.

    Optional derived_from_event_id links copied/derived event records to their
    parent. Missing parents are unresolved and do not count as independent roots.
    Repeated rows with the same event_id remain archived but count as one event.
    """
    required = {"occurrence_id", "candidate_id", "observation_id", "event_id", "source_node_id"}
    rows = []
    occurrence_ids = set()
    event_rows: dict[str, list[dict]] = defaultdict(list)
    parent_by_event: dict[str, str | None] = {}

    for original in occurrences:
        row = deepcopy(original)
        missing = required - row.keys()
        if missing:
            raise ValueError(f"occurrence missing fields: {sorted(missing)}")
        for field in ("occurrence_id", "candidate_id", "observation_id", "event_id", "source_node_id"):
            if not isinstance(row[field], str) or not row[field]:
                raise ValueError(f"{field} must be a non-empty string")
        if row["occurrence_id"] in occurrence_ids:
            raise ValueError("occurrence_id must be unique")
        occurrence_ids.add(row["occurrence_id"])
        parent = row.get("derived_from_event_id") or None
        if parent == row["event_id"]:
            raise ValueError("event cannot derive from itself")
        if row["event_id"] in parent_by_event and parent_by_event[row["event_id"]] != parent:
            raise ValueError("one event_id cannot have conflicting lineage parents")
        parent_by_event[row["event_id"]] = parent
        rows.append(row)
        event_rows[row["event_id"]].append(row)

    roots: dict[str, str | None] = {}
    statuses: dict[str, str] = {}

    def resolve(event_id: str, trail: set[str] | None = None) -> str | None:
        if event_id in roots:
            return roots[event_id]
        trail = set() if trail is None else trail
        if event_id in trail:
            raise ValueError("event lineage cycle detected")
        trail.add(event_id)
        parent = parent_by_event[event_id]
        if parent is None:
            roots[event_id] = event_id
            statuses[event_id] = "ROOT_EVENT"
            return event_id
        if parent not in parent_by_event:
            roots[event_id] = None
            statuses[event_id] = "UNRESOLVED_MISSING_PARENT"
            return None
        root = resolve(parent, trail)
        roots[event_id] = root
        statuses[event_id] = "DERIVED_FROM_ROOT" if root else "UNRESOLVED_ANCESTOR"
        return root

    for event_id in sorted(parent_by_event):
        resolve(event_id)

    lineage = {}
    for event_id in sorted(event_rows):
        group = event_rows[event_id]
        lineage[event_id] = {
            "parent_event_id": parent_by_event[event_id],
            "root_event_id": roots[event_id],
            "status": statuses[event_id],
            "occurrence_ids": sorted(row["occurrence_id"] for row in group),
            "observation_ids": sorted({row["observation_id"] for row in group}),
            "source_node_ids": sorted({row["source_node_id"] for row in group}),
            "candidate_ids": sorted({row["candidate_id"] for row in group}),
        }

    by_candidate: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        by_candidate[row["candidate_id"]].append(row)

    candidate_support = {}
    for candidate_id, group in sorted(by_candidate.items()):
        event_ids = sorted({row["event_id"] for row in group})
        root_ids = sorted({roots[event_id] for event_id in event_ids if roots[event_id] is not None})
        unresolved = sorted(event_id for event_id in event_ids if roots[event_id] is None)
        ambiguous_root_sources = sorted(
            root_id for root_id in root_ids
            if len(lineage[root_id]["source_node_ids"]) != 1
        )
        root_sources = sorted({
            lineage[root_id]["source_node_ids"][0]
            for root_id in root_ids
            if len(lineage[root_id]["source_node_ids"]) == 1
        })
        candidate_support[candidate_id] = {
            "occurrence_count": len(group),
            "unique_event_count": len(event_ids),
            "event_ids": event_ids,
            "independent_root_event_ids": root_ids,
            "independent_root_event_count": len(root_ids),
            "independent_source_node_ids": root_sources,
            "independent_source_node_count": len(root_sources),
            "independent_source_identity_ambiguous_root_event_ids": ambiguous_root_sources,
            "unresolved_event_ids": unresolved,
        }

    return {
        "schema": "NCA-SEG11-INDEPENDENT-EVIDENCE-ACCOUNTING-01",
        "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "archival_policy": "ALL_OCCURRENCES_PRESERVED_NO_ARCHIVE_DEDUPLICATION",
        "independence_policy": "UNIQUE_ROOT_EVENT_LINEAGE_NOT_OCCURRENCE_OR_EDGE_COUNT",
        "occurrences": rows,
        "event_lineage": lineage,
        "candidate_support": candidate_support,
        "totals": {
            "occurrence_count": len(rows),
            "unique_event_count": len(event_rows),
            "independent_root_event_count": sum(status == "ROOT_EVENT" for status in statuses.values()),
            "unresolved_event_count": sum(root is None for root in roots.values()),
        },
        "claim_boundary": "LINEAGE_AWARE_EVIDENCE_ACCOUNTING_ONLY_NOT_LINGUISTIC_VALIDITY",
    }
