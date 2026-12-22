"""Cross-candidate span overlap audit without evidence inflation."""
from collections import Counter


def _relation(a, b):
    if a["start"] == b["start"] and a["end"] == b["end"]:
        return "EQUAL"
    if a["start"] <= b["start"] and a["end"] >= b["end"]:
        return "CONTAINS"
    if b["start"] <= a["start"] and b["end"] >= a["end"]:
        return "CONTAINED_BY"
    if max(a["start"], b["start"]) < min(a["end"], b["end"]):
        return "PARTIAL_OVERLAP"
    return "DISJOINT"


def audit_candidate_span_overlaps(occurrences):
    required = {"occurrence_id", "candidate_id", "event_id", "source_node_id",
                "source_text_snapshot", "span"}
    rows = [dict(x) for x in occurrences]
    ids = set()
    for row in rows:
        if required - row.keys():
            raise ValueError("occurrence provenance fields missing")
        if not isinstance(row["occurrence_id"], str) or not row["occurrence_id"] or row["occurrence_id"] in ids:
            raise ValueError("occurrence IDs must be unique and non-empty")
        ids.add(row["occurrence_id"])
        if not all(isinstance(row[k], str) and row[k] for k in ("candidate_id", "event_id", "source_node_id", "source_text_snapshot")):
            raise ValueError("candidate, event, source and snapshot identities must be non-empty")
        span = row["span"]
        if not isinstance(span, dict) or set(span) != {"coordinate_system", "start", "end"} or span["coordinate_system"] != "UNICODE_CODEPOINT":
            raise ValueError("explicit Unicode code-point span required")
        a, b = span["start"], span["end"]
        if type(a) is not int or type(b) is not int or a < 0 or b <= a or b > len(row["source_text_snapshot"]):
            raise ValueError("invalid source span")
    groups = {}
    for row in rows:
        key = (row["event_id"], row["source_node_id"], row["source_text_snapshot"])
        groups.setdefault(key, []).append(row)
    pairs = []
    for key, group in sorted(groups.items(), key=lambda x: x[0]):
        ordered = sorted(group, key=lambda x: (x["span"]["start"], x["span"]["end"], x["candidate_id"], x["occurrence_id"]))
        for i, left in enumerate(ordered):
            for right in ordered[i + 1:]:
                if left["candidate_id"] == right["candidate_id"]:
                    continue
                a, b = left["span"], right["span"]
                rel = _relation(a, b)
                if rel == "DISJOINT":
                    continue
                start, end = max(a["start"], b["start"]), min(a["end"], b["end"])
                pairs.append({"left_occurrence_id": left["occurrence_id"], "left_candidate_id": left["candidate_id"],
                              "right_occurrence_id": right["occurrence_id"], "right_candidate_id": right["candidate_id"],
                              "event_id": key[0], "source_node_id": key[1], "relation": rel,
                              "left_span": [a["start"], a["end"]], "right_span": [b["start"], b["end"]],
                              "intersection_span": [start, end], "intersection_surface": key[2][start:end]})
    counts = Counter(x["relation"] for x in pairs)
    return {"schema": "NCA-SEG11-CANDIDATE-SPAN-OVERLAP-01",
            "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
            "coordinate_contract": {"system": "UNICODE_CODEPOINT", "origin": 0, "interval": "HALF_OPEN",
                                    "grouping": ["event_id", "source_node_id", "exact_source_text_snapshot"]},
            "overlap_pairs": pairs,
            "totals": {"occurrence_count": len(rows), "candidate_count": len({x["candidate_id"] for x in rows}),
                       "event_identity_count": len({x["event_id"] for x in rows}), "overlap_pair_count": len(pairs),
                       "relation_counts": dict(sorted(counts.items()))},
            "invariants": {"all_occurrences_preserved": len(rows) == len(ids),
                           "only_same_event_source_snapshot_compared": True,
                           "cross_candidate_overlap_is_not_candidate_deduplication": True,
                           "overlap_pairs_do_not_create_occurrences": len(rows) == len(ids),
                           "overlap_pairs_do_not_claim_independent_evidence": True,
                           "disjoint_and_adjacent_spans_not_reported": True},
            "claim_boundary": "STRUCTURAL_SPAN_RELATION_ONLY_NOT_LINGUISTIC_VALIDITY_OR_INDEPENDENT_EVIDENCE"}
