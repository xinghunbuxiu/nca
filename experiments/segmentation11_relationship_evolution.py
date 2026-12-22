"""Temporal evolution audit for candidate-relationship observations.

Compares observed relation signatures across timestamped observations. Absence in
a later snapshot is reported as not-observed, never as proof of disappearance.
"""
from __future__ import annotations
from collections import defaultdict
from datetime import datetime

from experiments.segmentation11_candidate_relationship_network import build_candidate_relationship_network


def _time(value):
    if not isinstance(value, str) or not value:
        raise ValueError("timestamp must be a non-empty ISO-8601 string")
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"invalid ISO-8601 timestamp: {value}") from exc
    if result.tzinfo is None:
        raise ValueError("timestamp must include an explicit timezone")
    return result


def _endpoint(row):
    return (row["candidate_id"], row["surface"])


def audit_relationship_evolution(occurrences, min_shared_subsequence=2):
    required = {"occurrence_id","candidate_id","surface","start","end","observation_id",
                "event_id","source_node_id","timestamp","context"}
    seen = set()
    snapshots = defaultdict(list)
    times_by_observation = {}
    for original in occurrences:
        missing = required - original.keys()
        if missing:
            raise ValueError(f"occurrence missing fields: {sorted(missing)}")
        row = dict(original)
        for key in ("occurrence_id","candidate_id","surface","observation_id","event_id","source_node_id","context"):
            if not isinstance(row[key], str) or not row[key]:
                raise ValueError(f"{key} must be a non-empty string")
        if row["occurrence_id"] in seen:
            raise ValueError("occurrence_id must be unique")
        seen.add(row["occurrence_id"])
        if not isinstance(row["start"], int) or not isinstance(row["end"], int) or row["start"] < 0 or row["end"] <= row["start"]:
            raise ValueError("span must be a non-empty half-open interval")
        if row["end"] - row["start"] != len(row["surface"]):
            raise ValueError("span length must equal surface codepoint length")
        parsed = _time(row["timestamp"])
        previous = times_by_observation.setdefault(row["observation_id"], parsed)
        if previous != parsed:
            raise ValueError("all occurrences in one observation must share a timestamp")
        row["_parsed_time"] = parsed
        snapshots[row["observation_id"]].append(row)

    ordered = sorted(snapshots.items(), key=lambda item: (times_by_observation[item[0]], item[0]))
    if len({times_by_observation[oid] for oid, _ in ordered}) != len(ordered):
        raise ValueError("distinct observations must have distinct timestamps for unambiguous ordering")

    normalized_snapshots = []
    for observation_id, rows in ordered:
        graph_rows = [{key:value for key,value in row.items() if key != "_parsed_time"} for row in rows]
        graph = build_candidate_relationship_network(graph_rows, min_shared_subsequence)
        relation_map = defaultdict(list)
        for edge in graph["edges"]:
            by_id = {row["occurrence_id"]: row for row in graph_rows}
            left, right = by_id[edge["source"]], by_id[edge["target"]]
            a, b = _endpoint(left), _endpoint(right)
            if not edge["directed"] and edge["relation"] != "partial_overlap" and b < a:
                a, b = b, a
            signature = (edge["relation"], a, b)
            relation_map[signature].append({
                "source_occurrence_id": edge["source"],
                "target_occurrence_id": edge["target"],
                "evidence": edge["evidence"],\n                "provenance": edge["provenance"],\n                "source_timestamp": left["timestamp"],\n                "source_context": left["context"],\n                "target_timestamp": right["timestamp"],\n                "target_context": right["context"],
            })
        normalized_snapshots.append({
            "observation_id": observation_id,
            "timestamp": times_by_observation[observation_id].isoformat(),
            "candidate_ids": sorted({row["candidate_id"] for row in rows}),
            "surface_endpoints": sorted([list(endpoint) for endpoint in {_endpoint(row) for row in rows}]),
            "relation_signatures": [
                {"relation": sig[0], "source_candidate_id": sig[1][0], "source_surface": sig[1][1],
                 "target_candidate_id": sig[2][0], "target_surface": sig[2][1],
                 "occurrence_evidence": values}
                for sig, values in sorted(relation_map.items())
            ],
            "_signature_set": set(relation_map),
        })

    transitions = []
    all_signatures = set()
    for snapshot in normalized_snapshots:
        all_signatures.update(snapshot["_signature_set"])
    for signature in sorted(all_signatures):
        observed_indices = [i for i,s in enumerate(normalized_snapshots) if signature in s["_signature_set"]]
        first = observed_indices[0]
        for position, index in enumerate(observed_indices):
            if position == 0:
                state = "FIRST_OBSERVED"
            else:
                previous_index = observed_indices[position-1]
                state = "CONSECUTIVE_OBSERVATION" if index == previous_index+1 else "REOBSERVED_AFTER_GAP"
            transitions.append({
                "relation": signature[0],
                "source_candidate_id": signature[1][0], "source_surface": signature[1][1],
                "target_candidate_id": signature[2][0], "target_surface": signature[2][1],
                "observation_id": normalized_snapshots[index]["observation_id"],
                "timestamp": normalized_snapshots[index]["timestamp"],
                "state": state,
                "gap_observation_count": 0 if position == 0 else index-observed_indices[position-1]-1,
                "occurrence_evidence": normalized_snapshots[index]["relation_signatures"][
                    [ (x["relation"],(x["source_candidate_id"],x["source_surface"]),(x["target_candidate_id"],x["target_surface"])) for x in normalized_snapshots[index]["relation_signatures"] ].index(signature)
                ]["occurrence_evidence"],
            })
        last = observed_indices[-1]
        if last < len(normalized_snapshots)-1:
            transitions.append({
                "relation": signature[0],
                "source_candidate_id": signature[1][0], "source_surface": signature[1][1],
                "target_candidate_id": signature[2][0], "target_surface": signature[2][1],
                "observation_id": normalized_snapshots[last+1]["observation_id"],
                "timestamp": normalized_snapshots[last+1]["timestamp"],
                "state": "NOT_OBSERVED_IN_NEXT_SNAPSHOT",
                "gap_observation_count": 0,
                "occurrence_evidence": [],
            })

    output_snapshots = [{key:value for key,value in snap.items() if key != "_signature_set"} for snap in normalized_snapshots]
    candidate_presence = []
    all_candidates = sorted({candidate for snap in normalized_snapshots for candidate in snap["candidate_ids"]})
    for candidate in all_candidates:
        seen_indices = [i for i,snap in enumerate(normalized_snapshots) if candidate in snap["candidate_ids"]]
        for pos,index in enumerate(seen_indices):
            state = "FIRST_OBSERVED" if pos == 0 else "CONSECUTIVE_OBSERVATION" if index == seen_indices[pos-1]+1 else "REOBSERVED_AFTER_GAP"
            candidate_presence.append({"candidate_id":candidate,"observation_id":normalized_snapshots[index]["observation_id"],
                "timestamp":normalized_snapshots[index]["timestamp"],"state":state,
                "gap_observation_count":0 if pos == 0 else index-seen_indices[pos-1]-1})
        if seen_indices and seen_indices[-1] < len(normalized_snapshots)-1:
            index=seen_indices[-1]+1
            candidate_presence.append({"candidate_id":candidate,"observation_id":normalized_snapshots[index]["observation_id"],
                "timestamp":normalized_snapshots[index]["timestamp"],"state":"NOT_OBSERVED_IN_NEXT_SNAPSHOT","gap_observation_count":0})
    return {
        "schema":"NCA-SEG11-RELATIONSHIP-EVOLUTION-01",
        "evidence_class":"PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "occurrences":[{key:value for key,value in row.items() if key != "_parsed_time"} for _, group in ordered for row in sorted(group, key=lambda item:item["occurrence_id"])],\n        "snapshots":output_snapshots,
        "relation_transitions":transitions,
        "candidate_presence_transitions":candidate_presence,
        "totals":{"observation_snapshot_count":len(output_snapshots),
                  "candidate_identity_count":len(all_candidates),
                  "distinct_relation_signature_count":len(all_signatures),
                  "relation_observation_count":sum(len(s["relation_signatures"]) for s in output_snapshots),
                  "transition_record_count":len(transitions)},
        "policy":{"identity":"RELATION_SIGNATURE_USES_CANDIDATE_ID_AND_EXACT_SURFACE",
                  "absence":"NOT_OBSERVED_IS_NOT_DISAPPEARED",
                  "time":"STRICT_ISO8601_TIMEZONE_AND_UNIQUE_OBSERVATION_TIMESTAMPS",
                  "selection":"NO_WINNER_NO_MERGE_NO_SEGMENTATION_PATH"},
        "claim_boundary":"OBSERVED_RELATION_TOPOLOGY_EVOLUTION_ONLY_NOT_SEMANTIC_OR_LINGUISTIC_VALIDITY"
    }
