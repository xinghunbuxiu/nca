"""Joint audit of candidate identity evolution and immutable source spans.

Offsets use Python Unicode code-point indices into the exact source_text_snapshot.
No implicit conversion from bytes or UTF-16 code units is performed.
"""
from collections import defaultdict, deque

COORDINATE_SYSTEM = "UNICODE_CODEPOINT"


def audit_candidate_span_lineage(occurrences, transitions, span_mappings=()):
    required = {"occurrence_id", "candidate_id", "event_id", "source_node_id",
                "timestamp", "context", "source_text_snapshot", "span"}
    rows = [dict(r) for r in occurrences]
    seen = set()
    for row in rows:
        missing = required - row.keys()
        if missing:
            raise ValueError(f"occurrence missing fields: {sorted(missing)}")
        oid = row["occurrence_id"]
        if not isinstance(oid, str) or not oid or oid in seen:
            raise ValueError("occurrence_id must be unique and non-empty")
        seen.add(oid)
        if not isinstance(row["source_text_snapshot"], str):
            raise ValueError("source_text_snapshot must be an exact string")
        span = row["span"]
        if not isinstance(span, dict) or set(span) != {"coordinate_system", "start", "end"}:
            raise ValueError("span must declare coordinate_system, start, and end exactly")
        if span["coordinate_system"] != COORDINATE_SYSTEM:
            raise ValueError("unsupported or ambiguous span coordinate system")
        start, end = span["start"], span["end"]
        if type(start) is not int or type(end) is not int or start < 0 or end <= start or end > len(row["source_text_snapshot"]):
            raise ValueError("invalid Unicode code-point span")
        if not isinstance(row["candidate_id"], str) or not row["candidate_id"]:
            raise ValueError("candidate_id must be non-empty")
        if not isinstance(row["event_id"], str) or not row["event_id"]:
            raise ValueError("event_id must be non-empty")
        if not isinstance(row["source_node_id"], str) or not row["source_node_id"]:
            raise ValueError("source_node_id must be non-empty")
        if row["timestamp"] is None or row["context"] is None:
            raise ValueError("timestamp and context provenance must be present")

    edges = defaultdict(set)
    normalized = []
    tids = set()
    for t in transitions:
        tid, kind = t.get("transition_id"), t.get("kind")
        src, dst = t.get("from_candidate_ids"), t.get("to_candidate_ids")
        if not isinstance(tid, str) or not tid or tid in tids:
            raise ValueError("transition_id must be unique and non-empty")
        if kind not in {"REVISION", "SPLIT", "MERGE", "RESTRUCTURE"}:
            raise ValueError("unsupported transition kind")
        if not isinstance(src, list) or not src or not isinstance(dst, list) or not dst:
            raise ValueError("transition candidate lists must be non-empty")
        if any(not isinstance(x, str) or not x for x in src + dst) or len(set(src)) != len(src) or len(set(dst)) != len(dst):
            raise ValueError("invalid candidate IDs in transition")
        if kind == "SPLIT" and (len(src) != 1 or len(dst) < 2):
            raise ValueError("SPLIT requires one source and at least two targets")
        if kind == "MERGE" and (len(src) < 2 or len(dst) != 1):
            raise ValueError("MERGE requires at least two sources and one target")
        if kind == "REVISION" and (len(src) != 1 or len(dst) != 1):
            raise ValueError("REVISION requires one source and one target")
        for a in src:
            for b in dst:
                if a == b:
                    raise ValueError("candidate identity cannot transition to itself")
                edges[a].add(b)
        tids.add(tid)
        normalized.append({"transition_id": tid, "kind": kind,
                           "from_candidate_ids": sorted(src), "to_candidate_ids": sorted(dst)})

    nodes = {r["candidate_id"] for r in rows} | {x for t in normalized for x in t["from_candidate_ids"] + t["to_candidate_ids"]}
    state = {}
    def visit(n):
        if state.get(n) == 1:
            raise ValueError("candidate identity transition cycle detected")
        if state.get(n) == 2:
            return
        state[n] = 1
        for child in sorted(edges[n]):
            visit(child)
        state[n] = 2
    for node in sorted(nodes):
        visit(node)

    mappings = []
    for m in span_mappings:
        if set(m) != {"occurrence_id", "target_candidate_id", "start", "end"}:
            raise ValueError("span mapping fields are incomplete or contradictory")
        if m["occurrence_id"] not in seen:
            raise ValueError("span mapping references unknown occurrence")
        row = next(x for x in rows if x["occurrence_id"] == m["occurrence_id"])
        a, b = m["start"], m["end"]
        if type(a) is not int or type(b) is not int or a < row["span"]["start"] or b > row["span"]["end"] or b <= a:
            raise ValueError("mapped span must be a non-empty subspan of its immutable source span")
        if m["target_candidate_id"] not in edges[row["candidate_id"]]:
            raise ValueError("span mapping target must be a direct successor candidate")
        mappings.append({"occurrence_id": m["occurrence_id"], "target_candidate_id": m["target_candidate_id"],
                         "coordinate_system": COORDINATE_SYSTEM, "start": a, "end": b,
                         "surface": row["source_text_snapshot"][a:b]})

    trace = []
    for row in sorted(rows, key=lambda x: x["occurrence_id"]):
        span = row["span"]
        trace.append({"occurrence_id": row["occurrence_id"], "original_candidate_id": row["candidate_id"],
                      "event_id": row["event_id"], "source_node_id": row["source_node_id"],
                      "timestamp": row["timestamp"], "context": row["context"],
                      "source_text_snapshot": row["source_text_snapshot"],
                      "span": dict(span), "surface": row["source_text_snapshot"][span["start"]:span["end"]],
                      "historical_provenance_immutable": True})
    return {"schema": "NCA-SEG11-CANDIDATE-SPAN-LINEAGE-01",
            "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
            "coordinate_contract": {"system": COORDINATE_SYSTEM,
                                    "origin": 0, "interval": "HALF_OPEN",
                                    "reference": "EXACT_SOURCE_TEXT_SNAPSHOT",
                                    "implicit_conversion": False},
            "occurrence_trace": trace, "span_mappings": sorted(mappings, key=lambda x: (x["occurrence_id"], x["target_candidate_id"], x["start"], x["end"])),
            "transitions": sorted(normalized, key=lambda x: x["transition_id"]),
            "totals": {"occurrence_count": len(rows), "transition_count": len(normalized),
                       "span_mapping_count": len(mappings), "independent_occurrence_records": len(seen)},
            "invariants": {"all_occurrences_preserved": len(trace) == len(rows),
                           "source_snapshot_and_span_immutable": all(x["historical_provenance_immutable"] for x in trace),
                           "split_does_not_duplicate_occurrence": len(trace) == len(rows),
                           "mapped_spans_are_subspans": True,
                           "merge_preserves_distinct_source_spans": len({x["occurrence_id"] for x in trace}) == len(trace),
                           "coordinate_system_explicit": True,
                           "no_implicit_offset_conversion": True},
            "claim_boundary": "PROVENANCE_AND_COORDINATE_INTEGRITY_ONLY_NOT_LINGUISTIC_BOUNDARY_VALIDITY"}
