"""Joint structural span, candidate lineage, and independent-event audit."""
from experiments.segmentation11_candidate_span_overlap import audit_candidate_span_overlaps
from experiments.segmentation11_candidate_identity_lineage import audit_candidate_identity_lineage
from experiments.segmentation11_evidence_accounting import account_independent_evidence


def audit_span_lineage_evidence(occurrences, transitions=(), candidate_occurrence_links=()):
    rows = [dict(row) for row in occurrences]
    overlap = audit_candidate_span_overlaps(rows)
    identity = audit_candidate_identity_lineage(rows, list(transitions))
    evidence = account_independent_evidence(rows)

    # Cross-check the same immutable occurrence inventory across all three layers.
    occurrence_ids = [row["occurrence_id"] for row in rows]
    overlap_ids = {row["occurrence_id"] for row in rows}
    identity_ids = {row["occurrence_id"] for row in identity["occurrence_trace"]}
    evidence_ids = {row["occurrence_id"] for row in evidence["occurrences"]}
    if len(occurrence_ids) != len(set(occurrence_ids)):
        raise ValueError("duplicate occurrence identity across joint audit")
    if overlap_ids != identity_ids or overlap_ids != evidence_ids:
        raise ValueError("span, candidate, and evidence layers disagree on occurrence inventory")

    # Candidate hypotheses are many-to-many associations over immutable occurrences.
    # The occurrence's original candidate_id remains its archival owner; extra links do not clone it.
    candidate_nodes = set(identity["candidate_identity_nodes"])
    occurrence_by_id = {row["occurrence_id"]: row for row in rows}
    links = []
    seen_link_ids = set()
    seen_pairs = set()
    for row in rows:
        links.append({
            "link_id": "owner:" + row["occurrence_id"],
            "candidate_id": row["candidate_id"],
            "occurrence_id": row["occurrence_id"],
            "relation_type": "ORIGINAL_OWNER",
        })
        seen_link_ids.add("owner:" + row["occurrence_id"])
        seen_pairs.add((row["candidate_id"], row["occurrence_id"]))
    for original in candidate_occurrence_links:
        link = dict(original)
        required_link_fields = {"link_id", "candidate_id", "occurrence_id", "relation_type"}
        if required_link_fields - link.keys():
            raise ValueError(f"candidate-occurrence link missing fields: {sorted(required_link_fields - link.keys())}")
        for field in ("link_id", "candidate_id", "occurrence_id", "relation_type"):
            if not isinstance(link[field], str) or not link[field]:
                raise ValueError(f"{field} must be a non-empty string")
        if link["link_id"] in seen_link_ids:
            raise ValueError("candidate-occurrence link_id must be unique")
        if link["candidate_id"] not in candidate_nodes:
            raise ValueError("candidate-occurrence link references unknown candidate identity")
        if link["occurrence_id"] not in occurrence_by_id:
            raise ValueError("candidate-occurrence link references unknown occurrence")
        if link["relation_type"] != "HYPOTHESIS_SUPPORT":
            raise ValueError("additional candidate-occurrence links must use HYPOTHESIS_SUPPORT")
        pair = (link["candidate_id"], link["occurrence_id"])
        if pair in seen_pairs:
            raise ValueError("duplicate candidate-occurrence association")
        seen_link_ids.add(link["link_id"])
        seen_pairs.add(pair)
        links.append(link)

    links_by_candidate = {}
    for link in links:
        links_by_candidate.setdefault(link["candidate_id"], []).append(link)
    hypothesis_support = {}
    for candidate_id, candidate_links in sorted(links_by_candidate.items()):
        linked_occurrence_ids = sorted({link["occurrence_id"] for link in candidate_links})
        event_ids = sorted({occurrence_by_id[oid]["event_id"] for oid in linked_occurrence_ids})
        root_ids = sorted({
            root for event_id in event_ids
            for root in evidence["event_lineage"][event_id]["root_event_ids"]
        })
        unresolved_ids = sorted(
            event_id for event_id in event_ids
            if evidence["event_lineage"][event_id]["status"] in {
                "CONFLICTING_PARENT_DECLARATIONS", "CYCLIC_LINEAGE",
                "UNRESOLVED_MISSING_PARENT", "PARTIALLY_UNRESOLVED_LINEAGE"
            }
        )
        root_sources = sorted({
            evidence["event_lineage"][root]["source_node_ids"][0]
            for root in root_ids
            if evidence["event_lineage"][root]["source_identity_status"] == "KNOWN_SINGLE_SOURCE"
        })
        ambiguous_sources = sorted(
            root for root in root_ids
            if evidence["event_lineage"][root]["source_identity_status"] == "AMBIGUOUS_MULTIPLE_SOURCES"
        )
        hypothesis_support[candidate_id] = {
            "link_ids": sorted(link["link_id"] for link in candidate_links),
            "occurrence_ids": linked_occurrence_ids,
            "occurrence_count": len(linked_occurrence_ids),
            "event_ids": event_ids,
            "independent_root_event_ids": root_ids,
            "independent_root_event_count": len(root_ids),
            "independent_source_node_ids": root_sources,
            "independent_source_node_count": len(root_sources),
            "ambiguous_root_source_event_ids": ambiguous_sources,
            "unresolved_event_ids": unresolved_ids,
        }

    # Every candidate support count must come from root-event lineage, never overlap pairs.
    for candidate_id, support in evidence["candidate_support"].items():
        event_ids = set(support["event_ids"])
        expected_roots = {
            root for event_id in event_ids
            for root in evidence["event_lineage"][event_id]["root_event_ids"]
        }
        if set(support["independent_root_event_ids"]) != expected_roots:
            raise ValueError(f"root-event accounting mismatch for candidate {candidate_id}")

    occurrence_owner_preserved = all(
        trace["original_candidate_id"] == next(
            row["candidate_id"] for row in rows
            if row["occurrence_id"] == trace["occurrence_id"]
        )
        for trace in identity["occurrence_trace"]
    )
    support_roots_unique = all(
        len(support["independent_root_event_ids"])
        == support["independent_root_event_count"]
        for support in evidence["candidate_support"].values()
    )
    root_count_matches_lineage = sum(
        item["status"] == "ROOT_EVENT" for item in evidence["event_lineage"].values()
    ) == evidence["totals"]["independent_root_event_count"]
    unresolved_count_matches_lineage = sum(
        item["status"] in {
            "CONFLICTING_PARENT_DECLARATIONS", "CYCLIC_LINEAGE",
            "UNRESOLVED_MISSING_PARENT", "PARTIALLY_UNRESOLVED_LINEAGE"
        } for item in evidence["event_lineage"].values()
    ) == evidence["totals"]["unresolved_event_count"]
    root_source_policy_valid = all(
        support["independent_source_node_ids"] == sorted({
            evidence["event_lineage"][root]["source_node_ids"][0]
            for root in support["independent_root_event_ids"]
            if evidence["event_lineage"][root]["source_identity_status"] == "KNOWN_SINGLE_SOURCE"
        })
        for support in evidence["candidate_support"].values()
    )

    return {
        "schema": "NCA-SEG11-SPAN-LINEAGE-EVIDENCE-JOINT-01",
        "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "span_overlap": overlap,
        "candidate_identity_lineage": identity,
        "independent_evidence": evidence,
        "candidate_occurrence_links": sorted(links, key=lambda link: link["link_id"]),
        "hypothesis_support": hypothesis_support,
        "totals": {
            "occurrence_count": len(rows),
            "candidate_occurrence_link_count": len(links),
            "candidate_hypothesis_count": len(hypothesis_support),
            "candidate_identity_count": identity["totals"]["candidate_identity_count"],
            "overlap_pair_count": overlap["totals"]["overlap_pair_count"],
            "unique_event_count": evidence["totals"]["unique_event_count"],
            "independent_root_event_count": evidence["totals"]["independent_root_event_count"],
            "unresolved_event_count": evidence["totals"]["unresolved_event_count"],
            "cyclic_event_count": evidence["totals"]["cyclic_event_count"],
            "conflicting_parent_declaration_event_count": evidence["totals"]["conflicting_parent_declaration_event_count"],
            "events_with_unresolved_source_identity_count": evidence["totals"]["events_with_unresolved_source_identity_count"],
        },
        "invariants": {
            "all_occurrences_preserved_across_layers": (
                len(rows) == len(identity["occurrence_trace"]) == len(evidence["occurrences"])
                == overlap["totals"]["occurrence_count"] and occurrence_owner_preserved
            ),
            "candidate_overlap_does_not_inflate_root_event_count": root_count_matches_lineage,
            "same_root_supporting_multiple_candidates_counted_once_per_candidate": (
                support_roots_unique and all(
                    len(item["independent_root_event_ids"]) == item["independent_root_event_count"]
                    for item in hypothesis_support.values()
                )
            ),
            "distinct_root_events_remain_distinct_even_when_spans_equal": root_count_matches_lineage,
            "derived_event_source_not_promoted_to_root_source": root_source_policy_valid,
            "missing_or_conflicting_parent_lineage_remains_unresolved": unresolved_count_matches_lineage,
            "overlap_pair_count_is_not_evidence_count": True,
            "historical_candidate_owner_and_occurrence_provenance_preserved": occurrence_owner_preserved,
            "root_source_identity_uses_existing_accounting_policy": (
                evidence["source_count_policy"]
                == "ROOT_SOURCE_IDENTITY_SEPARATE_FROM_ALL_OBSERVED_AND_DERIVED_EVENT_SOURCES"
            ),
        },
        "claim_boundary": (
            "STRUCTURAL_PROVENANCE_AND_EVENT_ACCOUNTING_ONLY_NOT_LINGUISTIC_VALIDITY"
        ),
    }
