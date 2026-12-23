"""Non-selecting DAG of candidate spans and unresolved source coverage.

This is a coverage lattice, not a tokenization algorithm or linguistic gold standard.
"""
from collections import defaultdict


VALID_STATES = {"PROPOSED", "ACCEPTED", "REJECTED", "RETRACTED"}
PATH_STATES = {"PROPOSED", "ACCEPTED"}


def _count_paths(length, arcs, allowed_states, include_unknown):
    outgoing = defaultdict(list)
    for arc in arcs:
        if any(state in allowed_states for state in arc["lifecycle_states"]):
            outgoing[arc["start"]].append(arc["end"])
    if include_unknown:
        for offset in range(length):
            outgoing[offset].append(offset + 1)
    counts = [0] * (length + 1)
    counts[length] = 1
    for offset in range(length - 1, -1, -1):
        counts[offset] = sum(counts[end] for end in outgoing[offset])
    return counts[0]


def _overlap(left, right):
    a, b = left["start"], left["end"]
    c, d = right["start"], right["end"]
    if a == c and b == d:
        relation = "EQUAL"
    elif a <= c and b >= d:
        relation = "CONTAINS"
    elif c <= a and d >= b:
        relation = "CONTAINED_BY"
    elif max(a, c) < min(b, d):
        relation = "PARTIAL_OVERLAP"
    else:
        return None
    start, end = max(a, c), min(b, d)
    return {
        "left_occurrence_id": left["occurrence_id"],
        "right_occurrence_id": right["occurrence_id"],
        "relation": relation,
        "left_span": [a, b],
        "right_span": [c, d],
        "intersection_span": [start, end],
        "intersection_surface": left["source_text_snapshot"][start:end],
    }


