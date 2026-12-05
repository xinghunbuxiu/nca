"""Near-duplicate/template stress test for FOUNDATION-02.

This tests only character-shingle similarity families. It is not semantic
paraphrase detection and does not authenticate source metadata.
"""
from __future__ import annotations

import json
from pathlib import Path

from nca.cognition import Observation
from nca.candidate_discovery import CandidateDiscoveryConfig, discover_candidates


def run_experiment():
    near_duplicates = (
        Observation.create("near-a", "prefix-common-tail-AAAA", "claimed-source-a"),
        Observation.create("near-b", "prefix-common-tail-AAAB", "claimed-source-b"),
    )
    independent = (
        Observation.create("ind-a", "alpha-common-111", "source-a"),
        Observation.create("ind-b", "omega-common-999", "source-b"),
    )

    base = CandidateDiscoveryConfig(
        min_length=6, max_length=6, min_occurrences=2, context_window=0,
        min_distinct_observations=2, min_distinct_sources=2,
        min_distinct_content_hashes=2,
    )
    guarded = CandidateDiscoveryConfig(
        min_length=6, max_length=6, min_occurrences=2, context_window=0,
        min_distinct_observations=2, min_distinct_sources=2,
        min_distinct_content_hashes=2,
        min_distinct_content_families=2,
        near_duplicate_jaccard_threshold=0.70,
        near_duplicate_shingle_size=3,
    )
    near_base = discover_candidates(near_duplicates, base)
    near_guarded = discover_candidates(near_duplicates, guarded)
    independent_guarded = discover_candidates(independent, CandidateDiscoveryConfig(
        min_length=6, max_length=6, min_occurrences=2, context_window=0,
        min_distinct_observations=2, min_distinct_sources=2,
        min_distinct_content_hashes=2,
        min_distinct_content_families=2,
        near_duplicate_jaccard_threshold=0.80,
        near_duplicate_shingle_size=3,
    ))
    result = {
        "experiment": "COGNITION-FOUNDATION-02-NEAR-DUPLICATE",
        "near_duplicate_attack": {
            "candidate_count_without_family_guard": len(near_base),
            "candidate_count_with_family_guard": len(near_guarded),
            "target_candidate_without_guard": any(x.value == "common" for x in near_base),
            "target_candidate_with_guard": any(x.value == "common" for x in near_guarded),
        },
        "unrelated_control": {
            "target_candidate_retained": any(x.value == "common" for x in independent_guarded),
            "candidate_count": len(independent_guarded),
        },
        "method": {
            "similarity": "Jaccard over character shingles",
            "shingle_size": 3,
            "near_duplicate_threshold": 0.70,
            "unrelated_control_threshold": 0.80,
            "family_linkage": "connected components (transitive)",
        },
        "limitations": [
            "Character-shingle overlap is surface similarity, not semantic paraphrase detection.",
            "Shared boilerplate can incorrectly merge unrelated documents.",
            "Transitive connected components can chain documents into one family.",
            "Thresholds are dataset-dependent and are not universal.",
            "Source IDs are unverified claims.",
        ],
        "execution_passed": (
            any(x.value == "common" for x in near_base)
            and not any(x.value == "common" for x in near_guarded)
            and any(x.value == "common" for x in independent_guarded)
        ),
    }
    out = Path("experiments/results/nca_3_0_cognition_foundation_02_near_duplicate.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    if not result["execution_passed"]:
        raise SystemExit(1)
    return result


if __name__ == "__main__":
    run_experiment()
