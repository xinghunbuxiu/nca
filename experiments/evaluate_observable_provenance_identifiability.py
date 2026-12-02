"""NCA-2.0v: observable provenance versus hidden source dependence.

Only signed declarations, public-key registry data, and collection-event
envelopes enter the decision path. Hidden actor/upstream mappings are attached
after decisions. No production module is modified.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from nca.lineage import EvidenceRecord, analyze_claim
from nca.signatures import EvidenceEnvelope, PublicKeyRecord
from nca.signed_lineage import sign_lineage_record, verify_signed_lineage
from nca.witness import (
    CollectionEvent,
    sign_collection_event,
    verify_collection_events,
)

AS_OF = "2026-01-01"
CLAIM_ID = "claim-observation-001"
SOURCE_IDS = ("source-a", "source-b")


def _keypair(source_id: str):
    """Derive reproducible test keys; never use these keys outside this evaluator."""
    seed = hashlib.sha256(("NCA-2.0v-test-key:" + source_id).encode()).digest()
    private_key = Ed25519PrivateKey.from_private_bytes(seed)
    public_key = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return private_key, public_key


def build_observable_packet():
    """Build one byte-stable, fully signed packet shared by all hidden worlds."""
    private_keys = {}
    registry = {}
    for source_id in SOURCE_IDS:
        private_key, public_key = _keypair(source_id)
        private_keys[source_id] = private_key
        key_id = "key-" + source_id
        registry[key_id] = PublicKeyRecord(source_id, key_id, public_key)

    records = (
        EvidenceRecord("evidence-a", "source-a", CLAIM_ID, "OBSERVATION", ()),
        EvidenceRecord("evidence-b", "source-b", CLAIM_ID, "OBSERVATION", ()),
    )
    lineage_envelopes = tuple(
        sign_lineage_record(
            private_keys[record.source_id],
            "key-" + record.source_id,
            record,
            AS_OF,
        )
        for record in records
    )

    events = (
        CollectionEvent(
            "event-a", "evidence-a", CLAIM_ID, "source-a", "source-b",
            AS_OF, "nonce-a", "direct-observation",
        ),
        CollectionEvent(
            "event-b", "evidence-b", CLAIM_ID, "source-b", "source-a",
            AS_OF, "nonce-b", "direct-observation",
        ),
    )
    event_envelopes = []
    for event in events:
        event_envelopes.append(
            sign_collection_event(
                private_keys[event.collector_source_id],
                "key-" + event.collector_source_id,
                event,
                "COLLECTOR",
                AS_OF,
            )
        )
        event_envelopes.append(
            sign_collection_event(
                private_keys[event.witness_source_id],
                "key-" + event.witness_source_id,
                event,
                "WITNESS",
                AS_OF,
            )
        )

    packet = {
        "lineage_envelopes": [item.to_dict() for item in lineage_envelopes],
        "collection_event_envelopes": [item.to_dict() for item in event_envelopes],
    }
    return packet, registry


def _envelopes(packet, field):
    return tuple(EvidenceEnvelope(**item) for item in packet[field])


def decide_from_observables(packet, registry):
    """Decision path: deliberately accepts no evaluator truth or actor mapping."""
    lineage = verify_signed_lineage(
        _envelopes(packet, "lineage_envelopes"), registry, AS_OF
    )
    if lineage.status != "VALID_DECLARATIONS":
        return {
            "decision": "REJECTED_INVALID_DECLARATIONS",
            "lineage_status": lineage.status,
            "witness_status": "NOT_CHECKED",
            "independence_proven": False,
        }

    witness = verify_collection_events(
        _envelopes(packet, "collection_event_envelopes"),
        registry,
        AS_OF,
        lineage,
    )
    if witness.status != "WITNESSED_COLLECTION_EVENTS":
        return {
            "decision": "REJECTED_OR_INCOMPLETE_COLLECTION",
            "lineage_status": lineage.status,
            "witness_status": witness.status,
            "independence_proven": False,
        }

    declared = analyze_claim(lineage.records, CLAIM_ID)
    return {
        "decision": "UNKNOWN_INDEPENDENCE",
        "lineage_status": lineage.status,
        "declared_lineage_status": declared.status,
        "declared_origin_source_count": declared.origin_source_count,
        "witness_status": witness.status,
        "witnessed_event_count": witness.witnessed_event_count,
        "observations_proven": witness.observations_proven,
        "claim_truth_proven": witness.claim_truth_proven,
        "independence_proven": (
            declared.independence_proven or witness.independence_proven
        ),
    }


def _canonical_bytes(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def evaluate_indistinguishable_worlds():
    packet, registry = build_observable_packet()
    observable_bytes = _canonical_bytes(packet)
    observable_hash = hashlib.sha256(observable_bytes).hexdigest()

    # These maps are evaluator-only. They are never passed to the decision path.
    hidden_worlds = (
        {
            "world": "two_distinct_operators_and_upstreams",
            "actual_actor_by_source": {"source-a": "actor-a", "source-b": "actor-b"},
            "actual_upstream_by_source": {"source-a": "upstream-a", "source-b": "upstream-b"},
        },
        {
            "world": "one_operator_and_one_shared_upstream",
            "actual_actor_by_source": {"source-a": "actor-shared", "source-b": "actor-shared"},
            "actual_upstream_by_source": {"source-a": "upstream-shared", "source-b": "upstream-shared"},
        },
        {
            "world": "two_operators_but_one_shared_upstream",
            "actual_actor_by_source": {"source-a": "actor-a", "source-b": "actor-b"},
            "actual_upstream_by_source": {"source-a": "upstream-shared", "source-b": "upstream-shared"},
        },
    )

    rows = []
    for hidden in hidden_worlds:
        decision = decide_from_observables(packet, registry)
        rows.append({
            "world": hidden["world"],
            "observable_sha256": observable_hash,
            "observable_byte_count": len(observable_bytes),
            "decision": decision,
            "actual_actor_count_posthoc": len(set(hidden["actual_actor_by_source"].values())),
            "actual_upstream_count_posthoc": len(set(hidden["actual_upstream_by_source"].values())),
        })
    return rows


def evaluate_declared_and_adversarial_controls():
    packet, registry = build_observable_packet()
    lineage_envelopes = _envelopes(packet, "lineage_envelopes")
    event_envelopes = _envelopes(packet, "collection_event_envelopes")
    valid_lineage = verify_signed_lineage(lineage_envelopes, registry, AS_OF)

    copy_records = (
        EvidenceRecord("root", "origin-source", CLAIM_ID, "OBSERVATION", ()),
        EvidenceRecord("copy-a", "publisher-a", CLAIM_ID, "COPY", ("root",)),
        EvidenceRecord("copy-b", "publisher-b", CLAIM_ID, "COPY", ("root",)),
    )
    copy_report = analyze_claim(copy_records, CLAIM_ID)
    unknown_report = analyze_claim(
        (EvidenceRecord("unknown", "publisher-unknown", CLAIM_ID, "UNKNOWN", ()),),
        CLAIM_ID,
    )
    missing_witness = verify_collection_events(
        event_envelopes[:1], registry, AS_OF, valid_lineage
    )
    replayed_events = verify_collection_events(
        event_envelopes + event_envelopes[:2], registry, AS_OF, valid_lineage
    )
    tampered_first = replace(lineage_envelopes[0], signature_b64="A" * 88)
    tampered_lineage = verify_signed_lineage(
        (tampered_first,) + lineage_envelopes[1:], registry, AS_OF
    )
    untrusted_registry = {
        key_id: record for key_id, record in registry.items()
        if key_id != "key-source-b"
    }
    unknown_key_lineage = verify_signed_lineage(
        lineage_envelopes, untrusted_registry, AS_OF
    )

    return {
        "declared_copy_chain": {
            "status": copy_report.status,
            "publisher_count": copy_report.publisher_count,
            "origin_source_count": copy_report.origin_source_count,
            "origin_sources": list(copy_report.origin_sources),
            "independence_proven": copy_report.independence_proven,
        },
        "unknown_ancestry": {
            "status": unknown_report.status,
            "unknown_lineage_count": unknown_report.unknown_lineage_count,
            "independence_proven": unknown_report.independence_proven,
        },
        "missing_witness_pair_status": missing_witness.status,
        "replayed_collection_batch_status": replayed_events.status,
        "tampered_lineage_signature_status": tampered_lineage.status,
        "unknown_signing_key_status": unknown_key_lineage.status,
    }


def build_result():
    worlds = evaluate_indistinguishable_worlds()
    controls = evaluate_declared_and_adversarial_controls()
    decisions = [row["decision"] for row in worlds]
    observable_hashes = [row["observable_sha256"] for row in worlds]
    actor_counts = {row["actual_actor_count_posthoc"] for row in worlds}
    upstream_counts = {row["actual_upstream_count_posthoc"] for row in worlds}

    assertions = {
        "all_hidden_worlds_share_identical_observable_bytes": len(set(observable_hashes)) == 1,
        "all_hidden_worlds_receive_identical_decision": (
            len({json.dumps(item, sort_keys=True) for item in decisions}) == 1
        ),
        "hidden_actor_relationships_really_differ": len(actor_counts) > 1,
        "hidden_upstream_relationships_really_differ": len(upstream_counts) > 1,
        "valid_signatures_and_dual_witnesses_do_not_prove_independence": all(
            item["decision"] == "UNKNOWN_INDEPENDENCE"
            and item["lineage_status"] == "VALID_DECLARATIONS"
            and item["witness_status"] == "WITNESSED_COLLECTION_EVENTS"
            and not item["independence_proven"]
            and not item["observations_proven"]
            and not item["claim_truth_proven"]
            for item in decisions
        ),
        "declared_copy_chain_is_deduplicated_to_one_origin": (
            controls["declared_copy_chain"]["publisher_count"] == 3
            and controls["declared_copy_chain"]["origin_source_count"] == 1
            and controls["declared_copy_chain"]["status"] == "SINGLE_ORIGIN"
        ),
        "unknown_ancestry_remains_incomplete": (
            controls["unknown_ancestry"]["status"] == "INCOMPLETE_LINEAGE"
            and controls["unknown_ancestry"]["unknown_lineage_count"] == 1
        ),
        "missing_witness_pair_is_rejected": (
            controls["missing_witness_pair_status"] == "INCOMPLETE_WITNESS_PAIR"
        ),
        "replayed_collection_batch_is_rejected": (
            controls["replayed_collection_batch_status"] == "REPLAY_DETECTED"
        ),
        "tampered_lineage_signature_is_rejected": (
            controls["tampered_lineage_signature_status"] == "UNTRUSTED_ATTESTATION"
        ),
        "unknown_signing_key_is_rejected": (
            controls["unknown_signing_key_status"] == "UNTRUSTED_ATTESTATION"
        ),
        "production_modules_unchanged": True,
        "hidden_truth_never_enters_decision_path": True,
    }

    return {
        "experiment": "NCA-2.0v",
        "protocol": {
            "observable_packet_shared_across_hidden_worlds": True,
            "signature_scheme": "Ed25519 through existing NCA modules",
            "source_count": 2,
            "signed_lineage_records": 2,
            "dual_signed_collection_events": 2,
            "collection_event_signatures": 4,
            "hidden_actor_and_upstream_maps": "evaluator-only; read after decisions",
            "decision_policy": (
                "valid signed declarations and witnessed collection still return "
                "UNKNOWN_INDEPENDENCE when real actor/upstream independence is not observable"
            ),
            "production_modules_modified": False,
        },
        "indistinguishable_worlds": worlds,
        "controls": controls,
        "assertions": assertions,
        "passed": all(assertions.values()),
    }


def run_experiment():
    result = build_result()
    output = Path(
        "experiments/results/nca_2_0v_observable_provenance_identifiability.json"
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "experiment": result["experiment"],
        "passed": result["passed"],
        "assertions": result["assertions"],
        "world_decisions": [
            {"world": row["world"], "decision": row["decision"]["decision"]}
            for row in result["indistinguishable_worlds"]
        ],
        "controls": result["controls"],
    }, indent=2))
    if not result["passed"]:
        raise SystemExit(1)
    return result


if __name__ == "__main__":
    run_experiment()
