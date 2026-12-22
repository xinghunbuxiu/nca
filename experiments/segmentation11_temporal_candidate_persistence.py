"""Temporal persistence audit for SEG-11 candidate occurrences."""
from __future__ import annotations
from collections import defaultdict
from datetime import datetime

def _parse_timestamp(value):
    if not isinstance(value, str) or not value:
        raise ValueError("timestamp must be a non-empty ISO-8601 string")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"invalid ISO-8601 timestamp: {value}") from exc
    if parsed.tzinfo is None:
        raise ValueError("timestamp must include an explicit timezone")
    return parsed

def audit_candidate_temporal_persistence(occurrences):
    required = {"occurrence_id","candidate_id","surface","observation_id","event_id","source_node_id","timestamp","context"}
    seen, rows = set(), []
    for original in occurrences:
        missing = required - original.keys()
        if missing:
            raise ValueError(f"occurrence missing fields: {sorted(missing)}")
        row = dict(original)
        for field in ("occurrence_id","candidate_id","surface","observation_id","event_id","source_node_id","context"):
            if not isinstance(row[field], str) or not row[field]:
                raise ValueError(f"{field} must be a non-empty string")
        if row["occurrence_id"] in seen:
            raise ValueError("occurrence_id must be unique")
        seen.add(row["occurrence_id"])
        row["_time"] = _parse_timestamp(row["timestamp"])
        rows.append(row)
    rows.sort(key=lambda row: (row["_time"], row["occurrence_id"]))
    lineage_rows = [{k:v for k,v in row.items() if k != "_time"} for row in rows]
    from experiments.segmentation11_evidence_accounting import account_independent_evidence
    evidence = account_independent_evidence(lineage_rows)
    grouped = defaultdict(list)
    for row in rows:
        grouped[(row["candidate_id"], row["surface"])].append(row)
    profiles = []
    for (candidate_id, surface), group in sorted(grouped.items()):
        times = [r["_time"] for r in group]
        event_ids = sorted({r["event_id"] for r in group})
        roots = sorted({root for event_id in event_ids for root in evidence["event_lineage"][event_id]["root_event_ids"]})
        sources = sorted({source for root in roots for source in evidence["event_lineage"][root]["source_node_ids"]})
        observations = sorted({r["observation_id"] for r in group})
        contexts = sorted({r["context"] for r in group})
        unresolved = sorted({event_id for event_id in event_ids if evidence["event_lineage"][event_id]["status"] in {"PARTIALLY_UNRESOLVED_LINEAGE","UNRESOLVED_MISSING_PARENT"}})
        profiles.append({
            "candidate_id":candidate_id,"surface":surface,
            "occurrence_ids":[r["occurrence_id"] for r in group],"occurrence_count":len(group),
            "observation_ids":observations,"observation_count":len(observations),
            "event_ids":event_ids,"unique_event_count":len(event_ids),
            "independent_root_event_ids":roots,"independent_root_event_count":len(roots),
            "independent_root_source_node_ids":sources,"independent_root_source_node_count":len(sources),
            "observed_source_node_ids":sorted({r["source_node_id"] for r in group}),
            "context_values":contexts,"context_count":len(contexts),
            "first_seen":min(times).isoformat(),"last_seen":max(times).isoformat(),
            "elapsed_seconds":(max(times)-min(times)).total_seconds(),
            "unresolved_event_ids":unresolved,
            "persistence_class":"SINGLE_OBSERVATION" if len(observations)==1 else "REPEATED_OBSERVATION_SAME_ROOT_LINEAGE" if len(roots)<=1 else "REPEATED_OBSERVATION_MULTIPLE_ROOT_LINEAGES"
        })
    by_candidate = defaultdict(list)
    for profile in profiles:
        by_candidate[profile["candidate_id"]].append(profile)
    candidate_profiles = [{
        "candidate_id":cid,
        "surface_variants":[{"surface":p["surface"],"occurrence_count":p["occurrence_count"],"independent_root_event_ids":p["independent_root_event_ids"]} for p in ps],
        "surface_variant_count":len(ps),"selection":"NONE_COMPETING_SURFACES_RETAINED"
    } for cid,ps in sorted(by_candidate.items())]
    return {
        "schema":"NCA-SEG11-TEMPORAL-CANDIDATE-PERSISTENCE-01",
        "evidence_class":"PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "occurrences":lineage_rows,"surface_profiles":profiles,"candidate_profiles":candidate_profiles,
        "event_lineage":evidence["event_lineage"],
        "totals":{"occurrence_count":len(rows),"candidate_identity_count":len({r["candidate_id"] for r in rows}),
                  "exact_surface_profile_count":len(profiles),"unique_event_count":evidence["totals"]["unique_event_count"],
                  "independent_root_event_count":evidence["totals"]["independent_root_event_count"],
                  "unresolved_event_count":evidence["totals"]["unresolved_event_count"]},
        "policy":{"identity":"CANDIDATE_ID_AND_EXACT_SURFACE_TRACKED_SEPARATELY",
                  "independence":"UNIQUE_ROOT_EVENT_LINEAGE_DAG_NOT_OCCURRENCE_COUNT",
                  "context":"PRESERVED_NOT_USED_TO_INFER_SEMANTIC_EQUIVALENCE",
                  "variants":"NO_AUTOMATIC_MERGE_NO_WINNER",
                  "time":"ISO8601_WITH_EXPLICIT_TIMEZONE"},
        "claim_boundary":"TEMPORAL_AND_PROVENANCE_AUDIT_ONLY_NOT_SEMANTIC_OR_LINGUISTIC_VALIDITY"
    }
