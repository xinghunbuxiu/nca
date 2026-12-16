import json
import unittest

from nca.episode_memory import (
    EpisodeEventType,
    EpisodeLedger,
    EvidenceSource,
)


class EpisodeLedgerTests(unittest.TestCase):
    def test_append_only_history_preserves_provenance_chain(self):
        ledger = EpisodeLedger()
        ledger.append(
            event_id="p1", event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION,
            payload={"features": ["round", "red"]},
        )
        ledger.append(
            event_id="c1", event_type=EpisodeEventType.COMMUNICATION,
            source=EvidenceSource.RECEIVED_COMMUNICATION,
            payload={"signal_signature": "sound-A"},
            parent_event_ids=("p1",),
        )
        ledger.append(
            event_id="r1", event_type=EpisodeEventType.REFERENCE_ATTEMPT,
            source=EvidenceSource.INTERNAL_INFERENCE,
            payload={"status": "AMBIGUOUS"},
            parent_event_ids=("p1", "c1"),
        )
        self.assertEqual(ledger.get("r1").sequence, 2)
        self.assertEqual(ledger.get("r1").parent_event_ids, ("p1", "c1"))
        self.assertEqual([item.event_id for item in ledger.children_of("p1")],
                         ["c1", "r1"])

    def test_clarification_chain_records_request_gesture_and_interpretation(self):
        ledger = EpisodeLedger()
        ledger.append(
            event_id="attempt", event_type=EpisodeEventType.REFERENCE_ATTEMPT,
            source=EvidenceSource.INTERNAL_INFERENCE,
            payload={"status": "AMBIGUOUS"},
        )
        ledger.append(
            event_id="question", event_type=EpisodeEventType.CLARIFICATION_REQUEST,
            source=EvidenceSource.SYSTEM_ACTION,
            payload={"reason": "AMBIGUOUS"},
            parent_event_ids=("attempt",),
        )
        ledger.append(
            event_id="gesture", event_type=EpisodeEventType.GESTURE_OBSERVATION,
            source=EvidenceSource.OBSERVED_GESTURE,
            payload={"direction": [1.0, 0.0], "context": "new-scene"},
            parent_event_ids=("question",),
        )
        ledger.append(
            event_id="interpretation", event_type=EpisodeEventType.INTERPRETATION,
            source=EvidenceSource.INTERNAL_INFERENCE,
            payload={"status": "CLARIFIED", "concept_id": "concept-1"},
            parent_event_ids=("attempt", "gesture"),
        )
        self.assertEqual(ledger.get("interpretation").parent_event_ids,
                         ("attempt", "gesture"))

    def test_evidence_origins_ignore_temporal_parents_and_follow_explicit_lineage(self):
        ledger = EpisodeLedger()
        ledger.append(event_id="p1", event_type=EpisodeEventType.PERCEPTION,
                      source=EvidenceSource.SELF_PERCEPTION, payload={})
        ledger.append(event_id="p2", event_type=EpisodeEventType.PERCEPTION,
                      source=EvidenceSource.SELF_PERCEPTION, payload={},
                      parent_event_ids=("p1",))
        ledger.append(event_id="relay", event_type=EpisodeEventType.COMMUNICATION,
                      source=EvidenceSource.RECEIVED_COMMUNICATION, payload={
                          "evidence_origin_event_ids": ["p1", "p2"],
                      }, parent_event_ids=("p2",))
        ledger.append(event_id="ordinary-message", event_type=EpisodeEventType.COMMUNICATION,
                      source=EvidenceSource.RECEIVED_COMMUNICATION, payload={},
                      parent_event_ids=("p1",))
        self.assertEqual(ledger.evidence_origin_ids("p2"), (f"{ledger.origin_namespace}:p2",))
        self.assertEqual(ledger.evidence_origin_ids("relay"), tuple(sorted((f"{ledger.origin_namespace}:p1", f"{ledger.origin_namespace}:p2"))))
        self.assertEqual(ledger.evidence_origin_ids("ordinary-message"), ())

    def test_origin_namespace_is_unique_by_default_and_persisted(self):
        first = EpisodeLedger()
        second = EpisodeLedger()
        self.assertNotEqual(first.origin_namespace, second.origin_namespace)
        first.append(event_id="p", event_type=EpisodeEventType.PERCEPTION,
                     source=EvidenceSource.SELF_PERCEPTION, payload={})
        restored = EpisodeLedger.from_json(first.to_json())
        self.assertEqual(restored.origin_namespace, first.origin_namespace)
        self.assertEqual(restored.evidence_origin_ids("p"), first.evidence_origin_ids("p"))

    def test_evidence_origin_references_must_exist(self):
        ledger = EpisodeLedger()
        ledger.append(event_id="bad-relay", event_type=EpisodeEventType.COMMUNICATION,
                      source=EvidenceSource.RECEIVED_COMMUNICATION,
                      payload={"evidence_origin_event_ids": ["missing"]})
        with self.assertRaises(KeyError):
            ledger.evidence_origin_ids("bad-relay")

    def test_evidence_origin_references_must_precede_current_event(self):
        ledger = EpisodeLedger()
        ledger.append(
            event_id="relay", event_type=EpisodeEventType.COMMUNICATION,
            source=EvidenceSource.RECEIVED_COMMUNICATION,
            payload={"evidence_origin_event_ids": ["later"]},
        )
        ledger.append(
            event_id="later", event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION, payload={},
        )
        with self.assertRaisesRegex(ValueError, "earlier event"):
            ledger.evidence_origin_ids("relay")

    def test_cyclic_evidence_origin_lineage_is_rejected_after_restore(self):
        document = {
            "schema_version": EpisodeLedger.SCHEMA_VERSION,
            "origin_namespace": "cycle-test",
            "events": [
                {
                    "event_id": "first", "sequence": 0,
                    "event_type": EpisodeEventType.COMMUNICATION.value,
                    "source": EvidenceSource.RECEIVED_COMMUNICATION.value,
                    "parent_event_ids": [],
                    "payload": {"evidence_origin_event_ids": ["second"]},
                },
                {
                    "event_id": "second", "sequence": 1,
                    "event_type": EpisodeEventType.COMMUNICATION.value,
                    "source": EvidenceSource.RECEIVED_COMMUNICATION.value,
                    "parent_event_ids": [],
                    "payload": {"evidence_origin_event_ids": ["first"]},
                },
            ],
        }
        restored = EpisodeLedger.from_json(json.dumps(document))
        with self.assertRaisesRegex(ValueError, "earlier event|cyclic"):
            restored.evidence_origin_ids("first")

    def test_external_origin_tokens_survive_received_message_serialization(self):
        ledger = EpisodeLedger()
        ledger.append(
            event_id="received-message",
            event_type=EpisodeEventType.COMMUNICATION,
            source=EvidenceSource.RECEIVED_COMMUNICATION,
            payload={
                "external_evidence_origin_event_ids": ["remote:person-A:event-1"],
            },
        )
        self.assertEqual(
            ledger.evidence_origin_ids("received-message"),
            ("remote:person-A:event-1",),
        )
        restored = EpisodeLedger.from_json(ledger.to_json())
        self.assertEqual(
            restored.evidence_origin_ids("received-message"),
            ("remote:person-A:event-1",),
        )

    def test_external_origin_tokens_must_be_unique_nonempty_strings(self):
        ledger = EpisodeLedger()
        with self.assertRaises(ValueError):
            ledger.append(
                event_id="bad-message",
                event_type=EpisodeEventType.COMMUNICATION,
                source=EvidenceSource.RECEIVED_COMMUNICATION,
                payload={
                    "external_evidence_origin_event_ids": ["same", "same"],
                },
            )
        with self.assertRaises(ValueError):
            ledger.append(
                event_id="empty-message",
                event_type=EpisodeEventType.COMMUNICATION,
                source=EvidenceSource.RECEIVED_COMMUNICATION,
                payload={"external_evidence_origin_event_ids": [""]},
            )

    def test_serialization_round_trip_is_deterministic(self):
        ledger = EpisodeLedger()
        ledger.append(
            event_id="p1", event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION,
            payload={"features": ["蓝色", "圆形"], "score": 0.8},
        )
        ledger.append(
            event_id="i1", event_type=EpisodeEventType.INTERPRETATION,
            source=EvidenceSource.INTERNAL_INFERENCE,
            payload={"status": "UNRESOLVED"},
            parent_event_ids=("p1",),
        )
        encoded = ledger.to_json()
        restored = EpisodeLedger.from_json(encoded)
        self.assertEqual(restored.to_json(), encoded)
        self.assertEqual(restored.get("p1").payload["features"], ["蓝色", "圆形"])

    def test_payload_is_defensively_copied(self):
        ledger = EpisodeLedger()
        payload = {"items": [1, 2]}
        event = ledger.append(
            event_id="p1", event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION, payload=payload,
        )
        payload["items"].append(3)
        exposed = event.payload
        exposed["items"].append(4)
        self.assertEqual(event.payload, {"items": [1, 2]})

    def test_unknown_or_future_parent_is_rejected(self):
        ledger = EpisodeLedger()
        with self.assertRaises(KeyError):
            ledger.append(
                event_id="child", event_type=EpisodeEventType.INTERPRETATION,
                source=EvidenceSource.INTERNAL_INFERENCE, payload={},
                parent_event_ids=("missing",),
            )

    def test_duplicate_ids_and_parent_ids_are_rejected(self):
        ledger = EpisodeLedger()
        ledger.append(
            event_id="p1", event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION, payload={},
        )
        with self.assertRaises(ValueError):
            ledger.append(
                event_id="p1", event_type=EpisodeEventType.PERCEPTION,
                source=EvidenceSource.SELF_PERCEPTION, payload={},
            )
        with self.assertRaises(ValueError):
            ledger.append(
                event_id="child", event_type=EpisodeEventType.INTERPRETATION,
                source=EvidenceSource.INTERNAL_INFERENCE, payload={},
                parent_event_ids=("p1", "p1"),
            )

    def test_hidden_world_and_private_intent_fields_are_rejected(self):
        ledger = EpisodeLedger()
        for key in ("world_entity_id", "intended_target", "speaker_private_state",
                    "hidden_world_state"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                ledger.append(
                    event_id="event-" + key,
                    event_type=EpisodeEventType.INTERPRETATION,
                    source=EvidenceSource.INTERNAL_INFERENCE,
                    payload={"nested": {key: "secret"}},
                )

    def test_non_json_and_non_finite_payloads_are_rejected(self):
        ledger = EpisodeLedger()
        with self.assertRaises(ValueError):
            ledger.append(
                event_id="bad", event_type=EpisodeEventType.PERCEPTION,
                source=EvidenceSource.SELF_PERCEPTION, payload={"value": object()},
            )
        with self.assertRaises(ValueError):
            ledger.append(
                event_id="nan", event_type=EpisodeEventType.PERCEPTION,
                source=EvidenceSource.SELF_PERCEPTION, payload={"value": float("nan")},
            )

    def test_schema_and_sequence_corruption_are_rejected(self):
        ledger = EpisodeLedger()
        ledger.append(
            event_id="p1", event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION, payload={},
        )
        document = json.loads(ledger.to_json())
        document["schema_version"] = 999
        with self.assertRaises(ValueError):
            EpisodeLedger.from_json(json.dumps(document))
        document["schema_version"] = EpisodeLedger.SCHEMA_VERSION
        document["events"][0]["sequence"] = 4
        with self.assertRaises(ValueError):
            EpisodeLedger.from_json(json.dumps(document))


if __name__ == "__main__":
    unittest.main()
