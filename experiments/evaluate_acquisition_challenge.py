"""Deterministic NCA-2.0w acquisition challenge evaluator (synthetic only)."""
from __future__ import annotations

import json
from pathlib import Path

from nca.acquisition_challenge import (
    ChallengeVerifier, create_response, issue_challenge, make_commitment, verify_reveal,
)

VKEY = b"v" * 32
CKEY = b"c" * 32


def run() -> dict:
    challenge = issue_challenge(
        challenge_id="w-challenge-001", nonce="w-fresh-nonce-001",
        claim_id="leaf-claim", scope="leaf-observation",
        issued_at="2026-12-01", expires_at="2026-12-10",
        verifier_key_id="verifier-1", verifier_secret=VKEY,
    )
    response = create_response(
        challenge, collector_id="collector-a", key_id="key-a",
        response_id="response-001", sequence=1, observed_at="2026-12-02",
        payload={"specimen": "leaf", "observed_color": "green"},
        upstream_ref="declared-feed-a", transformation_log=("crop", "normalize"),
        parent_evidence_ids=(), collector_secret=CKEY,
    )
    verifier = ChallengeVerifier(VKEY, "verifier-1", {"key-a": ("collector-a", CKEY)})
    valid = verifier.verify(challenge, response, "2026-12-02")
    replay = verifier.verify(challenge, response, "2026-12-02")
    commitment = make_commitment(response, "fixed-salt", CKEY)
    reveal_valid = verify_reveal(commitment, response, CKEY)

    # Evaluator-only worlds; neither map is passed to the verifier.
    hidden_worlds = (
        {"controller": "separate-actor", "upstream": "independent-feed"},
        {"controller": "same-operator", "upstream": "shared-feed"},
    )
    paired_outputs = []
    for _hidden_world in hidden_worlds:
        paired_verifier = ChallengeVerifier(VKEY, "verifier-1", {"key-a": ("collector-a", CKEY)})
        paired_outputs.append(paired_verifier.verify(challenge, response, "2026-12-02"))

    assertions = {
        "fresh_challenge_accepted": valid["status"] == "VALID_FRESH_BOUND_RESPONSE",
        "replay_rejected": replay["status"] == "REPLAY_DETECTED",
        "commitment_reveal_valid": reveal_valid,
        "paired_world_outputs_identical": paired_outputs[0] == paired_outputs[1],
        "independence_not_claimed": not valid["acquisition_independence_proven"],
        "error_independence_not_claimed": not valid["error_independence_proven"],
    }
    return {
        "experiment": "NCA-2.0w acquisition challenge observability",
        "scope": "deterministic synthetic protocol model; not a real deployment evaluation",
        "mechanism": "M1 verifier nonce/request binding plus M2 commit-before-reveal check",
        "hidden_world_count": len(hidden_worlds),
        "paired_world_output_invariance": paired_outputs[0] == paired_outputs[1],
        "protocol_validation": valid,
        "replay_control": replay,
        "commit_reveal_valid": reveal_valid,
        "acquisition_independence_coverage": 0.0,
        "error_independence_coverage": 0.0,
        "false_independence_assertions": 0,
        "unknown_independence_required": True,
        "assertions": assertions,
        "all_assertions_pass": all(assertions.values()),
        "limitations": [
            "The challenge registry is in-memory in this evaluator; production durability and rollback protection are not implemented.",
            "HMAC models authenticated test messages; this is not a production key-management design.",
            "Freshness and response binding do not prove physical acquisition, actor independence, upstream independence, or independent errors.",
            "The paired hidden worlds are evaluator-only synthetic metadata; this is not a statistical estimate.",
        ],
    }


def main() -> None:
    result = run()
    path = Path("experiments/results/nca_2_0w_acquisition_challenge.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    if not result["all_assertions_pass"]:
        raise SystemExit("NCA-2.0w evaluator assertions failed")


if __name__ == "__main__":
    main()
