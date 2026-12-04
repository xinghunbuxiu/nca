"""Adversarial tests for content-family false merges and missed rewrites.

The evaluator owns the hidden relationship labels. The discoverer receives
only raw observations, source IDs, and its configured surface-similarity rule.
"""
from __future__ import annotations

import json
from pathlib import Path

from nca.cognition import Observation
from nca.candidate_discovery import (
    CandidateDiscoveryConfig,
    _content_family_ids,
    discover_candidates,
)


def _ids(rows, threshold, shingle=3):
    return _content_family_ids(tuple(rows), CandidateDiscoveryConfig(
        min_length=6, max_length=6, min_occurrences=2, context_window=0,
        near_duplicate_jaccard_threshold=threshold,
        near_duplicate_shingle_size=shingle,
    ))


def run_experiment():
    # Same boilerplate, different final payload: unrelated records are merged.
    template_rows = (
        Observation.create("template-a", "template-HEADER-common-FOOTER-A", "source-a"),
        Observation.create("template-b", "template-HEADER-common-FOOTER-B", "source-b"),
    )
    template_ids = _ids(template_rows, 0.80)
    template_guarded = discover_candidates(template_rows, CandidateDiscoveryConfig(
        min_length=6, max_length=6, min_occurrences=2, context_window=0,
        min_distinct_observations=2, min_distinct_sources=2,
        min_distinct_content_hashes=2, min_distinct_content_families=2,
        near_duplicate_jaccard_threshold=0.80, near_duplicate_shingle_size=3,
    ))
    template_unfiltered = discover_candidates(template_rows, CandidateDiscoveryConfig(
        min_length=6, max_length=6, min_occurrences=2, context_window=0,
        min_distinct_observations=2, min_distinct_sources=2,
        min_distinct_content_hashes=2,
    ))

    # Semantically related paraphrases with little/no character overlap.
    paraphrase_rows = (
        Observation.create("paraphrase-a", "the quick brown fox jumps over the lazy dog", "source-a"),
        Observation.create("paraphrase-b", "a swift auburn animal leaps past a sleepy canine", "source-b"),
    )
    paraphrase_ids = _ids(paraphrase_rows, 0.80)

    # A-B and B-C pass threshold; A-C does not. Connected components chain all.
    chain_rows = (
        Observation.create("chain-a", "prefix-common-AAAAAA-111111", "source-a"),
        Observation.create("chain-b", "prefix-common-AAAAAA-222222", "source-b"),
        Observation.create("chain-c", "prefix-common-222222-333333", "source-c"),
    )
    chain_ids = _ids(chain_rows, 0.55)
    chain_guarded = discover_candidates(chain_rows, CandidateDiscoveryConfig(
        min_length=6, max_length=6, min_occurrences=2, context_window=0,
        min_distinct_observations=2, min_distinct_sources=2,
        min_distinct_content_hashes=2, min_distinct_content_families=2,
        near_duplicate_jaccard_threshold=0.55, near_duplicate_shingle_size=3,
    ))
    chain_unfiltered = discover_candidates(chain_rows, CandidateDiscoveryConfig(
        min_length=6, max_length=6, min_occurrences=2, context_window=0,
        min_distinct_observations=2, min_distinct_sources=2,
        min_distinct_content_hashes=2,
    ))

    result = {
        "experiment": "COGNITION-FOUNDATION-02-CONTENT-FAMILY-ADVERSARIAL",
        "shared_template_false_merge": {
            "family_count": len(set(template_ids.values())),
            "common_candidate_without_family_guard": any(x.value == "common" for x in template_unfiltered),
            "common_candidate_with_family_guard": any(x.value == "common" for x in template_guarded),
        },
        "low_overlap_paraphrase_miss": {
            "family_count": len(set(paraphrase_ids.values())),
            "treated_as_distinct_families": len(set(paraphrase_ids.values())) == 2,
            "note": "These phrases are an evaluator-side semantic relation; no such label is passed to the grouping algorithm.",
        },
        "transitive_chain": {
            "family_count": len(set(chain_ids.values())),
            "common_candidate_without_family_guard": any(x.value == "common" for x in chain_unfiltered),
            "common_candidate_with_family_guard": any(x.value == "common" for x in chain_guarded),
            "known_risk": "A-B and B-C similarity can merge A-C even when A-C is below threshold.",
        },
        "limitations": [
            "Shared boilerplate can falsely merge unrelated records.",
            "Low-overlap paraphrases are not recognized as related.",
            "Connected-component transitivity can chain distant documents into one family.",
            "The algorithm is a surface heuristic, not semantic deduplication.",
        ],
        "execution_passed": (
            len(set(template_ids.values())) == 1
            and any(x.value == "common" for x in template_unfiltered)
            and not any(x.value == "common" for x in template_guarded)
            and len(set(paraphrase_ids.values())) == 2
            and len(set(chain_ids.values())) == 1
            and any(x.value == "common" for x in chain_unfiltered)
            and not any(x.value == "common" for x in chain_guarded)
        ),
    }
    out = Path("experiments/results/nca_3_0_cognition_foundation_02_content_family_adversarial.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    if not result["execution_passed"]:
        raise SystemExit(1)
    return result


if __name__ == "__main__":
    run_experiment()
