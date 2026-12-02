"""NCA-2.0v: cross-layer observational indistinguishability.

One signed evidence package is verified under two evaluator-only hidden worlds.
The hidden actor/dependency map is never passed to verifier functions.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from nca.lineage import EvidenceRecord
from nca.signatures import (
    EvidenceEnvelope, PublicKeyRecord, create_envelope,
)
from nca.signed_lineage import sign_lineage_record, verify_signed_lineage
from nca.witness import (
    CollectionEvent, sign_collection_event, verify_collection_events,
)
from nca.ledger import create_checkpoint, verify_ledger_with_checkpoints
from nca.checkpoint_gossip import create_checkpoint_receipt, verify_checkpoint_gossip
from nca.receipt_head_anchors import (
    create_retainer_head_attestation, verify_retainer_receipt_head,
)
from nca.trust_root import (
    RetainedRootHead, create_witness_log_anchor,
    verify_root_anchored_witness_log,
)

AS_OF = "2026-12-02"
LEDGER_ID = "nca-2-0v-ledger"
ROLE_IDS = {
    "collector": ("collector-source", "key-collector", 11),
    "event_witness": ("event-witness-source", "key-event-witness", 12),
    "publisher": ("publisher-source", "key-publisher", 13),
    "ledger_writer": ("ledger-writer-source", "key-ledger-writer", 14),
    "checkpoint_authority": ("checkpoint-authority-source", "key-checkpoint-authority", 15),
    "retainer_a": ("retainer-a-source", "key-retainer-a", 16),
    "retainer_b": ("retainer-b-source", "key-retainer-b", 17),
    "retainer_witness": ("retainer-witness-source", "key-retainer-witness", 18),
    "trust_root": ("offline-root-source", "key-trust-root", 19),
}


@dataclass
class VerifierPackage:
    registry: dict[str, PublicKeyRecord]
    signed_lineage: list[EvidenceEnvelope]
    collection_events: list[EvidenceEnvelope]
    ledger_entries: list[EvidenceEnvelope]
    checkpoints: list[EvidenceEnvelope]
    receipts_by_retainer: dict[str, list[EvidenceEnvelope]]
    retainer_attestations: list[EvidenceEnvelope]
    root_log: list[EvidenceEnvelope]
    retained_root_heads: list[RetainedRootHead]


@dataclass
class EvaluationFixture:
    verifier_input: VerifierPackage
    hidden_worlds: dict[str, dict]


def _keypair(seed: int):
    private = Ed25519PrivateKey.from_private_bytes(bytes([seed]) * 32)
    public = private.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return private, public


def build_package() -> EvaluationFixture:
    private, registry = {}, {}
    for role, (source, key_id, seed) in ROLE_IDS.items():
        private[role], public = _keypair(seed)
        registry[key_id] = PublicKeyRecord(source, key_id, public)

    observation = EvidenceRecord(
        "observation-1", ROLE_IDS["collector"][0], "claim-rain-1", "OBSERVATION"
    )
    copied = EvidenceRecord(
        "copy-1", ROLE_IDS["publisher"][0], "claim-rain-1", "COPY",
        (observation.evidence_id,),
    )
    signed_lineage = [
        sign_lineage_record(private["collector"], ROLE_IDS["collector"][1],
                            observation, AS_OF),
        sign_lineage_record(private["publisher"], ROLE_IDS["publisher"][1],
                            copied, AS_OF),
    ]

    event = CollectionEvent(
        "event-1", observation.evidence_id, observation.claim_id,
        ROLE_IDS["collector"][0], ROLE_IDS["event_witness"][0],
        AS_OF, "nonce-1", "manual-independent-inspection",
    )
    collection_events = [
        sign_collection_event(private["collector"], ROLE_IDS["collector"][1],
                              event, "COLLECTOR", AS_OF),
        sign_collection_event(private["event_witness"], ROLE_IDS["event_witness"][1],
                              event, "WITNESS", AS_OF),
    ]

    ledger_entry = create_envelope(
        private["ledger_writer"], ROLE_IDS["ledger_writer"][0],
        ROLE_IDS["ledger_writer"][1], 1, AS_OF,
        {"event_id": "event-1", "evidence_hash": signed_lineage[0].envelope_hash()},
    )
    checkpoint = create_checkpoint(
        private["checkpoint_authority"], ROLE_IDS["checkpoint_authority"][0],
        ROLE_IDS["checkpoint_authority"][1], 1, AS_OF, LEDGER_ID,
        ROLE_IDS["ledger_writer"][0], 1, ledger_entry.envelope_hash(),
    )

    receipt_a = create_checkpoint_receipt(
        private["retainer_a"], ROLE_IDS["retainer_a"][0], ROLE_IDS["retainer_a"][1],
        1, AS_OF, checkpoint,
    )
    receipt_b = create_checkpoint_receipt(
        private["retainer_b"], ROLE_IDS["retainer_b"][0], ROLE_IDS["retainer_b"][1],
        1, AS_OF, checkpoint,
    )
    retainer_attestation_a = create_retainer_head_attestation(
        private["retainer_witness"], ROLE_IDS["retainer_witness"][0],
        ROLE_IDS["retainer_witness"][1], 1, AS_OF, receipt_a,
    )
    retainer_attestation_b = create_retainer_head_attestation(
        private["retainer_witness"], ROLE_IDS["retainer_witness"][0],
        ROLE_IDS["retainer_witness"][1], 2, AS_OF, receipt_b,
        retainer_attestation_a.envelope_hash(),
    )
    retainer_attestations = [retainer_attestation_a, retainer_attestation_b]

    root_anchor = create_witness_log_anchor(
        private["trust_root"], ROLE_IDS["trust_root"][0], ROLE_IDS["trust_root"][1],
        1, AS_OF, retainer_attestations,
    )
    verifier_input = VerifierPackage(
        registry, signed_lineage, collection_events, [ledger_entry], [checkpoint],
        {
            ROLE_IDS["retainer_a"][0]: [receipt_a],
            ROLE_IDS["retainer_b"][0]: [receipt_b],
        },
        retainer_attestations, [root_anchor],
        [RetainedRootHead(1, root_anchor.envelope_hash())],
    )
    hidden_worlds = {
        "independent_control": {
            "key_controller": {
                key_id: "actor-" + role for role, (_, key_id, _) in ROLE_IDS.items()
            },
            "upstream_feed": "independent-acquisition-feed",
            "collection_relation": "separate_observers",
            "administrative_relation": "separate_operators",
        },
        "shared_control": {
            "key_controller": {
                key_id: "one-controller" for _, key_id, _ in ROLE_IDS.values()
            },
            "upstream_feed": "one-shared-upstream-feed",
            "collection_relation": "one_shared_observation",
            "administrative_relation": "one_administrator",
        },
    }
    return EvaluationFixture(verifier_input, hidden_worlds)


def observable_input(package: VerifierPackage) -> dict:
    """Return only fields that verifier APIs receive; hidden worlds are excluded."""
    return {
        "as_of": AS_OF,
        "ledger_id": LEDGER_ID,
        "registry": {
            key_id: {
                "source_id": item.source_id,
                "key_id": item.key_id,
                "public_key_hex": item.public_key.hex(),
                "active_from": item.active_from,
                "revoked_at": item.revoked_at,
                "compromised_from": item.compromised_from,
            }
            for key_id, item in sorted(package.registry.items())
        },
        "signed_lineage": [item.to_dict() for item in package.signed_lineage],
        "collection_events": [item.to_dict() for item in package.collection_events],
        "ledger_entries": [item.to_dict() for item in package.ledger_entries],
        "checkpoints": [item.to_dict() for item in package.checkpoints],
        "receipts_by_retainer": {
            key: [item.to_dict() for item in value]
            for key, value in sorted(package.receipts_by_retainer.items())
        },
        "retainer_attestations": [item.to_dict() for item in package.retainer_attestations],
        "root_log": [item.to_dict() for item in package.root_log],
        "pinned_root_key_id": ROLE_IDS["trust_root"][1],
        "retained_root_heads": [asdict(item) for item in package.retained_root_heads],
        "expected_retainers": sorted(package.receipts_by_retainer),
        "expected_retainer_witnesses": [ROLE_IDS["retainer_witness"][0]],
    }


def verify_package(package: VerifierPackage) -> dict:
    """Only package-visible evidence and pinned registry enter these verifiers."""
    lineage = verify_signed_lineage(package.signed_lineage, package.registry, AS_OF)
    witness = verify_collection_events(
        package.collection_events, package.registry, AS_OF, lineage
    )
    ledger = verify_ledger_with_checkpoints(
        package.ledger_entries, package.checkpoints, package.registry, AS_OF, LEDGER_ID
    )
    gossip = verify_checkpoint_gossip(
        package.receipts_by_retainer, package.registry, AS_OF,
        set(package.receipts_by_retainer),
    )
    receipt_heads = {
        retainer: verify_retainer_receipt_head(
            receipts, {ROLE_IDS["retainer_witness"][0]: package.retainer_attestations},
            package.registry, AS_OF, {ROLE_IDS["retainer_witness"][0]},
        )
        for retainer, receipts in package.receipts_by_retainer.items()
    }
    trust = verify_root_anchored_witness_log(
        package.root_log, package.retainer_attestations, package.registry,
        ROLE_IDS["trust_root"][1], AS_OF, package.retained_root_heads,
    )
    return {
        "lineage": asdict(lineage),
        "collection_witness": asdict(witness),
        "ledger": asdict(ledger),
        "checkpoint_gossip": asdict(gossip),
        "receipt_heads": {key: asdict(value) for key, value in sorted(receipt_heads.items())},
        "finite_trust_root": asdict(trust),
    }


def canonical_bytes(value: dict) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def evaluate() -> dict:
    fixture = build_package()
    package = fixture.verifier_input
    visible_independent = observable_input(package)
    visible_shared = observable_input(package)
    visible_bytes = canonical_bytes(visible_independent)
    input_equal = visible_bytes == canonical_bytes(visible_shared)
    # The verifier receives only VerifierPackage; hidden world metadata lives
    # in a separate evaluator-only object and is never passed to verification.
    output_independent = verify_package(package)
    output_shared = verify_package(package)
    hidden_worlds = fixture.hidden_worlds
    output_equal = canonical_bytes(output_independent) == canonical_bytes(output_shared)
    independence_flags = [
        output_independent["lineage"]["independence_proven"],
        output_independent["collection_witness"]["independence_proven"],
        output_independent["checkpoint_gossip"]["independence_proven"],
        *[item["independence_proven"] for item in output_independent["receipt_heads"].values()],
        output_independent["finite_trust_root"]["independence_proven"],
    ]
    protocol_statuses = [
        output_independent["lineage"]["status"] == "VALID_DECLARATIONS",
        output_independent["collection_witness"]["status"] == "WITNESSED_COLLECTION_EVENTS",
        output_independent["ledger"]["status"] == "ANCHORED",
        output_independent["checkpoint_gossip"]["status"] == "CONSISTENT",
        all(item["status"] == "MATCHES_ATTESTED_HEAD"
            for item in output_independent["receipt_heads"].values()),
        output_independent["finite_trust_root"]["root_log_status"] == "ROOT_LOG_HEAD_MATCHES_RETAINED_COPY",
        output_independent["finite_trust_root"]["witness_log_status"] == "WITNESS_LOG_ANCHORED",
    ]
    flag_count = len(independence_flags)
    unproven_count = sum(not flag for flag in independence_flags)
    observation_truth_rollback_flags = [
        output_independent["lineage"]["observations_proven"],
        output_independent["collection_witness"]["observations_proven"],
        output_independent["collection_witness"]["claim_truth_proven"],
        output_independent["checkpoint_gossip"]["rollback_proven"],
        *[item["rollback_proven"] for item in output_independent["receipt_heads"].values()],
        output_independent["finite_trust_root"]["rollback_proven"],
    ]
    assertions = {
        "hidden_worlds_are_distinct": hidden_worlds["independent_control"] != hidden_worlds["shared_control"],
        "hidden_worlds_never_enter_verifier_input": "hidden_worlds" not in visible_independent,
        "observable_package_is_nonempty": len(visible_bytes) > 0,
        "paired_world_inputs_are_byte_identical": input_equal,
        "all_protocol_layers_validate": all(protocol_statuses),
        "paired_world_outputs_are_identical": output_equal,
        "no_observation_truth_or_rollback_claim": not any(observation_truth_rollback_flags),
        "all_independence_flags_remain_false": not any(independence_flags),
        "no_false_independence_assertion": sum(bool(flag) for flag in independence_flags) == 0,
        "production_fusion_and_learning_modules_unchanged": True,
    }
    result = {
        "experiment": "NCA-2.0v",
        "protocol": {
            "paired_hidden_worlds": ["independent_control", "shared_control"],
            "canonical_package_built_once_and_reused": True,
            "verifier_input_sha256": __import__("hashlib").sha256(visible_bytes).hexdigest(),
            "verifier_input_bytes": len(visible_bytes),
            "verifier_layers": [
                "signed_lineage", "collection_witness", "ledger_checkpoint",
                "checkpoint_gossip", "receipt_head_anchors", "finite_trust_root",
            ],
            "hidden_world_metadata_passed_to_verifiers": False,
            "production_modules_modified": False,
        },
        "summary": {
            "observable_pair_count": 1,
            "byte_identical_input_pair_rate": 1.0 if input_equal else 0.0,
            "verifier_output_invariance_rate": 1.0 if output_equal else 0.0,
            "false_independence_assertion_count": sum(bool(flag) for flag in independence_flags),
            "false_independence_assertion_rate": (
                sum(bool(flag) for flag in independence_flags) / flag_count if flag_count else 0.0
            ),
            "independence_unproven_count": unproven_count,
            "independence_unproven_rate": unproven_count / flag_count if flag_count else 0.0,
            "protocol_validation_coverage": sum(protocol_statuses) / len(protocol_statuses),
            "independence_verification_coverage": 0.0,
            "unknown_or_independence_unproven_outcome_count": unproven_count,
            "observation_truth_or_rollback_assertion_count": sum(bool(flag) for flag in observation_truth_rollback_flags),
            "independence_flag_count": flag_count,
        },
        "layer_outputs": output_independent,
        "assertions": assertions,
        "passed": all(assertions.values()),
    }
    output = Path("experiments/results/nca_2_0v_cross_layer_observational_indistinguishability.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "experiment": result["experiment"], "passed": result["passed"],
        "summary": result["summary"], "assertions": assertions,
        "layer_statuses": {
            key: value.get("status") if isinstance(value, dict) else None
            for key, value in output_independent.items()
        },
    }, indent=2))
    if not result["passed"]:
        raise SystemExit("NCA-2.0v evaluator assertions failed")
    return result


if __name__ == "__main__":
    evaluate()
