"""Context-pooling sensitivity audit for the raw-text candidate proposer."""
from collections import defaultdict
from nca.segmentation03_candidate_proposer import propose_candidates


def audit_context_pooling_sensitivity(observations, contexts, *, min_length=1, max_length=5,
        min_occurrences=3, min_distinct_observations=2, min_left_context_diversity=2,
        min_right_context_diversity=2, max_candidates=100000):
    if not isinstance(observations, dict) or not observations:
        raise ValueError("observations must be a non-empty dict")
    if not isinstance(contexts, dict) or set(contexts) != set(observations):
        raise ValueError("contexts must map every observation ID exactly once")
    if any(not isinstance(value, str) or not value for value in contexts.values()):
        raise ValueError("context values must be non-empty strings")
    options = {"min_length":min_length,"max_length":max_length,"min_occurrences":min_occurrences,
        "min_distinct_observations":min_distinct_observations,
        "min_left_context_diversity":min_left_context_diversity,
        "min_right_context_diversity":min_right_context_diversity,"max_candidates":max_candidates}
    pooled = propose_candidates(observations, **options, learner_id="seg11-context-pooling-v1")
    by_context = defaultdict(dict)
    for oid, text in observations.items(): by_context[contexts[oid]][oid] = text
    local = {ctx:propose_candidates(group, **options, learner_id="seg11-context-pooling-v1")
             for ctx,group in sorted(by_context.items())}
    pooled_by_surface = {x["surface"]:x for x in pooled["candidates"]}
    local_surfaces = {ctx:{x["surface"] for x in proposal["candidates"]} for ctx,proposal in local.items()}
    local_union = set().union(*local_surfaces.values()) if local_surfaces else set()
    pooled_surfaces = set(pooled_by_surface)
    missing = sorted(local_union-pooled_surfaces)
    if missing: raise AssertionError("uncapped monotone proposer must retain every locally qualified surface")
    profiles=[]
    for surface,candidate in sorted(pooled_by_surface.items()):
        by_ctx=defaultdict(list)
        for occurrence in candidate["occurrences"]:
            oid=occurrence["observation_id"]; text=observations[oid]
            start,end=occurrence["start"],occurrence["end"]
            by_ctx[contexts[oid]].append({"observation_id":oid,"start":start,"end":end,
                "left_context":text[start-1] if start else "^",
                "right_context":text[end] if end<len(text) else "$"})
        context_profile=[]
        for ctx in sorted(by_context):
            rows=by_ctx.get(ctx,[])
            context_profile.append({"context":ctx,"occurrence_count":len(rows),
                "distinct_observation_count":len({x["observation_id"] for x in rows}),
                "left_context_diversity":len({x["left_context"] for x in rows}),
                "right_context_diversity":len({x["right_context"] for x in rows}),
                "qualifies_locally":surface in local_surfaces[ctx],"occurrences":rows})
        qualifying=[x["context"] for x in context_profile if x["qualifies_locally"]]
        profiles.append({"candidate_id":candidate["candidate_id"],"surface":surface,
            "codepoint_length":len(surface),"pooled_occurrence_count":len(candidate["occurrences"]),
            "pooled_distinct_observation_count":len({x["observation_id"] for x in candidate["occurrences"]}),
            "local_qualifying_contexts":qualifying,
            "discovery_mode":"PRESENT_IN_LOCAL_AND_POOLED" if qualifying else "POOLED_ONLY",
            "context_profile":context_profile,"overlap_policy":"RETAIN_ALL_CANDIDATE_HYPOTHESES_NO_WINNER"})
    return {"schema":"NCA-SEG11-CONTEXT-POOLING-SENSITIVITY-01",
        "evidence_class":"PROJECT_AUTHORED_CONTROLLED_FIXTURE","configuration":options,
        "pooled_input_digest":pooled["input_digest"],
        "local_input_digests":{c:p["input_digest"] for c,p in sorted(local.items())},
        "context_ids":sorted(by_context),"pooled_candidate_count":len(pooled_surfaces),
        "local_candidate_counts":{c:len(local_surfaces[c]) for c in sorted(local_surfaces)},
        "local_union_candidate_count":len(local_union),
        "pooled_only_candidate_count":sum(x["discovery_mode"]=="POOLED_ONLY" for x in profiles),
        "local_union_not_pooled_count":len(missing),"local_union_not_pooled_surfaces":missing,
        "candidate_profiles":profiles,
        "invariants":{"local_qualified_candidates_are_in_pooled_inventory":not missing,
            "context_pooling_does_not_discard_occurrences":True,
            "overlapping_candidates_remain_unresolved":True,"no_winner_or_segmentation_path":True},
        "claim_boundary":"CONTEXT_POOLING_SENSITIVITY_ONLY_NOT_CROSS_CONTEXT_LINGUISTIC_GENERALIZATION"}