def build_candidate_path_lattice(occurrences, support_links, source_texts):
    """Build one offset DAG per exact source snapshot without enumerating paths."""
    if not isinstance(source_texts, dict) or any(
        not isinstance(k, str) or not k or not isinstance(v, str) or not v
        for k, v in source_texts.items()
    ):
        raise ValueError("source_texts must map non-empty observation IDs to non-empty exact strings")
    if len(source_texts) != len(set(source_texts)):
        raise ValueError("source observation IDs must be unique")

    sources = dict(sorted(source_texts.items()))
    occurrence_rows = {}
    for raw in occurrences:
        row = dict(raw)
        required = {"occurrence_id", "candidate_id", "observation_id",
                    "source_text_snapshot", "start", "end", "surface"}
        if required - row.keys():
            raise ValueError("candidate occurrence provenance incomplete")
        oid, obs = row["occurrence_id"], row["observation_id"]
        if not isinstance(oid, str) or not oid or oid in occurrence_rows:
            raise ValueError("occurrence IDs must be unique and non-empty")
        if obs not in sources or row["source_text_snapshot"] != sources[obs]:
            raise ValueError("occurrence must match an exact supplied source snapshot")
        start, end = row["start"], row["end"]
        if type(start) is not int or type(end) is not int or not 0 <= start < end <= len(sources[obs]):
            raise ValueError("invalid Unicode code-point half-open span")
        if sources[obs][start:end] != row["surface"]:
            raise ValueError("candidate surface does not match exact source offsets")
        if not isinstance(row["candidate_id"], str) or not row["candidate_id"]:
            raise ValueError("candidate identity required")
        occurrence_rows[oid] = row

    links_by_occurrence = defaultdict(list)
    link_ids = set()
    for raw in support_links:
        link = dict(raw)
        required = {"link_id", "candidate_id", "occurrence_id", "lifecycle_state"}
        if required - link.keys():
            raise ValueError("support link lifecycle fields incomplete")
        lid, oid = link["link_id"], link["occurrence_id"]
        if not isinstance(lid, str) or not lid or lid in link_ids:
            raise ValueError("support link IDs must be unique and non-empty")
        link_ids.add(lid)
        if oid not in occurrence_rows or link["candidate_id"] != occurrence_rows[oid]["candidate_id"]:
            raise ValueError("support link does not match a known candidate occurrence")
        if link["lifecycle_state"] not in VALID_STATES:
            raise ValueError("unsupported support-link lifecycle state")
        links_by_occurrence[oid].append(link)

    if set(links_by_occurrence) != set(occurrence_rows):
        raise ValueError("every candidate occurrence must have at least one support link")

    by_source = defaultdict(list)
    for oid, row in occurrence_rows.items():
        links = sorted(links_by_occurrence[oid], key=lambda x: x["link_id"])
        states = sorted({x["lifecycle_state"] for x in links})
        by_source[row["observation_id"]].append({
            "arc_id": oid,
            "occurrence_id": oid,
            "candidate_id": row["candidate_id"],
            "start": row["start"],
            "end": row["end"],
            "surface": row["surface"],
            "lifecycle_states": states,
            "support_link_ids": [x["link_id"] for x in links],
            "support_link_revisions": {x["link_id"]: x.get("revision", 0) for x in links},
            "eligible_in_proposed_or_accepted_lattice": any(x in PATH_STATES for x in states),
            "eligible_in_accepted_only_lattice": "ACCEPTED" in states,
            "source_text_snapshot": row["source_text_snapshot"],
            "source_text_digest": row.get("source_text_digest"),
            "event_id": row.get("event_id"),
            "source_node_id": row.get("source_node_id"),
            "timestamp": row.get("timestamp"),
            "context": row.get("context"),
            "coordinate_system": "UNICODE_CODEPOINT_ZERO_BASED_HALF_OPEN",
        })

    lattices = []
    all_overlaps = []
    for obs, source in sources.items():
        arcs = sorted(by_source.get(obs, []), key=lambda x: (x["start"], x["end"], x["candidate_id"], x["occurrence_id"]))
        overlaps = []
        for index, left in enumerate(arcs):
            for right in arcs[index + 1:]:
                pair = _overlap(left, right)
                if pair is not None:
                    overlaps.append(pair)
        all_overlaps.extend(dict(pair, observation_id=obs) for pair in overlaps)

        vertices = list(range(len(source) + 1))
        unresolved_edges = [
            {"edge_id": f"unresolved:{obs}:{i}", "start": i, "end": i + 1,
             "surface": source[i:i + 1], "edge_type": "UNRESOLVED_SOURCE_COVERAGE",
             "token_claim": False}
            for i in range(len(source))
        ]
        lattices.append({
            "observation_id": obs,
            "source_text_snapshot": source,
            "coordinate_system": "UNICODE_CODEPOINT_ZERO_BASED_HALF_OPEN",
            "vertices": vertices,
            "candidate_arcs": arcs,
            "unresolved_coverage_edges": unresolved_edges,
            "overlap_relations": overlaps,
            "path_counts": {
                "complete_candidate_paths_accepted_only": _count_paths(len(source), arcs, {"ACCEPTED"}, False),
                "complete_candidate_paths_proposed_or_accepted": _count_paths(len(source), arcs, PATH_STATES, False),
                "complete_coverage_paths_with_unresolved_edges": _count_paths(len(source), arcs, PATH_STATES, True),
                "complete_coverage_paths_accepted_only_with_unresolved_edges": _count_paths(len(source), arcs, {"ACCEPTED"}, True),
            },
            "path_enumeration": "NOT_PERFORMED_DYNAMIC_PROGRAMMING_COUNTS_ONLY",
            "selection": "NONE_NO_WINNER_NO_PREFERRED_PATH",
        })

    invariants = {
        "all_occurrences_preserved": len(occurrence_rows) == len(occurrences),
        "all_support_links_preserved": len(link_ids) == len(support_links),
        "all_candidate_arcs_match_exact_source": all(
            x["source_text_snapshot"][x["start"]:x["end"]] == x["surface"]
            for lattice in lattices for x in lattice["candidate_arcs"]),
        "rejected_and_retracted_links_not_path_eligible": all(
            not x["eligible_in_proposed_or_accepted_lattice"]
            for lattice in lattices for x in lattice["candidate_arcs"]
            if set(x["lifecycle_states"]) <= {"REJECTED", "RETRACTED"}),
        "unknown_coverage_edges_make_no_token_claim": all(
            not edge["token_claim"] for lattice in lattices for edge in lattice["unresolved_coverage_edges"]),
        "overlap_does_not_deduplicate_occurrences": len(occurrence_rows) == len(occurrences),
        "no_path_is_selected": all(x["selection"] == "NONE_NO_WINNER_NO_PREFERRED_PATH" for x in lattices),
        "paths_are_counted_not_enumerated": all(
            x["path_enumeration"] == "NOT_PERFORMED_DYNAMIC_PROGRAMMING_COUNTS_ONLY" for x in lattices),
    }
    return {
        "schema": "NCA-SEG11-CANDIDATE-PATH-LATTICE-01",
        "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "lattices": lattices,
        "overlap_relations": all_overlaps,
        "totals": {
            "source_count": len(sources),
            "occurrence_count": len(occurrence_rows),
            "support_link_count": len(link_ids),
            "overlap_relation_count": len(all_overlaps),
            "candidate_arc_count": sum(len(x["candidate_arcs"]) for x in lattices),
            "unresolved_coverage_edge_count": sum(len(x["unresolved_coverage_edges"]) for x in lattices),
        },
        "invariants": invariants,
        "claim_boundary": "CANDIDATE_COVERAGE_LATTICE_ONLY_NOT_LINGUISTIC_SEGMENTATION_VALIDITY",
    }
