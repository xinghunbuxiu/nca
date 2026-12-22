"""Measure exact immediate-boundary pair recurrence across contexts.

This is a descriptive audit over proposer occurrences. It does not infer wordhood,
semantic equivalence, or a preferred segmentation.
"""
from collections import defaultdict
from nca.segmentation03_candidate_proposer import propose_candidates


def audit_context_boundary_profiles(observations, contexts, *, min_length=1, max_length=5,
        min_occurrences=3, min_distinct_observations=2, min_left_context_diversity=2,
        min_right_context_diversity=2, max_candidates=100000):
    if not isinstance(observations, dict) or not observations:
        raise ValueError("observations must be a non-empty dict")
    if not isinstance(contexts, dict) or set(contexts) != set(observations):
        raise ValueError("contexts must map every observation ID exactly once")
    if any(not isinstance(v, str) or not v for v in contexts.values()):
        raise ValueError("context values must be non-empty strings")
    proposal = propose_candidates(observations, min_length=min_length, max_length=max_length,
        min_occurrences=min_occurrences, min_distinct_observations=min_distinct_observations,
        min_left_context_diversity=min_left_context_diversity,
        min_right_context_diversity=min_right_context_diversity,
        max_candidates=max_candidates, learner_id="seg11-context-boundary-profile-v1")
    profiles = []
    for candidate in proposal["candidates"]:
        by_context = defaultdict(list)
        for occurrence in candidate["occurrences"]:
            oid, start, end = occurrence["observation_id"], occurrence["start"], occurrence["end"]
            text = observations[oid]
            by_context[contexts[oid]].append({
                "observation_id": oid, "start": start, "end": end,
                "left": text[start-1] if start else "^",
                "right": text[end] if end < len(text) else "$"})
        context_profiles = []
        pair_sets = {}
        for context in sorted(set(contexts.values())):
            rows = by_context.get(context, [])
            pairs = sorted({(x["left"], x["right"]) for x in rows})
            pair_sets[context] = set(pairs)
            context_profiles.append({
                "context": context, "occurrence_count": len(rows),
                "distinct_observation_count": len({x["observation_id"] for x in rows}),
                "left_boundary_symbols": sorted({x["left"] for x in rows}),
                "right_boundary_symbols": sorted({x["right"] for x in rows}),
                "exact_boundary_pairs": [{"left": a, "right": b} for a,b in pairs],
                "occurrences": rows})
        active = [c for c in sorted(pair_sets) if pair_sets[c]]
        shared = set.intersection(*(pair_sets[c] for c in active)) if len(active) >= 2 else set()
        union = set.union(*(pair_sets[c] for c in active)) if active else set()
        pair_context_counts = defaultdict(dict)
        for context, rows in by_context.items():
            for row in rows:
                pair = (row["left"], row["right"])
                pair_context_counts[pair][context] = pair_context_counts[pair].get(context, 0) + 1
        pair_support = []
        for pair, counts in sorted(pair_context_counts.items()):
            pair_support.append({
                "left": pair[0], "right": pair[1],
                "context_count": len(counts),
                "contexts": [{"context": c, "occurrence_count": counts[c]}
                             for c in sorted(counts)],
            })
        profiles.append({
            "candidate_id": candidate["candidate_id"], "surface": candidate["surface"],
            "pooled_occurrence_count": len(candidate["occurrences"]),
            "active_context_count": len(active),
            "shared_exact_boundary_pairs_across_all_active_contexts": [
                {"left":a,"right":b} for a,b in sorted(shared)],
            "shared_pair_count": len(shared), "boundary_pair_union_count": len(union),
            "boundary_pair_context_support": pair_support,
            "context_profiles": context_profiles,
            "interpretation": ("EXACT_BOUNDARY_PAIR_RECURSURRENCE_ACROSS_CONTEXTS"
                if shared else "NO_EXACT_BOUNDARY_PAIR_SHARED_BY_ALL_ACTIVE_CONTEXTS"),
            "overlap_policy": "RETAIN_ALL_CANDIDATE_HYPOTHESES_NO_WINNER"})
    return {
        "schema": "NCA-SEG11-CONTEXT-BOUNDARY-PROFILES-01",
        "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "input_digest": proposal["input_digest"], "candidate_count": len(profiles),
        "context_ids": sorted(set(contexts.values())), "candidate_profiles": profiles,
        "invariants": {"all_proposer_occurrences_retained": True,
            "exact_boundary_pairs_are_surface_context_not_semantic_labels": True,
            "overlapping_candidates_remain_unresolved": True,
            "no_winner_or_segmentation_path": True},
        "claim_boundary": "IMMEDIATE_BOUNDARY_PAIR_DISTRIBUTION_ONLY_NOT_WORDHOOD_OR_SEMANTIC_TRANSFER"}
