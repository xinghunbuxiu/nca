"""Context distribution of candidate evidence with globally resolved event lineage."""
from collections import defaultdict

from experiments.segmentation11_evidence_accounting import account_independent_evidence


def audit_context_evidence_distribution(occurrences):
    rows = [dict(row) for row in occurrences]
    for row in rows:
        if not isinstance(row.get("context"), str) or not row["context"]:
            raise ValueError("context must be a non-empty string")

    global_audit = account_independent_evidence(rows)
    lineage = global_audit["event_lineage"]
    by_candidate_context = defaultdict(list)
    event_contexts = defaultdict(set)
    candidate_event_contexts = defaultdict(lambda: defaultdict(set))
    candidate_root_contexts = defaultdict(lambda: defaultdict(set))
    candidate_direct_root_contexts = defaultdict(lambda: defaultdict(set))

    for row in rows:
        candidate = row["candidate_id"]
        context = row["context"]
        event = row["event_id"]
        by_candidate_context[(candidate, context)].append(row)
        event_contexts[event].add(context)
        candidate_event_contexts[candidate][event].add(context)
        for root in lineage[event]["root_event_ids"]:
            candidate_root_contexts[candidate][root].add(context)
        if lineage[event]["status"] == "ROOT_EVENT":
            candidate_direct_root_contexts[candidate][event].add(context)

    candidate_ids = sorted({row["candidate_id"] for row in rows})
    context_views = []
    for (candidate, context), group in sorted(by_candidate_context.items()):
        event_ids = sorted({row["event_id"] for row in group})
        root_ids = sorted({root for event in event_ids for root in lineage[event]["root_event_ids"]})
        unresolved = sorted(event for event in event_ids if lineage[event]["status"] in {
            "PARTIALLY_UNRESOLVED_LINEAGE", "UNRESOLVED_MISSING_PARENT"
        })
        ambiguous = sorted(root for root in root_ids if len(lineage[root]["source_node_ids"]) != 1)
        sources = sorted({lineage[root]["source_node_ids"][0] for root in root_ids
                          if len(lineage[root]["source_node_ids"]) == 1})
        direct_roots = sorted(event for event in event_ids if lineage[event]["status"] == "ROOT_EVENT")
        context_views.append({
            "candidate_id": candidate, "context": context,
            "occurrence_count": len(group), "unique_event_count": len(event_ids),
            "event_ids": event_ids, "supporting_root_event_ids": root_ids,
            "supporting_root_event_count": len(root_ids),
            "direct_root_event_ids": direct_roots,
            "direct_root_event_count": len(direct_roots),
            "independent_source_node_ids": sources,
            "independent_source_node_count": len(sources),
            "ambiguous_root_source_event_ids": ambiguous,
            "unresolved_event_ids": unresolved,
        })

    candidate_summaries = []
    for candidate in candidate_ids:
        events = candidate_event_contexts[candidate]
        roots = candidate_root_contexts[candidate]
        direct_roots = candidate_direct_root_contexts[candidate]
        candidate_summaries.append({
            "candidate_id": candidate,
            "context_ids": sorted({ctx for contexts in events.values() for ctx in contexts}),
            "unique_event_count": len(events),
            "independent_root_event_ids": sorted(roots),
            "independent_root_event_count": len(roots),
            "direct_root_context_presence": [
                {"event_id": event, "contexts": sorted(contexts)}
                for event, contexts in sorted(direct_roots.items())
            ],
            "root_support_context_presence": [
                {"root_event_id": root, "contexts": sorted(contexts)}
                for root, contexts in sorted(roots.items())
            ],
            "event_context_presence": [
                {"event_id": event, "contexts": sorted(contexts),
                 "lineage_status": lineage[event]["status"],
                 "root_event_ids": lineage[event]["root_event_ids"]}
                for event, contexts in sorted(events.items())
            ],
        })

    global_root_ids = sorted(event for event, item in lineage.items() if item["status"] == "ROOT_EVENT")
    return {
        "schema": "NCA-SEG11-CONTEXT-EVIDENCE-DISTRIBUTION-01",
        "evidence_class": global_audit["evidence_class"],
        "occurrences": global_audit["occurrences"],
        "global_evidence_totals": global_audit["totals"],
        "candidate_context_views": context_views,
        "candidate_summaries": candidate_summaries,
        "event_context_presence": [
            {"event_id": event, "contexts": sorted(contexts),
             "lineage_status": lineage[event]["status"],
             "root_event_ids": lineage[event]["root_event_ids"]}
            for event, contexts in sorted(event_contexts.items())
        ],
        "global_independent_root_event_ids": global_root_ids,
        "invariants": {
            "all_occurrences_preserved": len(global_audit["occurrences"]) == len(rows),
            "context_projection_uses_global_lineage": True,
            "same_root_in_multiple_contexts_counted_once_globally": True,
            "derived_event_context_does_not_create_new_root": True,
            "source_identity_ambiguity_is_not_source_diversity": True,
        },
        "claim_boundary": "CONTEXT_DISTRIBUTION_AND_GLOBAL_LINEAGE_ACCOUNTING_ONLY_NOT_LINGUISTIC_VALIDITY",
    }
